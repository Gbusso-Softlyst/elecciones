#!/usr/bin/env python3
"""
Script para realizar consultas de ejemplo en la base de datos
"""

import sqlite3
import pandas as pd

def connect_to_database():
    """Conecta a la base de datos"""
    db_path = "/Users/guillermobusso/Desktop/elecciones/elecciones_corrientes.db"
    return sqlite3.connect(db_path)

def run_sample_queries():
    """Ejecuta consultas de ejemplo para demostrar la funcionalidad"""
    
    print("🔍 CONSULTAS DE EJEMPLO EN LA BASE DE DATOS")
    print("=" * 50)
    
    conn = connect_to_database()
    
    try:
        # 1. Resumen general
        print("\n📊 1. ESTADÍSTICAS GENERALES")
        print("-" * 35)
        
        query1 = """
        SELECT 
            COUNT(*) as total_registros,
            COUNT(DISTINCT municipio) as municipios,
            COUNT(DISTINCT mesa) as mesas,
            COUNT(DISTINCT partido) as partidos,
            SUM(gobernador_votos) as total_votos_gobernador
        FROM elecciones_data
        """
        
        result = pd.read_sql_query(query1, conn)
        for col in result.columns:
            print(f"   • {col}: {result[col].iloc[0]:,}")
        
        # 2. Top 10 partidos más votados para Gobernador
        print("\n🏆 2. TOP 10 PARTIDOS MÁS VOTADOS (Gobernador)")
        print("-" * 50)
        
        query2 = """
        SELECT 
            partido,
            SUM(gobernador_votos) as votos_totales,
            COUNT(DISTINCT municipio) as municipios_presentes,
            ROUND(AVG(CASE 
                WHEN gobernador_porcentaje != '' AND gobernador_porcentaje IS NOT NULL 
                THEN CAST(REPLACE(gobernador_porcentaje, ',', '.') AS REAL) 
                ELSE NULL END), 2) as porcentaje_promedio
        FROM elecciones_data
        WHERE gobernador_votos > 0
        GROUP BY partido
        ORDER BY votos_totales DESC
        LIMIT 10
        """
        
        result = pd.read_sql_query(query2, conn)
        for _, row in result.iterrows():
            print(f"   • {row['partido'][:50]:<50} {row['votos_totales']:>8,} votos ({row['municipios_presentes']:>2} municipios)")
        
        # 3. Municipios con más participación
        print("\n🗳️  3. TOP 10 MUNICIPIOS POR TOTAL DE VOTOS")
        print("-" * 45)
        
        query3 = """
        SELECT 
            municipio,
            SUM(gobernador_votos) as total_votos,
            COUNT(DISTINCT mesa) as mesas,
            COUNT(DISTINCT partido) as partidos_participantes
        FROM elecciones_data
        GROUP BY municipio
        ORDER BY total_votos DESC
        LIMIT 10
        """
        
        result = pd.read_sql_query(query3, conn)
        for i, row in result.iterrows():
            print(f"   {i+1:2d}. {row['municipio']:<25} {row['total_votos']:>8,} votos ({row['mesas']:>3} mesas)")
        
        # 4. Análisis por tipo de elección
        print("\n📈 4. COMPARACIÓN POR TIPO DE ELECCIÓN")
        print("-" * 40)
        
        query4 = """
        SELECT 
            'Gobernador' as tipo_eleccion,
            SUM(gobernador_votos) as total_votos,
            COUNT(CASE WHEN gobernador_votos > 0 THEN 1 END) as registros_con_votos
        FROM elecciones_data
        UNION ALL
        SELECT 
            'Senadores' as tipo_eleccion,
            SUM(senadores_votos) as total_votos,
            COUNT(CASE WHEN senadores_votos > 0 THEN 1 END) as registros_con_votos
        FROM elecciones_data
        UNION ALL
        SELECT 
            'Diputados' as tipo_eleccion,
            SUM(diputados_votos) as total_votos,
            COUNT(CASE WHEN diputados_votos > 0 THEN 1 END) as registros_con_votos
        FROM elecciones_data
        UNION ALL
        SELECT 
            'Intendente' as tipo_eleccion,
            SUM(intendente_votos) as total_votos,
            COUNT(CASE WHEN intendente_votos > 0 THEN 1 END) as registros_con_votos
        FROM elecciones_data
        UNION ALL
        SELECT 
            'Concejales' as tipo_eleccion,
            SUM(concejales_votos) as total_votos,
            COUNT(CASE WHEN concejales_votos > 0 THEN 1 END) as registros_con_votos
        FROM elecciones_data
        ORDER BY total_votos DESC
        """
        
        result = pd.read_sql_query(query4, conn)
        for _, row in result.iterrows():
            print(f"   • {row['tipo_eleccion']:<12} {row['total_votos']:>10,} votos ({row['registros_con_votos']:>6,} registros)")
        
        # 5. Ejemplo de búsqueda por municipio específico
        print("\n🏛️  5. EJEMPLO: DATOS DE CIUDAD DE CORRIENTES")
        print("-" * 45)
        
        query5 = """
        SELECT 
            partido,
            gobernador_votos,
            gobernador_porcentaje,
            COUNT(*) as mesas_reportadas
        FROM elecciones_data
        WHERE municipio = 'CIUDAD DE CORRIENTES'
        AND gobernador_votos > 0
        GROUP BY partido, gobernador_votos, gobernador_porcentaje
        ORDER BY gobernador_votos DESC
        LIMIT 5
        """
        
        result = pd.read_sql_query(query5, conn)
        for _, row in result.iterrows():
            partido = row['partido'][:40] + "..." if len(row['partido']) > 40 else row['partido']
            print(f"   • {partido:<43} {row['gobernador_votos']:>6,} votos ({row['mesas_reportadas']:>2} mesas)")
        
        # 6. Consulta a las vistas creadas
        print("\n📊 6. USANDO VISTA: RESUMEN POR MUNICIPIO")
        print("-" * 40)
        
        query6 = """
        SELECT 
            municipio,
            total_mesas,
            partidos_participantes,
            votos_totales_gobernador
        FROM vista_resumen_municipio
        ORDER BY votos_totales_gobernador DESC
        LIMIT 8
        """
        
        result = pd.read_sql_query(query6, conn)
        for _, row in result.iterrows():
            print(f"   • {row['municipio']:<25} {row['votos_totales_gobernador']:>8,} votos ({row['total_mesas']:>3} mesas, {row['partidos_participantes']:>2} partidos)")
        
        print("\n✅ Consultas ejecutadas exitosamente")
        
    except Exception as e:
        print(f"❌ Error ejecutando consultas: {e}")
    finally:
        conn.close()

def create_sample_reports():
    """Crea algunos reportes de ejemplo"""
    
    print(f"\n📋 CREANDO REPORTES DE EJEMPLO")
    print("=" * 35)
    
    conn = connect_to_database()
    
    try:
        # Reporte 1: Resumen por municipio
        query = """
        SELECT 
            municipio,
            total_mesas,
            partidos_participantes,
            votos_totales_gobernador,
            votos_totales_senadores
        FROM vista_resumen_municipio
        ORDER BY votos_totales_gobernador DESC
        """
        
        df = pd.read_sql_query(query, conn)
        df.to_csv('/Users/guillermobusso/Desktop/elecciones/reporte_municipios.csv', index=False)
        print("✅ reporte_municipios.csv creado")
        
        # Reporte 2: Partidos más votados
        query2 = """
        SELECT * FROM vista_partidos_mas_votados
        """
        
        df2 = pd.read_sql_query(query2, conn)
        df2.to_csv('/Users/guillermobusso/Desktop/elecciones/reporte_partidos.csv', index=False)
        print("✅ reporte_partidos.csv creado")
        
        # Reporte 3: Detalle por municipio y partido
        query3 = """
        SELECT 
            municipio,
            partido,
            total_gobernador,
            total_senadores,
            total_diputados,
            total_intendente,
            total_concejales,
            mesas_reportadas
        FROM vista_totales_municipio_partido
        WHERE total_gobernador > 100
        ORDER BY municipio, total_gobernador DESC
        """
        
        df3 = pd.read_sql_query(query3, conn)
        df3.to_csv('/Users/guillermobusso/Desktop/elecciones/reporte_detallado.csv', index=False)
        print("✅ reporte_detallado.csv creado")
        
        print(f"📊 {len(df):,} municipios en reporte_municipios.csv")
        print(f"🏛️  {len(df2):,} partidos en reporte_partidos.csv") 
        print(f"📋 {len(df3):,} registros en reporte_detallado.csv")
        
    except Exception as e:
        print(f"❌ Error creando reportes: {e}")
    finally:
        conn.close()

def main():
    """Función principal"""
    print("🚀 DEMOSTRACIÓN DE BASE DE DATOS DE ELECCIONES")
    print("=" * 55)
    
    try:
        # Ejecutar consultas de ejemplo
        run_sample_queries()
        
        # Crear reportes
        create_sample_reports()
        
        print(f"\n🎉 ¡DEMOSTRACIÓN COMPLETADA!")
        print(f"📍 Base de datos: elecciones_corrientes.db")
        print(f"📊 Total de registros: 168,203")
        print(f"🏛️  Municipios: 74")
        print(f"🗳️  Mesas: 2,807") 
        print(f"🎯 Partidos: 63")
        
    except Exception as e:
        print(f"❌ Error en demostración: {e}")

if __name__ == "__main__":
    main()