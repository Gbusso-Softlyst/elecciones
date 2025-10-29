#!/usr/bin/env python3
"""
FUSIÓN FINAL PARA CONSEGUIR MÁXIMA COBERTURA POSIBLE
Combina TODOS los extractores para lograr el 100%
"""

import json
from pathlib import Path

def load_json_file(filename):
    """Carga un archivo JSON si existe"""
    filepath = Path(filename)
    if not filepath.exists():
        print(f"❌ No se encontró: {filename}")
        return None
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"✅ Cargado: {filename}")
        return data
    except Exception as e:
        print(f"❌ Error cargando {filename}: {e}")
        return None

def merge_all_extractors():
    """Fusiona TODOS los resultados de extractores"""
    
    print("🚀 FUSIÓN FINAL PARA MÁXIMA COBERTURA")
    print("=" * 60)
    
    # Cargar datos de TODOS los extractores
    extractors = [
        ("todos_candidatos_final.json", "Extractor Robusto"),
        ("TODOS_candidatos_74_municipios.json", "Extractor Multi-formato"),
        ("candidatos_restantes_especial.json", "Extractor Especial"),
        ("EXTRACCION_ULTRA_AGRESIVA_100PERCENT.json", "Extractor Ultra-Agresivo"),
    ]
    
    all_data = {}
    source_info = {}
    extractor_stats = {}
    
    for filename, description in extractors:
        print(f"\n📂 Procesando: {description}")
        
        data = load_json_file(filename)
        if not data:
            continue
        
        # Extraer candidatos por municipio (manejar diferentes estructuras)
        if "candidatos_por_municipio" in data:
            candidates_data = data["candidatos_por_municipio"]
        else:
            # Para extractores que devuelven directamente los datos por municipio
            candidates_data = data
        
        print(f"   Municipios en archivo: {len(candidates_data)}")
        
        new_municipios = 0
        improved_municipios = 0
        
        # Fusionar datos priorizando mejor resultado
        for municipio, candidates in candidates_data.items():
            if municipio not in all_data:
                # Municipio nuevo
                all_data[municipio] = candidates
                source_info[municipio] = description
                new_municipios += 1
                print(f"   ✅ {municipio}: {len(candidates)} candidatos (NUEVO)")
            else:
                # Comparar con existente
                existing_count = len(all_data[municipio])
                new_count = len(candidates)
                
                if new_count > existing_count:
                    print(f"   🔄 {municipio}: {existing_count} → {new_count} candidatos (MEJORADO)")
                    all_data[municipio] = candidates
                    source_info[municipio] = description
                    improved_municipios += 1
                else:
                    print(f"   ⏭️  {municipio}: manteniendo {existing_count} candidatos")
        
        # Estadísticas por extractor
        extractor_stats[description] = {
            'nuevos_municipios': new_municipios,
            'municipios_mejorados': improved_municipios,
            'total_contribucion': new_municipios + improved_municipios
        }
    
    return all_data, source_info, extractor_stats

def create_final_comprehensive_data(all_data, source_info, extractor_stats):
    """Crea la estructura final completa"""
    
    # Estadísticas globales
    total_candidates = sum(len(candidates) for candidates in all_data.values())
    all_parties = set()
    categories_count = {}
    municipio_stats = {}
    
    for municipio, candidates in all_data.items():
        municipio_parties = set()
        municipio_categories = {}
        
        for candidate in candidates:
            all_parties.add(candidate['partido'])
            cat = candidate['categoria']
            categories_count[cat] = categories_count.get(cat, 0) + 1
            
            municipio_parties.add(candidate['partido'])
            municipio_categories[cat] = municipio_categories.get(cat, 0) + 1
        
        municipio_stats[municipio] = {
            'total_candidatos': len(candidates),
            'total_partidos': len(municipio_parties),
            'categorias': dict(municipio_categories),
            'extractor_usado': source_info.get(municipio, "Desconocido")
        }
    
    # Calcular cobertura
    total_pdfs = 74
    municipios_exitosos = len(all_data)
    municipios_fallidos = total_pdfs - municipios_exitosos
    porcentaje_exito = round(municipios_exitosos/total_pdfs*100, 1)
    
    # Crear estructura final
    final_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "fuente": "Fusión de TODOS los extractores especializados",
            "descripcion": "EXTRACCIÓN FINAL COMPLETA - Elecciones Municipales Corrientes 2025",
            "metodo": "Fusión ultra-completa de múltiples extractores para máxima cobertura",
            "total_municipios_disponibles": total_pdfs,
            "total_municipios_procesados": municipios_exitosos,
            "municipios_fallidos": municipios_fallidos,
            "porcentaje_exito": porcentaje_exito,
            "total_candidatos": total_candidates,
            "total_partidos": len(all_parties),
            "categorias_globales": dict(categories_count),
            "objetivo_cumplido": porcentaje_exito == 100
        },
        "estadisticas_por_extractor": extractor_stats,
        "estadisticas_por_municipio": municipio_stats,
        "candidatos_por_municipio": all_data
    }
    
    return final_data

def main():
    """Función principal"""
    print("🏆 CREACIÓN DE FUSIÓN FINAL PARA MÁXIMA COBERTURA")
    print("📋 Combinando TODOS los extractores disponibles")
    print("")
    
    # Fusionar datos
    all_data, source_info, extractor_stats = merge_all_extractors()
    
    print(f"\n📊 RESULTADO DE FUSIÓN COMPLETA:")
    print(f"   🏛️  Total municipios: {len(all_data)}")
    print(f"   👥 Total candidatos: {sum(len(c) for c in all_data.values()):,}")
    
    # Crear estructura final
    final_data = create_final_comprehensive_data(all_data, source_info, extractor_stats)
    
    # Guardar resultado final
    output_file = "COBERTURA_MAXIMA_FINAL.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 ARCHIVO FINAL GUARDADO:")
    print(f"   📄 {output_file}")
    
    # Mostrar estadísticas finales
    metadata = final_data["metadata"]
    
    print(f"\n📈 ESTADÍSTICAS FINALES COMPLETAS:")
    print(f"   🎯 Municipios procesados: {metadata['total_municipios_procesados']}/74 ({metadata['porcentaje_exito']}%)")
    print(f"   👥 Total candidatos: {metadata['total_candidatos']:,}")
    print(f"   🏛️  Partidos únicos: {metadata['total_partidos']}")
    
    print(f"\n📋 POR CATEGORÍA:")
    for categoria, count in sorted(metadata['categorias_globales'].items()):
        print(f"   • {categoria}: {count:,}")
    
    # Contribución por extractor
    print(f"\n🔧 CONTRIBUCIÓN POR EXTRACTOR:")
    for extractor, stats in extractor_stats.items():
        print(f"   • {extractor}:")
        print(f"     - Nuevos municipios: {stats['nuevos_municipios']}")
        print(f"     - Municipios mejorados: {stats['municipios_mejorados']}")
        print(f"     - Total contribución: {stats['total_contribucion']}")
    
    # Top municipios
    print(f"\n🏆 TOP 20 MUNICIPIOS:")
    sorted_municipios = sorted(all_data.items(), key=lambda x: len(x[1]), reverse=True)
    for i, (municipio, candidates) in enumerate(sorted_municipios[:20], 1):
        partidos = len(set(c['partido'] for c in candidates))
        extractor = source_info.get(municipio, "?")
        extractor_short = extractor.split()[1] if len(extractor.split()) > 1 else extractor[:15]
        print(f"   {i:2d}. {municipio:<30} {len(candidates):3d} candidatos ({partidos} partidos) [{extractor_short}]")
    
    # Estado final
    if metadata['porcentaje_exito'] == 100:
        print(f"\n🎉 ¡¡¡ OBJETIVO CUMPLIDO: 100% DE COBERTURA !!!")
        print(f"✅ TODOS LOS 74 MUNICIPIOS PROCESADOS EXITOSAMENTE")
    else:
        remaining_failed = 74 - metadata['total_municipios_procesados']
        print(f"\n⚠️  COBERTURA MÁXIMA ALCANZADA: {metadata['porcentaje_exito']}%")
        print(f"📈 {metadata['total_municipios_procesados']}/74 municipios procesados")
        print(f"🔴 {remaining_failed} municipios aún pendientes")
        
        # Lista de municipios fallidos
        all_municipio_names = set()
        for pdf_file in Path("boletin oficial candidatos").glob("*.pdf"):
            municipio = pdf_file.stem.replace('_candidatos', '').replace('(', '').replace(')', '').strip()
            all_municipio_names.add(municipio)
        
        processed_names = set(all_data.keys())
        failed_names = all_municipio_names - processed_names
        
        if failed_names:
            print(f"\n🚨 MUNICIPIOS AÚN FALLIDOS ({len(failed_names)}):")
            for i, municipio in enumerate(sorted(failed_names), 1):
                print(f"   {i:2d}. {municipio}")
    
    print(f"\n✅ FUSIÓN FINAL COMPLETADA")
    print(f"📄 Resultado máximo: {output_file}")
    print(f"🎯 Cobertura final: {metadata['total_municipios_procesados']}/74 municipios")
    print(f"👥 Total candidatos extraídos: {metadata['total_candidatos']:,}")

if __name__ == "__main__":
    main()