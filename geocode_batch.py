import json
import time
import requests
import sys

def geocode_with_nominatim(address, localidad, provincia="Corrientes"):
    full_address = f"{address}, {localidad}, {provincia}, Argentina"
    url = f"https://nominatim.openstreetmap.org/search"
    
    params = {
        'q': full_address,
        'format': 'json',
        'limit': 1,
        'countrycodes': 'ar'
    }
    
    headers = {
        'User-Agent': 'SchoolGeocoder/1.0'
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        if data and len(data) > 0:
            result = data[0]
            return {
                'lat': float(result['lat']),
                'lon': float(result['lon']),
                'display_name': result['display_name']
            }
        else:
            return None
            
    except Exception as e:
        return None

def geocode_batch(start_index=0, batch_size=100):
    # Cargar datos de escuelas
    with open('escuelas_corrientes.json', 'r', encoding='utf-8') as file:
        schools = json.load(file)
    
    # Cargar progreso previo si existe
    try:
        with open('escuelas_corrientes_geocoded.json', 'r', encoding='utf-8') as file:
            geocoded_schools = json.load(file)
    except FileNotFoundError:
        geocoded_schools = []
    
    total_schools = len(schools)
    end_index = min(start_index + batch_size, total_schools)
    
    print(f"Procesando lote {start_index+1}-{end_index} de {total_schools} escuelas...")
    
    for i in range(start_index, end_index):
        school = schools[i]
        print(f"Procesando {i+1}/{total_schools}: {school['Nombre'][:50]}...")
        
        # Geocodificar
        location = geocode_with_nominatim(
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
        else:
            school_with_coords['latitude'] = None
            school_with_coords['longitude'] = None
            school_with_coords['geocoded_address'] = None
            school_with_coords['geocoded'] = False
        
        if len(geocoded_schools) <= i:
            geocoded_schools.append(school_with_coords)
        else:
            geocoded_schools[i] = school_with_coords
        
        # Pausa para respetar límites de la API
        time.sleep(0.5)
    
    # Guardar resultado
    with open('escuelas_corrientes_geocoded.json', 'w', encoding='utf-8') as output_file:
        json.dump(geocoded_schools, output_file, ensure_ascii=False, indent=2)
    
    # Estadísticas
    geocoded_count = sum(1 for school in geocoded_schools if school.get('geocoded', False))
    processed = len(geocoded_schools)
    
    print(f"\nLote completado!")
    print(f"Procesadas hasta ahora: {processed}/{total_schools}")
    print(f"Geocodificadas exitosamente: {geocoded_count}")
    print(f"Tasa de éxito: {(geocoded_count / processed * 100):.1f}%")
    
    if processed < total_schools:
        print(f"\nPara continuar ejecuta: python geocode_batch.py {processed}")
    else:
        print("\n¡Geocoding completado!")

if __name__ == "__main__":
    start_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    geocode_batch(start_idx, batch_size)