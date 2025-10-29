-- Consulta completa de La Libertad Avanza CON nombres de candidatos
-- Incluye todos los datos electorales más los candidatos específicos

WITH datos_electorales_lla AS (
  -- Extraer todos los votos de La Libertad Avanza por categoría
  SELECT 
    municipio,
    'LA LIBERTAD AVANZA (196)' as partido_electoral,
    'GOBERNADOR' as categoria,
    SUM(gobernador_votos) as votos_totales,
    AVG(CASE 
      WHEN gobernador_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(gobernador_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_original,
    COUNT(DISTINCT mesa) as mesas_participantes
  FROM elecciones_data 
  WHERE partido = 'LA LIBERTAD AVANZA (196)' AND gobernador_votos > 0
  GROUP BY municipio
  
  UNION ALL
  
  SELECT 
    municipio,
    'LA LIBERTAD AVANZA (196)' as partido_electoral,
    'SENADORES' as categoria,
    SUM(senadores_votos) as votos_totales,
    AVG(CASE 
      WHEN senadores_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(senadores_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_original,
    COUNT(DISTINCT mesa) as mesas_participantes
  FROM elecciones_data 
  WHERE partido = 'LA LIBERTAD AVANZA (196)' AND senadores_votos > 0
  GROUP BY municipio
  
  UNION ALL
  
  SELECT 
    municipio,
    'LA LIBERTAD AVANZA (196)' as partido_electoral,
    'DIPUTADOS' as categoria,
    SUM(diputados_votos) as votos_totales,
    AVG(CASE 
      WHEN diputados_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(diputados_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_original,
    COUNT(DISTINCT mesa) as mesas_participantes
  FROM elecciones_data 
  WHERE partido = 'LA LIBERTAD AVANZA (196)' AND diputados_votos > 0
  GROUP BY municipio
  
  UNION ALL
  
  SELECT 
    municipio,
    'LA LIBERTAD AVANZA (196)' as partido_electoral,
    'INTENDENTE' as categoria,
    SUM(intendente_votos) as votos_totales,
    AVG(CASE 
      WHEN intendente_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(intendente_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_original,
    COUNT(DISTINCT mesa) as mesas_participantes
  FROM elecciones_data 
  WHERE partido = 'LA LIBERTAD AVANZA (196)' AND intendente_votos > 0
  GROUP BY municipio
  
  UNION ALL
  
  SELECT 
    municipio,
    'LA LIBERTAD AVANZA (196)' as partido_electoral,
    'CONCEJALES' as categoria,
    SUM(concejales_votos) as votos_totales,
    AVG(CASE 
      WHEN concejales_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(concejales_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_original,
    COUNT(DISTINCT mesa) as mesas_participantes
  FROM elecciones_data 
  WHERE partido = 'LA LIBERTAD AVANZA (196)' AND concejales_votos > 0
  GROUP BY municipio
),

totales_categoria AS (
  -- Calcular totales por categoría y municipio
  SELECT 
    municipio,
    categoria,
    total_votos
  FROM (
    SELECT municipio, 'GOBERNADOR' as categoria, SUM(gobernador_votos) as total_votos
    FROM elecciones_data 
    WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio
    
    UNION ALL
    
    SELECT municipio, 'SENADORES' as categoria, SUM(senadores_votos) as total_votos
    FROM elecciones_data 
    WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio
    
    UNION ALL
    
    SELECT municipio, 'DIPUTADOS' as categoria, SUM(diputados_votos) as total_votos
    FROM elecciones_data 
    WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio
    
    UNION ALL
    
    SELECT municipio, 'INTENDENTE' as categoria, SUM(intendente_votos) as total_votos
    FROM elecciones_data 
    WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio
    
    UNION ALL
    
    SELECT municipio, 'CONCEJALES' as categoria, SUM(concejales_votos) as total_votos
    FROM elecciones_data 
    WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
    GROUP BY municipio
  )
),

candidatos_lla_detalle AS (
  -- Candidatos de La Libertad Avanza por categoría y municipio
  SELECT 
    municipio,
    categoria,
    nombre_completo,
    dni,
    orden_lista,
    ROW_NUMBER() OVER (PARTITION BY municipio, categoria ORDER BY orden_lista) as posicion_lista
  FROM candidatos
  WHERE partido = 'LA LIBERTAD AVANZA'
),

candidatos_agrupados AS (
  -- Agrupar candidatos por municipio y categoría equivalente
  SELECT 
    municipio,
    CASE 
      WHEN categoria IN ('INTENDENTE', 'VICEINTENDENTE') THEN 'INTENDENTE'
      WHEN categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE') THEN 'CONCEJALES'
      ELSE categoria
    END as categoria_electoral,
    GROUP_CONCAT(
      categoria || ': ' || nombre_completo || ' (DNI: ' || dni || 
      CASE WHEN orden_lista > 0 THEN ', Orden: ' || orden_lista ELSE '' END || ')',
      ' | '
    ) as candidatos_completos,
    COUNT(*) as total_candidatos_categoria
  FROM candidatos_lla_detalle
  GROUP BY municipio, 
    CASE 
      WHEN categoria IN ('INTENDENTE', 'VICEINTENDENTE') THEN 'INTENDENTE'
      WHEN categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE') THEN 'CONCEJALES'
      ELSE categoria
    END
),

ranking_lla AS (
  -- Calcular ranking de LLA en cada municipio y categoría
  SELECT 
    d.municipio,
    d.categoria,
    d.votos_totales,
    (SELECT COUNT(*) + 1
     FROM (
       SELECT municipio, partido, 'GOBERNADOR' as categoria, SUM(gobernador_votos) as votos
       FROM elecciones_data 
       WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       GROUP BY municipio, partido
       
       UNION ALL
       
       SELECT municipio, partido, 'SENADORES' as categoria, SUM(senadores_votos) as votos
       FROM elecciones_data 
       WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       GROUP BY municipio, partido
       
       UNION ALL
       
       SELECT municipio, partido, 'DIPUTADOS' as categoria, SUM(diputados_votos) as votos
       FROM elecciones_data 
       WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       GROUP BY municipio, partido
       
       UNION ALL
       
       SELECT municipio, partido, 'INTENDENTE' as categoria, SUM(intendente_votos) as votos
       FROM elecciones_data 
       WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       GROUP BY municipio, partido
       
       UNION ALL
       
       SELECT municipio, partido, 'CONCEJALES' as categoria, SUM(concejales_votos) as votos
       FROM elecciones_data 
       WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       GROUP BY municipio, partido
     ) todos
     WHERE todos.municipio = d.municipio 
       AND todos.categoria = d.categoria 
       AND todos.votos > d.votos_totales
    ) as posicion,
    
    (SELECT COUNT(DISTINCT partido) 
     FROM elecciones_data ed2
     WHERE ed2.municipio = d.municipio 
       AND ed2.partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
       AND ((d.categoria = 'GOBERNADOR' AND ed2.gobernador_votos > 0) OR
            (d.categoria = 'SENADORES' AND ed2.senadores_votos > 0) OR
            (d.categoria = 'DIPUTADOS' AND ed2.diputados_votos > 0) OR
            (d.categoria = 'INTENDENTE' AND ed2.intendente_votos > 0) OR
            (d.categoria = 'CONCEJALES' AND ed2.concejales_votos > 0))
    ) as total_partidos
  FROM datos_electorales_lla d
)

-- Consulta principal con candidatos incluidos
SELECT 
  d.municipio,
  d.categoria,
  d.votos_totales,
  d.porcentaje_original,
  ROUND((d.votos_totales * 100.0 / t.total_votos), 4) as porcentaje_preciso,
  t.total_votos as total_votos_categoria,
  d.mesas_participantes,
  
  -- Ranking y posición
  r.posicion || '°' as posicion_ranking,
  r.total_partidos as partidos_competidores,
  
  -- CANDIDATOS ESPECÍFICOS
  CASE 
    WHEN d.categoria IN ('GOBERNADOR', 'SENADORES', 'DIPUTADOS') THEN 
      'CARGO PROVINCIAL - Los candidatos son únicos para toda la provincia'
    WHEN c.candidatos_completos IS NOT NULL THEN c.candidatos_completos
    ELSE 'Sin candidatos registrados para esta categoría en este municipio'
  END as candidatos_detalle,
  
  COALESCE(c.total_candidatos_categoria, 0) as numero_candidatos,
  
  -- Análisis de performance
  CASE 
    WHEN r.posicion = 1 THEN '🏆 GANADOR'
    WHEN r.posicion = 2 THEN '🥈 SEGUNDO LUGAR'
    WHEN r.posicion = 3 THEN '🥉 TERCER LUGAR'
    WHEN r.posicion <= 5 THEN '📈 TOP 5'
    WHEN ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 10 THEN '✅ COMPETITIVO (>10%)'
    WHEN ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 5 THEN '⚠️ MODESTO (5-10%)'
    WHEN ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 1 THEN '🔸 MARGINAL (1-5%)'
    ELSE '❌ MUY BAJO (<1%)'
  END as performance_analisis,
  
  -- Contexto electoral
  CASE 
    WHEN d.categoria IN ('GOBERNADOR', 'SENADORES', 'DIPUTADOS') THEN 'PROVINCIAL'
    ELSE 'MUNICIPAL'
  END as ambito,
  
  -- Cálculos adicionales
  ROUND(d.votos_totales * 1.0 / d.mesas_participantes, 2) as promedio_votos_por_mesa,
  
  -- Evaluación estratégica
  CASE 
    WHEN r.posicion <= 3 AND ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 15 THEN 'FORTALEZA ELECTORAL'
    WHEN r.posicion <= 5 AND ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 10 THEN 'PRESENCIA SIGNIFICATIVA'
    WHEN ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 5 THEN 'PRESENCIA MODERADA'
    WHEN ROUND((d.votos_totales * 100.0 / t.total_votos), 2) >= 1 THEN 'PRESENCIA MÍNIMA'
    ELSE 'SIN IMPACTO ELECTORAL'
  END as evaluacion_estrategica

FROM datos_electorales_lla d
LEFT JOIN totales_categoria t ON d.municipio = t.municipio AND d.categoria = t.categoria
LEFT JOIN ranking_lla r ON d.municipio = r.municipio AND d.categoria = r.categoria
LEFT JOIN candidatos_agrupados c ON d.municipio = c.municipio AND d.categoria = c.categoria_electoral
WHERE d.votos_totales > 0
ORDER BY 
  d.categoria,
  ROUND((d.votos_totales * 100.0 / t.total_votos), 4) DESC,
  d.municipio;