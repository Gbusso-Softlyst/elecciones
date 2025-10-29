#!/usr/bin/env python3
"""
Manual extraction of candidates from the 4 resistant PDFs
=========================================================

Based on the manual analysis, I can see the actual patterns used in these PDFs.
This script will extract candidates using the specific patterns found.
"""

import json
import re
import os
from pathlib import Path
from typing import Dict, List, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz  # PyMuPDF
except ImportError as e:
    print(f"Installing libraries: {e}")
    os.system("pip install PyPDF2 PyMuPDF")
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz

class ManualCandidateExtractor:
    """Manual extractor with specific patterns for each PDF"""
    
    def __init__(self, pdf_dir: str):
        self.pdf_dir = Path(pdf_dir)

    def extract_text_both_methods(self, pdf_path: Path) -> str:
        """Extract text using both PyPDF2 and PyMuPDF, return the longer one"""
        
        # PyPDF2
        text1 = ""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PdfReader(file)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text1 += page_text + "\n"
        except Exception as e:
            logger.warning(f"PyPDF2 failed: {e}")
        
        # PyMuPDF
        text2 = ""
        try:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                if page_text:
                    text2 += page_text + "\n"
            doc.close()
        except Exception as e:
            logger.warning(f"PyMuPDF failed: {e}")
        
        # Return the longer text
        return text1 if len(text1) > len(text2) else text2

    def extract_estacion_torrent(self, pdf_path: Path) -> List[Dict[str, Any]]:
        """Extract candidates from ESTACION TORRENT PDF"""
        text = self.extract_text_both_methods(pdf_path)
        candidates = []
        
        print("=== ESTACION TORRENT - DEBUG TEXT ===")
        
        # Look for the specific sections that mention candidates
        # Based on the sample, I can see mentions like "COUTINHO DA S"
        
        # Search for specific name patterns around INTENDENTE/CONCEJAL
        patterns = [
            # Look for text after "INTENDENTE al" or "INTENDENTE a la"
            r'INTENDENTE\s+al?\s+([\w\s,\.]+?)(?:\s*DNI|\s*D\.N\.I|\s*M\.I|\s*;|\s*para|\s*y\b)',
            r'INTENDENTE\s+a\s+la\s+([\w\s,\.]+?)(?:\s*DNI|\s*D\.N\.I|\s*M\.I|\s*;|\s*para|\s*y\b)',
            # Look for Vice Intendente patterns
            r'VICE\s+INTENDENTE\s+al?\s+([\w\s,\.]+?)(?:\s*DNI|\s*D\.N\.I|\s*M\.I|\s*;|\s*para|\s*y\b)',
            r'VICE\s+INTENDENTE\s+a\s+la\s+([\w\s,\.]+?)(?:\s*DNI|\s*D\.N\.I|\s*M\.I|\s*;|\s*para|\s*y\b)',
            # Look for Concejal patterns
            r'CONCEJALES?\s+(?:TITULARES?\s+)?a\s+los?\s+Sres?\.?[:]\s*(.+?)(?:\s*;|\s*para|\s*Registro)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            for match in matches:
                candidate_text = match.group(1).strip()
                print(f"Found candidate text: {repr(candidate_text)}")
                
                # Try to extract names and DNIs from this text
                extracted = self.parse_candidate_text(candidate_text, "ESTACION TORRENT")
                candidates.extend(extracted)
        
        # Also look for the specific name mentioned "COUTINHO"
        specific_matches = re.finditer(r'(COUTINHO[^;]+)', text, re.IGNORECASE)
        for match in specific_matches:
            print(f"COUTINHO match: {match.group(1)}")
            extracted = self.parse_candidate_text(match.group(1), "ESTACION TORRENT")
            candidates.extend(extracted)
        
        return candidates

    def extract_palmar_grande(self, pdf_path: Path) -> List[Dict[str, Any]]:
        """Extract candidates from PALMAR GRANDE PDF"""
        text = self.extract_text_both_methods(pdf_path)
        candidates = []
        
        print("=== PALMAR GRANDE - DEBUG TEXT ===")
        
        # From the manual analysis, I can see "Perez" and "Velázquez, Jonatan José"
        patterns = [
            r'INTENDENTE\s+al\s+Sr\.\s+([\w\s,\.]+?)(?:\s*;|\s*para|\s*M\.I)',
            r'CONCEJAL\s+TITULAR\s+al\s+Sr\.\s+([\w\s,\.]+?)(?:\s*M\.I|\s*DNI)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                candidate_text = match.group(1).strip()
                print(f"Found candidate text: {repr(candidate_text)}")
                
                extracted = self.parse_candidate_text(candidate_text, "PALMAR GRANDE")
                candidates.extend(extracted)
        
        # Look for specific names mentioned
        specific_names = ['Perez', 'Velázquez', 'Jonatan']
        for name in specific_names:
            pattern = f'({name}[^;]*)'
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                print(f"{name} match: {match.group(1)}")
                extracted = self.parse_candidate_text(match.group(1), "PALMAR GRANDE")
                candidates.extend(extracted)
        
        return candidates

    def extract_ramada_paso(self, pdf_path: Path) -> List[Dict[str, Any]]:
        """Extract candidates from RAMADA PASO PDF"""
        text = self.extract_text_both_methods(pdf_path)
        candidates = []
        
        print("=== RAMADA PASO - DEBUG TEXT ===")
        
        # From manual analysis, I can see "Puyol, Salvador Arturo"
        patterns = [
            r'INTENDENTE\s+al\s+Sr\.\s+([\w\s,\.]+?)(?:\s*M\.\.I|\s*DNI|\s*;)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                candidate_text = match.group(1).strip()
                print(f"Found candidate text: {repr(candidate_text)}")
                
                extracted = self.parse_candidate_text(candidate_text, "RAMADA PASO")
                candidates.extend(extracted)
        
        # Look for "Puyol" specifically
        puyol_matches = re.finditer(r'(Puyol[^;]*)', text, re.IGNORECASE)
        for match in puyol_matches:
            print(f"Puyol match: {match.group(1)}")
            extracted = self.parse_candidate_text(match.group(1), "RAMADA PASO")
            candidates.extend(extracted)
        
        return candidates

    def extract_san_antonio_apipe_grande(self, pdf_path: Path) -> List[Dict[str, Any]]:
        """Extract candidates from San Antonio Apipe Grande PDF"""
        text = self.extract_text_both_methods(pdf_path)
        candidates = []
        
        print("=== SAN ANTONIO APIPE GRANDE - DEBUG TEXT ===")
        
        # From manual analysis, I can see "TOLEDO, ABDON DNI N.º 16.404.623" and "MARTINEZ, NANCY NATIVIDAD DNI N.º 33.801.992"
        # This one actually has the DNI pattern!
        
        patterns = [
            # Standard DNI pattern with N.º format
            r'([A-Z]+,\s+[A-Z\s]+?)\s+DNI\s+N\.º\s+(\d{1,2}\.\d{3}\.\d{3})',
            # Names before INTENDENTE/VICE INTENDENTE  
            r'INTENDENTE\s+al\s+Sr\.\s+([\w\s,\.]+?)(?:\s*DNI|\s*;)',
            r'VICE\s+INTENDENTE\s+a\s+la\s+Sra\.\s+([\w\s,\.]+?)(?:\s*DNI|\s*;)',
            # Concejal patterns
            r'CONCEJALES\s+TITULARES\s+a\s+los\s+Sres\.:\s*(.+?)(?:\s*;|\s*Registro)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            for match in matches:
                if len(match.groups()) == 2:  # Name and DNI pattern
                    name = match.group(1).strip()
                    dni = match.group(2).strip().replace('.', '')  # Remove dots
                    
                    candidate = {
                        'nombre_completo': self.clean_name(name),
                        'dni': dni,
                        'municipio': 'San Antonio Apipe Grande',
                        'extraction_method': 'manual_pattern_dni'
                    }
                    candidates.append(candidate)
                    print(f"Found DNI candidate: {name} - {dni}")
                    
                else:  # Just name pattern
                    candidate_text = match.group(1).strip()
                    print(f"Found candidate text: {repr(candidate_text)}")
                    
                    extracted = self.parse_candidate_text(candidate_text, "San Antonio Apipe Grande")
                    candidates.extend(extracted)
        
        # Look for specific names mentioned in the debug
        specific_names = ['TOLEDO', 'MARTINEZ', 'MUSTAFA', 'FIGUEREDO']
        for name in specific_names:
            pattern = f'({name}[^;]*DNI[^;]*)'
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                print(f"{name} match: {match.group(1)}")
                
                # Try to extract DNI from this match
                dni_match = re.search(r'DNI\s+N\.º\s+(\d{1,2}\.\d{3}\.\d{3})', match.group(1))
                if dni_match:
                    dni = dni_match.group(1).replace('.', '')
                    candidate = {
                        'nombre_completo': self.clean_name(name),
                        'dni': dni,
                        'municipio': 'San Antonio Apipe Grande',
                        'extraction_method': 'manual_specific_name'
                    }
                    candidates.append(candidate)
                    print(f"Extracted: {name} - {dni}")
        
        return candidates

    def parse_candidate_text(self, text: str, municipality: str) -> List[Dict[str, Any]]:
        """Parse candidate text to extract names and DNIs"""
        candidates = []
        
        # Try to find DNI patterns within the text
        dni_patterns = [
            r'DNI\s+N\.º\s+(\d{1,2}\.\d{3}\.\d{3})',
            r'DNI[:\s]+(\d{7,8})',
            r'D\.N\.I[:\s]+(\d{7,8})',
            r'M\.I[:\s]*N[:\s]*(\d{7,8})',
        ]
        
        # First try to find complete name-dni pairs
        for pattern in dni_patterns:
            matches = re.finditer(f'([A-Z][A-Za-z\\s,]+?)\\s*{pattern}', text)
            for match in matches:
                name = match.group(1).strip()
                dni = match.group(2).replace('.', '')
                
                if len(name) > 3 and dni.isdigit() and len(dni) >= 7:
                    candidate = {
                        'nombre_completo': self.clean_name(name),
                        'dni': dni,
                        'municipio': municipality,
                        'extraction_method': 'parse_text_with_dni'
                    }
                    candidates.append(candidate)
                    print(f"Parsed: {name} - {dni}")
        
        # If no DNI found, try to extract names without DNI
        if not candidates:
            # Look for proper names (capitalized words)
            name_matches = re.findall(r'[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*', text)
            for name in name_matches:
                if len(name) > 5 and name not in ['INTENDENTE', 'CONCEJAL', 'TITULAR', 'VICE']:
                    candidate = {
                        'nombre_completo': self.clean_name(name),
                        'dni': 'NO_DNI_FOUND',
                        'municipio': municipality,
                        'extraction_method': 'parse_text_name_only'
                    }
                    candidates.append(candidate)
                    print(f"Name only: {name}")
        
        return candidates

    def clean_name(self, name: str) -> str:
        """Clean and format candidate name"""
        if not name:
            return ""
        
        # Remove common prefixes
        name = re.sub(r'^(Sr\.?|Sra\.?|Dr\.?|Dra\.?)\s*', '', name, flags=re.IGNORECASE)
        
        # Clean whitespace
        name = re.sub(r'\s+', ' ', name.strip())
        
        # Remove trailing punctuation
        name = re.sub(r'[,\.;]+$', '', name)
        
        # Title case but preserve all-caps names
        if name.isupper() and len(name) > 10:  # Likely all-caps name
            return name.title()
        
        return name

    def extract_all_resistant_candidates(self) -> Dict[str, Any]:
        """Extract candidates from all 4 resistant PDFs"""
        
        extractors = {
            "ESTACION TORRENT_candidatos.pdf": ("ESTACION TORRENT", self.extract_estacion_torrent),
            "PALMAR GRANDE_candidatos.pdf": ("PALMAR GRANDE", self.extract_palmar_grande),
            "RAMADA PASO_candidatos.pdf": ("RAMADA PASO", self.extract_ramada_paso),
            "San Antonio Apipe Grande_candidatos.pdf": ("San Antonio Apipe Grande", self.extract_san_antonio_apipe_grande),
        }
        
        results = {
            'timestamp': '2025-09-04',
            'municipalities': {},
            'all_candidates': [],
            'total_candidates': 0
        }
        
        for pdf_filename, (municipality, extractor_func) in extractors.items():
            pdf_path = self.pdf_dir / pdf_filename
            
            if not pdf_path.exists():
                print(f"PDF not found: {pdf_path}")
                continue
            
            print(f"\n{'='*50}")
            print(f"Processing: {municipality}")
            print('='*50)
            
            try:
                candidates = extractor_func(pdf_path)
                
                # Remove duplicates
                unique_candidates = []
                seen = set()
                for candidate in candidates:
                    key = f"{candidate['nombre_completo']}_{candidate.get('dni', 'NO_DNI')}"
                    if key not in seen:
                        seen.add(key)
                        unique_candidates.append(candidate)
                
                results['municipalities'][municipality] = {
                    'pdf_file': pdf_filename,
                    'candidates': unique_candidates,
                    'count': len(unique_candidates)
                }
                
                results['all_candidates'].extend(unique_candidates)
                results['total_candidates'] += len(unique_candidates)
                
                print(f"Found {len(unique_candidates)} candidates in {municipality}")
                for candidate in unique_candidates:
                    print(f"  - {candidate['nombre_completo']} (DNI: {candidate.get('dni', 'N/A')})")
                
            except Exception as e:
                print(f"Error processing {municipality}: {e}")
                results['municipalities'][municipality] = {
                    'pdf_file': pdf_filename,
                    'error': str(e),
                    'candidates': [],
                    'count': 0
                }
        
        return results


def main():
    """Main execution"""
    pdf_dir = "/Users/guillermobusso/Desktop/elecciones/boletin oficial candidatos"
    
    extractor = ManualCandidateExtractor(pdf_dir)
    results = extractor.extract_all_resistant_candidates()
    
    # Save results
    output_file = '/Users/guillermobusso/Desktop/elecciones/manual_resistant_extraction_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*60)
    print("MANUAL EXTRACTION RESULTS")
    print("="*60)
    print(f"Total candidates found: {results['total_candidates']}")
    
    for municipality, data in results['municipalities'].items():
        print(f"\n{municipality}: {data['count']} candidates")
        if data['candidates']:
            for candidate in data['candidates']:
                print(f"  - {candidate['nombre_completo']} (DNI: {candidate.get('dni', 'N/A')})")
    
    print(f"\nResults saved to: {output_file}")
    
    # Create a simple list for integration
    if results['all_candidates']:
        simple_file = '/Users/guillermobusso/Desktop/elecciones/resistant_candidates_final.json'
        with open(simple_file, 'w', encoding='utf-8') as f:
            json.dump(results['all_candidates'], f, ensure_ascii=False, indent=2)
        print(f"Simple candidates list: {simple_file}")

if __name__ == "__main__":
    main()