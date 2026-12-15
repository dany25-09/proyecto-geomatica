BEGIN READ ONLY;
SELECT 'comun.upl' AS tabla, count(*) AS filas FROM comun.upl
UNION ALL SELECT 'e1.poblacion',count(*) FROM e1.poblacion
UNION ALL SELECT 'e1.estrato',count(*) FROM e1.estrato
UNION ALL SELECT 'e2.estaciones_transporte',count(*) FROM e2.estaciones_transporte
UNION ALL SELECT 'e2.sitp',count(*) FROM e2.sitp
UNION ALL SELECT 'e3.nodos_peatonales',count(*) FROM e3.nodos_peatonales
UNION ALL SELECT 'e3.red_peatonal',count(*) FROM e3.red_peatonal
UNION ALL SELECT 'e3.ciclorruta',count(*) FROM e3.ciclorruta
UNION ALL SELECT 'e4.acceso_upl',count(*) FROM e4.acceso_upl;
SELECT tipo, count(*) AS puntos, count(upl_id) AS asignados FROM e2.estaciones_transporte GROUP BY tipo;
SELECT sum(poblacion) AS habitantes_2024 FROM e1.poblacion WHERE anio=2024;
SELECT count(*) AS coincidencias, count(idx_acceso) AS indices,
       round(avg(idx_acceso)::numeric,4) AS promedio
FROM comun.upl JOIN e4.acceso_upl USING (upl_id);
COMMIT;
