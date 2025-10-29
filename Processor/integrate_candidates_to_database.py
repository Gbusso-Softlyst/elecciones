#!/usr/bin/env python3
"""
INTEGRAR CANDIDATOS A LA BASE DE DATOS
Carga los 2,457 candidatos de los 74 municipios en la base de datos
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime

def connect_database():
    """Conecta a la base de datos SQLite"""
    try:
        conn = sqlite3.connect('elecciones_corrientes.db')
        return conn
    except Exception as e:
        print(f"❌ Error conectando a la base de datos: {e}")
        return None

def create_additional_tables(conn):
    """Crea tablas adicionales necesarias para la integración completa"""
    cursor = conn.cursor()
    
    try:
        # Tabla de partidos políticos
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS partidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_partido VARCHAR(255) UNIQUE NOT NULL,
            abreviatura VARCHAR(50),
            municipios_participa INTEGER DEFAULT 0,
            total_candidatos INTEGER DEFAULT 0,
            fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)
        
        # Tabla de categorías electorales
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_categoria VARCHAR(100) UNIQUE NOT NULL,
            descripcion TEXT,
            orden_jerarquia INTEGER DEFAULT 0,
            fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)
        
        # Tabla de municipios (si no existe)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS municipios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_municipio VARCHAR(255) UNIQUE NOT NULL,
            total_candidatos INTEGER DEFAULT 0,
            total_partidos INTEGER DEFAULT 0,
            fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)
        
        # Índices para mejorar rendimiento
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_partidos_nombre ON partidos(nombre_partido);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_categorias_nombre ON categorias(nombre_categoria);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_municipios_nombre ON municipios(nombre_municipio);")
        
        conn.commit()
        print("✅ Tablas adicionales creadas/verificadas exitosamente")
        
    except Exception as e:
        print(f"❌ Error creando tablas adicionales: {e}")
        conn.rollback()

def load_candidates_data():
    """Carga los datos de candidatos desde el archivo JSON"""
    candidates_file = Path("candidatos_municipios.json")
    
    if not candidates_file.exists():
        print("❌ Archivo candidatos_municipios.json no encontrado")
        return None
    
    try:
        with open(candidates_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✅ Datos cargados: {data['metadata']['total_candidatos']} candidatos")
        return data
    
    except Exception as e:
        print(f"❌ Error cargando archivo de candidatos: {e}")
        return None

def normalize_categoria(categoria):
    """Normaliza los nombres de categorías"""
    categoria = categoria.strip().upper()
    
    # Mapear variaciones a categorías estándar
    categoria_map = {
        'VICE INTENDENTE': 'VICEINTENDENTE',
        'CONCEJAL': 'CONCEJAL TITULAR',
        'CANDIDATO': 'CANDIDATO'
    }
    
    return categoria_map.get(categoria, categoria)

def populate_reference_tables(conn, candidates_data):
    """Pobla las tablas de referencia (partidos, categorías, municipios)"""
    cursor = conn.cursor()
    
    try:
        # Extraer datos únicos
        partidos = set()
        categorias = set()
        municipios = set()
        
        candidatos_por_municipio = candidates_data.get('candidatos_por_municipio', {})
        
        for municipio, candidates in candidatos_por_municipio.items():
            municipios.add(municipio)
            
            for candidate in candidates:
                partidos.add(candidate['partido'])
                categorias.add(normalize_categoria(candidate['categoria']))
        
        # Insertar partidos
        print(f"📊 Insertando {len(partidos)} partidos políticos...")
        for partido in partidos:
            try:
                cursor.execute("""
                INSERT OR IGNORE INTO partidos (nombre_partido, municipios_participa, total_candidatos) 
                VALUES (?, 0, 0)
                """, (partido,))
            except Exception as e:
                print(f"⚠️  Error insertando partido {partido}: {e}")
        
        # Insertar categorías con jerarquía
        categoria_jerarquia = {
            'INTENDENTE': 1,
            'VICEINTENDENTE': 2,
            'CONCEJAL TITULAR': 3,
            'CONCEJAL SUPLENTE': 4,
            'CANDIDATO': 5
        }
        
        print(f"📋 Insertando {len(categorias)} categorías electorales...")
        for categoria in categorias:
            jerarquia = categoria_jerarquia.get(categoria, 99)
            try:
                cursor.execute("""
                INSERT OR IGNORE INTO categorias (nombre_categoria, orden_jerarquia) 
                VALUES (?, ?)
                """, (categoria, jerarquia))
            except Exception as e:
                print(f"⚠️  Error insertando categoría {categoria}: {e}")
        
        # Insertar municipios
        print(f"🏛️  Insertando {len(municipios)} municipios...")
        for municipio in municipios:
            try:
                cursor.execute("""
                INSERT OR IGNORE INTO municipios (nombre_municipio) 
                VALUES (?)
                """, (municipio,))
            except Exception as e:
                print(f"⚠️  Error insertando municipio {municipio}: {e}")
        
        conn.commit()
        print("✅ Tablas de referencia pobladas exitosamente")
        
    except Exception as e:
        print(f"❌ Error poblando tablas de referencia: {e}")
        conn.rollback()

def insert_candidates(conn, candidates_data):
    """Inserta todos los candidatos en la base de datos"""
    cursor = conn.cursor()
    
    candidatos_por_municipio = candidates_data.get('candidatos_por_municipio', {})
    
    total_insertados = 0
    total_actualizados = 0
    total_errores = 0
    
    print(f"👥 Insertando candidatos en la base de datos...")
    print("=" * 60)
    
    for municipio, candidates in candidatos_por_municipio.items():
        print(f"📄 Procesando {municipio}: {len(candidates)} candidatos", end=" ")
        
        municipio_insertados = 0
        municipio_errores = 0
        
        for candidate in candidates:
            try:
                nombre = candidate['nombre_completo']
                dni = candidate.get('dni', '')
                categoria = normalize_categoria(candidate['categoria'])
                partido = candidate['partido']
                orden = candidate.get('orden', 0)
                
                # Intentar insertar candidato
                cursor.execute("""
                INSERT OR IGNORE INTO candidatos 
                (nombre_completo, dni, categoria, partido, municipio, orden_lista, fecha_extraccion)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (nombre, dni, categoria, partido, municipio, orden, datetime.now()))
                
                if cursor.rowcount > 0:
                    municipio_insertados += 1
                    total_insertados += 1
                else:
                    # Candidato ya existe, actualizar si es necesario
                    cursor.execute("""
                    UPDATE candidatos 
                    SET orden_lista = ?, fecha_extraccion = ?
                    WHERE dni = ? AND categoria = ? AND municipio = ? AND partido = ?
                    """, (orden, datetime.now(), dni, categoria, municipio, partido))
                    
                    if cursor.rowcount > 0:
                        total_actualizados += 1
                
            except Exception as e:
                municipio_errores += 1
                total_errores += 1
                if municipio_errores <= 3:  # Solo mostrar primeros 3 errores por municipio
                    print(f"\n   ⚠️  Error con candidato {nombre}: {str(e)[:50]}")
        
        if municipio_errores == 0:
            print(f"✅ {municipio_insertados} insertados")
        else:
            print(f"⚠️  {municipio_insertados} insertados, {municipio_errores} errores")
    
    try:
        conn.commit()
        print(f"\n📊 RESUMEN DE INSERCIÓN:")
        print(f"   ✅ Candidatos insertados: {total_insertados:,}")
        print(f"   🔄 Candidatos actualizados: {total_actualizados:,}")
        print(f"   ❌ Errores: {total_errores:,}")
        print(f"   📋 Total procesados: {total_insertados + total_actualizados + total_errores:,}")
        
    except Exception as e:
        print(f"❌ Error en commit final: {e}")
        conn.rollback()

def update_statistics(conn):
    """Actualiza las estadísticas en las tablas de referencia"""
    cursor = conn.cursor()
    
    try:
        print("📈 Actualizando estadísticas...")
        
        # Actualizar estadísticas de partidos
        cursor.execute("""
        UPDATE partidos 
        SET total_candidatos = (
            SELECT COUNT(*) FROM candidatos 
            WHERE candidatos.partido = partidos.nombre_partido
        ),
        municipios_participa = (
            SELECT COUNT(DISTINCT municipio) FROM candidatos 
            WHERE candidatos.partido = partidos.nombre_partido
        )
        """)
        
        # Actualizar estadísticas de municipios
        cursor.execute("""
        UPDATE municipios 
        SET total_candidatos = (
            SELECT COUNT(*) FROM candidatos 
            WHERE candidatos.municipio = municipios.nombre_municipio
        ),
        total_partidos = (
            SELECT COUNT(DISTINCT partido) FROM candidatos 
            WHERE candidatos.municipio = municipios.nombre_municipio
        )
        """)
        
        conn.commit()
        print("✅ Estadísticas actualizadas exitosamente")
        
    except Exception as e:
        print(f"❌ Error actualizando estadísticas: {e}")
        conn.rollback()

def create_analysis_views(conn):
    """Crea vistas para análisis electoral de candidatos"""
    cursor = conn.cursor()
    
    views = [
        # Vista resumen de candidatos por municipio
        ("vista_candidatos_por_municipio", """
        CREATE OR REPLACE VIEW vista_candidatos_por_municipio AS
        SELECT 
            m.nombre_municipio,
            COUNT(c.id) as total_candidatos,
            COUNT(DISTINCT c.partido) as total_partidos,
            COUNT(CASE WHEN c.categoria = 'INTENDENTE' THEN 1 END) as intendentes,
            COUNT(CASE WHEN c.categoria = 'VICEINTENDENTE' THEN 1 END) as viceintendentes,
            COUNT(CASE WHEN c.categoria = 'CONCEJAL TITULAR' THEN 1 END) as concejales_titulares,
            COUNT(CASE WHEN c.categoria = 'CONCEJAL SUPLENTE' THEN 1 END) as concejales_suplentes
        FROM municipios m
        LEFT JOIN candidatos c ON m.nombre_municipio = c.municipio
        GROUP BY m.nombre_municipio
        ORDER BY total_candidatos DESC
        """),
        
        # Vista de candidatos por partido
        ("vista_candidatos_por_partido", """
        CREATE OR REPLACE VIEW vista_candidatos_por_partido AS
        SELECT 
            p.nombre_partido,
            COUNT(c.id) as total_candidatos,
            COUNT(DISTINCT c.municipio) as municipios_participa,
            COUNT(CASE WHEN c.categoria = 'INTENDENTE' THEN 1 END) as candidatos_intendente,
            COUNT(CASE WHEN c.categoria = 'VICEINTENDENTE' THEN 1 END) as candidatos_viceintendente,
            COUNT(CASE WHEN c.categoria LIKE 'CONCEJAL%' THEN 1 END) as candidatos_concejal
        FROM partidos p
        LEFT JOIN candidatos c ON p.nombre_partido = c.partido
        GROUP BY p.nombre_partido
        ORDER BY total_candidatos DESC
        """),
        
        # Vista de candidatos completa con relaciones
        ("vista_candidatos_completa", """
        CREATE OR REPLACE VIEW vista_candidatos_completa AS
        SELECT 
            c.id,
            c.nombre_completo,
            c.dni,
            c.categoria,
            cat.orden_jerarquia,
            c.partido,
            c.municipio,
            c.orden_lista,
            c.fecha_extraccion,
            m.total_candidatos as candidatos_municipio,
            p.total_candidatos as candidatos_partido
        FROM candidatos c
        LEFT JOIN categorias cat ON c.categoria = cat.nombre_categoria
        LEFT JOIN municipios m ON c.municipio = m.nombre_municipio
        LEFT JOIN partidos p ON c.partido = p.nombre_partido
        ORDER BY c.municipio, cat.orden_jerarquia, c.orden_lista
        """)
    ]
    
    print("🔍 Creando vistas para análisis...")
    
    for view_name, view_sql in views:
        try:
            cursor.execute(view_sql)
            print(f"   ✅ Vista creada: {view_name}")
        except Exception as e:
            print(f"   ❌ Error creando vista {view_name}: {e}")
    
    try:
        conn.commit()
        print("✅ Todas las vistas creadas exitosamente")
    except Exception as e:
        print(f"❌ Error en commit de vistas: {e}")

def generate_final_report(conn):
    """Genera un reporte final de la integración"""
    cursor = conn.cursor()
    
    print("\n📊 REPORTE FINAL DE INTEGRACIÓN")
    print("=" * 50)
    
    # Estadísticas generales
    cursor.execute("SELECT COUNT(*) FROM candidatos")
    total_candidatos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM partidos WHERE total_candidatos > 0")
    total_partidos = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM municipios")
    total_municipios = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT categoria) FROM candidatos")
    total_categorias = cursor.fetchone()[0]
    
    print(f"👥 Total candidatos: {total_candidatos:,}")
    print(f"🏛️  Total municipios: {total_municipios}")
    print(f"🎯 Total partidos activos: {total_partidos}")
    print(f"📋 Total categorías: {total_categorias}")
    
    # Top 10 partidos por candidatos
    print(f"\n🏆 TOP 10 PARTIDOS:")
    cursor.execute("""
    SELECT nombre_partido, total_candidatos, municipios_participa 
    FROM partidos 
    WHERE total_candidatos > 0 
    ORDER BY total_candidatos DESC 
    LIMIT 10
    """)
    
    for i, (partido, candidatos, municipios) in enumerate(cursor.fetchall(), 1):
        print(f"   {i:2d}. {partido[:40]:<40} {candidatos:3d} candidatos ({municipios} municipios)")
    
    # Top 10 municipios por candidatos
    print(f"\n🏛️  TOP 10 MUNICIPIOS:")
    cursor.execute("""
    SELECT nombre_municipio, total_candidatos, total_partidos 
    FROM municipios 
    ORDER BY total_candidatos DESC 
    LIMIT 10
    """)
    
    for i, (municipio, candidatos, partidos) in enumerate(cursor.fetchall(), 1):
        print(f"   {i:2d}. {municipio:<30} {candidatos:3d} candidatos ({partidos} partidos)")
    
    print(f"\n✅ INTEGRACIÓN COMPLETA EXITOSA")

def main():
    """Función principal"""
    print("🗳️  INTEGRACIÓN DE CANDIDATOS A LA BASE DE DATOS")
    print("=" * 60)
    print("📋 Integrando 2,457 candidatos de 74 municipios")
    print("")
    
    # Conectar a la base de datos
    conn = connect_database()
    if not conn:
        return
    
    try:
        # Cargar datos de candidatos
        candidates_data = load_candidates_data()
        if not candidates_data:
            return
        
        print(f"📊 Datos a procesar:")
        print(f"   • {candidates_data['metadata']['total_candidatos']} candidatos")
        print(f"   • {candidates_data['metadata']['total_municipios_procesados']} municipios")
        print(f"   • {candidates_data['metadata']['total_partidos']} partidos")
        print("")
        
        # Crear tablas adicionales
        create_additional_tables(conn)
        
        # Poblar tablas de referencia
        populate_reference_tables(conn, candidates_data)
        
        # Insertar candidatos
        insert_candidates(conn, candidates_data)
        
        # Actualizar estadísticas
        update_statistics(conn)
        
        # Crear vistas para análisis
        create_analysis_views(conn)
        
        # Generar reporte final
        generate_final_report(conn)
        
        print(f"\n💾 Base de datos actualizada: elecciones_corrientes.db")
        print(f"🔍 Vistas disponibles para análisis:")
        print(f"   • vista_candidatos_por_municipio")
        print(f"   • vista_candidatos_por_partido")
        print(f"   • vista_candidatos_completa")
        
    finally:
        conn.close()
        print(f"\n✅ Conexión a base de datos cerrada")

if __name__ == "__main__":
    main()