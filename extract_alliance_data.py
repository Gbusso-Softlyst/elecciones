#!/usr/bin/env python3
"""
Script para extraer información de alianzas de candidatos desde múltiples fuentes
Extrae alianzas desde:
1. Datos ya extraídos (archivos JSON)
2. Archivos de análisis de texto crudo
3. PDFs originales como respaldo

Elecciones Municipales Corrientes 2025
"""

import json
import re
import os
import sqlite3
from pathlib import Path
import pdfplumber
from typing import Dict, List, Set, Optional, Tuple

class AllianceExtractor:
    def __init__(self):
        self.alliance_data = {}
        self.alliance_patterns = self._build_alliance_patterns()
        
    def _build_alliance_patterns(self):
        """Construye patrones regex para identificar alianzas"""
        return [
            # Patrón principal para alianzas en resoluciones
            r'ALIANZA\s+"([^"]+)"',
            r'ALIANZA\s+["""]([^"""]+)["""]',
            r'presentada\s+por\s+la\s+ALIANZA\s+"([^"]+)"',
            r'presentada\s+por\s+la\s+ALIANZA\s+["""]([^"""]+)["""]',
            
            # Patrón para partidos
            r'presentada\s+por\s+el\s+PARTIDO\s+"([^"]+)"',
            r'PARTIDO\s+"([^"]+)"',
            
            # Patrones específicos encontrados en los análisis
            r'"([^"]*(?:SOMOS|VAMOS|JUNTOS|CAMBIA|ENCUENTRO|LIBERTAD|LIMPIAR|TENEMOS)[^"]*)"',
            r'RECONOCIMIENTO\s+DE\s+ALIANZA[^"]*"([^"]+)"',
        ]
    
    def extract_from_existing_json(self) -> Dict[str, List[Dict]]:
        """Extrae alianzas de archivos JSON existentes"""
        json_files = [
            "candidatos_municipios.json",
            "TODOS_candidatos_74_municipios.json", 
            "CANDIDATOS_COMPLETOS_FUSIONADOS.json"
        ]
        
        alliance_data = {}
        
        for file_name in json_files:
            file_path = Path(file_name)
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if 'candidatos_por_municipio' in data:
                        for municipio, candidatos in data['candidatos_por_municipio'].items():
                            if municipio not in alliance_data:
                                alliance_data[municipio] = []
                            
                            for candidato in candidatos:
                                partido = candidato.get('partido', '')
                                alianza = self._extract_alliance_from_party_name(partido)
                                
                                alliance_info = {
                                    'nombre': candidato.get('nombre_completo', ''),
                                    'dni': candidato.get('dni', ''),
                                    'categoria': candidato.get('categoria', ''),
                                    'partido_original': partido,
                                    'alianza_extraida': alianza,
                                    'fuente': file_name
                                }
                                alliance_data[municipio].append(alliance_info)
                                
                except Exception as e:
                    print(f"Error procesando {file_name}: {e}")
        
        return alliance_data
    
    def _extract_alliance_from_party_name(self, party_name: str) -> str:
        """Extrae nombre de alianza desde nombre de partido"""
        if not party_name or party_name == "PARTIDO NO IDENTIFICADO":
            return "NO IDENTIFICADA"
        
        # Limpiar partido muy largo con texto corrupto
        if len(party_name) > 100:
            # Buscar patrones conocidos en texto corrupto
            clean_patterns = [
                r'(TENEMOS FUTURO)',
                r'(VAMOS \w+)',
                r'(JUNTOS POR \w+)',
                r'(CAMBIA \w+)',
                r'(ENCUENTRO POR \w+)',
                r'(LA LIBERTAD AVANZA)',
                r'(LIMPIAR CORRIENTES)',
                r'(SOMOS \w+)'
            ]
            
            for pattern in clean_patterns:
                match = re.search(pattern, party_name, re.IGNORECASE)
                if match:
                    return match.group(1)
            
            # Si no encuentra patrón, tomar solo las primeras palabras
            words = party_name.split()[:3]
            return " ".join(words) if words else "NO IDENTIFICADA"
        
        # Casos especiales conocidos
        alliance_mappings = {
            "VAMOS CORRIENTES": "VAMOS CORRIENTES",
            "LA LIBERTAD AVANZA": "LA LIBERTAD AVANZA", 
            "ENCUENTRO POR CORRIENTES - ECO": "ENCUENTRO POR CORRIENTES",
            "LIMPIAR CORRIENTES": "LIMPIAR CORRIENTES",
        }
        
        # Buscar mapeo directo
        for key, value in alliance_mappings.items():
            if key in party_name.upper():
                return value
        
        # Extraer alianzas con patrones
        if "JUNTOS POR" in party_name:
            return party_name
        elif "VAMOS" in party_name:
            return party_name
        elif "CAMBIA" in party_name or "CAMBIÁ" in party_name:
            return party_name
        elif "SOMOS" in party_name:
            return party_name
        elif "ENCUENTRO" in party_name:
            return "ENCUENTRO POR CORRIENTES"
        elif "LIBERTAD AVANZA" in party_name:
            return "LA LIBERTAD AVANZA"
        elif "LIMPIAR" in party_name:
            return "LIMPIAR CORRIENTES"
        elif "TENEMOS FUTURO" in party_name:
            return "TENEMOS FUTURO"
        else:
            return party_name
    
    def extract_from_analysis_files(self) -> Dict[str, List[str]]:
        """Extrae alianzas de archivos de análisis de texto crudo"""
        analysis_dir = Path("Processor")
        alliance_by_municipio = {}
        
        if not analysis_dir.exists():
            print("Directorio Processor no encontrado")
            return alliance_by_municipio
        
        for file_path in analysis_dir.glob("analysis_*_raw_text.txt"):
            municipio = file_path.stem.replace("analysis_", "").replace("_raw_text", "")
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                alliances = set()
                
                # Aplicar todos los patrones
                for pattern in self.alliance_patterns:
                    matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
                    for match in matches:
                        if match and len(match.strip()) > 3:
                            alliances.add(match.strip())
                
                alliance_by_municipio[municipio] = list(alliances)
                
            except Exception as e:
                print(f"Error procesando archivo de análisis {file_path}: {e}")
        
        return alliance_by_municipio
    
    def extract_from_pdfs(self, pdf_directory: str = "boletin oficial candidatos") -> Dict[str, List[str]]:
        """Extrae alianzas directamente de PDFs originales"""
        pdf_dir = Path(pdf_directory)
        alliance_by_municipio = {}
        
        if not pdf_dir.exists():
            print(f"Directorio PDF {pdf_directory} no encontrado")
            return alliance_by_municipio
        
        pdf_files = list(pdf_dir.glob("*.pdf"))
        print(f"Procesando {len(pdf_files)} archivos PDF para extracción de alianzas...")
        
        for pdf_path in pdf_files:
            municipio = pdf_path.stem.replace("Boletin_", "").replace("_", " ").upper()
            
            try:
                alliances = set()
                
                with pdfplumber.open(pdf_path) as pdf:
                    full_text = ""
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            full_text += page_text + "\n"
                
                # Aplicar patrones para extraer alianzas
                for pattern in self.alliance_patterns:
                    matches = re.findall(pattern, full_text, re.IGNORECASE | re.MULTILINE)
                    for match in matches:
                        if match and len(match.strip()) > 3:
                            clean_match = match.strip().replace('\n', ' ').replace('  ', ' ')
                            alliances.add(clean_match)
                
                alliance_by_municipio[municipio] = list(alliances)
                
            except Exception as e:
                print(f"Error procesando PDF {pdf_path}: {e}")
        
        return alliance_by_municipio
    
    def consolidate_alliance_data(self) -> Dict[str, Dict]:
        """Consolida datos de alianzas desde todas las fuentes"""
        print("=== EXTRAYENDO ALIANZAS DESDE MÚLTIPLES FUENTES ===")
        
        # 1. Extraer desde JSONs existentes
        print("\n1. Extrayendo desde archivos JSON existentes...")
        json_data = self.extract_from_existing_json()
        
        # 2. Extraer desde archivos de análisis
        print("\n2. Extrayendo desde archivos de análisis de texto...")
        analysis_data = self.extract_from_analysis_files()
        
        # 3. Extraer desde PDFs originales
        print("\n3. Extrayendo desde PDFs originales...")
        pdf_data = self.extract_from_pdfs()
        
        # 4. Consolidar toda la información
        print("\n4. Consolidando información de alianzas...")
        consolidated = {}
        
        # Combinar todos los municipios
        all_municipios = set()
        all_municipios.update(json_data.keys())
        all_municipios.update(analysis_data.keys())
        all_municipios.update(pdf_data.keys())
        
        for municipio in all_municipios:
            consolidated[municipio] = {
                'candidatos_con_alianzas': json_data.get(municipio, []),
                'alianzas_desde_analisis': analysis_data.get(municipio, []),
                'alianzas_desde_pdf': pdf_data.get(municipio, []),
                'alianzas_consolidadas': self._consolidate_municipality_alliances(
                    json_data.get(municipio, []),
                    analysis_data.get(municipio, []),
                    pdf_data.get(municipio, [])
                )
            }
        
        return consolidated
    
    def _consolidate_municipality_alliances(self, candidatos: List[Dict], 
                                          analysis_alliances: List[str], 
                                          pdf_alliances: List[str]) -> List[str]:
        """Consolida alianzas para un municipio específico"""
        all_alliances = set()
        
        # Desde candidatos
        for candidato in candidatos:
            alianza = candidato.get('alianza_extraida', '')
            if alianza and alianza != 'NO IDENTIFICADA':
                all_alliances.add(alianza)
        
        # Desde análisis
        for alianza in analysis_alliances:
            if alianza:
                all_alliances.add(alianza)
        
        # Desde PDFs
        for alianza in pdf_alliances:
            if alianza:
                all_alliances.add(alianza)
        
        return list(all_alliances)
    
    def generate_candidate_alliance_mapping(self, consolidated_data: Dict) -> List[Dict]:
        """Genera mapeo final de candidato -> alianza"""
        candidate_mappings = []
        
        for municipio, data in consolidated_data.items():
            candidatos = data.get('candidatos_con_alianzas', [])
            alianzas_disponibles = data.get('alianzas_consolidadas', [])
            
            for candidato in candidatos:
                alianza_final = candidato.get('alianza_extraida', 'NO IDENTIFICADA')
                
                # Si no hay alianza identificada, usar la primera disponible si solo hay una
                if alianza_final == 'NO IDENTIFICADA' and len(alianzas_disponibles) == 1:
                    alianza_final = alianzas_disponibles[0]
                
                mapping = {
                    'municipio': municipio,
                    'nombre_completo': candidato.get('nombre', ''),
                    'dni': candidato.get('dni', ''),
                    'categoria': candidato.get('categoria', ''),
                    'partido_original': candidato.get('partido_original', ''),
                    'alianza_asignada': alianza_final,
                    'alianzas_disponibles_municipio': alianzas_disponibles
                }
                candidate_mappings.append(mapping)
        
        return candidate_mappings
    
    def save_results(self, consolidated_data: Dict, candidate_mappings: List[Dict]):
        """Guarda resultados en archivos JSON"""
        
        # Guardar datos consolidados completos
        with open('alianzas_consolidadas_completo.json', 'w', encoding='utf-8') as f:
            json.dump(consolidated_data, f, ensure_ascii=False, indent=2)
        
        # Guardar mapeo de candidatos
        with open('candidatos_con_alianzas_final.json', 'w', encoding='utf-8') as f:
            json.dump(candidate_mappings, f, ensure_ascii=False, indent=2)
        
        # Estadísticas
        stats = self._generate_statistics(consolidated_data, candidate_mappings)
        with open('estadisticas_alianzas.json', 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        
        print(f"\n=== RESULTADOS GUARDADOS ===")
        print(f"- alianzas_consolidadas_completo.json: Datos completos por municipio")
        print(f"- candidatos_con_alianzas_final.json: Mapeo candidato -> alianza")
        print(f"- estadisticas_alianzas.json: Estadísticas de extracción")
        
        return stats
    
    def _generate_statistics(self, consolidated_data: Dict, candidate_mappings: List[Dict]) -> Dict:
        """Genera estadísticas de la extracción"""
        total_municipios = len(consolidated_data)
        total_candidatos = len(candidate_mappings)
        
        # Contar alianzas identificadas
        alianzas_identificadas = 0
        alianzas_no_identificadas = 0
        
        for mapping in candidate_mappings:
            if mapping['alianza_asignada'] != 'NO IDENTIFICADA':
                alianzas_identificadas += 1
            else:
                alianzas_no_identificadas += 1
        
        # Contar alianzas únicas
        all_alliances = set()
        for municipio_data in consolidated_data.values():
            all_alliances.update(municipio_data.get('alianzas_consolidadas', []))
        
        stats = {
            'resumen_extraccion': {
                'total_municipios_procesados': total_municipios,
                'total_candidatos': total_candidatos,
                'alianzas_identificadas': alianzas_identificadas,
                'alianzas_no_identificadas': alianzas_no_identificadas,
                'porcentaje_exito': round((alianzas_identificadas / total_candidatos) * 100, 2),
                'total_alianzas_unicas': len(all_alliances)
            },
            'alianzas_unicas_encontradas': sorted(list(all_alliances)),
            'municipios_con_datos': list(consolidated_data.keys())
        }
        
        return stats

def main():
    """Función principal de extracción"""
    print("Iniciando extracción de datos de alianzas...")
    
    extractor = AllianceExtractor()
    
    # 1. Consolidar datos desde todas las fuentes
    consolidated_data = extractor.consolidate_alliance_data()
    
    # 2. Generar mapeo final de candidatos
    candidate_mappings = extractor.generate_candidate_alliance_mapping(consolidated_data)
    
    # 3. Guardar resultados
    stats = extractor.save_results(consolidated_data, candidate_mappings)
    
    # 4. Mostrar resumen
    print(f"\n=== RESUMEN FINAL ===")
    print(f"Municipios procesados: {stats['resumen_extraccion']['total_municipios_procesados']}")
    print(f"Total candidatos: {stats['resumen_extraccion']['total_candidatos']}")
    print(f"Alianzas identificadas: {stats['resumen_extraccion']['alianzas_identificadas']}")
    print(f"Alianzas no identificadas: {stats['resumen_extraccion']['alianzas_no_identificadas']}")
    print(f"Porcentaje de éxito: {stats['resumen_extraccion']['porcentaje_exito']}%")
    print(f"Alianzas únicas encontradas: {stats['resumen_extraccion']['total_alianzas_unicas']}")
    
    print(f"\n=== ALIANZAS ENCONTRADAS ===")
    for i, alianza in enumerate(stats['alianzas_unicas_encontradas'][:10], 1):
        print(f"{i:2d}. {alianza}")
    
    if len(stats['alianzas_unicas_encontradas']) > 10:
        print(f"... y {len(stats['alianzas_unicas_encontradas']) - 10} más")
    
    print("\nPróximo paso: Ejecutar el script de actualización de base de datos")
    return stats

if __name__ == "__main__":
    main()