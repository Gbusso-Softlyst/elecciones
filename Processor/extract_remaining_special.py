#!/usr/bin/env python3
"""
Extractor especial para los 47 municipios restantes
Usa patrones específicos y técnicas de respaldo
"""

import json
import pdfplumber
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List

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
    """Extrae texto completo del PDF"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
            return full_text
    except:
        return None

def extract_special_patterns(resolution_text, municipio):
    """Extrae candidatos usando patrones especiales y de respaldo"""
    
    candidates = []
    
    # Buscar la sección RESUELVO
    resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution_text, re.IGNORECASE | re.DOTALL)
    if not resuelvo_match:
        return candidates
    
    resuelvo_text = resuelvo_match.group(1)
    
    # === ESTRATEGIA 1: Extracción agresiva de partidos ===
    party_name = ""
    
    # Patrones de partido más permisivos
    party_patterns = [
        r'ALIANZA\s+"([^"]+)"',
        r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
        r'por\s+la\s+ALIANZA\s+"?([A-ZÁÉÍÓÚÑ\s-]+)"?\s+para',
        r'presentada\s+por\s+la\s+ALIANZA\s+"?([A-ZÁÉÍÓÚÑ\s-]+)"?',
        r'ALIANZA\s+([A-ZÁÉÍÓÚÑ\s-]{5,40})\s+para',
    ]
    
    for pattern in party_patterns:
        match = re.search(pattern, resuelvo_text, re.IGNORECASE)
        if match:
            party_candidate = match.group(1).strip()
            # Validar que no sea demasiado largo o corto
            if 4 <= len(party_candidate) <= 50:
                party_name = party_candidate
                break
    
    # Si no encontró partido, intentar extraer del título del expediente
    if not party_name:
        title_match = re.search(r'"([^"]+)"\s+S/\s+RECONOCIMIENTO', resolution_text, re.IGNORECASE)
        if title_match:
            party_name = title_match.group(1).strip()
    
    if not party_name:
        return candidates
    
    # Limpiar texto
    cleaned_text = re.sub(r'([A-ZÁÉÍÓÚÑ])\s*\n\s*([A-ZÁÉÍÓÚÑ])', r'\1 \2', resuelvo_text)
    
    # === ESTRATEGIA 2: Extracción masiva de DNIs y nombres ===
    
    # Encontrar todos los DNIs posibles
    dni_patterns = [
        r'([A-ZÁÉÍÓÚÑ\s,."]+?)\s+(M\.I\.|D\.N\.I\.)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
        r'([A-ZÁÉÍÓÚÑ\s,."]+?)\s+(DNI)\s+N[°º.]+\s*(\d{1,2}\.?\d{3}\.?\d{3})',
    ]
    
    all_candidates_raw = []
    
    for dni_pattern in dni_patterns:
        matches = re.finditer(dni_pattern, cleaned_text, re.IGNORECASE)
        
        for match in matches:
            nombre_raw = match.group(1).strip()
            dni_raw = match.group(3)
            
            # Limpiar nombre
            nombre = re.sub(r'"[^"]*"', '', nombre_raw)  # Quitar apodos
            nombre = re.sub(r'[,;.]+$', '', nombre)      # Quitar puntuación final
            nombre = re.sub(r'\s+', ' ', nombre).strip()  # Normalizar espacios
            
            # Limpiar DNI
            dni = dni_raw.replace('.', '')
            
            if len(nombre) > 5 and len(dni) >= 7:
                all_candidates_raw.append((nombre, dni))
    
    # === ESTRATEGIA 3: Identificar categorías por contexto ===
    
    for nombre, dni in all_candidates_raw:
        categoria = "CANDIDATO"  # Categoría por defecto
        orden = 0
        
        # Buscar contexto antes y después del nombre
        context_pattern = re.escape(nombre.split()[0]) if nombre.split() else ""
        if context_pattern:
            context_match = re.search(f'.{{0,200}}{context_pattern}.{{0,200}}', cleaned_text, re.IGNORECASE)
            if context_match:
                context = context_match.group(0)
                
                # Identificar categoría por contexto
                if re.search(r'INTENDENTE.*?' + context_pattern, context, re.IGNORECASE):
                    categoria = "INTENDENTE"
                elif re.search(r'VICE.*?INTENDENTE.*?' + context_pattern, context, re.IGNORECASE):
                    categoria = "VICEINTENDENTE"
                elif re.search(r'CONCEJAL.*?TITULAR.*?' + context_pattern, context, re.IGNORECASE):
                    categoria = "CONCEJAL TITULAR"
                elif re.search(r'CONCEJAL.*?SUPLENTE.*?' + context_pattern, context, re.IGNORECASE):
                    categoria = "CONCEJAL SUPLENTE"
                
                # Buscar número de orden
                orden_match = re.search(rf'(\d+)\).*?{context_pattern}', context, re.IGNORECASE)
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

def process_remaining_municipalities():
    """Procesa los municipios restantes con técnicas especiales"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    # Lista de municipios ya procesados exitosamente
    processed_municipalities = {
        "CAZADORES CORRENTINOS", "CECILIO ECHAVARRIA", "CHAVARRIA", "COLONIA PANDO",
        "CRUZ DE LOS MILAGROS", "CURUZU CUATIA", "Concepcion", "EL SOMBRERO",
        "FELIPE YOFRE", "GUAVIRAVI", "HERLITZKA", "ITA IBATE", "ITATI", "ITUZAINGO",
        "JUAN PUJOL", "LA CRUZ", "LAVALLE PUERTO LAVALLE", "LOMAS DE VALLEJOS",
        "LORETO", "MERCEDES", "MONTE CASEROS", "PAGO DE LOS DESEOS", "PASO DE LA PATRIA",
        "PASO DE LOS LIBRES", "PERUGORRIA", "RIACHUELO", "VILLA OLIVARI"
    }
    
    all_pdfs = list(pdf_folder.glob("*.pdf"))
    
    # Filtrar municipios no procesados
    remaining_pdfs = []
    for pdf_file in all_pdfs:
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        if municipio not in processed_municipalities:
            remaining_pdfs.append(pdf_file)
    
    print(f"🎯 Procesando {len(remaining_pdfs)} municipios restantes con técnicas especiales")
    print("=" * 70)
    
    new_data = {}
    total_new_candidates = 0
    
    for i, pdf_file in enumerate(remaining_pdfs, 1):
        municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
        
        print(f"📄 [{i:2d}/{len(remaining_pdfs)}] {municipio:<30}", end=" ")
        
        try:
            text = extract_text_from_pdf(pdf_file)
            if not text:
                print("❌ Sin texto")
                continue
            
            # Dividir por resoluciones
            resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
            if len(resolutions) > 1:
                resolutions = resolutions[1:]
            
            all_candidates = []
            
            for resolution in resolutions:
                if len(resolution.strip()) < 500:
                    continue
                
                candidates = extract_special_patterns(resolution, municipio)
                all_candidates.extend(candidates)
            
            if all_candidates:
                new_data[municipio] = [c.to_dict() for c in all_candidates]
                candidate_count = len(all_candidates)
                total_new_candidates += candidate_count
                
                partidos = set(c.partido for c in all_candidates)
                print(f"✅ {candidate_count:2d} candidatos ({len(partidos)} partidos)")
            else:
                print("❌ Sin candidatos")
        
        except Exception as e:
            print(f"💥 Error: {str(e)[:25]}")
    
    print(f"\n📊 NUEVOS RESULTADOS:")
    print(f"   ✅ Municipios nuevos: {len(new_data)}")
    print(f"   👥 Candidatos nuevos: {total_new_candidates}")
    
    return new_data

def main():
    """Función principal"""
    print("🗳️  EXTRACTOR ESPECIAL - MUNICIPIOS RESTANTES")
    print("=" * 60)
    print("🎯 Técnicas agresivas para máxima cobertura")
    print("")
    
    # Procesar municipios restantes
    new_data = process_remaining_municipalities()
    
    if new_data:
        # Guardar nuevos resultados
        with open("candidatos_restantes_especial.json", 'w', encoding='utf-8') as f:
            json.dump(new_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 RESULTADOS GUARDADOS:")
        print(f"   📄 candidatos_restantes_especial.json")
        
        # Mostrar estadísticas
        total_candidates = sum(len(candidates) for candidates in new_data.values())
        all_parties = set()
        categories_count = {}
        
        for candidates in new_data.values():
            for candidate in candidates:
                all_parties.add(candidate['partido'])
                cat = candidate['categoria']
                categories_count[cat] = categories_count.get(cat, 0) + 1
        
        print(f"\n📈 ESTADÍSTICAS NUEVAS:")
        print(f"   👥 Total candidatos: {total_candidates}")
        print(f"   🏛️  Municipios nuevos: {len(new_data)}")
        print(f"   🎯 Partidos nuevos: {len(all_parties)}")
        
        print(f"\n📋 POR CATEGORÍA:")
        for categoria, count in sorted(categories_count.items()):
            print(f"   • {categoria}: {count}")
        
        # Top municipios nuevos
        print(f"\n🏆 NUEVOS MUNICIPIOS:")
        sorted_municipios = sorted(new_data.items(), key=lambda x: len(x[1]), reverse=True)
        for municipio, candidates in sorted_municipios:
            partidos = len(set(c['partido'] for c in candidates))
            print(f"   • {municipio:<25} {len(candidates):2d} candidatos ({partidos} partidos)")
        
        print(f"\n✅ EXTRACCIÓN ESPECIAL COMPLETADA")
        print(f"💡 Combinar con resultados anteriores para cobertura total")
        
    else:
        print(f"\n❌ No se extrajeron candidatos adicionales")
        print(f"💡 Los PDFs restantes requieren análisis manual o técnicas más avanzadas")

if __name__ == "__main__":
    main()