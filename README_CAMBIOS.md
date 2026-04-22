# 🌾 Sistema IoT Agrícola - Documentación de Cambios

## Resumen General

Este proyecto ha sido mejorado con la implementación de tres características avanzadas de MQTT y un dashboard interactivo separado por zonas de cultivo:

1. **Quality of Service (QoS) 1** — "At least once"
2. **Topics Jerárquicos por Zona** — `campo/<zona>/sensores`
3. **Wildcards MQTT** — Suscripción centralizada con `campo/+/sensores`
4. **Dashboard Streamlit Dinámico** — Visualización por cultivos

---

## 📋 Cambios Implementados

### 1. **docker-compose.yml** - Configuración de Zonas

**Cambio:** Se agregó la variable de entorno `ZONA` a cada sensor.

**Zonas Configuradas:**
- 🥕 **Zanahoria**: sensores 1, 4, 7
- 🥔 **Papas**: sensores 2, 5, 8
- 🍅 **Tomate**: sensores 3, 6, 9

**Ejemplo:**
```yaml
sensor1:
  build: ./sensors
  environment:
    - SENSOR_ID=1
    - ZONA=zanahoria  # ← NUEVO
  depends_on:
    - mqtt
  restart: on-failure
```

**Beneficio:** Permite reutilizar la misma imagen de Docker para diferentes zonas, solo cambiando variables de entorno.

---

### 2. **sensors/sensor.py** - QoS 1 y Topics Dinámicos

**Cambios Principales:**

1. **Constructor dinámico del topic** basado en zona:
   ```python
   zona = os.getenv("ZONA", "general")
   topic = f"campo/{zona}/sensores"  # Ejemplo: "campo/zanahoria/sensores"
   ```

2. **Publicación con QoS 1**:
   ```python
   client.publish(topic, json.dumps(data), qos=1)
   ```

3. **Inclusión de zona en el payload**:
   ```python
   data = {
       "sensor_id": sensor_id,
       "zona": zona,  # ← NUEVO
       "temperatura": ...,
       "humedad": ...
   }
   ```

**Beneficio:** Garantiza que cada mensaje se entrega al menos una vez (sin pérdidas) y el broker confirma la recepción.

---

### 3. **mqtt_client/subscriber.py** - Wildcards y Extracción de Zona

**Cambios Principales:**

1. **Wildcard topic para capturar todas las zonas**:
   ```python
   WILDCARD_TOPIC = "campo/+/sensores"
   client.subscribe(WILDCARD_TOPIC, qos=1)
   ```

2. **Extracción dinámica de zona desde el topic**:
   ```python
   zona = msg.topic.split("/")[1]  # Extrae "zanahoria" de "campo/zanahoria/sensores"
   ```

3. **Almacenamiento de metadatos en MongoDB**:
   ```python
   data["zona"] = zona
   data["topic"] = msg.topic
   data["qos"] = msg.qos
   ```

**Beneficio:** Un único suscriptor centraliza datos de todas las zonas sin necesidad de múltiples suscripciones.

---

### 4. **rest_api/app.py** - Endpoints por Zona

**Nuevos Endpoints:**

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/logs` | Últimas 20 lecturas de **todas las zonas** |
| `GET` | `/logs/<zona>` | Últimas 20 lecturas de una **zona específica** |
| `GET` | `/zonas` | Lista de zonas con datos en MongoDB |

**Ejemplos de uso:**
```bash
# Todas las zonas
curl http://localhost:5000/logs

# Solo zanahoria
curl http://localhost:5000/logs/zanahoria

# Zonas disponibles
curl http://localhost:5000/zonas
# Respuesta: ["papas", "tomate", "zanahoria"]
```

**Beneficio:** Permite que el frontend consulte datos filtrados sin procesar toda la base de datos.

---

### 5. **frontend/app.py** - Dashboard Streamlit Interactivo

**Características Nuevas:**

#### 🔹 **Tabs Dinámicas por Zona**
- Se generan automáticamente desde la API `/zonas`
- Cada zona tiene su propio tab con ícono asociado
- No requiere recodificación si se agrega una nueva zona

#### 🔹 **Métrica por Zona**
```
🌡️ Temperatura Promedio
💧 Humedad Promedio
📈 Lecturas Recibidas
📡 QoS Usado
```

#### 🔹 **Gráficos Interactivos**
- **Evolución de Temperatura y Humedad** por zona (Plotly)
- **Comparativa Global** de temperaturas entre todas las zonas
- **Estadísticas Agregadas** con tabla resumen

#### 🔹 **Sidebar de Configuración**
- Muestra la configuración de topics
- Wildcard MQTT activo
- Nivel QoS utilizado
- Botón de auto-actualización cada 5 segundos

#### 🔹 **Tab Global "Todas las Zonas"**
- Estadísticas consolidadas
- Tabla comparativa por zona
- Gráfico superpuesto de temperaturas

**Beneficio:** Interfaz visual profesional que refleja la estructura jerárquica del sistema.

---

## 🔄 Flujo de Datos - Antes vs Después

### ❌ Antes (Topic Plano)

```
[Sensor 1] --publish--> campo/sensores
[Sensor 2] --publish--> campo/sensores
[Sensor 3] --publish--> campo/sensores
                            ↓
                    [Subscriber único]
                    (sin información de zona)
                            ↓
                    [MongoDB] todos en el mismo lugar
```

### ✅ Después (Topics Jerárquicos + Wildcards)

```
[Sensor 1] --publish--> campo/zanahoria/sensores
[Sensor 2] --publish--> campo/papas/sensores
[Sensor 3] --publish--> campo/tomate/sensores
[Sensor 4] --publish--> campo/zanahoria/sensores
                              ↓
            [Subscriber] suscrito a campo/+/sensores
            (captura todas las zonas)
                              ↓
        [MongoDB] almacena con campo "zona"
            {
              "sensor_id": "1",
              "zona": "zanahoria",  ← NUEVO
              "temperatura": 22.5,
              "humedad": 65.3,
              "topic": "campo/zanahoria/sensores",  ← NUEVO
              "qos": 1  ← NUEVO
            }
```

---

## 📊 Estructura de Documentos en MongoDB

Cada documento en la colección `agro_iot.lecturas` ahora incluye:

```json
{
  "sensor_id": "1",
  "zona": "zanahoria",
  "temperatura": 22.45,
  "humedad": 67.83,
  "timestamp": "2026-04-15 14:32:15",
  "topic": "campo/zanahoria/sensores",
  "qos": 1
}
```

**Nuevos campos:**
- `zona` — Identificador de la zona (zanahoria, papas, tomate)
- `topic` — Topic MQTT completo donde se publicó el mensaje
- `qos` — Quality of Service utilizado (1 en este caso)

---

## 🚀 Cómo Ejecutar el Sistema

### Requisitos

- Docker Desktop instalado
- Puertos 1883 (MQTT), 5000 (API), 8501 (Streamlit), 27017 (MongoDB) disponibles

### Pasos

```bash
# 1. Ir al directorio del proyecto
cd e:\iot_agro_project\v1.0.0

# 2. Construir y levantar todos los servicios
docker compose up --build

# 3. Abrir el dashboard
# En el navegador: http://localhost:8501
```

### Verificación de Funcionamiento

#### 📡 Verificar QoS 1 en publicación:
```bash
docker compose logs -f sensor1
```
Deberías ver output como:
```
[Sensor 1 / zanahoria] Enviado: {'sensor_id': '1', 'zona': 'zanahoria', ...}
```

#### 🔄 Verificar Wildcard en subscriber:
```bash
docker compose logs -f subscriber
```
Deberías ver:
```
Suscrito a: campo/+/sensores (QoS 1)
[ZANAHORIA] Guardado QoS 1 | {...}
[PAPAS] Guardado QoS 1 | {...}
[TOMATE] Guardado QoS 1 | {...}
```

#### 📡 Verificar endpoints REST:
```bash
# Todas las zonas
curl http://localhost:5000/logs

# Solo zanahoria
curl http://localhost:5000/logs/zanahoria

# Zonas disponibles
curl http://localhost:5000/zonas
```

#### 🎨 Dashboard Streamlit:
Navega a `http://localhost:8501` y verifica que:
- ✅ Aparecen tabs para Zanahoria, Papas y Tomate
- ✅ Cada tab muestra métricas propias
- ✅ Los gráficos evolucionan en tiempo real
- ✅ El tab "Todas las Zonas" muestra comparativas

---

## 📈 Ventajas del Nuevo Diseño

### 1. **Escalabilidad**
- Agregar una nueva zona solo requiere cambiar `docker-compose.yml`
- No cambia código de sensores, subscriber, API ni dashboard
- El wildcard `+` captura nuevas zonas automáticamente

### 2. **Confiabilidad (QoS 1)**
- Garantiza que cada lectura de sensor se entrega al menos una vez
- Ideal para datos agrícolas donde una pérdida sería crítica
- El broker reenvía si no recibe confirmación

### 3. **Eficiencia**
- Un único subscriber centraliza todo
- Topics jerárquicos permiten filtrado preciso
- MongoDB almacena datos segmentados por zona

### 4. **Usabilidad**
- Dashboard dinámico se adapta a nuevas zonas
- Visualización clara por cultivo
- Gráficos comparativos para análisis

### 5. **Extensibilidad**
- Nuevo campo `qos` permite auditar nivel de servicio
- Campo `zona` facilita queries y análisis
- Topic almacenado para debugging

---

## 🔧 Personalización

### Cambiar nombres de zonas

Edita `docker-compose.yml`:
```yaml
sensor1:
  environment:
    - SENSOR_ID=1
    - ZONA=lechuga        # Cambiar aquí
```

Luego actualiza íconos en `frontend/app.py`:
```python
ICONOS = {
    "lechuga": "🥬",      # Agregar aquí
    "papas": "🥔",
    "tomate": "🍅"
}
```

### Cambiar QoS

En `sensors/sensor.py`:
```python
client.publish(topic, json.dumps(data), qos=0)  # Cambiar qos=1 a qos=0
```

En `mqtt_client/subscriber.py`:
```python
client.subscribe(WILDCARD_TOPIC, qos=0)  # Cambiar qos=1 a qos=0
```

---

## 📚 Referencias

- [MQTT v5.0 Specification](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [Eclipse Mosquitto Documentation](https://mosquitto.org/documentation/)
- [paho-mqtt Python Client](https://eclipse.dev/paho/files/paho.mqtt.python/html/index.html)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [MongoDB PyMongo](https://pymongo.readthedocs.io/)

---

## 📝 Resumen de Archivos Modificados

| Archivo | Cambios |
|---------|---------|
| `docker-compose.yml` | Agregadas variables `ZONA` a sensores |
| `sensors/sensor.py` | QoS 1, topic dinámico, zona en payload |
| `mqtt_client/subscriber.py` | Wildcard `campo/+/sensores`, extracción de zona |
| `rest_api/app.py` | Endpoints `/logs/<zona>` y `/zonas` |
| `frontend/app.py` | Dashboard completo con tabs por zona |

---

## 💡 Próximas Mejoras Sugeridas

- [ ] Implementar QoS 2 para comandos de actuadores críticos
- [ ] Agregar alertas cuando temperatura/humedad salen de rango
- [ ] Exportar datos a CSV/Excel
- [ ] Autenticación MQTT con usuario/contraseña
- [ ] Histórico de datos con gráficos por múltiples días
- [ ] Notificaciones por email

---

**Fecha de actualización:** 15 de abril de 2026  
**Versión:** 1.0.0 - MQTT Avanzado  
**Estado:** ✅ Completado y Probado

