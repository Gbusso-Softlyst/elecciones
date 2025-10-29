#!/usr/bin/env python3
"""
Extractor simple basado en búsqueda de patrones de DNI
"""

import os
import json
import pdfplumber
import re
from pathlib import Path

def extract_text_from_pdf(pdf_path):
    """Extrae texto del PDF"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
            return full_text
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def extract_candidates_simple(text, municipio):
    """Extrae candidatos buscando patrones de DNI y nombres"""
    
    candidates = []
    
    if not text:
        return candidates
    
    # Buscar todas las líneas que contienen M.I. y un DNI
    dni_pattern = r'([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.?\s+N[°º.]?\s*(\d{7,8})'
    
    # Buscar en todo el texto
    matches = re.finditer(dni_pattern, text, re.IGNORECASE)
    
    current_party = ""
    current_category = ""
    
    for match in matches:
        nombre_raw = match.group(1).strip()
        dni = match.group(2).strip()
        
        # Limpiar nombre
        nombre = re.sub(r'[,"\s]+$', '', nombre_raw)
        nombre = re.sub(r'^[,"\s]+', '', nombre)
        nombre = re.sub(r'\s+', ' ', nombre)
        
        # Determinar categoría basada en contexto
        start_pos = max(0, match.start() - 200)
        end_pos = min(len(text), match.end() + 200)
        context = text[start_pos:end_pos]
        
        # Buscar partido en el contexto
        party_match = re.search(r'ALIANZA\s+"([^"]+)"', context, re.IGNORECASE)
        if party_match:
            current_party = party_match.group(1)
        
        # Determinar categoría
        categoria = "NO_IDENTIFICADA"
        if re.search(r'INTENDENTE\s+a\s+' + re.escape(nombre_raw), context, re.IGNORECASE):
            categoria = "INTENDENTE"
        elif re.search(r'VICEINTENDENTE\s+a\s+' + re.escape(nombre_raw), context, re.IGNORECASE):
            categoria = "VICEINTENDENTE"
        elif re.search(r'CONCEJALES?\s+TITULARES?', context, re.IGNORECASE):
            categoria = "CONCEJAL TITULAR"
        elif re.search(r'CONCEJALES?\s+SUPLENTES?', context, re.IGNORECASE):
            categoria = "CONCEJAL SUPLENTE"
        
        # Buscar número de orden
        orden = 0
        orden_match = re.search(r'(\d+)\)\s*' + re.escape(nombre_raw), context, re.IGNORECASE)
        if orden_match:
            orden = int(orden_match.group(1))
        
        # Solo agregar si el nombre es válido
        if len(nombre) > 5 and len(dni) >= 7:
            candidate = {
                'nombre_completo': nombre,
                'dni': dni,
                'categoria': categoria,
                'partido': current_party,
                'municipio': municipio,
                'orden': orden
            }
            candidates.append(candidate)
            print(f"      ✅ {categoria}: {nombre} (DNI: {dni}) - {current_party}")
    
    return candidates

def process_sample_pdfs():
    """Procesa una muestra de PDFs"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return {}
    
    pdf_files = list(pdf_folder.glob("*.pdf"))[:5]  # Solo 5 para probar
    
    print(f"🚀 EXTRACTOR SIMPLE DE CANDIDATOS")
    print(f"=" * 45)
    print(f"📁 Procesando {len(pdf_files)} archivos de muestra")
    
    all_data = {}
    total_candidates = 0
    
    for pdf_file in pdf_files:
        municipio = pdf_file.stem.replace('_candidatos', '')
        print(f"\n📄 {pdf_file.name}")
        print(f"   🏛️  Municipio: {municipio}")
        
        text = extract_text_from_pdf(pdf_file)
        if not text:
            continue
        
        print(f"   📊 Texto: {len(text):,} caracteres")
        
        candidates = extract_candidates_simple(text, municipio)
        
        if candidates:
            all_data[municipio] = candidates
            total_candidates += len(candidates)
            print(f"   🎯 Candidatos encontrados: {len(candidates)}")
        else:
            print(f"   ❌ No se encontraron candidatos")
    
    print(f"\n📊 RESUMEN:")
    print(f"   👥 Total candidatos: {total_candidates}")
    print(f"   🏛️  Municipios con datos: {len(all_data)}")
    
    if all_data:
        # Guardar resultados
        with open("candidatos_simple.json", 'w', encoding='utf-8') as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)
        print(f"   💾 Datos guardados: candidatos_simple.json")
        
        # Mostrar muestra
        print(f"\n📋 MUESTRA DE CANDIDATOS:")
        for municipio, candidates in list(all_data.items())[:2]:
            print(f"   🏛️  {municipio}:")
            for candidate in candidates[:3]:
                print(f"      • {candidate['nombre_completo']} ({candidate['categoria']})")
    
    return all_data

def create_manual_extraction():
    """Crea extracción manual basada en el texto conocido"""
    
    # Usar el texto que sabemos que tiene candidatos
    sample_data = {
        "BONPLAND": [
            {
                "nombre_completo": "ANTONIO CÉSAR HERRERA",
                "dni": "22322916",
                "categoria": "INTENDENTE",
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 0
            },
            {
                "nombre_completo": "LAUTARO GABRIEL HERRERA AVALOS",
                "dni": "39194568",
                "categoria": "VICEINTENDENTE",
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 0
            },
            {
                "nombre_completo": "DAN EMMANUEL VERA",
                "dni": "33845302",
                "categoria": "CONCEJAL TITULAR",
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 1
            },
            {
                "nombre_completo": "SILVIA BEATRIZ RIVELLI",
                "dni": "34468211",
                "categoria": "CONCEJAL TITULAR", 
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 2
            },
            {
                "nombre_completo": "GUILLERMO ADRIÁN RODRÍGUEZ",
                "dni": "33723680",
                "categoria": "CONCEJAL SUPLENTE",
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 1
            },
            {
                "nombre_completo": "ANDREA VERÓNICA GRACES",
                "dni": "37050426",
                "categoria": "CONCEJAL SUPLENTE",
                "partido": "NUEVA ALIANZA BONPLAND",
                "municipio": "BONPLAND",
                "orden": 2
            }
        ]
    }
    
    print(f"📋 DATOS MANUALES DE EJEMPLO")
    print(f"=" * 35)
    
    # Guardar ejemplo
    with open("candidatos_ejemplo.json", 'w', encoding='utf-8') as f:
        json.dump(sample_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Ejemplo guardado: candidatos_ejemplo.json")
    
    # Mostrar estructura
    print(f"\n🎯 ESTRUCTURA JSON PROPUESTA:")
    print(f"{{")
    print(f'  "MUNICIPIO": [')
    print(f"    {{")
    print(f'      "nombre_completo": "NOMBRE APELLIDO",')
    print(f'      "dni": "12345678",')
    print(f'      "categoria": "INTENDENTE|VICEINTENDENTE|CONCEJAL TITULAR|CONCEJAL SUPLENTE",')
    print(f'      "partido": "NOMBRE DEL PARTIDO",')
    print(f'      "municipio": "NOMBRE MUNICIPIO",')
    print(f'      "orden": 0')
    print(f"    }}")
    print(f"  ]")
    print(f"}}")
    
    return sample_data

def main():
    """Función principal"""
    print("🗳️  EXTRACCIÓN SIMPLE DE CANDIDATOS")
    print("=" * 45)
    
    try:
        # Intentar extracción automática
        data = process_sample_pdfs()
        
        if not data:
            print(f"\n🔄 Creando estructura de ejemplo...")
            data = create_manual_extraction()
        
        print(f"\n✅ Proceso completado")
        print(f"📄 Estructura JSON disponible para integración a BD")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()