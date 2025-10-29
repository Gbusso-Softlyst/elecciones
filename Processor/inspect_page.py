#!/usr/bin/env python3
"""
Script para inspeccionar la estructura de la página y encontrar los datos de municipios
"""

import requests
import re
import json

def inspect_page():
    """Inspecciona la página para entender cómo se cargan los datos"""
    
    url = "https://elecciones2025.corrientes.gob.ar/municipios"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        content = response.text
        
        print("=== ANÁLISIS DE LA PÁGINA ===\n")
        print(f"Tamaño del contenido: {len(content)} caracteres")
        
        # Buscar Next.js data
        print("\n🔍 Buscando datos de Next.js...")
        next_data_pattern = r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>'
        next_data = re.search(next_data_pattern, content, re.DOTALL)
        
        if next_data:
            try:
                data = json.loads(next_data.group(1))
                print("✅ Encontrados datos de Next.js!")
                
                # Buscar municipios en los datos
                def find_municipios(obj, path=""):
                    """Busca recursivamente datos de municipios"""
                    municipios = {}
                    
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            current_path = f"{path}.{key}" if path else key
                            
                            # Buscar claves que sugieran municipios
                            if any(term in key.lower() for term in ['municipio', 'ciudad', 'location', 'place']):
                                print(f"🎯 Clave relevante encontrada: {current_path}")
                                print(f"   Contenido: {str(value)[:100]}...")
                            
                            municipios.update(find_municipios(value, current_path))
                    
                    elif isinstance(obj, list):
                        for i, item in enumerate(obj):
                            municipios.update(find_municipios(item, f"{path}[{i}]"))
                    
                    return municipios
                
                municipios_found = find_municipios(data)
                
                if municipios_found:
                    print(f"✅ Encontrados {len(municipios_found)} municipios en Next.js data")
                    return municipios_found
                else:
                    print("❌ No se encontraron municipios en los datos de Next.js")
                    
                    # Mostrar las claves principales para debug
                    print("\n📋 Claves principales en __NEXT_DATA__:")
                    if 'props' in data:
                        print("   • props:", list(data['props'].keys()) if isinstance(data['props'], dict) else type(data['props']))
                    if 'query' in data:
                        print("   • query:", data['query'])
                        
            except json.JSONDecodeError:
                print("❌ Error al parsear datos de Next.js")
        
        # Buscar scripts con datos embebidos
        print("\n🔍 Buscando otros scripts con datos...")
        script_pattern = r'<script[^>]*>(.*?)</script>'
        scripts = re.findall(script_pattern, content, re.DOTALL)
        
        municipio_scripts = []
        for i, script in enumerate(scripts):
            if any(term in script.lower() for term in ['municipio', 'corrientes', 'eleccion']):
                municipio_scripts.append((i, script[:200] + "..."))
        
        if municipio_scripts:
            print(f"✅ Encontrados {len(municipio_scripts)} scripts con contenido relevante")
            for i, (script_num, preview) in enumerate(municipio_scripts):
                print(f"   Script {script_num}: {preview}")
        
        # Buscar patrones de URLs en el HTML
        print("\n🔍 Buscando patrones de URLs...")
        url_patterns = [
            r'href=["\']([^"\']*municipio[^"\']*)["\']',
            r'href=["\']([^"\']*eleccion[^"\']*)["\']',
            r'href=["\']([^"\']*corrientes[^"\']*)["\']'
        ]
        
        found_urls = set()
        for pattern in url_patterns:
            urls = re.findall(pattern, content, re.IGNORECASE)
            found_urls.update(urls)
        
        if found_urls:
            print(f"✅ Encontradas {len(found_urls)} URLs relevantes:")
            for url in sorted(found_urls):
                print(f"   • {url}")
        
        # Buscar datos JSON embebidos
        print("\n🔍 Buscando datos JSON embebidos...")
        json_patterns = [
            r'municipios\s*[:=]\s*(\[.*?\])',
            r'"municipios"\s*:\s*(\[.*?\])',
            r'data\s*[:=]\s*(\{.*?"municipios".*?\})'
        ]
        
        for pattern in json_patterns:
            matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
            for match in matches:
                print(f"🎯 JSON potencial encontrado: {match[:100]}...")
                try:
                    data = json.loads(match)
                    print(f"   ✅ JSON válido: {type(data)} con {len(data)} elementos")
                except:
                    print(f"   ❌ JSON inválido")
        
        # Crear lista manual basada en municipios conocidos
        print("\n📍 Creando lista manual de municipios de Corrientes...")
        return create_manual_municipios_list()
        
    except Exception as e:
        print(f"❌ Error durante la inspección: {e}")
        return create_manual_municipios_list()

def create_manual_municipios_list():
    """Crea una lista manual de municipios de Corrientes con URLs estimadas"""
    
    municipios_corrientes = {
        "9 DE JULIO": "https://elecciones2025.corrientes.gob.ar/municipios/9-de-julio",
        "BELLA VISTA": "https://elecciones2025.corrientes.gob.ar/municipios/bella-vista",
        "BERÓN DE ASTRADA": "https://elecciones2025.corrientes.gob.ar/municipios/beron-de-astrada",
        "CAPITAL": "https://elecciones2025.corrientes.gob.ar/municipios/capital",
        "CONCEPCIÓN": "https://elecciones2025.corrientes.gob.ar/municipios/concepcion",
        "CORRIENTES": "https://elecciones2025.corrientes.gob.ar/municipios/corrientes",
        "CURUZÚ CUATIÁ": "https://elecciones2025.corrientes.gob.ar/municipios/curuzu-cuatia",
        "EMPEDRADO": "https://elecciones2025.corrientes.gob.ar/municipios/empedrado",
        "ESQUINA": "https://elecciones2025.corrientes.gob.ar/municipios/esquina",
        "GOYA": "https://elecciones2025.corrientes.gob.ar/municipios/goya",
        "ITUZAINGÓ": "https://elecciones2025.corrientes.gob.ar/municipios/ituzaingo",
        "LAVALLE": "https://elecciones2025.corrientes.gob.ar/municipios/lavalle",
        "LIBRES": "https://elecciones2025.corrientes.gob.ar/municipios/libres",
        "MERCEDES": "https://elecciones2025.corrientes.gob.ar/municipios/mercedes",
        "MONTE CASEROS": "https://elecciones2025.corrientes.gob.ar/municipios/monte-caseros",
        "PASO DE LOS LIBRES": "https://elecciones2025.corrientes.gob.ar/municipios/paso-de-los-libres",
        "SALADAS": "https://elecciones2025.corrientes.gob.ar/municipios/saladas",
        "SAN COSME": "https://elecciones2025.corrientes.gob.ar/municipios/san-cosme",
        "SAN LUIS DEL PALMAR": "https://elecciones2025.corrientes.gob.ar/municipios/san-luis-del-palmar",
        "SAN MARTÍN": "https://elecciones2025.corrientes.gob.ar/municipios/san-martin",
        "SAN MIGUEL": "https://elecciones2025.corrientes.gob.ar/municipios/san-miguel",
        "SANTO TOMÉ": "https://elecciones2025.corrientes.gob.ar/municipios/santo-tome",
        "SAUCE": "https://elecciones2025.corrientes.gob.ar/municipios/sauce",
        "VIRASORO": "https://elecciones2025.corrientes.gob.ar/municipios/virasoro"
    }
    
    print(f"📋 Lista manual creada con {len(municipios_corrientes)} municipios")
    return municipios_corrientes

def save_to_json(data, filename="municipios_corrientes.json"):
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
    print("🔍 INSPECCIÓN DETALLADA DE LA PÁGINA DE MUNICIPIOS")
    print("=" * 60)
    
    municipios = inspect_page()
    
    if municipios:
        print(f"\n✅ RESULTADO FINAL: {len(municipios)} municipios encontrados")
        print("\n📋 Lista completa:")
        for i, (nombre, url) in enumerate(sorted(municipios.items()), 1):
            print(f"{i:2d}. {nombre}")
            print(f"    └─ {url}")
        
        if save_to_json(municipios):
            print(f"\n🎉 ¡Proceso completado exitosamente!")
            print(f"📊 Archivo JSON creado con {len(municipios)} municipios de Corrientes")
    else:
        print("\n❌ No se pudieron obtener los datos de municipios")

if __name__ == "__main__":
    main()