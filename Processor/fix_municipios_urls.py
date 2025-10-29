#!/usr/bin/env python3
"""
Script para corregir las URLs de municipios con el formato real del sitio
"""

import json
import urllib.parse

def normalize_for_real_url(text):
    """
    Normaliza el nombre del municipio para la URL real manteniendo acentos y caracteres especiales
    """
    # Convertir a minúsculas
    text = text.lower()
    
    # Reemplazar espacios con guiones
    text = text.replace(' ', '-')
    
    # URL encode para caracteres especiales (ñ, acentos, etc)
    text = urllib.parse.quote(text, safe='-')
    
    return text

def generate_real_municipios_urls():
    """
    Genera URLs reales basadas en el patrón del sitio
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
    
    # Generar el diccionario con URLs reales
    municipios_dict = {}
    base_url = "https://elecciones2025.corrientes.gob.ar/escrutinio/municipio"
    
    print("\n🔗 Generando URLs reales para cada municipio:")
    print("-" * 70)
    
    for i, municipio in enumerate(municipios_list, 1):
        # Crear la URL normalizada con URL encoding
        url_slug = normalize_for_real_url(municipio)
        # El patrón real incluye un ID numérico
        url = f"{base_url}/{i}/{url_slug}"
        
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

def test_url_encoding():
    """Prueba la codificación de URLs con algunos ejemplos"""
    print("\n🧪 PRUEBAS DE CODIFICACIÓN:")
    print("-" * 40)
    
    test_cases = [
        "CAA CATÍ (NUESTRA SEÑORA DEL ROSARIO DE CAA CATÍ)",
        "BERÓN DE ASTRADA",
        "CONCEPCIÓN DEL YAGUARETÉ CORÁ",
        "9 DE JULIO",
        "SANTA ANA DE LOS GUÁCARAS"
    ]
    
    for test in test_cases:
        encoded = normalize_for_real_url(test)
        print(f"Original: {test}")
        print(f"Encoded:  {encoded}")
        print()

def main():
    """Función principal"""
    print("🚀 CORRIGIENDO URLs DE MUNICIPIOS CON FORMATO REAL")
    print("=" * 65)
    
    # Mostrar pruebas de codificación
    test_url_encoding()
    
    municipios = generate_real_municipios_urls()
    
    if municipios:
        print(f"\n✅ PROCESAMIENTO COMPLETADO!")
        print(f"📊 Total de municipios: {len(municipios)}")
        
        # Guardar el archivo corregido
        if save_json(municipios, "municipios_corrientes_real.json"):
            print("✅ Archivo guardado: municipios_corrientes_real.json")
        
        # También actualizar el archivo principal
        if save_json(municipios, "municipios_corrientes.json"):
            print("✅ Archivo principal actualizado: municipios_corrientes.json")
        
        print(f"\n🎉 ¡Proceso completado exitosamente!")
        print(f"📈 Se procesaron {len(municipios)} municipios con URLs reales")
        
        # Mostrar algunos ejemplos con caracteres especiales
        print(f"\n📝 Ejemplos de URLs con caracteres especiales:")
        examples_with_special = [
            ("CAA CATÍ (NUESTRA SEÑORA DEL ROSARIO DE CAA CATÍ)", municipios.get("CAA CATÍ (NUESTRA SEÑORA DEL ROSARIO DE CAA CATÍ)")),
            ("BERÓN DE ASTRADA", municipios.get("BERÓN DE ASTRADA")),
            ("CONCEPCIÓN DEL YAGUARETÉ CORÁ", municipios.get("CONCEPCIÓN DEL YAGUARETÉ CORÁ")),
            ("SANTA ANA DE LOS GUÁCARAS", municipios.get("SANTA ANA DE LOS GUÁCARAS"))
        ]
        
        for name, url in examples_with_special:
            if url:
                print(f"   • {name}")
                print(f"     └─ {url}")
            
    else:
        print("\n❌ No se pudieron procesar los municipios")

if __name__ == "__main__":
    main()