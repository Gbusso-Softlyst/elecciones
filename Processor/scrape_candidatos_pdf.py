#!/usr/bin/env python3
"""
Script para descargar todos los PDFs de candidatos desde la página del Juzgado Electoral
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
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import urllib.parse
from pathlib import Path

def setup_driver():
    """Configura el driver de Chrome para web scraping"""
    chrome_options = Options()
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver
    except Exception as e:
        print(f"❌ Error al inicializar Chrome driver: {e}")
        return None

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
        
        # Crear un mapeo de nombres para facilitar búsqueda
        municipios_map = {}
        for nombre in municipios.keys():
            # Normalizar nombre para búsqueda
            nombre_normalizado = nombre.upper().strip()
            municipios_map[nombre_normalizado] = nombre
            
            # Agregar variaciones comunes
            if "(" in nombre:
                nombre_sin_parentesis = nombre.split("(")[0].strip().upper()
                municipios_map[nombre_sin_parentesis] = nombre
        
        print(f"📋 Cargados {len(municipios)} municipios para mapeo")
        return municipios_map
        
    except FileNotFoundError:
        print("⚠️  No se encontró municipios_corrientes.json, usando nombres directos")
        return {}

def extract_pdf_links(driver):
    """Extrae todos los enlaces PDF de la página"""
    
    url = "https://www.juscorrientes.gov.ar/prensa/el-juzgado-electoral-dio-a-conocer-la-lista-completa-de-candidatos-para-las-elecciones-del-31-de-agosto/"
    
    try:
        print(f"🌐 Navegando a: {url}")
        driver.get(url)
        
        # Esperar a que la página cargue
        time.sleep(10)
        
        print("🔍 Buscando enlaces PDF...")
        
        # Buscar todos los enlaces que apunten a archivos PDF
        pdf_links = driver.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")
        
        if not pdf_links:
            # Buscar patrones alternativos
            pdf_links = driver.find_elements(By.XPATH, "//a[contains(@href, '/uploads/')]")
        
        pdf_data = []
        
        for link in pdf_links:
            try:
                href = link.get_attribute('href')
                text = link.text.strip()
                
                if href and '.pdf' in href:
                    pdf_data.append({
                        'url': href,
                        'text': text,
                        'filename': os.path.basename(href)
                    })
                    print(f"   📄 Encontrado: {text} -> {href}")
            except Exception as e:
                continue
        
        if not pdf_data:
            # Buscar en el HTML directamente
            print("🔍 Buscando patrones en el HTML...")
            page_source = driver.page_source
            
            import re
            # Buscar enlaces PDF en el HTML
            pdf_pattern = r'href=["\']([^"\']*\.pdf[^"\']*)["\']'
            matches = re.findall(pdf_pattern, page_source, re.IGNORECASE)
            
            for match in matches:
                if 'uploads' in match or 'candidatos' in match.lower():
                    # Construir URL completa si es relativa
                    if match.startswith('/'):
                        full_url = 'https://www.juscorrientes.gov.ar' + match
                    elif not match.startswith('http'):
                        full_url = 'https://www.juscorrientes.gov.ar/' + match
                    else:
                        full_url = match
                    
                    filename = os.path.basename(match)
                    pdf_data.append({
                        'url': full_url,
                        'text': filename,
                        'filename': filename
                    })
                    print(f"   📄 HTML Pattern: {filename} -> {full_url}")
        
        print(f"✅ Total de PDFs encontrados: {len(pdf_data)}")
        return pdf_data
        
    except Exception as e:
        print(f"❌ Error extrayendo enlaces PDF: {e}")
        return []

def normalize_filename(filename, municipios_map):
    """Normaliza el nombre del archivo basado en municipios conocidos"""
    
    # Extraer nombre base sin extensión
    base_name = os.path.splitext(filename)[0]
    
    # Patrones comunes para extraer el nombre del municipio
    patterns = [
        r'(\d+)-(.+)-\d+',  # Patrón: numero-MUNICIPIO-numero
        r'(\d+)-(.+)',       # Patrón: numero-MUNICIPIO
        r'(.+)-\d+',         # Patrón: MUNICIPIO-numero
    ]
    
    municipio_extraido = None
    
    for pattern in patterns:
        import re
        match = re.match(pattern, base_name, re.IGNORECASE)
        if match:
            if len(match.groups()) > 1:
                municipio_extraido = match.group(2).strip().upper()
            else:
                municipio_extraido = match.group(1).strip().upper()
            break
    
    # Si no se encontró patrón, usar el nombre completo
    if not municipio_extraido:
        municipio_extraido = base_name.upper()
    
    # Limpiar caracteres especiales
    municipio_extraido = municipio_extraido.replace('-', ' ').replace('_', ' ')
    
    # Buscar en el mapeo de municipios
    if municipio_extraido in municipios_map:
        municipio_final = municipios_map[municipio_extraido]
        return f"{municipio_final}_candidatos.pdf"
    
    # Buscar coincidencias parciales
    for key, value in municipios_map.items():
        if municipio_extraido in key or key in municipio_extraido:
            return f"{value}_candidatos.pdf"
    
    # Si no se encuentra, usar nombre original limpio
    return f"{municipio_extraido.title()}_candidatos.pdf"

def download_pdf(url, filename, download_folder):
    """Descarga un archivo PDF específico"""
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/pdf,application/octet-stream,*/*',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Referer': 'https://www.juscorrientes.gov.ar/'
        }
        
        response = requests.get(url, headers=headers, stream=True, timeout=30)
        response.raise_for_status()
        
        # Verificar que sea un PDF
        content_type = response.headers.get('Content-Type', '')
        if 'pdf' not in content_type.lower() and not url.endswith('.pdf'):
            print(f"   ⚠️  Advertencia: El archivo puede no ser un PDF ({content_type})")
        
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
            os.remove(file_path)  # Eliminar archivo vacío
            return False
            
    except requests.RequestException as e:
        print(f"   ❌ Error descargando {filename}: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Error inesperado con {filename}: {e}")
        return False

def download_all_pdfs():
    """Función principal para descargar todos los PDFs"""
    
    print("🚀 DESCARGADOR DE PDFs DE CANDIDATOS")
    print("=" * 50)
    
    # Crear carpeta de descarga
    download_folder = create_download_folder()
    
    # Cargar datos de municipios
    municipios_map = load_municipios_data()
    
    # Configurar driver
    driver = setup_driver()
    if not driver:
        return False
    
    try:
        # Extraer enlaces PDF
        pdf_data = extract_pdf_links(driver)
        
        if not pdf_data:
            print("❌ No se encontraron enlaces PDF")
            return False
        
        print(f"\n📥 INICIANDO DESCARGA DE {len(pdf_data)} PDFs")
        print("=" * 55)
        
        successful_downloads = 0
        failed_downloads = 0
        
        for i, pdf_info in enumerate(pdf_data, 1):
            try:
                original_filename = pdf_info['filename']
                url = pdf_info['url']
                
                # Normalizar nombre del archivo
                normalized_filename = normalize_filename(original_filename, municipios_map)
                
                print(f"\n📂 [{i:2d}/{len(pdf_data)}] {original_filename}")
                print(f"   🎯 Guardando como: {normalized_filename}")
                print(f"   🔗 URL: {url}")
                
                # Verificar si el archivo ya existe
                file_path = os.path.join(download_folder, normalized_filename)
                if os.path.exists(file_path):
                    print(f"   ⏭️  Ya existe, saltando...")
                    successful_downloads += 1
                    continue
                
                # Descargar archivo
                if download_pdf(url, normalized_filename, download_folder):
                    successful_downloads += 1
                    time.sleep(2)  # Pausa entre descargas
                else:
                    failed_downloads += 1
                
            except Exception as e:
                print(f"   ❌ Error procesando PDF {i}: {e}")
                failed_downloads += 1
                continue
        
        # Resumen final
        print(f"\n" + "=" * 55)
        print(f"📊 RESUMEN DE DESCARGA:")
        print(f"   ✅ Descargas exitosas: {successful_downloads}")
        print(f"   ❌ Descargas fallidas: {failed_downloads}")
        
        # Verificar archivos en carpeta
        downloaded_files = [f for f in os.listdir(download_folder) if f.endswith('.pdf')]
        print(f"   📁 Archivos PDF en carpeta: {len(downloaded_files)}")
        
        if downloaded_files:
            print(f"\n📋 Archivos descargados:")
            for pdf_file in sorted(downloaded_files)[:10]:  # Mostrar los primeros 10
                file_path = os.path.join(download_folder, pdf_file)
                file_size = os.path.getsize(file_path)
                print(f"   • {pdf_file} ({file_size:,} bytes)")
            
            if len(downloaded_files) > 10:
                print(f"   ... y {len(downloaded_files) - 10} archivos más")
        
        return successful_downloads > 0
        
    except Exception as e:
        print(f"❌ Error durante el proceso: {e}")
        return False
        
    finally:
        if driver:
            driver.quit()
            print("\n🔚 Driver cerrado")

def main():
    """Función principal"""
    print("🗳️  DESCARGA DE BOLETINES OFICIALES DE CANDIDATOS")
    print("=" * 60)
    
    try:
        success = download_all_pdfs()
        
        if success:
            print(f"\n🎉 ¡Proceso completado exitosamente!")
            print(f"📁 Revisa la carpeta 'boletin oficial candidatos'")
        else:
            print(f"\n❌ El proceso falló o no se descargaron archivos")
            print(f"💡 Verifica que la página web esté disponible")
            
    except KeyboardInterrupt:
        print(f"\n⏹️  Proceso interrumpido por el usuario")
    except Exception as e:
        print(f"\n❌ Error general: {e}")

if __name__ == "__main__":
    main()