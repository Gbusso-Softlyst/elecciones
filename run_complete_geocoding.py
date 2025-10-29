import subprocess
import time
import json

def run_complete_geocoding():
    """Ejecuta el geocoding completo en lotes automáticamente"""
    
    total_schools = 2049
    batch_size = 50
    current_index = 0
    
    print(f"Iniciando geocoding completo de {total_schools} escuelas...")
    print(f"Procesando en lotes de {batch_size} escuelas")
    print("Esto tomará aproximadamente 45 minutos")
    print("=" * 60)
    
    start_time = time.time()
    
    while current_index < total_schools:
        remaining = total_schools - current_index
        current_batch_size = min(batch_size, remaining)
        
        print(f"\n🔄 Procesando lote {current_index//batch_size + 1}/{(total_schools-1)//batch_size + 1}")
        print(f"   Escuelas {current_index + 1} - {current_index + current_batch_size}")
        
        try:
            # Ejecutar el lote
            result = subprocess.run([
                'python', 'geocode_ultra.py', str(current_index), str(current_batch_size)
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                # Extraer estadísticas del output
                output_lines = result.stdout.split('\n')
                for line in output_lines:
                    if 'Tasa de éxito:' in line:
                        print(f"   ✅ {line.strip()}")
                    elif 'Procesadas hasta ahora:' in line:
                        print(f"   📊 {line.strip()}")
                
                current_index += current_batch_size
                
                # Mostrar progreso general
                progress = (current_index / total_schools) * 100
                elapsed = time.time() - start_time
                estimated_total = elapsed * (total_schools / current_index)
                remaining_time = estimated_total - elapsed
                
                print(f"   🚀 Progreso total: {progress:.1f}%")
                print(f"   ⏱️  Tiempo transcurrido: {elapsed/60:.1f} min")
                print(f"   ⏳ Tiempo estimado restante: {remaining_time/60:.1f} min")
                
            else:
                print(f"   ❌ Error en lote {current_index}: {result.stderr}")
                break
                
        except subprocess.TimeoutExpired:
            print(f"   ⚠️  Timeout en lote {current_index}, continuando...")
            current_index += current_batch_size
        except Exception as e:
            print(f"   ❌ Error inesperado: {e}")
            break
    
    # Estadísticas finales
    try:
        with open('escuelas_corrientes_geocoded_ultra.json', 'r') as f:
            final_data = json.load(f)
        
        total_processed = len(final_data)
        total_geocoded = sum(1 for school in final_data if school.get('geocoded', False))
        final_success_rate = (total_geocoded / total_processed) * 100
        
        print("\n" + "=" * 60)
        print("🎉 GEOCODING COMPLETO FINALIZADO!")
        print(f"📊 Total procesadas: {total_processed}")
        print(f"✅ Total geocodificadas: {total_geocoded}")
        print(f"🎯 Tasa de éxito final: {final_success_rate:.1f}%")
        print(f"⏱️  Tiempo total: {(time.time() - start_time)/60:.1f} minutos")
        print(f"💾 Archivo generado: escuelas_corrientes_geocoded_ultra.json")
        print("=" * 60)
        
    except Exception as e:
        print(f"Error al leer estadísticas finales: {e}")

if __name__ == "__main__":
    run_complete_geocoding()