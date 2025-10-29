#!/usr/bin/env python3
"""
Script para extraer información de candidatos de los PDFs
"""

import os
import json
import PyPDF2
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional
import pandas as pd

@dataclass
class Candidato:
    """Estructura de datos para un candidato"""
    nombre_completo: str
    dni: str = ""
    edad: str = ""
    profesion: str = ""
    domicilio: str = ""
    orden: int = 0
    categoria: str = ""  # Gobernador, Senador, Diputado, Intendente, Concejal
    partido: str = ""
    municipio: str = ""
    
    def to_dict(self):
        return {
            'nombre_completo': self.nombre_completo,
            'dni': self.dni,
            'edad': self.edad,
            'profesion': self.profesion,
            'domicilio': self.domicilio,
            'orden': self.orden,
            'categoria': self.categoria,
            'partido': self.partido,
            'municipio': self.municipio
        }

def install_required_packages():
    """Instala los paquetes necesarios"""
    import subprocess
    import sys
    
    packages = ['PyPDF2', 'pdfplumber']
    
    for package in packages:
        try:
            __import__(package.replace('-', '_').lower())
            print(f"✅ {package} ya está instalado")
        except ImportError:
            print(f"📦 Instalando {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

def get_pdf_files():
    """Obtiene la lista de archivos PDF"""
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ No se encontró la carpeta: {pdf_folder}")
        return []
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    print(f"📁 Encontrados {len(pdf_files)} archivos PDF")
    
    return pdf_files

def extract_text_with_pdfplumber(pdf_path):
    """Extrae texto usando pdfplumber (mejor para tablas y estructura)"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
            return full_text
    except Exception as e:
        print(f"❌ Error con pdfplumber en {pdf_path}: {e}")
        return None

def extract_text_with_pypdf2(pdf_path):
    """Extrae texto usando PyPDF2 como respaldo"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            full_text = ""
            
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
            
            return full_text
    except Exception as e:
        print(f"❌ Error con PyPDF2 en {pdf_path}: {e}")
        return None

def extract_text_from_pdf(pdf_path):
    """Extrae texto de un PDF usando múltiples métodos"""
    
    # Intentar con pdfplumber primero (mejor para estructura)
    text = extract_text_with_pdfplumber(pdf_path)
    
    # Si no funciona, intentar con PyPDF2
    if not text or len(text.strip()) < 100:
        text = extract_text_with_pypdf2(pdf_path)
    
    return text

def parse_candidate_info(text_block):
    """Parsea un bloque de texto para extraer información de candidato"""
    
    candidato = Candidato("")
    
    # Patrones de expresiones regulares para extraer información
    patterns = {
        'nombre': r'(?:TITULAR|SUPLENTE|CANDIDATO)[:\s]*([A-ZÁÉÍÓÚÑ\s]+?)(?:\n|DNI|D\.N\.I\.|\d{8})',
        'dni': r'(?:DNI|D\.N\.I\.)[:\s]*(\d{7,8})',
        'edad': r'(?:EDAD|años)[:\s]*(\d{1,3})',
        'profesion': r'(?:PROFESIÓN|PROF\.|OCUPACIÓN)[:\s]*([^\n]+)',
        'domicilio': r'(?:DOMICILIO|DOM\.|DIRECCIÓN)[:\s]*([^\n]+)'
    }
    
    # Extraer información usando patrones
    for field, pattern in patterns.items():
        match = re.search(pattern, text_block, re.IGNORECASE | re.MULTILINE)
        if match:
            value = match.group(1).strip()
            setattr(candidato, field if field != 'nombre' else 'nombre_completo', value)
    
    return candidato

def identify_party_and_category(text):
    """Identifica el partido y la categoría desde el texto"""
    
    # Patrones para identificar categorías
    categorias_patterns = {
        'GOBERNADOR': r'GOBERNADOR[A]?',
        'SENADOR': r'SENADOR[ES]?',
        'DIPUTADO': r'DIPUTADO[S]?',
        'INTENDENTE': r'INTENDENTE',
        'CONCEJAL': r'CONCEJAL[ES]?|CONCEJO'
    }
    
    # Buscar categorías en el texto
    categorias_encontradas = []
    for categoria, pattern in categorias_patterns.items():
        if re.search(pattern, text, re.IGNORECASE):
            categorias_encontradas.append(categoria)
    
    # Buscar nombre del partido (usualmente aparece al inicio)
    partido_patterns = [
        r'PARTIDO[:\s]+([A-ZÁÉÍÓÚÑ\s]+?)(?:\n|LISTA)',
        r'LISTA[:\s]+([A-ZÁÉÍÓÚÑ\s]+?)(?:\n|PARA)',
        r'^([A-ZÁÉÍÓÚÑ\s]{10,})(?:\n|PARA|LISTA)'
    ]
    
    partido = ""
    for pattern in partido_patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            partido = match.group(1).strip()
            break
    
    return partido, categorias_encontradas

def parse_pdf_content(pdf_path, municipio):
    """Parsea el contenido completo de un PDF"""
    
    print(f"📄 Procesando: {os.path.basename(pdf_path)}")
    
    text = extract_text_from_pdf(pdf_path)
    
    if not text:
        print(f"   ❌ No se pudo extraer texto")
        return []
    
    print(f"   📊 Texto extraído: {len(text)} caracteres")
    
    # Dividir el texto en secciones por partido/lista
    # Buscar patrones que indiquen nuevas secciones
    section_patterns = [
        r'(?:PARTIDO|LISTA|AGRUPACIÓN)[:\s]+[A-ZÁÉÍÓÚÑ\s]+',
        r'^[A-ZÁÉÍÓÚÑ\s]{15,}$',  # Líneas largas que podrían ser nombres de partidos
        r'PARA\s+(?:GOBERNADOR|INTENDENTE|CONCEJAL)'
    ]
    
    # Dividir texto en bloques
    sections = []
    current_section = ""
    
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        
        # Verificar si esta línea inicia una nueva sección
        is_new_section = any(re.search(pattern, line, re.IGNORECASE) for pattern in section_patterns)
        
        if is_new_section and current_section:
            sections.append(current_section)
            current_section = line + "\n"
        else:
            current_section += line + "\n"
    
    # Agregar la última sección
    if current_section:
        sections.append(current_section)
    
    print(f"   🗂️  Encontradas {len(sections)} secciones")
    
    # Procesar cada sección
    all_candidates = []
    
    for i, section in enumerate(sections):
        if len(section.strip()) < 50:  # Secciones muy cortas probablemente no son útiles
            continue
        
        print(f"   📋 Procesando sección {i+1}...")
        
        # Identificar partido y categorías
        partido, categorias = identify_party_and_category(section)
        
        # Buscar candidatos en la sección
        candidate_patterns = [
            r'(?:TITULAR|SUPLENTE)[:\s]*([A-ZÁÉÍÓÚÑ\s]+?)(?:DNI|D\.N\.I\.|\d{7,8})',
            r'(\d+)[º°]\s*[-\.\s]*([A-ZÁÉÍÓÚÑ\s]+?)(?:DNI|D\.N\.I\.|\d{7,8})',
            r'^([A-ZÁÉÍÓÚÑ\s]{10,})(?:DNI|D\.N\.I\.|\d{7,8})'
        ]
        
        candidates_in_section = []
        
        for pattern in candidate_patterns:
            matches = re.finditer(pattern, section, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                candidate_text = match.group(0)
                candidato = parse_candidate_info(candidate_text)
                
                if candidato.nombre_completo:
                    candidato.partido = partido
                    candidato.municipio = municipio
                    
                    # Asignar categoría (si hay múltiples, crear múltiples registros)
                    if categorias:
                        for categoria in categorias:
                            candidate_copy = Candidato(
                                candidato.nombre_completo,
                                candidato.dni,
                                candidato.edad,
                                candidato.profesion,
                                candidato.domicilio,
                                candidato.orden,
                                categoria,
                                candidato.partido,
                                candidato.municipio
                            )
                            candidates_in_section.append(candidate_copy)
                    else:
                        candidato.categoria = "NO_IDENTIFICADA"
                        candidates_in_section.append(candidato)
        
        all_candidates.extend(candidates_in_section)
        print(f"      ✅ {len(candidates_in_section)} candidatos encontrados")
    
    print(f"   🎯 Total candidatos: {len(all_candidates)}")
    return all_candidates

def process_sample_pdfs():
    """Procesa una muestra de PDFs para probar la extracción"""
    
    pdf_files = get_pdf_files()
    
    if not pdf_files:
        return
    
    # Procesar solo los primeros 3 PDFs como muestra
    sample_files = pdf_files[:3]
    
    print(f"🧪 PROCESANDO MUESTRA DE {len(sample_files)} PDFs")
    print("=" * 50)
    
    all_candidates_data = {}
    total_candidates = 0
    
    for pdf_file in sample_files:
        # Extraer nombre del municipio del archivo
        municipio = pdf_file.stem.replace('_candidatos', '')
        
        # Procesar PDF
        candidates = parse_pdf_content(pdf_file, municipio)
        
        if candidates:
            all_candidates_data[municipio] = [c.to_dict() for c in candidates]
            total_candidates += len(candidates)
        
        print()  # Línea en blanco entre archivos
    
    print(f"📊 RESUMEN DE MUESTRA:")
    print(f"   📁 PDFs procesados: {len(sample_files)}")
    print(f"   👥 Total candidatos: {total_candidates}")
    print(f"   📋 Municipios con datos: {len(all_candidates_data)}")
    
    # Guardar JSON de muestra
    output_file = "candidatos_muestra.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_candidates_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Datos guardados en: {output_file}")
    
    # Mostrar estadísticas por municipio
    print(f"\n📈 ESTADÍSTICAS POR MUNICIPIO:")
    for municipio, candidates in all_candidates_data.items():
        categorias = {}
        partidos = set()
        
        for candidate in candidates:
            categoria = candidate['categoria']
            partido = candidate['partido']
            
            categorias[categoria] = categorias.get(categoria, 0) + 1
            if partido:
                partidos.add(partido)
        
        print(f"   🏛️  {municipio}:")
        print(f"      👥 Candidatos: {len(candidates)}")
        print(f"      🎯 Partidos: {len(partidos)}")
        print(f"      📋 Categorías: {list(categorias.keys())}")
    
    return all_candidates_data

def analyze_sample_results(data):
    """Analiza los resultados de la muestra para definir la estructura"""
    
    if not data:
        return
    
    print(f"\n🔍 ANÁLISIS DE ESTRUCTURA DE DATOS")
    print("=" * 45)
    
    all_candidates = []
    all_parties = set()
    all_categories = set()
    all_municipalities = set()
    
    # Recopilar todos los candidatos
    for municipio, candidates in data.items():
        all_municipalities.add(municipio)
        for candidate in candidates:
            all_candidates.append(candidate)
            if candidate['partido']:
                all_parties.add(candidate['partido'])
            if candidate['categoria']:
                all_categories.add(candidate['categoria'])
    
    print(f"📊 ESTADÍSTICAS GLOBALES:")
    print(f"   👥 Total candidatos: {len(all_candidates)}")
    print(f"   🏛️  Municipios: {len(all_municipalities)}")
    print(f"   🎯 Partidos únicos: {len(all_parties)}")
    print(f"   📋 Categorías únicas: {len(all_categories)}")
    
    print(f"\n📋 CATEGORÍAS ENCONTRADAS:")
    for categoria in sorted(all_categories):
        count = sum(1 for c in all_candidates if c['categoria'] == categoria)
        print(f"   • {categoria}: {count} candidatos")
    
    print(f"\n🎯 PARTIDOS MÁS COMUNES:")
    party_counts = {}
    for candidate in all_candidates:
        party = candidate['partido']
        if party:
            party_counts[party] = party_counts.get(party, 0) + 1
    
    for party, count in sorted(party_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"   • {party}: {count} candidatos")
    
    # Proponer estructura de base de datos
    propose_database_schema()

def propose_database_schema():
    """Propone un esquema de base de datos para los candidatos"""
    
    print(f"\n🗄️  ESQUEMA DE BASE DE DATOS PROPUESTO")
    print("=" * 45)
    
    schema = """
    CREATE TABLE candidatos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_completo VARCHAR(255) NOT NULL,
        dni VARCHAR(20),
        edad INTEGER,
        profesion VARCHAR(255),
        domicilio TEXT,
        orden_lista INTEGER,
        categoria VARCHAR(50) NOT NULL,
        partido VARCHAR(255) NOT NULL,
        municipio VARCHAR(255) NOT NULL,
        fecha_extraccion DATETIME DEFAULT CURRENT_TIMESTAMP,
        
        UNIQUE(nombre_completo, dni, categoria, partido, municipio)
    );
    
    CREATE INDEX idx_candidatos_municipio ON candidatos(municipio);
    CREATE INDEX idx_candidatos_partido ON candidatos(partido);
    CREATE INDEX idx_candidatos_categoria ON candidatos(categoria);
    CREATE INDEX idx_candidatos_dni ON candidatos(dni);
    """
    
    print(schema)
    
    # Guardar esquema en archivo
    with open('candidatos_schema.sql', 'w', encoding='utf-8') as f:
        f.write(schema)
    
    print(f"💾 Esquema guardado en: candidatos_schema.sql")

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR DE CANDIDATOS DE PDFs")
    print("=" * 45)
    
    try:
        # Instalar paquetes si es necesario
        install_required_packages()
        
        # Procesar muestra de PDFs
        sample_data = process_sample_pdfs()
        
        if sample_data:
            # Analizar resultados
            analyze_sample_results(sample_data)
            
            print(f"\n✅ Procesamiento de muestra completado")
            print(f"📁 Revisa 'candidatos_muestra.json' para ver la estructura")
            print(f"🗄️  Revisa 'candidatos_schema.sql' para el esquema de BD")
        else:
            print(f"\n❌ No se pudieron procesar los PDFs")
            
    except Exception as e:
        print(f"❌ Error durante el procesamiento: {e}")

if __name__ == "__main__":
    main()