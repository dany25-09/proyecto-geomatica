-- Control de la base compartida. Resultado esperado tras la carga: 33, 0, 0.
SELECT count(*) AS total,
       count(*) FILTER (WHERE NOT ST_IsValid(geom) OR ST_IsEmpty(geom)) AS invalidas,
       count(*) FILTER (WHERE ST_SRID(geom) <> 9377) AS otro_srid
FROM comun.upl;

-- Estaciones troncales en cada UPL. Una estación limítrofe puede tocar dos UPL.
SELECT u.upl_id, u.nombre, count(e.est_id) AS estaciones_tm
FROM comun.upl u LEFT JOIN e2.estaciones_transporte e
  ON e.tipo = 'TM' AND ST_Covers(u.geom,e.geom)
GROUP BY u.upl_id, u.nombre ORDER BY u.upl_id;

-- Cobertura superficial. Disolver solapes antes de medir y considerar estaciones vecinas.
-- Sin estaciones cargadas el resultado queda NULL para evitar falsos ceros.
WITH tm AS (
  SELECT ST_Union(ST_Buffer(geom,500)) AS zona
  FROM e2.estaciones_transporte WHERE tipo='TM'
)
SELECT u.upl_id, ST_Area(ST_Intersection(u.geom,tm.zona))
       / NULLIF(ST_Area(u.geom),0) AS fraccion_500m
FROM comun.upl u CROSS JOIN tm ORDER BY u.upl_id;
