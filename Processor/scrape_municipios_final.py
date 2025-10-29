#!/usr/bin/env python3
"""
Script final para extraer municipios de Corrientes sin dependencias pesadas
"""

import requests
import json
import re
from bs4 import BeautifulSoup

def get_page_content():
    """Obtiene el contenido de la página con varios métodos"""
    url = "https://elecciones2025.corrientes.gob.ar/municipios"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'es-AR,es;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        print(f"Página obtenida exitosamente. Tamaño: {len(response.text)} caracteres")
        return response.text
    except Exception as e:
        print(f"Error al obtener la página: {e}")
        return None

def extract_from_html(html_content):
    """Extrae municipios del HTML usando múltiples estrategias"""
    municipios = {}
    
    if not html_content:
        return municipios
    
    # Estrategia 1: Buscar en el HTML parseado
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Buscar enlaces con clases específicas
    link_classes = [
        'text-blue-600',
        'municipality-link',
        'municipio-link',
        'hover:text-blue-800',
        'transition-colors'
    ]
    
    for class_name in link_classes:
        links = soup.find_all('a', class_=re.compile(class_name))
        for link in links:
            text = link.get_text(strip=True)
            href = link.get('href', '')
            if text and href and len(text) > 2:
                if href.startswith('/'):
                    href = f"https://elecciones2025.corrientes.gob.ar{href}"
                municipios[text] = href
                print(f"Clase {class_name}: {text} -> {href}")
    
    # Estrategia 2: Buscar en JavaScript embebido
    script_tags = soup.find_all('script')
    for script in script_tags:
        script_content = script.string or ''
        
        # Buscar patrones de datos JSON
        json_patterns = [
            r'"municipios?":\s*\[(.*?)\]',
            r'municipios\s*=\s*\[(.*?)\]',
            r'"name":\s*"([^"]+)".*?"href":\s*"([^"]+)"',
            r'"nombre":\s*"([^"]+)".*?"url":\s*"([^"]+)"'
        ]
        
        for pattern in json_patterns:
            matches = re.findall(pattern, script_content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                print(f"JavaScript match: {str(match)[:100]}...")
    
    # Estrategia 3: Buscar municipios conocidos de Corrientes en el HTML
    municipios_conocidos = [
        "9 DE JULIO", "BELLA VISTA", "BERÓN DE ASTRADA", "CAPITAL", 
        "CONCEPCIÓN", "CORRIENTES", "CURUZÚ CUATIÁ", "EMPEDRADO", 
        "ESQUINA", "GOYA", "ITUZAINGÓ", "LAVALLE", "LIBRES", 
        "MERCEDES", "MONTE CASEROS", "PASO DE LOS LIBRES", 
        "SALADAS", "SAN COSME", "SAN LUIS DEL PALMAR", 
        "SAN MARTÍN", "SAN MIGUEL", "SANTO TOMÉ", "SAUCE", "VIRASORO"
    ]
    
    for municipio in municipios_conocidos:
        # Buscar el municipio en el HTML
        pattern = rf'<a[^>]*href=["\']([^"\']+)["\'][^>]*>.*?{re.escape(municipio)}.*?</a>'
        matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
        
        for href in matches:
            if href.startswith('/'):
                href = f"https://elecciones2025.corrientes.gob.ar{href}"
            municipios[municipio] = href
            print(f"Municipio conocido: {municipio} -> {href}")
    
    # Estrategia 4: Buscar cualquier enlace que contenga palabras clave de municipios
    all_links = soup.find_all('a', href=True)
    for link in all_links:
        text = link.get_text(strip=True).upper()
        href = link.get('href', '')
        
        # Filtrar por patrones comunes de municipios argentinos
        if any(keyword in text for keyword in ['DE ', 'SAN ', 'SANTO ', 'SANTA ', 'LA ', 'EL ', 'LAS ', 'LOS ']):
            if len(text) > 3 and len(text) < 50:  # Longitud razonable
                if href.startswith('/'):
                    href = f"https://elecciones2025.corrientes.gob.ar{href}"
                if href not in ['https://elecciones2025.corrientes.gob.ar/', 
                              'https://elecciones2025.corrientes.gob.ar/municipios']:
                    municipios[text] = href
                    print(f"Patrón general: {text} -> {href}")
    
    return municipios

def extract_from_network_tab():
    """
    Simula llamadas a APIs que podrían existir
    """
    municipios = {}
    base_url = "https://elecciones2025.corrientes.gob.ar"
    
    # Posibles endpoints de API
    api_endpoints = [
        "/api/municipios",
        "/api/elecciones/municipios",
        "/data/municipios.json",
        "/municipios.json",
        "/api/locations",
        "/_next/static/chunks/pages/municipios"
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'es-AR,es;q=0.9',
        'Referer': 'https://elecciones2025.corrientes.gob.ar/municipios'
    }
    
    for endpoint in api_endpoints:
        try:
            url = f"{base_url}{endpoint}"
            print(f"Intentando API: {url}")
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"API exitosa: {url}")
                    print(f"Datos: {str(data)[:200]}...")
                    
                    # Intentar extraer municipios del JSON
                    if isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict):
                                name = item.get('name') or item.get('nombre') or item.get('municipio')
                                url_item = item.get('url') or item.get('href') or item.get('link')
                                if name and url_item:
                                    municipios[name] = url_item
                    
                except ValueError:
                    # No es JSON, pero podría contener datos útiles
                    content = response.text
                    if 'municipio' in content.lower():
                        print(f"Contenido no-JSON con municipios: {content[:100]}...")
                        
        except Exception as e:
            continue
    
    return municipios

def save_to_json(data, filename="municipios.json"):
    """Guarda los datos en JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        print(f"📄 Datos guardados en: {filename}")
        return True
    except Exception as e:
        print(f"❌ Error al guardar JSON: {e}")
        return False

def main():
    """Función principal"""
    print("🚀 Iniciando extracción completa de municipios de Corrientes\n")
    
    municipios_total = {}
    
    # Método 1: Scraping HTML directo
    print("📍 Método 1: Analizando HTML de la página...")
    html_content = get_page_content()
    municipios_html = extract_from_html(html_content)
    municipios_total.update(municipios_html)
    print(f"   Encontrados: {len(municipios_html)} municipios\n")
    
    # Método 2: Intentar APIs
    print("📍 Método 2: Buscando APIs...")
    municipios_api = extract_from_network_tab()
    municipios_total.update(municipios_api)
    print(f"   Encontrados: {len(municipios_api)} municipios adicionales\n")
    
    # Mostrar resultados
    if municipios_total:
        print(f"✅ TOTAL ENCONTRADO: {len(municipios_total)} municipios")
        print("\n📋 Lista completa:")
        for nombre, url in sorted(municipios_total.items()):
            print(f"   • {nombre}")
            print(f"     └─ {url}")
        
        if save_to_json(municipios_total):
            print(f"\n🎉 ¡Proceso completado exitosamente!")
            print(f"📊 Archivo JSON creado con {len(municipios_total)} municipios")
        else:
            print("\n❌ Error al guardar el archivo JSON")
    else:
        print("❌ No se encontraron municipios")
        print("\n💡 Sugerencias:")
        print("   - La página podría usar JavaScript complejo")
        print("   - Podría tener protecciones anti-scraping")
        print("   - Los datos podrían cargarse de forma asíncrona")
        
        # Mostrar una muestra del HTML para debug
        if html_content:
            print(f"\n🔍 Muestra del HTML obtenido:")
            print(html_content[:500] + "...")

if __name__ == "__main__":
    main()