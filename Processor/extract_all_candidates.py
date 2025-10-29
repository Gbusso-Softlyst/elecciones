#!/usr/bin/env python3
"""
Script para extraer candidatos de TODOS los 74 municipios
Procesa todos los PDFs y genera JSON completo
"""

import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict
import time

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
        print(f"    ❌ Error: {e}")
        return None

def clean_name(name):
    """Limpia un nombre eliminando caracteres innecesarios"""
    if not name:
        return ""
    
    # Eliminar apodos entre comillas
    name = re.sub(r'"[^"]*"', '', name)
    # Normalizar espacios y saltos de línea
    name = re.sub(r'\s+', ' ', name)
    # Eliminar comas y puntos finales
    name = re.sub(r'[,;]+$', '', name)
    
    return name.strip()

def clean_party_name(party_name):
    """Limpia el nombre del partido"""
    if not party_name:
        return ""
    
    # Eliminar saltos de línea
    party_name = re.sub(r'\s+', ' ', party_name)
    # Limpiar guiones que aparecen por saltos de línea
    party_name = re.sub(r'-\s+', '', party_name)
    
    return party_name.strip()

def extract_party_from_resolution(resolution_text):
    """Extrae el nombre del partido de una resolución"""
    
    # Buscar en la sección RESUELVO donde está el partido
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return ""
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Patrones para encontrar el partido
    party_patterns = [
        r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"\s+para',
        r'ALIANZA\s+"([^"]+)"'
    ]
    
    for pattern in party_patterns:
        match = re.search(pattern, resuelvo_text, re.IGNORECASE)
        if match:
            return clean_party_name(match.group(1))
    
    return ""

def extract_candidates_from_resolution(resolution_text, municipio):
    """Extrae candidatos de una resolución específica"""
    
    candidates = []
    
    # Buscar la sección RESUELVO
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return candidates
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Extraer nombre del partido
    party_name = extract_party_from_resolution(resolution_text)
    if not party_name:
        return candidates
    
    # Limpiar texto para mejor parsing (unir líneas cortadas)
    cleaned_text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n+\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', resuelvo_text)
    cleaned_text = re.sub(r'M\.I\.\s*\n+\s*N[°º.]', r'M.I. N°', cleaned_text)
    cleaned_text = re.sub(r'(\d{2})\.\s*\n*\s*(\d{3})\.\s*\n*\s*(\d{3})', r'\1.\2.\3', cleaned_text)
    
    # 1. INTENDENTE
    intendente_patterns = [
        r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        r'INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})'
    ]
    
    for pattern in intendente_patterns:
        match = re.search(pattern, cleaned_text, re.IGNORECASE)
        if match:
            nombre = clean_name(match.group(1))
            dni = match.group(2).replace('.', '')
            
            if nombre and dni:
                candidate = Candidato(
                    nombre_completo=nombre,
                    dni=dni,
                    categoria="INTENDENTE",
                    partido=party_name,
                    municipio=municipio,
                    orden=0
                )
                candidates.append(candidate)
            break
    
    # 2. VICEINTENDENTE
    vice_patterns = [
        r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        r'VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})'
    ]
    
    for pattern in vice_patterns:
        match = re.search(pattern, cleaned_text, re.IGNORECASE)
        if match:
            nombre = clean_name(match.group(1))
            dni = match.group(2).replace('.', '')
            
            if nombre and dni:
                candidate = Candidato(
                    nombre_completo=nombre,
                    dni=dni,
                    categoria="VICEINTENDENTE",
                    partido=party_name,
                    municipio=municipio,
                    orden=0
                )
                candidates.append(candidate)
            break
    
    # 3. CONCEJALES TITULARES
    titulares_pattern = r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|2°\)|Regístrese|$)'
    match = re.search(titulares_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
    if match:
        titulares_text = match.group(1)
        # Buscar cada concejal con diferentes formatos de nombre
        concejal_patterns = [
            r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
            r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
        ]
        
        for pattern in concejal_patterns:
            concejal_matches = re.findall(pattern, titulares_text, re.IGNORECASE)
            
            for orden, nombre_raw, dni in concejal_matches:
                nombre = clean_name(nombre_raw)
                dni_clean = dni.replace('.', '')
                
                if nombre and dni_clean and len(nombre) > 2:
                    candidate = Candidato(
                        nombre_completo=nombre,
                        dni=dni_clean,
                        categoria="CONCEJAL TITULAR",
                        partido=party_name,
                        municipio=municipio,
                        orden=int(orden)
                    )
                    candidates.append(candidate)
            
            if concejal_matches:  # Si encontró matches, no probar otros patrones
                break
    
    # 4. CONCEJALES SUPLENTES
    suplentes_pattern = r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|Firmado|$)'
    match = re.search(suplentes_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
    if match:
        suplentes_text = match.group(1)
        concejal_patterns = [
            r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
            r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
        ]
        
        for pattern in concejal_patterns:
            concejal_matches = re.findall(pattern, suplentes_text, re.IGNORECASE)
            
            for orden, nombre_raw, dni in concejal_matches:
                nombre = clean_name(nombre_raw)
                dni_clean = dni.replace('.', '')
                
                if nombre and dni_clean and len(nombre) > 2:
                    candidate = Candidato(
                        nombre_completo=nombre,
                        dni=dni_clean,
                        categoria="CONCEJAL SUPLENTE",
                        partido=party_name,
                        municipio=municipio,
                        orden=int(orden)
                    )
                    candidates.append(candidate)
            
            if concejal_matches:  # Si encontró matches, no probar otros patrones
                break
    
    return candidates

def process_pdf_file(pdf_path):
    """Procesa un archivo PDF completo"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    # Limpiar nombre del municipio
    municipio = municipio.replace('(', '').replace(')', '').strip()
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return []
    
    # Dividir por resoluciones usando marcador EXP
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]  # Remover primera parte vacía
    
    all_candidates = []
    
    for i, resolution in enumerate(resolutions, 1):
        if len(resolution.strip()) < 500:  # Muy corta
            continue
        
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    return all_candidates

def process_all_pdfs():
    """Procesa todos los PDFs de la carpeta"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada: {pdf_folder}")
        return {}
    
    pdf_files = sorted(list(pdf_folder.glob("*.pdf")))
    
    print(f"📁 Encontrados {len(pdf_files)} archivos PDF")
    print(f"🚀 Procesando TODOS los municipios...")
    print("=" * 60)
    
    all_data = {}
    total_candidates = 0
    processed_count = 0
    errors = []
    
    start_time = time.time()
    
    for pdf_file in pdf_files:
        processed_count += 1
        municipio = pdf_file.stem.replace('_candidatos', '')
        municipio = municipio.replace('(', '').replace(')', '').strip()
        
        print(f"\n📄 [{processed_count}/{len(pdf_files)}] {pdf_file.name}")
        print(f"   🏛️  {municipio}")
        
        try:
            candidates = process_pdf_file(pdf_file)
            
            if candidates:
                all_data[municipio] = [c.to_dict() for c in candidates]
                candidate_count = len(candidates)
                total_candidates += candidate_count
                
                # Mostrar partidos encontrados
                partidos = set(c.partido for c in candidates)
                print(f"   ✅ {candidate_count} candidatos de {len(partidos)} partidos")
                
                # Mostrar muestra de partidos
                for partido in sorted(partidos)[:3]:
                    print(f"      • {partido}")
                if len(partidos) > 3:
                    print(f"      ... y {len(partidos) - 3} más")
            else:
                print(f"   ❌ No se extrajeron candidatos")
                errors.append(f"{municipio}: No se extrajeron candidatos")
                
        except Exception as e:
            print(f"   💥 Error: {e}")
            errors.append(f"{municipio}: {str(e)}")
        
        # Mostrar progreso cada 10 archivos
        if processed_count % 10 == 0:
            elapsed = time.time() - start_time
            avg_time = elapsed / processed_count
            remaining = (len(pdf_files) - processed_count) * avg_time
            print(f"\n⏱️  Progreso: {processed_count}/{len(pdf_files)} - {remaining/60:.1f} min restantes")
    
    elapsed = time.time() - start_time
    
    print(f"\n{'='*60}")
    print(f"🏁 PROCESAMIENTO COMPLETADO")
    print(f"   ⏱️  Tiempo total: {elapsed/60:.1f} minutos")
    print(f"   📊 {len(all_data)} municipios con candidatos")
    print(f"   👥 {total_candidates} candidatos totales")
    print(f"   ❌ {len(errors)} errores")
    
    if errors:
        print(f"\n🚨 ERRORES:")
        for error in errors[:10]:  # Mostrar primeros 10
            print(f"   • {error}")
        if len(errors) > 10:
            print(f"   ... y {len(errors) - 10} más")
    
    return all_data, total_candidates

def create_comprehensive_json(data, total_candidates):
    """Crea estructura JSON completa"""
    
    # Estadísticas
    all_parties = set()
    categories_count = {}
    municipio_stats = {}
    
    for municipio, candidates in data.items():
        municipio_parties = set()
        municipio_categories = {}
        
        for candidate in candidates:
            all_parties.add(candidate['partido'])
            cat = candidate['categoria']
            categories_count[cat] = categories_count.get(cat, 0) + 1
            
            municipio_parties.add(candidate['partido'])
            municipio_categories[cat] = municipio_categories.get(cat, 0) + 1
        
        municipio_stats[municipio] = {
            'total_candidatos': len(candidates),
            'total_partidos': len(municipio_parties),
            'categorias': dict(municipio_categories)
        }
    
    # Estructura completa
    comprehensive_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "fuente": "PDFs judiciales de oficialización de candidaturas",
            "descripcion": "Candidatos extraídos de boletines oficiales - Elecciones Municipales Corrientes 2025",
            "total_municipios": len(data),
            "total_candidatos": total_candidates,
            "total_partidos": len(all_parties),
            "categorias_globales": dict(categories_count)
        },
        "estadisticas_por_municipio": municipio_stats,
        "candidatos_por_municipio": data
    }
    
    return comprehensive_data

def main():
    """Función principal"""
    print("🗳️  EXTRACCIÓN MASIVA DE CANDIDATOS")
    print("=" * 50)
    print("📋 Elecciones Municipales Corrientes 2025")
    print("🎯 Procesando TODOS los 74 municipios")
    print("")
    
    try:
        # Procesar todos los PDFs
        data, total_candidates = process_all_pdfs()
        
        if data and total_candidates > 0:
            print(f"\n💾 Guardando resultados...")
            
            # Crear estructura completa
            comprehensive_data = create_comprehensive_json(data, total_candidates)
            
            # Guardar archivos
            # JSON simple (solo candidatos)
            with open("todos_candidatos_simple.json", 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # JSON completo (con estadísticas y metadatos)
            with open("todos_candidatos_completo.json", 'w', encoding='utf-8') as f:
                json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
            
            print(f"   ✅ todos_candidatos_simple.json")
            print(f"   ✅ todos_candidatos_completo.json")
            
            # Mostrar estadísticas finales
            metadata = comprehensive_data['metadata']
            print(f"\n📊 ESTADÍSTICAS FINALES:")
            print(f"   👥 Total candidatos: {metadata['total_candidatos']:,}")
            print(f"   🏛️  Municipios: {metadata['total_municipios']}")
            print(f"   🎯 Partidos únicos: {metadata['total_partidos']}")
            
            print(f"\n📋 POR CATEGORÍA:")
            for categoria, count in metadata['categorias_globales'].items():
                print(f"   • {categoria}: {count:,}")
            
            # Top municipios
            print(f"\n🏆 TOP MUNICIPIOS (por cantidad de candidatos):")
            sorted_municipios = sorted(data.items(), key=lambda x: len(x[1]), reverse=True)
            for municipio, candidates in sorted_municipios[:10]:
                partidos = len(set(c['partido'] for c in candidates))
                print(f"   • {municipio}: {len(candidates)} candidatos ({partidos} partidos)")
            
            print(f"\n✅ EXTRACCIÓN MASIVA COMPLETADA")
            print(f"📄 Todos los candidatos guardados en JSON")
            
        else:
            print(f"\n❌ No se extrajeron candidatos")
    
    except Exception as e:
        print(f"❌ Error general: {e}")

if __name__ == "__main__":
    main()