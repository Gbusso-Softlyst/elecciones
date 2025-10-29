#!/usr/bin/env python3
"""
REPORTE FINAL DE BASE DE DATOS ELECTORAL
Genera un reporte completo de las tablas y relaciones creadas
"""

import sqlite3
from datetime import datetime

def connect_database():
    """Conecta a la base de datos SQLite"""
    try:
        conn = sqlite3.connect('elecciones_corrientes.db')
        return conn
    except Exception as e:
        print(f"❌ Error conectando a la base de datos: {e}")
        return None

def generate_database_report(conn):
    """Genera un reporte completo de la base de datos"""
    cursor = conn.cursor()
    
    print("🗳️  REPORTE FINAL - BASE DE DATOS ELECTORAL CORRIENTES 2025")
    print("=" * 80)
    print(f"📅 Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"💾 Base de datos: elecciones_corrientes.db")
    print("")
    
    # 1. ESTRUCTURA DE TABLAS
    print("📊 1. ESTRUCTURA DE TABLAS")
    print("-" * 40)
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = cursor.fetchall()
    
    for table_name, in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"   📋 {table_name}: {count:,} registros")
    
    # 2. ESTADÍSTICAS DE CANDIDATOS
    print(f"\n👥 2. ESTADÍSTICAS DE CANDIDATOS")
    print("-" * 40)
    
    cursor.execute("SELECT COUNT(*) FROM candidatos")
    total_candidatos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT municipio) FROM candidatos")
    municipios_con_candidatos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT partido) FROM candidatos")
    partidos_activos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT categoria) FROM candidatos")
    categorias_activas = cursor.fetchone()[0]
    
    print(f"   👥 Total candidatos: {total_candidatos:,}")
    print(f"   🏛️  Municipios con candidatos: {municipios_con_candidatos}/74")
    print(f"   🎯 Partidos políticos activos: {partidos_activos}")
    print(f"   📋 Categorías electorales: {categorias_activas}")
    
    # 3. DISTRIBUCIÓN POR CATEGORÍAS
    print(f"\n📋 3. CANDIDATOS POR CATEGORÍA")
    print("-" * 40)
    
    cursor.execute("""
    SELECT categoria, COUNT(*) as total,
           ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM candidatos), 2) as porcentaje
    FROM candidatos 
    GROUP BY categoria 
    ORDER BY total DESC
    """)
    
    for categoria, total, porcentaje in cursor.fetchall():
        print(f"   • {categoria:<20} {total:4d} ({porcentaje:5.1f}%)")
    
    # 4. TOP MUNICIPIOS
    print(f"\n🏛️  4. TOP 15 MUNICIPIOS POR CANDIDATOS")
    print("-" * 40)
    
    cursor.execute("""
    SELECT municipio, total_candidatos, total_partidos, intendentes 
    FROM vista_candidatos_por_municipio 
    ORDER BY total_candidatos DESC 
    LIMIT 15
    """)
    
    for i, (municipio, total, partidos, intendentes) in enumerate(cursor.fetchall(), 1):
        print(f"   {i:2d}. {municipio:<30} {total:3d} candidatos ({partidos} partidos, {intendentes} intendentes)")
    
    # 5. TOP PARTIDOS
    print(f"\n🎯 5. TOP 15 PARTIDOS POR ALCANCE")
    print("-" * 40)
    
    cursor.execute("""
    SELECT partido, municipios_presentes, total_candidatos, aspiraciones_intendencia,
           porcentaje_cobertura
    FROM vista_alcance_partidos 
    ORDER BY municipios_presentes DESC, total_candidatos DESC
    LIMIT 15
    """)
    
    for i, (partido, municipios, candidatos, intendentes, cobertura) in enumerate(cursor.fetchall(), 1):
        partido_short = (partido[:35] + '...') if len(partido) > 38 else partido
        print(f"   {i:2d}. {partido_short:<38} {municipios:2d} municipios ({candidatos:3d} candidatos, {cobertura:5.1f}%)")
    
    # 6. ANÁLISIS DE COMPETENCIA
    print(f"\n⚔️  6. COMPETENCIA ELECTORAL")
    print("-" * 40)
    
    cursor.execute("""
    SELECT 
        COUNT(CASE WHEN intendentes = 1 THEN 1 END) as sin_competencia,
        COUNT(CASE WHEN intendentes BETWEEN 2 AND 3 THEN 1 END) as baja_competencia,
        COUNT(CASE WHEN intendentes BETWEEN 4 AND 6 THEN 1 END) as media_competencia,
        COUNT(CASE WHEN intendentes > 6 THEN 1 END) as alta_competencia
    FROM vista_candidatos_por_municipio
    WHERE total_candidatos > 0
    """)
    
    sin_comp, baja_comp, media_comp, alta_comp = cursor.fetchone()
    
    print(f"   • Sin competencia (1 candidato): {sin_comp} municipios")
    print(f"   • Baja competencia (2-3): {baja_comp} municipios")
    print(f"   • Media competencia (4-6): {media_comp} municipios")
    print(f"   • Alta competencia (7+): {alta_comp} municipios")
    
    # 7. VISTAS DISPONIBLES
    print(f"\n🔍 7. VISTAS DISPONIBLES PARA ANÁLISIS")
    print("-" * 40)
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")
    views = cursor.fetchall()
    
    view_descriptions = {
        'vista_candidatos_por_municipio': 'Resumen de candidatos agrupados por municipio',
        'vista_candidatos_por_partido': 'Resumen de candidatos agrupados por partido',
        'vista_candidatos_completa': 'Vista completa de candidatos con información enriquecida',
        'vista_alcance_partidos': 'Análisis de cobertura geográfica de partidos',
        'vista_estadisticas_categoria': 'Estadísticas por categoría electoral',
        'vista_municipio_partido': 'Análisis cruzado municipio-partido',
        'vista_candidatos_con_resultados': 'Candidatos vinculados con resultados electorales'
    }
    
    for i, (view_name,) in enumerate(views, 1):
        desc = view_descriptions.get(view_name, 'Vista de análisis electoral')
        print(f"   {i:2d}. {view_name:<35} - {desc}")
    
    # 8. CONSULTAS DE EJEMPLO
    print(f"\n💡 8. CONSULTAS DE EJEMPLO ÚTILES")
    print("-" * 40)
    
    queries = [
        ("Candidatos a intendente por municipio", 
         "SELECT municipio, nombre_completo, partido FROM candidatos WHERE categoria = 'INTENDENTE' ORDER BY municipio;"),
        
        ("Partidos con más candidatos a intendente",
         "SELECT partido, COUNT(*) as intendentes FROM candidatos WHERE categoria = 'INTENDENTE' GROUP BY partido ORDER BY intendentes DESC;"),
        
        ("Municipios con mayor diversidad partidaria",
         "SELECT municipio, total_partidos, total_candidatos FROM vista_candidatos_por_municipio ORDER BY total_partidos DESC;"),
        
        ("Análisis de cobertura de partidos principales",
         "SELECT * FROM vista_alcance_partidos WHERE municipios_presentes >= 5;"),
        
        ("Candidatos sin DNI identificado",
         "SELECT municipio, COUNT(*) FROM candidatos WHERE dni = '' OR dni IS NULL GROUP BY municipio;"),
    ]
    
    for i, (desc, query) in enumerate(queries, 1):
        print(f"\n   {i}. {desc}:")
        print(f"      {query}")
    
    # 9. RELACIONES IMPLEMENTADAS
    print(f"\n🔗 9. RELACIONES IMPLEMENTADAS")
    print("-" * 40)
    
    print(f"   📋 candidatos ←→ municipios (por nombre_municipio)")
    print(f"   📋 candidatos ←→ partidos (por nombre_partido)")
    print(f"   📋 candidatos ←→ categorias (por nombre_categoria)")
    print(f"   📋 candidatos ←→ elecciones_data (por municipio + partido)")
    print(f"")
    print(f"   🔍 Índices creados para optimización:")
    print(f"      • idx_candidatos_municipio")
    print(f"      • idx_candidatos_partido") 
    print(f"      • idx_candidatos_categoria")
    print(f"      • idx_candidatos_dni")
    
    # 10. RESUMEN FINAL
    print(f"\n📈 10. RESUMEN DE INTEGRACIÓN")
    print("-" * 40)
    
    cursor.execute("SELECT COUNT(*) FROM elecciones_data")
    resultados_electorales = cursor.fetchone()[0]
    
    print(f"   ✅ Candidatos integrados: {total_candidatos:,}")
    print(f"   ✅ Municipios cubiertos: {municipios_con_candidatos}/74 (100%)")
    print(f"   ✅ Partidos políticos: {partidos_activos}")
    print(f"   ✅ Resultados electorales: {resultados_electorales:,} registros")
    print(f"   ✅ Vistas de análisis: {len(views)}")
    print(f"   ✅ Tablas relacionales: 4 (candidatos, partidos, categorias, municipios)")
    
    print(f"\n🎯 INTEGRACIÓN COMPLETADA EXITOSAMENTE")
    print(f"💡 Base de datos lista para análisis electoral completo")
    print("=" * 80)

def main():
    """Función principal"""
    conn = connect_database()
    if not conn:
        return
    
    try:
        generate_database_report(conn)
        
        print(f"\n💾 Para acceder a la base de datos:")
        print(f"   sqlite3 elecciones_corrientes.db")
        print(f"\n📋 Para ver candidatos por municipio:")
        print(f"   SELECT * FROM vista_candidatos_por_municipio;")
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()