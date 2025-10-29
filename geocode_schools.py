import json
import time
import requests
from urllib.parse import quote

def geocode_with_nominatim(address, localidad, provincia="Corrientes"):
    """
    Geocodifica una dirección usando OpenStreetMap Nominatim (gratuito)
    """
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
        response = requests.get(url, params=params, headers=headers, timeout=10)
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
        print(f"Error geocoding {full_address}: {e}")
        return None

def geocode_schools():
    # Cargar datos de escuelas
    with open('escuelas_corrientes.json', 'r', encoding='utf-8') as file:
        schools = json.load(file)
    
    geocoded_schools = []
    total_schools = len(schools)
    
    print(f"Iniciando geocodificación de {total_schools} escuelas...")
    
    for i, school in enumerate(schools):
        print(f"Procesando {i+1}/{total_schools}: {school['Nombre']}")
        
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
        
        geocoded_schools.append(school_with_coords)
        
        # Pausa para respetar límites de la API (1 request por segundo)
        time.sleep(1)
        
        # Guardar progreso cada 50 escuelas
        if (i + 1) % 50 == 0:
            with open('escuelas_corrientes_geocoded_temp.json', 'w', encoding='utf-8') as temp_file:
                json.dump(geocoded_schools, temp_file, ensure_ascii=False, indent=2)
            print(f"Progreso guardado: {i+1}/{total_schools}")
    
    # Guardar resultado final
    with open('escuelas_corrientes_geocoded.json', 'w', encoding='utf-8') as output_file:
        json.dump(geocoded_schools, output_file, ensure_ascii=False, indent=2)
    
    # Estadísticas
    geocoded_count = sum(1 for school in geocoded_schools if school['geocoded'])
    success_rate = (geocoded_count / total_schools) * 100
    
    print(f"\nGeocoding completado!")
    print(f"Total de escuelas: {total_schools}")
    print(f"Geocodificadas exitosamente: {geocoded_count}")
    print(f"Tasa de éxito: {success_rate:.1f}%")
    print(f"Archivo guardado: escuelas_corrientes_geocoded.json")

if __name__ == "__main__":
    geocode_schools()