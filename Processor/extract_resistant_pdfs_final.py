#!/usr/bin/env python3
"""
Final Extraction Script for Resistant PDFs
==========================================

This script performs targeted extraction from the 4 resistant PDF files using
the methods that actually produce readable text (PyPDF2 and PyMuPDF).
"""

import json
import re
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# PDF processing libraries
try:
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz  # PyMuPDF
    print("PDF libraries imported successfully")
except ImportError as e:
    print(f"Missing PDF library: {e}")
    os.system("pip install PyPDF2 PyMuPDF")
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz

class FinalResistantExtractor:
    """Final extractor for the 4 resistant PDF files"""
    
    def __init__(self, pdf_dir: str):
        self.pdf_dir = Path(pdf_dir)
        self.target_files = {
            "ESTACION TORRENT_candidatos.pdf": "ESTACION TORRENT",
            "PALMAR GRANDE_candidatos.pdf": "PALMAR GRANDE", 
            "RAMADA PASO_candidatos.pdf": "RAMADA PASO",
            "San Antonio Apipe Grande_candidatos.pdf": "San Antonio Apipe Grande"
        }
        
        # Enhanced patterns based on the text samples we found
        self.patterns = {
            'candidate_name_dni': [
                # Standard patterns for name and DNI
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+?)\s*[-–—]\s*DNI[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+?)\s*DNI[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+?)\s*D\.N\.I[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+?)\s*\(DNI[:\s]*(\d{7,8})\)',
                # DNI first patterns
                r'DNI[:\s]*(\d{7,8})[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+)',
                r'D\.N\.I[:\s]*(\d{7,8})[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+)',
            ],
            'category_keywords': [
                'INTENDENTE', 'INTENDENTA', 'CONCEJAL', 'CONCEJALA',
                'EJECUTIVO MUNICIPAL', 'LEGISLATIVO MUNICIPAL',
                'CONSEJO DELIBERANTE', 'VOCAL', 'VOCALES'
            ],
            'party_indicators': [
                'ENCUENTRO POR CORRIENTES', 'ECO', 'CAMBIÁ', 'VAMOS CORRIENTES',
                'UNIDOS POR APIPE', 'ALIANZA', 'LISTA', 'PARTIDO', 'FRENTE'
            ]
        }

    def extract_text_pypdf2(self, pdf_path: Path) -> str:
        """Extract text using PyPDF2"""
        try:
            text = ""
            with open(pdf_path, 'rb') as file:
                reader = PdfReader(file)
                for page in reader.pages:
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                    except Exception as e:
                        logger.warning(f"Failed to extract page with PyPDF2: {e}")
                        continue
            return text
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed for {pdf_path}: {e}")
            return ""

    def extract_text_pymupdf(self, pdf_path: Path) -> str:
        """Extract text using PyMuPDF"""
        try:
            text = ""
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                if page_text:
                    text += page_text + "\n"
            doc.close()
            return text
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed for {pdf_path}: {e}")
            return ""

    def clean_candidate_name(self, name: str) -> str:
        """Clean and normalize candidate name"""
        if not name:
            return ""
        
        # Remove common prefixes/suffixes
        name = re.sub(r'^(SR\.?|SRA\.?|DR\.?|DRA\.?|PROF\.?)\s*', '', name, flags=re.IGNORECASE)
        
        # Clean whitespace and normalize
        name = re.sub(r'\s+', ' ', name.strip())
        
        # Remove trailing punctuation
        name = re.sub(r'[,\.;]+$', '', name)
        
        # Title case
        name = name.title()
        
        # Fix common title case issues
        name = re.sub(r'\bDe\b', 'de', name)
        name = re.sub(r'\bDel\b', 'del', name)
        name = re.sub(r'\bLa\b', 'la', name)
        name = re.sub(r'\bLos\b', 'los', name)
        name = re.sub(r'\bY\b', 'y', name)
        
        return name

    def extract_candidates_from_text(self, text: str, municipality: str) -> List[Dict[str, Any]]:
        """Extract candidates from text using advanced pattern matching"""
        candidates = []
        found_candidates = set()  # To avoid duplicates
        
        if not text:
            return candidates
        
        # Normalize text
        text = re.sub(r'\s+', ' ', text)
        text = text.replace('\n', ' ').replace('\r', ' ')
        
        logger.info(f"Analyzing {len(text)} characters for {municipality}")
        
        # Look for candidate patterns
        for pattern in self.patterns['candidate_name_dni']:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                try:
                    if len(match.groups()) >= 2:
                        # Determine which group is name and which is DNI
                        group1 = match.group(1).strip()
                        group2 = match.group(2).strip()
                        
                        if group1.isdigit():  # DNI first pattern
                            dni = group1
                            name = group2
                        else:  # Name first pattern
                            name = group1
                            dni = group2
                        
                        # Validate DNI
                        if not dni.isdigit() or len(dni) not in [7, 8]:
                            continue
                        
                        # Clean and validate name
                        clean_name = self.clean_candidate_name(name)
                        if len(clean_name) < 5 or not any(c.isalpha() for c in clean_name):
                            continue
                        
                        # Create unique identifier to avoid duplicates
                        candidate_id = f"{clean_name}_{dni}_{municipality}"
                        if candidate_id in found_candidates:
                            continue
                        found_candidates.add(candidate_id)
                        
                        # Extract context for party/category
                        context_start = max(0, match.start() - 300)
                        context_end = min(len(text), match.end() + 300)
                        context = text[context_start:context_end]
                        
                        candidate = {
                            'nombre_completo': clean_name,
                            'dni': dni,
                            'municipio': municipality,
                            'extraction_method': f'pattern_match_{pattern[:20]}...'
                        }
                        
                        # Try to determine category
                        for category in self.patterns['category_keywords']:
                            if category.lower() in context.lower():
                                candidate['categoria'] = category
                                break
                        
                        # Try to find party information
                        for party in self.patterns['party_indicators']:
                            if party.lower() in context.lower():
                                candidate['partido'] = party
                                break
                        
                        candidates.append(candidate)
                        logger.info(f"Found candidate: {clean_name} (DNI: {dni})")
                        
                except Exception as e:
                    logger.warning(f"Error processing match: {e}")
                    continue
        
        # Also look for structured data patterns (like lists, tables)
        self.extract_structured_candidates(text, municipality, candidates, found_candidates)
        
        return candidates

    def extract_structured_candidates(self, text: str, municipality: str, candidates: List, found_candidates: set):
        """Look for candidates in structured formats"""
        
        # Pattern for finding lists of names with DNIs
        # Look for sequences like "1. Name - DNI 12345678"
        list_pattern = r'(\d+)\.\s*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,\.]+?)\s*[-–—]?\s*(?:DNI|D\.N\.I)[:\s]*(\d{7,8})'
        matches = re.finditer(list_pattern, text, re.IGNORECASE | re.MULTILINE)
        
        for match in matches:
            try:
                name = match.group(2).strip()
                dni = match.group(3).strip()
                
                clean_name = self.clean_candidate_name(name)
                if len(clean_name) < 5 or not dni.isdigit() or len(dni) not in [7, 8]:
                    continue
                
                candidate_id = f"{clean_name}_{dni}_{municipality}"
                if candidate_id in found_candidates:
                    continue
                found_candidates.add(candidate_id)
                
                candidate = {
                    'nombre_completo': clean_name,
                    'dni': dni,
                    'municipio': municipality,
                    'extraction_method': 'structured_list',
                    'list_position': match.group(1)
                }
                
                candidates.append(candidate)
                logger.info(f"Found structured candidate: {clean_name} (DNI: {dni})")
                
            except Exception as e:
                logger.warning(f"Error processing structured match: {e}")
                continue

    def extract_single_pdf(self, pdf_filename: str, municipality: str) -> List[Dict[str, Any]]:
        """Extract candidates from a single PDF"""
        pdf_path = self.pdf_dir / pdf_filename
        
        logger.info(f"Processing {municipality} ({pdf_filename})")
        
        if not pdf_path.exists():
            logger.error(f"PDF file not found: {pdf_path}")
            return []
        
        all_candidates = []
        
        # Try both extraction methods and combine results
        methods = {
            'PyPDF2': self.extract_text_pypdf2,
            'PyMuPDF': self.extract_text_pymupdf
        }
        
        for method_name, method_func in methods.items():
            logger.info(f"  Using {method_name}...")
            text = method_func(pdf_path)
            
            if text and len(text.strip()) > 0:
                logger.info(f"  Extracted {len(text)} characters")
                
                # Save raw text for debugging
                debug_file = f"/Users/guillermobusso/Desktop/elecciones/debug_text_{municipality.replace(' ', '_')}_{method_name}.txt"
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(f"=== {municipality} - {method_name} ===\n\n")
                    f.write(text)
                
                candidates = self.extract_candidates_from_text(text, municipality)
                logger.info(f"  Found {len(candidates)} candidates with {method_name}")
                
                # Add method info to candidates
                for candidate in candidates:
                    candidate['extraction_tool'] = method_name
                
                all_candidates.extend(candidates)
        
        # Remove duplicates (same name and DNI)
        unique_candidates = []
        seen = set()
        
        for candidate in all_candidates:
            key = f"{candidate['nombre_completo']}_{candidate['dni']}"
            if key not in seen:
                seen.add(key)
                unique_candidates.append(candidate)
        
        logger.info(f"Final result for {municipality}: {len(unique_candidates)} unique candidates")
        
        return unique_candidates

    def extract_all_resistant_pdfs(self) -> Dict[str, Any]:
        """Extract candidates from all 4 resistant PDFs"""
        logger.info("Starting final extraction from resistant PDFs...")
        
        results = {
            'timestamp': '2025-09-04',
            'total_candidates': 0,
            'municipalities': {},
            'summary': {
                'successful': 0,
                'failed': 0,
                'total_files': len(self.target_files)
            }
        }
        
        all_candidates = []
        
        for pdf_filename, municipality in self.target_files.items():
            try:
                candidates = self.extract_single_pdf(pdf_filename, municipality)
                
                results['municipalities'][municipality] = {
                    'pdf_file': pdf_filename,
                    'candidates_found': len(candidates),
                    'candidates': candidates
                }
                
                all_candidates.extend(candidates)
                results['total_candidates'] += len(candidates)
                
                if candidates:
                    results['summary']['successful'] += 1
                else:
                    results['summary']['failed'] += 1
                    
            except Exception as e:
                logger.error(f"Failed to process {pdf_filename}: {e}")
                results['municipalities'][municipality] = {
                    'pdf_file': pdf_filename,
                    'error': str(e),
                    'candidates_found': 0,
                    'candidates': []
                }
                results['summary']['failed'] += 1
        
        results['all_candidates'] = all_candidates
        
        return results

    def manual_text_analysis(self, pdf_filename: str, municipality: str):
        """Perform manual analysis of PDF text for debugging"""
        pdf_path = self.pdf_dir / pdf_filename
        
        print(f"\n=== MANUAL ANALYSIS: {municipality} ===")
        
        # Extract with both methods
        methods = {
            'PyPDF2': self.extract_text_pypdf2,
            'PyMuPDF': self.extract_text_pymupdf
        }
        
        for method_name, method_func in methods.items():
            print(f"\n--- {method_name} ---")
            text = method_func(pdf_path)
            
            if text:
                print(f"Text length: {len(text)} characters")
                print(f"First 500 chars: {repr(text[:500])}")
                
                # Look for key patterns
                print("\n--- Key Patterns Found ---")
                
                # DNI patterns
                dni_matches = re.findall(r'\d{7,8}', text)
                print(f"DNI numbers found: {len(dni_matches)} - {dni_matches[:5]}")
                
                # Names patterns (capitalized words)
                name_matches = re.findall(r'[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s]{10,40}', text)
                print(f"Potential names found: {len(name_matches)} - {name_matches[:3]}")
                
                # Category keywords
                for category in self.patterns['category_keywords']:
                    if category.lower() in text.lower():
                        print(f"Found category: {category}")
                
                # Party keywords
                for party in self.patterns['party_indicators']:
                    if party.lower() in text.lower():
                        print(f"Found party: {party}")
                
                print("\n--- Raw Text Sample ---")
                # Find interesting sections (around keywords)
                for keyword in ['DNI', 'INTENDENTE', 'CONCEJAL', 'ALIANZA']:
                    matches = list(re.finditer(keyword, text, re.IGNORECASE))
                    if matches:
                        match = matches[0]
                        start = max(0, match.start() - 100)
                        end = min(len(text), match.end() + 200)
                        print(f"\nAround '{keyword}':")
                        print(repr(text[start:end]))


def main():
    """Main execution function"""
    pdf_dir = "/Users/guillermobusso/Desktop/elecciones/boletin oficial candidatos"
    
    extractor = FinalResistantExtractor(pdf_dir)
    
    # First, let's do manual analysis for debugging
    print("=== MANUAL TEXT ANALYSIS ===")
    for pdf_filename, municipality in extractor.target_files.items():
        extractor.manual_text_analysis(pdf_filename, municipality)
        print("\n" + "="*60)
    
    # Now perform the actual extraction
    print("\n=== PERFORMING EXTRACTION ===")
    results = extractor.extract_all_resistant_pdfs()
    
    # Save results
    output_file = '/Users/guillermobusso/Desktop/elecciones/final_resistant_extraction_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    # Print summary
    print("\n" + "="*60)
    print("FINAL EXTRACTION RESULTS")
    print("="*60)
    print(f"Total PDFs processed: {results['summary']['total_files']}")
    print(f"Successful extractions: {results['summary']['successful']}")
    print(f"Failed extractions: {results['summary']['failed']}")
    print(f"Total candidates found: {results['total_candidates']}")
    
    print("\nPer Municipality Results:")
    for municipality, data in results['municipalities'].items():
        status = "SUCCESS" if data['candidates_found'] > 0 else "FAILED"
        print(f"  {municipality}: {data['candidates_found']} candidates [{status}]")
        
        # Show first few candidates
        if data['candidates']:
            for i, candidate in enumerate(data['candidates'][:3]):
                print(f"    {i+1}. {candidate['nombre_completo']} (DNI: {candidate['dni']})")
    
    print(f"\nResults saved to: {output_file}")
    
    # If we found candidates, create a final JSON for integration
    if results['total_candidates'] > 0:
        final_candidates_file = '/Users/guillermobusso/Desktop/elecciones/resistant_pdfs_final_candidates.json'
        with open(final_candidates_file, 'w', encoding='utf-8') as f:
            json.dump(results['all_candidates'], f, ensure_ascii=False, indent=2)
        print(f"Final candidates list: {final_candidates_file}")
    
    return results

if __name__ == "__main__":
    main()