#!/usr/bin/env python3
"""
Análisis completo del desempeño de La Libertad Avanza
Genera reportes detallados y visualizaciones específicas
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Configuración para gráficos
plt.rcParams['font.size'] = 10
plt.rcParams['figure.figsize'] = (15, 10)
sns.set_palette("viridis")

def cargar_datos():
    """Carga los datos de La Libertad Avanza"""
    try:
        df = pd.read_csv('resultados_libertad_avanza_completo.csv')
        print(f"📊 Datos cargados: {len(df)} registros de La Libertad Avanza")
        return df
    except FileNotFoundError:
        print("❌ Error: No se encontró el archivo resultados_libertad_avanza_completo.csv")
        return None

def analizar_por_categoria(df):
    """Análisis estadístico por categoría"""
    print("\n📈 RESUMEN POR CATEGORÍA:")
    print("=" * 80)
    
    resumen = df.groupby('categoria').agg({
        'municipio': 'count',
        'votos_totales': ['sum', 'mean', 'min', 'max'],
        'porcentaje_preciso': ['mean', 'min', 'max'],
        'mesas_participantes': 'sum'
    }).round(4)
    
    # Limpiar nombres de columnas
    resumen.columns = ['Municipios_Participantes', 'Total_Votos', 'Promedio_Votos', 'Min_Votos', 'Max_Votos', 
                       'Promedio_%', 'Min_%', 'Max_%', 'Total_Mesas']
    
    print(resumen)
    
    return resumen

def mejores_performances(df):
    """Identifica las mejores performances de LLA"""
    print("\n🏆 MEJORES PERFORMANCES DE LA LIBERTAD AVANZA:")
    print("=" * 80)
    
    # Top por porcentaje en cada categoría
    for categoria in df['categoria'].unique():
        print(f"\n🔸 {categoria}:")
        top_cat = df[df['categoria'] == categoria].nlargest(5, 'porcentaje_preciso')
        for _, row in top_cat.iterrows():
            print(f"   {row['municipio']}: {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%) - {row['posicion_ranking']}")
    
    return df.groupby('categoria').apply(lambda x: x.nlargest(5, 'porcentaje_preciso')).reset_index(drop=True)

def analizar_competitividad(df):
    """Analiza la competitividad de LLA"""
    print("\n⚔️ ANÁLISIS DE COMPETITIVIDAD:")
    print("=" * 80)
    
    # Contar performances por tipo
    performance_counts = df['performance_analisis'].value_counts()
    print("Performance por categoría:")
    for perf, count in performance_counts.items():
        print(f"   {perf}: {count} casos")
    
    # Posiciones ganadoras
    ganadores = df[df['performance_analisis'] == '🏆 GANADOR']
    segundos = df[df['performance_analisis'] == '🥈 SEGUNDO LUGAR'] 
    terceros = df[df['performance_analisis'] == '🥉 TERCER LUGAR']
    
    print(f"\n🏆 Primeros lugares: {len(ganadores)} casos")
    if len(ganadores) > 0:
        for _, row in ganadores.iterrows():
            print(f"   {row['municipio']} - {row['categoria']}: {row['votos_totales']} votos ({row['porcentaje_preciso']:.2f}%)")
    
    print(f"\n🥈 Segundos lugares: {len(segundos)} casos")
    if len(segundos) > 0:
        for _, row in segundos.head(10).iterrows():
            print(f"   {row['municipio']} - {row['categoria']}: {row['votos_totales']} votos ({row['porcentaje_preciso']:.2f}%)")
    
    return performance_counts

def generar_graficos(df):
    """Genera gráficos específicos de LLA"""
    print("\n📊 Generando gráficos...")
    
    # 1. Gráfico por categoría
    plt.figure(figsize=(15, 8))
    categoria_votos = df.groupby('categoria')['votos_totales'].sum().sort_values(ascending=False)
    categoria_votos.plot(kind='bar', color='orange')
    plt.title('La Libertad Avanza - Total de Votos por Categoría', fontsize=16)
    plt.xlabel('Categoría')
    plt.ylabel('Votos Totales')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig('lla_votos_categoria.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Top municipios por porcentaje
    plt.figure(figsize=(16, 10))
    top_municipios = df.nlargest(20, 'porcentaje_preciso')
    colors = ['red' if x == '🏆 GANADOR' else 'orange' if x == '🥈 SEGUNDO LUGAR' 
              else 'brown' if x == '🥉 TERCER LUGAR' else 'gray' for x in top_municipios['performance_analisis']]
    
    plt.barh(range(len(top_municipios)), top_municipios['porcentaje_preciso'], color=colors)
    plt.yticks(range(len(top_municipios)), 
               [f"{row['municipio']} ({row['categoria']})" for _, row in top_municipios.iterrows()])
    plt.xlabel('Porcentaje (%)')
    plt.title('La Libertad Avanza - Top 20 Mejores Performances', fontsize=16)
    plt.tight_layout()
    plt.savefig('lla_top_performances.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. Distribución de performances
    plt.figure(figsize=(12, 8))
    performance_counts = df['performance_analisis'].value_counts()
    plt.pie(performance_counts.values, labels=performance_counts.index, autopct='%1.1f%%', startangle=90)
    plt.title('La Libertad Avanza - Distribución de Performances', fontsize=16)
    plt.tight_layout()
    plt.savefig('lla_distribucion_performance.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. Mapa de calor por categoría y municipio (top municipios)
    plt.figure(figsize=(18, 12))
    top_munis = df.groupby('municipio')['porcentaje_preciso'].max().nlargest(25).index
    heatmap_data = df[df['municipio'].isin(top_munis)].pivot_table(
        index='municipio', columns='categoria', values='porcentaje_preciso', aggfunc='max'
    )
    sns.heatmap(heatmap_data, annot=True, fmt='.1f', cmap='YlOrRd', cbar_kws={'label': 'Porcentaje (%)'})
    plt.title('La Libertad Avanza - Mapa de Calor: % por Municipio y Categoría (Top 25)', fontsize=16)
    plt.tight_layout()
    plt.savefig('lla_mapa_calor.png', dpi=300, bbox_inches='tight')
    plt.close()

def generar_reporte_html(df, resumen, performances, competitividad):
    """Genera reporte HTML específico de LLA"""
    
    total_votos = df['votos_totales'].sum()
    municipios_participantes = df['municipio'].nunique()
    mejor_performance = df.loc[df['porcentaje_preciso'].idxmax()]
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Análisis La Libertad Avanza - Corrientes 2024</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
            .header {{ background: linear-gradient(135deg, #ff6b35, #f7931e); color: white; padding: 30px; border-radius: 10px; text-align: center; }}
            .stats-box {{ background-color: #fff3cd; border-left: 5px solid #ffc107; padding: 20px; margin: 20px 0; }}
            .success-box {{ background-color: #d4edda; border-left: 5px solid #28a745; padding: 20px; margin: 20px 0; }}
            .warning-box {{ background-color: #f8d7da; border-left: 5px solid #dc3545; padding: 20px; margin: 20px 0; }}
            table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
            th {{ background-color: #ff6b35; color: white; }}
            .chart {{ text-align: center; margin: 30px 0; }}
            .category {{ background-color: #f8f9fa; padding: 15px; margin: 15px 0; border-radius: 5px; }}
            .highlight {{ background-color: #fff3cd; padding: 10px; border-radius: 5px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🗳️ LA LIBERTAD AVANZA</h1>
            <h2>Análisis Electoral Completo - Corrientes 2024</h2>
            <p>Desempeño detallado por municipio y categoría</p>
        </div>
        
        <div class="stats-box">
            <h2>📊 ESTADÍSTICAS GENERALES</h2>
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px;">
                <div>
                    <h3>Total Votos</h3>
                    <p style="font-size: 24px; color: #ff6b35; font-weight: bold;">{total_votos:,}</p>
                </div>
                <div>
                    <h3>Municipios Participantes</h3>
                    <p style="font-size: 24px; color: #ff6b35; font-weight: bold;">{municipios_participantes}</p>
                </div>
                <div>
                    <h3>Mejor Performance</h3>
                    <p style="font-size: 16px; color: #ff6b35; font-weight: bold;">{mejor_performance['municipio']}<br>
                    {mejor_performance['categoria']}<br>
                    {mejor_performance['porcentaje_preciso']:.2f}%</p>
                </div>
            </div>
        </div>
        
        <div class="success-box">
            <h2>🏆 LOGROS DESTACADOS</h2>
    """
    
    # Agregar ganadores
    ganadores = df[df['performance_analisis'] == '🏆 GANADOR']
    if len(ganadores) > 0:
        html_content += f"<h3>🏆 Primeros Lugares: {len(ganadores)}</h3><ul>"
        for _, row in ganadores.iterrows():
            html_content += f"<li><strong>{row['municipio']}</strong> - {row['categoria']}: {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%)</li>"
        html_content += "</ul>"
    
    # Agregar segundos lugares
    segundos = df[df['performance_analisis'] == '🥈 SEGUNDO LUGAR']
    if len(segundos) > 0:
        html_content += f"<h3>🥈 Segundos Lugares: {len(segundos)}</h3><ul>"
        for _, row in segundos.head(10).iterrows():
            html_content += f"<li><strong>{row['municipio']}</strong> - {row['categoria']}: {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%)</li>"
        html_content += "</ul>"
    
    html_content += """
        </div>
        
        <div class="category">
            <h2>📈 DESEMPEÑO POR CATEGORÍA</h2>
            <table>
                <tr>
                    <th>Categoría</th>
                    <th>Municipios</th>
                    <th>Total Votos</th>
                    <th>Promedio %</th>
                    <th>Mejor %</th>
                    <th>Evaluación</th>
                </tr>
    """
    
    for categoria in df['categoria'].unique():
        cat_data = df[df['categoria'] == categoria]
        html_content += f"""
                <tr>
                    <td><strong>{categoria}</strong></td>
                    <td>{len(cat_data)}</td>
                    <td>{cat_data['votos_totales'].sum():,}</td>
                    <td>{cat_data['porcentaje_preciso'].mean():.2f}%</td>
                    <td>{cat_data['porcentaje_preciso'].max():.2f}%</td>
                    <td>
                        {'🟢 Fuerte' if cat_data['porcentaje_preciso'].mean() > 5 else 
                         '🟡 Moderado' if cat_data['porcentaje_preciso'].mean() > 2 else '🔴 Débil'}
                    </td>
                </tr>
        """
    
    html_content += """
            </table>
        </div>
        
        <div class="chart">
            <h2>📊 VISUALIZACIONES</h2>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0;">
                <div>
                    <h3>Votos por Categoría</h3>
                    <img src="lla_votos_categoria.png" alt="Votos por Categoría" style="width: 100%; max-width: 600px;">
                </div>
                <div>
                    <h3>Distribución de Performances</h3>
                    <img src="lla_distribucion_performance.png" alt="Distribución Performance" style="width: 100%; max-width: 600px;">
                </div>
            </div>
            
            <div style="margin: 20px 0;">
                <h3>Top 20 Mejores Performances</h3>
                <img src="lla_top_performances.png" alt="Top Performances" style="width: 100%; max-width: 900px;">
            </div>
            
            <div style="margin: 20px 0;">
                <h3>Mapa de Calor por Municipio y Categoría</h3>
                <img src="lla_mapa_calor.png" alt="Mapa de Calor" style="width: 100%; max-width: 1000px;">
            </div>
        </div>
        
        <div class="warning-box">
            <h2>⚠️ ÁREAS DE MEJORA</h2>
    """
    
    # Áreas débiles
    debiles = df[df['porcentaje_preciso'] < 2.0]
    html_content += f"<p><strong>Performances por debajo del 2%:</strong> {len(debiles)} casos</p>"
    
    sin_candidatos = df[df['numero_candidatos'] == 0]
    html_content += f"<p><strong>Sin candidatos registrados:</strong> {len(sin_candidatos)} casos</p>"
    
    html_content += """
        </div>
        
        <div style="background-color: #f8f9fa; padding: 20px; margin: 30px 0; border-radius: 5px;">
            <h2>🔍 ARCHIVOS GENERADOS</h2>
            <ul>
                <li><strong>resultados_libertad_avanza_completo.csv:</strong> Datos completos (332 registros)</li>
                <li><strong>lla_votos_categoria.png:</strong> Gráfico de votos por categoría</li>
                <li><strong>lla_top_performances.png:</strong> Top 20 mejores performances</li>
                <li><strong>lla_distribucion_performance.png:</strong> Distribución de performances</li>
                <li><strong>lla_mapa_calor.png:</strong> Mapa de calor por municipio y categoría</li>
            </ul>
        </div>
        
        <footer style="text-align: center; margin-top: 50px; padding: 20px; background-color: #f8f9fa;">
            <p>📊 Análisis generado automáticamente | La Libertad Avanza - Corrientes 2024</p>
        </footer>
    </body>
    </html>
    """
    
    with open('reporte_libertad_avanza_completo.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("✅ Reporte HTML generado: reporte_libertad_avanza_completo.html")

def main():
    print("🚀 ANALIZANDO LA LIBERTAD AVANZA...")
    print("=" * 80)
    
    # Cargar datos
    df = cargar_datos()
    if df is None:
        return
    
    # Análisis estadístico
    resumen = analizar_por_categoria(df)
    performances = mejores_performances(df)
    competitividad = analizar_competitividad(df)
    
    # Generar gráficos
    generar_graficos(df)
    
    # Generar reporte HTML
    generar_reporte_html(df, resumen, performances, competitividad)
    
    print("\n✅ ANÁLISIS COMPLETADO")
    print("📂 Archivos generados:")
    print("   - reporte_libertad_avanza_completo.html (reporte interactivo)")
    print("   - lla_votos_categoria.png")
    print("   - lla_top_performances.png") 
    print("   - lla_distribucion_performance.png")
    print("   - lla_mapa_calor.png")
    print(f"\n📊 RESUMEN EJECUTIVO:")
    print(f"   • Total votos: {df['votos_totales'].sum():,}")
    print(f"   • Municipios: {df['municipio'].nunique()}")
    print(f"   • Mejor performance: {df.loc[df['porcentaje_preciso'].idxmax(), 'municipio']} ({df['porcentaje_preciso'].max():.2f}%)")
    print(f"   • Primeros lugares: {len(df[df['performance_analisis'] == '🏆 GANADOR'])}")
    print(f"   • Segundos lugares: {len(df[df['performance_analisis'] == '🥈 SEGUNDO LUGAR'])}")

if __name__ == "__main__":
    main()