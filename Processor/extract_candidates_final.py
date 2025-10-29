#!/usr/bin/env python3
"""
Script final para extraer candidatos de PDFs con patrones corregidos
"""

import os
import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class Candidato:
    """Estructura de datos para un candidato"""
    nombre_completo: str
    dni: str = ""
    categoria: str = ""  
    partido: str = ""
    municipio: str = ""
    orden: int = 0
    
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
        print(f"❌ Error extrayendo texto: {e}")
        return None

def clean_text_for_parsing(text):
    """Limpia el texto eliminando saltos de línea problemáticos"""
    # Reemplazar saltos de línea dentro de nombres y DNIs
    text = re.sub(r'([A-ZÁÉÍÓÚÑ])\n+([A-ZÁÉÍÓÚÑ])', r'\1 \2', text)
    text = re.sub(r'M\.I\.\s*\n+N[°º]\s*(\d)', r'M.I. N° \1', text)
    text = re.sub(r'M\.I\.\s*\n+N\.º\s*(\d)', r'M.I. N.º \1', text)
    text = re.sub(r'(\d)\n+(\d)', r'\1\2', text)  # Unir números divididos
    
    # Limpiar espacios múltiples
    text = re.sub(r'\s+', ' ', text)
    
    return text

def extract_party_name(text_section):
    """Extrae el nombre del partido de una sección"""
    patterns = [
        r'ALIANZA\s+"([^"]+)"',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_section, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return ""

def extract_candidates_from_resolution(text_section, municipio):
    """Extrae candidatos de una resolución con patrones mejorados"""
    
    candidates = []
    party_name = extract_party_name(text_section)
    
    if not party_name:
        return candidates
    
    print(f"   🎯 Partido: {party_name}")
    
    # Limpiar texto para mejor parsing
    cleaned_text = clean_text_for_parsing(text_section)
    
    # Patrones mejorados que manejan saltos de línea
    patterns = {
        'INTENDENTE': r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N[°º.]*\s*(\d{7,8})',
        'VICEINTENDENTE': r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N[°º.]*\s*(\d{7,8})',
    }
    
    # Extraer INTENDENTE y VICEINTENDENTE
    for categoria, pattern in patterns.items():
        matches = re.finditer(pattern, cleaned_text, re.IGNORECASE)
        for match in matches:
            nombre = match.group(1).strip()
            dni = match.group(2).strip()
            
            # Limpiar nombre
            nombre = re.sub(r'\s+', ' ', nombre)
            
            candidate = Candidato(
                nombre_completo=nombre,
                dni=dni,
                categoria=categoria,
                partido=party_name,
                municipio=municipio,
                orden=0
            )
            candidates.append(candidate)
            print(f"      ✅ {categoria}: {nombre} (DNI: {dni})")
    
    # Extraer CONCEJALES con patrón más flexible
    concejales_patterns = {
        'CONCEJAL TITULAR': r'CONCEJALES\s+TITULARES\s+a:\s*(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|$)',
        'CONCEJAL SUPLENTE': r'CONCEJALES\s+SUPLENTES\s+a:\s*(.*?)(?:\d+°\)|Regístrese|$)'
    }
    
    for categoria, pattern in concejales_patterns.items():
        match = re.search(pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
        
        if match:
            concejales_text = match.group(1)
            
            # Patrón mejorado para encontrar concejales individuales
            # Buscar: número) NOMBRE M.I. N° DNI
            concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º.]*\s*(\d{7,8})'
            concejal_matches = re.finditer(concejal_pattern, concejales_text, re.IGNORECASE)
            
            for concejal_match in concejal_matches:
                orden = concejal_match.group(1)
                nombre = concejal_match.group(2).strip()
                dni = concejal_match.group(3).strip()
                
                # Limpiar nombre (remover comillas y espacios extra)
                nombre = re.sub(r'"[^"]*"', '', nombre)  # Remover apodos entre comillas
                nombre = re.sub(r'\s+', ' ', nombre).strip()
                
                if len(nombre) > 3:  # Solo nombres válidos
                    candidate = Candidato(
                        nombre_completo=nombre,
                        dni=dni,
                        categoria=categoria,
                        partido=party_name,
                        municipio=municipio,
                        orden=int(orden)
                    )
                    candidates.append(candidate)
                    print(f"      ✅ {categoria} {orden}: {nombre} (DNI: {dni})")
    
    return candidates

def process_pdf_file(pdf_path):
    """Procesa un archivo PDF completo"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    print(f"\n📄 {pdf_path.name}")
    print(f"   🏛️  Municipio: {municipio}")
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return []
    
    print(f"   📊 Texto: {len(text):,} caracteres")
    
    # Dividir por resoluciones
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]
    
    print(f"   🗂️  Resoluciones: {len(resolutions)}")
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:
            continue
        
        print(f"   📋 Resolución {i}:")
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    print(f"   🎯 Total: {len(all_candidates)} candidatos")
    return all_candidates

def process_all_pdfs(sample_size=10):
    """Procesa todos los PDFs o una muestra"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada: {pdf_folder}")
        return {}, 0
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    # Procesar muestra o todos
    files_to_process = pdf_files[:sample_size] if sample_size else pdf_files
    
    print(f"📁 PDFs disponibles: {len(pdf_files)}")
    print(f"🧪 Procesando: {len(files_to_process)} archivos")
    
    all_candidates_data = {}
    total_candidates = 0
    
    for pdf_file in files_to_process:
        candidates = process_pdf_file(pdf_file)
        
        if candidates:
            municipio = pdf_file.stem.replace('_candidatos', '')
            all_candidates_data[municipio] = [c.to_dict() for c in candidates]
            total_candidates += len(candidates)
    
    return all_candidates_data, total_candidates

def create_comprehensive_json_structure(data):
    """Crea una estructura JSON comprehensiva"""
    
    if not data:
        return None
    
    # Estructura mejorada con metadatos
    comprehensive_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "total_municipios": len(data),
            "total_candidatos": sum(len(candidates) for candidates in data.values()),
            "descripcion": "Candidatos extraídos de boletines oficiales - Elecciones Corrientes 2025"
        },
        "municipios": {}
    }
    
    for municipio, candidates in data.items():
        # Organizar por partido
        partidos = {}
        for candidate in candidates:
            partido = candidate['partido']
            if partido not in partidos:
                partidos[partido] = {
                    'intendente': [],
                    'viceintendente': [],
                    'concejales_titulares': [],
                    'concejales_suplentes': []
                }
            
            categoria = candidate['categoria'].lower()
            if 'intendente' in categoria and 'vice' not in categoria:
                partidos[partido]['intendente'].append(candidate)
            elif 'viceintendente' in categoria:
                partidos[partido]['viceintendente'].append(candidate)
            elif 'concejal titular' in categoria:
                partidos[partido]['concejales_titulares'].append(candidate)
            elif 'concejal suplente' in categoria:
                partidos[partido]['concejales_suplentes'].append(candidate)
        
        comprehensive_data["municipios"][municipio] = {
            "total_candidatos": len(candidates),
            "total_partidos": len(partidos),
            "partidos": partidos
        }
    
    return comprehensive_data

def analyze_and_save_results(data, total_candidates):
    """Analiza y guarda los resultados"""
    
    if not data or total_candidates == 0:
        print("❌ No hay datos para analizar")
        return
    
    print(f"\n📊 ANÁLISIS DE RESULTADOS")
    print("=" * 40)
    print(f"👥 Total candidatos: {total_candidates}")
    print(f"🏛️  Municipios: {len(data)}")
    
    # Crear estructura comprehensiva
    comprehensive_data = create_comprehensive_json_structure(data)
    
    # Guardar JSON simple
    with open("candidatos_extraidos.json", 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Guardar JSON comprehensivo
    with open("candidatos_completo.json", 'w', encoding='utf-8') as f:
        json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Datos simples: candidatos_extraidos.json")
    print(f"💾 Datos completos: candidatos_completo.json")
    
    # Estadísticas por municipio
    print(f"\n📈 POR MUNICIPIO:")
    for municipio, candidates in sorted(data.items(), key=lambda x: len(x[1]), reverse=True):
        partidos = set(c['partido'] for c in candidates)
        categorias = set(c['categoria'] for c in candidates)
        print(f"   • {municipio}: {len(candidates)} candidatos, {len(partidos)} partidos, {len(categorias)} categorías")
    
    # Top partidos
    party_counts = {}
    for candidates in data.values():
        for candidate in candidates:
            party = candidate['partido']
            party_counts[party] = party_counts.get(party, 0) + 1
    
    print(f"\n🎯 PARTIDOS MÁS FRECUENTES:")
    for party, count in sorted(party_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"   • {party}: {count} candidatos")

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR FINAL DE CANDIDATOS")
    print("=" * 45)
    
    try:
        # Procesar una muestra de 10 PDFs
        data, total_candidates = process_all_pdfs(sample_size=10)
        
        if data and total_candidates > 0:
            analyze_and_save_results(data, total_candidates)
            
            print(f"\n✅ Extracción exitosa!")
            print(f"👥 {total_candidates} candidatos extraídos")
            print(f"🏛️  {len(data)} municipios procesados")
            
        else:
            print(f"\n❌ No se extrajeron candidatos")
            print(f"💡 Verifica que los PDFs tengan el formato esperado")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()