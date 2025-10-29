import sqlite3
import json
from datetime import datetime

def create_escuelas_geocoded_table():
    """Crea tabla de escuelas geocodificadas e inserta los datos"""
    
    # Conectar a la base de datos
    print("Conectando a elecciones_corrientes.db...")
    conn = sqlite3.connect('elecciones_corrientes.db')
    cursor = conn.cursor()
    
    # Crear tabla escuelas_geocoded
    print("Creando tabla escuelas_geocoded...")
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS escuelas_geocoded (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        db_school_name VARCHAR(500) NOT NULL UNIQUE,
        geocoded_school_name VARCHAR(500),
        latitude REAL,
        longitude REAL,
        localidad VARCHAR(255),
        domicilio VARCHAR(500),
        match_type VARCHAR(50),
        similarity REAL,
        geocoded BOOLEAN,
        fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
    
    cursor.execute(create_table_sql)
    
    # Crear índices separadamente
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_db_school_name ON escuelas_geocoded(db_school_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_coordinates ON escuelas_geocoded(latitude, longitude)")
    print("✅ Tabla escuelas_geocoded creada")
    
    # Cargar datos del JSON
    print("Cargando datos del JSON...")
    with open('escuelas_elecciones_geocoded_improved.json', 'r', encoding='utf-8') as f:
        escuelas_data = json.load(f)
    
    print(f"Cargadas {len(escuelas_data)} escuelas del JSON")
    
    # Preparar datos para inserción
    print("Insertando datos en la tabla...")
    insert_sql = """
    INSERT OR REPLACE INTO escuelas_geocoded 
    (db_school_name, geocoded_school_name, latitude, longitude, localidad, 
     domicilio, match_type, similarity, geocoded)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    inserted_count = 0
    failed_count = 0
    
    for escuela in escuelas_data:
        try:
            cursor.execute(insert_sql, (
                escuela['db_school_name'],
                escuela['geocoded_school_name'],
                escuela['latitude'],
                escuela['longitude'],
                escuela['localidad'],
                escuela['domicilio'],
                escuela['match_type'],
                escuela['similarity'],
                escuela['geocoded']
            ))
            inserted_count += 1
        except Exception as e:
            print(f"Error insertando {escuela['db_school_name']}: {e}")
            failed_count += 1
    
    # Confirmar cambios
    conn.commit()
    
    print(f"✅ Datos insertados exitosamente")
    print(f"   - Registros insertados: {inserted_count}")
    print(f"   - Fallos: {failed_count}")
    
    # Verificar la tabla
    print("\nVerificando tabla creada...")
    cursor.execute("SELECT COUNT(*) FROM escuelas_geocoded")
    total_records = cursor.fetchone()[0]
    print(f"Total de registros en escuelas_geocoded: {total_records}")
    
    # Verificar estructura
    cursor.execute("PRAGMA table_info(escuelas_geocoded)")
    columns = cursor.fetchall()
    print("\nColumnas de la tabla escuelas_geocoded:")
    for col in columns:
        print(f"  - {col[1]} ({col[2]})")
    
    # Mostrar algunos ejemplos
    print("\nPrimeros 5 registros:")
    cursor.execute("""
        SELECT db_school_name, latitude, longitude, localidad 
        FROM escuelas_geocoded 
        LIMIT 5
    """)
    
    for row in cursor.fetchall():
        print(f"  - {row[0][:50]}... | Lat: {row[1]} | Lon: {row[2]} | {row[3]}")
    
    # Verificar relación con tabla elecciones_data
    print("\nVerificando relación con tabla elecciones_data...")
    cursor.execute("""
        SELECT COUNT(DISTINCT e.escuela) as escuelas_elecciones,
               COUNT(DISTINCT eg.db_school_name) as escuelas_geocoded,
               COUNT(DISTINCT e.escuela) - COUNT(DISTINCT eg.db_school_name) as diferencia
        FROM elecciones_data e
        LEFT JOIN escuelas_geocoded eg ON e.escuela = eg.db_school_name
    """)
    
    stats = cursor.fetchone()
    print(f"  - Escuelas únicas en elecciones_data: {stats[0]}")
    print(f"  - Escuelas geocodificadas: {stats[1]}")
    print(f"  - Escuelas sin geocodificar: {stats[2]}")
    
    # Verificar escuelas sin match
    if stats[2] > 0:
        print(f"\nEscuelas sin geocodificar:")
        cursor.execute("""
            SELECT DISTINCT e.escuela
            FROM elecciones_data e
            LEFT JOIN escuelas_geocoded eg ON e.escuela = eg.db_school_name
            WHERE eg.db_school_name IS NULL
        """)
        
        unmatched = cursor.fetchall()
        for school in unmatched:
            print(f"  - {school[0]}")
    
    # Estadísticas por tipo de match
    print("\nEstadísticas por tipo de match:")
    cursor.execute("""
        SELECT match_type, COUNT(*) as cantidad
        FROM escuelas_geocoded
        GROUP BY match_type
        ORDER BY cantidad DESC
    """)
    
    for row in cursor.fetchall():
        print(f"  - {row[0]}: {row[1]} escuelas")
    
    conn.close()
    print("\n🎉 Tabla escuelas_geocoded creada e insertada exitosamente!")
    
    return {
        'total_inserted': inserted_count,
        'failed': failed_count,
        'total_records': total_records
    }

if __name__ == "__main__":
    result = create_escuelas_geocoded_table()