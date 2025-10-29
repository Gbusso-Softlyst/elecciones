import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sqlite3
import folium
from streamlit_folium import st_folium
import numpy as np
from scipy.spatial import ConvexHull
from scipy import stats
import json
from folium.plugins import HeatMap, MarkerCluster
import seaborn as sns
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime

# Configuración de la página
st.set_page_config(
    page_title="Electoral Analytics Pro - Corrientes",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Mapeo de partidos a alianzas (expandido)
POLITICAL_ALLIANCES = {
    "JUNTOS POR EL CAMBIO": [
        "ACCIÓN POR LA REPÚBLICA (44)", "PROPUESTA REPUBLICANA (26)", 
        "UNIÓN CÍVICA RADICAL (23)", "COALICIÓN CÍVICA ARI (17)",
        "PRO - PROPUESTA REPUBLICANA (64)", "UNIÓN CÍVICA RADICAL (3)"
    ],
    "FRENTE DE TODOS": [
        "JUSTICIALISTA (2)", "FRENTE PARA LA VICTORIA (11)", 
        "UNIDAD CIUDADANA (16)", "KOLINA (192)"
    ],
    "FUERZAS DEL CIELO": [
        "LA LIBERTAD AVANZA (196)", "REPUBLICANOS UNIDOS (54)",
        "LIBERTARIO (65)"
    ],
    "AUTONOMISTAS": [
        "AUTONOMISTA (52)", "LIBERAL (51)", "LIBERAL DE CORRIENTES (39)"
    ],
    "IZQUIERDA": [
        "FRENTE DE IZQUIERDA Y DE TRABAJADORES - UNIDAD (2)",
        "MOVIMIENTO SOCIALISTA DE LOS TRABAJADORES (18)",
        "ACCIÓN POPULAR DE LOS TRABAJADORES (34)", "COMUNISTA (12)"
    ],
    "REGIONALES": [
        "ACCIÓN POR CORRIENTES (14)", "ENCUENTRO VECINAL CORRIENTES (4)",
        "CAMBIO POPULAR (19)", "AUTONOMISTA (52)"
    ]
}

# Crear mapeo reverso
PARTY_TO_ALLIANCE = {}
for alliance, parties in POLITICAL_ALLIANCES.items():
    for party in parties:
        PARTY_TO_ALLIANCE[party] = alliance

@st.cache_data
def load_electoral_data():
    """Carga datos electorales optimizada"""
    conn = sqlite3.connect('elecciones_corrientes.db')
    
    query = """
    SELECT 
        e.mesa, e.municipio, e.circuito, e.escuela, e.partido,
        e.gobernador_votos, e.gobernador_porcentaje,
        e.senadores_votos, e.senadores_porcentaje,
        e.diputados_votos, e.diputados_porcentaje,
        e.intendente_votos, e.intendente_porcentaje,
        e.concejales_votos, e.concejales_porcentaje,
        eg.latitude, eg.longitude, eg.localidad, eg.domicilio
    FROM elecciones_data e
    INNER JOIN escuelas_geocoded eg ON e.escuela = eg.db_school_name
    WHERE eg.latitude IS NOT NULL AND eg.longitude IS NOT NULL
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Agregar columnas calculadas
    df['alianza'] = df['partido'].map(PARTY_TO_ALLIANCE).fillna('OTROS')
    df['total_votos'] = df['gobernador_votos'] + df['senadores_votos'] + df['diputados_votos']
    df['participacion'] = df['total_votos'] / df['total_votos'].max() * 100
    
    return df

def calculate_competitiveness_index(df, metric):
    """Calcula índice de competitividad por escuela"""
    school_data = df.groupby(['escuela', 'latitude', 'longitude'])[metric].agg(['sum', 'std', 'count']).reset_index()
    
    # Índice basado en desviación estándar (mayor std = más competitivo)
    school_data['competitiveness'] = school_data['std'] / (school_data['sum'] + 1) * 100
    school_data['competitiveness'] = school_data['competitiveness'].fillna(0)
    
    return school_data

def create_comparison_analysis(df, alliance1, alliance2, metric):
    """Crea análisis comparativo entre dos alianzas"""
    
    # Filtrar datos por alianzas
    df_a1 = df[df['alianza'] == alliance1].groupby(['escuela', 'latitude', 'longitude'])[metric].sum().reset_index()
    df_a2 = df[df['alianza'] == alliance2].groupby(['escuela', 'latitude', 'longitude'])[metric].sum().reset_index()
    
    # Merge para comparación
    comparison = pd.merge(df_a1, df_a2, on=['escuela', 'latitude', 'longitude'], 
                         how='outer', suffixes=('_a1', '_a2')).fillna(0)
    
    # Calcular diferencias y ratios
    comparison['diferencia'] = comparison[f'{metric}_a1'] - comparison[f'{metric}_a2']
    comparison['ratio'] = np.where(comparison[f'{metric}_a2'] > 0, 
                                  comparison[f'{metric}_a1'] / comparison[f'{metric}_a2'], 
                                  comparison[f'{metric}_a1'])
    comparison['ganador'] = np.where(comparison['diferencia'] > 0, alliance1, alliance2)
    comparison['margen'] = abs(comparison['diferencia'])
    
    return comparison

def create_advanced_heatmap(df, metric, use_clustering=True):
    """Crea heatmap avanzado con clustering opcional"""
    
    if df.empty:
        return None
    
    center_lat = df['latitude'].mean()
    center_lon = df['longitude'].mean()
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=8,
        tiles='CartoDB positron'
    )
    
    if use_clustering:
        # Usar MarkerCluster para agrupación inteligente
        marker_cluster = MarkerCluster(
            name="Clustering de Escuelas",
            options={
                'spiderfyOnMaxZoom': True,
                'showCoverageOnHover': False,
                'zoomToBoundsOnClick': True
            }
        )
        
        for _, row in df.iterrows():
            # Color basado en valor
            value = row[metric]
            max_val = df[metric].max()
            intensity = value / max_val if max_val > 0 else 0
            
            color = 'red' if intensity > 0.7 else 'orange' if intensity > 0.4 else 'green'
            
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=max(5, min(15, value / max(1, max_val / 15))),
                popup=f"<b>{row['escuela']}</b><br>Votos: {value:,}",
                color='white',
                weight=2,
                fillColor=color,
                fillOpacity=0.7
            ).add_to(marker_cluster)
        
        marker_cluster.add_to(m)
    
    # Agregar heatmap de densidad
    heat_data = [[row['latitude'], row['longitude'], row[metric]] for _, row in df.iterrows()]
    
    HeatMap(
        heat_data,
        min_opacity=0.3,
        max_zoom=18,
        radius=20,
        blur=15,
        gradient={0.0: 'blue', 0.3: 'cyan', 0.5: 'lime', 0.7: 'yellow', 1.0: 'red'}
    ).add_to(m)
    
    folium.LayerControl().add_to(m)
    
    return m

def create_comprehensive_charts(df, metric):
    """Crea conjunto completo de gráficos analíticos"""
    
    # 1. Gráfico de correlación entre cargos
    metrics = ['gobernador_votos', 'senadores_votos', 'diputados_votos', 'intendente_votos']
    correlation_data = df.groupby('escuela')[metrics].sum()
    
    # Crear matriz de correlación
    corr_matrix = correlation_data.corr()
    
    fig_corr = px.imshow(
        corr_matrix,
        title="Matriz de Correlación entre Cargos Electorales",
        color_continuous_scale='RdBu_r',
        aspect="auto"
    )
    
    # 2. Scatter plot: Participación vs Performance
    school_agg = df.groupby(['escuela', 'municipio', 'alianza']).agg({
        metric: 'sum',
        'total_votos': 'sum'
    }).reset_index()
    
    fig_scatter = px.scatter(
        school_agg,
        x='total_votos',
        y=metric,
        color='alianza',
        size=metric,
        hover_data=['escuela', 'municipio'],
        title=f"Relación: Total Votos vs {metric.replace('_', ' ').title()}",
        labels={
            'total_votos': 'Total de Votos',
            metric: metric.replace('_', ' ').title()
        }
    )
    
    # 3. Gráfico de barras apiladas por municipio
    municipio_alianza = df.groupby(['municipio', 'alianza'])[metric].sum().reset_index()
    
    fig_stacked = px.bar(
        municipio_alianza,
        x='municipio',
        y=metric,
        color='alianza',
        title=f"Distribución por Municipio y Alianza - {metric.replace('_', ' ').title()}",
        labels={metric: 'Votos'}
    )
    fig_stacked.update_layout(xaxis_tickangle=45)
    
    # 4. Box plot de distribución por alianza
    fig_box = px.box(
        df,
        x='alianza',
        y=metric,
        title=f"Distribución de Votos por Alianza - {metric.replace('_', ' ').title()}",
        labels={metric: 'Votos por Registro'}
    )
    fig_box.update_layout(xaxis_tickangle=45)
    
    return fig_corr, fig_scatter, fig_stacked, fig_box

def calculate_kpis(df, metric):
    """Calcula KPIs avanzados"""
    
    kpis = {}
    
    # KPIs básicos
    kpis['total_votos'] = df[metric].sum()
    kpis['promedio_escuela'] = df.groupby('escuela')[metric].sum().mean()
    kpis['mediana_escuela'] = df.groupby('escuela')[metric].sum().median()
    kpis['total_escuelas'] = df['escuela'].nunique()
    kpis['total_circuitos'] = df['circuito'].nunique()
    
    # KPIs de competitividad
    school_totals = df.groupby('escuela')[metric].sum()
    kpis['coef_variacion'] = school_totals.std() / school_totals.mean() * 100
    kpis['escuelas_alta_participacion'] = len(school_totals[school_totals > school_totals.quantile(0.8)])
    
    # KPIs por alianza
    alianza_totals = df.groupby('alianza')[metric].sum().sort_values(ascending=False)
    kpis['alianza_dominante'] = alianza_totals.index[0]
    kpis['porcentaje_dominante'] = alianza_totals.iloc[0] / alianza_totals.sum() * 100
    
    # Índice de Fragmentación (HHI - Herfindahl-Hirschman Index)
    market_shares = alianza_totals / alianza_totals.sum()
    kpis['indice_fragmentacion'] = (market_shares ** 2).sum()
    kpis['fragmentacion_label'] = 'Alta' if kpis['indice_fragmentacion'] < 0.25 else 'Media' if kpis['indice_fragmentacion'] < 0.5 else 'Baja'
    
    return kpis

def export_data(df, format_type, filename):
    """Exporta datos en diferentes formatos"""
    
    if format_type == 'CSV':
        csv = df.to_csv(index=False)
        b64 = base64.b64encode(csv.encode()).decode()
        href = f'<a href="data:file/csv;base64,{b64}" download="{filename}.csv">Descargar CSV</a>'
        return href
    
    elif format_type == 'Excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Datos Electorales')
        
        b64 = base64.b64encode(output.getvalue()).decode()
        href = f'<a href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64}" download="{filename}.xlsx">Descargar Excel</a>'
        return href
    
    elif format_type == 'JSON':
        json_str = df.to_json(orient='records', indent=2)
        b64 = base64.b64encode(json_str.encode()).decode()
        href = f'<a href="data:file/json;base64,{b64}" download="{filename}.json">Descargar JSON</a>'
        return href

def main():
    """Función principal de Electoral Analytics Pro"""
    
    # Header con estilo
    st.markdown("""
    <div style="background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%); padding: 20px; border-radius: 10px; margin-bottom: 20px;">
        <h1 style="color: white; text-align: center; margin: 0;">📊 Electoral Analytics Pro</h1>
        <p style="color: #e0e6ed; text-align: center; margin: 5px 0 0 0;">Análisis Electoral Avanzado - Corrientes 2023</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Cargar datos
    with st.spinner("🔄 Cargando y procesando datos electorales..."):
        df = load_electoral_data()
    
    if df.empty:
        st.error("❌ No se pudieron cargar los datos electorales")
        return
    
    # Información del dataset
    col_info1, col_info2, col_info3, col_info4 = st.columns(4)
    with col_info1:
        st.metric("📊 Total Registros", f"{len(df):,}")
    with col_info2:
        st.metric("🏫 Escuelas", f"{df['escuela'].nunique():,}")
    with col_info3:
        st.metric("🤝 Alianzas", f"{df['alianza'].nunique()}")
    with col_info4:
        st.metric("🔘 Circuitos", f"{df['circuito'].nunique()}")
    
    # Sidebar con configuración avanzada
    st.sidebar.header("⚙️ Configuración Analytics")
    
    # Tabs en sidebar
    tab_analysis, tab_comparison, tab_export = st.sidebar.tabs(["📊 Análisis", "⚖️ Comparación", "💾 Exportar"])
    
    with tab_analysis:
        # Selector de métrica principal
        st.subheader("📈 Métrica Principal")
        metric_options = {
            'gobernador_votos': '👑 Gobernador',
            'senadores_votos': '🏛️ Senadores', 
            'diputados_votos': '👥 Diputados',
            'intendente_votos': '🏢 Intendente',
            'concejales_votos': '🏛️ Concejales',
            'total_votos': '📊 Total Acumulado'
        }
        
        selected_metric = st.selectbox(
            "Selecciona métrica:",
            options=list(metric_options.keys()),
            format_func=lambda x: metric_options[x],
            index=0
        )
        
        # Filtros principales
        st.subheader("🔍 Filtros")
        
        alianzas_disponibles = sorted(df['alianza'].unique())
        selected_alliances = st.multiselect(
            "Alianzas:",
            options=alianzas_disponibles,
            default=alianzas_disponibles[:4]
        )
        
        municipios_disponibles = sorted(df['municipio'].unique())
        selected_municipios = st.multiselect(
            "Municipios:",
            options=municipios_disponibles,
            default=municipios_disponibles[:5]
        )
        
        # Opciones de visualización
        st.subheader("🎨 Visualización")
        
        show_clustering = st.checkbox("🔄 Clustering inteligente", value=True)
        show_heatmap = st.checkbox("🔥 Heatmap avanzado", value=True)
        show_analytics = st.checkbox("📊 Gráficos analíticos", value=True)
    
    with tab_comparison:
        st.subheader("⚖️ Análisis Comparativo")
        
        alliance_list = list(df['alianza'].unique())
        
        alliance_a = st.selectbox(
            "Alianza A:",
            options=alliance_list,
            index=0
        )
        
        alliance_b = st.selectbox(
            "Alianza B:",
            options=alliance_list,
            index=1 if len(alliance_list) > 1 else 0
        )
        
        comparison_metric = st.selectbox(
            "Métrica de comparación:",
            options=list(metric_options.keys()),
            format_func=lambda x: metric_options[x]
        )
        
        run_comparison = st.button("🔄 Ejecutar Comparación")
    
    with tab_export:
        st.subheader("💾 Exportación de Datos")
        
        export_format = st.selectbox(
            "Formato:",
            options=['CSV', 'Excel', 'JSON']
        )
        
        export_scope = st.selectbox(
            "Alcance:",
            options=['Datos Filtrados', 'Datos Completos', 'Solo KPIs']
        )
        
        if st.button("📥 Generar Descarga"):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"electoral_data_{timestamp}"
            
            if export_scope == 'Datos Completos':
                export_df = df
            else:
                # Aplicar filtros para exportación
                export_df = df.copy()
                if selected_alliances:
                    export_df = export_df[export_df['alianza'].isin(selected_alliances)]
                if selected_municipios:
                    export_df = export_df[export_df['municipio'].isin(selected_municipios)]
            
            download_link = export_data(export_df, export_format, filename)
            st.markdown(download_link, unsafe_allow_html=True)
    
    # Aplicar filtros
    filtered_df = df.copy()
    if selected_alliances:
        filtered_df = filtered_df[filtered_df['alianza'].isin(selected_alliances)]
    if selected_municipios:
        filtered_df = filtered_df[filtered_df['municipio'].isin(selected_municipios)]
    
    # Layout principal con tabs
    main_tab1, main_tab2, main_tab3, main_tab4 = st.tabs([
        "🗺️ Mapa Avanzado", 
        "📊 Analytics", 
        "⚖️ Comparativas", 
        "🎯 KPIs"
    ])
    
    with main_tab1:
        st.subheader(f"🗺️ Mapa Electoral Avanzado - {metric_options[selected_metric]}")
        
        if not filtered_df.empty:
            # Agregar datos por escuela para el mapa
            map_data = filtered_df.groupby(['escuela', 'latitude', 'longitude', 'municipio', 'alianza']).agg({
                selected_metric: 'sum',
                'total_votos': 'sum'
            }).reset_index()
            
            if show_heatmap:
                electoral_map = create_advanced_heatmap(map_data, selected_metric, show_clustering)
                if electoral_map:
                    st_folium(electoral_map, width=1000, height=600)
            else:
                st.info("🔥 Heatmap deshabilitado. Actívalo en la configuración.")
        else:
            st.warning("⚠️ No hay datos para mostrar con los filtros seleccionados")
    
    with main_tab2:
        st.subheader("📊 Análisis Estadístico Avanzado")
        
        if show_analytics and not filtered_df.empty:
            # Crear gráficos comprehensivos
            fig_corr, fig_scatter, fig_stacked, fig_box = create_comprehensive_charts(filtered_df, selected_metric)
            
            # Layout de gráficos
            chart_col1, chart_col2 = st.columns(2)
            
            with chart_col1:
                st.plotly_chart(fig_corr, use_container_width=True)
                st.plotly_chart(fig_stacked, use_container_width=True)
            
            with chart_col2:
                st.plotly_chart(fig_scatter, use_container_width=True)
                st.plotly_chart(fig_box, use_container_width=True)
        else:
            st.info("📊 Activa los gráficos analíticos en la configuración para ver este contenido.")
    
    with main_tab3:
        st.subheader("⚖️ Análisis Comparativo entre Alianzas")
        
        if 'run_comparison' in locals() and run_comparison:
            if alliance_a != alliance_b:
                with st.spinner("🔄 Generando análisis comparativo..."):
                    comparison_data = create_comparison_analysis(df, alliance_a, alliance_b, comparison_metric)
                
                if not comparison_data.empty:
                    col_comp1, col_comp2 = st.columns(2)
                    
                    with col_comp1:
                        # Métricas de comparación
                        total_a = comparison_data[f'{comparison_metric}_a1'].sum()
                        total_b = comparison_data[f'{comparison_metric}_a2'].sum()
                        diff = total_a - total_b
                        
                        st.metric(f"🔵 {alliance_a}", f"{total_a:,}", f"{diff:+,}")
                        st.metric(f"🔴 {alliance_b}", f"{total_b:,}")
                        
                        # Escuelas ganadas
                        ganadas_a = len(comparison_data[comparison_data['ganador'] == alliance_a])
                        ganadas_b = len(comparison_data[comparison_data['ganador'] == alliance_b])
                        
                        st.write("**Escuelas Dominantes:**")
                        st.write(f"🔵 {alliance_a}: {ganadas_a} escuelas")
                        st.write(f"🔴 {alliance_b}: {ganadas_b} escuelas")
                    
                    with col_comp2:
                        # Gráfico de diferencias
                        fig_diff = px.histogram(
                            comparison_data,
                            x='diferencia',
                            title=f"Distribución de Diferencias: {alliance_a} vs {alliance_b}",
                            labels={'diferencia': 'Diferencia de Votos', 'count': 'Número de Escuelas'}
                        )
                        st.plotly_chart(fig_diff, use_container_width=True)
                    
                    # Mapa de comparación
                    st.subheader("🗺️ Mapa de Dominancia")
                    
                    # Crear mapa comparativo
                    m_comp = folium.Map(
                        location=[comparison_data['latitude'].mean(), comparison_data['longitude'].mean()],
                        zoom_start=8
                    )
                    
                    for _, row in comparison_data.iterrows():
                        color = 'blue' if row['ganador'] == alliance_a else 'red'
                        folium.CircleMarker(
                            location=[row['latitude'], row['longitude']],
                            radius=max(5, min(15, row['margen'] / comparison_data['margen'].max() * 15)),
                            popup=f"<b>{row['escuela']}</b><br>Ganador: {row['ganador']}<br>Margen: {row['margen']:,}",
                            color='white',
                            weight=2,
                            fillColor=color,
                            fillOpacity=0.7
                        ).add_to(m_comp)
                    
                    st_folium(m_comp, width=1000, height=400)
                else:
                    st.warning("⚠️ No se encontraron datos para la comparación")
            else:
                st.error("❌ Selecciona dos alianzas diferentes para comparar")
    
    with main_tab4:
        st.subheader("🎯 KPIs y Métricas de Performance")
        
        # Calcular KPIs
        kpis = calculate_kpis(filtered_df, selected_metric)
        
        # Mostrar KPIs en formato dashboard
        kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
        
        with kpi_col1:
            st.metric("📊 Total Votos", f"{kpis['total_votos']:,}")
            st.metric("🏫 Total Escuelas", f"{kpis['total_escuelas']:,}")
        
        with kpi_col2:
            st.metric("📈 Promedio/Escuela", f"{kpis['promedio_escuela']:,.0f}")
            st.metric("📍 Mediana/Escuela", f"{kpis['mediana_escuela']:,.0f}")
        
        with kpi_col3:
            st.metric("📊 Coef. Variación", f"{kpis['coef_variacion']:.1f}%")
            st.metric("🔘 Total Circuitos", f"{kpis['total_circuitos']:,}")
        
        with kpi_col4:
            st.metric("🏆 Alianza Dominante", kpis['alianza_dominante'])
            st.metric("📊 % Dominancia", f"{kpis['porcentaje_dominante']:.1f}%")
        
        # Métricas avanzadas
        st.subheader("📊 Métricas Avanzadas")
        
        adv_col1, adv_col2 = st.columns(2)
        
        with adv_col1:
            st.write("**Índice de Fragmentación (HHI):**")
            st.write(f"Valor: {kpis['indice_fragmentacion']:.3f}")
            st.write(f"Nivel: {kpis['fragmentacion_label']}")
            
            st.write("**Escuelas Alta Participación:**")
            st.write(f"{kpis['escuelas_alta_participacion']} escuelas (Top 20%)")
        
        with adv_col2:
            # Gráfico de distribución de alianzas
            alianza_dist = filtered_df.groupby('alianza')[selected_metric].sum().sort_values(ascending=True)
            
            fig_kpi = px.bar(
                x=alianza_dist.values,
                y=alianza_dist.index,
                orientation='h',
                title="Distribución por Alianza",
                labels={'x': 'Votos', 'y': 'Alianza'}
            )
            st.plotly_chart(fig_kpi, use_container_width=True)
    
    # Footer con información técnica
    st.markdown("---")
    with st.expander("ℹ️ Información Técnica Pro"):
        tech_col1, tech_col2 = st.columns(2)
        
        with tech_col1:
            st.markdown("""
            **🚀 Características Pro:**
            - ✅ Analytics avanzados con 4 tipos de gráficos
            - ✅ Comparación head-to-head entre alianzas
            - ✅ KPIs y métricas de competitividad
            - ✅ Exportación en múltiples formatos
            - ✅ Clustering inteligente en mapas
            - ✅ Índices de fragmentación electoral
            """)
        
        with tech_col2:
            st.markdown(f"""
            **📊 Estado del análisis:**
            - **Registros procesados:** {len(filtered_df):,}
            - **Alianzas analizadas:** {filtered_df['alianza'].nunique()}
            - **Municipios incluidos:** {filtered_df['municipio'].nunique()}
            - **Métrica activa:** {metric_options[selected_metric]}
            - **Versión:** Electoral Analytics Pro v3.0
            - **Última actualización:** {datetime.now().strftime("%d/%m/%Y %H:%M")}
            """)
    
    st.markdown("---")
    st.markdown("*🚀 Electoral Analytics Pro v3.0 | Analytics Avanzados + Comparativas + KPIs*")

if __name__ == "__main__":
    main()