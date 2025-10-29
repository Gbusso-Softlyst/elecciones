-- Consulta específica para La Libertad Avanza y sus alianzas
-- Incluye todos los detalles de desempeño por categoría y municipio

WITH libertad_avanza_data AS (
  -- Identificar todas las variantes de La Libertad Avanza
  SELECT DISTINCT partido
  FROM elecciones_data 
  WHERE UPPER(partido) LIKE '%LIBERTAD AVANZA%' 
     OR UPPER(partido) LIKE '%LA LIBERTAD AVANZA%'
     OR UPPER(partido) LIKE '%LLA%'
     OR UPPER(partido) LIKE '%MILEI%'
),

datos_votos_lla AS (
  -- Extraer todos los datos de votación para LLA
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    ed.mesa,
    ed.circuito,
    ed.escuela,
    'GOBERNADOR' as categoria,
    ed.gobernador_votos as votos,
    CASE 
      WHEN ed.gobernador_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.gobernador_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END as porcentaje_mesa
  FROM elecciones_data ed
  INNER JOIN libertad_avanza_data lla ON ed.partido = lla.partido
  WHERE ed.gobernador_votos > 0
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    ed.mesa,
    ed.circuito,
    ed.escuela,
    'SENADORES' as categoria,
    ed.senadores_votos as votos,
    CASE 
      WHEN ed.senadores_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.senadores_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END as porcentaje_mesa
  FROM elecciones_data ed
  INNER JOIN libertad_avanza_data lla ON ed.partido = lla.partido
  WHERE ed.senadores_votos > 0
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    ed.mesa,
    ed.circuito,
    ed.escuela,
    'DIPUTADOS' as categoria,
    ed.diputados_votos as votos,
    CASE 
      WHEN ed.diputados_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.diputados_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END as porcentaje_mesa
  FROM elecciones_data ed
  INNER JOIN libertad_avanza_data lla ON ed.partido = lla.partido
  WHERE ed.diputados_votos > 0
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    ed.mesa,
    ed.circuito,
    ed.escuela,
    'INTENDENTE' as categoria,
    ed.intendente_votos as votos,
    CASE 
      WHEN ed.intendente_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.intendente_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END as porcentaje_mesa
  FROM elecciones_data ed
  INNER JOIN libertad_avanza_data lla ON ed.partido = lla.partido
  WHERE ed.intendente_votos > 0
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    ed.mesa,
    ed.circuito,
    ed.escuela,
    'CONCEJALES' as categoria,
    ed.concejales_votos as votos,
    CASE 
      WHEN ed.concejales_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.concejales_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END as porcentaje_mesa
  FROM elecciones_data ed
  INNER JOIN libertad_avanza_data lla ON ed.partido = lla.partido
  WHERE ed.concejales_votos > 0
),

resumen_lla AS (
  -- Resumen por municipio y categoría
  SELECT 
    municipio,
    alianza,
    categoria,
    SUM(votos) as votos_totales,
    AVG(porcentaje_mesa) as porcentaje_promedio,
    COUNT(DISTINCT mesa) as mesas_con_votos,
    MIN(votos) as votos_minimos_mesa,
    MAX(votos) as votos_maximos_mesa,
    COUNT(*) as total_registros
  FROM datos_votos_lla
  GROUP BY municipio, alianza, categoria
),

totales_por_categoria_municipio AS (
  -- Calcular totales por categoría y municipio para porcentajes precisos
  SELECT 
    municipio,
    categoria,
    SUM(votos_totales) as total_categoria
  FROM (
    SELECT municipio, 'GOBERNADOR' as categoria, SUM(gobernador_votos) as votos_totales
    FROM elecciones_data WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'SENADORES' as categoria, SUM(senadores_votos) as votos_totales
    FROM elecciones_data WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'DIPUTADOS' as categoria, SUM(diputados_votos) as votos_totales
    FROM elecciones_data WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'INTENDENTE' as categoria, SUM(intendente_votos) as votos_totales
    FROM elecciones_data WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'CONCEJALES' as categoria, SUM(concejales_votos) as votos_totales
    FROM elecciones_data WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
  ) GROUP BY municipio, categoria
),

candidatos_lla AS (
  -- Buscar candidatos de La Libertad Avanza
  SELECT 
    c.municipio,
    c.partido as alianza,
    c.categoria,
    c.nombre_completo,
    c.dni,
    c.orden_lista,
    ROW_NUMBER() OVER (PARTITION BY c.municipio, c.partido, c.categoria ORDER BY c.orden_lista) as posicion
  FROM candidatos c
  INNER JOIN libertad_avanza_data lla ON c.partido = lla.partido
),

ranking_municipal AS (
  -- Calcular ranking de LLA en cada municipio y categoría
  SELECT 
    r.municipio,
    r.categoria,
    COUNT(*) as partidos_competidores,
    SUM(CASE WHEN votos_totales > r.votos_totales THEN 1 ELSE 0 END) + 1 as posicion_ranking
  FROM resumen_lla r
  LEFT JOIN (
    SELECT municipio, 'GOBERNADOR' as categoria, SUM(gobernador_votos) as votos_totales
    FROM elecciones_data WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'SENADORES' as categoria, SUM(senadores_votos) as votos_totales
    FROM elecciones_data WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'DIPUTADOS' as categoria, SUM(diputados_votos) as votos_totales
    FROM elecciones_data WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'INTENDENTE' as categoria, SUM(intendente_votos) as votos_totales
    FROM elecciones_data WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
    
    UNION ALL
    
    SELECT municipio, 'CONCEJALES' as categoria, SUM(concejales_votos) as votos_totales
    FROM elecciones_data WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio, partido
  ) todos ON r.municipio = todos.municipio AND r.categoria = todos.categoria
  GROUP BY r.municipio, r.categoria, r.votos_totales
)

-- Consulta principal con todos los detalles
SELECT 
  r.municipio,
  r.alianza,
  r.categoria,
  r.votos_totales,
  r.porcentaje_promedio,
  ROUND((r.votos_totales * 100.0 / t.total_categoria), 4) as porcentaje_preciso,
  t.total_categoria as total_votos_categoria,
  r.mesas_con_votos,
  r.votos_minimos_mesa,
  r.votos_maximos_mesa,
  rm.posicion_ranking || '°' as ranking_municipal,
  rm.partidos_competidores as total_partidos_categoria,
  
  -- Candidatos por categoría
  CASE 
    WHEN r.categoria IN ('INTENDENTE', 'VICEINTENDENTE') THEN
      COALESCE((SELECT GROUP_CONCAT(c.nombre_completo || ' (DNI: ' || c.dni || ', Orden: ' || c.orden_lista || ')', '; ')
               FROM candidatos_lla c 
               WHERE c.municipio = r.municipio 
                 AND c.alianza = r.alianza 
                 AND c.categoria IN ('INTENDENTE', 'VICEINTENDENTE')
               ORDER BY c.categoria, c.orden_lista), 'Sin candidatos registrados')
    WHEN r.categoria = 'CONCEJALES' THEN
      COALESCE((SELECT GROUP_CONCAT(c.nombre_completo || ' (' || c.categoria || ', DNI: ' || c.dni || ')', '; ')
               FROM candidatos_lla c 
               WHERE c.municipio = r.municipio 
                 AND c.alianza = r.alianza 
                 AND c.categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')
               ORDER BY c.categoria, c.orden_lista), 'Sin candidatos registrados')
    ELSE 'Cargo provincial - candidatos no municipales'
  END as candidatos_detalle,
  
  -- Análisis de rendimiento
  CASE 
    WHEN rm.posicion_ranking = 1 THEN '🏆 GANADOR'
    WHEN rm.posicion_ranking = 2 THEN '🥈 SEGUNDO'
    WHEN rm.posicion_ranking = 3 THEN '🥉 TERCERO'
    WHEN rm.posicion_ranking <= 5 THEN '📈 TOP 5'
    WHEN ROUND((r.votos_totales * 100.0 / t.total_categoria), 2) >= 10 THEN '✅ COMPETITIVO'
    WHEN ROUND((r.votos_totales * 100.0 / t.total_categoria), 2) >= 5 THEN '⚠️ MODESTO'
    ELSE '❌ MARGINAL'
  END as rendimiento,
  
  -- Información adicional
  CASE 
    WHEN r.categoria IN ('GOBERNADOR', 'SENADORES', 'DIPUTADOS') THEN 'PROVINCIAL'
    ELSE 'MUNICIPAL'
  END as ambito_electoral

FROM resumen_lla r
LEFT JOIN totales_por_categoria_municipio t 
  ON r.municipio = t.municipio AND r.categoria = t.categoria
LEFT JOIN ranking_municipal rm 
  ON r.municipio = rm.municipio AND r.categoria = rm.categoria
ORDER BY 
  r.categoria,
  r.municipio,
  r.votos_totales DESC;