#!/usr/bin/env python3
"""
EXTRACTOR ULTRA-AGRESIVO PARA 100% DE COBERTURA
Diseñado para conseguir TODOS los 74 municipios
"""

import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Set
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

def extract_text_from_pdf(pdf_path):
    """Extrae texto completo del PDF con máxima robustez"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
            return full_text
    except Exception as e:
        print(f"Error extrayendo PDF {pdf_path}: {e}")
        return None

def clean_name_ultra(name):
    """Limpieza ultra-agresiva de nombres"""
    if not name:
        return ""
    
    # Eliminar prefijos de categoría que se colaron
    name = re.sub(r'^.*categoría\s+de\s+\w+\s+a\s+(la?\s+)?S[ra]+\.\s*', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^.*categoría\s+de\s+\w+\s+a\s+', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^para\s+la\s+categoría.*?a\s+(la?\s+)?S[ra]+\.\s*', '', name, flags=re.IGNORECASE)
    
    # Eliminar artículos de género
    name = re.sub(r'^(al?\s+)?(la?\s+)?S[ra]+\.\s*', '', name, flags=re.IGNORECASE)
    
    # Eliminar apodos entre comillas
    name = re.sub(r'"[^"]*"', '', name)
    
    # Normalizar espacios y saltos de línea
    name = re.sub(r'\s+', ' ', name)
    
    # Eliminar comas y puntos finales
    name = re.sub(r'[,;.]+$', '', name)
    
    # Limpiar caracteres extraños
    name = re.sub(r'[^\w\s,áéíóúñÁÉÍÓÚÑ]', ' ', name)
    
    return name.strip()

def extract_party_ultra_aggressive(resolution_text):
    """Extracción ultra-agresiva de partidos"""
    
    # Buscar en la sección RESUELVO
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|DÉSE|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return ""
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Patrones ultra-agresivos para partidos
    party_patterns = [
        # Con comillas
        r'ALIANZA\s+"([^"]+)"',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
        r'por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'presentada\s+por\s+la\s+ALIANZA\s+"([^"]+)"',
        r'ALIANZA\s+"([^"]+)"\s+para',
        
        # Sin comillas - más agresivos
        r'ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{5,60})(?=\s+para|\s+S/)',
        r'por\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{5,60})(?=\s+para|\s+S/)',
        r'presentada\s+por\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{5,60})(?=\s+para|\s+S/)',
        
        # Patrones de backup
        r'reconocimiento\s+de\s+la\s+ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{5,60})(?=\s|$)',
        r'ALIANZA\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-]{5,60})\s+para\s+las\s+elecciones',
    ]
    
    for pattern in party_patterns:
        matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
        for match in matches:
            party = clean_name_ultra(match)
            if 4 <= len(party) <= 60 and not re.search(r'\d{6,}', party):
                return party
    
    # Si no encuentra partido, buscar cualquier texto entre comillas
    quoted_text = re.findall(r'"([^"]{10,50})"', resuelvo_text)
    for text in quoted_text:
        if not re.search(r'\d{6,}', text):  # No debe contener DNIs
            return clean_name_ultra(text)
    
    return "PARTIDO NO IDENTIFICADO"

def extract_candidates_ultra_aggressive(resolution_text, municipio):
    """Extracción ultra-agresiva de candidatos - TODOS los patrones posibles"""
    
    candidates = []
    
    # Buscar la sección RESUELVO
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|DÉSE|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return candidates
    
    resuelvo_text = resuelvo_match.group(1)
    
    # Extraer nombre del partido
    party_name = extract_party_ultra_aggressive(resolution_text)
    if not party_name:
        return candidates
    
    # Limpiar texto para mejor parsing
    cleaned_text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n+\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', resuelvo_text)
    cleaned_text = re.sub(r'(M\.I\.|D\.N\.I\.)\s*\n+\s*N[°º.]', r'\1 N°', cleaned_text)
    cleaned_text = re.sub(r'(\d{1,2})\.\s*\n*\s*(\d{3})\.\s*\n*\s*(\d{3})', r'\1.\2.\3', cleaned_text)
    
    # === ESTRATEGIA ULTRA-AGRESIVA: ENCONTRAR TODOS LOS DNIs ===
    
    # Patrones DNI ultra-completos
    dni_patterns = [
        # Formato estándar con nombres antes
        r'([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{3,80}?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        
        # Con artículos de género
        r'(al?\s+S[ra]+\.\s+[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{3,80}?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        r'(la?\s+S[ra]+\.\s+[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{3,80}?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        
        # Nombres después de categoría
        r'categoría\s+de\s+\w+\s+a\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{3,80}?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        
        # Formato con numeración
        r'\d+\)\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{3,80}?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        
        # Formato más libre - capturar cualquier texto antes de DNI
        r'([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s,."()-]{5,100}?)\s+(D\.N\.I\.|M\.I\.)\s+N[°ºo.]\s*(\d{7,8}|\d{1,2}\.\d{3}\.\d{3})',
        
        # Formato ultra-libre para casos extremos
        r'([A-ZÁÉÍÓÚÑ]+(?:\s+[A-ZÁÉÍÓÚÑ]+)*(?:\s*,\s*[A-ZÁÉÍÓÚÑ]+(?:\s+[A-ZÁÉÍÓÚÑ]+)*)?)\s+(D\.N\.I\.|M\.I\.)\s+N[°ºo.]\s*(\d{1,2}\.?\d{3}\.?\d{3})'
    ]
    
    all_candidates_raw = []
    
    for dni_pattern in dni_patterns:
        matches = re.finditer(dni_pattern, cleaned_text, re.IGNORECASE | re.MULTILINE)
        
        for match in matches:
            nombre_raw = match.group(1)
            dni_type = match.group(2) 
            dni_raw = match.group(3)
            
            # Limpiar nombre ultra-agresivo
            nombre = clean_name_ultra(nombre_raw)
            
            # Limpiar DNI
            dni = dni_raw.replace('.', '').replace(' ', '')
            
            # Validar que sea válido
            if len(nombre) > 3 and len(dni) >= 7 and len(dni) <= 8:
                if nombre not in [c[0] for c in all_candidates_raw]:  # Evitar duplicados
                    all_candidates_raw.append((nombre, dni, match.start()))
    
    # === IDENTIFICAR CATEGORÍAS POR CONTEXTO MEJORADO ===
    
    for nombre, dni, position in all_candidates_raw:
        categoria = "CANDIDATO"  # Por defecto
        orden = 0
        
        # Buscar contexto alrededor de la posición del match
        start_context = max(0, position - 500)
        end_context = min(len(cleaned_text), position + 200)
        context = cleaned_text[start_context:end_context]
        
        # Patrones de categoría más agresivos
        nombre_escaped = re.escape(nombre.split()[0]) if nombre.split() else ""
        if nombre_escaped:
            # INTENDENTE
            if re.search(rf'categoría\s+de\s+INTENDENTE.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "INTENDENTE"
            elif re.search(rf'INTENDENTE.*?{nombre_escaped}', context, re.IGNORECASE):
                categoria = "INTENDENTE"
            
            # VICEINTENDENTE
            elif re.search(rf'categoría\s+de\s+VICE\s*INTENDENTE.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "VICEINTENDENTE"
            elif re.search(rf'VICE\s*INTENDENTE.*?{nombre_escaped}', context, re.IGNORECASE):
                categoria = "VICEINTENDENTE"
            
            # CONCEJAL TITULAR
            elif re.search(rf'CONCEJALES?\s+TITULARES?.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "CONCEJAL TITULAR"
            elif re.search(rf'categoría\s+de\s+CONCEJALES?\s+TITULARES?.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "CONCEJAL TITULAR"
            
            # CONCEJAL SUPLENTE
            elif re.search(rf'CONCEJALES?\s+SUPLENTES?.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "CONCEJAL SUPLENTE"
            elif re.search(rf'categoría\s+de\s+CONCEJALES?\s+SUPLENTES?.*?{nombre_escaped}', context, re.IGNORECASE | re.DOTALL):
                categoria = "CONCEJAL SUPLENTE"
            
            # Buscar número de orden si hay numeración
            orden_match = re.search(rf'(\d+)\)\s*.*?{nombre_escaped}', context, re.IGNORECASE)
            if orden_match:
                try:
                    orden = int(orden_match.group(1))
                except:
                    orden = 0
        
        # Crear candidato
        candidate = Candidato(
            nombre_completo=nombre,
            dni=dni,
            categoria=categoria,
            partido=party_name,
            municipio=municipio,
            orden=orden
        )
        candidates.append(candidate)
    
    return candidates

def process_pdf_ultra_aggressive(pdf_path):
    """Procesa un archivo PDF con técnicas ultra-agresivas"""
    
    municipio = pdf_path.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
    
    text = extract_text_from_pdf(pdf_path)
    if not text:
        return []
    
    # Dividir por resoluciones - más agresivo
    resolution_patterns = [
        r'\*EXP\s+-\s+\d+/\d+\*',
        r'EXP\s+-\s+\d+/\d+',
        r'EXPEDIENTE\s+N°?\s*\d+/\d+',
        r'Expte\.\s+N°?\s*\d+/\d+'
    ]
    
    resolutions = [text]  # Empezar con texto completo
    
    for pattern in resolution_patterns:
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        if matches:
            new_resolutions = []
            for i, match in enumerate(matches):
                start = match.end()
                end = matches[i+1].start() if i+1 < len(matches) else len(text)
                resolution_text = text[start:end].strip()
                if len(resolution_text) > 300:  # Solo resoluciones significativas
                    new_resolutions.append(resolution_text)
            
            if new_resolutions:
                resolutions = new_resolutions
                break
    
    all_candidates = []
    
    for resolution in resolutions:
        if len(resolution.strip()) < 300:
            continue
        
        candidates = extract_candidates_ultra_aggressive(resolution, municipio)
        all_candidates.extend(candidates)
    
    # Eliminar duplicados por DNI
    seen_dnis = set()
    unique_candidates = []
    for candidate in all_candidates:
        if candidate.dni not in seen_dnis:
            seen_dnis.add(candidate.dni)
            unique_candidates.append(candidate)
    
    return unique_candidates

def main():
    """Función principal - CONSEGUIR 100% DE COBERTURA"""
    print("🚀 EXTRACTOR ULTRA-AGRESIVO PARA 100% DE COBERTURA")
    print("=" * 70)
    print("🎯 OBJETIVO: Conseguir los 74 municipios completos")
    print("💪 Técnicas ultra-agresivas activadas")
    print("")
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print("❌ Carpeta no encontrada")
        return
    
    pdf_files = sorted(list(pdf_folder.glob("*.pdf")))
    
    print(f"📁 {len(pdf_files)} archivos PDF encontrados")
    print(f"🎯 PROCESANDO TODOS LOS PDFs CON MÁXIMA AGRESIVIDAD")
    print("=" * 70)
    
    all_data = {}
    total_candidates = 0
    successful_municipios = 0
    failed_municipios = []
    
    start_time = time.time()
    
    for i, pdf_file in enumerate(pdf_files, 1):
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        
        print(f"📄 [{i:2d}/74] {municipio:<30}", end=" ")
        
        try:
            candidates = process_pdf_ultra_aggressive(pdf_file)
            
            if candidates:
                all_data[municipio] = [c.to_dict() for c in candidates]
                candidate_count = len(candidates)
                total_candidates += candidate_count
                successful_municipios += 1
                
                partidos = set(c.partido for c in candidates)
                print(f"✅ {candidate_count:2d} candidatos ({len(partidos)} partidos)")
                
            else:
                print(f"❌ Sin candidatos")
                failed_municipios.append(municipio)
                
        except Exception as e:
            print(f"💥 Error: {str(e)[:30]}")
            failed_municipios.append(municipio)
        
        # Progreso cada 20
        if i % 20 == 0:
            elapsed = time.time() - start_time
            remaining = (len(pdf_files) - i) * (elapsed / i)
            print(f"      ⏱️  Progreso: {i}/74 - {remaining/60:.1f} min restantes")
    
    elapsed_total = time.time() - start_time
    success_rate = successful_municipios / len(pdf_files) * 100
    
    print(f"\n{'='*70}")
    print(f"🏁 EXTRACCIÓN ULTRA-AGRESIVA COMPLETADA")
    print(f"   ⏱️  Tiempo total: {elapsed_total/60:.1f} minutos")
    print(f"   ✅ Municipios exitosos: {successful_municipios}/74 ({success_rate:.1f}%)")
    print(f"   👥 Total candidatos: {total_candidates:,}")
    print(f"   ❌ Municipios fallidos: {len(failed_municipios)}")
    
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
                "fuente": "PDFs judiciales - Extracción Ultra-Agresiva",
                "descripcion": "EXTRACCIÓN COMPLETA - Elecciones Corrientes 2025",
                "objetivo": "100% de cobertura - 74 municipios",
                "total_municipios_procesados": len(all_data),
                "total_municipios_disponibles": len(pdf_files),
                "porcentaje_exito": round(success_rate, 1),
                "municipios_fallidos": len(failed_municipios),
                "lista_fallidos": failed_municipios,
                "total_candidatos": total_candidates,
                "total_partidos": len(all_parties),
                "categorias_globales": dict(categories_count)
            },
            "candidatos_por_municipio": all_data
        }
        
        # Guardar archivo final
        output_file = "EXTRACCION_ULTRA_AGRESIVA_100PERCENT.json"
        
        print(f"\n💾 Guardando resultados ultra-agresivos...")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
        
        print(f"   ✅ {output_file}")
        
        # Estadísticas finales
        print(f"\n📊 ESTADÍSTICAS ULTRA-AGRESIVAS:")
        print(f"   👥 Total candidatos: {total_candidates:,}")
        print(f"   🏛️  Municipios exitosos: {successful_municipios}/74")
        print(f"   🎯 Partidos únicos: {len(all_parties)}")
        
        print(f"\n📋 POR CATEGORÍA:")
        for categoria, count in sorted(categories_count.items()):
            print(f"   • {categoria}: {count:,}")
        
        # Top municipios
        print(f"\n🏆 TOP 20 MUNICIPIOS:")
        sorted_municipios = sorted(all_data.items(), key=lambda x: len(x[1]), reverse=True)
        for i, (municipio, candidates) in enumerate(sorted_municipios[:20], 1):
            partidos = len(set(c['partido'] for c in candidates))
            print(f"   {i:2d}. {municipio:<25} {len(candidates):2d} candidatos ({partidos} partidos)")
        
        if failed_municipios:
            print(f"\n🚨 MUNICIPIOS AÚN FALLIDOS ({len(failed_municipios)}):")
            for i, municipio in enumerate(failed_municipios[:20], 1):
                print(f"   {i:2d}. {municipio}")
        
        if success_rate == 100:
            print(f"\n🎉 ¡¡¡ OBJETIVO CUMPLIDO: 100% DE COBERTURA !!!")
            print(f"✅ TODOS LOS 74 MUNICIPIOS PROCESADOS EXITOSAMENTE")
        else:
            print(f"\n⚠️  OBJETIVO PARCIALMENTE CUMPLIDO")
            print(f"📈 Cobertura lograda: {success_rate:.1f}% ({successful_municipios}/74)")
        
        print(f"\n✅ EXTRACCIÓN ULTRA-AGRESIVA COMPLETADA")
        print(f"📄 Archivo principal: {output_file}")
        
    else:
        print(f"\n❌ No se extrajeron candidatos con técnicas ultra-agresivas")

if __name__ == "__main__":
    main()