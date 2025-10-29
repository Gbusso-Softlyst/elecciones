#!/usr/bin/env python3
"""
Script para generar el JSON completo de municipios con URLs basadas en municipio.json
"""

import json
import re
import unicodedata

def normalize_for_url(text):
    """
    Normaliza el nombre del municipio para crear una URL amigable
    """
    # Convertir a minúsculas
    text = text.lower()
    
    # Reemplazar caracteres especiales
    replacements = {
        'ñ': 'n',
        'á': 'a', 'à': 'a', 'ä': 'a', 'â': 'a',
        'é': 'e', 'è': 'e', 'ë': 'e', 'ê': 'e',
        'í': 'i', 'ì': 'i', 'ï': 'i', 'î': 'i',
        'ó': 'o', 'ò': 'o', 'ö': 'o', 'ô': 'o',
        'ú': 'u', 'ù': 'u', 'ü': 'u', 'û': 'u',
    }
    
    for original, replacement in replacements.items():
        text = text.replace(original, replacement)
    
    # Remover acentos usando unicodedata
    text = unicodedata.normalize('NFD', text)
    text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
    
    # Reemplazar espacios y caracteres especiales con guiones
    text = re.sub(r'[^\w\s-]', '', text)  # Remover puntuación excepto guiones
    text = re.sub(r'[-\s]+', '-', text)   # Convertir espacios y múltiples guiones a un solo guión
    
    # Limpiar guiones al inicio y final
    text = text.strip('-')
    
    return text

def generate_municipios_json():
    """
    Genera el JSON completo con todos los municipios y sus URLs
    """
    # Leer el archivo municipio.json
    try:
        with open('municipio.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        municipios_list = data.get('municipios', [])
        print(f"📋 Procesando {len(municipios_list)} municipios...")
        
    except FileNotFoundError:
        print("❌ No se encontró el archivo municipio.json")
        return None
    except json.JSONDecodeError:
        print("❌ Error al leer municipio.json")
        return None
    
    # Generar el diccionario con URLs
    municipios_dict = {}
    base_url = "https://elecciones2025.corrientes.gob.ar/municipios"
    
    print("\n🔗 Generando URLs para cada municipio:")
    print("-" * 60)
    
    for municipio in municipios_list:
        # Crear la URL normalizada
        url_slug = normalize_for_url(municipio)
        url = f"{base_url}/{url_slug}"
        
        municipios_dict[municipio] = url
        print(f"✅ {municipio}")
        print(f"   └─ {url}")
    
    return municipios_dict

def save_json(data, filename):
    """Guarda los datos en un archivo JSON"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        return True
    except Exception as e:
        print(f"❌ Error al guardar {filename}: {e}")
        return False

def main():
    """Función principal"""
    print("🚀 GENERANDO JSON COMPLETO DE MUNICIPIOS DE CORRIENTES")
    print("=" * 65)
    
    municipios = generate_municipios_json()
    
    if municipios:
        print(f"\n✅ PROCESAMIENTO COMPLETADO!")
        print(f"📊 Total de municipios: {len(municipios)}")
        
        # Guardar el archivo principal
        if save_json(municipios, "municipios_corrientes_completo.json"):
            print("✅ Archivo principal guardado: municipios_corrientes_completo.json")
        
        # También actualizar el archivo existente
        if save_json(municipios, "municipios_corrientes.json"):
            print("✅ Archivo actualizado: municipios_corrientes.json")
        
        print(f"\n🎉 ¡Proceso completado exitosamente!")
        print(f"📈 Se procesaron {len(municipios)} municipios con sus URLs correspondientes")
        
        # Mostrar algunos ejemplos
        print(f"\n📝 Ejemplos de URLs generadas:")
        examples = list(municipios.items())[:5]
        for name, url in examples:
            print(f"   • {name} → {url}")
        if len(municipios) > 5:
            print(f"   ... y {len(municipios) - 5} más")
            
    else:
        print("\n❌ No se pudieron procesar los municipios")

if __name__ == "__main__":
    main()