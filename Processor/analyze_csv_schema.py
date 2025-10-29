#!/usr/bin/env python3
"""
Script para analizar todos los archivos CSV y determinar el esquema común
"""

import os
import pandas as pd
import glob
from collections import defaultdict

def analyze_csv_files():
    """Analiza todos los archivos CSV para determinar el esquema común"""
    
    dataraw_path = "/Users/guillermobusso/Desktop/elecciones/dataraw"
    csv_files = glob.glob(os.path.join(dataraw_path, "*.csv"))
    
    print(f"🔍 ANÁLISIS DE ESQUEMA CSV")
    print(f"=" * 40)
    print(f"📁 Archivos encontrados: {len(csv_files)}")
    
    # Almacenar información del esquema
    schemas = []
    column_stats = defaultdict(set)
    data_types = defaultdict(set)
    
    # Analizar una muestra de archivos para determinar estructura
    sample_files = csv_files[:5] + csv_files[-5:]  # Primeros y últimos 5
    
    for i, file_path in enumerate(sample_files):
        try:
            file_name = os.path.basename(file_path)
            print(f"\n📄 [{i+1}] Analizando: {file_name}")
            
            # Leer el archivo CSV
            df = pd.read_csv(file_path, sep=';', encoding='utf-8')
            
            print(f"   📊 Filas: {len(df)}, Columnas: {len(df.columns)}")
            print(f"   📋 Columnas: {list(df.columns)}")
            
            # Guardar información del esquema
            schema_info = {
                'file': file_name,
                'rows': len(df),
                'columns': list(df.columns),
                'dtypes': dict(df.dtypes.astype(str))
            }
            schemas.append(schema_info)
            
            # Agregar a estadísticas globales
            for col in df.columns:
                column_stats[col].add(file_name)
                data_types[col].add(str(df[col].dtype))
            
            # Mostrar muestra de datos
            print(f"   📝 Muestra de datos:")
            for idx, row in df.head(2).iterrows():
                print(f"      Fila {idx + 1}: {dict(row)}")
                
        except Exception as e:
            print(f"   ❌ Error procesando {file_name}: {e}")
    
    # Determinar esquema común
    print(f"\n" + "=" * 50)
    print(f"📊 ANÁLISIS DE ESQUEMA COMÚN")
    print(f"=" * 50)
    
    # Columnas que aparecen en todos los archivos
    all_files_count = len(sample_files)
    common_columns = [col for col, files in column_stats.items() 
                     if len(files) >= all_files_count * 0.8]  # Al menos 80% de archivos
    
    print(f"🔧 Columnas comunes encontradas: {len(common_columns)}")
    for col in common_columns:
        types = list(data_types[col])
        print(f"   • {col}: {types[0] if len(types) == 1 else types}")
    
    # Generar esquema de base de datos
    return generate_database_schema(common_columns, schemas)

def generate_database_schema(common_columns, schemas):
    """Genera el esquema de base de datos basado en las columnas comunes"""
    
    print(f"\n🗄️  ESQUEMA DE BASE DE DATOS PROPUESTO")
    print(f"=" * 45)
    
    # Mapear tipos de pandas a tipos SQL
    type_mapping = {
        'object': 'TEXT',
        'int64': 'INTEGER',
        'float64': 'REAL',
        'bool': 'BOOLEAN',
        'datetime64[ns]': 'DATETIME'
    }
    
    schema = {}
    
    # Analizar cada columna común
    for col in common_columns:
        # Determinar el tipo más apropiado
        sample_values = []
        is_numeric = False
        max_length = 0
        
        for schema_info in schemas:
            if col in schema_info['columns']:
                dtype = schema_info['dtypes'].get(col, 'object')
                if dtype in ['int64', 'float64']:
                    is_numeric = True
                elif dtype == 'object':
                    max_length = max(max_length, 255)  # Estimación conservadora
        
        # Asignar tipo SQL
        if is_numeric:
            if 'Porcentaje' in col or any(x in col.lower() for x in ['percent', 'porcentaje']):
                sql_type = 'REAL'
            elif col in ['Mesa', 'Gobernador', 'Senadores', 'Diputados', 'Intendente', 'Concejales']:
                sql_type = 'INTEGER'
            else:
                sql_type = 'REAL'
        else:
            if col in ['Mesa']:
                sql_type = 'INTEGER'
            elif max_length > 0:
                sql_type = f'VARCHAR({max(max_length, 255)})'
            else:
                sql_type = 'TEXT'
        
        schema[col] = sql_type
    
    # Mostrar esquema propuesto
    print(f"📋 Tabla: elecciones_data")
    print(f"🔧 Columnas:")
    for col, sql_type in schema.items():
        print(f"   • {col:<25} {sql_type}")
    
    # Agregar columnas adicionales útiles
    additional_columns = {
        'id': 'INTEGER PRIMARY KEY AUTOINCREMENT',
        'archivo_origen': 'VARCHAR(255)',
        'fecha_importacion': 'DATETIME DEFAULT CURRENT_TIMESTAMP'
    }
    
    print(f"\n🔧 Columnas adicionales propuestas:")
    for col, sql_type in additional_columns.items():
        print(f"   • {col:<25} {sql_type}")
    
    # Combinar esquemas
    full_schema = {**additional_columns, **schema}
    
    return full_schema, common_columns

def create_sample_analysis():
    """Crea un análisis detallado de algunos archivos"""
    print(f"\n📊 ANÁLISIS DETALLADO DE DATOS")
    print(f"=" * 35)
    
    dataraw_path = "/Users/guillermobusso/Desktop/elecciones/dataraw"
    sample_files = ["9 DE JULIO_datos.csv", "BELLA VISTA_datos.csv", "YATAY TI CALLE_datos.csv"]
    
    for file_name in sample_files:
        file_path = os.path.join(dataraw_path, file_name)
        if os.path.exists(file_path):
            try:
                df = pd.read_csv(file_path, sep=';', encoding='utf-8')
                print(f"\n📄 {file_name}:")
                print(f"   📊 Filas: {len(df)}")
                print(f"   🏛️  Partidos únicos: {df['Partido'].nunique() if 'Partido' in df.columns else 'N/A'}")
                print(f"   🗳️  Mesas únicas: {df['Mesa'].nunique() if 'Mesa' in df.columns else 'N/A'}")
                
                # Estadísticas de valores numéricos
                numeric_cols = ['Gobernador', 'Senadores', 'Diputados', 'Intendente', 'Concejales']
                for col in numeric_cols:
                    if col in df.columns:
                        non_null_count = df[col].replace('', pd.NA).dropna().shape[0]
                        print(f"   📈 {col}: {non_null_count} valores no nulos")
                
            except Exception as e:
                print(f"   ❌ Error: {e}")

def main():
    """Función principal"""
    print(f"🚀 ANÁLISIS DE ESQUEMA CSV PARA BASE DE DATOS")
    print(f"=" * 55)
    
    try:
        # Analizar archivos CSV
        full_schema, common_columns = analyze_csv_files()
        
        # Análisis detallado
        create_sample_analysis()
        
        # Guardar esquema para uso posterior
        schema_info = {
            'table_name': 'elecciones_data',
            'columns': full_schema,
            'common_csv_columns': common_columns
        }
        
        import json
        with open('database_schema.json', 'w', encoding='utf-8') as f:
            json.dump(schema_info, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Esquema guardado en: database_schema.json")
        print(f"✅ Análisis completado exitosamente")
        
        return schema_info
        
    except Exception as e:
        print(f"❌ Error en análisis: {e}")
        return None

if __name__ == "__main__":
    main()