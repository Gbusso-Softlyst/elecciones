#!/usr/bin/env python3
"""
Script de prueba para descargar los primeros 5 CSV de municipios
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
    
    # Configurar carpeta de descarga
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

def main():
    """Función principal de prueba"""
    print("🧪 PRUEBA DE DESCARGA CSV - PRIMEROS 5 MUNICIPIOS")
    print("=" * 55)
    
    # Crear carpeta dataraw
    download_folder = os.path.join(os.getcwd(), "dataraw")
    if not os.path.exists(download_folder):
        os.makedirs(download_folder)
        print(f"📁 Carpeta creada: {download_folder}")
    
    driver = setup_driver(download_folder)
    if not driver:
        return
    
    try:
        print("🌐 Navegando a la página...")
        driver.get("https://elecciones2025.corrientes.gob.ar/municipios")
        time.sleep(15)  # Esperar más tiempo para que cargue
        
        print("🔍 Buscando botones de descarga...")
        
        # Intentar encontrar todos los botones CSV
        csv_buttons = driver.find_elements(By.XPATH, "//button[@title='Descargar archivo CSV']")
        print(f"   Encontrados {len(csv_buttons)} botones CSV")
        
        if len(csv_buttons) == 0:
            # Buscar patrones alternativos
            print("🔍 Buscando patrones alternativos...")
            all_buttons = driver.find_elements(By.TAG_NAME, "button")
            csv_buttons = [btn for btn in all_buttons if 'csv' in btn.get_attribute('title', '').lower()]
            print(f"   Encontrados {len(csv_buttons)} botones con 'csv'")
        
        # Intentar descargar los primeros 3
        max_downloads = min(3, len(csv_buttons))
        print(f"\n📥 Intentando descargar {max_downloads} archivos...")
        
        for i in range(max_downloads):
            try:
                print(f"\n[{i+1}/{max_downloads}] Descargando archivo {i+1}...")
                
                # Re-encontrar el botón para evitar elementos stale
                xpath = f"(//button[@title='Descargar archivo CSV'])[{i+1}]"
                button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                
                # Scroll y click
                driver.execute_script("arguments[0].scrollIntoView(true);", button)
                time.sleep(2)
                
                files_before = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                
                button.click()
                print(f"   ✅ Click realizado")
                
                # Esperar la descarga
                time.sleep(10)
                
                files_after = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                if files_after > files_before:
                    print(f"   📥 ¡Descarga exitosa!")
                else:
                    print(f"   ⚠️  No se detectó archivo nuevo")
                
            except Exception as e:
                print(f"   ❌ Error en descarga {i+1}: {e}")
                continue
        
        # Mostrar archivos descargados
        csv_files = [f for f in os.listdir(download_folder) if f.endswith('.csv')]
        print(f"\n📊 Archivos CSV en dataraw: {len(csv_files)}")
        for csv_file in csv_files:
            print(f"   • {csv_file}")
        
    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        driver.quit()
        print("\n🔚 Prueba terminada")

if __name__ == "__main__":
    main()