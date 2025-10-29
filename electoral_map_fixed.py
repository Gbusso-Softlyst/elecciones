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
from folium.plugins import HeatMap, MarkerCluster
import time

# Configuración de la página
st.set_page_config(
    page_title="Mapa Electoral Optimizado - Corrientes",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===== EXPLICACIÓN DE ALIANZAS =====
ALLIANCE_EXPLANATIONS = {
    "JUNTOS POR EL CAMBIO": {
        "descripcion": "Coalición de centro-derecha formada por partidos tradicionales opositores",
        "partidos_principales": ["PRO (Propuesta Republicana)", "UCR (Unión Cívica Radical)", "Coalición Cívica ARI"],
        "ideologia": "Centro-derecha, liberal-conservador",
        "lider_nacional": "Mauricio Macri, Patricia Bullrich",
        "color": "#FFD700"
    },
    "FRENTE DE TODOS": {
        "descripcion": "Coalición peronista de centro-izquierda",
        "partidos_principales": ["Partido Justicialista", "Frente para la Victoria", "Unidad Ciudadana"],
        "ideologia": "Centro-izquierda, peronista",
        "lider_nacional": "Alberto Fernández, Cristina Kirchner",
        "color": "#87CEEB"
    },
    "LA LIBERTAD AVANZA": {
        "descripcion": "Movimiento libertario de Javier Milei",
        "partidos_principales": ["La Libertad Avanza"],
        "ideologia": "Libertario, ultra-liberal económico",
        "lider_nacional": "Javier Milei",
        "color": "#9370DB"
    },
    "LIBERTARIOS": {
        "descripcion": "Otros partidos libertarios menores",
        "partidos_principales": ["Partido Libertario"],
        "ideologia": "Libertario",
        "lider_nacional": "Diversos",
        "color": "#8A2BE2"
    },
    "AUTONOMISTAS": {
        "descripcion": "Partidos tradicionales de Corrientes con fuerte identidad provincial",
        "partidos_principales": ["Partido Autonomista", "Liberal de Corrientes"],
        "ideologia": "Conservador provincial, autonomista",
        "lider_nacional": "Gustavo Valdés (Gobernador)",
        "color": "#32CD32"
    },
    "IZQUIERDA": {
        "descripcion": "Partidos de izquierda y trabajadores",
        "partidos_principales": ["FIT-U", "MST", "Acción Popular de Trabajadores"],
        "ideologia": "Izquierda, socialista",
        "lider_nacional": "Nicolás del Caño, Myriam Bregman",
        "color": "#DC143C"
    },
    "REGIONALES": {
        "descripcion": "Partidos locales y vecinales de Corrientes",
        "partidos_principales": ["Acción por Corrientes", "Encuentro Vecinal"],
        "ideologia": "Regionalista, pragmático",
        "lider_nacional": "Líderes locales",
        "color": "#FF6347"
    },
    "OTROS": {
        "descripcion": "Partidos menores no agrupados en las coaliciones principales",
        "partidos_principales": ["Diversos partidos pequeños"],
        "ideologia": "Variada",
        "lider_nacional": "Diversos",
        "color": "#808080"
    }
}

# Mapeo detallado de partidos a alianzas (CORREGIDO - basado en datos reales de la DB)
POLITICAL_ALLIANCES = {
    "JUNTOS POR EL CAMBIO": [
        "ACCIÓN POR LA REPÚBLICA (44)", "PRO - PROPUESTA REPUBLICANA (64)", 
        "UNIÓN CÍVICA RADICAL (3)", "AFIRMACIÓN PARA UNA REPÚBLICA IGUALITARIA (A.R.I.) (47)",
        "DEMÓCRATA PROGRESISTA (9)", "DEMÓCRATA CRISTIANO (5)"
    ],
    "FRENTE DE TODOS": [
        "JUSTICIALISTA (2)", "KOLINA (192)", "NUEVA CORRIENTES (41)",
        "MOVIMIENTO LIBRES DEL SUR (40)", "FRENTE RENOVADOR (56)"
    ],
    "LA LIBERTAD AVANZA": [
        "LA LIBERTAD AVANZA (196)"
    ],
    "LIBERTARIOS": [
        "LIBERTARIO (65)"
    ],
    "AUTONOMISTAS": [
        "AUTONOMISTA (52)", "LIBERAL (51)", "CORRIENTES VERDE (53)",
        "POPULAR CORRENTINO (169)", "UNIDOS POR CORRIENTES (15)"
    ],
    "IZQUIERDA": [
        "ACCIÓN POPULAR DE LOS TRABAJADORES (34)", "COMUNISTA (12)",
        "SOCIALISTA (50)", "DEL TRABAJO Y DEL PUEBLO (29)",
        "NUEVO ENCUENTRO POR LA DEMOCRACIA Y LA EQUIDAD (13)"
    ],
    "REGIONALES": [
        "ACCIÓN POR CORRIENTES (14)", "CAMBIO POPULAR (19)", 
        "COMPROMISO CORRENTINO (175)", "INTEGRACIÓN CORRENTINA (36)", 
        "VAMOS CORRIENTES (46)", "ENCUENTRO CORRELIGIONARIO (27)",
        "PROYECTO CORRIENTES (57)", "UNIÓN CORRENTINA (37)"
    ]
}

# Crear mapeo reverso
PARTY_TO_ALLIANCE = {}
for alliance, parties in POLITICAL_ALLIANCES.items():
    for party in parties:
        PARTY_TO_ALLIANCE[party] = alliance

@st.cache_data
def load_electoral_data():
    """Carga optimizada de datos electorales"""
    conn = sqlite3.connect('elecciones_corrientes.db')
    
    query = """
    SELECT 
        e.mesa, e.municipio, e.circuito, e.escuela, e.partido,
        e.gobernador_votos, e.senadores_votos, e.diputados_votos,
        e.intendente_votos, e.concejales_votos,
        eg.latitude, eg.longitude, eg.localidad
    FROM elecciones_data e
    INNER JOIN escuelas_geocoded eg ON e.escuela = eg.db_school_name
    WHERE eg.latitude IS NOT NULL AND eg.longitude IS NOT NULL
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Agregar columna de alianza
    df['alianza'] = df['partido'].map(PARTY_TO_ALLIANCE).fillna('OTROS')
    
    return df

def create_optimized_map(df, metric='gobernador_votos', show_heatmap=True, show_clustering=True, sample_size=300):
    """Crea mapa optimizado con mejor rendimiento"""
    
    if df.empty:
        st.warning("No hay datos para mostrar")
        return None
    
    # Agregar datos por escuela para reducir puntos
    school_data = df.groupby(['escuela', 'latitude', 'longitude', 'municipio', 'alianza']).agg({
        metric: 'sum',
        'mesa': 'count'
    }).reset_index()
    
    # Limitar puntos para mejor rendimiento
    if len(school_data) > sample_size:
        # Tomar una muestra representativa priorizando escuelas con más votos
        school_data = school_data.nlargest(sample_size, metric)
        st.info(f"ℹ️ Mostrando {sample_size} escuelas principales para optimizar rendimiento")
    
    # Centro del mapa
    center_lat = school_data['latitude'].mean()
    center_lon = school_data['longitude'].mean()
    
    # Crear mapa base optimizado
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=8,
        tiles='CartoDB positron',
        prefer_canvas=True  # Mejora rendimiento
    )
    
    # Agregar heatmap si está habilitado
    if show_heatmap:
        # Datos para heatmap (simplificados)
        heat_data = []
        for _, row in school_data.iterrows():
            if row[metric] > 0:
                intensity = min(1.0, row[metric] / school_data[metric].max())
                heat_data.append([row['latitude'], row['longitude'], intensity])
        
        if heat_data:
            HeatMap(
                heat_data,
                min_opacity=0.2,
                max_zoom=15,
                radius=12,
                blur=8,
                gradient={0.0: 'blue', 0.4: 'lime', 0.7: 'orange', 1.0: 'red'}
            ).add_to(m)
    
    # Agregar marcadores
    if show_clustering:
        # Usar clustering para mejor performance
        marker_cluster = MarkerCluster(
            name="Escuelas Electorales",
            options={'maxClusterRadius': 50, 'spiderfyOnMaxZoom': True}
        )
        
        for _, row in school_data.iterrows():
            # Color por alianza
            alliance_colors = {
                'JUNTOS POR EL CAMBIO': '#FFD700',
                'FRENTE DE TODOS': '#87CEEB', 
                'LA LIBERTAD AVANZA': '#9370DB',
                'LIBERTARIOS': '#8A2BE2',
                'AUTONOMISTAS': '#32CD32',
                'IZQUIERDA': '#DC143C',
                'REGIONALES': '#FF6347',
                'OTROS': '#808080'
            }
            color = alliance_colors.get(row['alianza'], '#808080')
            
            # Tamaño proporcional
            max_size = 20
            min_size = 5
            size = min_size + (max_size - min_size) * (row[metric] / school_data[metric].max())
            
            # Popup simplificado para mejor rendimiento
            popup_text = f"""
            <b>{row['escuela'][:40]}...</b><br>
            <b>Alianza:</b> {row['alianza']}<br>
            <b>Municipio:</b> {row['municipio']}<br>
            <b>Votos:</b> {row[metric]:,}<br>
            <b>Mesas:</b> {row['mesa']}
            """
            
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=size,
                popup=folium.Popup(popup_text, max_width=250),
                color='white',
                weight=1,
                fillColor=color,
                fillOpacity=0.8,
                tooltip=f"{row['alianza']} - {row[metric]:,} votos"
            ).add_to(marker_cluster)
        
        marker_cluster.add_to(m)
    else:
        # Marcadores individuales (menos performante pero más detallado)
        for _, row in school_data.iterrows():
            alliance_colors = {
                'JUNTOS POR EL CAMBIO': '#FFD700',
                'FRENTE DE TODOS': '#87CEEB', 
                'LA LIBERTAD AVANZA': '#9370DB',
                'LIBERTARIOS': '#8A2BE2',
                'AUTONOMISTAS': '#32CD32',
                'IZQUIERDA': '#DC143C',
                'REGIONALES': '#FF6347',
                'OTROS': '#808080'
            }
            color = alliance_colors.get(row['alianza'], '#808080')
            
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=8,
                popup=f"<b>{row['escuela']}</b><br>Votos: {row[metric]:,}",
                color='white',
                weight=1,
                fillColor=color,
                fillOpacity=0.7
            ).add_to(m)
    
    # Agregar leyenda de alianzas
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 200px; height: 200px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:11px; padding: 10px">
    <h4>🤝 Alianzas Políticas</h4>
    <i style="background:#FFD700; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Juntos por el Cambio<br>
    <i style="background:#87CEEB; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Frente de Todos<br>
    <i style="background:#9370DB; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> La Libertad Avanza<br>
    <i style="background:#8A2BE2; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Libertarios<br>
    <i style="background:#32CD32; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Autonomistas<br>
    <i style="background:#DC143C; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Izquierda<br>
    <i style="background:#FF6347; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Regionales<br>
    <i style="background:#808080; width:12px; height:12px; float:left; margin-right:8px; border-radius:50%"></i> Otros
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    # Agregar control de capas
    folium.LayerControl().add_to(m)
    
    return m

def show_alliance_explanation():
    """Muestra explicación detallada del sistema de alianzas"""
    
    st.markdown("## 🤝 ¿Cómo Funcionan las Alianzas Políticas?")
    
    st.markdown("""
    ### 📚 Concepto de Alianzas
    
    Las **alianzas políticas** son agrupaciones de partidos que comparten ideologías similares o estrategias electorales comunes. 
    En esta aplicación, hemos clasificado los **60+ partidos** de Corrientes en **6 alianzas principales** basándose en:
    
    - **Ideología política** (izquierda, centro, derecha)
    - **Estrategias electorales** históricas
    - **Coaliciones formales** declaradas
    - **Afinidades programáticas**
    """)
    
    # Mostrar cada alianza en detalle
    for alliance_name, details in ALLIANCE_EXPLANATIONS.items():
        with st.expander(f"🔍 {alliance_name}", expanded=False):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"**📖 Descripción:** {details['descripcion']}")
                st.markdown(f"**🎯 Ideología:** {details['ideologia']}")
                st.markdown(f"**👥 Líderes:** {details['lider_nacional']}")
                
                st.markdown("**🏛️ Partidos Principales:**")
                for partido in details['partidos_principales']:
                    st.markdown(f"  • {partido}")
            
            with col2:
                # Mostrar color de la alianza
                st.markdown(f"""
                <div style="
                    width: 100px; 
                    height: 50px; 
                    background-color: {details['color']}; 
                    border: 2px solid #333;
                    border-radius: 10px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    color: white;
                    font-weight: bold;
                ">
                    Color
                </div>
                """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("""
    ### 📊 ¿Por Qué Usar Alianzas?
    
    **Ventajas del análisis por alianzas:**
    
    1. **🎯 Simplificación:** Reduce 60+ partidos a 6 grupos manejables
    2. **📈 Tendencias Claras:** Facilita identificar patrones ideológicos
    3. **🗺️ Mapeo Territorial:** Muestra distribución geográfica de corrientes políticas
    4. **⚖️ Comparación:** Permite análisis competitivos entre bloques
    5. **📊 Análisis Estratégico:** Identifica fortalezas y debilidades territoriales
    
    ### 🔄 Metodología de Clasificación
    
    **Proceso de asignación:**
    1. **Investigación** de coaliciones formales declaradas
    2. **Análisis histórico** de alianzas electorales
    3. **Clasificación ideológica** por programa político
    4. **Validación** con referentes locales (cuando disponible)
    5. **Categoría "OTROS"** para partidos no clasificables
    """)
    
    # Estadísticas de clasificación
    st.markdown("### 📊 Estadísticas de Clasificación")
    
    total_parties = sum(len(parties) for parties in POLITICAL_ALLIANCES.values())
    classified_parties = total_parties - len(POLITICAL_ALLIANCES.get('OTROS', []))
    
    col_stat1, col_stat2, col_stat3 = st.columns(3)
    
    with col_stat1:
        st.metric("🏛️ Total Partidos Clasificados", f"{total_parties}")
    
    with col_stat2:
        st.metric("🤝 Alianzas Principales", f"{len(POLITICAL_ALLIANCES)}")
    
    with col_stat3:
        coverage = (classified_parties / total_parties) * 100
        st.metric("📊 Cobertura de Clasificación", f"{coverage:.1f}%")

def main():
    """Función principal optimizada"""
    
    # Header mejorado
    st.markdown("""
    <div style="background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%); padding: 20px; border-radius: 10px; margin-bottom: 20px;">
        <h1 style="color: white; text-align: center; margin: 0;">🗳️ Mapa Electoral Optimizado</h1>
        <p style="color: #e0e6ed; text-align: center; margin: 5px 0 0 0;">Corrientes 2023 - Con Sistema de Alianzas Explicado</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Cargar datos
    with st.spinner("🔄 Cargando datos electorales..."):
        df = load_electoral_data()
    
    if df.empty:
        st.error("❌ No se pudieron cargar los datos electorales")
        return
    
    # Información del dataset
    col_info1, col_info2, col_info3, col_info4 = st.columns(4)
    with col_info1:
        st.metric("📊 Registros", f"{len(df):,}")
    with col_info2:
        st.metric("🏫 Escuelas", f"{df['escuela'].nunique():,}")
    with col_info3:
        st.metric("🤝 Alianzas", f"{df['alianza'].nunique()}")
    with col_info4:
        st.metric("🏛️ Partidos", f"{df['partido'].nunique()}")
    
    # Tabs principales
    tab_map, tab_alliances, tab_analysis = st.tabs([
        "🗺️ Mapa Electoral", 
        "🤝 Explicación de Alianzas", 
        "📊 Análisis Rápido"
    ])
    
    with tab_map:
        # Sidebar para configuración del mapa
        st.sidebar.header("🎛️ Configuración del Mapa")
        
        # Selector de métrica
        metric_options = {
            'gobernador_votos': '👑 Gobernador',
            'senadores_votos': '🏛️ Senadores', 
            'diputados_votos': '👥 Diputados',
            'intendente_votos': '🏢 Intendente',
            'concejales_votos': '🏛️ Concejales'
        }
        
        selected_metric = st.sidebar.selectbox(
            "📊 Métrica a visualizar:",
            options=list(metric_options.keys()),
            format_func=lambda x: metric_options[x],
            index=0
        )
        
        # Filtros
        st.sidebar.subheader("🔍 Filtros")
        
        alianzas_disponibles = sorted(df['alianza'].unique())
        selected_alliances = st.sidebar.multiselect(
            "🤝 Alianzas:",
            options=alianzas_disponibles,
            default=alianzas_disponibles,
            help="Selecciona las alianzas a mostrar en el mapa"
        )
        
        municipios_disponibles = sorted(df['municipio'].unique())
        selected_municipios = st.sidebar.multiselect(
            "🏙️ Municipios:",
            options=municipios_disponibles,
            help="Filtra por municipios específicos (opcional)"
        )
        
        # Configuración de rendimiento
        st.sidebar.subheader("⚡ Rendimiento")
        
        show_heatmap = st.sidebar.checkbox("🔥 Mostrar heatmap", value=True)
        show_clustering = st.sidebar.checkbox("🔄 Usar clustering", value=True)
        
        sample_size = st.sidebar.slider(
            "📍 Máximo de escuelas:",
            min_value=100,
            max_value=500,
            value=300,
            step=50,
            help="Limita puntos para mejor rendimiento"
        )
        
        # Aplicar filtros
        filtered_df = df.copy()
        
        if selected_alliances:
            filtered_df = filtered_df[filtered_df['alianza'].isin(selected_alliances)]
        
        if selected_municipios:
            filtered_df = filtered_df[filtered_df['municipio'].isin(selected_municipios)]
        
        # Crear y mostrar mapa
        st.subheader(f"🗺️ Mapa Electoral - {metric_options[selected_metric]}")
        
        if not filtered_df.empty:
            with st.spinner("🗺️ Generando mapa optimizado..."):
                electoral_map = create_optimized_map(
                    filtered_df, 
                    selected_metric, 
                    show_heatmap, 
                    show_clustering, 
                    sample_size
                )
                
                if electoral_map:
                    # Mostrar mapa con configuración optimizada
                    map_data = st_folium(
                        electoral_map, 
                        width=1000, 
                        height=600,
                        returned_objects=["last_clicked"]
                    )
                    
                    # Información de click
                    if map_data.get('last_clicked'):
                        clicked = map_data['last_clicked']
                        st.info(f"🎯 Última ubicación: Lat {clicked['lat']:.4f}, Lon {clicked['lng']:.4f}")
        else:
            st.warning("⚠️ No hay datos para mostrar con los filtros seleccionados")
        
        # Estadísticas del mapa actual
        if not filtered_df.empty:
            st.subheader("📊 Estadísticas del Mapa Actual")
            
            # Agregar por alianza
            alliance_stats = filtered_df.groupby('alianza')[selected_metric].agg(['sum', 'count', 'mean']).round(0)
            alliance_stats.columns = ['Total Votos', 'Registros', 'Promedio']
            alliance_stats = alliance_stats.sort_values('Total Votos', ascending=False)
            
            st.dataframe(alliance_stats, use_container_width=True)
    
    with tab_alliances:
        show_alliance_explanation()
    
    with tab_analysis:
        st.subheader("📊 Análisis Rápido por Alianzas")
        
        if not df.empty:
            # Gráfico de distribución general
            alliance_totals = df.groupby('alianza')[selected_metric].sum().sort_values(ascending=False)
            
            fig = px.pie(
                values=alliance_totals.values,
                names=alliance_totals.index,
                title=f"Distribución General - {metric_options[selected_metric]}",
                color_discrete_map={
                    'JUNTOS POR EL CAMBIO': '#FFD700',
                    'FRENTE DE TODOS': '#87CEEB',
                    'LA LIBERTAD AVANZA': '#9370DB',
                    'LIBERTARIOS': '#8A2BE2',
                    'AUTONOMISTAS': '#32CD32',
                    'IZQUIERDA': '#DC143C',
                    'REGIONALES': '#FF6347',
                    'OTROS': '#808080'
                }
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Top municipios por alianza
            st.subheader("🏆 Top 5 Municipios por Alianza")
            
            for alliance in alliance_totals.index[:3]:  # Top 3 alianzas
                st.write(f"**{alliance}:**")
                alliance_data = df[df['alianza'] == alliance]
                top_municipios = alliance_data.groupby('municipio')[selected_metric].sum().nlargest(5)
                
                for municipio, votos in top_municipios.items():
                    st.write(f"  • {municipio}: {votos:,} votos")
                st.write("")
    
    # Footer
    st.markdown("---")
    st.markdown("*🚀 Mapa Electoral Optimizado v1.0 | Sistema de Alianzas Explicado*")

if __name__ == "__main__":
    main()