#!/usr/bin/env python3
"""
Improved extraction script specifically designed for the failed municipality PDFs.
Based on comprehensive pattern analysis of actual document structures.
"""

import pdfplumber
import re
import json
from pathlib import Path

# Target municipalities that previously failed
FAILED_MUNICIPALITIES = [
    "BONPLAND", "GOYA", "SANTO TOME", "Capital", "BELLA VISTA", 
    "SALADAS", "EMPEDRADO", "ALVEAR", "CARLOS PELLEGRINI"
]

class FailedMunicipalityExtractor:
    def __init__(self):
        # Enhanced regex patterns based on analysis
        self.dni_patterns = [
            r'M\.I\. N[°º\.]\s*(\d{1,2}\.\d{3}\.\d{3})',  # M.I. N.º 22.322.916
            r'D\.N\.I\. N[°º]\s*(\d{1,2}\.\d{3}\.\d{3})',  # D.N.I. N° 14.133.048
            r'M\.I\. N[°º\.]\s*(\d{7,8})',                # M.I. N° 22322916
            r'D\.N\.I\. N[°º]\s*(\d{7,8})',               # D.N.I. N° 14133048
        ]
        
        # Alliance name patterns
        self.alliance_patterns = [
            r'ALIANZA "([^"]+)"',
            r'presentada por la ALIANZA "([^"]+)"',
            r'"([^"]+)\s*S/\s*RECONOCIMIENTO DE ALIANZA'
        ]
        
        # Position patterns
        self.position_patterns = {
            'INTENDENTE': r'(?:categoría de\s+)?INTENDENTE\s+a[l]?\s+([A-ZÁÉÍÓÚÑ][^M.D.]*?)(?:\s+[MD]\.I\.)',
            'VICEINTENDENTE': r'(?:categoría de\s+)?(?:VICE\s*)?INTENDENTE\s+a[l]?\s+([A-ZÁÉÍÓÚÑ][^M.D.]*?)(?:\s+[MD]\.)',
            'CONCEJAL_TITULAR': r'CONCEJALES TITULARES.*?(\d+\)\s*[A-ZÁÉÍÓÚÑ][^M.D.]*?(?:\s+[MD]\.))',
            'CONCEJAL_SUPLENTE': r'CONCEJALES SUPLENTES.*?(\d+\)\s*[A-ZÁÉÍÓÚÑ][^M.D.]*?(?:\s+[MD]\.))'
        }

    def extract_text_from_pdf(self, pdf_path):
        """Extract text from PDF using pdfplumber"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                full_text = ""
                for page_num, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        full_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
                return full_text
        except Exception as e:
            print(f"Error extracting text from {pdf_path}: {e}")
            return None

    def find_dni_numbers(self, text):
        """Find all DNI numbers in the text using multiple patterns"""
        dni_numbers = []
        for pattern in self.dni_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                dni_numbers.append(match.group(1))
        return list(set(dni_numbers))  # Remove duplicates

    def find_alliance_names(self, text):
        """Extract alliance names from the text"""
        alliance_names = []
        for pattern in self.alliance_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                alliance_name = match.group(1).strip()
                if alliance_name:
                    alliance_names.append(alliance_name)
        return list(set(alliance_names))

    def extract_candidates_by_position(self, text):
        """Extract candidates grouped by electoral position"""
        candidates = {
            'INTENDENTE': [],
            'VICEINTENDENTE': [],
            'CONCEJAL_TITULAR': [],
            'CONCEJAL_SUPLENTE': []
        }
        
        # Find RESUELVO sections which contain candidate data
        resuelvo_sections = re.findall(r'RESUELVO:(.*?)(?=Firmado|Regístrese|$)', text, re.DOTALL | re.IGNORECASE)
        
        for section in resuelvo_sections:
            # Extract complete candidate entries with context
            candidate_entries = self.extract_detailed_candidates(section)
            for entry in candidate_entries:
                position = entry.get('position', 'UNKNOWN')
                if position in candidates:
                    candidates[position].append(entry)
        
        return candidates

    def extract_detailed_candidates(self, text):
        """Extract detailed candidate information from resolution text"""
        candidates = []
        
        # Pattern for complete candidate entries
        # Matches: "para la categoría de INTENDENTE a ANTONIO CÉSAR HERRERA M.I. N.º 22.322.916"
        candidate_pattern = r'para la categoría de\s+(INTENDENTE|VICEINTENDENTE|CONCEJALES TITULARES|CONCEJALES SUPLENTES)\s+a(?:l?)?\s+(?:(?:los?\s+)?(?:Sre?s?\.:\s*)?)?([^;:]+?)(?=para la categoría|2°|Regístrese|$)'
        
        matches = re.finditer(candidate_pattern, text, re.DOTALL | re.IGNORECASE)
        
        for match in matches:
            position_raw = match.group(1).strip()
            candidates_text = match.group(2).strip()
            
            # Standardize position names
            position_mapping = {
                'INTENDENTE': 'INTENDENTE',
                'VICEINTENDENTE': 'VICEINTENDENTE', 
                'CONCEJALES TITULARES': 'CONCEJAL_TITULAR',
                'CONCEJALES SUPLENTES': 'CONCEJAL_SUPLENTE'
            }
            position = position_mapping.get(position_raw, position_raw)
            
            # Extract individual candidates from the candidates_text
            individual_candidates = self.parse_individual_candidates(candidates_text, position)
            candidates.extend(individual_candidates)
        
        return candidates

    def parse_individual_candidates(self, candidates_text, position):
        """Parse individual candidates from a text block"""
        candidates = []
        
        # Handle numbered lists (for concejales)
        if position in ['CONCEJAL_TITULAR', 'CONCEJAL_SUPLENTE']:
            # Pattern: "1) JOSÉ MARÍA GARCÍA M.I. N.º 12.345.678"
            numbered_pattern = r'(\d+\))\s*([A-ZÁÉÍÓÚÑ][^M.D.]*?)\s+([MD]\.(?:N\.)?I\.|D\.N\.I\.)\s*N[°º\.]\s*(\d{1,2}\.\d{3}\.\d{3}|\d{7,8})'
            matches = re.finditer(numbered_pattern, candidates_text, re.IGNORECASE)
            
            for match in matches:
                number = match.group(1)
                name = self.clean_name(match.group(2))
                dni_prefix = match.group(3)
                dni_number = match.group(4)
                
                candidates.append({
                    'name': name,
                    'dni': dni_number,
                    'position': position,
                    'list_number': number,
                    'raw_text': match.group(0)
                })
        else:
            # Handle single candidates (INTENDENTE, VICEINTENDENTE)
            # Pattern: "ANTONIO CÉSAR HERRERA M.I. N.º 22.322.916"
            single_pattern = r'([A-ZÁÉÍÓÚÑ][^M.D.]*?)\s+([MD]\.(?:N\.)?I\.|D\.N\.I\.)\s*N[°º\.]\s*(\d{1,2}\.\d{3}\.\d{3}|\d{7,8})'
            matches = re.finditer(single_pattern, candidates_text, re.IGNORECASE)
            
            for match in matches:
                name = self.clean_name(match.group(1))
                dni_number = match.group(3)
                
                candidates.append({
                    'name': name,
                    'dni': dni_number,
                    'position': position,
                    'raw_text': match.group(0)
                })
        
        return candidates

    def clean_name(self, name):
        """Clean and standardize candidate names"""
        name = name.strip()
        
        # Handle nicknames in quotes
        name = re.sub(r'"([^"]*)"', r'(\1)', name)  # Convert quotes to parentheses
        
        # Handle comma-separated names (surname, name format)
        if ',' in name:
            parts = [part.strip() for part in name.split(',')]
            if len(parts) == 2:
                name = f"{parts[1]} {parts[0]}"  # Reverse to "Name Surname"
        
        # Clean up extra whitespace and common artifacts
        name = re.sub(r'\s+', ' ', name)  # Multiple spaces to single
        name = re.sub(r'^\d+\)\s*', '', name)  # Remove leading numbers
        name = re.sub(r'\s+y\s*$', '', name)  # Remove trailing 'y'
        name = name.strip()
        
        return name

    def extract_municipality_candidates(self, municipality):
        """Extract all candidates for a specific municipality"""
        pdf_path = Path("boletin oficial candidatos") / f"{municipality}_candidatos.pdf"
        
        if not pdf_path.exists():
            print(f"PDF not found: {pdf_path}")
            return None
        
        print(f"Processing {municipality}...")
        
        # Extract text
        text = self.extract_text_from_pdf(pdf_path)
        if not text:
            return None
        
        # Find alliance names
        alliance_names = self.find_alliance_names(text)
        
        # Extract candidates by position
        candidates_by_position = self.extract_candidates_by_position(text)
        
        # Count total candidates
        total_candidates = sum(len(candidates) for candidates in candidates_by_position.values())
        
        result = {
            'municipality': municipality,
            'alliance_names': alliance_names,
            'candidates_by_position': candidates_by_position,
            'total_candidates': total_candidates,
            'extraction_success': total_candidates > 0
        }
        
        # Print summary
        print(f"  Alliances found: {len(alliance_names)}")
        print(f"  Total candidates: {total_candidates}")
        for position, candidates in candidates_by_position.items():
            if candidates:
                print(f"    {position}: {len(candidates)} candidates")
        
        return result

    def process_all_failed_municipalities(self):
        """Process all failed municipalities and save results"""
        all_results = {}
        
        for municipality in FAILED_MUNICIPALITIES:
            result = self.extract_municipality_candidates(municipality)
            if result:
                all_results[municipality] = result
        
        # Save comprehensive results
        with open('failed_municipalities_extraction_results.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        
        # Create summary report
        self.create_extraction_summary(all_results)
        
        return all_results

    def create_extraction_summary(self, results):
        """Create a summary report of extraction results"""
        with open('failed_municipalities_summary.txt', 'w', encoding='utf-8') as f:
            f.write("=== FAILED MUNICIPALITIES - IMPROVED EXTRACTION RESULTS ===\n\n")
            
            total_municipalities = len(results)
            successful_extractions = len([r for r in results.values() if r['extraction_success']])
            total_candidates = sum(r['total_candidates'] for r in results.values())
            
            f.write(f"OVERALL STATISTICS:\n")
            f.write(f"  Municipalities processed: {total_municipalities}\n")
            f.write(f"  Successful extractions: {successful_extractions}\n")
            f.write(f"  Total candidates extracted: {total_candidates}\n\n")
            
            for municipality, data in results.items():
                f.write(f"\n{'='*60}\n")
                f.write(f"MUNICIPALITY: {municipality}\n")
                f.write(f"{'='*60}\n")
                f.write(f"Status: {'SUCCESS' if data['extraction_success'] else 'FAILED'}\n")
                f.write(f"Total candidates: {data['total_candidates']}\n")
                
                f.write(f"\nAlliances ({len(data['alliance_names'])}):\n")
                for alliance in data['alliance_names']:
                    f.write(f"  - {alliance}\n")
                
                f.write(f"\nCandidates by position:\n")
                for position, candidates in data['candidates_by_position'].items():
                    if candidates:
                        f.write(f"  {position} ({len(candidates)}):\n")
                        for i, candidate in enumerate(candidates[:3]):  # Show first 3
                            f.write(f"    {i+1}. {candidate['name']} (DNI: {candidate['dni']})\n")
                        if len(candidates) > 3:
                            f.write(f"    ... and {len(candidates) - 3} more\n")

def main():
    extractor = FailedMunicipalityExtractor()
    results = extractor.process_all_failed_municipalities()
    
    print(f"\n" + "="*60)
    print("EXTRACTION COMPLETE!")
    print("="*60)
    print("Files created:")
    print("- failed_municipalities_extraction_results.json")
    print("- failed_municipalities_summary.txt")
    
    # Quick statistics
    successful = len([r for r in results.values() if r['extraction_success']])
    total_candidates = sum(r['total_candidates'] for r in results.values())
    
    print(f"\nQuick Stats:")
    print(f"- Successful extractions: {successful}/{len(results)}")
    print(f"- Total candidates extracted: {total_candidates}")

if __name__ == "__main__":
    main()