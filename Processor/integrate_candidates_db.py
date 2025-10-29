#!/usr/bin/env python3
"""
Script para integrar los datos de candidatos en la base de datos existente
Conecta candidatos con resultados electorales
"""

import sqlite3
import json
from pathlib import Path

def load_candidates_data():
    """Carga los datos de candidatos del JSON"""
    
    candidates_file = "candidatos_extraidos.json"
    
    if not Path(candidates_file).exists():
        print(f"❌ No se encontró {candidates_file}")
        return None
    
    with open(candidates_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data

def connect_database():
    """Conecta a la base de datos existente"""
    
    db_file = "elecciones_corrientes.db"
    
    if not Path(db_file).exists():
        print(f"❌ No se encontró la base de datos {db_file}")
        return None
    
    return sqlite3.connect(db_file)

def create_candidates_table(conn):
    """Crea la tabla de candidatos en la base de datos"""
    
    # Schema corregido para SQLite
    schema = """
    CREATE TABLE IF NOT EXISTS candidatos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_completo VARCHAR(255) NOT NULL,
        dni VARCHAR(20) NOT NULL,
        categoria VARCHAR(50) NOT NULL,
        partido VARCHAR(255) NOT NULL,
        municipio VARCHAR(255) NOT NULL,
        orden_lista INTEGER DEFAULT 0,
        fecha_extraccion DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(dni, categoria, municipio, partido)
    );
    
    CREATE INDEX IF NOT EXISTS idx_candidatos_municipio ON candidatos(municipio);
    CREATE INDEX IF NOT EXISTS idx_candidatos_partido ON candidatos(partido);
    CREATE INDEX IF NOT EXISTS idx_candidatos_categoria ON candidatos(categoria);
    CREATE INDEX IF NOT EXISTS idx_candidatos_dni ON candidatos(dni);
    """
    
    cursor = conn.cursor()
    cursor.executescript(schema)
    conn.commit()
    
    print("✅ Tabla candidatos creada")

def insert_candidates_data(conn, candidates_data):
    """Inserta los datos de candidatos en la base de datos"""
    
    cursor = conn.cursor()
    
    # Preparar datos para inserción
    insert_data = []
    
    for municipio, candidates in candidates_data.items():
        for candidate in candidates:
            insert_data.append((
                candidate['nombre_completo'],
                candidate['dni'],
                candidate['categoria'],
                candidate['partido'],
                candidate['municipio'],
                candidate['orden']
            ))
    
    # Insertar datos
    insert_query = """
    INSERT OR IGNORE INTO candidatos 
    (nombre_completo, dni, categoria, partido, municipio, orden_lista)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    
    cursor.executemany(insert_query, insert_data)
    conn.commit()
    
    inserted_count = cursor.rowcount
    print(f"✅ {len(insert_data)} candidatos procesados")
    
    # Verificar inserción
    cursor.execute("SELECT COUNT(*) FROM candidatos")
    total = cursor.fetchone()[0]
    print(f"📊 Total en tabla candidatos: {total}")
    
    return total

def create_analysis_views(conn):
    """Crea vistas de análisis"""
    
    views = """
    -- Vista resumen por municipio
    CREATE VIEW IF NOT EXISTS vista_candidatos_municipio AS
    SELECT 
        municipio,
        COUNT(*) as total_candidatos,
        COUNT(DISTINCT partido) as total_partidos,
        COUNT(CASE WHEN categoria = 'INTENDENTE' THEN 1 END) as intendentes,
        COUNT(CASE WHEN categoria = 'VICEINTENDENTE' THEN 1 END) as viceintendentes,
        COUNT(CASE WHEN categoria = 'CONCEJAL TITULAR' THEN 1 END) as concejales_titulares,
        COUNT(CASE WHEN categoria = 'CONCEJAL SUPLENTE' THEN 1 END) as concejales_suplentes
    FROM candidatos
    GROUP BY municipio
    ORDER BY total_candidatos DESC;
    
    -- Vista resumen por partido
    CREATE VIEW IF NOT EXISTS vista_candidatos_partido AS
    SELECT 
        partido,
        COUNT(*) as total_candidatos,
        COUNT(DISTINCT municipio) as municipios_participa,
        COUNT(CASE WHEN categoria = 'INTENDENTE' THEN 1 END) as candidatos_intendente,
        COUNT(CASE WHEN categoria = 'VICEINTENDENTE' THEN 1 END) as candidatos_viceintendente,
        COUNT(CASE WHEN categoria LIKE 'CONCEJAL%' THEN 1 END) as candidatos_concejales
    FROM candidatos
    GROUP BY partido
    ORDER BY total_candidatos DESC;
    
    -- Vista combinada: candidatos vs resultados electorales
    CREATE VIEW IF NOT EXISTS vista_candidatos_resultados AS
    SELECT 
        c.municipio,
        c.partido,
        c.categoria,
        c.nombre_completo,
        c.dni,
        SUM(e.intendente_votos) as votos_intendente,
        SUM(e.concejales_votos) as votos_concejales
    FROM candidatos c
    LEFT JOIN elecciones_data e ON (
        UPPER(c.municipio) = UPPER(e.municipio) 
        AND UPPER(c.partido) = UPPER(e.partido)
    )
    GROUP BY c.municipio, c.partido, c.categoria, c.nombre_completo, c.dni
    ORDER BY c.municipio, c.partido, c.categoria;
    """
    
    cursor = conn.cursor()
    cursor.executescript(views)
    conn.commit()
    
    print("✅ Vistas de análisis creadas")

def analyze_integration(conn):
    """Analiza la integración de datos"""
    
    cursor = conn.cursor()
    
    print(f"\n📊 ANÁLISIS DE INTEGRACIÓN")
    print("=" * 40)
    
    # Estadísticas básicas
    cursor.execute("SELECT COUNT(*) FROM candidatos")
    total_candidatos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT municipio) FROM candidatos")
    municipios_candidatos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT partido) FROM candidatos")
    partidos_candidatos = cursor.fetchone()[0]
    
    print(f"👥 Total candidatos: {total_candidatos}")
    print(f"🏛️  Municipios con candidatos: {municipios_candidatos}")
    print(f"🎯 Partidos con candidatos: {partidos_candidatos}")
    
    # Comparación con datos electorales
    cursor.execute("SELECT COUNT(DISTINCT municipio) FROM elecciones_data")
    municipios_elecciones = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT partido) FROM elecciones_data")
    partidos_elecciones = cursor.fetchone()[0]
    
    print(f"\n🗳️  DATOS ELECTORALES:")
    print(f"🏛️  Municipios: {municipios_elecciones}")
    print(f"🎯 Partidos: {partidos_elecciones}")
    
    # Verificar coincidencias
    cursor.execute("""
        SELECT COUNT(DISTINCT c.municipio)
        FROM candidatos c
        JOIN elecciones_data e ON UPPER(c.municipio) = UPPER(e.municipio)
    """)
    municipios_coincidentes = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COUNT(DISTINCT c.partido)
        FROM candidatos c  
        JOIN elecciones_data e ON UPPER(c.partido) = UPPER(e.partido)
    """)
    partidos_coincidentes = cursor.fetchone()[0]
    
    print(f"\n🔗 COINCIDENCIAS:")
    print(f"🏛️  Municipios que coinciden: {municipios_coincidentes}")
    print(f"🎯 Partidos que coinciden: {partidos_coincidentes}")
    
    # Muestras de análisis
    print(f"\n📋 MUESTRA - CANDIDATOS POR MUNICIPIO:")
    cursor.execute("SELECT * FROM vista_candidatos_municipio LIMIT 5")
    for row in cursor.fetchall():
        municipio, total, partidos, inten, vice, tit, sup = row
        print(f"   • {municipio}: {total} candidatos ({partidos} partidos)")
    
    print(f"\n📋 MUESTRA - PARTIDOS MÁS GRANDES:")
    cursor.execute("SELECT * FROM vista_candidatos_partido LIMIT 5")
    for row in cursor.fetchall():
        partido, total, municipios, inten, vice, conc = row
        print(f"   • {partido}: {total} candidatos ({municipios} municipios)")

def export_analysis_reports(conn):
    """Exporta reportes de análisis"""
    
    cursor = conn.cursor()
    
    # Reporte de candidatos vs resultados
    cursor.execute("""
        SELECT 
            c.municipio,
            c.partido, 
            c.categoria,
            c.nombre_completo,
            COALESCE(SUM(e.intendente_votos), 0) as votos_intendente,
            COALESCE(SUM(e.concejales_votos), 0) as votos_concejales
        FROM candidatos c
        LEFT JOIN elecciones_data e ON (
            UPPER(c.municipio) = UPPER(e.municipio) 
            AND UPPER(c.partido) = UPPER(e.partido)
        )
        WHERE c.municipio = 'BONPLAND'
        GROUP BY c.municipio, c.partido, c.categoria, c.nombre_completo
        ORDER BY c.partido, c.categoria
    """)
    
    bonpland_data = cursor.fetchall()
    
    # Guardar reporte
    reporte = {
        "municipio": "BONPLAND",
        "candidatos_con_resultados": []
    }
    
    for row in bonpland_data:
        municipio, partido, categoria, nombre, votos_intendente, votos_concejales = row
        reporte["candidatos_con_resultados"].append({
            "municipio": municipio,
            "partido": partido,
            "categoria": categoria,
            "nombre_completo": nombre,
            "votos_intendente": votos_intendente,
            "votos_concejales": votos_concejales
        })
    
    with open("reporte_candidatos_resultados.json", 'w', encoding='utf-8') as f:
        json.dump(reporte, f, indent=2, ensure_ascii=False)
    
    print(f"📄 Reporte guardado: reporte_candidatos_resultados.json")

def main():
    """Función principal"""
    print("🗳️  INTEGRACIÓN DE CANDIDATOS A BASE DE DATOS")
    print("=" * 55)
    
    # 1. Cargar datos de candidatos
    print("📂 Cargando datos de candidatos...")
    candidates_data = load_candidates_data()
    if not candidates_data:
        return
    
    # 2. Conectar a base de datos
    print("🔌 Conectando a base de datos...")
    conn = connect_database()
    if not conn:
        return
    
    try:
        # 3. Crear tabla de candidatos
        print("🔨 Creando esquema de candidatos...")
        create_candidates_table(conn)
        
        # 4. Insertar datos
        print("📥 Insertando datos de candidatos...")
        total_inserted = insert_candidates_data(conn, candidates_data)
        
        # 5. Crear vistas de análisis
        print("📊 Creando vistas de análisis...")
        create_analysis_views(conn)
        
        # 6. Analizar integración
        analyze_integration(conn)
        
        # 7. Exportar reportes
        print("\n📄 Generando reportes...")
        export_analysis_reports(conn)
        
        print(f"\n✅ INTEGRACIÓN COMPLETADA")
        print(f"📊 Base de datos actualizada con candidatos")
        print(f"🔍 Usa las vistas para análisis avanzado")
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()