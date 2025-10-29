-- Consulta detallada de votos por candidato, alianza, municipio y categoría
-- con números y porcentajes precisos

WITH votos_por_categoria AS (
  -- Calcular votos por categoría (Gobernador, Senadores, Diputados, Intendente, Concejales)
  SELECT 
    municipio,
    partido,
    'GOBERNADOR' as categoria,
    SUM(gobernador_votos) as votos_totales,
    AVG(CAST(REPLACE(gobernador_porcentaje, '%', '') AS FLOAT)) as porcentaje_promedio
  FROM elecciones_data 
  WHERE gobernador_votos > 0
  GROUP BY municipio, partido
  
  UNION ALL
  
  SELECT 
    municipio,
    partido,
    'SENADORES' as categoria,
    SUM(senadores_votos) as votos_totales,
    AVG(CAST(REPLACE(senadores_porcentaje, '%', '') AS FLOAT)) as porcentaje_promedio
  FROM elecciones_data 
  WHERE senadores_votos > 0
  GROUP BY municipio, partido
  
  UNION ALL
  
  SELECT 
    municipio,
    partido,
    'DIPUTADOS' as categoria,
    SUM(diputados_votos) as votos_totales,
    AVG(CAST(REPLACE(diputados_porcentaje, '%', '') AS FLOAT)) as porcentaje_promedio
  FROM elecciones_data 
  WHERE diputados_votos > 0
  GROUP BY municipio, partido
  
  UNION ALL
  
  SELECT 
    municipio,
    partido,
    'INTENDENTE' as categoria,
    SUM(intendente_votos) as votos_totales,
    AVG(CAST(REPLACE(intendente_porcentaje, '%', '') AS FLOAT)) as porcentaje_promedio
  FROM elecciones_data 
  WHERE intendente_votos > 0
  GROUP BY municipio, partido
  
  UNION ALL
  
  SELECT 
    municipio,
    partido,
    'CONCEJALES' as categoria,
    SUM(concejales_votos) as votos_totales,
    AVG(CAST(REPLACE(concejales_porcentaje, '%', '') AS FLOAT)) as porcentaje_promedio
  FROM elecciones_data 
  WHERE concejales_votos > 0
  GROUP BY municipio, partido
),

totales_por_municipio_categoria AS (
  -- Calcular totales por municipio y categoría para porcentajes precisos
  SELECT 
    municipio,
    categoria,
    SUM(votos_totales) as total_votos_categoria
  FROM votos_por_categoria
  GROUP BY municipio, categoria
),

candidatos_por_partido_municipio AS (
  -- Obtener candidatos por partido y municipio
  SELECT 
    municipio,
    partido,
    categoria,
    COUNT(*) as total_candidatos,
    GROUP_CONCAT(nombre_completo, '; ') as lista_candidatos
  FROM candidatos
  WHERE categoria IN ('INTENDENTE', 'VICEINTENDENTE', 'CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')
  GROUP BY municipio, partido, categoria
)

-- Consulta principal con todos los datos estructurados
SELECT 
  v.municipio,
  v.partido as alianza_partido,
  v.categoria,
  v.votos_totales,
  v.porcentaje_promedio as porcentaje_original,
  ROUND((v.votos_totales * 100.0 / t.total_votos_categoria), 4) as porcentaje_preciso,
  t.total_votos_categoria as total_votos_categoria,
  COALESCE(c.total_candidatos, 0) as total_candidatos,
  COALESCE(c.lista_candidatos, 'Sin candidatos registrados') as candidatos
FROM votos_por_categoria v
LEFT JOIN totales_por_municipio_categoria t 
  ON v.municipio = t.municipio AND v.categoria = t.categoria
LEFT JOIN candidatos_por_partido_municipio c 
  ON v.municipio = c.municipio 
  AND v.partido = c.partido 
  AND (
    (v.categoria = 'INTENDENTE' AND c.categoria IN ('INTENDENTE', 'VICEINTENDENTE')) OR
    (v.categoria = 'CONCEJALES' AND c.categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')) OR
    (v.categoria IN ('GOBERNADOR', 'SENADORES', 'DIPUTADOS'))
  )
WHERE v.votos_totales > 0
ORDER BY 
  v.municipio,
  v.categoria,
  v.votos_totales DESC;