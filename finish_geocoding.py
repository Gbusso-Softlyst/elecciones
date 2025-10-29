import subprocess
import json

def finish_geocoding():
    # Verificar progreso actual
    try:
        with open('escuelas_corrientes_geocoded_ultra.json', 'r') as f:
            data = json.load(f)
        current_index = len(data)
    except:
        current_index = 0
    
    total_schools = 2049
    batch_size = 100  # Lotes más grandes
    
    print(f"Continuando desde escuela {current_index + 1}")
    print(f"Restantes: {total_schools - current_index}")
    
    while current_index < total_schools:
        remaining = total_schools - current_index
        current_batch_size = min(batch_size, remaining)
        
        print(f"\nProcesando {current_index + 1}-{current_index + current_batch_size}")
        
        try:
            result = subprocess.run([
                'python', 'geocode_ultra.py', str(current_index), str(current_batch_size)
            ], capture_output=True, text=True, timeout=600)
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'Tasa de éxito:' in line or 'Procesadas hasta ahora:' in line:
                        print(f"✅ {line.strip()}")
                current_index += current_batch_size
            else:
                print(f"❌ Error: {result.stderr}")
                break
                
        except Exception as e:
            print(f"Error: {e}")
            break
    
    # Estadísticas finales
    with open('escuelas_corrientes_geocoded_ultra.json', 'r') as f:
        final_data = json.load(f)
    
    total_geocoded = sum(1 for school in final_data if school.get('geocoded', False))
    print(f"\n🎉 FINALIZADO!")
    print(f"Total: {len(final_data)}/2049")
    print(f"Geocodificadas: {total_geocoded}")
    print(f"Éxito: {(total_geocoded/len(final_data)*100):.1f}%")

if __name__ == "__main__":
    finish_geocoding()