#!/usr/bin/env python3
"""
Script mejorado para extraer candidatos de resoluciones judiciales en PDF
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
    categoria: str = ""  # INTENDENTE, VICEINTENDENTE, CONCEJAL TITULAR, CONCEJAL SUPLENTE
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
        print(f"❌ Error extrayendo texto de {pdf_path}: {e}")
        return None

def extract_party_name(text_section):
    """Extrae el nombre del partido de una sección de texto"""
    
    # Patrones para encontrar nombres de partidos/alianzas
    patterns = [
        r'ALIANZA\s+"([^"]+)"',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
        r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_section, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    # Buscar nombres de partidos conocidos
    known_parties = [
        'NUEVA ALIANZA BONPLAND',
        'UNIDOS POR BONPLAND',
        'ENCUENTRO POR CORRIENTES',
        'LIMPIAR CORRIENTES',
        'VAMOS CORRIENTES',
        'LA LIBERTAD AVANZA',
        'UNIÓN CÍVICA RADICAL',
        'PARTIDO JUSTICIALISTA'
    ]
    
    for party in known_parties:
        if party.upper() in text_section.upper():
            return party
    
    return ""

def extract_candidates_from_resolution(text_section, municipio):
    """Extrae candidatos de una resolución específica"""
    
    candidates = []
    party_name = extract_party_name(text_section)
    
    if not party_name:
        return candidates
    
    print(f"   🎯 Partido encontrado: {party_name}")
    
    # Patrones para diferentes categorías
    patterns = {
        'INTENDENTE': r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N\.º\s+(\d{7,8})',
        'VICEINTENDENTE': r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[º°]\s+(\d{7,8})',
        'CONCEJAL_TITULAR': r'CONCEJALES\s+TITULARES\s+a:\s*(.*?)(?:para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|$)',
        'CONCEJAL_SUPLENTE': r'CONCEJALES\s+SUPLENTES\s+a:\s*(.*?)(?:\d+°\)|$)'
    }
    
    # Extraer candidatos individuales para INTENDENTE y VICEINTENDENTE
    for categoria, pattern in patterns.items():
        if categoria in ['INTENDENTE', 'VICEINTENDENTE']:
            match = re.search(pattern, text_section, re.IGNORECASE | re.DOTALL)
            if match:
                nombre = match.group(1).strip()
                dni = match.group(2).strip()
                
                # Limpiar nombre
                nombre = re.sub(r'[,\s]+$', '', nombre)
                nombre = ' '.join(nombre.split())
                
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
    
    # Extraer CONCEJALES (múltiples candidatos)
    for categoria in ['CONCEJAL_TITULAR', 'CONCEJAL_SUPLENTE']:
        pattern = patterns[categoria]
        match = re.search(pattern, text_section, re.IGNORECASE | re.DOTALL)
        
        if match:
            concejales_text = match.group(1)
            
            # Buscar patrones de concejales: número) NOMBRE M.I. N° DNI
            concejal_pattern = r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[º°]\s+(\d{7,8})'
            concejal_matches = re.findall(concejal_pattern, concejales_text, re.IGNORECASE)
            
            for orden, nombre, dni in concejal_matches:
                # Limpiar nombre
                nombre = re.sub(r'[",\s]+$', '', nombre)
                nombre = ' '.join(nombre.split())
                
                candidate = Candidato(
                    nombre_completo=nombre,
                    dni=dni,
                    categoria=categoria.replace('_', ' '),
                    partido=party_name,
                    municipio=municipio,
                    orden=int(orden)
                )
                candidates.append(candidate)
                print(f"      ✅ {categoria.replace('_', ' ')} {orden}: {nombre} (DNI: {dni})")
    
    return candidates

def process_pdf_file(pdf_path):
    """Procesa un archivo PDF completo"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    print(f"\n📄 Procesando: {pdf_path.name}")
    print(f"   🏛️  Municipio: {municipio}")
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        print(f"   ❌ No se pudo extraer texto")
        return []
    
    print(f"   📊 Texto extraído: {len(text):,} caracteres")
    
    # Dividir el texto en resoluciones (cada una empieza con "EXP")
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    
    if len(resolutions) > 1:
        resolutions = resolutions[1:]  # Remover la primera parte vacía
    
    print(f"   🗂️  Resoluciones encontradas: {len(resolutions)}")
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:  # Resoluciones muy cortas probablemente no son útiles
            continue
        
        print(f"   📋 Procesando resolución {i}...")
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    print(f"   🎯 Total candidatos extraídos: {len(all_candidates)}")
    return all_candidates

def process_all_pdfs():
    """Procesa todos los PDFs"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ No se encontró la carpeta: {pdf_folder}")
        return {}
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    print(f"📁 Encontrados {len(pdf_files)} archivos PDF")
    print(f"🧪 Procesando muestra de 5 archivos para prueba...")
    
    # Procesar solo una muestra para probar
    sample_files = pdf_files[:5]
    
    all_candidates_data = {}
    total_candidates = 0
    
    for pdf_file in sample_files:
        candidates = process_pdf_file(pdf_file)
        
        if candidates:
            municipio = pdf_file.stem.replace('_candidatos', '')
            all_candidates_data[municipio] = [c.to_dict() for c in candidates]
            total_candidates += len(candidates)
    
    return all_candidates_data, total_candidates

def analyze_results(data, total_candidates):
    """Analiza los resultados extraídos"""
    
    if not data:
        print("❌ No se extrajeron datos")
        return
    
    print(f"\n📊 ANÁLISIS DE RESULTADOS")
    print("=" * 40)
    
    print(f"📈 ESTADÍSTICAS GLOBALES:")
    print(f"   👥 Total candidatos: {total_candidates}")
    print(f"   🏛️  Municipios procesados: {len(data)}")
    
    # Estadísticas por categoría
    all_categories = {}
    all_parties = set()
    
    for municipio, candidates in data.items():
        print(f"\n🏛️  {municipio}:")
        print(f"   👥 Candidatos: {len(candidates)}")
        
        local_parties = set()
        local_categories = {}
        
        for candidate in candidates:
            categoria = candidate['categoria']
            partido = candidate['partido']
            
            local_categories[categoria] = local_categories.get(categoria, 0) + 1
            all_categories[categoria] = all_categories.get(categoria, 0) + 1
            
            if partido:
                local_parties.add(partido)
                all_parties.add(partido)
        
        print(f"   🎯 Partidos: {len(local_parties)}")
        print(f"   📋 Categorías: {dict(local_categories)}")
        
        # Mostrar algunos partidos
        for party in sorted(local_parties)[:3]:
            print(f"      • {party}")
        if len(local_parties) > 3:
            print(f"      ... y {len(local_parties) - 3} más")
    
    print(f"\n📊 RESUMEN POR CATEGORÍA:")
    for categoria, count in sorted(all_categories.items()):
        print(f"   • {categoria}: {count} candidatos")
    
    print(f"\n🎯 PARTIDOS ÚNICOS ENCONTRADOS ({len(all_parties)}):")
    for party in sorted(all_parties)[:10]:
        print(f"   • {party}")
    if len(all_parties) > 10:
        print(f"   ... y {len(all_parties) - 10} más")

def save_results(data):
    """Guarda los resultados en JSON"""
    
    output_file = "candidatos_extraidos.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Datos guardados en: {output_file}")

def propose_database_schema():
    """Propone esquema de base de datos"""
    
    schema = """
-- Tabla de candidatos extraídos de PDFs
CREATE TABLE candidatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_completo VARCHAR(255) NOT NULL,
    dni VARCHAR(20) NOT NULL,
    categoria VARCHAR(50) NOT NULL,  -- INTENDENTE, VICEINTENDENTE, CONCEJAL TITULAR, CONCEJAL SUPLENTE
    partido VARCHAR(255) NOT NULL,
    municipio VARCHAR(255) NOT NULL,
    orden_lista INTEGER DEFAULT 0,
    fecha_extraccion DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(dni, categoria, municipio, partido)
);

CREATE INDEX idx_candidatos_municipio ON candidatos(municipio);
CREATE INDEX idx_candidatos_partido ON candidatos(partido);
CREATE INDEX idx_candidatos_categoria ON candidatos(categoria);
CREATE INDEX idx_candidatos_dni ON candidatos(dni);

-- Vista para análisis por municipio
CREATE VIEW vista_candidatos_por_municipio AS
SELECT 
    municipio,
    COUNT(*) as total_candidatos,
    COUNT(DISTINCT partido) as total_partidos,
    COUNT(CASE WHEN categoria = 'INTENDENTE' THEN 1 END) as intendentes,
    COUNT(CASE WHEN categoria = 'VICEINTENDENTE' THEN 1 END) as viceintendentes,
    COUNT(CASE WHEN categoria = 'CONCEJAL TITULAR' THEN 1 END) as concejales_titulares,
    COUNT(CASE WHEN categoria = 'CONCEJAL SUPLENTE' THEN 1 END) as concejales_suplentes
FROM candidatos
GROUP BY municipio
ORDER BY total_candidatos DESC;
"""
    
    with open('candidatos_schema.sql', 'w', encoding='utf-8') as f:
        f.write(schema)
    
    print(f"📄 Esquema de BD guardado en: candidatos_schema.sql")

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR MEJORADO DE CANDIDATOS")
    print("=" * 45)
    
    try:
        # Procesar PDFs
        data, total_candidates = process_all_pdfs()
        
        if data and total_candidates > 0:
            # Analizar resultados
            analyze_results(data, total_candidates)
            
            # Guardar datos
            save_results(data)
            
            # Proponer esquema
            propose_database_schema()
            
            print(f"\n✅ Extracción completada exitosamente!")
            print(f"👥 Se extrajeron {total_candidates} candidatos")
            print(f"📁 Revisa 'candidatos_extraidos.json'")
            
        else:
            print(f"\n❌ No se pudieron extraer candidatos")
            
    except Exception as e:
        print(f"❌ Error durante la extracción: {e}")

if __name__ == "__main__":
    main()