import json
import time
import requests
import re
import sys

def clean_address(address):
    """Limpia y normaliza direcciones problemáticas"""
    if not address:
        return ""
    
    # Remover espacios extra
    address = re.sub(r'\s+', ' ', address.strip())
    
    # Normalizar rutas
    address = re.sub(r'RUTA\s+NACIONAL\s+(\d+)', r'RN \1', address, flags=re.IGNORECASE)
    address = re.sub(r'RUTA\s+PROVINCIAL\s+(\d+)', r'RP \1', address, flags=re.IGNORECASE)
    address = re.sub(r'RUTA\s+(\d+)', r'Ruta \1', address, flags=re.IGNORECASE)
    
    # Normalizar parajes
    address = re.sub(r'PARAJE\s+', '', address, flags=re.IGNORECASE)
    
    # Remover descripciones largas
    if len(address) > 100:
        # Extraer parte más relevante (antes de "cerca de", "yendo a", etc.)
        patterns = [r'cerca de.*', r'yendo a.*', r'hacia.*', r'C\.A\.P\..*']
        for pattern in patterns:
            address = re.sub(pattern, '', address, flags=re.IGNORECASE)
    
    return address.strip()

def geocode_with_multiple_strategies(address, localidad, provincia="Corrientes"):
    """Prueba múltiples estrategias de geocodificación"""
    
    strategies = [
        # Estrategia 1: Dirección completa original
        f"{address}, {localidad}, {provincia}, Argentina",
        
        # Estrategia 2: Solo localidad + provincia (para direcciones rurales)
        f"{localidad}, {provincia}, Argentina",
        
        # Estrategia 3: Dirección limpia
        f"{clean_address(address)}, {localidad}, {provincia}, Argentina",
        
        # Estrategia 4: Solo localidad (más general)
        f"{localidad}, Argentina",
    ]
    
    headers = {'User-Agent': 'SchoolGeocoder/1.0'}
    
    for i, search_address in enumerate(strategies):
        try:
            params = {
                'q': search_address,
                'format': 'json',
                'limit': 1,
                'countrycodes': 'ar'
            }
            
            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params=params,
                headers=headers,
                timeout=5
            )
            response.raise_for_status()
            data = response.json()
            
            if data and len(data) > 0:
                result = data[0]
                return {
                    'lat': float(result['lat']),
                    'lon': float(result['lon']),
                    'display_name': result['display_name'],
                    'strategy_used': i + 1,
                    'search_query': search_address
                }
            
            # Pausa corta entre intentos
            time.sleep(0.2)
            
        except Exception as e:
            continue
    
    return None

def geocode_improved_batch(start_index=0, batch_size=50):
    """Versión mejorada del geocoding en lotes"""
    
    # Cargar datos de escuelas
    with open('escuelas_corrientes.json', 'r', encoding='utf-8') as file:
        schools = json.load(file)
    
    # Cargar progreso previo si existe
    try:
        with open('escuelas_corrientes_geocoded_improved.json', 'r', encoding='utf-8') as file:
            geocoded_schools = json.load(file)
    except FileNotFoundError:
        geocoded_schools = []
    
    total_schools = len(schools)
    end_index = min(start_index + batch_size, total_schools)
    
    print(f"Procesando lote mejorado {start_index+1}-{end_index} de {total_schools} escuelas...")
    
    strategy_stats = {1: 0, 2: 0, 3: 0, 4: 0}
    
    for i in range(start_index, end_index):
        school = schools[i]
        print(f"Procesando {i+1}/{total_schools}: {school['Nombre'][:50]}...")
        
        # Geocodificar con múltiples estrategias
        location = geocode_with_multiple_strategies(
            school['Domicilio'].strip(),
            school['Localidad']
        )
        
        # Agregar coordenadas al objeto escuela
        school_with_coords = school.copy()
        if location:
            school_with_coords['latitude'] = location['lat']
            school_with_coords['longitude'] = location['lon']
            school_with_coords['geocoded_address'] = location['display_name']
            school_with_coords['geocoded'] = True
            school_with_coords['strategy_used'] = location['strategy_used']
            school_with_coords['search_query'] = location['search_query']
            strategy_stats[location['strategy_used']] += 1
        else:
            school_with_coords['latitude'] = None
            school_with_coords['longitude'] = None
            school_with_coords['geocoded_address'] = None
            school_with_coords['geocoded'] = False
            school_with_coords['strategy_used'] = None
            school_with_coords['search_query'] = None
        
        if len(geocoded_schools) <= i:
            geocoded_schools.append(school_with_coords)
        else:
            geocoded_schools[i] = school_with_coords
        
        # Pausa para respetar límites de la API
        time.sleep(0.7)
    
    # Guardar resultado
    with open('escuelas_corrientes_geocoded_improved.json', 'w', encoding='utf-8') as output_file:
        json.dump(geocoded_schools, output_file, ensure_ascii=False, indent=2)
    
    # Estadísticas
    geocoded_count = sum(1 for school in geocoded_schools if school.get('geocoded', False))
    processed = len(geocoded_schools)
    
    print(f"\nLote completado!")
    print(f"Procesadas hasta ahora: {processed}/{total_schools}")
    print(f"Geocodificadas exitosamente: {geocoded_count}")
    print(f"Tasa de éxito: {(geocoded_count / processed * 100):.1f}%")
    print(f"\nEstrategias usadas en este lote:")
    for strategy, count in strategy_stats.items():
        if count > 0:
            print(f"  Estrategia {strategy}: {count} éxitos")
    
    if processed < total_schools:
        print(f"\nPara continuar ejecuta: python geocode_improved.py {processed}")
    else:
        print("\n¡Geocoding mejorado completado!")

if __name__ == "__main__":
    start_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    geocode_improved_batch(start_idx, batch_size)