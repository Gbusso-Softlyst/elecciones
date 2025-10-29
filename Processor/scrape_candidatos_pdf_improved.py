#!/usr/bin/env python3
"""
Script mejorado para descargar todos los PDFs de candidatos con manejo de popups
"""

import os
import time
import requests
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from pathlib import Path

def setup_driver():
    """Configura el driver de Chrome con opciones mejoradas para evitar popups"""
    chrome_options = Options()
    
    # Opciones para evitar popups y notificaciones
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-popup-blocking")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-infobars")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--allow-running-insecure-content")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    # Preferencias adicionales
    prefs = {
        "profile.default_content_setting_values.notifications": 2,
        "profile.default_content_settings.popups": 0,
        "profile.managed_default_content_settings.images": 2,  # Bloquear imágenes para acelerar
        "profile.default_content_setting_values.geolocation": 2
    }
    chrome_options.add_experimental_option("prefs", prefs)
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        print(f"❌ Error al inicializar Chrome driver: {e}")
        return None

def handle_popups(driver):
    """Maneja cualquier popup que pueda aparecer"""
    try:
        # Lista de selectores comunes para cerrar popups
        close_selectors = [
            "//button[contains(text(), 'Cerrar')]",
            "//button[contains(text(), 'Close')]",
            "//button[contains(@class, 'close')]",
            "//span[contains(@class, 'close')]",
            "//*[@id='close']",
            "//a[contains(@class, 'close')]",
            "//div[contains(@class, 'close')]",
            "//*[contains(@aria-label, 'close')]",
            "//*[contains(@aria-label, 'cerrar')]"
        ]
        
        for selector in close_selectors:
            try:
                close_button = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
                close_button.click()
                print("✅ Popup cerrado")
                time.sleep(1)
                return True
            except TimeoutException:
                continue
        
        # Intentar presionar ESC para cerrar popups
        try:
            ActionChains(driver).send_keys(Keys.ESCAPE).perform()
            time.sleep(1)
        except:
            pass
            
    except Exception as e:
        print(f"⚠️  Error manejando popups: {e}")
    
    return False

def create_download_folder():
    """Crea la carpeta para descargar los PDFs"""
    current_dir = Path.cwd()
    download_folder = current_dir / "boletin oficial candidatos"
    
    if not download_folder.exists():
        download_folder.mkdir(parents=True)
        print(f"📁 Carpeta creada: {download_folder}")
    else:
        print(f"📁 Usando carpeta existente: {download_folder}")
    
    return str(download_folder)

def load_municipios_data():
    """Carga los datos de municipios para mapear nombres correctos"""
    try:
        with open('municipios_corrientes.json', 'r', encoding='utf-8') as f:
            municipios = json.load(f)
        
        municipios_map = {}
        for nombre in municipios.keys():
            nombre_normalizado = nombre.upper().strip()
            municipios_map[nombre_normalizado] = nombre
            
            if "(" in nombre:
                nombre_sin_parentesis = nombre.split("(")[0].strip().upper()
                municipios_map[nombre_sin_parentesis] = nombre
        
        print(f"📋 Cargados {len(municipios)} municipios para mapeo")
        return municipios_map
        
    except FileNotFoundError:
        print("⚠️  No se encontró municipios_corrientes.json")
        return {}

def extract_pdf_links_direct():
    """Extrae los enlaces PDF usando requests directamente sin navegador"""
    
    print("🔍 Intentando extraer enlaces PDF directamente...")
    
    url = "https://www.juscorrientes.gov.ar/prensa/el-juzgado-electoral-dio-a-conocer-la-lista-completa-de-candidatos-para-las-elecciones-del-31-de-agosto/"
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-AR,es;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        content = response.text
        
        import re
        # Buscar enlaces PDF en el HTML
        pdf_pattern = r'href=["\']([^"\']*\.pdf[^"\']*)["\'][^>]*>([^<]*)</a>'
        matches = re.findall(pdf_pattern, content, re.IGNORECASE | re.DOTALL)
        
        pdf_data = []
        
        for href, text in matches:
            if 'uploads/prensa/pdf/2025/' in href:
                # Construir URL completa
                if href.startswith('/'):
                    full_url = 'https://www.juscorrientes.gov.ar' + href
                else:
                    full_url = href
                
                filename = os.path.basename(href)
                clean_text = text.strip()
                
                pdf_data.append({
                    'url': full_url,
                    'text': clean_text,
                    'filename': filename
                })
                print(f"   📄 Encontrado: {clean_text} -> {filename}")
        
        print(f"✅ Total de PDFs encontrados: {len(pdf_data)}")
        return pdf_data
        
    except Exception as e:
        print(f"❌ Error extrayendo enlaces directamente: {e}")
        return []

def extract_pdf_links_selenium(driver):
    """Extrae enlaces PDF usando Selenium con manejo mejorado"""
    
    url = "https://www.juscorrientes.gov.ar/prensa/el-juzgado-electoral-dio-a-conocer-la-lista-completa-de-candidatos-para-las-elecciones-del-31-de-agosto/"
    
    try:
        print(f"🌐 Navegando a: {url}")
        driver.get(url)
        
        # Manejar popups inmediatamente
        time.sleep(3)
        handle_popups(driver)
        
        # Esperar más tiempo para que cargue completamente
        time.sleep(10)
        
        # Intentar cerrar cualquier popup adicional
        handle_popups(driver)
        
        print("🔍 Buscando enlaces PDF...")
        
        # Scroll hacia abajo para asegurar que se cargue todo el contenido
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(5)
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)
        
        # Buscar enlaces PDF con varios selectores
        pdf_selectors = [
            "//a[contains(@href, '.pdf')]",
            "//a[contains(@href, '/uploads/prensa/pdf/2025/')]",
            "//a[contains(text(), '–') and contains(@href, '.pdf')]"
        ]
        
        pdf_data = []
        
        for selector in pdf_selectors:
            try:
                pdf_links = driver.find_elements(By.XPATH, selector)
                print(f"   Selector '{selector}': {len(pdf_links)} enlaces encontrados")
                
                for link in pdf_links:
                    try:
                        href = link.get_attribute('href')
                        text = link.text.strip()
                        
                        if href and '.pdf' in href and '2025/' in href:
                            filename = os.path.basename(href)
                            
                            # Evitar duplicados
                            if not any(p['url'] == href for p in pdf_data):
                                pdf_data.append({
                                    'url': href,
                                    'text': text,
                                    'filename': filename
                                })
                                print(f"   📄 {text} -> {filename}")
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"   ⚠️  Error con selector {selector}: {e}")
        
        print(f"✅ Total de PDFs únicos encontrados: {len(pdf_data)}")
        return pdf_data
        
    except Exception as e:
        print(f"❌ Error extrayendo enlaces con Selenium: {e}")
        return []

def normalize_filename(filename, municipios_map):
    """Normaliza el nombre del archivo basado en municipios conocidos"""
    
    base_name = os.path.splitext(filename)[0]
    
    # Patrones mejorados
    patterns = [
        r'(\d+)-(.+)-(\d+)',    # numero-MUNICIPIO-numero
        r'(\d+)-(.+)',          # numero-MUNICIPIO
        r'(.+)-(\d+)',          # MUNICIPIO-numero
    ]
    
    municipio_extraido = None
    
    for pattern in patterns:
        import re
        match = re.match(pattern, base_name, re.IGNORECASE)
        if match:
            groups = match.groups()
            # Tomar el grupo que parece ser el municipio (más largo y con letras)
            for group in groups:
                if len(group) > 2 and any(c.isalpha() for c in group):
                    municipio_extraido = group.strip().upper()
                    break
            if municipio_extraido:
                break
    
    if not municipio_extraido:
        municipio_extraido = base_name.upper()
    
    # Limpiar nombre
    municipio_extraido = municipio_extraido.replace('-', ' ').replace('_', ' ')
    
    # Mapear con nombres conocidos
    if municipio_extraido in municipios_map:
        return f"{municipios_map[municipio_extraido]}_candidatos.pdf"
    
    # Buscar coincidencias parciales
    for key, value in municipios_map.items():
        if municipio_extraido in key or key in municipio_extraido:
            return f"{value}_candidatos.pdf"
    
    # Si no se encuentra, usar nombre limpio
    municipio_clean = ' '.join(word.capitalize() for word in municipio_extraido.split())
    return f"{municipio_clean}_candidatos.pdf"

def download_pdf(url, filename, download_folder):
    """Descarga un archivo PDF específico"""
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/pdf,application/octet-stream,*/*',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Referer': 'https://www.juscorrientes.gov.ar/'
        }
        
        response = requests.get(url, headers=headers, stream=True, timeout=30)
        response.raise_for_status()
        
        file_path = os.path.join(download_folder, filename)
        
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = os.path.getsize(file_path)
        if file_size > 0:
            print(f"   ✅ Descargado: {filename} ({file_size:,} bytes)")
            return True
        else:
            print(f"   ❌ Archivo vacío: {filename}")
            os.remove(file_path)
            return False
            
    except Exception as e:
        print(f"   ❌ Error descargando {filename}: {e}")
        return False

def download_all_pdfs():
    """Función principal mejorada"""
    
    print("🚀 DESCARGADOR MEJORADO DE PDFs DE CANDIDATOS")
    print("=" * 55)
    
    download_folder = create_download_folder()
    municipios_map = load_municipios_data()
    
    # Intentar primero sin navegador
    pdf_data = extract_pdf_links_direct()
    
    # Si no funciona, usar Selenium
    if not pdf_data:
        print("\n🔄 Intentando con Selenium...")
        driver = setup_driver()
        if driver:
            try:
                pdf_data = extract_pdf_links_selenium(driver)
            finally:
                driver.quit()
    
    if not pdf_data:
        print("❌ No se encontraron enlaces PDF")
        return False
    
    print(f"\n📥 INICIANDO DESCARGA DE {len(pdf_data)} PDFs")
    print("=" * 50)
    
    successful_downloads = 0
    failed_downloads = 0
    
    for i, pdf_info in enumerate(pdf_data, 1):
        try:
            original_filename = pdf_info['filename']
            url = pdf_info['url']
            
            normalized_filename = normalize_filename(original_filename, municipios_map)
            
            print(f"\n📂 [{i:2d}/{len(pdf_data)}] {original_filename}")
            print(f"   🎯 Guardando como: {normalized_filename}")
            
            file_path = os.path.join(download_folder, normalized_filename)
            if os.path.exists(file_path):
                print(f"   ⏭️  Ya existe, saltando...")
                successful_downloads += 1
                continue
            
            if download_pdf(url, normalized_filename, download_folder):
                successful_downloads += 1
                time.sleep(1)  # Pausa más corta
            else:
                failed_downloads += 1
                
        except Exception as e:
            print(f"   ❌ Error procesando PDF {i}: {e}")
            failed_downloads += 1
    
    # Resumen
    print(f"\n" + "=" * 50)
    print(f"📊 RESUMEN:")
    print(f"   ✅ Exitosas: {successful_downloads}")
    print(f"   ❌ Fallidas: {failed_downloads}")
    
    downloaded_files = [f for f in os.listdir(download_folder) if f.endswith('.pdf')]
    print(f"   📁 Total PDFs: {len(downloaded_files)}")
    
    return successful_downloads > 0

def main():
    """Función principal"""
    print("🗳️  DESCARGA MEJORADA DE BOLETINES OFICIALES")
    print("=" * 55)
    
    try:
        success = download_all_pdfs()
        
        if success:
            print(f"\n🎉 ¡Proceso completado!")
            print(f"📁 Revisa: 'boletin oficial candidatos'")
        else:
            print(f"\n❌ Proceso falló")
            
    except KeyboardInterrupt:
        print(f"\n⏹️  Proceso interrumpido")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()