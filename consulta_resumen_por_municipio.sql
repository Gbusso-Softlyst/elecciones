-- Consulta de resumen por municipio con todas las categorías
-- Muestra los primeros 3 partidos más votados por categoría en cada municipio

WITH ranking_partidos AS (
  SELECT 
    municipio,
    partido as alianza,
    categoria,
    votos_totales,
    porcentaje_preciso,
    total_votos_categoria,
    candidatos_detalle,
    ranking_local
  FROM (
    SELECT 
      municipio,
      alianza as partido,
      categoria,
      votos_totales,
      porcentaje_preciso,
      total_votos_categoria,
      candidatos_detalle,
      ranking_local,
      ROW_NUMBER() OVER (PARTITION BY municipio, categoria ORDER BY votos_totales DESC) as rn
    FROM (
      SELECT 
        municipio,
        alianza,
        categoria,
        votos_totales,
        ROUND((votos_totales * 100.0 / total_votos_categoria), 4) as porcentaje_preciso,
        total_votos_categoria,
        candidatos_detalle,
        RANK() OVER (PARTITION BY municipio, categoria ORDER BY votos_totales DESC) as ranking_local
      FROM (
        SELECT * FROM (
          -- Datos de la consulta anterior simplificados
          SELECT 
            dc.municipio,
            dc.alianza,
            dc.categoria,
            dc.votos_totales,
            tcm.total_votos_categoria,
            CASE 
              WHEN dc.categoria = 'INTENDENTE' THEN
                COALESCE((SELECT cd.nombre_completo || ' (DNI: ' || cd.dni || ')'
                         FROM candidatos cd 
                         WHERE cd.municipio = dc.municipio 
                           AND cd.partido = dc.alianza 
                           AND cd.categoria = 'INTENDENTE' 
                         LIMIT 1), 'Sin candidato registrado')
              WHEN dc.categoria = 'CONCEJALES' THEN
                COALESCE((SELECT GROUP_CONCAT(cd.nombre_completo || ' (' || cd.categoria || ')', '; ')
                         FROM candidatos cd 
                         WHERE cd.municipio = dc.municipio 
                           AND cd.partido = dc.alianza 
                           AND cd.categoria IN ('CONCEJAL TITULAR', 'CONCEJAL SUPLENTE')
                         ORDER BY cd.categoria, cd.orden_lista), 'Sin candidatos registrados')
              ELSE 'Cargo provincial'
            END as candidatos_detalle
          FROM (
            SELECT 
              municipio,
              partido as alianza,
              'GOBERNADOR' as categoria,
              SUM(gobernador_votos) as votos_totales
            FROM elecciones_data 
            WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
            GROUP BY municipio, partido
            
            UNION ALL
            
            SELECT 
              municipio,
              partido as alianza,
              'INTENDENTE' as categoria,
              SUM(intendente_votos) as votos_totales
            FROM elecciones_data 
            WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
            GROUP BY municipio, partido
            
            UNION ALL
            
            SELECT 
              municipio,
              partido as alianza,
              'CONCEJALES' as categoria,
              SUM(concejales_votos) as votos_totales
            FROM elecciones_data 
            WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
            GROUP BY municipio, partido
            
            UNION ALL
            
            SELECT 
              municipio,
              partido as alianza,
              'SENADORES' as categoria,
              SUM(senadores_votos) as votos_totales
            FROM elecciones_data 
            WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
            GROUP BY municipio, partido
            
            UNION ALL
            
            SELECT 
              municipio,
              partido as alianza,
              'DIPUTADOS' as categoria,
              SUM(diputados_votos) as votos_totales
            FROM elecciones_data 
            WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
            GROUP BY municipio, partido
          ) dc
          LEFT JOIN (
            SELECT 
              municipio,
              categoria,
              SUM(votos_totales) as total_votos_categoria
            FROM (
              SELECT municipio, 'GOBERNADOR' as categoria, SUM(gobernador_votos) as votos_totales
              FROM elecciones_data WHERE gobernador_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
              GROUP BY municipio, partido
              UNION ALL
              SELECT municipio, 'INTENDENTE' as categoria, SUM(intendente_votos) as votos_totales
              FROM elecciones_data WHERE intendente_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
              GROUP BY municipio, partido
              UNION ALL
              SELECT municipio, 'CONCEJALES' as categoria, SUM(concejales_votos) as votos_totales
              FROM elecciones_data WHERE concejales_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
              GROUP BY municipio, partido
              UNION ALL
              SELECT municipio, 'SENADORES' as categoria, SUM(senadores_votos) as votos_totales
              FROM elecciones_data WHERE senadores_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
              GROUP BY municipio, partido
              UNION ALL
              SELECT municipio, 'DIPUTADOS' as categoria, SUM(diputados_votos) as votos_totales
              FROM elecciones_data WHERE diputados_votos > 0 AND partido NOT IN ('VOTOS EN BLANCO', 'VOTOS NULOS')
              GROUP BY municipio, partido
            ) GROUP BY municipio, categoria
          ) tcm ON dc.municipio = tcm.municipio AND dc.categoria = tcm.categoria
          WHERE dc.votos_totales > 0
        )
      )
    )
  ) WHERE rn <= 3
)

SELECT 
  municipio,
  categoria,
  ranking_local || '° - ' || alianza as posicion_alianza,
  votos_totales,
  porcentaje_preciso || '%' as porcentaje,
  total_votos_categoria as total_categoria,
  candidatos_detalle
FROM ranking_partidos
ORDER BY municipio, categoria, ranking_local;