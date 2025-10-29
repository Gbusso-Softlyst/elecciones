#!/usr/bin/env python3
"""
Script definitivo para extraer candidatos - versión funcionando
Basado en análisis correcto de la estructura de resoluciones
"""

import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List

@dataclass
class Candidato:
    """Estructura de datos para un candidato"""
    nombre_completo: str
    dni: str
    categoria: str
    partido: str
    municipio: str
    orden: int
    
    def to_dict(self):
        return {
            'nombre_completo': self.nombre_completo,
            'dni': self.dni,
            'categoria': self.categoria,
            'partido': self.partido,
            'municipio': self.municipio,
            'orden': self.orden
        }

def extract_text_from_pdf(pdf_path):
    """Extrae texto completo del PDF"""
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

def clean_name(name):
    """Limpia un nombre eliminando caracteres innecesarios"""
    # Eliminar apodos entre comillas
    name = re.sub(r'"[^"]*"', '', name)
    # Eliminar comas y puntos finales
    name = re.sub(r'[,;]+$', '', name)
    # Normalizar espacios
    name = re.sub(r'\s+', ' ', name)
    return name.strip()

def extract_candidates_from_resolution(resolution_text, municipio):
    """Extrae candidatos de una resolución"""
    
    candidates = []
    
    # Buscar la sección RESUELVO que contiene los candidatos
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return candidates
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Extraer nombre del partido desde la sección RESUELVO
    # Patrón: por la ALIANZA "NOMBRE DEL PARTIDO" para las elecciones
    party_match = re.search(r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones', resuelvo_text, re.IGNORECASE)
    if not party_match:
        return candidates
    
    party_name = party_match.group(1).strip()
    print(f"   🎯 {party_name}")
    
    # 1. INTENDENTE
    intendente_pattern = r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})'
    match = re.search(intendente_pattern, resuelvo_text, re.IGNORECASE)
    if match:
        nombre = clean_name(match.group(1))
        dni = match.group(2).replace('.', '')
        
        candidate = Candidato(
            nombre_completo=nombre,
            dni=dni,
            categoria="INTENDENTE",
            partido=party_name,
            municipio=municipio,
            orden=0
        )
        candidates.append(candidate)
        print(f"      ✅ INTENDENTE: {nombre}")
    
    # 2. VICEINTENDENTE
    vice_pattern = r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})'
    match = re.search(vice_pattern, resuelvo_text, re.IGNORECASE)
    if match:
        nombre = clean_name(match.group(1))
        dni = match.group(2).replace('.', '')
        
        candidate = Candidato(
            nombre_completo=nombre,
            dni=dni,
            categoria="VICEINTENDENTE", 
            partido=party_name,
            municipio=municipio,
            orden=0
        )
        candidates.append(candidate)
        print(f"      ✅ VICEINTENDENTE: {nombre}")
    
    # 3. CONCEJALES TITULARES
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|2°\)|$)'
    match = re.search(titulares_pattern, resuelvo_text, re.IGNORECASE | re.DOTALL)
    if match:
        titulares_text = match.group(1)
        # Buscar cada concejal: número) APELLIDO, NOMBRE M.I. N° DNI
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, titulares_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            nombre = clean_name(nombre_raw)
            dni_clean = dni.replace('.', '')
            
            candidate = Candidato(
                nombre_completo=nombre,
                dni=dni_clean,
                categoria="CONCEJAL TITULAR",
                partido=party_name,
                municipio=municipio,
                orden=int(orden)
            )
            candidates.append(candidate)
            print(f"      ✅ CONCEJAL TITULAR {orden}: {nombre}")
    
    # 4. CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|$)'
    match = re.search(suplentes_pattern, resuelvo_text, re.IGNORECASE | re.DOTALL)
    if match:
        suplentes_text = match.group(1)
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, suplentes_text, re.IGNORECASE)
        
        for orden, nombre_raw, dni in concejal_matches:
            nombre = clean_name(nombre_raw)
            dni_clean = dni.replace('.', '')
            
            candidate = Candidato(
                nombre_completo=nombre,
                dni=dni_clean,
                categoria="CONCEJAL SUPLENTE",
                partido=party_name,
                municipio=municipio,
                orden=int(orden)
            )
            candidates.append(candidate)
            print(f"      ✅ CONCEJAL SUPLENTE {orden}: {nombre}")
    
    return candidates

def process_pdf_file(pdf_path):
    """Procesa un archivo PDF completo"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    print(f"\n📄 {pdf_path.name}")
    print(f"   🏛️  {municipio}")
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return []
    
    print(f"   📊 {len(text):,} caracteres")
    
    # Dividir por resoluciones usando marcador EXP
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]  # Remover primera parte vacía
    
    print(f"   🗂️  {len(resolutions)} resoluciones")
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:  # Muy corta
            continue
        
        print(f"   📋 Resolución {i}:")
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    print(f"   🎯 Total: {len(all_candidates)} candidatos")
    return all_candidates

def process_multiple_pdfs(sample_size=None):
    """Procesa múltiples PDFs"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return {}
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    if sample_size:
        pdf_files = pdf_files[:sample_size]
        print(f"🧪 Procesando muestra de {sample_size} PDFs:")
    else:
        print(f"📁 Procesando todos los {len(pdf_files)} PDFs:")
    
    all_data = {}
    total_candidates = 0
    
    for pdf_file in pdf_files:
        candidates = process_pdf_file(pdf_file)
        
        if candidates:
            municipio = pdf_file.stem.replace('_candidatos', '')
            all_data[municipio] = [c.to_dict() for c in candidates]
            total_candidates += len(candidates)
    
    return all_data, total_candidates

def save_results(data, total_candidates):
    """Guarda los resultados"""
    
    if not data:
        print("❌ No hay datos para guardar")
        return
    
    # Crear metadatos
    all_parties = set()
    categories_count = {}
    
    for candidates in data.values():
        for candidate in candidates:
            all_parties.add(candidate['partido'])
            cat = candidate['categoria']
            categories_count[cat] = categories_count.get(cat, 0) + 1
    
    # Estructura completa con metadatos
    complete_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "total_municipios": len(data),
            "total_candidatos": total_candidates,
            "total_partidos": len(all_parties),
            "categorias": dict(categories_count),
            "descripcion": "Candidatos extraídos de boletines oficiales - Elecciones Municipales Corrientes 2025"
        },
        "candidatos_por_municipio": data
    }
    
    # Guardar archivos
    with open("candidatos_extraidos.json", 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    with open("candidatos_completo.json", 'w', encoding='utf-8') as f:
        json.dump(complete_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n📊 RESULTADOS FINALES:")
    print(f"   👥 Total candidatos: {total_candidates}")
    print(f"   🏛️  Municipios: {len(data)}")
    print(f"   🎯 Partidos únicos: {len(all_parties)}")
    
    print(f"\n📋 POR CATEGORÍA:")
    for cat, count in sorted(categories_count.items()):
        print(f"   • {cat}: {count}")
    
    print(f"\n💾 ARCHIVOS GUARDADOS:")
    print(f"   • candidatos_extraidos.json")
    print(f"   • candidatos_completo.json")

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR FINAL DE CANDIDATOS")
    print("=" * 45)
    print("📋 Elecciones Municipales Corrientes 2025")
    print("")
    
    try:
        # Procesar muestra primero para validar
        print("🚀 Extrayendo candidatos...")
        
        data, total_candidates = process_multiple_pdfs(sample_size=10)  # Cambiar a None para todos
        
        if data and total_candidates > 0:
            save_results(data, total_candidates)
            
            print(f"\n✅ EXTRACCIÓN COMPLETADA")
            print(f"🎯 Se extrajeron {total_candidates} candidatos de {len(data)} municipios")
            
            # Mostrar muestra
            print(f"\n📋 MUESTRA DE CANDIDATOS:")
            count = 0
            for municipio, candidates in data.items():
                if count >= 2:  # Solo mostrar 2 municipios
                    break
                print(f"   🏛️  {municipio} ({len(candidates)} candidatos):")
                for candidate in candidates[:3]:  # Primeros 3 de cada municipio
                    print(f"      • {candidate['categoria']}: {candidate['nombre_completo']} ({candidate['partido']})")
                if len(candidates) > 3:
                    print(f"      ... y {len(candidates) - 3} más")
                count += 1
            
        else:
            print(f"\n❌ No se extrajeron candidatos")
    
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()