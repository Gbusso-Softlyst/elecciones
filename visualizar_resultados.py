#!/usr/bin/env python3
"""
Script para visualizar los resultados electorales de Corrientes
Genera gráficos y reportes basados en los datos extraídos
"""

import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Configuración para gráficos en español
plt.rcParams['font.size'] = 10
plt.rcParams['figure.figsize'] = (12, 8)
sns.set_palette("husl")

def conectar_db():
    """Conecta a la base de datos SQLite"""
    return sqlite3.connect('elecciones_corrientes.db')

def cargar_datos_resumen():
    """Carga los datos del resumen por municipio"""
    try:
        df = pd.read_csv('resumen_top3_por_municipio.csv')
        return df
    except FileNotFoundError:
        print("Error: No se encontró el archivo resumen_top3_por_municipio.csv")
        return None

def cargar_datos_detallados():
    """Carga los datos detallados de candidatos"""
    try:
        df = pd.read_csv('resultados_candidatos_detallados.csv')
        return df
    except FileNotFoundError:
        print("Error: No se encontró el archivo resultados_candidatos_detallados.csv")
        return None

def generar_grafico_top_alianzas_gobernador(df):
    """Genera gráfico de las principales alianzas para gobernador a nivel provincial"""
    df_gob = df[df['categoria'] == 'GOBERNADOR'].copy()
    
    # Extraer el nombre de la alianza sin el número
    df_gob['alianza_limpia'] = df_gob['posicion_alianza'].str.extract(r'\d+° - (.+)')[0]
    
    # Agrupar por alianza y sumar votos
    alianzas_gob = df_gob.groupby('alianza_limpia')['votos_totales'].sum().sort_values(ascending=False)
    
    plt.figure(figsize=(14, 8))
    alianzas_gob.head(10).plot(kind='bar')
    plt.title('Top 10 Alianzas - Votos para Gobernador (Suma de todos los municipios)', fontsize=14)
    plt.xlabel('Alianzas/Partidos')
    plt.ylabel('Votos Totales')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig('grafico_gobernador_top_alianzas.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return alianzas_gob

def generar_grafico_municipios_competitivos(df):
    """Genera gráfico de municipios más competitivos (menor diferencia entre 1° y 2°)"""
    df_int = df[df['categoria'] == 'INTENDENTE'].copy()
    
    # Calcular competitividad por municipio
    competitividad = []
    for municipio in df_int['municipio'].unique():
        datos_mun = df_int[df_int['municipio'] == municipio].sort_values('votos_totales', ascending=False)
        if len(datos_mun) >= 2:
            primero = datos_mun.iloc[0]['votos_totales']
            segundo = datos_mun.iloc[1]['votos_totales']
            diferencia = primero - segundo
            porcentaje_diff = (diferencia / primero) * 100
            competitividad.append({
                'municipio': municipio,
                'diferencia_votos': diferencia,
                'porcentaje_diferencia': porcentaje_diff,
                'primero': datos_mun.iloc[0]['posicion_alianza'],
                'segundo': datos_mun.iloc[1]['posicion_alianza'],
                'votos_primero': primero,
                'votos_segundo': segundo
            })
    
    df_comp = pd.DataFrame(competitividad).sort_values('porcentaje_diferencia')
    
    plt.figure(figsize=(14, 10))
    municipios_comp = df_comp.head(15)
    y_pos = range(len(municipios_comp))
    
    plt.barh(y_pos, municipios_comp['porcentaje_diferencia'])
    plt.yticks(y_pos, municipios_comp['municipio'])
    plt.xlabel('Diferencia porcentual entre 1° y 2° lugar (%)')
    plt.title('15 Municipios Más Competitivos - Elección a Intendente', fontsize=14)
    plt.tight_layout()
    plt.savefig('grafico_municipios_competitivos.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    return df_comp

def generar_reporte_estadisticas():
    """Genera un reporte con estadísticas generales"""
    conn = conectar_db()
    
    estadisticas = {}
    
    # Total de municipios
    municipios = pd.read_sql("SELECT COUNT(DISTINCT municipio) as total FROM elecciones_data", conn)
    estadisticas['total_municipios'] = municipios.iloc[0]['total']
    
    # Total de alianzas/partidos
    partidos = pd.read_sql("SELECT COUNT(DISTINCT partido) as total FROM elecciones_data WHERE partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')", conn)
    estadisticas['total_partidos'] = partidos.iloc[0]['total']
    
    # Total de votos por categoría
    for categoria in ['gobernador', 'senadores', 'diputados', 'intendente', 'concejales']:
        query = f"SELECT SUM({categoria}_votos) as total FROM elecciones_data WHERE {categoria}_votos > 0"
        resultado = pd.read_sql(query, conn)
        estadisticas[f'votos_{categoria}'] = resultado.iloc[0]['total']
    
    # Total de candidatos registrados
    candidatos = pd.read_sql("SELECT COUNT(*) as total FROM candidatos", conn)
    estadisticas['total_candidatos'] = candidatos.iloc[0]['total']
    
    conn.close()
    
    return estadisticas

def generar_reporte_html(df_resumen, df_detallado, estadisticas, alianzas_gob, municipios_comp):
    """Genera un reporte HTML completo"""
    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Reporte Electoral - Corrientes 2024</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
            .header {{ background-color: #2c3e50; color: white; padding: 20px; border-radius: 5px; }}
            .stats {{ background-color: #ecf0f1; padding: 15px; margin: 20px 0; border-radius: 5px; }}
            .section {{ margin: 30px 0; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #3498db; color: white; }}
            .chart {{ text-align: center; margin: 20px 0; }}
            .top-3 {{ background-color: #f8f9fa; padding: 10px; border-left: 4px solid #007bff; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>📊 Reporte Electoral - Corrientes 2024</h1>
            <p>Análisis detallado de resultados por municipio, alianza y categoría</p>
        </div>
        
        <div class="stats">
            <h2>📈 Estadísticas Generales</h2>
            <ul>
                <li><strong>Total de Municipios:</strong> {estadisticas.get('total_municipios', 'N/A')}</li>
                <li><strong>Total de Alianzas/Partidos:</strong> {estadisticas.get('total_partidos', 'N/A')}</li>
                <li><strong>Total de Candidatos Registrados:</strong> {estadisticas.get('total_candidatos', 'N/A'):,}</li>
                <li><strong>Votos para Gobernador:</strong> {estadisticas.get('votos_gobernador', 0):,}</li>
                <li><strong>Votos para Intendente:</strong> {estadisticas.get('votos_intendente', 0):,}</li>
                <li><strong>Votos para Concejales:</strong> {estadisticas.get('votos_concejales', 0):,}</li>
            </ul>
        </div>
        
        <div class="section">
            <h2>🏆 Top 10 Alianzas - Gobernador (Provincial)</h2>
            <div class="top-3">
    """
    
    for i, (alianza, votos) in enumerate(alianzas_gob.head(10).items()):
        porcentaje = (votos / alianzas_gob.sum()) * 100
        html_content += f"<p><strong>{i+1}°</strong> {alianza}: <strong>{votos:,}</strong> votos ({porcentaje:.2f}%)</p>"
    
    html_content += """
            </div>
            <div class="chart">
                <img src="grafico_gobernador_top_alianzas.png" alt="Gráfico Gobernador" style="max-width: 100%;">
            </div>
        </div>
        
        <div class="section">
            <h2>⚔️ Municipios Más Competitivos - Intendente</h2>
            <p>Municipios con menor diferencia porcentual entre el 1° y 2° lugar:</p>
            <div class="chart">
                <img src="grafico_municipios_competitivos.png" alt="Municipios Competitivos" style="max-width: 100%;">
            </div>
            <table>
                <tr>
                    <th>Municipio</th>
                    <th>1° Lugar</th>
                    <th>2° Lugar</th>
                    <th>Diferencia (%)</th>
                    <th>Votos 1°</th>
                    <th>Votos 2°</th>
                </tr>
    """
    
    for _, row in municipios_comp.head(10).iterrows():
        html_content += f"""
                <tr>
                    <td>{row['municipio']}</td>
                    <td>{row['primero']}</td>
                    <td>{row['segundo']}</td>
                    <td>{row['porcentaje_diferencia']:.2f}%</td>
                    <td>{row['votos_primero']:,}</td>
                    <td>{row['votos_segundo']:,}</td>
                </tr>
        """
    
    html_content += """
            </table>
        </div>
        
        <div class="section">
            <h2>📋 Archivos Generados</h2>
            <ul>
                <li><strong>resumen_top3_por_municipio.csv:</strong> Top 3 partidos por municipio y categoría</li>
                <li><strong>resultados_candidatos_detallados.csv:</strong> Datos completos con candidatos (17,000+ registros)</li>
                <li><strong>consulta_votos_detallada.sql:</strong> Query principal para extraer datos</li>
                <li><strong>consulta_candidatos_alianzas.sql:</strong> Query con detalle de candidatos</li>
                <li><strong>consulta_resumen_por_municipio.sql:</strong> Query de resumen por municipio</li>
            </ul>
        </div>
        
        <div class="section">
            <h2>🔍 Instrucciones para Consulta de Datos</h2>
            <p>Para consultar datos específicos, use estos comandos SQL:</p>
            <div style="background-color: #f4f4f4; padding: 10px; border-radius: 5px; font-family: monospace;">
                <p># Ver resultados de un municipio específico:</p>
                <p>sqlite3 elecciones_corrientes.db "SELECT * FROM vista_candidatos_resultados WHERE municipio = 'NOMBRE_MUNICIPIO';"</p>
                <br>
                <p># Ver todas las alianzas de una categoría:</p>
                <p>sqlite3 elecciones_corrientes.db "SELECT alianza, SUM(votos_totales) as votos FROM (query) WHERE categoria = 'INTENDENTE' GROUP BY alianza ORDER BY votos DESC;"</p>
            </div>
        </div>
        
        <footer style="text-align: center; margin-top: 50px; padding: 20px; background-color: #ecf0f1;">
            <p>Reporte generado automáticamente | Datos: Elecciones Corrientes 2024</p>
        </footer>
    </body>
    </html>
    """
    
    with open('reporte_electoral_completo.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("✅ Reporte HTML generado: reporte_electoral_completo.html")

def main():
    print("🚀 Generando visualizaciones y reportes...")
    
    # Cargar datos
    df_resumen = cargar_datos_resumen()
    df_detallado = cargar_datos_detallados()
    
    if df_resumen is None or df_detallado is None:
        print("❌ Error: No se pudieron cargar los datos necesarios")
        return
    
    print(f"📊 Datos cargados: {len(df_resumen)} registros de resumen, {len(df_detallado)} registros detallados")
    
    # Generar gráficos
    print("📈 Generando gráfico de alianzas para gobernador...")
    alianzas_gob = generar_grafico_top_alianzas_gobernador(df_resumen)
    
    print("⚔️ Generando gráfico de municipios competitivos...")
    municipios_comp = generar_grafico_municipios_competitivos(df_resumen)
    
    # Generar estadísticas
    print("📊 Calculando estadísticas generales...")
    estadisticas = generar_reporte_estadisticas()
    
    # Generar reporte HTML
    print("📄 Generando reporte HTML completo...")
    generar_reporte_html(df_resumen, df_detallado, estadisticas, alianzas_gob, municipios_comp)
    
    print("\n✅ Proceso completado. Archivos generados:")
    print("   - grafico_gobernador_top_alianzas.png")
    print("   - grafico_municipios_competitivos.png") 
    print("   - reporte_electoral_completo.html")
    print("\n🔍 Los datos estructurados están en:")
    print("   - resumen_top3_por_municipio.csv (resumen por municipio)")
    print("   - resultados_candidatos_detallados.csv (datos completos)")

if __name__ == "__main__":
    main()