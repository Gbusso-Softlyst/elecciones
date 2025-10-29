import sqlite3
import json
import re
from difflib import SequenceMatcher
from fuzzywuzzy import fuzz

def advanced_normalize_school_name(name):
    """Normalización avanzada para nombres de escuelas"""
    if not name:
        return ""
    
    # Convertir a mayúsculas
    name = name.upper()
    
    # Mapeo de equivalencias comunes
    equivalencias = {
        'POLIMODAL': 'SECUNDARIO',
        'COL. SEC.': 'COLEGIO SECUNDARIO',
        'COL.': 'COLEGIO',
        'ESC.': 'ESCUELA',
        'NORMAL SEC.': 'NORMAL SECUNDARIO',
        'ESC. NORMAL': 'ESCUELA NORMAL',
        'ESC. COMERCIAL': 'ESCUELA COMERCIAL',
        'ESC. TEC.': 'ESCUELA TECNICA',
        'ESC. TECNICA': 'ESCUELA TECNICA',
        'ESC. N. SUP.': 'ESCUELA NORMAL SUPERIOR',
        'CENTRO DE FORM. PROF.': 'CENTRO DE FORMACION PROFESIONAL',
        'U.O.C.R.A.': 'UOCRA',
        'PTE.': 'PRESIDENTE',
        'GRAL.': 'GENERAL',
        'DR.': 'DOCTOR',
        'PROF.': 'PROFESOR',
        'TTE.': 'TENIENTE',
        'CNEL.': 'CORONEL',
        'BRIG.': 'BRIGADIER'
    }
    
    # Aplicar equivalencias
    for original, reemplazo in equivalencias.items():
        name = name.replace(original, reemplazo)
    
    # Limpiar caracteres especiales pero mantener comillas para nombres propios
    name = re.sub(r'[^\w\s""]', ' ', name)
    name = re.sub(r'\s+', ' ', name)
    
    # Normalizar números de escuela más flexiblemente
    name = re.sub(r'ESCUELA\s+N[°º]?\s*(\d+)', r'ESCUELA \1', name)
    name = re.sub(r'ESC\s+N[°º]?\s*(\d+)', r'ESCUELA \1', name)
    
    # Remover palabras redundantes
    words_to_remove = ['Nº', 'NUMERO', 'DE LA', 'DEL']
    for word in words_to_remove:
        name = re.sub(rf'\b{word}\b', '', name)
    
    return re.sub(r'\s+', ' ', name).strip()

def extract_key_words(name):
    """Extrae palabras clave importantes del nombre"""
    name = advanced_normalize_school_name(name)
    
    # Extraer número de escuela
    number_match = re.search(r'ESCUELA\s+(\d+)', name)
    school_number = number_match.group(1) if number_match else None
    
    # Extraer nombre propio (entre comillas)
    proper_name_match = re.search(r'"([^"]+)"', name)
    proper_name = proper_name_match.group(1) if proper_name_match else None
    
    # Extraer tipo de institución
    institution_types = [
        'ESCUELA NORMAL', 'ESCUELA COMERCIAL', 'ESCUELA TECNICA',
        'COLEGIO SECUNDARIO', 'CENTRO DE FORMACION PROFESIONAL',
        'JIN', 'JARDIN DE INFANTES'
    ]
    
    institution_type = None
    for inst_type in institution_types:
        if inst_type in name:
            institution_type = inst_type
            break
    
    # Palabras clave adicionales
    keywords = []
    important_words = ['NORMAL', 'COMERCIAL', 'TECNICA', 'SECUNDARIO', 'SUPERIOR']
    for word in important_words:
        if word in name:
            keywords.append(word)
    
    return {
        'number': school_number,
        'proper_name': proper_name,
        'institution_type': institution_type,
        'keywords': keywords,
        'normalized': name
    }

def fuzzy_match_score(name1, name2):
    """Calcula múltiples métricas de similitud"""
    
    # Normalizar ambos nombres
    norm1 = advanced_normalize_school_name(name1)
    norm2 = advanced_normalize_school_name(name2)
    
    # Extraer características
    features1 = extract_key_words(name1)
    features2 = extract_key_words(name2)
    
    scores = []
    
    # 1. Similitud básica
    scores.append(fuzz.ratio(norm1, norm2) / 100)
    
    # 2. Similitud por tokens
    scores.append(fuzz.token_set_ratio(norm1, norm2) / 100)
    
    # 3. Similitud parcial
    scores.append(fuzz.partial_ratio(norm1, norm2) / 100)
    
    # 4. Bonus por número de escuela coincidente
    if features1['number'] and features2['number']:
        if features1['number'] == features2['number']:
            scores.append(1.0)  # Bonus alto
        else:
            scores.append(0.0)
    
    # 5. Bonus por nombre propio similar
    if features1['proper_name'] and features2['proper_name']:
        prop_similarity = fuzz.ratio(features1['proper_name'], features2['proper_name']) / 100
        if prop_similarity > 0.8:
            scores.append(prop_similarity)
    
    # 6. Bonus por tipo de institución
    if features1['institution_type'] and features2['institution_type']:
        if features1['institution_type'] == features2['institution_type']:
            scores.append(0.8)
    
    # 7. Similitud por palabras clave
    if features1['keywords'] and features2['keywords']:
        common_keywords = set(features1['keywords']) & set(features2['keywords'])
        if common_keywords:
            keyword_score = len(common_keywords) / max(len(features1['keywords']), len(features2['keywords']))
            scores.append(keyword_score)
    
    # Calcular score final (promedio ponderado)
    if scores:
        return sum(scores) / len(scores)
    else:
        return 0

def match_by_partial_name(db_school, geocoded_schools, threshold=0.6):
    """Busca matches por partes del nombre"""
    db_features = extract_key_words(db_school)
    best_match = None
    best_score = 0
    
    for geo_school in geocoded_schools:
        # Varios tipos de comparación
        score = fuzzy_match_score(db_school, geo_school['Nombre'])
        
        # Bonus adicional por nombre propio exacto
        if db_features['proper_name']:
            geo_features = extract_key_words(geo_school['Nombre'])
            if (geo_features['proper_name'] and 
                db_features['proper_name'] in geo_features['proper_name']):
                score += 0.2
        
        if score > best_score and score >= threshold:
            best_score = score
            best_match = geo_school
    
    return best_match, best_score

def improved_match_schools():
    """Versión mejorada del matching de escuelas"""
    
    # Cargar datos existentes
    conn = sqlite3.connect('elecciones_corrientes.db')
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT escuela FROM elecciones_data WHERE escuela IS NOT NULL")
    db_schools = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    with open('escuelas_corrientes_geocoded_ultra.json', 'r', encoding='utf-8') as f:
        geocoded_schools = json.load(f)
    
    # Cargar matches existentes
    try:
        with open('escuelas_elecciones_geocoded.json', 'r', encoding='utf-8') as f:
            existing_matches = json.load(f)
        matched_schools = {match['db_school_name'] for match in existing_matches}
    except:
        existing_matches = []
        matched_schools = set()
    
    print(f"Escuelas ya matcheadas: {len(matched_schools)}")
    
    # Procesar solo las no matcheadas
    unmatched_schools = [school for school in db_schools if school not in matched_schools]
    print(f"Escuelas pendientes de match: {len(unmatched_schools)}")
    
    new_matches = []
    
    for i, db_school in enumerate(unmatched_schools):
        print(f"Procesando {i+1}/{len(unmatched_schools)}: {db_school[:60]}...")
        
        # Intentar match con algoritmo mejorado
        best_match, score = match_by_partial_name(db_school, geocoded_schools, threshold=0.6)
        
        if best_match:
            match = {
                'db_school_name': db_school,
                'geocoded_school_name': best_match['Nombre'],
                'match_type': 'improved_fuzzy',
                'similarity': round(score, 3),
                'latitude': best_match['latitude'],
                'longitude': best_match['longitude'],
                'localidad': best_match['Localidad'],
                'domicilio': best_match['Domicilio'],
                'geocoded': best_match['geocoded']
            }
            new_matches.append(match)
            print(f"  ✅ Match encontrado: {best_match['Nombre'][:60]} (score: {score:.3f})")
        else:
            print(f"  ❌ Sin match")
    
    # Combinar matches existentes con nuevos
    all_matches = existing_matches + new_matches
    
    # Guardar resultado final
    with open('escuelas_elecciones_geocoded_improved.json', 'w', encoding='utf-8') as f:
        json.dump(all_matches, f, ensure_ascii=False, indent=2)
    
    print(f"\n🎉 RESULTADOS FINALES:")
    print(f"Matches totales: {len(all_matches)}")
    print(f"Nuevos matches encontrados: {len(new_matches)}")
    print(f"Tasa de éxito final: {len(all_matches)}/{len(db_schools)} ({len(all_matches)/len(db_schools)*100:.1f}%)")
    
    # Estadísticas por tipo
    match_types = {}
    for match in all_matches:
        match_type = match['match_type']
        match_types[match_type] = match_types.get(match_type, 0) + 1
    
    print("\nEstadísticas por tipo de match:")
    for match_type, count in match_types.items():
        print(f"  {match_type}: {count}")
    
    return all_matches

if __name__ == "__main__":
    # Verificar que fuzzywuzzy esté disponible
    try:
        import fuzzywuzzy
        improved_match_schools()
    except ImportError:
        print("Instalando fuzzywuzzy...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'fuzzywuzzy', 'python-levenshtein'])
        improved_match_schools()