#!/usr/bin/env python3
"""
MIGRACIÓN DE BASE DE DATOS SQLITE A MYSQL CLOUD
Migra toda la base de datos electoral a MySQL en la nube
"""

import sqlite3
import pymysql
import sys
from datetime import datetime
import json

# CONFIGURACIÓN DE CONEXIONES
SQLITE_DB = 'elecciones_corrientes.db'

MYSQL_CONFIG = {
    'host': 'srv1183.hstgr.io',
    'user': 'u247659487_elecctes1',
    'password': 'SoftlystBI@123',
    'database': 'u247659487_elecctes',
    'charset': 'utf8mb4',
    'autocommit': True
}

def connect_sqlite():
    """Conecta a la base de datos SQLite local"""
    try:
        conn = sqlite3.connect(SQLITE_DB)
        conn.row_factory = sqlite3.Row  # Para acceder por nombre de columna
        print("✅ Conectado a SQLite local")
        return conn
    except Exception as e:
        print(f"❌ Error conectando a SQLite: {e}")
        return None

def connect_mysql():
    """Conecta a la base de datos MySQL en la nube"""
    try:
        conn = pymysql.connect(**MYSQL_CONFIG)
        print("✅ Conectado a MySQL en la nube")
        return conn
    except Exception as e:
        print(f"❌ Error conectando a MySQL: {e}")
        print("   Verifica las credenciales y conectividad de red")
        return None

def get_sqlite_tables(sqlite_conn):
    """Obtiene lista de tablas de SQLite"""
    cursor = sqlite_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"📋 Tablas encontradas en SQLite: {len(tables)}")
    for table in tables:
        print(f"   • {table}")
    return tables

def create_mysql_schema(mysql_conn):
    """Crea el esquema de tablas en MySQL"""
    cursor = mysql_conn.cursor()
    
    # SQL para crear tablas en MySQL con tipos de datos apropiados
    create_tables_sql = {
        'municipios': """
        CREATE TABLE IF NOT EXISTS municipios (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nombre_municipio VARCHAR(255) UNIQUE NOT NULL,
            total_candidatos INT DEFAULT 0,
            total_partidos INT DEFAULT 0,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_municipios_nombre (nombre_municipio)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """,
        
        'partidos': """
        CREATE TABLE IF NOT EXISTS partidos (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nombre_partido VARCHAR(255) UNIQUE NOT NULL,
            abreviatura VARCHAR(50),
            municipios_participa INT DEFAULT 0,
            total_candidatos INT DEFAULT 0,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_partidos_nombre (nombre_partido)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """,
        
        'categorias': """
        CREATE TABLE IF NOT EXISTS categorias (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nombre_categoria VARCHAR(100) UNIQUE NOT NULL,
            descripcion TEXT,
            orden_jerarquia INT DEFAULT 0,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_categorias_nombre (nombre_categoria)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """,
        
        'candidatos': """
        CREATE TABLE IF NOT EXISTS candidatos (
            id INT AUTO_INCREMENT PRIMARY KEY,
            nombre_completo VARCHAR(255) NOT NULL,
            dni VARCHAR(20) NOT NULL,
            categoria VARCHAR(50) NOT NULL,
            partido VARCHAR(255) NOT NULL,
            municipio VARCHAR(255) NOT NULL,
            orden_lista INT DEFAULT 0,
            fecha_extraccion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_candidato (dni, categoria, municipio, partido),
            INDEX idx_candidatos_municipio (municipio),
            INDEX idx_candidatos_partido (partido),
            INDEX idx_candidatos_categoria (categoria),
            INDEX idx_candidatos_dni (dni)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """,
        
        'elecciones_data': """
        CREATE TABLE IF NOT EXISTS elecciones_data (
            id INT AUTO_INCREMENT PRIMARY KEY,
            archivo_origen VARCHAR(255),
            fecha_importacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            mesa INT NOT NULL,
            municipio VARCHAR(255) NOT NULL,
            circuito VARCHAR(500),
            escuela VARCHAR(500),
            partido VARCHAR(500) NOT NULL,
            gobernador_votos INT DEFAULT 0,
            gobernador_porcentaje VARCHAR(50),
            senadores_votos INT DEFAULT 0,
            senadores_porcentaje VARCHAR(50),
            diputados_votos INT DEFAULT 0,
            diputados_porcentaje VARCHAR(50),
            intendente_votos INT DEFAULT 0,
            intendente_porcentaje VARCHAR(50),
            concejales_votos INT DEFAULT 0,
            concejales_porcentaje VARCHAR(50),
            INDEX idx_municipio (municipio),
            INDEX idx_mesa (mesa),
            INDEX idx_partido (partido),
            INDEX idx_archivo (archivo_origen)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """,
        
        'resumen_municipios': """
        CREATE TABLE IF NOT EXISTS resumen_municipios (
            id INT AUTO_INCREMENT PRIMARY KEY,
            municipio VARCHAR(255) UNIQUE NOT NULL,
            total_mesas INT DEFAULT 0,
            total_votos INT DEFAULT 0,
            total_partidos INT DEFAULT 0,
            fecha_calculo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_resumen_municipio (municipio)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
    }
    
    print("🏗️  Creando estructura de tablas en MySQL...")
    
    for table_name, create_sql in create_tables_sql.items():
        try:
            cursor.execute(create_sql)
            print(f"   ✅ {table_name}")
        except Exception as e:
            print(f"   ❌ Error creando {table_name}: {e}")
    
    mysql_conn.commit()
    print("✅ Estructura de tablas creada en MySQL")

def migrate_table_data(sqlite_conn, mysql_conn, table_name):
    """Migra los datos de una tabla específica"""
    sqlite_cursor = sqlite_conn.cursor()
    mysql_cursor = mysql_conn.cursor()
    
    try:
        # Obtener datos de SQLite
        sqlite_cursor.execute(f"SELECT * FROM {table_name}")
        rows = sqlite_cursor.fetchall()
        
        if not rows:
            print(f"   ⚠️  {table_name}: Sin datos para migrar")
            return 0
        
        # Obtener nombres de columnas
        column_names = [description[0] for description in sqlite_cursor.description]
        
        # Filtrar columnas problemáticas (como id autoincrement)
        filtered_columns = [col for col in column_names if col != 'id']
        
        if not filtered_columns:
            print(f"   ⚠️  {table_name}: Sin columnas válidas para migrar")
            return 0
        
        # Preparar la consulta INSERT para MySQL
        placeholders = ', '.join(['%s'] * len(filtered_columns))
        columns_str = ', '.join(filtered_columns)
        insert_sql = f"INSERT IGNORE INTO {table_name} ({columns_str}) VALUES ({placeholders})"
        
        # Preparar datos para inserción
        data_to_insert = []
        for row in rows:
            row_data = []
            for col in filtered_columns:
                value = row[col]
                # Convertir None a NULL
                if value is None:
                    row_data.append(None)
                # Manejar fechas/timestamps
                elif isinstance(value, str) and ('T' in value or '-' in value):
                    row_data.append(value)
                else:
                    row_data.append(value)
            data_to_insert.append(tuple(row_data))
        
        # Insertar datos en lotes
        batch_size = 1000
        inserted_count = 0
        
        for i in range(0, len(data_to_insert), batch_size):
            batch = data_to_insert[i:i + batch_size]
            try:
                mysql_cursor.executemany(insert_sql, batch)
                inserted_count += len(batch)
            except Exception as e:
                print(f"   ⚠️  Error en lote {i//batch_size + 1}: {e}")
                # Intentar insertar fila por fila en caso de error
                for row_data in batch:
                    try:
                        mysql_cursor.execute(insert_sql, row_data)
                        inserted_count += 1
                    except Exception as row_error:
                        # Silenciosamente continuar con duplicados
                        if 'Duplicate entry' not in str(row_error):
                            print(f"      Error fila: {row_error}")
        
        mysql_conn.commit()
        print(f"   ✅ {table_name}: {inserted_count:,} registros migrados")
        return inserted_count
        
    except Exception as e:
        print(f"   ❌ Error migrando {table_name}: {e}")
        return 0

def create_mysql_views(mysql_conn):
    """Crea las vistas en MySQL"""
    cursor = mysql_conn.cursor()
    
    views_sql = {
        'vista_candidatos_por_municipio': """
        CREATE OR REPLACE VIEW vista_candidatos_por_municipio AS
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
        
        'vista_candidatos_por_partido': """
        CREATE OR REPLACE VIEW vista_candidatos_por_partido AS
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
        
        'vista_alcance_partidos': """
        CREATE OR REPLACE VIEW vista_alcance_partidos AS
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
        
        'vista_candidatos_completa': """
        CREATE OR REPLACE VIEW vista_candidatos_completa AS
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
            c.fecha_extraccion
        FROM candidatos c
        ORDER BY c.municipio, orden_jerarquia, c.orden_lista;
        """
    }
    
    print("🔍 Creando vistas en MySQL...")
    
    for view_name, view_sql in views_sql.items():
        try:
            cursor.execute(view_sql)
            print(f"   ✅ {view_name}")
        except Exception as e:
            print(f"   ❌ Error creando vista {view_name}: {e}")
    
    mysql_conn.commit()
    print("✅ Vistas creadas en MySQL")

def verify_migration(sqlite_conn, mysql_conn):
    """Verifica que la migración fue exitosa"""
    print("\n🔍 VERIFICANDO MIGRACIÓN...")
    print("-" * 50)
    
    sqlite_cursor = sqlite_conn.cursor()
    mysql_cursor = mysql_conn.cursor()
    
    # Obtener tablas principales
    main_tables = ['candidatos', 'partidos', 'municipios', 'categorias', 'elecciones_data']
    
    verification_results = {}
    
    for table in main_tables:
        try:
            # Contar registros en SQLite
            sqlite_cursor.execute(f"SELECT COUNT(*) FROM {table}")
            sqlite_count = sqlite_cursor.fetchone()[0]
            
            # Contar registros en MySQL
            mysql_cursor.execute(f"SELECT COUNT(*) FROM {table}")
            mysql_count = mysql_cursor.fetchone()[0]
            
            verification_results[table] = {
                'sqlite': sqlite_count,
                'mysql': mysql_count,
                'success': sqlite_count == mysql_count
            }
            
            status = "✅" if sqlite_count == mysql_count else "⚠️ "
            print(f"   {status} {table:<20} SQLite: {sqlite_count:>6,} | MySQL: {mysql_count:>6,}")
            
        except Exception as e:
            print(f"   ❌ Error verificando {table}: {e}")
            verification_results[table] = {'error': str(e)}
    
    return verification_results

def generate_migration_report(verification_results):
    """Genera reporte final de migración"""
    print("\n📊 REPORTE FINAL DE MIGRACIÓN")
    print("=" * 60)
    print(f"📅 Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 Destino: {MYSQL_CONFIG['host']}/{MYSQL_CONFIG['database']}")
    print("")
    
    total_tables = len(verification_results)
    successful_tables = sum(1 for result in verification_results.values() 
                          if result.get('success', False))
    
    total_records_sqlite = sum(result.get('sqlite', 0) for result in verification_results.values())
    total_records_mysql = sum(result.get('mysql', 0) for result in verification_results.values())
    
    print(f"📋 Tablas migradas: {successful_tables}/{total_tables}")
    print(f"📊 Registros SQLite: {total_records_sqlite:,}")
    print(f"📊 Registros MySQL: {total_records_mysql:,}")
    
    success_rate = (successful_tables / total_tables * 100) if total_tables > 0 else 0
    print(f"✅ Tasa de éxito: {success_rate:.1f}%")
    
    if success_rate == 100:
        print(f"\n🎉 ¡MIGRACIÓN COMPLETADA EXITOSAMENTE!")
        print(f"✅ Todos los datos han sido migrados correctamente")
    else:
        print(f"\n⚠️  Migración completada con observaciones")
        print(f"💡 Revisar tablas con inconsistencias")
    
    print(f"\n💾 ACCESO A LA BASE DE DATOS EN LA NUBE:")
    print(f"   Host: {MYSQL_CONFIG['host']}")
    print(f"   Base de datos: {MYSQL_CONFIG['database']}")
    print(f"   Usuario: {MYSQL_CONFIG['user']}")
    
    return success_rate == 100

def main():
    """Función principal de migración"""
    print("🚀 MIGRACIÓN DE BASE DE DATOS ELECTORAL A MYSQL CLOUD")
    print("=" * 70)
    print(f"📂 Origen: {SQLITE_DB}")
    print(f"☁️  Destino: {MYSQL_CONFIG['host']}/{MYSQL_CONFIG['database']}")
    print("")
    
    # Conectar a ambas bases de datos
    sqlite_conn = connect_sqlite()
    if not sqlite_conn:
        sys.exit(1)
    
    mysql_conn = connect_mysql()
    if not mysql_conn:
        sys.exit(1)
    
    try:
        # Obtener tablas de SQLite
        tables = get_sqlite_tables(sqlite_conn)
        
        # Crear esquema en MySQL
        create_mysql_schema(mysql_conn)
        
        # Migrar datos tabla por tabla
        print(f"\n📦 MIGRANDO DATOS...")
        print("-" * 40)
        
        # Orden específico para respetar dependencias
        migration_order = ['municipios', 'partidos', 'categorias', 'candidatos', 'elecciones_data', 'resumen_municipios']
        
        total_migrated = 0
        for table in migration_order:
            if table in tables:
                migrated = migrate_table_data(sqlite_conn, mysql_conn, table)
                total_migrated += migrated
        
        # Crear vistas
        create_mysql_views(mysql_conn)
        
        # Verificar migración
        verification_results = verify_migration(sqlite_conn, mysql_conn)
        
        # Generar reporte
        success = generate_migration_report(verification_results)
        
        if success:
            print(f"\n🎯 MIGRACIÓN EXITOSA")
            print(f"📊 {total_migrated:,} registros migrados")
            print(f"☁️  Base de datos lista en la nube")
        
    except Exception as e:
        print(f"\n❌ Error durante la migración: {e}")
        
    finally:
        sqlite_conn.close()
        mysql_conn.close()
        print(f"\n✅ Conexiones cerradas")

if __name__ == "__main__":
    main()