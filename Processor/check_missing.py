#!/usr/bin/env python3
"""
Script para verificar qué archivos faltan y completar la descarga
"""

import os
import json

def check_status():
    """Verifica el estado de las descargas"""
    print("🔍 VERIFICANDO ESTADO DE DESCARGAS")
    print("=" * 45)
    
    # Cargar municipios esperados
    try:
        with open('municipios_corrientes.json', 'r', encoding='utf-8') as f:
            all_municipios = list(json.load(f).keys())
    except:
        print("❌ Error leyendo municipios_corrientes.json")
        return
    
    # Verificar archivos descargados
    download_folder = os.path.join(os.getcwd(), "dataraw")
    if not os.path.exists(download_folder):
        print("❌ Carpeta dataraw no existe")
        return
    
    csv_files = [f for f in os.listdir(download_folder) if f.endswith('.csv')]
    downloaded_names = [f.replace('_datos.csv', '') for f in csv_files]
    
    print(f"📊 Total municipios esperados: {len(all_municipios)}")
    print(f"📊 Archivos CSV descargados: {len(csv_files)}")
    
    # Encontrar faltantes
    missing = []
    for i, municipio in enumerate(all_municipios, 1):
        if municipio not in downloaded_names:
            missing.append((i, municipio))
    
    if missing:
        print(f"\n❌ Faltan {len(missing)} archivos:")
        for index, name in missing:
            print(f"   {index:2d}. {name}")
        
        # Crear comando para descargar manualmente
        print(f"\n💡 Para completar manualmente, ejecuta:")
        print(f"python continue_download.py")
        
    else:
        print(f"\n✅ ¡DESCARGA COMPLETA!")
        print(f"   Todos los {len(all_municipios)} archivos están descargados")
    
    # Mostrar algunos archivos como verificación
    print(f"\n📁 Archivos descargados (primeros 10):")
    for csv_file in sorted(csv_files)[:10]:
        file_path = os.path.join(download_folder, csv_file)
        file_size = os.path.getsize(file_path)
        print(f"   • {csv_file} ({file_size} bytes)")
    
    if len(csv_files) > 10:
        print(f"   ... y {len(csv_files) - 10} archivos más")

if __name__ == "__main__":
    check_status()