#!/usr/bin/env python3
"""
EXTRACTOR DE ÚLTIMO RECURSO - 10 MUNICIPIOS FINALES
Técnicas extremas para conseguir 100% de cobertura
"""

import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List
import time

@dataclass
class Candidato:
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

def extract_text_from_pdf_extreme(pdf_path):
    """Extracción extrema con múltiples métodos"""
    text = ""
    
    # Método 1: pdfplumber estándar
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Método 1 falló: {e}")
    
    # Método 2: pdfplumber con configuración alternativa
    if not text.strip():
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text(
                        x_tolerance=3,
                        y_tolerance=3,
                        layout=True,
                        x_density=7.25,
                        y_density=13
                    )
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"Método 2 falló: {e}")
    
    return text if text.strip() else None

def extract_names_and_dnis_extreme(text):
    """Extracción extrema de nombres y DNIs usando todos los patrones posibles"""
    
    candidates_raw = []
    
    # Limpiar texto agresivamente
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n+\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', text)
    
    # PATRÓN 1: Búsqueda ultra-libre de DNIs
    dni_pattern = r'(\d{1,2}\.?\d{3}\.?\d{3})'
    dni_matches = re.findall(dni_pattern, text)
    
    for dni in dni_matches:
        # Buscar texto antes del DNI que pueda ser un nombre
        pattern = rf'([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{{5,100}}?)\s*(?:M\.I\.|D\.N\.I\.)\s*N[°º.]*\s*{re.escape(dni)}'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            if name and len(name) > 3:
                candidates_raw.append((name, dni.replace('.', '')))
    
    # PATRÓN 2: Búsqueda por apellidos típicos argentinos
    apellidos_comunes = [
        'MARTINEZ', 'RODRIGUEZ', 'GONZALEZ', 'FERNANDEZ', 'LOPEZ', 'DIAZ', 'PEREZ',
        'GARCIA', 'MORENO', 'ALVAREZ', 'ROMERO', 'RUIZ', 'HERNANDEZ', 'JIMENEZ',
        'SANCHEZ', 'VARGAS', 'CASTRO', 'ORTIZ', 'RUBIO', 'MARQUEZ', 'GUTIERREZ',
        'TORRES', 'DOMINGUEZ', 'GIL', 'VAZQUEZ', 'SERRANO', 'BLANCO', 'SUAREZ',
        'RAMOS', 'VEGA', 'MOLINA', 'MENDEZ', 'DELGADO', 'SILVA', 'MARIN'
    ]
    
    for apellido in apellidos_comunes:
        pattern = rf'({apellido}[A-ZÁÉÍÓÚÑ\s,."()-]{{5,80}}?)\s*(?:M\.I\.|D\.N\.I\.)\s*N[°º.]*\s*(\d{{1,2}}\.?\d{{3}}\.?\d{{3}})'
        matches = re.findall(pattern, text, re.IGNORECASE)
        for name, dni in matches:
            if name.strip() and len(name.strip()) > 3:
                candidates_raw.append((name.strip(), dni.replace('.', '')))
    
    # PATRÓN 3: Búsqueda por patrones de estructura jurídica
    juridic_patterns = [
        r'(\d+)\)?\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{5,80}?)\s*(?:M\.I\.|D\.N\.I\.)\s*N[°º.]*\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        r'([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{5,80}?)\s*,?\s*(?:M\.I\.|D\.N\.I\.)\s*N[°º.]*\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        r'(?:al?\s+)?(?:la?\s+)?S[ra]+\.\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{5,80}?)\s*(?:M\.I\.|D\.N\.I\.)\s*N[°º.]*\s*(\d{1,2}\.?\d{3}\.?\d{3})'
    ]
    
    for pattern in juridic_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match) == 3:  # Con numeración
                _, name, dni = match
            else:  # Sin numeración
                name, dni = match
            
            name = name.strip()
            if name and len(name) > 3:
                candidates_raw.append((name, dni.replace('.', '')))
    
    # PATRÓN 4: Búsqueda ultra-libre - cualquier texto seguido de números
    ultra_pattern = r'([A-ZÁÉÍÓÚÑ]+(?:\s+[A-ZÁÉÍÓÚÑ]+)+).*?(\d{7,8})'
    ultra_matches = re.findall(ultra_pattern, text, re.IGNORECASE)
    
    for name, dni in ultra_matches:
        if len(name) > 5 and len(dni) >= 7:
            # Verificar que el DNI esté en contexto válido
            context_pattern = rf'{re.escape(name)}.*?{re.escape(dni)}'
            context_match = re.search(context_pattern, text, re.IGNORECASE)
            if context_match and ('D.N.I' in context_match.group(0) or 'M.I' in context_match.group(0)):
                candidates_raw.append((name.strip(), dni))
    
    # Eliminar duplicados
    seen = set()
    unique_candidates = []
    for name, dni in candidates_raw:
        if dni not in seen and len(dni) >= 7:
            seen.add(dni)
            # Limpiar nombre
            clean_name = re.sub(r'"[^"]*"', '', name)  # Quitar apodos
            clean_name = re.sub(r'\s+', ' ', clean_name).strip()
            clean_name = re.sub(r'[,;.]+$', '', clean_name)
            if clean_name and len(clean_name) > 3:
                unique_candidates.append((clean_name, dni))
    
    return unique_candidates

def extract_party_extreme(text):
    """Extracción extrema de partidos"""
    
    # Buscar cualquier texto entre comillas que no contenga números
    quoted_patterns = [
        r'"([^"]{10,60})"',
        r'ALIANZA\s*"([^"]+)"',
        r'"([^"]+)"\s*S/',
    ]
    
    for pattern in quoted_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if not re.search(r'\d{6,}', match):  # No contiene DNIs
                clean_party = re.sub(r'\s+', ' ', match).strip()
                if 4 <= len(clean_party) <= 60:
                    return clean_party
    
    # Buscar patrones sin comillas
    unquoted_patterns = [
        r'ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{8,40})\s+para',
        r'por\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{8,40})\s+para',
    ]
    
    for pattern in unquoted_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            clean_party = re.sub(r'\s+', ' ', match).strip()
            if 8 <= len(clean_party) <= 40:
                return clean_party
    
    return "PARTIDO NO IDENTIFICADO"

def determine_category_extreme(name, text_context):
    """Determinación extrema de categorías"""
    
    name_first_word = name.split()[0] if name.split() else ""
    
    if name_first_word:
        # Buscar en un contexto más amplio
        context_pattern = rf'.{{0,1000}}{re.escape(name_first_word)}.{{0,300}}'
        context_match = re.search(context_pattern, text_context, re.IGNORECASE | re.DOTALL)
        
        if context_match:
            context = context_match.group(0)
            
            if re.search(r'INTENDENTE', context, re.IGNORECASE):
                return "INTENDENTE"
            elif re.search(r'VICE.*INTENDENTE', context, re.IGNORECASE):
                return "VICEINTENDENTE"
            elif re.search(r'CONCEJAL.*TITULAR', context, re.IGNORECASE):
                return "CONCEJAL TITULAR"
            elif re.search(r'CONCEJAL.*SUPLENTE', context, re.IGNORECASE):
                return "CONCEJAL SUPLENTE"
            elif re.search(r'CONCEJAL', context, re.IGNORECASE):
                return "CONCEJAL TITULAR"  # Por defecto
    
    return "CANDIDATO"

def process_final_municipality(pdf_path):
    """Procesamiento extremo para municipios finales"""
    
    municipio = pdf_path.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
    
    text = extract_text_from_pdf_extreme(pdf_path)
    if not text:
        return []
    
    # Extraer nombres y DNIs
    candidates_raw = extract_names_and_dnis_extreme(text)
    if not candidates_raw:
        return []
    
    # Extraer partido
    party_name = extract_party_extreme(text)
    
    candidates = []
    for i, (name, dni) in enumerate(candidates_raw):
        categoria = determine_category_extreme(name, text)
        
        candidate = Candidato(
            nombre_completo=name,
            dni=dni,
            categoria=categoria,
            partido=party_name,
            municipio=municipio,
            orden=i + 1
        )
        candidates.append(candidate)
    
    return candidates

def main():
    """Función principal - CONSEGUIR LOS ÚLTIMOS 10 MUNICIPIOS"""
    
    # Los 10 municipios que aún fallan
    failed_municipalities = [
        "CAZADORES CORRENTINOS",
        "CHAVARRIA", 
        "COLONIA PANDO",
        "CRUZ DE LOS MILAGROS",
        "Concepcion",
        "EL SOMBRERO",
        "ESTACION TORRENT",
        "PALMAR GRANDE",
        "RAMADA PASO",
        "San Antonio Apipe Grande"
    ]
    
    print("🚨 EXTRACTOR DE ÚLTIMO RECURSO - 10 MUNICIPIOS FINALES")
    print("=" * 70)
    print("🎯 OBJETIVO: Conseguir 100% de cobertura (74/74)")
    print("⚡ Técnicas extremas activadas")
    print("")
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print("❌ Carpeta no encontrada")
        return
    
    # Buscar PDFs de municipios fallidos
    target_pdfs = []
    for pdf_file in pdf_folder.glob("*.pdf"):
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        if municipio in failed_municipalities:
            target_pdfs.append(pdf_file)
    
    print(f"📁 {len(target_pdfs)} PDFs objetivo encontrados")
    print(f"💪 PROCESANDO CON TÉCNICAS EXTREMAS")
    print("=" * 70)
    
    all_data = {}
    total_candidates = 0
    successful_municipios = 0
    
    for i, pdf_file in enumerate(target_pdfs, 1):
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        
        print(f"📄 [{i:2d}/{len(target_pdfs)}] {municipio:<30}", end=" ")
        
        try:
            candidates = process_final_municipality(pdf_file)
            
            if candidates:
                all_data[municipio] = [c.to_dict() for c in candidates]
                candidate_count = len(candidates)
                total_candidates += candidate_count
                successful_municipios += 1
                
                partidos = set(c.partido for c in candidates)
                print(f"✅ {candidate_count:2d} candidatos ({len(partidos)} partidos)")
                
            else:
                print(f"❌ Sin candidatos")
                
        except Exception as e:
            print(f"💥 Error: {str(e)[:30]}")
    
    print(f"\n{'='*70}")
    print(f"🏁 EXTRACCIÓN DE ÚLTIMO RECURSO COMPLETADA")
    print(f"   ✅ Municipios nuevos exitosos: {successful_municipios}/{len(target_pdfs)}")
    print(f"   👥 Total candidatos nuevos: {total_candidates:,}")
    
    if total_candidates > 0:
        # Crear estructura de datos
        final_data = {
            "metadata": {
                "fecha_extraccion": "2025-01-04",
                "fuente": "PDFs judiciales - Extracción de Último Recurso",
                "descripcion": "ÚLTIMOS 10 MUNICIPIOS - Técnicas extremas",
                "total_municipios_procesados": len(all_data),
                "total_municipios_objetivo": len(target_pdfs),
                "total_candidatos": total_candidates,
                "municipios_exitosos": list(all_data.keys())
            },
            "candidatos_por_municipio": all_data
        }
        
        # Guardar resultado
        output_file = "ULTIMOS_10_MUNICIPIOS_EXTREMO.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 ARCHIVO FINAL GUARDADO:")
        print(f"   📄 {output_file}")
        
        # Mostrar resultados
        print(f"\n🏆 NUEVOS MUNICIPIOS RESCATADOS:")
        for municipio, candidates in all_data.items():
            partidos = len(set(c['partido'] for c in candidates))
            print(f"   • {municipio:<25} {len(candidates):2d} candidatos ({partidos} partidos)")
        
        remaining_failed = len(target_pdfs) - successful_municipios
        if remaining_failed == 0:
            print(f"\n🎉 ¡¡¡ MISIÓN CUMPLIDA !!!")
            print(f"✅ TODOS LOS MUNICIPIOS OBJETIVO RESCATADOS")
            print(f"🏆 PREPARADO PARA FUSIÓN FINAL Y 100% DE COBERTURA")
        else:
            print(f"\n⚠️  {remaining_failed} municipios aún resistentes")
        
        print(f"\n✅ EXTRACCIÓN DE ÚLTIMO RECURSO COMPLETADA")
        
    else:
        print(f"\n❌ Ningún municipio pudo ser rescatado con técnicas extremas")
        print(f"💡 Estos municipios podrían requerir procesamiento manual")

if __name__ == "__main__":
    main()