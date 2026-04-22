import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# Configuración de la página
st.set_page_config(page_title="Monitoreo IoT Agrícola", layout="wide")
st.title("🌾 Monitoreo IoT Agrícola")
st.caption("Dashboard de sensores configurado con MQTT QoS 1, Topics Jerárquicos y Wildcards")

# URLs de la API
API_BASE = "http://rest_api:5000"
API_ZONAS = f"{API_BASE}/zonas"
API_LOGS_GLOBAL = f"{API_BASE}/logs"
API_LOGS_ZONA = f"{API_BASE}/logs"

# Íconos y colores por zona
ICONOS = {
    "zanahoria": "🥕",
    "papas": "🥔",
    "tomate": "🍅"
}

COLORES = {
    "zanahoria": "#FF8C00",
    "papas": "#A0522D",
    "tomate": "#DC143C"
}

# Cache para obtener zonas dinámicamente
@st.cache_data(ttl=10)
def obtener_zonas():
    """Obtiene la lista de zonas desde la API"""
    try:
        r = requests.get(API_ZONAS, timeout=3)
        return r.json() if r.ok else []
    except Exception as e:
        st.error(f"Error al obtener zonas: {e}")
        return []

@st.cache_data(ttl=5)
def obtener_logs_global():
    """Obtiene todas las lecturas"""
    try:
        r = requests.get(API_LOGS_GLOBAL, timeout=3)
        return r.json() if r.ok else []
    except Exception:
        return []

@st.cache_data(ttl=5)
def obtener_logs_zona(zona):
    """Obtiene lecturas de una zona específica"""
    try:
        r = requests.get(f"{API_LOGS_ZONA}/{zona}", timeout=3)
        return r.json() if r.ok else []
    except Exception:
        return []

# Sidebar con información sobre el sistema
with st.sidebar:
    st.header("📡 Configuración del Sistema")
    st.info(
        "**Topics Jerárquicos:**\n"
        "`campo/<zona>/sensores`\n\n"
        "**Wildcard Suscriptor:**\n"
        "`campo/+/sensores`\n\n"
        "**QoS:** 1 (At least once)"
    )
    
    auto_refresh = st.checkbox("🔄 Auto-actualizar", value=False)
    if auto_refresh:
        st.info("Los datos se actualizan cada 5 segundos")
        import time
        time.sleep(5)
        st.rerun()

# Obtener zonas dinámicamente
zonas = obtener_zonas()

if not zonas:
    st.warning("⏳ Esperando que los sensores se conecten y registren datos...")
    st.stop()

# Crear tabs dinámicas
tab_labels = [f"{ICONOS.get(z, '🌱')} {z.capitalize()}" for z in zonas]
tab_labels.append("📊 Todas las Zonas")

tabs = st.tabs(tab_labels)

# Tabs por zona
for idx, zona in enumerate(zonas):
    with tabs[idx]:
        st.subheader(f"{ICONOS.get(zona, '🌱')} Zona: {zona.capitalize()}")
        
        # Obtener datos de la zona
        datos = obtener_logs_zona(zona)
        
        if not datos:
            st.info(f"Aún no hay datos para la zona de {zona}. Espera a que los sensores envíen información...")
            continue
        
        df = pd.DataFrame(datos)
        
        # Métricas principales
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            temp_promedio = df["temperatura"].mean()
            st.metric("🌡️ Temperatura Promedio", f"{temp_promedio:.2f}°C")
        
        with col2:
            humedad_promedio = df["humedad"].mean()
            st.metric("💧 Humedad Promedio", f"{humedad_promedio:.2f}%")
        
        with col3:
            num_lecturas = len(df)
            st.metric("📈 Lecturas Recibidas", num_lecturas)
        
        with col4:
            qos_mode = df["qos"].mode()[0] if not df["qos"].empty else "N/A"
            st.metric("📡 QoS Usado", f"QoS {qos_mode}")
        
        # Mostrar datos en tabla
        st.subheader("📋 Últimas Lecturas")
        df_display = df[["timestamp", "sensor_id", "temperatura", "humedad", "topic"]].copy()
        st.dataframe(df_display, use_container_width=True, hide_index=True)
        
        # Gráfico de evolución de temperatura y humedad
        st.subheader("📉 Evolución de Sensores")
        
        fig = go.Figure()
        
        # Línea de temperatura
        fig.add_trace(go.Scatter(
            x=df["timestamp"],
            y=df["temperatura"],
            mode="lines+markers",
            name="Temperatura (°C)",
            line=dict(color=COLORES.get(zona, "#1f77b4"), width=2),
            yaxis="y1"
        ))
        
        # Línea de humedad
        fig.add_trace(go.Scatter(
            x=df["timestamp"],
            y=df["humedad"],
            mode="lines+markers",
            name="Humedad (%)",
            line=dict(color="#17BECF", width=2),
            yaxis="y2"
        ))
        
        fig.update_layout(
            title=f"Datos de {zona.capitalize()}",
            hovermode="x unified",
            yaxis=dict(title="Temperatura (°C)", side="left"),
            yaxis2=dict(title="Humedad (%)", overlaying="y", side="right"),
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)

# Tab global: Todas las Zonas
with tabs[-1]:
    st.subheader("📊 Comparativa Global de Todas las Zonas")
    
    datos_global = obtener_logs_global()
    
    if not datos_global:
        st.info("Aún no hay datos globales disponibles...")
    else:
        df_global = pd.DataFrame(datos_global)
        
        # Estadísticas globales
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("🌡️ Temp. Global Promedio", f"{df_global['temperatura'].mean():.2f}°C")
        with col2:
            st.metric("💧 Humedad Global Promedio", f"{df_global['humedad'].mean():.2f}%")
        with col3:
            st.metric("📡 Total de Lecturas", len(df_global))
        
        # Tablas por zona
        st.subheader("📈 Estadísticas por Zona")
        
        stats = []
        for zona in zonas:
            zona_data = df_global[df_global['zona'] == zona]
            if not zona_data.empty:
                stats.append({
                    "Zona": zona.capitalize(),
                    "Lecturas": len(zona_data),
                    "Temp. Promedio": f"{zona_data['temperatura'].mean():.2f}°C",
                    "Temp. Máx": f"{zona_data['temperatura'].max():.2f}°C",
                    "Temp. Mín": f"{zona_data['temperatura'].min():.2f}°C",
                    "Humedad Promedio": f"{zona_data['humedad'].mean():.2f}%",
                    "QoS": f"QoS {zona_data['qos'].mode()[0]}"
                })
        
        df_stats = pd.DataFrame(stats)
        st.dataframe(df_stats, use_container_width=True, hide_index=True)
        
        # Gráfico comparativo de temperaturas por zona
        st.subheader("🌡️ Comparativa de Temperatura por Zona")
        
        fig_comp = go.Figure()
        
        for zona in zonas:
            zona_data = df_global[df_global['zona'] == zona]
            if not zona_data.empty:
                fig_comp.add_trace(go.Scatter(
                    x=zona_data["timestamp"],
                    y=zona_data["temperatura"],
                    mode="lines+markers",
                    name=zona.capitalize(),
                    line=dict(color=COLORES.get(zona, "#888"), width=2)
                ))
        
        fig_comp.update_layout(
            title="Evolución de Temperatura - Todas las Zonas",
            xaxis_title="Timestamp",
            yaxis_title="Temperatura (°C)",
            hovermode="x unified",
            height=400
        )
        
        st.plotly_chart(fig_comp, use_container_width=True)
        
        # Tabla global completa
        st.subheader("📋 Todas las Lecturas Registradas")
        df_display_global = df_global[["timestamp", "zona", "sensor_id", "temperatura", "humedad", "qos"]].copy()
        st.dataframe(df_display_global, use_container_width=True, hide_index=True)
