#!/usr/bin/env python3
"""
Script para continuar la descarga de CSV desde Monte Caseros en adelante
"""

import os
import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

def setup_driver(download_folder):
    """Configura el driver de Chrome"""
    chrome_options = Options()
    
    prefs = {
        "download.default_directory": download_folder,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def get_downloaded_files():
    """Obtiene la lista de archivos ya descargados"""
    download_folder = os.path.join(os.getcwd(), "dataraw")
    if not os.path.exists(download_folder):
        return []
    
    csv_files = [f for f in os.listdir(download_folder) if f.endswith('.csv')]
    # Extraer nombres de municipios de los archivos
    downloaded_municipios = [f.replace('_datos.csv', '') for f in csv_files]
    return downloaded_municipios

def load_all_municipios():
    """Carga todos los municipios del JSON"""
    try:
        with open('municipios_corrientes.json', 'r', encoding='utf-8') as f:
            municipios = json.load(f)
        return list(municipios.keys())
    except:
        return []

def main():
    """Función principal para continuar descarga"""
    print("🔄 CONTINUANDO DESCARGA DE CSV DESDE MONTE CASEROS")
    print("=" * 60)
    
    # Obtener archivos ya descargados
    downloaded = get_downloaded_files()
    all_municipios = load_all_municipios()
    
    print(f"📊 Archivos ya descargados: {len(downloaded)}")
    print(f"📊 Total de municipios: {len(all_municipios)}")
    
    # Encontrar desde qué posición continuar
    start_index = len(downloaded)
    if start_index >= len(all_municipios):
        print("✅ ¡Todos los archivos ya están descargados!")
        return
    
    print(f"🚀 Continuando desde el municipio #{start_index + 1}: {all_municipios[start_index]}")
    
    # Configurar carpeta
    download_folder = os.path.join(os.getcwd(), "dataraw")
    
    # Configurar driver
    driver = setup_driver(download_folder)
    if not driver:
        return
    
    try:
        print("🌐 Navegando a la página...")
        driver.get("https://elecciones2025.corrientes.gob.ar/municipios")
        time.sleep(15)
        
        print("🔍 Iniciando descargas desde la posición", start_index + 1)
        
        # Continuar desde donde se quedó
        successful = 0
        failed = 0
        
        for i in range(start_index + 1, len(all_municipios) + 1):
            try:
                municipio_name = all_municipios[i-1]
                print(f"\n📂 [{i:2d}/{len(all_municipios)}] {municipio_name}")
                
                # XPath para el botón específico
                xpath = f"(//button[@title='Descargar archivo CSV'])[{i}]"
                
                # Buscar y hacer click
                button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                
                driver.execute_script("arguments[0].scrollIntoView(true);", button)
                time.sleep(2)
                
                files_before = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                
                button.click()
                print(f"   ✅ Click realizado")
                
                # Esperar descarga
                time.sleep(8)
                
                files_after = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                if files_after > files_before:
                    print(f"   📥 ¡Descarga exitosa!")
                    successful += 1
                else:
                    print(f"   ⚠️  No se detectó archivo nuevo")
                    failed += 1
                
                # Pausa entre descargas
                time.sleep(3)
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
                failed += 1
                continue
        
        # Resumen final
        print(f"\n" + "=" * 60)
        print(f"📊 RESUMEN:")
        print(f"   ✅ Descargas exitosas: {successful}")
        print(f"   ❌ Descargas fallidas: {failed}")
        
        # Contar archivos totales
        final_count = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
        print(f"   📁 Total de archivos CSV: {final_count}/{len(all_municipios)}")
        
        if final_count == len(all_municipios):
            print(f"\n🎉 ¡DESCARGA COMPLETA! Todos los archivos descargados.")
        else:
            remaining = len(all_municipios) - final_count
            print(f"\n🔄 Faltan {remaining} archivos por descargar.")
        
    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        driver.quit()
        print("\n🔚 Proceso terminado")

if __name__ == "__main__":
    main()