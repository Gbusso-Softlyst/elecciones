#!/usr/bin/env python3
"""
Analizador de formatos de PDFs fallidos para crear extractores específicos
"""

import pdfplumber
import re
from pathlib import Path

def analyze_pdf_format(pdf_path):
    """Analiza el formato específico de un PDF"""
    
    municipio = pdf_path.stem.replace('_candidatos', '')
    print(f"\n{'='*60}")
    print(f"📄 ANALIZANDO: {municipio}")
    print(f"{'='*60}")
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        
        print(f"📊 Texto: {len(full_text):,} caracteres")
        
        # Dividir por resoluciones
        resolutions = re.split(r'\*EXP\s+-\s+\d+/\d+\*', full_text)
        if len(resolutions) > 1:
            resolutions = resolutions[1:]
        
        print(f"🗂️  Resoluciones: {len(resolutions)}")
        
        if not resolutions:
            print("❌ No se encontraron resoluciones")
            return None
        
        # Analizar primera resolución
        resolution = resolutions[0]
        print(f"\n📋 PRIMERA RESOLUCIÓN ({len(resolution)} caracteres):")
        
        # Mostrar muestra del inicio
        print(f"--- INICIO (primeros 500 caracteres) ---")
        print(resolution[:500])
        print(f"--- FIN MUESTRA ---")
        
        # Buscar sección RESUELVO
        resuelvo_match = re.search(r'RESUELVO:(.*?)(?=Regístrese|Firmado|$)', resolution, re.IGNORECASE | re.DOTALL)
        if resuelvo_match:
            resuelvo_text = resuelvo_match.group(1)
            print(f"\n✅ SECCIÓN RESUELVO ({len(resuelvo_text)} caracteres):")
            print(f"--- RESUELVO (primeros 600 caracteres) ---")
            print(resuelvo_text[:600])
            print(f"--- FIN RESUELVO ---")
            
            # Detectar formato específico
            format_info = detect_format(resuelvo_text, municipio)
            return format_info
        else:
            print(f"\n❌ No se encontró sección RESUELVO")
            return None
            
    except Exception as e:
        print(f"💥 Error: {e}")
        return None

def detect_format(resuelvo_text, municipio):
    """Detecta el formato específico del texto RESUELVO"""
    
    format_info = {
        "municipio": municipio,
        "party_patterns": [],
        "dni_patterns": [],
        "candidate_patterns": [],
        "format_type": "unknown"
    }
    
    # 1. Detectar patrones de partido
    party_tests = [
        (r'ALIANZA\s+"([^"]+)"\s+para', "ALIANZA_QUOTED_PARA"),
        (r'por\s+la\s+ALIANZA\s+"([^"]+)"', "POR_LA_ALIANZA_QUOTED"),
        (r'ALIANZA\s+"([^"]+)"', "ALIANZA_QUOTED"),
        (r'por\s+la\s+Alianza\s+"([^"]+)"', "POR_LA_ALIANZA_MIXED"),
        (r'ALIANZA\s+([A-ZÁÉÍÓÚÑ\s]+?)\s+para', "ALIANZA_UNQUOTED"),
        (r'"([^"]+)"\s+para\s+las\s+elecciones', "QUOTED_PARA_ELECCIONES"),
    ]
    
    for pattern, name in party_tests:
        matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
        if matches:
            format_info["party_patterns"].append((name, matches))
    
    # 2. Detectar patrones de DNI
    dni_tests = [
        (r'M\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})', "MI_N_DOTS"),
        (r'M\.I\.\s+N[°º]\s+(\d{2}\.\d{3}\.\d{3})', "MI_N_DEGREES"),
        (r'D\.N\.I\.\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})', "DNI_N_DOTS"),
        (r'D\.N\.I\.\s+N[°º]\s+(\d{2}\.\d{3}\.\d{3})', "DNI_N_DEGREES"),
        (r'DNI\s+N\.º\s+(\d{2}\.\d{3}\.\d{3})', "DNI_SIMPLE"),
        (r'D\.N\.I\.\s+N[°º]\s*(\d{2}\.\d{3}\.\d{3})', "DNI_NO_SPACE"),
    ]
    
    for pattern, name in dni_tests:
        matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
        if matches:
            format_info["dni_patterns"].append((name, len(matches)))
    
    # 3. Detectar patrones de candidatos
    candidate_tests = [
        (r'categoría\s+de\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+)', "CATEGORIA_DE_INTENDENTE_A"),
        (r'categoría\s+de\s+INTENDENTE\s+al\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,]+)', "CATEGORIA_DE_INTENDENTE_AL_SR"),
        (r'INTENDENTE\s+al?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,]+)', "INTENDENTE_AL_SR"),
        (r'para\s+INTENDENTE\s+a\s+([A-ZÁÉÍÓÚÑ\s,]+)', "PARA_INTENDENTE_A"),
        (r'para\s+la\s+categoría\s+de\s+INTENDENTE\s+a\s+la?\s+S[ra]\.\s+([A-ZÁÉÍÓÚÑ\s,]+)', "PARA_CATEGORIA_INTENDENTE_A_SRA"),
    ]
    
    for pattern, name in candidate_tests:
        matches = re.findall(pattern, resuelvo_text, re.IGNORECASE)
        if matches:
            format_info["candidate_patterns"].append((name, matches))
    
    # 4. Clasificar formato general
    if format_info["party_patterns"] and format_info["dni_patterns"] and format_info["candidate_patterns"]:
        # Determinar formato principal basado en patrones encontrados
        dni_types = [p[0] for p in format_info["dni_patterns"]]
        party_types = [p[0] for p in format_info["party_patterns"]]
        candidate_types = [p[0] for p in format_info["candidate_patterns"]]
        
        if "MI_N_DOTS" in dni_types or "MI_N_DEGREES" in dni_types:
            format_info["format_type"] = "BONPLAND_STYLE"
        elif "DNI_N_DOTS" in dni_types or "DNI_N_DEGREES" in dni_types:
            format_info["format_type"] = "STANDARD_DNI_STYLE"
        elif "DNI_SIMPLE" in dni_types:
            format_info["format_type"] = "SIMPLE_DNI_STYLE"
        else:
            format_info["format_type"] = "CUSTOM_STYLE"
    
    print(f"\n🔍 FORMATO DETECTADO:")
    print(f"   Tipo: {format_info['format_type']}")
    print(f"   Patrones de partido: {len(format_info['party_patterns'])}")
    print(f"   Patrones de DNI: {len(format_info['dni_patterns'])}")
    print(f"   Patrones de candidatos: {len(format_info['candidate_patterns'])}")
    
    if format_info["party_patterns"]:
        print(f"   🎯 Partidos encontrados:")
        for pattern_name, matches in format_info["party_patterns"]:
            print(f"      {pattern_name}: {matches[:2]}")
    
    if format_info["dni_patterns"]:
        print(f"   🆔 DNIs por tipo:")
        for pattern_name, count in format_info["dni_patterns"]:
            print(f"      {pattern_name}: {count} DNIs")
    
    return format_info

def main():
    """Función principal"""
    print("🔍 ANALIZADOR DE FORMATOS DE PDFs FALLIDOS")
    print("=" * 60)
    
    pdf_folder = Path("boletin oficial candidatos")
    
    if not pdf_folder.exists():
        print(f"❌ Carpeta no encontrada")
        return
    
    # Lista de municipios fallidos a analizar
    failed_municipalities = [
        "9 DE JULIO", "ALVEAR", "BELLA VISTA", "BONPLAND", "Beron De Astrada",
        "CARLOS PELLEGRINI", "CAROLINA (COLONIA CAROLINA)", "COLONIA LIBERTAD", 
        "COLONIA LIEBIG", "Caa Cati", "Capital", "EMPEDRADO", "ESTACION TORRENT",
        "GARAVI", "GARRUCHOS", "GOBERNADOR MARTINEZ", "GOBERNADOR VIRASORO",
        "GOYA", "MANTILLA", "MARIANO I. LOZA", "MBURUCUYA", "MOCORETA",
        "PALMAR GRANDE", "PARADA PUCHETA", "PUEBLO LIBERTADOR", "Provincia",
        "RAMADA PASO", "SALADAS", "SAN CARLOS", "SAN COSME", "SAN ISIDRO",
        "SAN LORENZO", "SAN LUIS DEL PALMAR", "SAN MIGUEL", "SAN ROQUE",
        "SANTA ANA DE LOS GUÁCARAS", "SANTA LUCIA", "SANTA ROSA", "SANTO TOME",
        "SAUCE", "San Antonio Apipe Grande", "TABAY", "TAPEBICUA", "TATACUA",
        "TRES DE ABRIL", "YAPEYU", "YATAY TI CALLE"
    ]
    
    # Analizar una muestra representativa
    sample_municipalities = [
        "BONPLAND", "GOYA", "Capital", "SANTO TOME", "MERCEDES", 
        "PASO DE LOS LIBRES", "ALVEAR", "BELLA VISTA", "EMPEDRADO",
        "SAN CARLOS", "SANTA ROSA", "SAUCE"
    ]
    
    print(f"🧪 Analizando muestra de {len(sample_municipalities)} municipios fallidos")
    
    format_results = {}
    
    for municipio in sample_municipalities:
        # Buscar archivo PDF correspondiente
        pdf_files = list(pdf_folder.glob(f"{municipio}_candidatos.pdf"))
        if not pdf_files:
            # Buscar variaciones
            pdf_files = list(pdf_folder.glob(f"*{municipio.split()[0]}*_candidatos.pdf"))
        
        if pdf_files:
            format_info = analyze_pdf_format(pdf_files[0])
            if format_info:
                format_results[municipio] = format_info
        else:
            print(f"\n❌ No se encontró PDF para {municipio}")
    
    # Resumen de formatos encontrados
    print(f"\n{'='*60}")
    print(f"📊 RESUMEN DE FORMATOS DETECTADOS")
    print(f"{'='*60}")
    
    format_types = {}
    for municipio, info in format_results.items():
        format_type = info["format_type"]
        if format_type not in format_types:
            format_types[format_type] = []
        format_types[format_type].append(municipio)
    
    for format_type, municipios in format_types.items():
        print(f"\n🎯 {format_type}: {len(municipios)} municipios")
        for municipio in municipios:
            print(f"   • {municipio}")
    
    print(f"\n💡 PRÓXIMO PASO: Crear {len(format_types)} extractores especializados")
    
    return format_results

if __name__ == "__main__":
    main()