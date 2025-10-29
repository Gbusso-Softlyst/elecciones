import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
import folium
from streamlit_folium import st_folium
import numpy as np

# Configuración de la página
st.set_page_config(
    page_title="Mapa Electoral Corrientes",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data
def load_electoral_data():
    """Carga datos electorales con coordenadas desde la base de datos"""
    conn = sqlite3.connect('elecciones_corrientes.db')
    
    query = """
    SELECT 
        e.mesa,
        e.municipio,
        e.circuito,
        e.escuela,
        e.partido,
        e.gobernador_votos,
        e.gobernador_porcentaje,
        e.senadores_votos,
        e.senadores_porcentaje,
        e.diputados_votos,
        e.diputados_porcentaje,
        e.intendente_votos,
        e.intendente_porcentaje,
        e.concejales_votos,
        e.concejales_porcentaje,
        eg.latitude,
        eg.longitude,
        eg.localidad,
        eg.domicilio
    FROM elecciones_data e
    INNER JOIN escuelas_geocoded eg ON e.escuela = eg.db_school_name
    WHERE eg.latitude IS NOT NULL AND eg.longitude IS NOT NULL
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    return df

@st.cache_data
def aggregate_school_data(df, selected_parties=None):
    """Agrega datos por escuela para visualización en el mapa"""
    
    # Filtrar por partidos si está especificado
    if selected_parties and len(selected_parties) > 0:
        df = df[df['partido'].isin(selected_parties)]
    
    # Agregar por escuela
    school_agg = df.groupby(['escuela', 'latitude', 'longitude', 'municipio', 'localidad']).agg({
        'gobernador_votos': 'sum',
        'senadores_votos': 'sum',
        'diputados_votos': 'sum',
        'intendente_votos': 'sum',
        'concejales_votos': 'sum',
        'mesa': 'count'  # Número de mesas por escuela
    }).reset_index()
    
    # Calcular total de votos por escuela
    school_agg['total_votos'] = school_agg['gobernador_votos']
    
    return school_agg

def create_performance_map(df_schools, selected_metric='gobernador_votos'):
    """Crea mapa interactivo con performance por escuela"""
    
    if df_schools.empty:
        st.warning("No hay datos para mostrar con los filtros seleccionados")
        return None
    
    # Configurar centro del mapa (Corrientes)
    center_lat = df_schools['latitude'].mean()
    center_lon = df_schools['longitude'].mean()
    
    # Crear mapa base
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=8,
        tiles='OpenStreetMap'
    )
    
    # Normalizar valores para el color
    max_value = df_schools[selected_metric].max()
    min_value = df_schools[selected_metric].min()
    
    # Agregar marcadores por escuela
    for idx, row in df_schools.iterrows():
        # Calcular intensidad del color basado en los votos
        intensity = (row[selected_metric] - min_value) / (max_value - min_value) if max_value > min_value else 0.5
        
        # Color del marcador basado en la performance
        color = 'red' if intensity > 0.7 else 'orange' if intensity > 0.4 else 'green'
        
        # Tamaño del marcador basado en total de votos
        radius = max(5, min(20, row[selected_metric] / 50))
        
        # Popup con información detallada
        popup_text = f"""
        <b>{row['escuela'][:50]}...</b><br>
        <b>Municipio:</b> {row['municipio']}<br>
        <b>Localidad:</b> {row['localidad']}<br>
        <b>Mesas:</b> {row['mesa']}<br>
        <b>Votos Gobernador:</b> {row['gobernador_votos']:,}<br>
        <b>Votos Senadores:</b> {row['senadores_votos']:,}<br>
        <b>Votos Diputados:</b> {row['diputados_votos']:,}<br>
        <b>Total Votos:</b> {row['total_votos']:,}
        """
        
        folium.CircleMarker(
            location=[row['latitude'], row['longitude']],
            radius=radius,
            popup=folium.Popup(popup_text, max_width=300),
            color='black',
            weight=1,
            fillColor=color,
            fillOpacity=0.7,
            tooltip=f"{row['escuela'][:30]}... - {row['total_votos']:,} votos"
        ).add_to(m)
    
    return m

def main():
    """Función principal de la aplicación"""
    
    # Título principal
    st.title("🗳️ Mapa Electoral Corrientes 2023")
    st.markdown("**Análisis geoespacial de resultados electorales por escuela**")
    
    # Cargar datos
    with st.spinner("Cargando datos electorales..."):
        df = load_electoral_data()
    
    if df.empty:
        st.error("No se pudieron cargar los datos electorales")
        return
    
    st.success(f"✅ Cargados {len(df):,} registros electorales de {df['escuela'].nunique()} escuelas")
    
    # Sidebar con filtros
    st.sidebar.header("🎛️ Filtros y Configuración")
    
    # Filtro por partido
    partidos_disponibles = sorted(df['partido'].unique())
    selected_parties = st.sidebar.multiselect(
        "🏛️ Seleccionar Partidos:",
        options=partidos_disponibles,
        default=partidos_disponibles[:3],  # Mostrar los primeros 3 por defecto
        help="Selecciona uno o más partidos para analizar"
    )
    
    # Filtro por municipio
    municipios_disponibles = sorted(df['municipio'].unique())
    selected_municipios = st.sidebar.multiselect(
        "🏙️ Seleccionar Municipios:",
        options=municipios_disponibles,
        default=municipios_disponibles[:5],  # Mostrar los primeros 5 por defecto
        help="Selecciona uno o más municipios"
    )
    
    # Selector de métrica para visualizar
    metric_options = {
        'gobernador_votos': 'Votos Gobernador',
        'senadores_votos': 'Votos Senadores', 
        'diputados_votos': 'Votos Diputados',
        'intendente_votos': 'Votos Intendente',
        'concejales_votos': 'Votos Concejales'
    }
    
    selected_metric = st.sidebar.selectbox(
        "📊 Métrica a Visualizar:",
        options=list(metric_options.keys()),
        format_func=lambda x: metric_options[x],
        help="Selecciona qué cargo electoral visualizar en el mapa"
    )
    
    # Filtrar datos
    filtered_df = df.copy()
    
    if selected_parties:
        filtered_df = filtered_df[filtered_df['partido'].isin(selected_parties)]
    
    if selected_municipios:
        filtered_df = filtered_df[filtered_df['municipio'].isin(selected_municipios)]
    
    # Agregar datos por escuela
    df_schools = aggregate_school_data(filtered_df, selected_parties)
    
    # Layout principal con dos columnas
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.subheader(f"🗺️ Mapa de Performance - {metric_options[selected_metric]}")
        
        if not df_schools.empty:
            # Crear y mostrar mapa
            electoral_map = create_performance_map(df_schools, selected_metric)
            if electoral_map:
                map_data = st_folium(electoral_map, width=800, height=600)
        else:
            st.warning("No hay datos para mostrar con los filtros seleccionados")
    
    with col2:
        st.subheader("📊 Estadísticas")
        
        if not df_schools.empty:
            # Métricas clave
            total_escuelas = len(df_schools)
            total_votos = df_schools[selected_metric].sum()
            promedio_votos = df_schools[selected_metric].mean()
            
            st.metric("🏫 Total Escuelas", f"{total_escuelas:,}")
            st.metric("🗳️ Total Votos", f"{total_votos:,}")
            st.metric("📈 Promedio por Escuela", f"{promedio_votos:,.0f}")
            
            # Top 5 escuelas
            st.subheader("🏆 Top 5 Escuelas")
            top_schools = df_schools.nlargest(5, selected_metric)[['escuela', selected_metric]]
            
            for idx, row in top_schools.iterrows():
                st.write(f"**{row['escuela'][:40]}...**")
                st.write(f"Votos: {row[selected_metric]:,}")
                st.write("---")
        
        # Información de filtros activos
        st.subheader("🎯 Filtros Activos")
        st.write(f"**Partidos:** {len(selected_parties) if selected_parties else 'Todos'}")
        st.write(f"**Municipios:** {len(selected_municipios) if selected_municipios else 'Todos'}")
        st.write(f"**Métrica:** {metric_options[selected_metric]}")
    
    # Información adicional en la parte inferior
    st.markdown("---")
    with st.expander("ℹ️ Información Técnica"):
        st.markdown("""
        **Fuente de datos:** Base de datos electoral de Corrientes 2023
        
        **Metodología:**
        - Datos geocodificados con OpenStreetMap Nominatim
        - Agregación por escuela electoral
        - Visualización con colores según performance
        
        **Leyenda del mapa:**
        - 🔴 **Rojo:** Alta performance (>70% del máximo)
        - 🟠 **Naranja:** Performance media (40-70% del máximo)
        - 🟢 **Verde:** Performance baja (<40% del máximo)
        - **Tamaño:** Proporcional al número de votos
        """)
    
    # Footer
    st.markdown("---")
    st.markdown("*Desarrollado con Streamlit | Datos electorales Corrientes 2023*")

if __name__ == "__main__":
    main()