#!/usr/bin/env python3
"""
Deep Analysis of 4 Most Resistant PDF Files
==========================================

This script performs an exhaustive analysis of the 4 PDF files that haven't been 
successfully processed yet, using multiple extraction methods and techniques.

Target PDFs:
1. ESTACION TORRENT
2. PALMAR GRANDE  
3. RAMADA PASO
4. San Antonio Apipe Grande
"""

import json
import re
import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Set
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# PDF processing libraries
try:
    import pdfplumber
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz  # PyMuPDF
    print("All PDF libraries imported successfully")
except ImportError as e:
    print(f"Missing PDF library: {e}")
    print("Installing required libraries...")
    os.system("pip install pdfplumber PyPDF2 PyMuPDF")
    import pdfplumber
    import PyPDF2
    from PyPDF2 import PdfReader
    import fitz

class ResistantPDFAnalyzer:
    """Specialized analyzer for resistant PDF files"""
    
    def __init__(self, pdf_dir: str):
        self.pdf_dir = Path(pdf_dir)
        self.target_files = [
            "ESTACION TORRENT_candidatos.pdf",
            "PALMAR GRANDE_candidatos.pdf", 
            "RAMADA PASO_candidatos.pdf",
            "San Antonio Apipe Grande_candidatos.pdf"
        ]
        self.results = {}
        
        # Common patterns for candidate extraction
        self.candidate_patterns = {
            'name_dni': [
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*[-–—]\s*DNI[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*D\.N\.I[:\s]*(\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*\(DNI[:\s]*(\d{7,8})\)',
                r'(\d{7,8})[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+)',  # DNI first
            ],
            'party_patterns': [
                r'"([^"]+)"',  # Party names in quotes
                r'LISTA\s+([A-Z0-9\s]+)',
                r'ALIANZA\s+([A-Z\s]+)',
                r'PARTIDO\s+([A-Z\s]+)',
                r'FRENTE\s+([A-Z\s]+)',
                r'MOVIMIENTO\s+([A-Z\s]+)',
            ],
            'category_patterns': [
                r'(INTENDENTE|INTENDENTA)',
                r'(CONCEJAL|CONCEJALA)',
                r'(VOCAL|VOCALES?)',
                r'CONSEJO\s+DELIBERANTE',
                r'EJECUTIVO\s+MUNICIPAL',
                r'LEGISLATIVO\s+MUNICIPAL',
            ],
            'resolution_patterns': [
                r'RESOLUCIÓN\s+N[°º]?\s*(\d+)',
                r'RESOLUCION\s+N[°º]?\s*(\d+)',
                r'EXP[:\s]*(\d+)',
                r'EXPEDIENTE[:\s]*(\d+)',
            ]
        }

    def extract_text_pdfplumber_basic(self, pdf_path: Path) -> str:
        """Basic pdfplumber text extraction"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                return text
        except Exception as e:
            logger.error(f"Basic pdfplumber extraction failed for {pdf_path}: {e}")
            return ""

    def extract_text_pdfplumber_advanced(self, pdf_path: Path) -> str:
        """Advanced pdfplumber with different settings"""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    # Try multiple extraction strategies
                    strategies = [
                        # Default
                        {'x_tolerance': 3, 'y_tolerance': 3},
                        # More tolerant
                        {'x_tolerance': 5, 'y_tolerance': 5},
                        # Very tolerant
                        {'x_tolerance': 10, 'y_tolerance': 10},
                        # Layout mode
                        {'layout': True},
                        # Character-level extraction
                        {}
                    ]
                    
                    page_text = ""
                    for strategy in strategies:
                        try:
                            if 'layout' in strategy:
                                page_text = page.extract_text(layout=True)
                            else:
                                page_text = page.extract_text(**strategy)
                            if page_text and len(page_text.strip()) > 0:
                                break
                        except Exception:
                            continue
                    
                    if page_text:
                        text += page_text + "\n"
                        
            return text
        except Exception as e:
            logger.error(f"Advanced pdfplumber extraction failed for {pdf_path}: {e}")
            return ""

    def extract_text_pypdf2(self, pdf_path: Path) -> str:
        """PyPDF2 text extraction"""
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
                        logger.warning(f"Failed to extract page text with PyPDF2: {e}")
                        continue
            return text
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed for {pdf_path}: {e}")
            return ""

    def extract_text_pymupdf(self, pdf_path: Path) -> str:
        """PyMuPDF (fitz) text extraction"""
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

    def extract_text_character_level(self, pdf_path: Path) -> str:
        """Character-level extraction using pdfplumber"""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    chars = page.chars
                    if chars:
                        # Sort characters by position (top to bottom, left to right)
                        sorted_chars = sorted(chars, key=lambda x: (x['top'], x['x0']))
                        page_text = ''.join([char['text'] for char in sorted_chars])
                        text += page_text + "\n"
            return text
        except Exception as e:
            logger.error(f"Character-level extraction failed for {pdf_path}: {e}")
            return ""

    def analyze_pdf_structure(self, pdf_path: Path) -> Dict[str, Any]:
        """Analyze PDF structure and metadata"""
        analysis = {
            'pages': 0,
            'has_text': False,
            'has_images': False,
            'is_scanned': False,
            'encoding_issues': False,
            'metadata': {},
            'page_sizes': [],
            'extraction_methods_success': {}
        }
        
        try:
            # Basic structure analysis
            with pdfplumber.open(pdf_path) as pdf:
                analysis['pages'] = len(pdf.pages)
                analysis['metadata'] = pdf.metadata or {}
                
                for page in pdf.pages:
                    analysis['page_sizes'].append({
                        'width': page.width,
                        'height': page.height
                    })
                    
                    # Check for text content
                    if page.extract_text():
                        analysis['has_text'] = True
                    
                    # Check for images
                    if page.images:
                        analysis['has_images'] = True
                        
            # Test different extraction methods
            methods = {
                'pdfplumber_basic': self.extract_text_pdfplumber_basic,
                'pdfplumber_advanced': self.extract_text_pdfplumber_advanced,
                'pypdf2': self.extract_text_pypdf2,
                'pymupdf': self.extract_text_pymupdf,
                'character_level': self.extract_text_character_level,
            }
            
            for method_name, method_func in methods.items():
                try:
                    extracted_text = method_func(pdf_path)
                    analysis['extraction_methods_success'][method_name] = {
                        'success': bool(extracted_text and len(extracted_text.strip()) > 0),
                        'text_length': len(extracted_text) if extracted_text else 0,
                        'sample_text': extracted_text[:200] if extracted_text else ""
                    }
                except Exception as e:
                    analysis['extraction_methods_success'][method_name] = {
                        'success': False,
                        'error': str(e)
                    }
            
            # Determine if PDF is likely scanned
            text_methods_successful = sum(1 for method in analysis['extraction_methods_success'].values() 
                                        if method.get('success', False))
            analysis['is_scanned'] = text_methods_successful == 0 and analysis['has_images']
            
        except Exception as e:
            logger.error(f"Structure analysis failed for {pdf_path}: {e}")
            analysis['error'] = str(e)
        
        return analysis

    def extract_candidates_from_text(self, text: str, municipality: str) -> List[Dict[str, Any]]:
        """Extract candidate information from text using patterns"""
        candidates = []
        
        if not text:
            return candidates
        
        # Clean and normalize text
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        text = text.replace('\n', ' ').replace('\r', ' ')
        
        # Look for candidates using various patterns
        for pattern in self.candidate_patterns['name_dni']:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                candidate = {}
                
                if len(match.groups()) >= 2:
                    if pattern.startswith(r'(\d'):  # DNI first pattern
                        candidate['dni'] = match.group(1).strip()
                        candidate['nombre_completo'] = match.group(2).strip()
                    else:  # Name first pattern
                        candidate['nombre_completo'] = match.group(1).strip()
                        candidate['dni'] = match.group(2).strip()
                    
                    # Clean candidate name
                    candidate['nombre_completo'] = re.sub(r'\s+', ' ', candidate['nombre_completo'].strip())
                    candidate['nombre_completo'] = candidate['nombre_completo'].title()
                    
                    # Add municipality
                    candidate['municipio'] = municipality
                    
                    # Try to find party/category context around the match
                    context_start = max(0, match.start() - 200)
                    context_end = min(len(text), match.end() + 200)
                    context = text[context_start:context_end]
                    
                    # Extract party information
                    for party_pattern in self.candidate_patterns['party_patterns']:
                        party_match = re.search(party_pattern, context, re.IGNORECASE)
                        if party_match:
                            candidate['partido'] = party_match.group(1).strip()
                            break
                    
                    # Extract category information
                    for cat_pattern in self.candidate_patterns['category_patterns']:
                        cat_match = re.search(cat_pattern, context, re.IGNORECASE)
                        if cat_match:
                            candidate['categoria'] = cat_match.group(0).strip()
                            break
                    
                    if candidate not in candidates:
                        candidates.append(candidate)
        
        # Also try to find standalone DNIs and names
        dni_matches = re.findall(r'\b(\d{7,8})\b', text)
        name_matches = re.findall(r'\b([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]{10,50})\b', text)
        
        # Store additional patterns found
        additional_info = {
            'dni_numbers_found': dni_matches,
            'potential_names': name_matches,
            'party_mentions': [],
            'category_mentions': []
        }
        
        # Find party mentions
        for party_pattern in self.candidate_patterns['party_patterns']:
            matches = re.findall(party_pattern, text, re.IGNORECASE)
            additional_info['party_mentions'].extend(matches)
        
        # Find category mentions
        for cat_pattern in self.candidate_patterns['category_patterns']:
            matches = re.findall(cat_pattern, text, re.IGNORECASE)
            additional_info['category_mentions'].extend(matches)
        
        return candidates, additional_info

    def create_specialized_extractor(self, municipality: str, text: str, structure_analysis: Dict) -> List[Dict[str, Any]]:
        """Create a specialized extractor for each municipality based on its unique patterns"""
        candidates = []
        
        # Specialized patterns for each municipality
        specialized_patterns = {
            'ESTACION TORRENT': {
                'patterns': [
                    r'INTENDENTE[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                    r'CONCEJAL[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                ],
                'context_keywords': ['TORRENT', 'ESTACION', 'MUNICIPAL']
            },
            'PALMAR GRANDE': {
                'patterns': [
                    r'EJECUTIVO[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                    r'DELIBERANTE[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                ],
                'context_keywords': ['PALMAR', 'GRANDE']
            },
            'RAMADA PASO': {
                'patterns': [
                    r'CANDIDATO[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                    r'LISTA[:\s]*\d+[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                ],
                'context_keywords': ['RAMADA', 'PASO']
            },
            'San Antonio Apipe Grande': {
                'patterns': [
                    r'SAN\s+ANTONIO[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                    r'APIPE[:\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\s,]+?)\s*DNI[:\s]*(\d{7,8})',
                ],
                'context_keywords': ['ANTONIO', 'APIPE', 'GRANDE']
            }
        }
        
        if municipality in specialized_patterns:
            spec_config = specialized_patterns[municipality]
            
            # Apply specialized patterns
            for pattern in spec_config['patterns']:
                matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    if len(match.groups()) >= 2:
                        candidate = {
                            'nombre_completo': match.group(1).strip().title(),
                            'dni': match.group(2).strip(),
                            'municipio': municipality,
                            'extraction_method': 'specialized_pattern'
                        }
                        if candidate not in candidates:
                            candidates.append(candidate)
        
        return candidates

    def analyze_single_pdf(self, pdf_filename: str) -> Dict[str, Any]:
        """Perform comprehensive analysis of a single PDF"""
        pdf_path = self.pdf_dir / pdf_filename
        municipality = pdf_filename.replace('_candidatos.pdf', '')
        
        logger.info(f"Analyzing {municipality}...")
        
        analysis_result = {
            'municipality': municipality,
            'pdf_path': str(pdf_path),
            'structure_analysis': {},
            'extraction_results': {},
            'candidates_found': [],
            'additional_patterns': {},
            'specialized_extraction': [],
            'recommendations': []
        }
        
        # Step 1: Structure Analysis
        analysis_result['structure_analysis'] = self.analyze_pdf_structure(pdf_path)
        
        # Step 2: Try all extraction methods
        extraction_methods = {
            'pdfplumber_basic': self.extract_text_pdfplumber_basic,
            'pdfplumber_advanced': self.extract_text_pdfplumber_advanced,
            'pypdf2': self.extract_text_pypdf2,
            'pymupdf': self.extract_text_pymupdf,
            'character_level': self.extract_text_character_level,
        }
        
        best_text = ""
        best_method = ""
        
        for method_name, method_func in extraction_methods.items():
            try:
                extracted_text = method_func(pdf_path)
                analysis_result['extraction_results'][method_name] = {
                    'success': bool(extracted_text and len(extracted_text.strip()) > 0),
                    'text_length': len(extracted_text) if extracted_text else 0,
                    'text_sample': extracted_text[:500] if extracted_text else "",
                    'full_text': extracted_text  # Store full text for pattern analysis
                }
                
                # Choose the best extraction method (most text)
                if len(extracted_text) > len(best_text):
                    best_text = extracted_text
                    best_method = method_name
                    
            except Exception as e:
                analysis_result['extraction_results'][method_name] = {
                    'success': False,
                    'error': str(e)
                }
        
        # Step 3: Extract candidates from best text
        if best_text:
            candidates, additional_info = self.extract_candidates_from_text(best_text, municipality)
            analysis_result['candidates_found'] = candidates
            analysis_result['additional_patterns'] = additional_info
            analysis_result['best_extraction_method'] = best_method
            
            # Step 4: Try specialized extraction
            specialized_candidates = self.create_specialized_extractor(
                municipality, best_text, analysis_result['structure_analysis']
            )
            analysis_result['specialized_extraction'] = specialized_candidates
        
        # Step 5: Generate recommendations
        recommendations = []
        
        if analysis_result['structure_analysis'].get('is_scanned'):
            recommendations.append("PDF appears to be scanned - consider OCR extraction")
        
        if not analysis_result['candidates_found'] and not analysis_result['specialized_extraction']:
            recommendations.append("No candidates found - may need manual pattern analysis")
        
        if analysis_result['structure_analysis'].get('has_images') and not best_text:
            recommendations.append("PDF contains images but no extractable text - likely requires OCR")
        
        success_methods = [method for method, result in analysis_result['extraction_results'].items() 
                          if result.get('success')]
        if not success_methods:
            recommendations.append("All text extraction methods failed - check PDF corruption")
        
        analysis_result['recommendations'] = recommendations
        
        return analysis_result

    def analyze_all_resistant_pdfs(self) -> Dict[str, Any]:
        """Analyze all 4 resistant PDF files"""
        logger.info("Starting comprehensive analysis of 4 resistant PDFs...")
        
        results = {
            'timestamp': str(Path(__file__).stat().st_mtime),
            'target_files': self.target_files,
            'analysis_results': {},
            'summary': {
                'total_candidates_found': 0,
                'successful_extractions': 0,
                'failed_extractions': 0,
                'methods_success_rate': {}
            }
        }
        
        for pdf_file in self.target_files:
            pdf_path = self.pdf_dir / pdf_file
            if pdf_path.exists():
                try:
                    analysis = self.analyze_single_pdf(pdf_file)
                    results['analysis_results'][pdf_file] = analysis
                    
                    # Update summary
                    candidates_count = len(analysis['candidates_found']) + len(analysis['specialized_extraction'])
                    results['summary']['total_candidates_found'] += candidates_count
                    
                    if candidates_count > 0:
                        results['summary']['successful_extractions'] += 1
                    else:
                        results['summary']['failed_extractions'] += 1
                        
                except Exception as e:
                    logger.error(f"Failed to analyze {pdf_file}: {e}")
                    results['analysis_results'][pdf_file] = {
                        'error': str(e),
                        'municipality': pdf_file.replace('_candidatos.pdf', '')
                    }
            else:
                logger.warning(f"PDF file not found: {pdf_path}")
                results['analysis_results'][pdf_file] = {
                    'error': 'File not found',
                    'municipality': pdf_file.replace('_candidatos.pdf', '')
                }
        
        # Calculate method success rates
        all_methods = set()
        method_successes = {}
        
        for analysis in results['analysis_results'].values():
            if 'extraction_results' in analysis:
                for method, result in analysis['extraction_results'].items():
                    all_methods.add(method)
                    if method not in method_successes:
                        method_successes[method] = {'success': 0, 'total': 0}
                    method_successes[method]['total'] += 1
                    if result.get('success'):
                        method_successes[method]['success'] += 1
        
        for method in all_methods:
            if method in method_successes:
                success_rate = method_successes[method]['success'] / method_successes[method]['total']
                results['summary']['methods_success_rate'][method] = {
                    'rate': success_rate,
                    'successes': method_successes[method]['success'],
                    'total': method_successes[method]['total']
                }
        
        return results

    def save_analysis_results(self, results: Dict[str, Any], output_file: str):
        """Save analysis results to JSON file"""
        output_path = Path(output_file)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info(f"Analysis results saved to {output_path}")

    def generate_extraction_code(self, results: Dict[str, Any]) -> str:
        """Generate specialized extraction code for each municipality"""
        code_template = '''
def extract_{municipality_safe}(pdf_path: str) -> List[Dict[str, Any]]:
    """Specialized extractor for {municipality}"""
    import pdfplumber
    import re
    
    candidates = []
    
    try:
        # Use best extraction method: {best_method}
        {extraction_code}
        
        if not text:
            return candidates
        
        # Apply specialized patterns
        patterns = {patterns}
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if len(match.groups()) >= 2:
                    candidate = {{
                        'nombre_completo': match.group(1).strip().title(),
                        'dni': match.group(2).strip(),
                        'municipio': '{municipality}',
                        'extraction_method': 'specialized_{municipality_safe}'
                    }}
                    if candidate not in candidates:
                        candidates.append(candidate)
        
        return candidates
    
    except Exception as e:
        print(f"Error extracting {municipality}: {{e}}")
        return []
'''
        
        generated_functions = []
        
        for pdf_file, analysis in results['analysis_results'].items():
            if 'error' in analysis:
                continue
                
            municipality = analysis['municipality']
            municipality_safe = municipality.replace(' ', '_').replace('-', '_').upper()
            
            best_method = analysis.get('best_extraction_method', 'pdfplumber_basic')
            
            # Generate extraction code based on best method
            if best_method == 'pdfplumber_basic':
                extraction_code = '''with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\\n"'''
            elif best_method == 'pdfplumber_advanced':
                extraction_code = '''with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text(x_tolerance=5, y_tolerance=5)
                if page_text:
                    text += page_text + "\\n"'''
            elif best_method == 'pypdf2':
                extraction_code = '''from PyPDF2 import PdfReader
        text = ""
        with open(pdf_path, 'rb') as file:
            reader = PdfReader(file)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\\n"'''
            else:
                extraction_code = '''with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\\n"'''
            
            # Generate patterns based on what was found
            patterns = [
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\\s,]+?)\\s*[-–—]\\s*DNI[:\\s]*(\\d{7,8})',
                r'([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\\s,]+?)\\s*DNI[:\\s]*(\\d{7,8})',
                r'INTENDENTE[:\\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\\s,]+?)\\s*DNI[:\\s]*(\\d{7,8})',
                r'CONCEJAL[:\\s]*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü\\s,]+?)\\s*DNI[:\\s]*(\\d{7,8})',
            ]
            
            function_code = code_template.format(
                municipality=municipality,
                municipality_safe=municipality_safe,
                best_method=best_method,
                extraction_code=extraction_code,
                patterns=patterns
            )
            
            generated_functions.append(function_code)
        
        return '\n\n'.join(generated_functions)


def main():
    """Main execution function"""
    pdf_dir = "/Users/guillermobusso/Desktop/elecciones/boletin oficial candidatos"
    
    analyzer = ResistantPDFAnalyzer(pdf_dir)
    
    # Perform comprehensive analysis
    results = analyzer.analyze_all_resistant_pdfs()
    
    # Save results
    analyzer.save_analysis_results(results, '/Users/guillermobusso/Desktop/elecciones/deep_analysis_resistant_pdfs_results.json')
    
    # Generate specialized extraction code
    extraction_code = analyzer.generate_extraction_code(results)
    
    # Save extraction code
    with open('/Users/guillermobusso/Desktop/elecciones/specialized_extractors_resistant_pdfs.py', 'w', encoding='utf-8') as f:
        f.write(f"""# Specialized Extractors for Resistant PDFs
# Generated by deep_analysis_resistant_pdfs.py

from typing import List, Dict, Any

{extraction_code}

def extract_all_resistant_municipalities():
    \"\"\"Extract candidates from all resistant municipalities\"\"\"
    import os
    
    pdf_dir = "/Users/guillermobusso/Desktop/elecciones/boletin oficial candidatos"
    all_candidates = []
    
    extractors = {{
        'ESTACION TORRENT_candidatos.pdf': extract_ESTACION_TORRENT,
        'PALMAR GRANDE_candidatos.pdf': extract_PALMAR_GRANDE,
        'RAMADA PASO_candidatos.pdf': extract_RAMADA_PASO,
        'San Antonio Apipe Grande_candidatos.pdf': extract_SAN_ANTONIO_APIPE_GRANDE,
    }}
    
    for pdf_file, extractor_func in extractors.items():
        pdf_path = os.path.join(pdf_dir, pdf_file)
        if os.path.exists(pdf_path):
            candidates = extractor_func(pdf_path)
            all_candidates.extend(candidates)
            print(f"{{pdf_file}}: {{len(candidates)}} candidates extracted")
    
    return all_candidates

if __name__ == "__main__":
    candidates = extract_all_resistant_municipalities()
    print(f"Total candidates extracted: {{len(candidates)}}")
    
    # Save results
    import json
    with open('/Users/guillermobusso/Desktop/elecciones/resistant_pdfs_candidates.json', 'w', encoding='utf-8') as f:
        json.dump(candidates, f, ensure_ascii=False, indent=2)
""")
    
    # Print summary
    print("\n" + "="*60)
    print("DEEP ANALYSIS SUMMARY")
    print("="*60)
    print(f"Total files analyzed: {len(results['target_files'])}")
    print(f"Successful extractions: {results['summary']['successful_extractions']}")
    print(f"Failed extractions: {results['summary']['failed_extractions']}")
    print(f"Total candidates found: {results['summary']['total_candidates_found']}")
    
    print("\nMethod Success Rates:")
    for method, stats in results['summary']['methods_success_rate'].items():
        print(f"  {method}: {stats['rate']:.2%} ({stats['successes']}/{stats['total']})")
    
    print(f"\nResults saved to:")
    print(f"  - Analysis: /Users/guillermobusso/Desktop/elecciones/deep_analysis_resistant_pdfs_results.json")
    print(f"  - Code: /Users/guillermobusso/Desktop/elecciones/specialized_extractors_resistant_pdfs.py")
    
    return results

if __name__ == "__main__":
    main()