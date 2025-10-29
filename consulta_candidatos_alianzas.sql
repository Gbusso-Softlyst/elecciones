-- Consulta mejorada para obtener candidatos específicos por alianza, municipio y categoría
-- con votos y porcentajes precisos

WITH datos_completos AS (
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    'GOBERNADOR' as categoria,
    SUM(ed.gobernador_votos) as votos_totales,
    AVG(CASE 
      WHEN ed.gobernador_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.gobernador_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_promedio,
    COUNT(DISTINCT ed.mesa) as mesas_escrutadas
  FROM elecciones_data ed
  WHERE ed.gobernador_votos > 0
  GROUP BY ed.municipio, ed.partido
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    'SENADORES' as categoria,
    SUM(ed.senadores_votos) as votos_totales,
    AVG(CASE 
      WHEN ed.senadores_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.senadores_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_promedio,
    COUNT(DISTINCT ed.mesa) as mesas_escrutadas
  FROM elecciones_data ed
  WHERE ed.senadores_votos > 0
  GROUP BY ed.municipio, ed.partido
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    'DIPUTADOS' as categoria,
    SUM(ed.diputados_votos) as votos_totales,
    AVG(CASE 
      WHEN ed.diputados_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.diputados_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_promedio,
    COUNT(DISTINCT ed.mesa) as mesas_escrutadas
  FROM elecciones_data ed
  WHERE ed.diputados_votos > 0
  GROUP BY ed.municipio, ed.partido
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    'INTENDENTE' as categoria,
    SUM(ed.intendente_votos) as votos_totales,
    AVG(CASE 
      WHEN ed.intendente_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.intendente_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_promedio,
    COUNT(DISTINCT ed.mesa) as mesas_escrutadas
  FROM elecciones_data ed
  WHERE ed.intendente_votos > 0
  GROUP BY ed.municipio, ed.partido
  
  UNION ALL
  
  SELECT 
    ed.municipio,
    ed.partido as alianza,
    'CONCEJALES' as categoria,
    SUM(ed.concejales_votos) as votos_totales,
    AVG(CASE 
      WHEN ed.concejales_porcentaje NOT IN ('', '%', 'VOTOS EN BLANCO', 'VOTOS NULOS') 
      THEN CAST(REPLACE(ed.concejales_porcentaje, '%', '') AS FLOAT) 
      ELSE 0 
    END) as porcentaje_promedio,
    COUNT(DISTINCT ed.mesa) as mesas_escrutadas
  FROM elecciones_data ed
  WHERE ed.concejales_votos > 0
  GROUP BY ed.municipio, ed.partido
),

totales_categoria_municipio AS (
  SELECT 
    municipio,
    categoria,
    SUM(votos_totales) as total_votos_categoria,
    SUM(mesas_escrutadas) as total_mesas
  FROM datos_completos
  GROUP BY municipio, categoria
),

candidatos_detalle AS (
  SELECT 
    c.municipio,
    c.partido as alianza,
    c.categoria,
    c.nombre_completo,
    c.dni,
    c.orden_lista,
    ROW_NUMBER() OVER (PARTITION BY c.municipio, c.partido, c.categoria ORDER BY c.orden_lista) as posicion
  FROM candidatos c
  WHERE c.categoria IN ('INTENDENTE', 'VICEINTENDENTE', 'CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')
)

-- Consulta final con estructura completa
SELECT 
  dc.municipio,
  dc.alianza,
  dc.categoria,
  dc.votos_totales,
  dc.porcentaje_promedio as porcentaje_original,
  ROUND((dc.votos_totales * 100.0 / tcm.total_votos_categoria), 4) as porcentaje_preciso,
  tcm.total_votos_categoria,
  dc.mesas_escrutadas,
  
  -- Candidatos por categoría
  CASE 
    WHEN dc.categoria = 'INTENDENTE' THEN
      (SELECT cd.nombre_completo || ' (DNI: ' || cd.dni || ')'
       FROM candidatos_detalle cd 
       WHERE cd.municipio = dc.municipio 
         AND cd.alianza = dc.alianza 
         AND cd.categoria = 'INTENDENTE' 
         AND cd.posicion = 1)
    WHEN dc.categoria = 'CONCEJALES' THEN
      (SELECT GROUP_CONCAT(cd.nombre_completo || ' (' || cd.categoria || ', DNI: ' || cd.dni || ')', '; ')
       FROM candidatos_detalle cd 
       WHERE cd.municipio = dc.municipio 
         AND cd.alianza = dc.alianza 
         AND cd.categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')
       ORDER BY cd.categoria, cd.posicion)
    ELSE 'Cargo provincial - candidatos no locales'
  END as candidatos_detalle,
  
  -- Información adicional
  CASE 
    WHEN dc.categoria IN ('GOBERNADOR', 'SENADORES', 'DIPUTADOS') THEN 'PROVINCIAL'
    ELSE 'MUNICIPAL'
  END as ambito,
  
  -- Ranking por municipio y categoría
  RANK() OVER (PARTITION BY dc.municipio, dc.categoria ORDER BY dc.votos_totales DESC) as ranking_local

FROM datos_completos dc
LEFT JOIN totales_categoria_municipio tcm 
  ON dc.municipio = tcm.municipio AND dc.categoria = tcm.categoria
WHERE dc.votos_totales > 0
  AND dc.alianza NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS', '', ' ')
ORDER BY 
  dc.municipio,
  dc.categoria,
  dc.votos_totales DESC;