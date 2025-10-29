#!/usr/bin/env python3
"""
Script para descargar todos los archivos CSV de municipios desde la página de elecciones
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
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

def setup_driver(download_folder):
    """
    Configura el driver de Chrome con carpeta de descarga personalizada
    """
    chrome_options = Options()
    
    # Configurar carpeta de descarga
    prefs = {
        "download.default_directory": download_folder,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    
    # Otras configuraciones
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    try:
        # Usar webdriver-manager para manejar ChromeDriver automáticamente
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except WebDriverException as e:
        print(f"❌ Error al inicializar Chrome driver: {e}")
        print("💡 Asegúrate de tener Chrome instalado")
        return None

def create_download_folder():
    """Crea la carpeta dataraw si no existe"""
    current_dir = os.getcwd()
    download_folder = os.path.join(current_dir, "dataraw")
    
    if not os.path.exists(download_folder):
        os.makedirs(download_folder)
        print(f"📁 Carpeta creada: {download_folder}")
    else:
        print(f"📁 Using existing folder: {download_folder}")
    
    return download_folder

def load_municipios_data():
    """Carga los datos de municipios del JSON"""
    try:
        with open('municipios_corrientes.json', 'r', encoding='utf-8') as f:
            municipios = json.load(f)
        print(f"📋 Cargados {len(municipios)} municipios")
        return municipios
    except FileNotFoundError:
        print("❌ No se encontró municipios_corrientes.json")
        return {}
    except json.JSONDecodeError:
        print("❌ Error al leer municipios_corrientes.json")
        return {}

def wait_for_download(download_folder, timeout=30):
    """Espera a que se complete la descarga"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        # Buscar archivos .crdownload (descargándose)
        downloading_files = [f for f in os.listdir(download_folder) if f.endswith('.crdownload')]
        
        if not downloading_files:
            # No hay archivos descargándose
            return True
            
        time.sleep(1)
    
    return False

def download_csv_files():
    """Función principal para descargar todos los CSV"""
    
    # Crear carpeta de descarga
    download_folder = create_download_folder()
    
    # Cargar datos de municipios
    municipios = load_municipios_data()
    if not municipios:
        return False
    
    # Configurar driver
    driver = setup_driver(download_folder)
    if not driver:
        return False
    
    try:
        url = "https://elecciones2025.corrientes.gob.ar/municipios"
        print(f"🌐 Navegando a: {url}")
        
        driver.get(url)
        
        # Esperar a que la página cargue
        print("⏳ Esperando que la página cargue...")
        time.sleep(10)
        
        # Contar municipios en la página
        municipio_names = list(municipios.keys())
        total_municipios = len(municipio_names)
        
        print(f"\n🚀 INICIANDO DESCARGA DE {total_municipios} ARCHIVOS CSV")
        print("=" * 60)
        
        successful_downloads = 0
        failed_downloads = 0
        
        for i in range(1, total_municipios + 1):
            try:
                municipio_name = municipio_names[i-1]  # -1 porque el índice empieza en 0
                
                print(f"\n📂 [{i:2d}/{total_municipios}] Procesando: {municipio_name}")
                
                # XPath para el botón de descarga específico
                xpath = f"(//button[@title='Descargar archivo CSV'])[{i}]"
                
                try:
                    # Buscar el botón
                    download_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    
                    # Scroll hacia el elemento si es necesario
                    driver.execute_script("arguments[0].scrollIntoView(true);", download_button)
                    time.sleep(1)
                    
                    # Contar archivos antes de la descarga
                    files_before = len(os.listdir(download_folder))
                    
                    # Hacer click
                    download_button.click()
                    print(f"   ✅ Click realizado en botón {i}")
                    
                    # Esperar a que inicie la descarga
                    time.sleep(2)
                    
                    # Esperar a que termine la descarga
                    if wait_for_download(download_folder, timeout=30):
                        files_after = len(os.listdir(download_folder))
                        if files_after > files_before:
                            print(f"   📥 Descarga completada")
                            successful_downloads += 1
                        else:
                            print(f"   ⚠️  No se detectó archivo nuevo")
                            failed_downloads += 1
                    else:
                        print(f"   ❌ Timeout esperando descarga")
                        failed_downloads += 1
                    
                    # Pausa entre descargas
                    time.sleep(3)
                    
                except TimeoutException:
                    print(f"   ❌ No se encontró el botón de descarga {i}")
                    failed_downloads += 1
                    continue
                    
                except Exception as e:
                    print(f"   ❌ Error al procesar botón {i}: {e}")
                    failed_downloads += 1
                    continue
                    
            except Exception as e:
                print(f"   ❌ Error general en municipio {i}: {e}")
                failed_downloads += 1
                continue
        
        # Resumen final
        print(f"\n" + "=" * 60)
        print(f"📊 RESUMEN DE DESCARGA:")
        print(f"   ✅ Descargas exitosas: {successful_downloads}")
        print(f"   ❌ Descargas fallidas:  {failed_downloads}")
        print(f"   📁 Archivos en dataraw: {len(os.listdir(download_folder))}")
        
        # Mostrar archivos descargados
        csv_files = [f for f in os.listdir(download_folder) if f.endswith('.csv')]
        if csv_files:
            print(f"\n📁 Archivos CSV descargados:")
            for csv_file in sorted(csv_files)[:10]:  # Mostrar solo los primeros 10
                print(f"   • {csv_file}")
            if len(csv_files) > 10:
                print(f"   ... y {len(csv_files) - 10} archivos más")
        
        return successful_downloads > 0
        
    except Exception as e:
        print(f"❌ Error durante el proceso: {e}")
        return False
        
    finally:
        if driver:
            driver.quit()
            print("\n🔚 Driver cerrado")

def install_selenium():
    """Instala selenium si no está disponible"""
    try:
        import selenium
        return True
    except ImportError:
        print("📦 Selenium no encontrado, instalando...")
        import subprocess
        try:
            subprocess.check_call(["pip", "install", "selenium"])
            print("✅ Selenium instalado correctamente")
            return True
        except subprocess.CalledProcessError:
            print("❌ Error al instalar selenium")
            return False

def main():
    """Función principal"""
    print("🚀 DESCARGADOR DE CSV DE MUNICIPIOS DE CORRIENTES")
    print("=" * 65)
    
    # Verificar selenium
    if not install_selenium():
        print("❌ No se puede continuar sin selenium")
        return
    
    # Ejecutar descarga
    success = download_csv_files()
    
    if success:
        print(f"\n🎉 ¡Proceso completado!")
        print(f"📁 Revisa la carpeta 'dataraw' para ver los archivos descargados")
    else:
        print(f"\n❌ El proceso falló o no se descargaron archivos")
        print(f"💡 Verifica que:")
        print(f"   - ChromeDriver esté instalado y en el PATH")
        print(f"   - La página web esté disponible")
        print(f"   - Los elementos de la página no hayan cambiado")

if __name__ == "__main__":
    main()