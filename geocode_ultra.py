import json
import time
import requests
import re
import sys

# Base de datos manual de coordenadas para localidades problemáticas de Corrientes
MANUAL_COORDINATES = {
    'CEBOLLAS': (-27.5833, -58.8333),  # Aproximada
    'MARIA CARAPE': (-28.1667, -58.4167),  # Aproximada  
    'ESTANCIA LA CAUTIVA': (-28.5, -58.7),  # Aproximada
    'RINCON DE TUNAS': (-27.8, -58.6),  # Aproximada
    'DESMOCHADO': (-27.4833, -58.8667),
    'LOMAS NORTE': (-27.5, -58.9),
    'SARANDI': (-27.45, -58.85),
    'JUAN DIAZ': (-27.6, -58.7),
    'MUCHAS ISLAS': (-28.412364, -58.8002789),  # Ya conocida
    'COLONIA 3 DE ABRIL': (-27.4, -58.85),
}

# Departamentos de Corrientes y sus coordenadas centrales
DEPARTAMENTO_COORDS = {
    'CAPITAL': (-27.4668, -58.8344),
    'BELLA VISTA': (-28.45, -58.95),
    'BERÓN DE ASTRADA': (-27.55, -57.55),
    'CONCEPCIÓN': (-28.39, -57.87),
    'CURUZÚ CUATIÁ': (-29.79, -58.05),
    'EMPEDRADO': (-27.95, -58.8),
    'ESQUINA': (-30.01, -59.53),
    'GENERAL ALVEAR': (-29.13, -56.55),
    'GENERAL PAZ': (-29.12, -58.55),
    'GOYA': (-29.14, -59.26),
    'ITATÍ': (-27.27, -58.24),
    'ITUZAINGÓ': (-27.59, -56.68),
    'LAVALLE': (-29.37, -58.85),
    'MBURUCUYÁ': (-28.02, -58.23),
    'MERCEDES': (-29.18, -58.07),
    'MONTE CASEROS': (-30.25, -57.64),
    'PASO DE LOS LIBRES': (-29.71, -57.09),
    'SALADAS': (-28.25, -58.62),
    'SAN COSME': (-27.32, -58.56),
    'SAN LUIS DEL PALMAR': (-27.32, -58.56),
    'SAN MARTÍN': (-28.02, -58.73),
    'SAN MIGUEL': (-27.99, -57.61),
    'SAN ROQUE': (-28.57, -58.72),
    'SANTO TOMÉ': (-28.55, -56.04),
}

def get_departamento_from_localidad(localidad):
    """Mapea localidades a departamentos basado en conocimiento geográfico"""
    mapping = {
        'CEBOLLAS': 'BELLA VISTA',
        'MARIA CARAPE': 'BELLA VISTA', 
        'ESTANCIA LA CAUTIVA': 'BELLA VISTA',
        'RINCON DE TUNAS': 'BELLA VISTA',
        'DESMOCHADO': 'BELLA VISTA',
        'LOMAS NORTE': 'BELLA VISTA',
        'SARANDI': 'BELLA VISTA',
        'JUAN DIAZ': 'BELLA VISTA',
        'MUCHAS ISLAS': 'BELLA VISTA',
        'COLONIA 3 DE ABRIL': 'BELLA VISTA',
    }
    return mapping.get(localidad.upper())

def clean_address_ultra(address):
    """Versión ultra mejorada de limpieza de direcciones"""
    if not address:
        return ""
    
    address = re.sub(r'\s+', ' ', address.strip())
    
    # Normalizar rutas con más variaciones
    address = re.sub(r'RUTA\s+N[AÚ]?CIONAL\s+(\d+)', r'RN \1', address, flags=re.IGNORECASE)
    address = re.sub(r'RUTA\s+PROVINCIAL\s+(\d+)', r'RP \1', address, flags=re.IGNORECASE)
    address = re.sub(r'RUTA\s+N[°º]?\s*(\d+)', r'Ruta \1', address, flags=re.IGNORECASE)
    
    # Normalizar secciones
    address = re.sub(r'(\d+)[°º]\s*SECCI[ÓO]N', r'\1ª Sección', address, flags=re.IGNORECASE)
    address = re.sub(r'(\d+)[AÁª]\s*SECCI[ÓO]N', r'\1ª Sección', address, flags=re.IGNORECASE)
    
    # Remover paraje redundante
    address = re.sub(r'PARAJE\s*-?\s*', '', address, flags=re.IGNORECASE)
    
    # Limpiar descripciones complejas
    problematic_patterns = [
        r'cerca de.*', r'yendo a.*', r'hacia.*', r'C\.A\.P\..*',
        r'de las cuatro bocas.*', r'km \d+.*'
    ]
    for pattern in problematic_patterns:
        address = re.sub(pattern, '', address, flags=re.IGNORECASE)
    
    return address.strip()

def geocode_with_ultra_strategies(address, localidad, provincia="Corrientes"):
    """Estrategias ultra mejoradas con múltiples APIs y fallbacks"""
    
    # Estrategia 0: Coordenadas manuales
    if localidad.upper() in MANUAL_COORDINATES:
        coords = MANUAL_COORDINATES[localidad.upper()]
        return {
            'lat': coords[0],
            'lon': coords[1],
            'display_name': f"{localidad}, Corrientes, Argentina (Manual)",
            'strategy_used': 0,
            'search_query': 'Manual coordinates'
        }
    
    strategies = [
        # Estrategia 1: Dirección completa original
        f"{address}, {localidad}, {provincia}, Argentina",
        
        # Estrategia 2: Solo localidad + provincia
        f"{localidad}, {provincia}, Argentina",
        
        # Estrategia 3: Dirección ultra limpia
        f"{clean_address_ultra(address)}, {localidad}, {provincia}, Argentina",
        
        # Estrategia 4: Localidad + departamento
        f"{localidad}, {get_departamento_from_localidad(localidad) or provincia}, Argentina",
        
        # Estrategia 5: Solo localidad
        f"{localidad}, Argentina",
        
        # Estrategia 6: Búsqueda por departamento si todo falla
        f"{get_departamento_from_localidad(localidad) or provincia}, Argentina",
    ]
    
    headers = {'User-Agent': 'SchoolGeocoder/2.0'}
    
    for i, search_address in enumerate(strategies):
        if not search_address or search_address == ", Argentina":
            continue
            
        try:
            # Nominatim con parámetros optimizados
            params = {
                'q': search_address,
                'format': 'json',
                'limit': 3,  # Más resultados para elegir
                'countrycodes': 'ar',
                'addressdetails': 1,
                'extratags': 1
            }
            
            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params=params,
                headers=headers,
                timeout=8
            )
            response.raise_for_status()
            data = response.json()
            
            if data and len(data) > 0:
                # Preferir resultados que mencionen Corrientes
                best_result = None
                for result in data:
                    if 'corrientes' in result.get('display_name', '').lower():
                        best_result = result
                        break
                
                if not best_result:
                    best_result = data[0]
                
                return {
                    'lat': float(best_result['lat']),
                    'lon': float(best_result['lon']),
                    'display_name': best_result['display_name'],
                    'strategy_used': i + 1,
                    'search_query': search_address
                }
            
            time.sleep(0.3)
            
        except Exception as e:
            continue
    
    # Estrategia final: Usar coordenadas del departamento
    dept = get_departamento_from_localidad(localidad)
    if dept and dept in DEPARTAMENTO_COORDS:
        coords = DEPARTAMENTO_COORDS[dept]
        return {
            'lat': coords[0],
            'lon': coords[1],
            'display_name': f"{dept}, Corrientes, Argentina (Departamento aprox.)",
            'strategy_used': 99,
            'search_query': f'Departamento {dept} fallback'
        }
    
    return None

def geocode_ultra_batch(start_index=0, batch_size=50):
    """Versión ultra mejorada del geocoding"""
    
    with open('escuelas_corrientes.json', 'r', encoding='utf-8') as file:
        schools = json.load(file)
    
    try:
        with open('escuelas_corrientes_geocoded_ultra.json', 'r', encoding='utf-8') as file:
            geocoded_schools = json.load(file)
    except FileNotFoundError:
        geocoded_schools = []
    
    total_schools = len(schools)
    end_index = min(start_index + batch_size, total_schools)
    
    print(f"Procesando lote ULTRA {start_index+1}-{end_index} de {total_schools} escuelas...")
    
    strategy_stats = {}
    
    for i in range(start_index, end_index):
        school = schools[i]
        print(f"Procesando {i+1}/{total_schools}: {school['Nombre'][:50]}...")
        
        location = geocode_with_ultra_strategies(
            school['Domicilio'].strip(),
            school['Localidad']
        )
        
        school_with_coords = school.copy()
        if location:
            school_with_coords['latitude'] = location['lat']
            school_with_coords['longitude'] = location['lon']
            school_with_coords['geocoded_address'] = location['display_name']
            school_with_coords['geocoded'] = True
            school_with_coords['strategy_used'] = location['strategy_used']
            school_with_coords['search_query'] = location['search_query']
            
            strategy = location['strategy_used']
            strategy_stats[strategy] = strategy_stats.get(strategy, 0) + 1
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
        
        time.sleep(0.8)
    
    with open('escuelas_corrientes_geocoded_ultra.json', 'w', encoding='utf-8') as output_file:
        json.dump(geocoded_schools, output_file, ensure_ascii=False, indent=2)
    
    geocoded_count = sum(1 for school in geocoded_schools if school.get('geocoded', False))
    processed = len(geocoded_schools)
    
    print(f"\nLote ULTRA completado!")
    print(f"Procesadas hasta ahora: {processed}/{total_schools}")
    print(f"Geocodificadas exitosamente: {geocoded_count}")
    print(f"Tasa de éxito: {(geocoded_count / processed * 100):.1f}%")
    print(f"\nEstrategias usadas en este lote:")
    for strategy, count in sorted(strategy_stats.items()):
        strategy_name = {
            0: "Manual coordinates",
            1: "Dirección completa",
            2: "Localidad + provincia", 
            3: "Dirección ultra limpia",
            4: "Localidad + departamento",
            5: "Solo localidad",
            6: "Solo departamento",
            99: "Fallback departamento"
        }.get(strategy, f"Estrategia {strategy}")
        print(f"  {strategy_name}: {count} éxitos")
    
    if processed < total_schools:
        print(f"\nPara continuar ejecuta: python geocode_ultra.py {processed}")
    else:
        print("\n¡Geocoding ULTRA completado!")

if __name__ == "__main__":
    start_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    geocode_ultra_batch(start_idx, batch_size)