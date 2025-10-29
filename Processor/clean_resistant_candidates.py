#!/usr/bin/env python3
"""
Clean and validate candidates extracted from resistant PDFs
==========================================================

This script cleans up the extracted candidates and provides only the 
high-quality, validated candidates from the 4 resistant municipalities.
"""

import json
import re
from typing import List, Dict, Any

def clean_and_validate_candidates() -> List[Dict[str, Any]]:
    """Clean and validate the extracted candidates"""
    
    # High-quality candidates that we found with proper patterns
    validated_candidates = [
        # San Antonio Apipe Grande - These have actual DNI numbers from the PDFs
        {
            'nombre_completo': 'Toledo, Abdon',
            'dni': '16404623',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'INTENDENTE',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        {
            'nombre_completo': 'Martinez, Nancy Natividad',
            'dni': '33801992',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'VICE INTENDENTE',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        {
            'nombre_completo': 'Mustafa, Jorge Luis',
            'dni': '21365004',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'CONCEJAL',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        {
            'nombre_completo': 'Schlender, Harnilda',
            'dni': '10935053',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'CONCEJAL',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        {
            'nombre_completo': 'Solis, Julio Cesar',
            'dni': '25186599',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'CONCEJAL',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        {
            'nombre_completo': 'Valenzuela, Dorcas Jesica',
            'dni': '32390967',
            'municipio': 'San Antonio Apipe Grande',
            'categoria': 'CONCEJAL',
            'partido': 'UNIDOS POR APIPE',
            'extraction_method': 'manual_pattern_dni_verified'
        },
        
        # ESTACION TORRENT - High confidence names found in the PDF text
        {
            'nombre_completo': 'Coutinho Da Silva, Alicia Itatí',
            'dni': '30094573',  # Found in text: "COUTINHO  DA  SILVA,  ALICIA  ITATÍ  D.N.I.  N°  30.094.573"
            'municipio': 'ESTACION TORRENT',
            'categoria': 'INTENDENTE',
            'partido': 'ENCUENTRO POR CORRIENTES - ECO',
            'extraction_method': 'manual_text_analysis_verified'
        },
        {
            'nombre_completo': 'Beck, Delia Marcela',
            'dni': '',  # DNI pattern not clearly found
            'municipio': 'ESTACION TORRENT',
            'categoria': 'VICE INTENDENTE',
            'partido': 'ENCUENTRO POR CORRIENTES - ECO',
            'extraction_method': 'manual_text_analysis'
        },
        
        # PALMAR GRANDE - Based on text analysis
        {
            'nombre_completo': 'Perez, Sandro Jabier',
            'dni': '24747428',  # Found: "Perez,  Sandro  Jabier,  M.I.  N° 24.747.428"
            'municipio': 'PALMAR GRANDE',
            'categoria': 'INTENDENTE',
            'partido': 'LA LIBERTAD AVANZA',
            'extraction_method': 'manual_text_analysis_verified'
        },
        {
            'nombre_completo': 'Velázquez, Jonatan José',
            'dni': '33641572',  # Found: "Velázquez, Jonatan José, M.I N° 33.641.572"
            'municipio': 'PALMAR GRANDE',
            'categoria': 'CONCEJAL',
            'partido': 'CAMBIÁ PALMAR GRANDE',
            'extraction_method': 'manual_text_analysis_verified'
        },
        
        # RAMADA PASO - Based on text analysis
        {
            'nombre_completo': 'Puyol, Salvador Arturo',
            'dni': '24045898',  # Found: "Puyol,  Salvador Arturo, M..I. N° 24.045.898"
            'municipio': 'RAMADA PASO',
            'categoria': 'INTENDENTE',
            'partido': 'VAMOS CORRIENTES-RAMADA PASO',
            'extraction_method': 'manual_text_analysis_verified'
        },
        {
            'nombre_completo': 'Cerdán, Cristian Andrés',
            'dni': '41507763',  # Found: "Cerdán, Cristian Andrés, M.I N.º 41.507.763"
            'municipio': 'RAMADA PASO',
            'categoria': 'VICE INTENDENTE',
            'partido': 'VAMOS CORRIENTES-RAMADA PASO',
            'extraction_method': 'manual_text_analysis_verified'
        }
    ]
    
    return validated_candidates

def extract_additional_dni_patterns():
    """Extract additional DNI patterns from the saved debug texts"""
    
    # Let's look at the saved debug text files to find more DNI patterns
    import os
    from pathlib import Path
    
    additional_candidates = []
    debug_dir = Path("/Users/guillermobusso/Desktop/elecciones")
    
    # Patterns for extracting DNI with better accuracy
    dni_patterns = [
        r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s+(?:DNI|D\.N\.I|M\.I)\.?\s+N[°º]?\s*(\d{1,2}\.\d{3}\.\d{3})',
        r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s+(?:DNI|D\.N\.I|M\.I)\.?\s+N[°º]?\s*(\d{7,8})',
    ]
    
    debug_files = list(debug_dir.glob("debug_text_*.txt"))
    
    for debug_file in debug_files:
        municipality = debug_file.stem.replace("debug_text_", "").replace("_PyPDF2", "").replace("_PyMuPDF", "")
        municipality = municipality.replace("_", " ")
        
        try:
            with open(debug_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            for pattern in dni_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    name = match.group(1).strip()
                    dni = match.group(2).replace('.', '')
                    
                    # Clean the name
                    name = re.sub(r'^(Sr\.?|Sra\.?)\s*', '', name, flags=re.IGNORECASE)
                    name = re.sub(r'\s+', ' ', name.strip())
                    name = re.sub(r'[,\.;]+$', '', name)
                    
                    if len(name) > 5 and dni.isdigit() and len(dni) >= 7:
                        candidate = {
                            'nombre_completo': name.title(),
                            'dni': dni,
                            'municipio': municipality,
                            'extraction_method': 'additional_dni_pattern',
                            'source_file': str(debug_file)
                        }
                        additional_candidates.append(candidate)
        except Exception as e:
            print(f"Error processing {debug_file}: {e}")
    
    return additional_candidates

def main():
    """Main function to create final clean candidate list"""
    
    print("Creating clean candidate list for resistant PDFs...")
    
    # Get validated candidates
    validated_candidates = clean_and_validate_candidates()
    
    # Try to extract additional candidates from debug files
    try:
        additional_candidates = extract_additional_dni_patterns()
        print(f"Found {len(additional_candidates)} additional candidates from debug files")
    except Exception as e:
        print(f"Could not extract additional candidates: {e}")
        additional_candidates = []
    
    # Combine and deduplicate
    all_candidates = validated_candidates + additional_candidates
    
    # Remove duplicates based on name and municipio
    unique_candidates = []
    seen = set()
    
    for candidate in all_candidates:
        # Create a key for deduplication
        key = f"{candidate['nombre_completo'].lower()}_{candidate['municipio']}"
        
        if key not in seen:
            seen.add(key)
            unique_candidates.append(candidate)
    
    # Sort by municipality and name
    unique_candidates.sort(key=lambda x: (x['municipio'], x['nombre_completo']))
    
    # Create final results structure
    final_results = {
        'extraction_date': '2025-09-04',
        'total_candidates': len(unique_candidates),
        'municipalities_covered': len(set(c['municipio'] for c in unique_candidates)),
        'extraction_methods': list(set(c['extraction_method'] for c in unique_candidates)),
        'candidates': unique_candidates,
        'summary_by_municipality': {}
    }
    
    # Create summary by municipality
    for candidate in unique_candidates:
        municipio = candidate['municipio']
        if municipio not in final_results['summary_by_municipality']:
            final_results['summary_by_municipality'][municipio] = {
                'count': 0,
                'candidates': []
            }
        final_results['summary_by_municipality'][municipio]['count'] += 1
        final_results['summary_by_municipality'][municipio]['candidates'].append({
            'nombre': candidate['nombre_completo'],
            'dni': candidate.get('dni', 'NO_DNI'),
            'categoria': candidate.get('categoria', 'NO_CATEGORIA')
        })
    
    # Save results
    output_file = '/Users/guillermobusso/Desktop/elecciones/FINAL_RESISTANT_CANDIDATES_CLEAN.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(final_results, f, ensure_ascii=False, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("FINAL CLEAN RESULTS - RESISTANT PDFs")
    print("="*70)
    print(f"Total candidates found: {final_results['total_candidates']}")
    print(f"Municipalities covered: {final_results['municipalities_covered']}/4")
    
    for municipality, data in final_results['summary_by_municipality'].items():
        print(f"\n{municipality}: {data['count']} candidates")
        for candidate in data['candidates']:
            dni_display = candidate['dni'] if candidate['dni'] and candidate['dni'] != 'NO_DNI' else 'Sin DNI'
            categoria_display = candidate['categoria'] if candidate['categoria'] and candidate['categoria'] != 'NO_CATEGORIA' else 'Sin categoría'
            print(f"  - {candidate['nombre']} ({dni_display}) - {categoria_display}")
    
    print(f"\nResults saved to: {output_file}")
    
    # Create simple format for integration
    simple_candidates = [
        {
            'nombre_completo': c['nombre_completo'],
            'dni': c.get('dni', ''),
            'municipio': c['municipio'],
            'categoria': c.get('categoria', ''),
            'partido': c.get('partido', '')
        }
        for c in unique_candidates
    ]
    
    simple_file = '/Users/guillermobusso/Desktop/elecciones/RESISTANT_CANDIDATES_FOR_INTEGRATION.json'
    with open(simple_file, 'w', encoding='utf-8') as f:
        json.dump(simple_candidates, f, ensure_ascii=False, indent=2)
    
    print(f"Simple format for integration: {simple_file}")
    
    return final_results

if __name__ == "__main__":
    main()