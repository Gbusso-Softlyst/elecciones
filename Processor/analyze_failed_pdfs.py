#!/usr/bin/env python3
"""
Analyze failed PDF extractions to understand text patterns.
Focus on municipalities: BONPLAND, GOYA, SANTO TOME, Capital, BELLA VISTA, SALADAS, EMPEDRADO, ALVEAR, CARLOS PELLEGRINI
"""

import pdfplumber
import re
import json
from pathlib import Path

# Target municipalities that failed extraction
FAILED_MUNICIPALITIES = [
    "BONPLAND", "GOYA", "SANTO TOME", "Capital", "BELLA VISTA", 
    "SALADAS", "EMPEDRADO", "ALVEAR", "CARLOS PELLEGRINI"
]

def extract_text_with_plumber(pdf_path):
    """Extract text using pdfplumber with detailed structure analysis"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            all_text = ""
            pages_info = []
            
            for page_num, page in enumerate(pdf.pages):
                # Extract text
                page_text = page.extract_text()
                if page_text:
                    all_text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
                
                # Extract tables if any
                tables = page.extract_tables()
                if tables:
                    for table_num, table in enumerate(tables):
                        all_text += f"\n--- TABLE {table_num + 1} ON PAGE {page_num + 1} ---\n"
                        for row in table:
                            if row:
                                all_text += " | ".join([str(cell) if cell else "" for cell in row]) + "\n"
                
                # Get page dimensions and text objects for structure analysis
                page_info = {
                    'page_number': page_num + 1,
                    'width': page.width,
                    'height': page.height,
                    'text_objects_count': len(page.chars) if hasattr(page, 'chars') else 0,
                    'has_tables': len(tables) > 0,
                    'table_count': len(tables)
                }
                pages_info.append(page_info)
            
            return all_text, pages_info
    except Exception as e:
        return f"Error extracting from {pdf_path}: {str(e)}", []

def analyze_text_patterns(text, municipality):
    """Analyze text for candidate information patterns"""
    patterns_found = {
        'municipality': municipality,
        'raw_text_length': len(text),
        'lines_count': len(text.split('\n')),
        'patterns': {}
    }
    
    # Common patterns to look for
    pattern_searches = {
        'dni_numbers': r'\b\d{7,8}\b',  # 7-8 digit numbers (typical DNI)
        'name_patterns': r'[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)+',  # Capitalized names
        'party_keywords': r'(?i)\b(?:partido|alianza|frente|unión|lista|movimiento)\b',
        'positions': r'(?i)\b(?:intendente|concejal|consejero|presidente|vicepresidente|secretario)\b',
        'electoral_terms': r'(?i)\b(?:candidato|suplente|titular|lista|boleta|elección)\b',
        'numbers_in_sequence': r'\b\d+\b',
        'uppercase_words': r'\b[A-ZÁÉÍÓÚÑ]{2,}\b',
        'email_patterns': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'phone_patterns': r'\b(?:\+54|0)?\s?(?:\d{2,4})?\s?\d{6,8}\b'
    }
    
    for pattern_name, pattern in pattern_searches.items():
        matches = re.findall(pattern, text)
        patterns_found['patterns'][pattern_name] = {
            'count': len(matches),
            'unique_matches': list(set(matches))[:20]  # Limit to first 20 unique matches
        }
    
    # Look for structured data indicators
    lines = text.split('\n')
    structured_indicators = {
        'table_like_lines': 0,
        'lines_with_numbers': 0,
        'lines_with_capitals': 0,
        'blank_lines': 0,
        'very_long_lines': 0,
        'sample_structured_lines': []
    }
    
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            structured_indicators['blank_lines'] += 1
            continue
            
        if len(line) > 100:
            structured_indicators['very_long_lines'] += 1
            
        if '|' in line or '\t' in line or len(line.split()) > 5:
            structured_indicators['table_like_lines'] += 1
            if len(structured_indicators['sample_structured_lines']) < 10:
                structured_indicators['sample_structured_lines'].append(f"Line {i+1}: {line[:100]}...")
                
        if re.search(r'\d', line):
            structured_indicators['lines_with_numbers'] += 1
            
        if re.search(r'[A-ZÁÉÍÓÚÑ]', line):
            structured_indicators['lines_with_capitals'] += 1
    
    patterns_found['structure_analysis'] = structured_indicators
    
    return patterns_found

def find_candidate_like_patterns(text):
    """Look for patterns that might indicate candidate information"""
    candidate_patterns = []
    
    lines = text.split('\n')
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue
            
        # Look for lines that might contain candidate info
        # Pattern 1: Line with name-like structure and numbers
        if re.search(r'[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+.*\d{7,8}', line):
            candidate_patterns.append({
                'type': 'name_with_dni',
                'line_number': i + 1,
                'content': line,
                'confidence': 'high'
            })
            
        # Pattern 2: Lines with multiple capitalized words
        capitalized_words = re.findall(r'\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b', line)
        if len(capitalized_words) >= 2:
            candidate_patterns.append({
                'type': 'multiple_names',
                'line_number': i + 1,
                'content': line,
                'names_found': capitalized_words,
                'confidence': 'medium'
            })
            
        # Pattern 3: Lines with electoral terms
        if re.search(r'(?i)\b(?:candidato|intendente|concejal|lista)\b', line):
            candidate_patterns.append({
                'type': 'electoral_context',
                'line_number': i + 1,
                'content': line,
                'confidence': 'medium'
            })
    
    return candidate_patterns[:50]  # Limit to first 50 patterns

def main():
    pdf_dir = Path("boletin oficial candidatos")
    analysis_results = {}
    
    for municipality in FAILED_MUNICIPALITIES:
        # Handle the Capital case (PDF is named "Capital_candidatos.pdf")
        pdf_name = f"{municipality}_candidatos.pdf"
        pdf_path = pdf_dir / pdf_name
        
        if not pdf_path.exists():
            print(f"PDF not found: {pdf_path}")
            continue
            
        print(f"\nAnalyzing {municipality}...")
        
        # Extract text
        text, pages_info = extract_text_with_plumber(pdf_path)
        
        if text.startswith("Error"):
            analysis_results[municipality] = {
                'error': text,
                'status': 'failed'
            }
            continue
        
        # Analyze patterns
        pattern_analysis = analyze_text_patterns(text, municipality)
        candidate_patterns = find_candidate_like_patterns(text)
        
        # Store results
        analysis_results[municipality] = {
            'status': 'success',
            'pages_info': pages_info,
            'pattern_analysis': pattern_analysis,
            'candidate_patterns': candidate_patterns,
            'sample_text': text[:2000] + "..." if len(text) > 2000 else text,
            'full_text_preview': {
                'first_500_chars': text[:500],
                'last_500_chars': text[-500:] if len(text) > 500 else text
            }
        }
        
        # Save individual text file for manual inspection
        text_file = Path(f"analysis_{municipality}_raw_text.txt")
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(f"=== RAW TEXT ANALYSIS FOR {municipality} ===\n\n")
            f.write(text)
    
    # Save comprehensive analysis
    with open('failed_pdfs_comprehensive_analysis.json', 'w', encoding='utf-8') as f:
        json.dump(analysis_results, f, indent=2, ensure_ascii=False)
    
    # Create summary report
    create_summary_report(analysis_results)
    
    print(f"\nAnalysis complete! Results saved to:")
    print("- failed_pdfs_comprehensive_analysis.json")
    print("- failed_pdfs_analysis_summary.txt")
    print("- Individual text files: analysis_[MUNICIPALITY]_raw_text.txt")

def create_summary_report(results):
    """Create a human-readable summary report"""
    with open('failed_pdfs_analysis_summary.txt', 'w', encoding='utf-8') as f:
        f.write("=== FAILED PDF ANALYSIS SUMMARY ===\n\n")
        
        for municipality, data in results.items():
            f.write(f"\n{'='*60}\n")
            f.write(f"MUNICIPALITY: {municipality}\n")
            f.write(f"{'='*60}\n")
            
            if data.get('status') == 'failed':
                f.write(f"STATUS: EXTRACTION FAILED\n")
                f.write(f"ERROR: {data.get('error', 'Unknown error')}\n")
                continue
                
            f.write(f"STATUS: EXTRACTION SUCCESSFUL\n")
            
            # Pages info
            pages_info = data.get('pages_info', [])
            f.write(f"PAGES: {len(pages_info)}\n")
            for page in pages_info:
                f.write(f"  Page {page['page_number']}: {page['width']}x{page['height']}, "
                       f"text objects: {page['text_objects_count']}, "
                       f"tables: {page['table_count']}\n")
            
            # Pattern analysis
            pattern_data = data.get('pattern_analysis', {})
            f.write(f"\nTEXT STATISTICS:\n")
            f.write(f"  Total characters: {pattern_data.get('raw_text_length', 0)}\n")
            f.write(f"  Total lines: {pattern_data.get('lines_count', 0)}\n")
            
            patterns = pattern_data.get('patterns', {})
            f.write(f"\nPATTERNS FOUND:\n")
            for pattern_name, pattern_info in patterns.items():
                count = pattern_info.get('count', 0)
                if count > 0:
                    f.write(f"  {pattern_name}: {count} matches\n")
                    unique_matches = pattern_info.get('unique_matches', [])
                    if unique_matches:
                        f.write(f"    Examples: {', '.join(map(str, unique_matches[:5]))}\n")
            
            # Structure analysis
            structure = pattern_data.get('structure_analysis', {})
            f.write(f"\nSTRUCTURE ANALYSIS:\n")
            f.write(f"  Table-like lines: {structure.get('table_like_lines', 0)}\n")
            f.write(f"  Lines with numbers: {structure.get('lines_with_numbers', 0)}\n")
            f.write(f"  Lines with capitals: {structure.get('lines_with_capitals', 0)}\n")
            f.write(f"  Blank lines: {structure.get('blank_lines', 0)}\n")
            
            # Candidate patterns
            candidate_patterns = data.get('candidate_patterns', [])
            f.write(f"\nCANDIDATE-LIKE PATTERNS: {len(candidate_patterns)}\n")
            high_confidence = [p for p in candidate_patterns if p.get('confidence') == 'high']
            if high_confidence:
                f.write(f"  High confidence patterns: {len(high_confidence)}\n")
                for pattern in high_confidence[:5]:  # Show first 5
                    f.write(f"    Line {pattern['line_number']}: {pattern['content'][:100]}...\n")
            
            # Sample text
            f.write(f"\nSAMPLE TEXT (first 500 chars):\n")
            sample = data.get('full_text_preview', {}).get('first_500_chars', '')
            f.write(f"{sample}\n")
            
            f.write(f"\n{'-'*40}\n")

if __name__ == "__main__":
    main()