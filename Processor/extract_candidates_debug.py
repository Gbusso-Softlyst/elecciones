#!/usr/bin/env python3
"""
Script de depuración para extraer candidatos usando patrones específicos del texto real
"""

import json
import pdfplumber
import re
from pathlib import Path

def debug_with_sample_text():
    """Debug usando el texto de muestra conocido"""
    
    # Texto de ejemplo directo del archivo
    sample_text = """
    por la ALIANZA "NUEVA ALIANZA BONPLAND" para las elecciones del
    31/08/2025 para la categoría de INTENDENTE a ANTONIO CÉSAR
    HERRERA M.I. N.º 22.322.916; para la categoría de VICEINTENDENTE a
    LAUTARO GABRIEL HERRERA AVALOS M.I. N.º 39.194.568; para la categoría
    de CONCEJALES TITULARES a: 1) DAN EMMANUEL VERA M.I. N°
    33.845.302; 2) SILVIA BEATRIZ RIVELLI "COTITO" M.I. N.º 34.468.211; para la
    categoría de CONCEJALES SUPLENTES a: 1) GUILLERMO ADRIÁN
    RODRÍGUEZ M.I. N.º 33.723.680; 2) ANDREA VERÓNICA GRACES M.I. N.º
    37.050.426.
    """
    
    print("🧪 DEPURACIÓN CON TEXTO CONOCIDO")
    print("=" * 40)
    
    candidates = []
    
    # 1. Extraer partido
    party_match = re.search(r'ALIANZA\s+"([^"]+)"', sample_text)
    if party_match:
        party = party_match.group(1)
        print(f"🎯 Partido: {party}")
    else:
        party = "DESCONOCIDO"
        print("❌ No se encontró partido")
    
    # 2. Extraer INTENDENTE
    intendente_pattern = r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})'
    match = re.search(intendente_pattern, sample_text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip()
        dni = match.group(2).replace('.', '')
        candidates.append({
            "nombre_completo": nombre,
            "dni": dni,
            "categoria": "INTENDENTE",
            "partido": party,
            "municipio": "BONPLAND",
            "orden": 0
        })
        print(f"✅ INTENDENTE: {nombre} (DNI: {dni})")
    
    # 3. Extraer VICEINTENDENTE
    vice_pattern = r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})'
    match = re.search(vice_pattern, sample_text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip()
        dni = match.group(2).replace('.', '')
        candidates.append({
            "nombre_completo": nombre,
            "dni": dni,
            "categoria": "VICEINTENDENTE", 
            "partido": party,
            "municipio": "BONPLAND",
            "orden": 0
        })
        print(f"✅ VICEINTENDENTE: {nombre} (DNI: {dni})")
    
    # 4. Extraer CONCEJALES TITULARES
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES)'
    match = re.search(titulares_pattern, sample_text, re.IGNORECASE | re.DOTALL)
    if match:
        titulares_text = match.group(1)
        print(f"📝 Texto titulares: {titulares_text[:100]}...")
        
        # Buscar cada concejal: número) NOMBRE M.I. N° DNI
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, titulares_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            # Limpiar nombre (quitar apodos entre comillas)
            nombre = re.sub(r'"[^"]*"', '', nombre_raw).strip()
            dni_clean = dni.replace('.', '')
            
            candidates.append({
                "nombre_completo": nombre,
                "dni": dni_clean,
                "categoria": "CONCEJAL TITULAR",
                "partido": party,
                "municipio": "BONPLAND",
                "orden": int(orden)
            })
            print(f"✅ CONCEJAL TITULAR {orden}: {nombre} (DNI: {dni_clean})")
    
    # 5. Extraer CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:\.|$)'
    match = re.search(suplentes_pattern, sample_text, re.IGNORECASE | re.DOTALL)
    if match:
        suplentes_text = match.group(1)
        print(f"📝 Texto suplentes: {suplentes_text[:100]}...")
        
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, suplentes_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            nombre = re.sub(r'"[^"]*"', '', nombre_raw).strip()
            dni_clean = dni.replace('.', '')
            
            candidates.append({
                "nombre_completo": nombre,
                "dni": dni_clean,
                "categoria": "CONCEJAL SUPLENTE",
                "partido": party,
                "municipio": "BONPLAND",
                "orden": int(orden)
            })
            print(f"✅ CONCEJAL SUPLENTE {orden}: {nombre} (DNI: {dni_clean})")
    
    return candidates

def extract_from_real_pdf():
    """Extraer usando el PDF real con patrones validados"""
    
    pdf_path = Path("boletin oficial candidatos/BONPLAND_candidatos.pdf")
    if not pdf_path.exists():
        print("❌ No se encontró el PDF de BONPLAND")
        return []
    
    print("\n📄 EXTRAYENDO DEL PDF REAL")
    print("=" * 30)
    
    # Extraer texto del PDF
    with pdfplumber.open(pdf_path) as pdf:
        full_text = ""
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
    
    print(f"📊 Texto extraído: {len(full_text):,} caracteres")
    
    # Dividir por resoluciones
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', full_text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]
    
    print(f"🗂️  Resoluciones: {len(resolutions)}")
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:
            continue
        
        print(f"\n📋 Resolución {i}:")
        
        # Buscar partido
        party_match = re.search(r'ALIANZA\s+"([^"]+)"', resolution, re.IGNORECASE)
        if not party_match:
            print("   ❌ No se encontró partido")
            continue
        
        party = party_match.group(1)
        print(f"   🎯 Partido: {party}")
        
        # Buscar sección RESUELVO con candidatos
        resuelvo_match = re.search(r'RESUELVO:.*?para\s+las\s+elecciones\s+del.*?(\d{2}\.\d{3}\.\d{3})', resolution, re.IGNORECASE | re.DOTALL)
        if not resuelvo_match:
            print("   ❌ No se encontró sección RESUELVO")
            continue
        
        candidates_text = resuelvo_match.group(0)
        print(f"   📝 Texto candidatos: {len(candidates_text)} caracteres")
        
        # Aplicar patrones validados
        resolution_candidates = extract_candidates_from_text(candidates_text, party, "BONPLAND")
        all_candidates.extend(resolution_candidates)
    
    return all_candidates

def extract_candidates_from_text(text, party, municipio):
    """Extrae candidatos de un texto específico"""
    
    candidates = []
    
    # INTENDENTE
    intendente_pattern = r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})'
    match = re.search(intendente_pattern, text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip()
        dni = match.group(2).replace('.', '')
        candidates.append({
            "nombre_completo": nombre,
            "dni": dni,
            "categoria": "INTENDENTE",
            "partido": party,
            "municipio": municipio,
            "orden": 0
        })
        print(f"      ✅ INTENDENTE: {nombre}")
    
    # VICEINTENDENTE
    vice_pattern = r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})'
    match = re.search(vice_pattern, text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip()
        dni = match.group(2).replace('.', '')
        candidates.append({
            "nombre_completo": nombre,
            "dni": dni,
            "categoria": "VICEINTENDENTE",
            "partido": party,
            "municipio": municipio,
            "orden": 0
        })
        print(f"      ✅ VICEINTENDENTE: {nombre}")
    
    # CONCEJALES TITULARES
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|$)'
    match = re.search(titulares_pattern, text, re.IGNORECASE | re.DOTALL)
    if match:
        titulares_text = match.group(1)
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, titulares_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            nombre = re.sub(r'"[^"]*"', '', nombre_raw).strip()
            dni_clean = dni.replace('.', '')
            
            candidates.append({
                "nombre_completo": nombre,
                "dni": dni_clean,
                "categoria": "CONCEJAL TITULAR",
                "partido": party,
                "municipio": municipio,
                "orden": int(orden)
            })
            print(f"      ✅ CONCEJAL TITULAR {orden}: {nombre}")
    
    # CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|$)'
    match = re.search(suplentes_pattern, text, re.IGNORECASE | re.DOTALL)
    if match:
        suplentes_text = match.group(1)
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, suplentes_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            nombre = re.sub(r'"[^"]*"', '', nombre_raw).strip()
            dni_clean = dni.replace('.', '')
            
            candidates.append({
                "nombre_completo": nombre,
                "dni": dni_clean,
                "categoria": "CONCEJAL SUPLENTE",
                "partido": party,
                "municipio": municipio,
                "orden": int(orden)
            })
            print(f"      ✅ CONCEJAL SUPLENTE {orden}: {nombre}")
    
    return candidates

def main():
    """Función principal"""
    print("🐛 DEPURADOR DE EXTRACCIÓN DE CANDIDATOS")
    print("=" * 50)
    
    # 1. Probar con texto conocido
    sample_candidates = debug_with_sample_text()
    
    # 2. Probar con PDF real
    pdf_candidates = extract_from_real_pdf()
    
    # Combinar y guardar resultados
    all_candidates = sample_candidates + pdf_candidates
    
    if all_candidates:
        # Organizar por municipio
        data = {"BONPLAND": all_candidates}
        
        # Guardar
        with open("candidatos_debug.json", 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"\n📊 RESULTADOS FINALES:")
        print(f"👥 Total candidatos: {len(all_candidates)}")
        print(f"💾 Guardado en: candidatos_debug.json")
        
        # Resumen por categoría
        categorias = {}
        for candidate in all_candidates:
            cat = candidate["categoria"]
            categorias[cat] = categorias.get(cat, 0) + 1
        
        print(f"\n📈 POR CATEGORÍA:")
        for cat, count in categorias.items():
            print(f"   • {cat}: {count}")
    else:
        print(f"\n❌ No se extrajeron candidatos")

if __name__ == "__main__":
    main()