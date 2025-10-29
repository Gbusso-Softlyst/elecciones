import sqlite3
import json
import re
from difflib import SequenceMatcher

def normalize_school_name(name):
    """Normaliza nombres de escuelas para mejor matching"""
    if not name:
        return ""
    
    # Convertir a mayúsculas
    name = name.upper()
    
    # Remover caracteres especiales y espacios extra
    name = re.sub(r'[^\w\s]', ' ', name)
    name = re.sub(r'\s+', ' ', name)
    
    # Normalizar números de escuela
    name = re.sub(r'ESCUELA\s+N[°º]?\s*(\d+)', r'ESCUELA \1', name)
    name = re.sub(r'ESC\s+N[°º]?\s*(\d+)', r'ESCUELA \1', name)
    
    # Normalizar palabras comunes
    name = re.sub(r'\bNº\b', '', name)
    name = re.sub(r'\bNUMERO\b', '', name)
    
    return name.strip()

def similarity(a, b):
    """Calcula similitud entre dos strings"""
    return SequenceMatcher(None, a, b).ratio()

def extract_school_number(name):
    """Extrae el número de escuela si existe"""
    match = re.search(r'ESCUELA\s+(\d+)', name.upper())
    return match.group(1) if match else None

def match_schools():
    """Coteja escuelas de la base de datos con el archivo geocodificado"""
    
    # Conectar a la base de datos
    print("Conectando a elecciones_corrientes.db...")
    conn = sqlite3.connect('elecciones_corrientes.db')
    cursor = conn.cursor()
    
    # Obtener estructura de la tabla
    cursor.execute("PRAGMA table_info(elecciones_data)")
    columns = cursor.fetchall()
    print("Columnas en elecciones_data:")
    for col in columns:
        print(f"  - {col[1]} ({col[2]})")
    
    # Extraer escuelas únicas de la base de datos
    print("\nExtrayendo escuelas de la base de datos...")
    cursor.execute("SELECT DISTINCT escuela FROM elecciones_data WHERE escuela IS NOT NULL")
    db_schools = [row[0] for row in cursor.fetchall()]
    print(f"Encontradas {len(db_schools)} escuelas únicas en la base de datos")
    
    conn.close()
    
    # Cargar archivo geocodificado
    print("Cargando archivo geocodificado...")
    with open('escuelas_corrientes_geocoded_ultra.json', 'r', encoding='utf-8') as f:
        geocoded_schools = json.load(f)
    print(f"Cargadas {len(geocoded_schools)} escuelas geocodificadas")
    
    # Preparar datos para matching
    print("\nNormalizando nombres de escuelas...")
    db_schools_normalized = {}
    for school in db_schools:
        normalized = normalize_school_name(school)
        db_schools_normalized[normalized] = school
    
    geocoded_normalized = {}
    for school in geocoded_schools:
        normalized = normalize_school_name(school['Nombre'])
        geocoded_normalized[normalized] = school
    
    # Realizar matching
    print("Realizando matching de escuelas...")
    matches = []
    matched_db_schools = set()
    
    # Matching exacto por nombre normalizado
    for norm_name, db_school in db_schools_normalized.items():
        if norm_name in geocoded_normalized:
            geocoded_school = geocoded_normalized[norm_name]
            matches.append({
                'db_school_name': db_school,
                'geocoded_school_name': geocoded_school['Nombre'],
                'match_type': 'exact_normalized',
                'similarity': 1.0,
                'latitude': geocoded_school['latitude'],
                'longitude': geocoded_school['longitude'],
                'localidad': geocoded_school['Localidad'],
                'domicilio': geocoded_school['Domicilio'],
                'geocoded': geocoded_school['geocoded']
            })
            matched_db_schools.add(db_school)
    
    # Matching por número de escuela
    unmatched_db = [s for s in db_schools if s not in matched_db_schools]
    for db_school in unmatched_db:
        db_number = extract_school_number(db_school)
        if db_number:
            for geocoded_school in geocoded_schools:
                geo_number = extract_school_number(geocoded_school['Nombre'])
                if geo_number == db_number:
                    matches.append({
                        'db_school_name': db_school,
                        'geocoded_school_name': geocoded_school['Nombre'],
                        'match_type': 'school_number',
                        'similarity': 0.9,
                        'latitude': geocoded_school['latitude'],
                        'longitude': geocoded_school['longitude'],
                        'localidad': geocoded_school['Localidad'],
                        'domicilio': geocoded_school['Domicilio'],
                        'geocoded': geocoded_school['geocoded']
                    })
                    matched_db_schools.add(db_school)
                    break
    
    # Matching por similitud alta
    unmatched_db = [s for s in db_schools if s not in matched_db_schools]
    for db_school in unmatched_db:
        best_match = None
        best_similarity = 0
        
        for geocoded_school in geocoded_schools:
            sim = similarity(
                normalize_school_name(db_school),
                normalize_school_name(geocoded_school['Nombre'])
            )
            
            if sim > best_similarity and sim >= 0.8:
                best_similarity = sim
                best_match = geocoded_school
        
        if best_match:
            matches.append({
                'db_school_name': db_school,
                'geocoded_school_name': best_match['Nombre'],
                'match_type': 'similarity',
                'similarity': best_similarity,
                'latitude': best_match['latitude'],
                'longitude': best_match['longitude'],
                'localidad': best_match['Localidad'],
                'domicilio': best_match['Domicilio'],
                'geocoded': best_match['geocoded']
            })
            matched_db_schools.add(db_school)
    
    # Guardar resultados
    print(f"\nMatching completado!")
    print(f"Matches encontrados: {len(matches)}")
    print(f"Escuelas de BD sin match: {len(db_schools) - len(matches)}")
    
    # Guardar archivo JSON con matches
    with open('escuelas_elecciones_geocoded.json', 'w', encoding='utf-8') as f:
        json.dump(matches, f, ensure_ascii=False, indent=2)
    
    # Mostrar estadísticas por tipo de match
    match_types = {}
    for match in matches:
        match_type = match['match_type']
        match_types[match_type] = match_types.get(match_type, 0) + 1
    
    print("\nEstadísticas por tipo de match:")
    for match_type, count in match_types.items():
        print(f"  {match_type}: {count}")
    
    # Mostrar escuelas no encontradas
    unmatched = [s for s in db_schools if s not in matched_db_schools]
    if unmatched:
        print(f"\nEscuelas de BD sin match ({len(unmatched)}):")
        for school in unmatched[:10]:  # Mostrar solo las primeras 10
            print(f"  - {school}")
        if len(unmatched) > 10:
            print(f"  ... y {len(unmatched) - 10} más")
    
    return matches

if __name__ == "__main__":
    matches = match_schools()