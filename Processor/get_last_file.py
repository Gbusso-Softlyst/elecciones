#!/usr/bin/env python3
"""
Script para descargar únicamente el último archivo: YATAY TI CALLE (#74)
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
    """Descargar solo el último archivo: YATAY TI CALLE"""
    print("🎯 DESCARGANDO EL ÚLTIMO ARCHIVO: YATAY TI CALLE (#74)")
    print("=" * 55)
    
    download_folder = os.path.join(os.getcwd(), "dataraw")
    
    # Verificar archivos actuales
    current_files = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
    print(f"📊 Archivos actuales: {current_files}/74")
    
    driver = setup_driver(download_folder)
    if not driver:
        return
    
    try:
        print("🌐 Navegando a la página...")
        driver.get("https://elecciones2025.corrientes.gob.ar/municipios")
        time.sleep(20)  # Más tiempo para cargar completamente
        
        print("🎯 Buscando el botón #74 para YATAY TI CALLE...")
        
        # XPath para el botón #74
        xpath = "(//button[@title='Descargar archivo CSV'])[74]"
        
        try:
            # Buscar el botón con más tiempo de espera
            button = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            
            print("✅ Botón encontrado!")
            
            # Scroll hasta el elemento
            driver.execute_script("arguments[0].scrollIntoView(true);", button)
            time.sleep(5)
            
            # Contar archivos antes
            files_before = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
            print(f"📁 Archivos antes: {files_before}")
            
            # Hacer click
            button.click()
            print("🖱️  Click realizado en botón #74")
            
            # Esperar la descarga (tiempo generoso)
            print("⏳ Esperando descarga...")
            time.sleep(15)
            
            # Verificar si se descargó
            files_after = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
            print(f"📁 Archivos después: {files_after}")
            
            if files_after > files_before:
                print("🎉 ¡DESCARGA EXITOSA!")
                
                # Buscar el archivo nuevo
                csv_files = [f for f in os.listdir(download_folder) if f.endswith('.csv')]
                latest_files = sorted(csv_files, key=lambda x: os.path.getmtime(os.path.join(download_folder, x)), reverse=True)
                
                if latest_files:
                    newest_file = latest_files[0]
                    file_size = os.path.getsize(os.path.join(download_folder, newest_file))
                    print(f"📄 Archivo descargado: {newest_file} ({file_size} bytes)")
                
            else:
                print("⚠️  No se detectó archivo nuevo")
                
                # Intentar una vez más
                print("🔄 Reintentando...")
                time.sleep(5)
                button.click()
                time.sleep(15)
                
                files_retry = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
                if files_retry > files_before:
                    print("🎉 ¡DESCARGA EXITOSA en el segundo intento!")
                else:
                    print("❌ Descarga fallida después del segundo intento")
            
        except TimeoutException:
            print("❌ No se pudo encontrar el botón #74")
            
            # Verificar cuántos botones hay
            all_buttons = driver.find_elements(By.XPATH, "//button[@title='Descargar archivo CSV']")
            print(f"🔍 Total de botones CSV encontrados: {len(all_buttons)}")
            
        except Exception as e:
            print(f"❌ Error durante la descarga: {e}")
        
        # Verificación final
        final_count = len([f for f in os.listdir(download_folder) if f.endswith('.csv')])
        print(f"\n📊 RESULTADO FINAL: {final_count}/74 archivos")
        
        if final_count >= 74:
            print("🏆 ¡MISIÓN COMPLETADA! Todos los archivos descargados.")
        else:
            print(f"🔄 Faltan {74 - final_count} archivo(s)")
        
    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        driver.quit()
        print("\n🔚 Proceso terminado")

if __name__ == "__main__":
    main()