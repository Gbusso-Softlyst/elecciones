#!/usr/bin/env python3
"""
Script completo y definitivo para extraer candidatos de todos los PDFs
Versión final basada en patrones validados
"""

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
    # Eliminar saltos de línea y espacios extra
    name = re.sub(r'\s+', ' ', name)
    # Eliminar puntuación final
    name = name.strip().rstrip(',;')
    return name

def extract_party_from_resolution(resolution_text):
    """Extrae el nombre del partido de una resolución"""
    
    # Patrón principal: ALIANZA "NOMBRE"
    party_patterns = [
        r'ALIANZA\s+"([^"]+)"',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO'
    ]
    
    for pattern in party_patterns:
        match = re.search(pattern, resolution_text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return ""

def extract_candidates_from_resolution(resolution_text, municipio):
    """Extrae todos los candidatos de una resolución específica"""
    
    candidates = []
    
    # 1. Obtener nombre del partido
    party_name = extract_party_from_resolution(resolution_text)
    if not party_name:
        return candidates
    
    print(f"   🎯 {party_name}")
    
    # 2. Buscar la sección RESUELVO que contiene los candidatos
    resuelvo_match = re.search(r'RESUELVO:.*?(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return candidates
    
    candidates_text = resuelvo_match.group(0)
    
    # 3. INTENDENTE
    intendente_pattern = r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[\.º°]+\s*(\d{2}\.\d{3}\.\d{3})'
    match = re.search(intendente_pattern, candidates_text, re.IGNORECASE)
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
    
    # 4. VICEINTENDENTE  
    vice_pattern = r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[\.º°]+\s*(\d{2}\.\d{3}\.\d{3})'
    match = re.search(vice_pattern, candidates_text, re.IGNORECASE)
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
    
    # 5. CONCEJALES TITULARES
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|$)'
    match = re.search(titulares_pattern, candidates_text, re.IGNORECASE | re.DOTALL)
    if match:
        titulares_text = match.group(1)
        # Patrón: número) NOMBRE M.I. N° DNI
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
    
    # 6. CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|Firmado|$)'
    match = re.search(suplentes_pattern, candidates_text, re.IGNORECASE | re.DOTALL)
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
        if len(resolution.strip()) < 500:  # Muy corta para ser útil
            continue
        
        print(f"   📋 Resolución {i}:")
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    print(f"   🎯 Total: {len(all_candidates)} candidatos")
    return all_candidates

def process_all_pdfs(sample_size=None):
    """Procesa todos los PDFs o una muestra"""
    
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

def create_comprehensive_structure(data):
    """Crea estructura completa con metadatos y organización"""
    
    if not data:
        return None
    
    # Estadísticas
    total_candidates = sum(len(candidates) for candidates in data.values())
    all_parties = set()
    categories_count = {}
    
    for candidates in data.values():
        for candidate in candidates:
            all_parties.add(candidate['partido'])
            cat = candidate['categoria']
            categories_count[cat] = categories_count.get(cat, 0) + 1
    
    # Estructura completa
    comprehensive_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "total_municipios": len(data),
            "total_candidatos": total_candidates,
            "total_partidos": len(all_parties),
            "categorias": dict(categories_count),
            "descripcion": "Candidatos extraídos de boletines oficiales - Elecciones Municipales Corrientes 2025"
        },
        "municipios": {}
    }
    
    # Organizar por municipio y partido
    for municipio, candidates in data.items():
        # Agrupar por partido
        partidos = {}
        for candidate in candidates:
            partido = candidate['partido']
            if partido not in partidos:
                partidos[partido] = {
                    'intendente': None,
                    'viceintendente': None,
                    'concejales_titulares': [],
                    'concejales_suplentes': []
                }
            
            categoria = candidate['categoria'].lower()
            if 'intendente' in categoria and 'vice' not in categoria:
                partidos[partido]['intendente'] = candidate
            elif 'viceintendente' in categoria:
                partidos[partido]['viceintendente'] = candidate
            elif 'concejal titular' in categoria:
                partidos[partido]['concejales_titulares'].append(candidate)
            elif 'concejal suplente' in categoria:
                partidos[partido]['concejales_suplentes'].append(candidate)
        
        # Ordenar concejales por orden
        for partido_data in partidos.values():
            partido_data['concejales_titulares'].sort(key=lambda x: x['orden'])
            partido_data['concejales_suplentes'].sort(key=lambda x: x['orden'])
        
        comprehensive_data["municipios"][municipio] = {
            "total_candidatos": len(candidates),
            "total_partidos": len(partidos),
            "partidos": partidos
        }
    
    return comprehensive_data

def analyze_and_save_results(data, total_candidates):
    """Analiza resultados y guarda archivos"""
    
    if not data:
        print("❌ No hay datos para guardar")
        return
    
    print(f"\n📊 ANÁLISIS FINAL")
    print("=" * 30)
    
    # Crear estructura completa
    comprehensive_data = create_comprehensive_structure(data)
    
    # Guardar archivos
    files_saved = []
    
    # JSON simple
    with open("candidatos_extraidos.json", 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    files_saved.append("candidatos_extraidos.json")
    
    # JSON completo
    with open("candidatos_completo.json", 'w', encoding='utf-8') as f:
        json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
    files_saved.append("candidatos_completo.json")
    
    print(f"📈 ESTADÍSTICAS:")
    print(f"   👥 Total candidatos: {total_candidates}")
    print(f"   🏛️  Municipios: {len(data)}")
    print(f"   🎯 Partidos únicos: {comprehensive_data['metadata']['total_partidos']}")
    
    print(f"\n📋 POR CATEGORÍA:")
    for cat, count in comprehensive_data['metadata']['categorias'].items():
        print(f"   • {cat}: {count}")
    
    print(f"\n💾 ARCHIVOS GUARDADOS:")
    for file in files_saved:
        print(f"   • {file}")
    
    # Top municipios por candidatos
    print(f"\n🏆 TOP MUNICIPIOS:")
    sorted_municipios = sorted(data.items(), key=lambda x: len(x[1]), reverse=True)
    for municipio, candidates in sorted_municipios[:10]:
        partidos = len(set(c['partido'] for c in candidates))
        print(f"   • {municipio}: {len(candidates)} candidatos ({partidos} partidos)")

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR COMPLETO DE CANDIDATOS")
    print("=" * 50)
    print("📋 Elecciones Municipales Corrientes 2025")
    print("")
    
    try:
        # Procesar todos los PDFs (o muestra para testing)
        print("🚀 Iniciando extracción...")
        
        # Para testing, usar sample_size=5, para producción usar None
        data, total_candidates = process_all_pdfs(sample_size=5)  # Cambiar a None para todos
        
        if data and total_candidates > 0:
            analyze_and_save_results(data, total_candidates)
            
            print(f"\n✅ EXTRACCIÓN COMPLETADA")
            print(f"🎯 {total_candidates} candidatos de {len(data)} municipios")
            print(f"📄 Revisa los archivos JSON generados")
        else:
            print(f"\n❌ No se extrajeron candidatos")
            print(f"💡 Verifica formato de PDFs")
    
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()