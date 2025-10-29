#!/usr/bin/env python3
"""
Script final mejorado para extraer candidatos de resoluciones judiciales
Basado en análisis del texto real de BONPLAND
"""

import os
import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional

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
    """Limpia el texto para mejor parsing"""
    # Eliminar saltos de línea problemáticos pero conservar estructura
    text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n+\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', text)
    text = re.sub(r'M\.I\.\s*\n+\s*N[°º]', r'M.I. N°', text)
    text = re.sub(r'M\.I\.\s*\n+\s*N\.º', r'M.I. N.º', text)
    # Mantener números de DNI juntos
    text = re.sub(r'(\d{2})\.\s*\n+\s*(\d{3})\.\s*\n+\s*(\d{3})', r'\1.\2.\3', text)
    return text

def extract_party_name(text_section):
    """Extrae el nombre del partido de una resolución"""
    
    # Patrones específicos para encontrar nombres de partidos
    patterns = [
        r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"\s+para',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
        r'ALIANZA\s+"([^"]+)"'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_section, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return ""

def extract_candidates_from_section(text_section, municipio):
    """Extrae candidatos de una sección de resolución específica"""
    
    candidates = []
    party_name = extract_party_name(text_section)
    
    if not party_name:
        return candidates
    
    print(f"   🎯 Partido: {party_name}")
    
    # Limpiar texto
    cleaned_text = clean_text_for_parsing(text_section)
    
    # Patrones basados en el texto real analizado
    # Formato: "para la categoría de INTENDENTE a ANTONIO CÉSAR HERRERA M.I. N.º 22.322.916"
    
    intendente_pattern = r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]*\s*(\d{2}\.\d{3}\.\d{3})'
    viceintendente_pattern = r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]*\s*(\d{2}\.\d{3}\.\d{3})'
    
    # Buscar INTENDENTE
    match = re.search(intendente_pattern, cleaned_text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip().rstrip(',;')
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
        print(f"      ✅ INTENDENTE: {nombre} (DNI: {dni})")
    
    # Buscar VICEINTENDENTE
    match = re.search(viceintendente_pattern, cleaned_text, re.IGNORECASE)
    if match:
        nombre = match.group(1).strip().rstrip(',;')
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
        print(f"      ✅ VICEINTENDENTE: {nombre} (DNI: {dni})")
    
    # Buscar CONCEJALES TITULARES
    # Formato: "1) DAN EMMANUEL VERA M.I. N° 33.845.302; 2) SILVIA BEATRIZ RIVELLI"
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|$)'
    match = re.search(titulares_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
    
    if match:
        titulares_text = match.group(1)
        # Buscar cada candidato: número) NOMBRE M.I. N° DNI
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, titulares_text, re.IGNORECASE)
        
        for orden, nombre, dni in concejal_matches:
            # Limpiar nombre (eliminar apodos entre comillas)
            nombre = re.sub(r'"[^"]*"', '', nombre)
            nombre = nombre.strip().rstrip(',;')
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
            print(f"      ✅ CONCEJAL TITULAR {orden}: {nombre} (DNI: {dni_clean})")
    
    # Buscar CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|$)'
    match = re.search(suplentes_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
    
    if match:
        suplentes_text = match.group(1)
        concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})'
        concejal_matches = re.findall(concejal_pattern, suplentes_text, re.IGNORECASE)
        
        for orden, nombre, dni in concejal_matches:
            nombre = re.sub(r'"[^"]*"', '', nombre)
            nombre = nombre.strip().rstrip(',;')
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
            print(f"      ✅ CONCEJAL SUPLENTE {orden}: {nombre} (DNI: {dni_clean})")
    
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
    
    # Dividir por resoluciones usando el patrón EXP
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]  # Remover primera parte vacía
    
    print(f"   🗂️  Resoluciones: {len(resolutions)}")
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:
            continue
        
        print(f"   📋 Resolución {i}:")
        candidates = extract_candidates_from_section(resolution, municipio)
        all_candidates.extend(candidates)
    
    print(f"   🎯 Total: {len(all_candidates)} candidatos")
    return all_candidates

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR FINAL V2 DE CANDIDATOS")
    print("=" * 45)
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    # Procesar solo BONPLAND primero para probar
    bonpland_file = None
    for pdf_file in pdf_files:
        if "BONPLAND" in pdf_file.name:
            bonpland_file = pdf_file
            break
    
    if not bonpland_file:
        print("❌ No se encontró el archivo de BONPLAND")
        return
    
    print(f"🧪 Probando con: {bonpland_file.name}")
    
    candidates = process_pdf_file(bonpland_file)
    
    if candidates:
        # Organizar datos por municipio
        data = {"BONPLAND": [c.to_dict() for c in candidates]}
        
        # Guardar resultados
        with open("candidatos_test.json", 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"\n📊 RESULTADO:")
        print(f"👥 Candidatos extraídos: {len(candidates)}")
        print(f"💾 Guardado en: candidatos_test.json")
        
        # Mostrar muestra
        print(f"\n📋 CANDIDATOS ENCONTRADOS:")
        for candidate in candidates:
            print(f"   • {candidate.categoria}: {candidate.nombre_completo} ({candidate.partido})")
    else:
        print(f"\n❌ No se extrajeron candidatos")

if __name__ == "__main__":
    main()