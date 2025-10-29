#!/usr/bin/env python3
"""
Script para extraer nombres de municipios y sus enlaces de la página de elecciones de Corrientes
"""

import requests
from bs4 import BeautifulSoup
import json
import time

def scrape_municipios():
    """
    Extrae todos los nombres de municipios y sus enlaces de la página web
    """
    url = "https://elecciones2025.corrientes.gob.ar/municipios"
    
    try:
        # Hacer la solicitud HTTP con headers para simular un navegador
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        print(f"Obteniendo datos de: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parsear el HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Buscar enlaces de municipios con la clase específica
        municipios = {}
        
        # Buscar enlaces con las clases CSS mencionadas
        links = soup.find_all('a', class_='text-blue-600 transition-colors hover:text-blue-800 hover:underline print:text-black print:no-underline')
        
        if not links:
            # Buscar patrones alternativos
            links = soup.find_all('a', href=True)
            print(f"Encontrados {len(links)} enlaces en total")
            
        for link in links:
            nombre = link.get_text(strip=True)
            href = link.get('href', '')
            
            # Filtrar solo enlaces que parezcan ser municipios
            if nombre and href and len(nombre) > 2:
                # Convertir href relativo a absoluto si es necesario
                if href.startswith('/'):
                    href = f"https://elecciones2025.corrientes.gob.ar{href}"
                elif not href.startswith('http'):
                    href = f"https://elecciones2025.corrientes.gob.ar/{href}"
                
                municipios[nombre] = href
                print(f"Encontrado: {nombre} -> {href}")
        
        if not municipios:
            print("No se encontraron municipios con el patrón especificado")
            print("Buscando patrones alternativos...")
            
            # Buscar todos los enlaces que contengan texto significativo
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                text = link.get_text(strip=True)
                href = link.get('href', '')
                
                # Filtros para identificar municipios
                if (text and len(text) > 2 and 
                    not text.lower() in ['inicio', 'contacto', 'ayuda', 'home'] and
                    'municipio' in href.lower() or 'eleccion' in href.lower()):
                    
                    if href.startswith('/'):
                        href = f"https://elecciones2025.corrientes.gob.ar{href}"
                    
                    municipios[text] = href
                    print(f"Alternativo: {text} -> {href}")
        
        return municipios
        
    except requests.RequestException as e:
        print(f"Error al obtener la página: {e}")
        return {}
    except Exception as e:
        print(f"Error inesperado: {e}")
        return {}

def save_to_json(data, filename="municipios.json"):
    """
    Guarda los datos en un archivo JSON
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        print(f"Datos guardados en: {filename}")
        return True
    except Exception as e:
        print(f"Error al guardar JSON: {e}")
        return False

def main():
    """
    Función principal
    """
    print("Iniciando extracción de municipios...")
    
    municipios = scrape_municipios()
    
    if municipios:
        print(f"\nSe encontraron {len(municipios)} municipios:")
        for nombre, url in sorted(municipios.items()):
            print(f"  {nombre}: {url}")
        
        if save_to_json(municipios):
            print(f"\n✅ Proceso completado exitosamente!")
            print(f"Archivo JSON creado con {len(municipios)} municipios")
        else:
            print("\n❌ Error al guardar el archivo JSON")
    else:
        print("\n❌ No se encontraron municipios")

if __name__ == "__main__":
    main()