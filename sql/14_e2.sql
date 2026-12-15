CREATE TEMP TABLE t_ok AS
SELECT t,n,uid,ST_GeomFromWKB(decode(w,'hex'),9377)::geometry(Point,9377) AS geom
FROM puntos;
CREATE TEMP TABLE z_ok AS
SELECT n,ST_GeomFromWKB(decode(w,'hex'),9377)::geometry(MultiPolygon,9377) AS geom
FROM zonas;

-- La capa de E2 incluye las cuatro estaciones externas. Reproducir la
-- resolución del buffer de GeoPandas con 16 segmentos por cuadrante.
CREATE TEMP TABLE cob_ok AS
WITH area AS (
    SELECT ST_Union(ST_Buffer(geom,500,16)) AS g FROM t_ok WHERE t='TM'
)
SELECT u.upl_id, abs(ST_Area(ST_Intersection(u.geom,area.g)) /
       NULLIF(ST_Area(u.geom),0) - a.cob_transporte) AS diferencia
FROM comun.upl u JOIN e4.acceso_upl a USING (upl_id) CROSS JOIN area;

SELECT t, count(*) AS puntos, count(uid) AS asignados FROM t_ok GROUP BY t;
SELECT count(*) AS zonas FROM z_ok;
SELECT count(diferencia) AS comparadas, max(diferencia) AS error_maximo FROM cob_ok;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM t_ok WHERE geom IS NULL OR ST_IsEmpty(geom)
               OR NOT ST_IsValid(geom)) OR
       EXISTS (SELECT 1 FROM z_ok WHERE geom IS NULL OR ST_IsEmpty(geom)
               OR NOT ST_IsValid(geom)) THEN
        RAISE EXCEPTION 'Hay geometrías inválidas en E2';
    END IF;
    IF (SELECT count(diferencia) FROM cob_ok) <> 33 OR
       (SELECT max(diferencia) FROM cob_ok) > 0.00001 THEN
        RAISE EXCEPTION 'Revisar diferencias de cobertura con E4';
    END IF;
END $$;
