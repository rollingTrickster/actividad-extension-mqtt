import paho.mqtt.client as mqtt
import json, time
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

# Wildcard topic: campo/+/sensores captura todos los cultivos
WILDCARD_TOPIC = "campo/+/sensores"

def conectar_mongo(reintentos=10, espera=3):
    for intento in range(1, reintentos + 1):
        try:
            cliente = MongoClient("mongodb://mongodb:27017/", serverSelectionTimeoutMS=3000)
            cliente.admin.command("ping")
            print("Conectado a MongoDB")
            return cliente
        except ConnectionFailure:
            print(f"MongoDB no disponible, reintento {intento}/{reintentos}...")
            time.sleep(espera)
    raise RuntimeError("No se pudo conectar a MongoDB tras varios intentos")

mongo = conectar_mongo()
coleccion = mongo["agro_iot"]["lecturas"]

def on_message(client, userdata, msg):
    try:
        # Extrae la zona del topic recibido: "campo/<zona>/sensores"
        zona = msg.topic.split("/")[1]
        
        data = json.loads(msg.payload.decode())
        data["zona"] = zona
        data["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        data["topic"] = msg.topic
        data["qos"] = msg.qos
        
        coleccion.insert_one(data)
        print(f"[{zona.upper()}] Guardado QoS {msg.qos} | {data}")
    except Exception as e:
        print(f"Error procesando mensaje: {e}")

client = mqtt.Client()
client.on_message = on_message
client.connect("mqtt", 1883, 60)

# QoS 1 en la suscripción: el broker reintenta si el subscriber no confirma la entrega
client.subscribe(WILDCARD_TOPIC, qos=1)
print(f"Suscrito a: {WILDCARD_TOPIC} (QoS 1)")

client.loop_forever()
