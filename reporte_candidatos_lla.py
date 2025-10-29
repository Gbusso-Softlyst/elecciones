#!/usr/bin/env python3
"""
Reporte específico de candidatos de La Libertad Avanza
Con nombres completos y análisis detallado
"""

import pandas as pd
import sqlite3

def generar_reporte_candidatos():
    """Genera reporte completo con candidatos de LLA"""
    
    # Cargar datos con candidatos
    df = pd.read_csv('resultados_lla_con_candidatos.csv')
    
    print("🗳️ REPORTE COMPLETO - LA LIBERTAD AVANZA CON CANDIDATOS")
    print("=" * 80)
    print(f"Total de registros: {len(df)}")
    print(f"Municipios con candidatos: {len(df[df['numero_candidatos'] > 0])}")
    
    # Candidatos por municipio
    print("\n👥 CANDIDATOS POR MUNICIPIO:")
    print("=" * 80)
    
    candidatos_municipios = df[df['numero_candidatos'] > 0].groupby('municipio').agg({
        'numero_candidatos': 'sum',
        'categoria': lambda x: ', '.join(x.unique())
    }).sort_values('numero_candidatos', ascending=False)
    
    print(f"Total de municipios con candidatos: {len(candidatos_municipios)}")
    print("\nTop municipios por cantidad de candidatos:")
    for municipio, data in candidatos_municipios.head(10).iterrows():
        print(f"  📍 {municipio}: {data['numero_candidatos']} candidatos en {data['categoria']}")
    
    # Mejores performances con candidatos
    print("\n🏆 MEJORES PERFORMANCES CON CANDIDATOS ESPECÍFICOS:")
    print("=" * 80)
    
    mejores = df[df['numero_candidatos'] > 0].nlargest(10, 'porcentaje_preciso')
    for _, row in mejores.iterrows():
        print(f"\n📊 {row['municipio']} - {row['categoria']}:")
        print(f"    Votos: {row['votos_totales']:,} ({row['porcentaje_preciso']:.2f}%) - {row['posicion_ranking']}")
        print(f"    Performance: {row['performance_analisis']}")
        if len(str(row['candidatos_detalle'])) > 150:
            candidatos_corto = str(row['candidatos_detalle'])[:150] + "..."
        else:
            candidatos_corto = row['candidatos_detalle']
        print(f"    Candidatos: {candidatos_corto}")
    
    # Candidatos para Intendente
    print("\n🏛️ CANDIDATOS A INTENDENTE:")
    print("=" * 80)
    
    intendentes = df[(df['categoria'] == 'INTENDENTE') & (df['numero_candidatos'] > 0)].sort_values('porcentaje_preciso', ascending=False)
    
    for _, row in intendentes.iterrows():
        print(f"\n🗳️ {row['municipio']}:")
        print(f"    Resultado: {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%) - {row['posicion_ranking']}")
        print(f"    {row['candidatos_detalle']}")
        print(f"    Evaluación: {row['evaluacion_estrategica']}")
    
    # Generar reporte HTML mejorado
    generar_html_con_candidatos(df)
    
    return df

def generar_html_con_candidatos(df):
    """Genera HTML con información completa de candidatos"""
    
    total_candidatos = df['numero_candidatos'].sum()
    municipios_con_candidatos = len(df[df['numero_candidatos'] > 0]['municipio'].unique())
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>La Libertad Avanza - Candidatos y Resultados Detallados</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
            .header {{ background: linear-gradient(135deg, #ff6b35, #f7931e); color: white; padding: 30px; border-radius: 10px; }}
            .candidato-box {{ background-color: #fff3cd; border-left: 5px solid #ffc107; padding: 15px; margin: 15px 0; }}
            .intendente-box {{ background-color: #d4edda; border-left: 5px solid #28a745; padding: 15px; margin: 15px 0; }}
            .performance-alta {{ background-color: #d1ecf1; border-left: 5px solid #17a2b8; padding: 10px; }}
            .performance-media {{ background-color: #f8f9fa; border-left: 5px solid #6c757d; padding: 10px; }}
            .performance-baja {{ background-color: #f8d7da; border-left: 5px solid #dc3545; padding: 10px; }}
            table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #ff6b35; color: white; }}
            .municipio {{ font-weight: bold; color: #ff6b35; }}
            .candidato {{ font-style: italic; color: #0056b3; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>👥 LA LIBERTAD AVANZA - CANDIDATOS Y RESULTADOS</h1>
            <h2>Análisis Detallado por Municipio con Nombres de Candidatos</h2>
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; margin-top: 20px;">
                <div style="text-align: center;">
                    <h3>Total Candidatos</h3>
                    <p style="font-size: 32px; margin: 0;">{total_candidatos}</p>
                </div>
                <div style="text-align: center;">
                    <h3>Municipios</h3>
                    <p style="font-size: 32px; margin: 0;">{municipios_con_candidatos}</p>
                </div>
                <div style="text-align: center;">
                    <h3>Total Votos</h3>
                    <p style="font-size: 32px; margin: 0;">{df['votos_totales'].sum():,}</p>
                </div>
            </div>
        </div>
        
        <div class="intendente-box">
            <h2>🏛️ CANDIDATOS A INTENDENTE</h2>
    """
    
    # Candidatos a Intendente
    intendentes = df[(df['categoria'] == 'INTENDENTE') & (df['numero_candidatos'] > 0)].sort_values('porcentaje_preciso', ascending=False)
    
    for _, row in intendentes.iterrows():
        performance_class = 'performance-alta' if row['porcentaje_preciso'] > 10 else 'performance-media' if row['porcentaje_preciso'] > 5 else 'performance-baja'
        html_content += f"""
            <div class="{performance_class}">
                <h3 class="municipio">{row['municipio']}</h3>
                <p><strong>Resultado:</strong> {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%) - {row['posicion_ranking']}</p>
                <p><strong>Performance:</strong> {row['performance_analisis']}</p>
                <p class="candidato"><strong>Candidatos:</strong> {row['candidatos_detalle']}</p>
                <p><strong>Evaluación:</strong> {row['evaluacion_estrategica']}</p>
            </div>
        """
    
    html_content += """
        </div>
        
        <div class="candidato-box">
            <h2>🗳️ CANDIDATOS A CONCEJALES (Top Performances)</h2>
    """
    
    # Top Concejales
    concejales = df[(df['categoria'] == 'CONCEJALES') & (df['numero_candidatos'] > 0)].sort_values('porcentaje_preciso', ascending=False).head(10)
    
    for _, row in concejales.iterrows():
        html_content += f"""
            <div style="margin: 15px 0; padding: 10px; border: 1px solid #ddd; border-radius: 5px;">
                <h4 class="municipio">{row['municipio']}</h4>
                <p><strong>Resultado:</strong> {row['votos_totales']:,} votos ({row['porcentaje_preciso']:.2f}%) - {row['posicion_ranking']}</p>
                <p class="candidato">{row['candidatos_detalle']}</p>
            </div>
        """
    
    # Tabla resumen
    html_content += """
        </div>
        
        <div>
            <h2>📊 RESUMEN POR MUNICIPIO</h2>
            <table>
                <tr>
                    <th>Municipio</th>
                    <th>Categoría</th>
                    <th>Candidatos</th>
                    <th>Votos</th>
                    <th>%</th>
                    <th>Ranking</th>
                    <th>Performance</th>
                </tr>
    """
    
    # Datos para la tabla
    tabla_data = df[df['numero_candidatos'] > 0].sort_values(['municipio', 'porcentaje_preciso'], ascending=[True, False])
    
    for _, row in tabla_data.iterrows():
        html_content += f"""
                <tr>
                    <td class="municipio">{row['municipio']}</td>
                    <td>{row['categoria']}</td>
                    <td>{row['numero_candidatos']}</td>
                    <td>{row['votos_totales']:,}</td>
                    <td>{row['porcentaje_preciso']:.2f}%</td>
                    <td>{row['posicion_ranking']}</td>
                    <td>{row['performance_analisis']}</td>
                </tr>
        """
    
    html_content += """
            </table>
        </div>
        
        <footer style="text-align: center; margin-top: 50px; padding: 20px; background-color: #f8f9fa;">
            <p>👥 Reporte de candidatos generado automáticamente | La Libertad Avanza - Corrientes 2024</p>
        </footer>
    </body>
    </html>
    """
    
    with open('reporte_candidatos_lla_detallado.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print("✅ Reporte HTML con candidatos generado: reporte_candidatos_lla_detallado.html")

def main():
    print("🚀 GENERANDO REPORTE DE CANDIDATOS LA LIBERTAD AVANZA...")
    
    df = generar_reporte_candidatos()
    
    print("\n✅ PROCESO COMPLETADO")
    print("📂 Archivos disponibles:")
    print("   - resultados_lla_con_candidatos.csv (datos completos con candidatos)")
    print("   - reporte_candidatos_lla_detallado.html (reporte visual con candidatos)")
    
    # Estadísticas finales
    print(f"\n📊 ESTADÍSTICAS FINALES:")
    total_candidatos = df['numero_candidatos'].sum()
    municipios_con_candidatos = len(df[df['numero_candidatos'] > 0]['municipio'].unique())
    
    print(f"   • Total candidatos registrados: {total_candidatos}")
    print(f"   • Municipios con candidatos: {municipios_con_candidatos}")
    print(f"   • Candidatos a Intendente: {len(df[(df['categoria'] == 'INTENDENTE') & (df['numero_candidatos'] > 0)])}")
    print(f"   • Listas de Concejales: {len(df[(df['categoria'] == 'CONCEJALES') & (df['numero_candidatos'] > 0)])}")

if __name__ == "__main__":
    main()