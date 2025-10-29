#!/usr/bin/env python3
"""
Fusiona resultados de múltiples extractores para obtener cobertura completa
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

def merge_extraction_results():
    """Fusiona resultados de todos los extractores"""
    
    print("🔗 FUSIONANDO RESULTADOS DE TODOS LOS EXTRACTORES")
    print("=" * 60)
    
    # Cargar datos de diferentes extractores
    extractors = [
        ("todos_candidatos_final.json", "Extractor Robusto (27 municipios)"),
        ("TODOS_candidatos_74_municipios.json", "Extractor Multi-formato (18 municipios)"),
        ("candidatos_restantes_especial.json", "Extractor Especial (5 municipios)"),
    ]
    
    all_data = {}
    source_info = {}  # Para rastrear qué extractor extrajo cada municipio
    
    for filename, description in extractors:
        print(f"\n📂 Cargando: {description}")
        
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
        
        # Fusionar datos
        for municipio, candidates in candidates_data.items():
            if municipio not in all_data:
                all_data[municipio] = candidates
                source_info[municipio] = description
                print(f"   ✅ {municipio}: {len(candidates)} candidatos")
            else:
                # Comparar candidatos existentes
                existing_count = len(all_data[municipio])
                new_count = len(candidates)
                
                if new_count > existing_count:
                    print(f"   🔄 {municipio}: {existing_count} → {new_count} candidatos (mejor resultado)")
                    all_data[municipio] = candidates
                    source_info[municipio] = description
                else:
                    print(f"   ⏭️  {municipio}: manteniendo {existing_count} candidatos")
    
    return all_data, source_info

def create_comprehensive_final_data(all_data, source_info):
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
    
    # Calcular municipios restantes
    total_pdfs = 74
    municipios_exitosos = len(all_data)
    municipios_fallidos = total_pdfs - municipios_exitosos
    
    # Crear estructura completa
    comprehensive_data = {
        "metadata": {
            "fecha_extraccion": "2025-01-04",
            "fuente": "Fusión de múltiples extractores especializados",
            "descripcion": "Candidatos extraídos usando múltiples técnicas - Elecciones Municipales Corrientes 2025",
            "metodo": "Fusión de extractores robusto y multi-formato para maximizar cobertura",
            "total_municipios_disponibles": total_pdfs,
            "total_municipios_procesados": municipios_exitosos,
            "municipios_fallidos": municipios_fallidos,
            "porcentaje_exito": round(municipios_exitosos/total_pdfs*100, 1),
            "total_candidatos": total_candidates,
            "total_partidos": len(all_parties),
            "categorias_globales": dict(categories_count)
        },
        "estadisticas_por_extractor": {},
        "estadisticas_por_municipio": municipio_stats,
        "candidatos_por_municipio": all_data
    }
    
    # Estadísticas por extractor
    extractor_stats = {}
    for municipio, info in municipio_stats.items():
        extractor = info['extractor_usado']
        if extractor not in extractor_stats:
            extractor_stats[extractor] = {
                'municipios': [],
                'total_candidatos': 0
            }
        
        extractor_stats[extractor]['municipios'].append(municipio)
        extractor_stats[extractor]['total_candidatos'] += info['total_candidatos']
    
    comprehensive_data["estadisticas_por_extractor"] = extractor_stats
    
    return comprehensive_data

def main():
    """Función principal"""
    print("🗳️  FUSIÓN FINAL DE EXTRACTORES")
    print("📋 Combinando resultados para máxima cobertura")
    print("")
    
    # Fusionar datos
    all_data, source_info = merge_extraction_results()
    
    print(f"\n📊 RESULTADO DE FUSIÓN:")
    print(f"   🏛️  Total municipios: {len(all_data)}")
    print(f"   👥 Total candidatos: {sum(len(c) for c in all_data.values())}")
    
    # Crear estructura final
    comprehensive_data = create_comprehensive_final_data(all_data, source_info)
    
    # Guardar resultado final
    output_file = "CANDIDATOS_COMPLETOS_FUSIONADOS.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 ARCHIVO FINAL GUARDADO:")
    print(f"   📄 {output_file}")
    
    # Mostrar estadísticas finales
    metadata = comprehensive_data["metadata"]
    
    print(f"\n📈 ESTADÍSTICAS FINALES:")
    print(f"   🎯 Municipios procesados: {metadata['total_municipios_procesados']}/74 ({metadata['porcentaje_exito']}%)")
    print(f"   👥 Total candidatos: {metadata['total_candidatos']:,}")
    print(f"   🏛️  Partidos únicos: {metadata['total_partidos']}")
    
    print(f"\n📋 POR CATEGORÍA:")
    for categoria, count in sorted(metadata['categorias_globales'].items()):
        print(f"   • {categoria}: {count:,}")
    
    # Estadísticas por extractor
    print(f"\n🔧 POR EXTRACTOR:")
    for extractor, stats in comprehensive_data["estadisticas_por_extractor"].items():
        municipios_count = len(stats['municipios'])
        candidatos_count = stats['total_candidatos']
        print(f"   • {extractor}: {municipios_count} municipios ({candidatos_count} candidatos)")
    
    # Top municipios
    print(f"\n🏆 TOP 20 MUNICIPIOS:")
    sorted_municipios = sorted(all_data.items(), key=lambda x: len(x[1]), reverse=True)
    for i, (municipio, candidates) in enumerate(sorted_municipios[:20], 1):
        partidos = len(set(c['partido'] for c in candidates))
        extractor = source_info.get(municipio, "?")
        extractor_short = extractor.split()[1] if len(extractor.split()) > 1 else extractor[:10]
        print(f"   {i:2d}. {municipio:<25} {len(candidates):2d} candidatos ({partidos} partidos) [{extractor_short}]")
    
    # Municipios fallidos
    remaining_failed = 74 - len(all_data)
    if remaining_failed > 0:
        print(f"\n⚠️  MUNICIPIOS AÚN PENDIENTES: {remaining_failed}")
        print(f"   💡 Se necesitan extractores adicionales para formatos específicos")
    
    print(f"\n✅ FUSIÓN COMPLETADA")
    print(f"📄 Resultado final: {output_file}")
    print(f"🎯 Cobertura total: {len(all_data)}/74 municipios")

if __name__ == "__main__":
    main()