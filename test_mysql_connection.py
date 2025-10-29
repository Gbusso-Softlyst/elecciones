#!/usr/bin/env python3
"""
PRUEBA DE CONEXIÓN Y CONSULTAS MYSQL CLOUD
Verifica que la base de datos en la nube funciona correctamente
"""

import pymysql
import sys

# CONFIGURACIÓN DE CONEXIÓN
MYSQL_CONFIG = {
    'host': 'srv1183.hstgr.io',
    'user': 'u247659487_elecctes1', 
    'password': 'SoftlystBI@123',
    'database': 'u247659487_elecctes',
    'charset': 'utf8mb4'
}

def test_connection_and_data():
    """Prueba la conexión y realiza consultas de ejemplo"""
    
    try:
        # Conectar a MySQL
        conn = pymysql.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()
        
        print("🎉 ¡CONEXIÓN A MYSQL CLOUD EXITOSA!")
        print("=" * 60)
        print(f"🌐 Host: {MYSQL_CONFIG['host']}")
        print(f"📊 Base de datos: {MYSQL_CONFIG['database']}")
        print(f"👤 Usuario: {MYSQL_CONFIG['user']}")
        print("")
        
        # 1. MOSTRAR TABLAS DISPONIBLES
        print("📋 1. TABLAS DISPONIBLES:")
        print("-" * 30)
        
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        
        for i, (table_name,) in enumerate(tables, 1):
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"   {i:2d}. {table_name:<25} {count:>8,} registros")
        
        # 2. ESTADÍSTICAS GENERALES
        print(f"\n📊 2. ESTADÍSTICAS GENERALES:")
        print("-" * 30)
        
        # Total candidatos
        cursor.execute("SELECT COUNT(*) FROM candidatos")
        total_candidatos = cursor.fetchone()[0]
        
        # Total municipios con candidatos
        cursor.execute("SELECT COUNT(DISTINCT municipio) FROM candidatos")
        municipios_con_candidatos = cursor.fetchone()[0]
        
        # Total partidos activos
        cursor.execute("SELECT COUNT(DISTINCT partido) FROM candidatos")
        partidos_activos = cursor.fetchone()[0]
        
        # Total votos registrados
        cursor.execute("SELECT SUM(intendente_votos + concejales_votos) FROM elecciones_data")
        total_votos = cursor.fetchone()[0] or 0
        
        print(f"   👥 Total candidatos: {total_candidatos:,}")
        print(f"   🏛️  Municipios con candidatos: {municipios_con_candidatos}")
        print(f"   🎯 Partidos políticos activos: {partidos_activos}")
        print(f"   🗳️  Total votos registrados: {total_votos:,}")
        
        # 3. TOP 10 MUNICIPIOS POR CANDIDATOS
        print(f"\n🏛️  3. TOP 10 MUNICIPIOS POR CANDIDATOS:")
        print("-" * 40)
        
        cursor.execute("""
        SELECT municipio, total_candidatos, total_partidos, intendentes 
        FROM vista_candidatos_por_municipio 
        ORDER BY total_candidatos DESC 
        LIMIT 10
        """)
        
        municipios = cursor.fetchall()
        for i, (municipio, candidatos, partidos, intendentes) in enumerate(municipios, 1):
            print(f"   {i:2d}. {municipio:<30} {candidatos:3d} candidatos ({partidos} partidos)")
        
        # 4. TOP 10 PARTIDOS POR ALCANCE
        print(f"\n🎯 4. TOP 10 PARTIDOS POR ALCANCE:")
        print("-" * 40)
        
        cursor.execute("""
        SELECT partido, municipios_presentes, total_candidatos, porcentaje_cobertura
        FROM vista_alcance_partidos 
        ORDER BY municipios_presentes DESC, total_candidatos DESC
        LIMIT 10
        """)
        
        partidos = cursor.fetchall()
        for i, (partido, municipios, candidatos, cobertura) in enumerate(partidos, 1):
            partido_short = (partido[:35] + '...') if len(partido) > 38 else partido
            print(f"   {i:2d}. {partido_short:<38} {municipios:2d} municipios ({cobertura:5.1f}%)")
        
        # 5. CANDIDATOS A INTENDENTE IDENTIFICADOS
        print(f"\n👨‍💼 5. MUESTRA DE CANDIDATOS A INTENDENTE:")
        print("-" * 45)
        
        cursor.execute("""
        SELECT nombre_completo, partido, municipio 
        FROM candidatos 
        WHERE categoria = 'INTENDENTE' 
          AND partido != 'PARTIDO NO IDENTIFICADO' 
        ORDER BY municipio 
        LIMIT 10
        """)
        
        intendentes = cursor.fetchall()
        for i, (nombre, partido, municipio) in enumerate(intendentes, 1):
            partido_short = (partido[:25] + '...') if len(partido) > 28 else partido
            print(f"   {i:2d}. {nombre:<35} | {municipio}")
            print(f"       {partido_short}")
        
        # 6. PRUEBA DE RESULTADOS ELECTORALES
        print(f"\n🗳️  6. MUESTRA DE RESULTADOS ELECTORALES:")
        print("-" * 45)
        
        cursor.execute("""
        SELECT municipio, partido, SUM(intendente_votos) as votos_intendente,
               SUM(concejales_votos) as votos_concejales
        FROM elecciones_data 
        WHERE intendente_votos > 0 
        GROUP BY municipio, partido 
        ORDER BY votos_intendente DESC 
        LIMIT 8
        """)
        
        resultados = cursor.fetchall()
        for i, (municipio, partido, votos_int, votos_conc) in enumerate(resultados, 1):
            partido_short = (partido[:20] + '...') if len(partido) > 23 else partido
            print(f"   {i}. {municipio:<20} | {partido_short:<23} | {votos_int:>5,} votos")
        
        # 7. VISTAS DISPONIBLES
        print(f"\n🔍 7. VISTAS DISPONIBLES PARA ANÁLISIS:")
        print("-" * 40)
        
        cursor.execute("SHOW FULL TABLES WHERE Table_type = 'VIEW'")
        views = cursor.fetchall()
        
        for i, (view_name, _) in enumerate(views, 1):
            print(f"   {i}. {view_name}")
        
        print(f"\n✅ PRUEBA DE CONEXIÓN COMPLETADA EXITOSAMENTE")
        print(f"🌐 La base de datos MySQL en la nube está funcionando correctamente")
        print(f"📊 Todos los datos han sido migrados y las consultas funcionan")
        
        # INFORMACIÓN DE ACCESO
        print(f"\n💡 INFORMACIÓN DE ACCESO:")
        print("-" * 25)
        print(f"   Host: {MYSQL_CONFIG['host']}")
        print(f"   Base de datos: {MYSQL_CONFIG['database']}")
        print(f"   Usuario: {MYSQL_CONFIG['user']}")
        print(f"   Contraseña: {MYSQL_CONFIG['password']}")
        print(f"\n📱 Para acceder desde herramientas externas:")
        print(f"   • MySQL Workbench")
        print(f"   • phpMyAdmin")  
        print(f"   • DBeaver")
        print(f"   • Cualquier cliente MySQL")
        
        return True
        
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
        print(f"🔧 Verifica:")
        print(f"   • Credenciales correctas")
        print(f"   • Conectividad de red")
        print(f"   • Firewall/proxy")
        return False
        
    finally:
        if 'conn' in locals():
            conn.close()
            print(f"\n🔒 Conexión cerrada")

def main():
    """Función principal"""
    print("🧪 PRUEBA DE BASE DE DATOS MYSQL EN LA NUBE")
    print("=" * 60)
    print("🌐 Probando conectividad y consultas...")
    print("")
    
    success = test_connection_and_data()
    
    if success:
        print(f"\n🎉 ¡MIGRACIÓN Y CONFIGURACIÓN EXITOSA!")
        print(f"☁️  Base de datos electoral lista en la nube")
    else:
        print(f"\n❌ Problemas de conectividad")
        sys.exit(1)

if __name__ == "__main__":
    main()