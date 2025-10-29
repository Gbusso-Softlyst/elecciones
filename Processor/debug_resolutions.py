#!/usr/bin/env python3
"""
Script para depurar la estructura de resoluciones
"""

import pdfplumber
import re
from pathlib import Path

def debug_resolution_structure():
    """Depura la estructura de las resoluciones"""
    
    pdf_path = Path("boletin oficial candidatos/BONPLAND_candidatos.pdf")
    if not pdf_path.exists():
        print("❌ PDF no encontrado")
        return
    
    # Extraer texto
    with pdfplumber.open(pdf_path) as pdf:
        full_text = ""
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
    
    print(f"📊 Texto total: {len(full_text):,} caracteres")
    
    # Dividir por resoluciones
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', full_text)
    print(f"🗂️  Resoluciones: {len(resolutions)}")
    
    if len(resolutions) > 1:
        resolutions = resolutions[1:]  # Remover primera parte
    
    print(f"🔍 Analizando primeras 3 resoluciones:")
    
    for i, resolution in enumerate(resolutions[:3], 1):
        print(f"\n{'='*50}")
        print(f"📋 RESOLUCIÓN {i} ({len(resolution)} caracteres)")
        print(f"{'='*50}")
        
        # Mostrar primeros 500 caracteres
        print("📝 INICIO:")
        print(resolution[:500])
        print("...")
        
        # Buscar patrones de partido
        party_patterns = [
            r'ALIANZA\s+"([^"]+)"',
            r'"([^"]+)"\s+S/\s+RECONOCIMIENTO',
            r'por\s+la\s+ALIANZA\s+"([^"]+)"'
        ]
        
        print(f"\n🎯 BÚSQUEDA DE PARTIDOS:")
        for j, pattern in enumerate(party_patterns, 1):
            matches = re.findall(pattern, resolution, re.IGNORECASE)
            if matches:
                print(f"   Patrón {j}: {matches}")
            else:
                print(f"   Patrón {j}: No encontrado")
        
        # Buscar sección RESUELVO
        resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution, re.IGNORECASE | re.DOTALL)
        if resuelvo_match:
            resuelvo_text = resuelvo_match.group(1)
            print(f"\n📋 SECCIÓN RESUELVO ({len(resuelvo_text)} caracteres):")
            print(resuelvo_text[:300])
            print("...")
            
            # Buscar candidatos en RESUELVO
            dni_matches = re.findall(r'M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})', resuelvo_text, re.IGNORECASE)
            if dni_matches:
                print(f"🆔 DNIs encontrados: {dni_matches}")
            else:
                print(f"❌ No se encontraron DNIs")
        else:
            print(f"❌ No se encontró sección RESUELVO")

def test_with_known_good_text():
    """Prueba con texto que sabemos que funciona"""
    
    # Usar el texto del archivo sample que sabemos que tiene los datos
    sample_file = "sample_pdf_text_BONPLAND_candidatos.txt"
    
    try:
        with open(sample_file, 'r', encoding='utf-8') as f:
            full_text = f.read()
    except FileNotFoundError:
        print(f"❌ No se encontró {sample_file}")
        return
    
    print(f"\n🧪 PRUEBA CON TEXTO CONOCIDO")
    print(f"📊 {len(full_text):,} caracteres")
    
    # Dividir por resoluciones
    resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', full_text)
    if len(resolutions) > 1:
        resolutions = resolutions[1:]
    
    print(f"🗂️  Resoluciones: {len(resolutions)}")
    
    for i, resolution in enumerate(resolutions[:2], 1):
        print(f"\n📋 Resolución {i}:")
        
        # Buscar partido
        party_match = re.search(r'ALIANZA\s+"([^"]+)"', resolution, re.IGNORECASE)
        if party_match:
            party = party_match.group(1)
            print(f"   ✅ Partido: {party}")
            
            # Buscar RESUELVO
            resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution, re.IGNORECASE | re.DOTALL)
            if resuelvo_match:
                resuelvo_text = resuelvo_match.group(1)
                print(f"   ✅ RESUELVO encontrado ({len(resuelvo_text)} caracteres)")
                
                # Contar candidatos
                dni_matches = re.findall(r'M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})', resuelvo_text)
                print(f"   🆔 DNIs: {len(dni_matches)}")
                
                # Buscar INTENDENTE específicamente
                intendente_match = re.search(r'INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N[°º.]+\s*(\d{2}\.\d{3}\.\d{3})', resuelvo_text, re.IGNORECASE)
                if intendente_match:
                    print(f"   ✅ INTENDENTE: {intendente_match.group(1).strip()}")
                else:
                    print(f"   ❌ INTENDENTE no encontrado")
            else:
                print(f"   ❌ RESUELVO no encontrado")
        else:
            print(f"   ❌ Partido no encontrado")

def main():
    """Función principal"""
    print("🐛 DEPURACIÓN DE ESTRUCTURA DE RESOLUCIONES")
    print("=" * 60)
    
    # 1. Depurar estructura del PDF
    debug_resolution_structure()
    
    # 2. Probar con texto conocido
    test_with_known_good_text()

if __name__ == "__main__":
    main()