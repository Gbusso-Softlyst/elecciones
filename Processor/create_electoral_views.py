#!/usr/bin/env python3
"""
CREAR VISTAS PARA ANÁLISIS ELECTORAL
Vistas optimizadas para consultas de candidatos y partidos
"""

import sqlite3

def connect_database():
    """Conecta a la base de datos SQLite"""
    try:
        conn = sqlite3.connect('elecciones_corrientes.db')
        return conn
    except Exception as e:
        print(f"❌ Error conectando a la base de datos: {e}")
        return None

def create_electoral_views(conn):
    """Crea vistas específicas para análisis electoral"""
    cursor = conn.cursor()
    
    views_sql = [
        # 1. Vista resumen de candidatos por municipio
        """
        DROP VIEW IF EXISTS vista_candidatos_por_municipio;
        CREATE VIEW vista_candidatos_por_municipio AS
        SELECT 
            c.municipio,
            COUNT(c.id) as total_candidatos,
            COUNT(DISTINCT c.partido) as total_partidos,
            COUNT(CASE WHEN c.categoria = 'INTENDENTE' THEN 1 END) as intendentes,
            COUNT(CASE WHEN c.categoria = 'VICEINTENDENTE' THEN 1 END) as viceintendentes,
            COUNT(CASE WHEN c.categoria = 'CONCEJAL TITULAR' THEN 1 END) as concejales_titulares,
            COUNT(CASE WHEN c.categoria = 'CONCEJAL SUPLENTE' THEN 1 END) as concejales_suplentes,
            COUNT(CASE WHEN c.categoria = 'CANDIDATO' THEN 1 END) as otros_candidatos
        FROM candidatos c
        GROUP BY c.municipio
        ORDER BY total_candidatos DESC;
        """,
        
        # 2. Vista de candidatos por partido
        """
        DROP VIEW IF EXISTS vista_candidatos_por_partido;
        CREATE VIEW vista_candidatos_por_partido AS
        SELECT 
            c.partido,
            COUNT(c.id) as total_candidatos,
            COUNT(DISTINCT c.municipio) as municipios_participa,
            COUNT(CASE WHEN c.categoria = 'INTENDENTE' THEN 1 END) as candidatos_intendente,
            COUNT(CASE WHEN c.categoria = 'VICEINTENDENTE' THEN 1 END) as candidatos_viceintendente,
            COUNT(CASE WHEN c.categoria LIKE 'CONCEJAL%' THEN 1 END) as candidatos_concejal,
            COUNT(CASE WHEN c.categoria = 'CANDIDATO' THEN 1 END) as otros_candidatos
        FROM candidatos c
        GROUP BY c.partido
        ORDER BY total_candidatos DESC;
        """,
        
        # 3. Vista de candidatos completa con información enriquecida
        """
        DROP VIEW IF EXISTS vista_candidatos_completa;
        CREATE VIEW vista_candidatos_completa AS
        SELECT 
            c.id,
            c.nombre_completo,
            c.dni,
            c.categoria,
            CASE 
                WHEN c.categoria = 'INTENDENTE' THEN 1
                WHEN c.categoria = 'VICEINTENDENTE' THEN 2
                WHEN c.categoria = 'CONCEJAL TITULAR' THEN 3
                WHEN c.categoria = 'CONCEJAL SUPLENTE' THEN 4
                ELSE 5
            END as orden_jerarquia,
            c.partido,
            c.municipio,
            c.orden_lista,
            c.fecha_extraccion,
            (SELECT COUNT(*) FROM candidatos c2 WHERE c2.municipio = c.municipio) as candidatos_municipio,
            (SELECT COUNT(*) FROM candidatos c3 WHERE c3.partido = c.partido) as candidatos_partido
        FROM candidatos c
        ORDER BY c.municipio, orden_jerarquia, c.orden_lista;
        """,
        
        # 4. Vista de competencia electoral por municipio
        """
        DROP VIEW IF EXISTS vista_competencia_municipal;
        CREATE VIEW vista_competencia_municipal AS
        SELECT 
            c.municipio,
            c.categoria,
            COUNT(DISTINCT c.partido) as partidos_compitiendo,
            COUNT(c.id) as total_candidatos,
            GROUP_CONCAT(DISTINCT c.partido, '; ') as lista_partidos
        FROM candidatos c
        WHERE c.categoria IN ('INTENDENTE', 'VICEINTENDENTE')
        GROUP BY c.municipio, c.categoria
        ORDER BY c.municipio, c.categoria;
        """,
        
        # 5. Vista de análisis de partidos por alcance geográfico
        """
        DROP VIEW IF EXISTS vista_alcance_partidos;
        CREATE VIEW vista_alcance_partidos AS
        SELECT 
            c.partido,
            COUNT(DISTINCT c.municipio) as municipios_presentes,
            COUNT(c.id) as total_candidatos,
            ROUND(COUNT(DISTINCT c.municipio) * 100.0 / 74, 2) as porcentaje_cobertura,
            COUNT(CASE WHEN c.categoria = 'INTENDENTE' THEN 1 END) as aspiraciones_intendencia
        FROM candidatos c
        GROUP BY c.partido
        HAVING COUNT(DISTINCT c.municipio) > 1
        ORDER BY municipios_presentes DESC;
        """,
        
        # 6. Vista de estadísticas por categoría
        """
        DROP VIEW IF EXISTS vista_estadisticas_categoria;
        CREATE VIEW vista_estadisticas_categoria AS
        SELECT 
            c.categoria,
            COUNT(c.id) as total_candidatos,
            COUNT(DISTINCT c.partido) as partidos_participantes,
            COUNT(DISTINCT c.municipio) as municipios_con_categoria,
            ROUND(AVG(LENGTH(c.dni)), 2) as promedio_dni_length,
            COUNT(CASE WHEN c.dni = '' OR c.dni IS NULL THEN 1 END) as sin_dni
        FROM candidatos c
        GROUP BY c.categoria
        ORDER BY total_candidatos DESC;
        """,
        
        # 7. Vista de análisis cruzado municipio-partido
        """
        DROP VIEW IF EXISTS vista_municipio_partido;
        CREATE VIEW vista_municipio_partido AS
        SELECT 
            c.municipio,
            c.partido,
            COUNT(c.id) as candidatos,
            GROUP_CONCAT(c.categoria, ', ') as categorias,
            COUNT(DISTINCT c.categoria) as tipos_candidatura
        FROM candidatos c
        GROUP BY c.municipio, c.partido
        ORDER BY c.municipio, candidatos DESC;
        """,
        
        # 8. Vista combinada con datos electorales (si existe relación)
        """
        DROP VIEW IF EXISTS vista_candidatos_con_resultados;
        CREATE VIEW vista_candidatos_con_resultados AS
        SELECT 
            c.nombre_completo,
            c.dni,
            c.categoria,
            c.partido,
            c.municipio,
            c.orden_lista,
            CASE 
                WHEN c.categoria = 'INTENDENTE' THEN e.intendente_votos
                WHEN c.categoria LIKE 'CONCEJAL%' THEN e.concejales_votos
                ELSE 0
            END as votos_estimados,
            CASE 
                WHEN c.categoria = 'INTENDENTE' THEN e.intendente_porcentaje
                WHEN c.categoria LIKE 'CONCEJAL%' THEN e.concejales_porcentaje
                ELSE '0%'
            END as porcentaje_estimado
        FROM candidatos c
        LEFT JOIN (
            SELECT municipio, partido, 
                   SUM(intendente_votos) as intendente_votos,
                   SUM(concejales_votos) as concejales_votos,
                   AVG(CAST(REPLACE(intendente_porcentaje, '%', '') AS FLOAT)) as intendente_porcentaje,
                   AVG(CAST(REPLACE(concejales_porcentaje, '%', '') AS FLOAT)) as concejales_porcentaje
            FROM elecciones_data 
            GROUP BY municipio, partido
        ) e ON c.municipio = e.municipio AND c.partido = e.partido
        ORDER BY c.municipio, c.categoria, votos_estimados DESC;
        """
    ]
    
    print("🔍 Creando vistas para análisis electoral...")
    print("=" * 50)
    
    for i, view_sql in enumerate(views_sql, 1):
        try:
            # Ejecutar cada statement por separado
            statements = [stmt.strip() for stmt in view_sql.split(';') if stmt.strip()]
            for stmt in statements:
                cursor.execute(stmt)
            
            view_name = view_sql.split('CREATE VIEW')[1].split('AS')[0].strip()
            print(f"   {i}. ✅ {view_name}")
            
        except Exception as e:
            print(f"   {i}. ❌ Error: {str(e)[:60]}")
    
    try:
        conn.commit()
        print("\n✅ Todas las vistas creadas exitosamente")
    except Exception as e:
        print(f"\n❌ Error en commit: {e}")

def test_views(conn):
    """Prueba las vistas creadas con consultas de ejemplo"""
    cursor = conn.cursor()
    
    test_queries = [
        ("Municipios con más candidatos", """
        SELECT municipio, total_candidatos, total_partidos, intendentes
        FROM vista_candidatos_por_municipio 
        LIMIT 10
        """),
        
        ("Partidos con mayor alcance", """
        SELECT partido, total_candidatos, municipios_participa, candidatos_intendente
        FROM vista_candidatos_por_partido 
        WHERE total_candidatos > 10
        LIMIT 10
        """),
        
        ("Competencia por intendencias", """
        SELECT municipio, partidos_compitiendo, total_candidatos
        FROM vista_competencia_municipal 
        WHERE categoria = 'INTENDENTE'
        ORDER BY partidos_compitiendo DESC
        LIMIT 10
        """),
        
        ("Partidos por cobertura geográfica", """
        SELECT partido, municipios_presentes, porcentaje_cobertura, aspiraciones_intendencia
        FROM vista_alcance_partidos 
        LIMIT 10
        """)
    ]
    
    print("\n📊 PROBANDO VISTAS CREADAS")
    print("=" * 40)
    
    for query_name, query in test_queries:
        try:
            print(f"\n🔍 {query_name}:")
            cursor.execute(query)
            results = cursor.fetchall()
            
            for i, row in enumerate(results[:5], 1):
                print(f"   {i}. {' | '.join(str(col) for col in row)}")
            
            if len(results) > 5:
                print(f"   ... y {len(results) - 5} más")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def show_available_views(conn):
    """Muestra todas las vistas disponibles"""
    cursor = conn.cursor()
    
    print(f"\n📋 VISTAS DISPONIBLES EN LA BASE DE DATOS")
    print("=" * 50)
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")
    views = cursor.fetchall()
    
    for i, (view_name,) in enumerate(views, 1):
        print(f"   {i:2d}. {view_name}")
    
    print(f"\n💡 Uso ejemplo:")
    print(f"   sqlite3 elecciones_corrientes.db \"SELECT * FROM vista_candidatos_por_municipio LIMIT 5;\"")

def main():
    """Función principal"""
    print("🗳️  CREACIÓN DE VISTAS PARA ANÁLISIS ELECTORAL")
    print("=" * 60)
    print("🔍 Creando vistas optimizadas para consultas de candidatos")
    print("")
    
    # Conectar a la base de datos
    conn = connect_database()
    if not conn:
        return
    
    try:
        # Crear vistas electorales
        create_electoral_views(conn)
        
        # Probar vistas
        test_views(conn)
        
        # Mostrar vistas disponibles
        show_available_views(conn)
        
        print(f"\n✅ VISTAS ELECTORALES CREADAS EXITOSAMENTE")
        print(f"💾 Base de datos: elecciones_corrientes.db")
        print(f"🎯 Listo para análisis electoral completo")
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()