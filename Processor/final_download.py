#!/usr/bin/env python3
"""
Script final para descargar solo los archivos que faltan (los últimos)
"""

import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException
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

def main():
    """Descargar solo los archivos faltantes"""
    print("🎯 DESCARGA FINAL - SOLO ARCHIVOS FALTANTES")
    print("=" * 50)
    
    # Solo los índices que faltan según la verificación
    missing_indices = [66, 67, 68, 69, 70, 71, 72, 73, 74]
    missing_names = [
        "SANTO TOME", "SAUCE", "TABAY", "TAPEBICUA", "TATACUA", 
        "TRES DE ABRIL", "VILLA OLIVARI", "YAPEYU", "YATAY TI CALLE"
    ]
    
    download_folder = os.path.join(os.getcwd(), "dataraw")
    
    driver = setup_driver(download_folder)
    if not driver:
        return
    
    try:
        print("🌐 Navegando a la página...")
        driver.get("https://elecciones2025.corrientes.gob.ar/municipios")
        time.sleep(15)
        
        successful = 0
        
        for idx, (index, name) in enumerate(zip(missing_indices, missing_names)):
            try:
                print(f"\n📂 [{idx+1}/9] Descargando #{index}: {name}")
                
                xpath = f"(//button[@title='Descargar archivo CSV'])[{index}]"
                
                button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
                
                driver.execute_script("arguments[0].scrollIntoView(true);", button)
                time.sleep(3)
                
                files_before = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                
                button.click()
                print(f"   ✅ Click realizado")
                
                # Esperar descarga (más tiempo para estos últimos)
                time.sleep(12)
                
                files_after = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                if files_after > files_before:
                    print(f"   📥 ¡Descarga exitosa!")
                    successful += 1
                else:
                    print(f"   ⚠️  No se detectó archivo nuevo")
                
                time.sleep(4)
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
                continue
        
        # Verificación final
        final_count = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
        print(f"\n" + "=" * 50)
        print(f"📊 RESULTADO FINAL:")
        print(f"   ✅ Archivos descargados en esta sesión: {successful}")
        print(f"   📁 Total de archivos CSV: {final_count}/74")
        
        if final_count >= 74:
            print(f"\n🎉 ¡MISIÓN CUMPLIDA!")
            print(f"   ✅ Todos los archivos CSV han sido descargados")
        else:
            remaining = 74 - final_count
            print(f"\n🔄 Aún faltan {remaining} archivos")
        
    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        driver.quit()
        print("\n🔚 Descarga final terminada")

if __name__ == "__main__":
    main()