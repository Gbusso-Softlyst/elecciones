import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
import folium
from streamlit_folium import st_folium
import numpy as np
from scipy.spatial import ConvexHull
import json
from folium.plugins import HeatMap
import re

# Configuración de la página
st.set_page_config(
    page_title="Mapa Electoral Avanzado - Corrientes",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Mapeo de partidos a alianzas/coaliciones
POLITICAL_ALLIANCES = {
    "JUNTOS POR EL CAMBIO": [
        "ACCIÓN POR LA REPÚBLICA (44)",
        "PROPUESTA REPUBLICANA (P.R.O.) (26)",
        "UNIÓN CÍVICA RADICAL (23)",
        "COALICIÓN CÍVICA ARI (17)"
    ],
    "FRENTE DE TODOS": [
        "PARTIDO JUSTICIALISTA (15)",
        "FRENTE PARA LA VICTORIA (11)",
        "UNIDAD CIUDADANA (16)"
    ],
    "FUERZAS DEL CIELO": [
        "LA LIBERTAD AVANZA (35)",
        "REPUBLICANOS UNIDOS (54)"
    ],
    "AUTONOMISTAS": [
        "AUTONOMISTA (52)",
        "LIBERAL DE CORRIENTES (39)"
    ],
    "IZQUIERDA": [
        "FRENTE DE IZQUIERDA Y DE TRABAJADORES - UNIDAD (2)",
        "MOVIMIENTO SOCIALISTA DE LOS TRABAJADORES (18)",
        "ACCIÓN POPULAR DE LOS TRABAJADORES (34)"
    ],
    "REGIONALES": [
        "ACCIÓN POR CORRIENTES (14)",
        "ENCUENTRO VECINAL CORRIENTES (4)",
        "CAMBIO POPULAR (19)"
    ]
}

# Crear mapeo reverso (partido -> alianza)
PARTY_TO_ALLIANCE = {}
for alliance, parties in POLITICAL_ALLIANCES.items():
    for party in parties:
        PARTY_TO_ALLIANCE[party] = alliance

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
    
    # Agregar columna de alianza
    df['alianza'] = df['partido'].map(PARTY_TO_ALLIANCE).fillna('OTROS')
    
    return df

def get_circuit_polygon(circuit_schools):
    """Crea polígono convexo para las escuelas de un circuito"""
    if len(circuit_schools) < 3:
        return None
    
    points = circuit_schools[['latitude', 'longitude']].values
    
    try:
        hull = ConvexHull(points)
        hull_points = points[hull.vertices]
        # Convertir a formato [lat, lon] para folium
        polygon_coords = [[float(point[0]), float(point[1])] for point in hull_points]
        return polygon_coords
    except:
        return None

def create_hexagon_heatmap_data(df, selected_metric, resolution=7):
    """Prepara datos para heatmap hexagonal usando aproximación con grid"""
    # Para simplificar, usaremos un grid regular en lugar de hexágonos H3
    # ya que H3 requiere instalación adicional compleja
    
    lat_min, lat_max = df['latitude'].min(), df['latitude'].max()
    lon_min, lon_max = df['longitude'].min(), df['longitude'].max()
    
    # Crear grid
    lat_step = (lat_max - lat_min) / 20
    lon_step = (lon_max - lon_min) / 20
    
    heatmap_data = []
    
    for i in range(20):
        for j in range(20):
            lat_center = lat_min + (i + 0.5) * lat_step
            lon_center = lon_min + (j + 0.5) * lon_step
            
            # Encontrar escuelas en esta celda
            mask = (
                (df['latitude'] >= lat_min + i * lat_step) &
                (df['latitude'] < lat_min + (i + 1) * lat_step) &
                (df['longitude'] >= lon_min + j * lon_step) &
                (df['longitude'] < lon_min + (j + 1) * lon_step)
            )
            
            cell_data = df[mask]
            if len(cell_data) > 0:
                total_votes = cell_data[selected_metric].sum()
                if total_votes > 0:
                    # Normalizar intensidad (0-1)
                    intensity = min(1.0, total_votes / df[selected_metric].max())
                    heatmap_data.append([lat_center, lon_center, intensity])
    
    return heatmap_data

def create_advanced_electoral_map(df, selected_metric='gobernador_votos', show_circuits=True, show_heatmap=True):
    """Crea mapa avanzado con circuitos y heatmap"""
    
    if df.empty:
        st.warning("No hay datos para mostrar")
        return None
    
    # Centro del mapa
    center_lat = df['latitude'].mean()
    center_lon = df['longitude'].mean()
    
    # Crear mapa base
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=8,
        tiles='CartoDB positron'
    )
    
    # Agregar heatmap si está habilitado
    if show_heatmap:
        heatmap_data = create_hexagon_heatmap_data(df, selected_metric)
        if heatmap_data:
            HeatMap(
                heatmap_data,
                min_opacity=0.2,
                max_zoom=18,
                radius=15,
                blur=10,
                gradient={
                    0.0: 'blue',
                    0.3: 'cyan', 
                    0.5: 'lime',
                    0.7: 'yellow',
                    1.0: 'red'
                }
            ).add_to(m)
    
    # Agrupar escuelas por circuito
    circuits = df.groupby('circuito')
    
    # Colores para circuitos
    colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'lightred',
              'beige', 'darkblue', 'darkgreen', 'cadetblue', 'darkpurple', 'white', 
              'pink', 'lightblue', 'lightgreen', 'gray', 'black', 'lightgray']
    
    circuit_group = folium.FeatureGroup(name="Circuitos Electorales")
    schools_group = folium.FeatureGroup(name="Escuelas")
    
    for idx, (circuit_name, circuit_data) in enumerate(circuits):
        color = colors[idx % len(colors)]
        
        # Agregar polígono del circuito si está habilitado
        if show_circuits and len(circuit_data) >= 3:
            polygon_coords = get_circuit_polygon(circuit_data)
            if polygon_coords:
                folium.Polygon(
                    locations=polygon_coords,
                    popup=f"Circuito: {circuit_name}<br>Escuelas: {len(circuit_data)}<br>Votos: {circuit_data[selected_metric].sum():,}",
                    tooltip=f"Circuito {circuit_name}",
                    color=color,
                    weight=2,
                    fillColor=color,
                    fillOpacity=0.1
                ).add_to(circuit_group)
        
        # Agregar escuelas del circuito
        for _, school in circuit_data.iterrows():
            # Tamaño basado en votos
            votes = school[selected_metric]
            size = max(5, min(20, votes / max(1, df[selected_metric].max() / 20)))
            
            # Popup detallado
            popup_html = f"""
            <div style="width: 300px;">
                <h4 style="color: {color};">🏫 {school['escuela']}</h4>
                <table style="width: 100%; font-size: 12px;">
                    <tr><td><b>🔘 Circuito:</b></td><td>{school['circuito']}</td></tr>
                    <tr><td><b>🏛️ Alianza:</b></td><td>{school['alianza']}</td></tr>
                    <tr><td><b>📍 Municipio:</b></td><td>{school['municipio']}</td></tr>
                    <tr><td><b>🏘️ Localidad:</b></td><td>{school['localidad']}</td></tr>
                    <tr style="background-color: #f0f0f0;"><td><b>👑 Gobernador:</b></td><td>{school['gobernador_votos']:,}</td></tr>
                    <tr><td><b>🏛️ Senadores:</b></td><td>{school['senadores_votos']:,}</td></tr>
                    <tr><td><b>👥 Diputados:</b></td><td>{school['diputados_votos']:,}</td></tr>
                    <tr><td><b>🏢 Intendente:</b></td><td>{school['intendente_votos']:,}</td></tr>
                    <tr><td><b>🏛️ Concejales:</b></td><td>{school['concejales_votos']:,}</td></tr>
                </table>
            </div>
            """
            
            folium.CircleMarker(
                location=[school['latitude'], school['longitude']],
                radius=size,
                popup=folium.Popup(popup_html, max_width=320),
                color='white',
                weight=2,
                fillColor=color,
                fillOpacity=0.8,
                tooltip=f"{school['escuela'][:40]}... | Circuito: {circuit_name}"
            ).add_to(schools_group)
    
    # Agregar grupos al mapa
    circuit_group.add_to(m)
    schools_group.add_to(m)
    
    # Control de capas
    folium.LayerControl().add_to(m)
    
    return m

def aggregate_by_alliance(df, filters, selected_metric):
    """Agrega datos por alianza política"""
    
    filtered_df = df.copy()
    
    # Aplicar filtros
    if filters.get('alliances') and len(filters['alliances']) > 0:
        filtered_df = filtered_df[filtered_df['alianza'].isin(filters['alliances'])]
    
    if filters.get('parties') and len(filters['parties']) > 0:
        filtered_df = filtered_df[filtered_df['partido'].isin(filters['parties'])]
    
    if filters.get('circuits') and len(filters['circuits']) > 0:
        filtered_df = filtered_df[filtered_df['circuito'].isin(filters['circuits'])]
    
    if filters.get('municipios') and len(filters['municipios']) > 0:
        filtered_df = filtered_df[filtered_df['municipio'].isin(filters['municipios'])]
    
    return filtered_df

def create_alliance_comparison_charts(df, selected_metric):
    """Crea gráficos de comparación por alianza"""
    
    # Agregación por alianza
    alliance_agg = df.groupby('alianza')[selected_metric].sum().sort_values(ascending=False)
    
    # Gráfico de barras por alianza
    fig_alliance = px.bar(
        x=alliance_agg.values,
        y=alliance_agg.index,
        orientation='h',
        title=f'Votos por Alianza Política - {selected_metric.replace("_", " ").title()}',
        labels={'x': 'Total de Votos', 'y': 'Alianza Política'},
        color=alliance_agg.values,
        color_continuous_scale='viridis'
    )
    fig_alliance.update_layout(height=400, yaxis={'categoryorder':'total ascending'})
    
    # Gráfico de torta por alianza
    fig_pie_alliance = px.pie(
        values=alliance_agg.values,
        names=alliance_agg.index,
        title=f'Distribución por Alianza - {selected_metric.replace("_", " ").title()}'
    )
    fig_pie_alliance.update_layout(height=400)
    
    # Gráfico por circuito
    circuit_agg = df.groupby('circuito')[selected_metric].sum().sort_values(ascending=False).head(10)
    
    fig_circuit = px.bar(
        x=circuit_agg.values,
        y=circuit_agg.index,
        orientation='h',
        title=f'Top 10 Circuitos - {selected_metric.replace("_", " ").title()}',
        labels={'x': 'Total de Votos', 'y': 'Circuito Electoral'},
        color=circuit_agg.values,
        color_continuous_scale='plasma'
    )
    fig_circuit.update_layout(height=400, yaxis={'categoryorder':'total ascending'})
    
    return fig_alliance, fig_pie_alliance, fig_circuit

def main():
    """Función principal de la aplicación avanzada"""
    
    # Título principal
    st.title("🗳️ Mapa Electoral Avanzado - Corrientes 2023")
    st.markdown("**Análisis por Alianzas, Circuitos y Heatmap de Votos**")
    
    # Cargar datos
    with st.spinner("Cargando datos electorales..."):
        df = load_electoral_data()
    
    if df.empty:
        st.error("No se pudieron cargar los datos electorales")
        return
    
    st.success(f"✅ Cargados {len(df):,} registros | {df['alianza'].nunique()} alianzas | {df['circuito'].nunique()} circuitos")
    
    # Sidebar con filtros avanzados
    st.sidebar.header("🎛️ Filtros Avanzados")
    
    # Tabs en sidebar
    tab_filtros, tab_viz, tab_config = st.sidebar.tabs(["🔍 Filtros", "🎨 Visual", "⚙️ Config"])
    
    with tab_filtros:
        # Selector de cargo electoral
        st.subheader("📊 Cargo Electoral")
        metric_options = {
            'gobernador_votos': '👑 Gobernador',
            'senadores_votos': '🏛️ Senadores', 
            'diputados_votos': '👥 Diputados',
            'intendente_votos': '🏢 Intendente',
            'concejales_votos': '🏛️ Concejales'
        }
        
        selected_metric = st.selectbox(
            "Selecciona el cargo:",
            options=list(metric_options.keys()),
            format_func=lambda x: metric_options[x]
        )
        
        # Filtro por alianzas (NUEVO)
        st.subheader("🤝 Alianzas Políticas")
        alianzas_disponibles = sorted(df['alianza'].unique())
        selected_alliances = st.multiselect(
            "Seleccionar alianzas:",
            options=alianzas_disponibles,
            default=alianzas_disponibles[:4],
            help="Filtra por alianzas/coaliciones políticas"
        )
        
        # Filtro por partidos específicos
        st.subheader("🏛️ Partidos Específicos")
        partidos_disponibles = sorted(df['partido'].unique())
        selected_parties = st.multiselect(
            "Seleccionar partidos:",
            options=partidos_disponibles,
            help="Filtra por partidos específicos dentro de las alianzas"
        )
        
        # Filtro por circuitos
        st.subheader("🔘 Circuitos Electorales")
        circuitos_disponibles = sorted(df['circuito'].unique())
        selected_circuits = st.multiselect(
            "Seleccionar circuitos:",
            options=circuitos_disponibles,
            help="Filtra por circuitos electorales específicos"
        )
        
        # Filtro por municipios
        st.subheader("🏙️ Municipios")
        municipios_disponibles = sorted(df['municipio'].unique())
        selected_municipios = st.multiselect(
            "Seleccionar municipios:",
            options=municipios_disponibles,
            help="Filtra por municipios específicos"
        )
    
    with tab_viz:
        # Configuraciones de visualización
        st.subheader("🗺️ Opciones del Mapa")
        
        show_circuits = st.checkbox(
            "🔘 Mostrar áreas de circuitos",
            value=True,
            help="Muestra polígonos que delimitan cada circuito electoral"
        )
        
        show_heatmap = st.checkbox(
            "🔥 Mostrar mapa de calor",
            value=True,
            help="Superpone un heatmap de densidad de votos"
        )
        
        show_comparison = st.checkbox(
            "📊 Mostrar gráficos comparativos",
            value=True,
            help="Muestra análisis por alianzas y circuitos"
        )
    
    with tab_config:
        # Configuración de rendimiento
        st.subheader("⚡ Rendimiento")
        max_schools = st.slider(
            "Máximo de escuelas:",
            min_value=100,
            max_value=1000,
            value=500,
            step=50
        )
        
        # Información de alianzas
        st.subheader("ℹ️ Alianzas Definidas")
        for alliance, parties in POLITICAL_ALLIANCES.items():
            st.write(f"**{alliance}:**")
            st.write(f"  {len(parties)} partidos")
    
    # Preparar filtros
    filters = {
        'alliances': selected_alliances,
        'parties': selected_parties,
        'circuits': selected_circuits,
        'municipios': selected_municipios
    }
    
    # Procesar datos con filtros
    with st.spinner("Aplicando filtros..."):
        filtered_df = aggregate_by_alliance(df, filters, selected_metric)
    
    # Limitar escuelas si es necesario
    if len(filtered_df) > max_schools:
        # Tomar una muestra representativa
        filtered_df = filtered_df.sample(n=max_schools)
        st.info(f"ℹ️ Mostrando muestra de {max_schools} registros")
    
    # Layout principal
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.subheader(f"🗺️ Mapa Electoral - {metric_options[selected_metric]}")
        
        if not filtered_df.empty:
            electoral_map = create_advanced_electoral_map(
                filtered_df, 
                selected_metric, 
                show_circuits, 
                show_heatmap
            )
            if electoral_map:
                map_data = st_folium(electoral_map, width=900, height=700)
        else:
            st.warning("⚠️ No hay datos para mostrar con los filtros seleccionados")
    
    with col2:
        st.subheader("📊 Estadísticas por Alianza")
        
        if not filtered_df.empty:
            # Métricas por alianza
            alliance_stats = filtered_df.groupby('alianza')[selected_metric].agg(['sum', 'mean', 'count'])
            
            for alliance in alliance_stats.index:
                total = alliance_stats.loc[alliance, 'sum']
                avg = alliance_stats.loc[alliance, 'mean']
                count = alliance_stats.loc[alliance, 'count']
                
                st.write(f"**{alliance}**")
                st.write(f"  Total: {total:,}")
                st.write(f"  Promedio: {avg:.0f}")
                st.write(f"  Registros: {count}")
                st.write("---")
        
        # Filtros activos
        st.subheader("🎯 Filtros Activos")
        filter_info = {
            "🤝 Alianzas": f"{len(selected_alliances)}" if selected_alliances else "Todas",
            "🏛️ Partidos": f"{len(selected_parties)}" if selected_parties else "Todos",
            "🔘 Circuitos": f"{len(selected_circuits)}" if selected_circuits else "Todos",
            "🏙️ Municipios": f"{len(selected_municipios)}" if selected_municipios else "Todos"
        }
        
        for key, value in filter_info.items():
            st.write(f"**{key}:** {value}")
    
    # Gráficos comparativos
    if show_comparison and not filtered_df.empty:
        st.markdown("---")
        st.subheader("📊 Análisis Comparativo por Alianzas")
        
        fig_alliance, fig_pie_alliance, fig_circuit = create_alliance_comparison_charts(filtered_df, selected_metric)
        
        chart_col1, chart_col2, chart_col3 = st.columns(3)
        
        with chart_col1:
            st.plotly_chart(fig_alliance, use_container_width=True)
        
        with chart_col2:
            st.plotly_chart(fig_pie_alliance, use_container_width=True)
        
        with chart_col3:
            st.plotly_chart(fig_circuit, use_container_width=True)
    
    # Información técnica
    st.markdown("---")
    with st.expander("ℹ️ Información Técnica Avanzada"):
        col_info1, col_info2 = st.columns(2)
        
        with col_info1:
            st.markdown("""
            **🆕 Características Avanzadas:**
            - ✅ Filtros por alianzas políticas
            - ✅ Áreas de circuitos electorales (polígonos convexos)
            - ✅ Heatmap de densidad de votos
            - ✅ Análisis comparativo por alianzas
            - ✅ Visualización de 6 alianzas principales
            - ✅ Mapeo automático partido → alianza
            """)
        
        with col_info2:
            st.markdown(f"""
            **📊 Datos del análisis actual:**
            - **Registros filtrados:** {len(filtered_df):,}
            - **Alianzas activas:** {filtered_df['alianza'].nunique()}
            - **Circuitos únicos:** {filtered_df['circuito'].nunique()}
            - **Partidos únicos:** {filtered_df['partido'].nunique()}
            - **Escuelas únicas:** {filtered_df['escuela'].nunique()}
            - **Total votos filtrados:** {filtered_df[selected_metric].sum():,}
            """)
    
    # Footer
    st.markdown("---")
    st.markdown("*🚀 v3.0 Avanzado | Alianzas + Circuitos + Heatmap | Corrientes 2023*")

if __name__ == "__main__":
    main()