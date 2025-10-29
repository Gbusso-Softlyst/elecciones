#!/usr/bin/env python3
"""
Script robusto para extraer candidatos de todos los municipios
Maneja múltiples formatos de PDFs encontrados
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
    """Extrae el nombre del partido de una resolución usando múltiples patrones"""
    
    # Buscar en la sección RESUELVO
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return ""
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Múltiples patrones para diferentes formatos
    party_patterns = [
        # Formato BONPLAND: por la ALIANZA "NUEVA ALIANZA BONPLAND"
        r'por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones',
        
        # Formato otros: por la ALIANZA "CAMBIÁ GOYA"
        r'ALIANZA\s+"([^"]+)"',
        
        # Formato alternativo: por la Alianza "FUERZA MERCEDES"
        r'Alianza\s+"([^"]+)"',
        
        # Formato sin comillas: ALIANZA CAMBIÁ PASO DE LOS LIBRES
        r'ALIANZA\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+para\s+las\s+elecciones',
        r'por\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+para',
        
        # Formato directo en texto: "LIMPIAR CORRIENTES"
        r'presentada\s+por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'presentada\s+por\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+para',
    ]
    
    for pattern in party_patterns:
        match = re.search(pattern, resuelvo_text, re.IGNORECASE)
        if match:
            party = clean_party_name(match.group(1))
            if len(party) > 3:  # Nombre válido
                return party
    
    return ""

def extract_candidates_from_resolution(resolution_text, municipio):
    """Extrae candidatos de una resolución usando múltiples patrones"""
    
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
    
    # Limpiar texto para mejor parsing
    cleaned_text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n+\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', resuelvo_text)
    cleaned_text = re.sub(r'(M\.I\.|D\.N\.I\.)\s*\n+\s*N[°º.]', r'\1 N°', cleaned_text)
    cleaned_text = re.sub(r'(\d{2})\.\s*\n*\s*(\d{3})\.\s*\n*\s*(\d{3})', r'\1.\2.\3', cleaned_text)
    
    # INTENDENTE - Múltiples patrones
    intendente_patterns = [
        # Formato BONPLAND: para la categoría de INTENDENTE a ANTONIO CÉSAR HERRERA M.I. N.º 22.322.916
        r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        
        # Formato directo: para la categoría de INTENDENTE al Sr. GUTNISKY, SAMUEL D.N.I. N.º 17.618.697
        r'categoría\s+de\s+INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        
        # Formato simple: INTENDENTE al Sr. PIÑON, CLAUDIO OSCAR M.I. N.º 34.110.672
        r'INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,\"]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        
        # Formato con DNI: INTENDENTE al Sr. DOMINGUEZ ROLANDO JAVIER, DNI N.º 25.208.758
        r'INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,\"]+?),?\s+(DNI|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
    ]
    
    for pattern in intendente_patterns:
        match = re.search(pattern, cleaned_text, re.IGNORECASE)
        if match:
            nombre = clean_name(match.group(1))
            dni = match.group(3).replace('.', '')
            
            if nombre and dni and len(nombre) > 3:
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
    
    # VICEINTENDENTE - Múltiples patrones
    vice_patterns = [
        r'categoría\s+de\s+VICE?\s*INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        r'categoría\s+de\s+VICE?\s*INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        r'VICE?\s*INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,\"]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
        r'VICE?\s*INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,\"]+?),?\s+(DNI|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
    ]
    
    for pattern in vice_patterns:
        match = re.search(pattern, cleaned_text, re.IGNORECASE)
        if match:
            nombre = clean_name(match.group(1))
            dni = match.group(3).replace('.', '')
            
            if nombre and dni and len(nombre) > 3:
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
    
    # CONCEJALES TITULARES
    titulares_patterns = [
        r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|2°\)|Regístrese|$)',
        r'categoría\s+de\s+CONCEJALES\s+TITULARES\s+a\s+los?\s+S[ra]es?\.:?\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES|2°\)|Regístrese|$)',
    ]
    
    for titular_pattern in titulares_patterns:
        match = re.search(titular_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
        if match:
            titulares_text = match.group(1)
            
            # Patrones para concejales individuales
            concejal_patterns = [
                # Formato con orden: 1) NOMBRE M.I. N° DNI
                r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
                # Formato con orden y DNI: 1) NOMBRE, DNI N.º DNI
                r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?),?\s+(DNI|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
            ]
            
            for concejal_pattern in concejal_patterns:
                concejal_matches = re.findall(concejal_pattern, titulares_text, re.IGNORECASE)
                
                for match_data in concejal_matches:
                    if len(match_data) == 4:
                        orden, nombre_raw, _, dni = match_data
                    else:
                        continue
                    
                    nombre = clean_name(nombre_raw)
                    dni_clean = dni.replace('.', '')
                    
                    if nombre and dni_clean and len(nombre) > 2:
                        try:
                            candidate = Candidato(
                                nombre_completo=nombre,
                                dni=dni_clean,
                                categoria="CONCEJAL TITULAR",
                                partido=party_name,
                                municipio=municipio,
                                orden=int(orden)
                            )
                            candidates.append(candidate)
                        except:
                            continue
                
                if concejal_matches:
                    break
            
            if match:
                break
    
    # CONCEJALES SUPLENTES
    suplentes_patterns = [
        r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?:2°\)|Regístrese|Firmado|$)',
        r'categoría\s+de\s+CONCEJALES\s+SUPLENTES\s+a\s+los?\s+S[ra]es?\.:?\s+(.*?)(?:2°\)|Regístrese|Firmado|$)',
    ]
    
    for suplente_pattern in suplentes_patterns:
        match = re.search(suplente_pattern, cleaned_text, re.IGNORECASE | re.DOTALL)
        if match:
            suplentes_text = match.group(1)
            
            concejal_patterns = [
                r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})',
                r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s,"]+?),?\s+(DNI|D\.N\.I\.)\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})',
            ]
            
            for concejal_pattern in concejal_patterns:
                concejal_matches = re.findall(concejal_pattern, suplentes_text, re.IGNORECASE)
                
                for match_data in concejal_matches:
                    if len(match_data) == 4:
                        orden, nombre_raw, _, dni = match_data
                    else:
                        continue
                    
                    nombre = clean_name(nombre_raw)
                    dni_clean = dni.replace('.', '')
                    
                    if nombre and dni_clean and len(nombre) > 2:
                        try:
                            candidate = Candidato(
                                nombre_completo=nombre,
                                dni=dni_clean,
                                categoria="CONCEJAL SUPLENTE",
                                partido=party_name,
                                municipio=municipio,
                                orden=int(orden)
                            )
                            candidates.append(candidate)
                        except:
                            continue
                
                if concejal_matches:
                    break
            
            if match:
                break
    
    return candidates

def process_pdf_file(pdf_path):
    """Procesa un archivo PDF completo"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    municipio = municipio.replace('(', '').replace(')', '').strip()
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return []
    
    # Dividir por resoluciones
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]
    
    all_candidates = []
    
    for resolution in resolutions:
        if len(resolution.strip()) < 500:
            continue
        
        candidates = extract_candidates_from_resolution(resolution, municipio)
        all_candidates.extend(candidates)
    
    return all_candidates

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR ROBUSTO - TODOS LOS MUNICIPIOS")
    print("=" * 60)
    print("📋 Elecciones Municipales Corrientes 2025")
    print("🎯 Procesando 74 municipios con patrones múltiples")
    print("")
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return
    
    pdf_files = sorted(list(pdf_folder.glob("*.pdf")))
    
    print(f"📁 {len(pdf_files)} archivos PDF encontrados")
    print(f"🚀 Iniciando procesamiento masivo...")
    print("=" * 60)
    
    all_data = {}
    total_candidates = 0
    successful_municipios = 0
    failed_municipios = []
    
    start_time = time.time()
    
    for i, pdf_file in enumerate(pdf_files, 1):
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        
        print(f"📄 [{i:2d}/74] {municipio}")
        
        try:
            candidates = process_pdf_file(pdf_file)
            
            if candidates:
                all_data[municipio] = [c.to_dict() for c in candidates]
                candidate_count = len(candidates)
                total_candidates += candidate_count
                successful_municipios += 1
                
                # Mostrar información compacta
                partidos = set(c.partido for c in candidates)
                categorias = set(c.categoria for c in candidates)
                print(f"   ✅ {candidate_count} candidatos - {len(partidos)} partidos - {len(categorias)} categorías")
                
            else:
                print(f"   ❌ Sin candidatos")
                failed_municipios.append(municipio)
                
        except Exception as e:
            print(f"   💥 Error: {str(e)[:50]}")
            failed_municipios.append(municipio)
        
        # Progreso cada 10
        if i % 10 == 0:
            elapsed = time.time() - start_time
            remaining = (len(pdf_files) - i) * (elapsed / i)
            print(f"   ⏱️  {remaining/60:.1f} min restantes")
    
    elapsed_total = time.time() - start_time
    
    print(f"\n{'='*60}")
    print(f"🏁 PROCESAMIENTO COMPLETADO")
    print(f"   ⏱️  Tiempo total: {elapsed_total/60:.1f} minutos")
    print(f"   ✅ {successful_municipios} municipios exitosos")
    print(f"   👥 {total_candidates:,} candidatos totales")
    print(f"   ❌ {len(failed_municipios)} municipios fallidos")
    
    if total_candidates > 0:
        # Estadísticas
        all_parties = set()
        categories_count = {}
        
        for candidates in all_data.values():
            for candidate in candidates:
                all_parties.add(candidate['partido'])
                cat = candidate['categoria']
                categories_count[cat] = categories_count.get(cat, 0) + 1
        
        # Crear estructura completa
        comprehensive_data = {
            "metadata": {
                "fecha_extraccion": "2025-01-04",
                "fuente": "PDFs judiciales de oficialización - Todos los municipios",
                "descripcion": "Candidatos extraídos - Elecciones Municipales Corrientes 2025",
                "total_municipios": len(all_data),
                "municipios_procesados": successful_municipios,
                "municipios_fallidos": len(failed_municipios),
                "total_candidatos": total_candidates,
                "total_partidos": len(all_parties),
                "categorias_globales": dict(categories_count),
                "municipios_fallidos": failed_municipios[:10] if len(failed_municipios) > 10 else failed_municipios
            },
            "candidatos_por_municipio": all_data
        }
        
        # Guardar archivos
        print(f"\n💾 Guardando resultados...")
        
        with open("todos_candidatos_final.json", 'w', encoding='utf-8') as f:
            json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
        
        print(f"   ✅ todos_candidatos_final.json")
        
        # Mostrar estadísticas
        print(f"\n📊 ESTADÍSTICAS FINALES:")
        print(f"   👥 Total candidatos: {total_candidates:,}")
        print(f"   🏛️  Municipios exitosos: {successful_municipios}/74")
        print(f"   🎯 Partidos únicos: {len(all_parties)}")
        
        print(f"\n📋 POR CATEGORÍA:")
        for categoria, count in sorted(categories_count.items()):
            print(f"   • {categoria}: {count:,}")
        
        # Top municipios
        print(f"\n🏆 TOP 10 MUNICIPIOS:")
        sorted_municipios = sorted(all_data.items(), key=lambda x: len(x[1]), reverse=True)
        for municipio, candidates in sorted_municipios[:10]:
            partidos = len(set(c['partido'] for c in candidates))
            print(f"   • {municipio}: {len(candidates)} candidatos ({partidos} partidos)")
        
        print(f"\n✅ EXTRACCIÓN MASIVA COMPLETADA")
        print(f"📄 Archivo JSON listo: todos_candidatos_final.json")
        
    else:
        print(f"\n❌ No se extrajeron candidatos de ningún municipio")

if __name__ == "__main__":
    main()