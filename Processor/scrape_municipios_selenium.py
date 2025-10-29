#!/usr/bin/env python3
"""
Script para extraer nombres de municipios usando Selenium para contenido JavaScript
"""

import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException

def setup_driver():
    """
    Configura el driver de Chrome para web scraping
    """
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Ejecutar en modo headless
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except WebDriverException as e:
        print(f"Error al inicializar Chrome driver: {e}")
        print("Asegúrate de tener ChromeDriver instalado")
        return None

def scrape_municipios_selenium():
    """
    Extrae municipios usando Selenium
    """
    driver = setup_driver()
    if not driver:
        return {}
    
    try:
        url = "https://elecciones2025.corrientes.gob.ar/municipios"
        print(f"Cargando página: {url}")
        
        driver.get(url)
        
        # Esperar a que la página cargue completamente
        print("Esperando que la página cargue...")
        time.sleep(5)
        
        # Buscar municipios con diferentes selectores
        municipios = {}
        
        # Probar varios selectores CSS
        selectors = [
            "a[class*='text-blue-600']",
            "a[href*='municipio']",
            "a[class*='municipio']",
            ".municipality-link",
            "[data-municipality]",
            "a:contains('DE')",  # Muchos municipios tienen "DE" como en "9 DE JULIO"
        ]
        
        for selector in selectors:
            try:
                print(f"Probando selector: {selector}")
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for element in elements:
                    try:
                        nombre = element.text.strip()
                        href = element.get_attribute('href')
                        
                        if nombre and href and len(nombre) > 2:
                            municipios[nombre] = href
                            print(f"Encontrado: {nombre} -> {href}")
                    except Exception as e:
                        continue
                        
            except Exception as e:
                print(f"Error con selector {selector}: {e}")
                continue
        
        # Si no encuentra nada, buscar todos los enlaces y filtrar
        if not municipios:
            print("Buscando todos los enlaces...")
            all_links = driver.find_elements(By.TAG_NAME, "a")
            
            for link in all_links:
                try:
                    text = link.text.strip()
                    href = link.get_attribute('href')
                    
                    if (text and href and len(text) > 2 and
                        any(keyword in text.upper() for keyword in ['DE', 'BELLA', 'SANTO', 'SAN', 'LA ', 'EL ']) and
                        href != url):
                        
                        municipios[text] = href
                        print(f"Filtrado: {text} -> {href}")
                        
                except Exception:
                    continue
        
        return municipios
        
    except Exception as e:
        print(f"Error durante el scraping: {e}")
        return {}
    finally:
        if driver:
            driver.quit()

def scrape_with_requests_advanced():
    """
    Versión avanzada con requests que busca patrones específicos
    """
    import requests
    from bs4 import BeautifulSoup
    import re
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-AR,es;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        response = requests.get("https://elecciones2025.corrientes.gob.ar/municipios", 
                              headers=headers, timeout=30)
        
        # Buscar en el HTML crudo primero
        content = response.text
        
        # Buscar patrones de municipios en JavaScript o datos embebidos
        municipios = {}
        
        # Patrón para encontrar datos JSON embebidos
        json_pattern = r'"municipios?":\s*\[(.*?)\]'
        json_matches = re.findall(json_pattern, content, re.IGNORECASE | re.DOTALL)
        
        for match in json_matches:
            print(f"JSON encontrado: {match[:100]}...")
        
        # Buscar nombres de municipios conocidos de Corrientes
        municipios_corrientes = [
            "BELLA VISTA", "BERÓN DE ASTRADA", "CAPITAL", "CONCEPCIÓN", 
            "CORRIENTES", "CURUZÚ CUATIÁ", "EMPEDRADO", "ESQUINA", 
            "GOYA", "ITUZAINGÓ", "LAVALLE", "LIBRES", "MERCEDES", 
            "MONTE CASEROS", "PASO DE LOS LIBRES", "SALADAS", 
            "SAN COSME", "SAN LUIS DEL PALMAR", "SAN MARTÍN", 
            "SAN MIGUEL", "SANTO TOMÉ", "SAUCE", "VIRASORO", 
            "9 DE JULIO"
        ]
        
        # Buscar estos nombres en el contenido
        for municipio in municipios_corrientes:
            pattern = rf'href=["\']([^"\']*)["\'][^>]*>([^<]*{re.escape(municipio)}[^<]*)</i?>'
            matches = re.findall(pattern, content, re.IGNORECASE)
            
            for href, text in matches:
                text = text.strip()
                if href.startswith('/'):
                    href = f"https://elecciones2025.corrientes.gob.ar{href}"
                municipios[text] = href
                print(f"Patrón encontrado: {text} -> {href}")
        
        return municipios
        
    except Exception as e:
        print(f"Error en scraping avanzado: {e}")
        return {}

def save_to_json(data, filename="municipios.json"):
    """Guarda los datos en JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        print(f"Datos guardados en: {filename}")
        return True
    except Exception as e:
        print(f"Error al guardar JSON: {e}")
        return False

def main():
    """Función principal"""
    print("=== Extracción de Municipios de Corrientes ===\n")
    
    municipios = {}
    
    # Intentar primero con requests avanzado
    print("1. Intentando con requests y patrones avanzados...")
    municipios.update(scrape_with_requests_advanced())
    
    # Si no encuentra suficientes, intentar con Selenium
    if len(municipios) < 5:
        print("\n2. Intentando con Selenium...")
        municipios.update(scrape_municipios_selenium())
    
    if municipios:
        print(f"\n✅ Se encontraron {len(municipios)} municipios:")
        for nombre, url in sorted(municipios.items()):
            print(f"  • {nombre}: {url}")
        
        if save_to_json(municipios):
            print(f"\n🎉 Proceso completado! Archivo creado con {len(municipios)} municipios")
        else:
            print("\n❌ Error al guardar el archivo")
    else:
        print("\n❌ No se encontraron municipios")
        print("Es posible que la página use JavaScript complejo o tenga protecciones anti-bot")

if __name__ == "__main__":
    main()