#!/usr/bin/env python3
"""
Script para crear la base de datos SQLite y popular con todos los datos CSV
"""

import os
import sqlite3
import pandas as pd
import glob
import json
from datetime import datetime

def create_database_schema(db_path):
    """Crea la base de datos y las tablas"""
    
    print(f"🗄️  CREANDO BASE DE DATOS")
    print(f"=" * 35)
    
    try:
        # Crear conexión a SQLite
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print(f"📂 Base de datos: {db_path}")
        
        # Crear tabla principal con esquema mejorado
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS elecciones_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            archivo_origen VARCHAR(255),
            fecha_importacion DATETIME DEFAULT CURRENT_TIMESTAMP,
            mesa INTEGER NOT NULL,
            municipio VARCHAR(255) NOT NULL,
            circuito VARCHAR(500),
            escuela VARCHAR(500),
            partido VARCHAR(500) NOT NULL,
            gobernador_votos INTEGER DEFAULT 0,
            gobernador_porcentaje VARCHAR(50),
            senadores_votos INTEGER DEFAULT 0,
            senadores_porcentaje VARCHAR(50),
            diputados_votos INTEGER DEFAULT 0,
            diputados_porcentaje VARCHAR(50),
            intendente_votos INTEGER DEFAULT 0,
            intendente_porcentaje VARCHAR(50),
            concejales_votos INTEGER DEFAULT 0,
            concejales_porcentaje VARCHAR(50)
        );
        """
        
        cursor.execute(create_table_sql)
        
        # Crear índices para mejorar rendimiento
        indices_sql = [
            "CREATE INDEX IF NOT EXISTS idx_municipio ON elecciones_data(municipio);",
            "CREATE INDEX IF NOT EXISTS idx_mesa ON elecciones_data(mesa);",
            "CREATE INDEX IF NOT EXISTS idx_partido ON elecciones_data(partido);",
            "CREATE INDEX IF NOT EXISTS idx_archivo ON elecciones_data(archivo_origen);",
        ]
        
        for idx_sql in indices_sql:
            cursor.execute(idx_sql)
        
        # Crear tabla de resumen por municipio
        create_summary_table_sql = """
        CREATE TABLE IF NOT EXISTS resumen_municipios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            municipio VARCHAR(255) NOT NULL UNIQUE,
            total_mesas INTEGER,
            total_partidos INTEGER,
            total_registros INTEGER,
            fecha_procesamiento DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_summary_table_sql)
        
        conn.commit()
        print(f"✅ Tablas creadas exitosamente")
        
        return conn
        
    except Exception as e:
        print(f"❌ Error creando base de datos: {e}")
        return None

def clean_percentage_value(value):
    """Limpia los valores de porcentaje"""
    if pd.isna(value) or value == '' or value is None:
        return None
    
    # Convertir a string y limpiar
    str_value = str(value).strip()
    
    # Si está vacío después de limpiar
    if not str_value or str_value.lower() == 'nan':
        return None
    
    # Reemplazar coma por punto para decimales
    str_value = str_value.replace(',', '.')
    
    return str_value

def clean_vote_value(value):
    """Limpia los valores de votos"""
    if pd.isna(value) or value == '' or value is None:
        return 0
    
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0

def import_csv_file(conn, file_path):
    """Importa un archivo CSV específico a la base de datos"""
    
    try:
        file_name = os.path.basename(file_path)
        print(f"📥 Importando: {file_name}")
        
        # Leer CSV con pandas
        df = pd.read_csv(file_path, sep=';', encoding='utf-8')
        
        print(f"   📊 Filas encontradas: {len(df)}")
        
        # Preparar datos para inserción
        records = []
        
        for _, row in df.iterrows():
            record = (
                file_name,  # archivo_origen
                clean_vote_value(row.get('Mesa', 0)),  # mesa
                str(row.get('Municipio', '')).strip(),  # municipio
                str(row.get('Circuito', '')).strip(),  # circuito
                str(row.get('Escuela', '')).strip(),  # escuela
                str(row.get('Partido', '')).strip(),  # partido
                clean_vote_value(row.get('Gobernador', 0)),  # gobernador_votos
                clean_percentage_value(row.get('Porcentaje')),  # gobernador_porcentaje
                clean_vote_value(row.get('Senadores', 0)),  # senadores_votos
                clean_percentage_value(row.get('Porcentaje.1')),  # senadores_porcentaje
                clean_vote_value(row.get('Diputados', 0)),  # diputados_votos
                clean_percentage_value(row.get('Porcentaje.2')),  # diputados_porcentaje
                clean_vote_value(row.get('Intendente', 0)),  # intendente_votos
                clean_percentage_value(row.get('Porcentaje.3')),  # intendente_porcentaje
                clean_vote_value(row.get('Concejales', 0)),  # concejales_votos
                clean_percentage_value(row.get('Porcentaje.4'))  # concejales_porcentaje
            )
            records.append(record)
        
        # Insertar datos en lotes
        insert_sql = """
        INSERT INTO elecciones_data (
            archivo_origen, mesa, municipio, circuito, escuela, partido,
            gobernador_votos, gobernador_porcentaje, senadores_votos, senadores_porcentaje,
            diputados_votos, diputados_porcentaje, intendente_votos, intendente_porcentaje,
            concejales_votos, concejales_porcentaje
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        cursor = conn.cursor()
        cursor.executemany(insert_sql, records)
        conn.commit()
        
        print(f"   ✅ Importados {len(records)} registros")
        return len(records)
        
    except Exception as e:
        print(f"   ❌ Error importando {file_name}: {e}")
        return 0

def import_all_csv_files(conn):
    """Importa todos los archivos CSV"""
    
    print(f"\n📥 IMPORTANDO TODOS LOS ARCHIVOS CSV")
    print(f"=" * 45)
    
    dataraw_path = "/Users/guillermobusso/Desktop/elecciones/dataraw"
    csv_files = glob.glob(os.path.join(dataraw_path, "*.csv"))
    
    print(f"📁 Archivos encontrados: {len(csv_files)}")
    
    total_records = 0
    successful_imports = 0
    failed_imports = 0
    
    for i, file_path in enumerate(csv_files, 1):
        print(f"\n[{i:2d}/{len(csv_files)}]", end=" ")
        
        records_imported = import_csv_file(conn, file_path)
        
        if records_imported > 0:
            total_records += records_imported
            successful_imports += 1
        else:
            failed_imports += 1
    
    # Crear resumen por municipio
    print(f"\n📊 GENERANDO RESUMEN POR MUNICIPIO")
    print(f"=" * 40)
    
    cursor = conn.cursor()
    
    # Limpiar tabla de resumen
    cursor.execute("DELETE FROM resumen_municipios")
    
    # Generar estadísticas por municipio
    summary_sql = """
    INSERT INTO resumen_municipios (municipio, total_mesas, total_partidos, total_registros)
    SELECT 
        municipio,
        COUNT(DISTINCT mesa) as total_mesas,
        COUNT(DISTINCT partido) as total_partidos,
        COUNT(*) as total_registros
    FROM elecciones_data 
    GROUP BY municipio
    ORDER BY municipio
    """
    
    cursor.execute(summary_sql)
    conn.commit()
    
    # Mostrar resumen final
    print(f"\n" + "=" * 50)
    print(f"📊 RESUMEN DE IMPORTACIÓN")
    print(f"=" * 50)
    print(f"✅ Importaciones exitosas: {successful_imports}")
    print(f"❌ Importaciones fallidas: {failed_imports}")
    print(f"📝 Total de registros: {total_records:,}")
    
    return total_records

def create_database_views(conn):
    """Crea vistas útiles para análisis"""
    
    print(f"\n🔍 CREANDO VISTAS DE ANÁLISIS")
    print(f"=" * 35)
    
    cursor = conn.cursor()
    
    views = [
        # Vista de totales por municipio y partido
        """
        CREATE VIEW IF NOT EXISTS vista_totales_municipio_partido AS
        SELECT 
            municipio,
            partido,
            SUM(gobernador_votos) as total_gobernador,
            SUM(senadores_votos) as total_senadores,
            SUM(diputados_votos) as total_diputados,
            SUM(intendente_votos) as total_intendente,
            SUM(concejales_votos) as total_concejales,
            COUNT(DISTINCT mesa) as mesas_reportadas
        FROM elecciones_data
        GROUP BY municipio, partido
        ORDER BY municipio, total_gobernador DESC
        """,
        
        # Vista de resumen por municipio
        """
        CREATE VIEW IF NOT EXISTS vista_resumen_municipio AS
        SELECT 
            municipio,
            COUNT(DISTINCT mesa) as total_mesas,
            COUNT(DISTINCT partido) as partidos_participantes,
            SUM(gobernador_votos) as votos_totales_gobernador,
            SUM(senadores_votos) as votos_totales_senadores,
            COUNT(*) as registros_totales
        FROM elecciones_data
        GROUP BY municipio
        ORDER BY votos_totales_gobernador DESC
        """,
        
        # Vista de partidos más votados
        """
        CREATE VIEW IF NOT EXISTS vista_partidos_mas_votados AS
        SELECT 
            partido,
            SUM(gobernador_votos) as votos_totales,
            COUNT(DISTINCT municipio) as municipios_presentes,
            COUNT(DISTINCT mesa) as mesas_totales,
            ROUND(AVG(CAST(REPLACE(gobernador_porcentaje, ',', '.') AS REAL)), 2) as porcentaje_promedio
        FROM elecciones_data
        WHERE gobernador_votos > 0
        GROUP BY partido
        ORDER BY votos_totales DESC
        """
    ]
    
    for i, view_sql in enumerate(views, 1):
        try:
            cursor.execute(view_sql)
            print(f"   ✅ Vista {i} creada")
        except Exception as e:
            print(f"   ❌ Error creando vista {i}: {e}")
    
    conn.commit()

def verify_database_integrity(conn):
    """Verifica la integridad de los datos importados"""
    
    print(f"\n🔍 VERIFICACIÓN DE INTEGRIDAD")
    print(f"=" * 35)
    
    cursor = conn.cursor()
    
    # Estadísticas generales
    stats_queries = [
        ("Total de registros", "SELECT COUNT(*) FROM elecciones_data"),
        ("Municipios únicos", "SELECT COUNT(DISTINCT municipio) FROM elecciones_data"),
        ("Mesas únicas", "SELECT COUNT(DISTINCT mesa) FROM elecciones_data"),
        ("Partidos únicos", "SELECT COUNT(DISTINCT partido) FROM elecciones_data"),
        ("Archivos procesados", "SELECT COUNT(DISTINCT archivo_origen) FROM elecciones_data"),
    ]
    
    for description, query in stats_queries:
        try:
            result = cursor.execute(query).fetchone()[0]
            print(f"📊 {description}: {result:,}")
        except Exception as e:
            print(f"❌ Error en {description}: {e}")
    
    # Top 5 municipios con más votos
    print(f"\n🏆 TOP 5 MUNICIPIOS POR VOTOS (Gobernador):")
    try:
        top_municipios = cursor.execute("""
            SELECT municipio, SUM(gobernador_votos) as total_votos
            FROM elecciones_data
            GROUP BY municipio
            ORDER BY total_votos DESC
            LIMIT 5
        """).fetchall()
        
        for i, (municipio, votos) in enumerate(top_municipios, 1):
            print(f"   {i}. {municipio}: {votos:,} votos")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Función principal"""
    print(f"🚀 CREACIÓN E IMPORTACIÓN DE BASE DE DATOS")
    print(f"=" * 55)
    
    # Definir ruta de la base de datos
    db_path = "/Users/guillermobusso/Desktop/elecciones/elecciones_corrientes.db"
    
    try:
        # Crear base de datos y esquema
        conn = create_database_schema(db_path)
        if not conn:
            return False
        
        # Importar todos los archivos CSV
        total_records = import_all_csv_files(conn)
        
        if total_records > 0:
            # Crear vistas
            create_database_views(conn)
            
            # Verificar integridad
            verify_database_integrity(conn)
            
            print(f"\n🎉 ¡BASE DE DATOS CREADA EXITOSAMENTE!")
            print(f"📍 Ubicación: {db_path}")
            print(f"📊 Total de registros: {total_records:,}")
            
            return True
        else:
            print(f"\n❌ No se importaron datos")
            return False
            
    except Exception as e:
        print(f"❌ Error general: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    main()