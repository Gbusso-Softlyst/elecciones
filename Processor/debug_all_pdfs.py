#!/usr/bin/env python3
"""
Script para depurar diferentes formatos de PDFs
Analiza varios PDFs para encontrar patrones comunes
"""

import pdfplumber
import re
from pathlib import Path

def debug_pdf_structure(pdf_path):
    """Analiza la estructura de un PDF específico"""
    
    print(f"\n📄 ANALIZANDO: {pdf_path.name}")
    print("=" * 60)
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        
        print(f"📊 Texto extraído: {len(full_text):,} caracteres")
        
        # Dividir por resoluciones
        resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', full_text)
        if len(resolutions) > 1:
            resolutions = resolutions[1:]
        
        print(f"🗂️  Resoluciones: {len(resolutions)}")
        
        # Analizar primera resolución en detalle
        if resolutions and len(resolutions) > 0:
            resolution = resolutions[0]
            print(f"\n📋 PRIMERA RESOLUCIÓN ({len(resolution)} caracteres):")
            print(f"--- INICIO ---")
            print(resolution[:800])
            print(f"--- FIN MUESTRA ---")
            
            # Buscar sección RESUELVO
            resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution, re.IGNORECASE | re.DOTALL)
            if resuelvo_match:
                resuelvo_text = resuelvo_match.group(1)
                print(f"\n✅ RESUELVO encontrado ({len(resuelvo_text)} caracteres)")
                print(f"--- RESUELVO INICIO ---")
                print(resuelvo_text[:500])
                print(f"--- RESUELVO FIN ---")
                
                # Buscar patrones de partidos
                party_patterns = [
                    r'ALIANZA\s+"([^"]+)"\s+para\s+las\s+elecciones',
                    r'por\s+la\s+ALIANZA\s+"([^"]+)"\s+para',
                    r'ALIANZA\s+"([^"]+)"',
                    r'"([^"]+)"\s+para\s+las\s+elecciones'
                ]
                
                print(f"\n🔍 BÚSQUEDA DE PARTIDOS:")
                for i, pattern in enumerate(party_patterns, 1):
                    matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
                    if matches:
                        print(f"   Patrón {i}: ✅ {matches}")
                    else:
                        print(f"   Patrón {i}: ❌")
                
                # Buscar DNIs
                dni_matches = re.findall(r'M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})', resuelvo_text, re.IGNORECASE)
                print(f"\n🆔 DNIs encontrados: {len(dni_matches)}")
                if dni_matches:
                    print(f"   Muestra: {dni_matches[:5]}")
                
                # Buscar patrones de candidatos
                print(f"\n👤 BÚSQUEDA DE CANDIDATOS:")
                
                # INTENDENTE
                intendente_patterns = [
                    r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.',
                    r'INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.',
                    r'para\s+INTENDENTE\s+a?\s*([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.'
                ]
                
                for i, pattern in enumerate(intendente_patterns, 1):
                    matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
                    if matches:
                        print(f"   INTENDENTE Patrón {i}: ✅ {matches}")
                    else:
                        print(f"   INTENDENTE Patrón {i}: ❌")
                
                # VICEINTENDENTE
                vice_patterns = [
                    r'categoría\s+de\s+VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.',
                    r'VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.',
                    r'para\s+VICEINTENDENTE\s+a?\s*([A-ZÁÉÍÓÚÑ\s,]+?)\s+M\.I\.'
                ]
                
                for i, pattern in enumerate(vice_patterns, 1):
                    matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
                    if matches:
                        print(f"   VICEINTENDENTE Patrón {i}: ✅ {matches}")
                    else:
                        print(f"   VICEINTENDENTE Patrón {i}: ❌")
            else:
                print(f"\n❌ No se encontró sección RESUELVO")
        else:
            print(f"\n❌ No se encontraron resoluciones")
            
    except Exception as e:
        print(f"💥 Error: {e}")

def main():
    """Función principal"""
    print("🔍 DEPURADOR DE PDFs - ANÁLISIS MASIVO")
    print("=" * 60)
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return
    
    pdf_files = sorted(list(pdf_folder.glob("*.pdf")))
    
    print(f"📁 Encontrados {len(pdf_files)} PDFs")
    print(f"🧪 Analizando muestra de diferentes municipios...")
    
    # Analizar una muestra diversa de PDFs
    sample_files = [
        "BONPLAND_candidatos.pdf",
        "GOYA_candidatos.pdf", 
        "Capital_candidatos.pdf",
        "MERCEDES_candidatos.pdf",
        "PASO DE LOS LIBRES_candidatos.pdf",
        "SANTO TOME_candidatos.pdf",
        "ITUZAINGO_candidatos.pdf",
        "CURUZU CUATIA_candidatos.pdf"
    ]
    
    for sample_file in sample_files:
        pdf_path = pdf_folder / sample_file
        if pdf_path.exists():
            debug_pdf_structure(pdf_path)
        else:
            print(f"\n❌ No se encontró: {sample_file}")
    
    print(f"\n🏁 ANÁLISIS COMPLETADO")
    print(f"💡 Revisar patrones encontrados para ajustar extracción")

if __name__ == "__main__":
    main()