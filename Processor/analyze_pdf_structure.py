#!/usr/bin/env python3
"""
Script para analizar la estructura de los PDFs de candidatos
"""

import os
import pdfplumber
from pathlib import Path

def analyze_pdf_structure(pdf_path, show_full_text=False):
    """Analiza la estructura de un PDF específico"""
    
    print(f"🔍 ANALIZANDO: {os.path.basename(pdf_path)}")
    print("=" * 60)
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"📄 Total de páginas: {len(pdf.pages)}")
            
            full_text = ""
            
            for page_num, page in enumerate(pdf.pages, 1):
                print(f"\n📋 PÁGINA {page_num}:")
                print("-" * 30)
                
                # Extraer texto de la página
                text = page.extract_text()
                if text:
                    full_text += f"\n--- PÁGINA {page_num} ---\n" + text
                    
                    # Mostrar primeras líneas de cada página
                    lines = text.split('\n')[:10]  # Primeras 10 líneas
                    for i, line in enumerate(lines, 1):
                        if line.strip():
                            print(f"  {i:2d}: {line.strip()[:80]}")
                    
                    if len(text.split('\n')) > 10:
                        print(f"     ... (+{len(text.split('\n')) - 10} líneas más)")
                else:
                    print("  ⚠️  No se pudo extraer texto de esta página")
                
                # Extraer tablas si existen
                tables = page.extract_tables()
                if tables:
                    print(f"  📊 Tablas encontradas: {len(tables)}")
                    for i, table in enumerate(tables):
                        print(f"    Tabla {i+1}: {len(table)} filas x {len(table[0]) if table else 0} columnas")
                        if table:
                            # Mostrar primera fila como ejemplo
                            print(f"    Ejemplo: {table[0][:3]}...")
            
            if show_full_text:
                print(f"\n📝 TEXTO COMPLETO:")
                print("=" * 40)
                print(full_text[:2000])  # Mostrar primeros 2000 caracteres
                if len(full_text) > 2000:
                    print("\n... (texto truncado)")
            
            return full_text
            
    except Exception as e:
        print(f"❌ Error analizando PDF: {e}")
        return None

def find_patterns_in_text(text):
    """Busca patrones comunes en el texto"""
    
    if not text:
        return
    
    print(f"\n🔍 ANÁLISIS DE PATRONES")
    print("=" * 30)
    
    import re
    
    # Buscar patrones comunes
    patterns = {
        'DNI': r'(?:DNI|D\.N\.I\.)[:\s]*(\d{7,8})',
        'Nombres en mayúsculas': r'\b[A-ZÁÉÍÓÚÑ]{3,}\s+[A-ZÁÉÍÓÚÑ]{3,}',
        'Números de orden': r'^\s*(\d+)[º°]',
        'Categorías': r'(?:GOBERNADOR|INTENDENTE|CONCEJAL|SENADOR|DIPUTADO)',
        'Partidos': r'(?:PARTIDO|LISTA|AGRUPACIÓN)[:\s]+([A-ZÁÉÍÓÚÑ\s]+)',
        'Edad': r'(\d{2})\s*años',
        'Profesión': r'(?:PROFESIÓN|PROF\.)[:\s]*([^\n]+)',
        'Domicilio': r'(?:DOMICILIO|DOM\.)[:\s]*([^\n]+)'
    }
    
    for pattern_name, pattern in patterns.items():
        matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
        if matches:
            print(f"📌 {pattern_name}: {len(matches)} coincidencias")
            # Mostrar algunos ejemplos
            for i, match in enumerate(matches[:3]):
                if isinstance(match, tuple):
                    match = ' | '.join(match)
                print(f"   • {match}")
            if len(matches) > 3:
                print(f"   ... y {len(matches) - 3} más")
        else:
            print(f"❌ {pattern_name}: No encontrado")

def analyze_sample_pdfs():
    """Analiza algunos PDFs de muestra"""
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ No se encontró la carpeta: {pdf_folder}")
        return
    
    pdf_files = list(pdf_folder.glob("*.pdf"))[:5]  # Solo los primeros 5
    
    print(f"🚀 ANÁLISIS DE ESTRUCTURA DE PDFs")
    print("=" * 50)
    print(f"📁 Analizando {len(pdf_files)} archivos de muestra\n")
    
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"\n{'='*80}")
        print(f"ARCHIVO {i}/{len(pdf_files)}")
        print(f"{'='*80}")
        
        # Analizar estructura
        text = analyze_pdf_structure(pdf_file)
        
        # Buscar patrones
        if text:
            find_patterns_in_text(text)
        
        # Guardar texto completo para el primer archivo
        if i == 1 and text:
            with open(f"sample_pdf_text_{pdf_file.stem}.txt", 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"\n💾 Texto completo guardado en: sample_pdf_text_{pdf_file.stem}.txt")
        
        input("\n⏸️  Presiona Enter para continuar al siguiente archivo...")

def main():
    """Función principal"""
    print("🗳️  ANALIZADOR DE ESTRUCTURA DE PDFs")
    print("=" * 45)
    
    try:
        analyze_sample_pdfs()
        print(f"\n✅ Análisis completado")
        print(f"💡 Usa los patrones encontrados para mejorar la extracción")
        
    except KeyboardInterrupt:
        print(f"\n⏹️  Análisis interrumpido por el usuario")
    except Exception as e:
        print(f"❌ Error durante el análisis: {e}")

if __name__ == "__main__":
    main()