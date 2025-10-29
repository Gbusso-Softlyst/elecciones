#!/usr/bin/env python3
"""
Script para depurar la extracción de candidatos
"""

import re
import pdfplumber
from pathlib import Path

def debug_extraction():
    """Depura la extracción con el texto real"""
    
    # Usar el texto guardado anteriormente
    text_file = "sample_pdf_text_BONPLAND_candidatos.txt"
    
    try:
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()
        
        print("🔍 DEPURANDO EXTRACCIÓN DE CANDIDATOS")
        print("=" * 50)
        
        # Dividir por resoluciones
        resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', text)
        if len(resolutions) > 1:
            resolutions = resolutions[1:]  # Remover la primera parte vacía
        
        print(f"📋 Resoluciones encontradas: {len(resolutions)}")
        
        # Analizar la primera resolución en detalle
        if resolutions:
            resolution = resolutions[0]
            print(f"\n📄 ANALIZANDO PRIMERA RESOLUCIÓN:")
            print("-" * 40)
            
            # Buscar la parte con candidatos
            lines = resolution.split('\n')
            candidate_section = ""
            capture = False
            
            for line in lines:
                if 'RESUELVO:' in line or 'para las elecciones del' in line:
                    capture = True
                
                if capture:
                    candidate_section += line + '\n'
                
                if 'Firmado electrónicamente' in line:
                    break
            
            print("🎯 SECCIÓN DE CANDIDATOS:")
            print(candidate_section[:1000])
            print("\n" + "=" * 50)
            
            # Probar diferentes patrones
            test_patterns = [
                (r'INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+)\s+M\.I\.\s+N\.º\s+(\d{7,8})', "INTENDENTE"),
                (r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+)\s+M\.I\.\s+N\.º\s+(\d{7,8})', "INTENDENTE V2"),
                (r'VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+)\s+M\.I\.\s+N\.º\s+(\d{7,8})', "VICEINTENDENTE"),
                (r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+)\s+M\.I\.\s+N[°º]\s+(\d{7,8})', "CONCEJALES"),
            ]
            
            for pattern, name in test_patterns:
                print(f"\n🔍 Probando patrón: {name}")
                matches = re.finditer(pattern, candidate_section, re.IGNORECASE)
                
                found = False
                for match in matches:
                    found = True
                    if name == "CONCEJALES":
                        print(f"   ✅ {match.group(1)}: {match.group(2).strip()} - DNI: {match.group(3)}")
                    else:
                        print(f"   ✅ {match.group(1).strip()} - DNI: {match.group(2)}")
                
                if not found:
                    print(f"   ❌ No encontrado")
        
        # Mostrar texto específico donde deberían estar los candidatos
        print(f"\n📝 BÚSQUEDA ESPECÍFICA EN TEXTO:")
        print("-" * 40)
        
        # Buscar líneas que contienen M.I. (Matrícula de Identidad)
        mi_lines = []
        for line in text.split('\n'):
            if 'M.I.' in line and re.search(r'\d{7,8}', line):
                mi_lines.append(line.strip())
        
        print(f"🆔 Líneas con M.I. encontradas ({len(mi_lines)}):")
        for line in mi_lines[:10]:  # Mostrar primeras 10
            print(f"   • {line}")
        if len(mi_lines) > 10:
            print(f"   ... y {len(mi_lines) - 10} más")
            
    except FileNotFoundError:
        print("❌ No se encontró el archivo de texto")
        
        # Extraer directamente del PDF
        print("🔄 Extrayendo directamente del PDF...")
        
        pdf_path = Path("boletin oficial candidatos/BONPLAND_candidatos.pdf")
        if pdf_path.exists():
            with pdfplumber.open(pdf_path) as pdf:
                full_text = ""
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
                
                # Guardar para análisis futuro
                with open("debug_text.txt", 'w', encoding='utf-8') as f:
                    f.write(full_text)
                
                print("💾 Texto guardado en debug_text.txt")
                
                # Buscar candidatos directamente
                lines_with_dni = []
                for line in full_text.split('\n'):
                    if 'M.I.' in line and re.search(r'\d{7,8}', line):
                        lines_with_dni.append(line.strip())
                
                print(f"\n🆔 Líneas con DNI encontradas: {len(lines_with_dni)}")
                for line in lines_with_dni:
                    print(f"   • {line}")

def test_improved_patterns():
    """Prueba patrones mejorados basados en el texto real"""
    
    # Texto de ejemplo extraído del PDF
    sample_text = """
    por la ALIANZA "NUEVA ALIANZA BONPLAND" para las elecciones del
    31/08/2025 para la categoría de INTENDENTE a ANTONIO CÉSAR
    HERRERA M.I. N.º 22.322.916; para la categoría de VICEINTENDENTE a
    LAUTARO GABRIEL HERRERA AVALOS M.I. N.º 39.194.568; para la categoría
    de CONCEJALES TITULARES a: 1) DAN EMMANUEL VERA M.I. N°
    33.845.302; 2) SILVIA BEATRIZ RIVELLI "COTITO" M.I. N.º 34.468.211; para la
    categoría de CONCEJALES SUPLENTES a: 1) GUILLERMO ADRIÁN
    RODRÍGUEZ M.I. N.º 33.723.680; 2) ANDREA VERÓNICA GRACES M.I. N.º
    37.050.426.
    """
    
    print(f"\n🧪 PROBANDO PATRONES MEJORADOS")
    print("=" * 40)
    
    # Patrones mejorados
    patterns = {
        'INTENDENTE': r'INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{7,8})',
        'VICEINTENDENTE': r'VICEINTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+M\.I\.\s+N\.º\s+(\d{7,8})',
        'CONCEJALES_TITULARES': r'CONCEJALES\s+TITULARES\s+a:\s+(.*?)(?=para\s+la\s+categoría\s+de\s+CONCEJALES\s+SUPLENTES)',
        'CONCEJALES_SUPLENTES': r'CONCEJALES\s+SUPLENTES\s+a:\s+(.*?)(?=\.|$)',
        'INDIVIDUAL_CONCEJAL': r'(\d+)\)\s*([A-ZÁÉÍÓÚÑ\s"]+?)\s+M\.I\.\s+N[°º]\s+(\d{7,8})'
    }
    
    for category, pattern in patterns.items():
        print(f"\n🔍 {category}:")
        matches = re.finditer(pattern, sample_text, re.IGNORECASE | re.DOTALL)
        
        found = False
        for match in matches:
            found = True
            if category == 'INDIVIDUAL_CONCEJAL':
                orden = match.group(1)
                nombre = match.group(2).strip()
                dni = match.group(3)
                print(f"   ✅ #{orden}: {nombre} - DNI: {dni}")
            elif 'CONCEJALES' in category and category != 'INDIVIDUAL_CONCEJAL':
                concejales_text = match.group(1)
                print(f"   📝 Texto de concejales: {concejales_text[:100]}...")
                
                # Buscar candidatos individuales dentro del texto
                individual_matches = re.finditer(patterns['INDIVIDUAL_CONCEJAL'], concejales_text, re.IGNORECASE)
                for individual_match in individual_matches:
                    orden = individual_match.group(1)
                    nombre = individual_match.group(2).strip()
                    dni = individual_match.group(3)
                    print(f"      ✅ #{orden}: {nombre} - DNI: {dni}")
            else:
                nombre = match.group(1).strip()
                dni = match.group(2)
                print(f"   ✅ {nombre} - DNI: {dni}")
        
        if not found:
            print(f"   ❌ No encontrado")

def main():
    """Función principal"""
    print("🐛 DEPURADOR DE EXTRACCIÓN DE CANDIDATOS")
    print("=" * 50)
    
    # Depurar con texto real
    debug_extraction()
    
    # Probar patrones mejorados
    test_improved_patterns()

if __name__ == "__main__":
    main()