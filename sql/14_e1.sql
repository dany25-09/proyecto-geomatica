CREATE TEMP TABLE p_ok AS
SELECT uid, 2024 AS anio, p, m FROM pob;

CREATE TEMP TABLE m_ok AS
WITH original AS (
    SELECT uid, e, ST_GeomFromWKB(decode(w,'hex'),9377) AS g FROM mz
)
SELECT uid, e,
       ST_Multi(ST_CollectionExtract(ST_MakeValid(g),3))::geometry(MultiPolygon,9377) AS geom
FROM original;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pob LEFT JOIN e4.acceso_upl ON uid=upl_id
               WHERE upl_id IS NULL OR p IS DISTINCT FROM poblacion
               OR m IS DISTINCT FROM estrato_moda) THEN
        RAISE EXCEPTION 'Los valores de E1 no coinciden con E4';
    END IF;
    IF (SELECT count(*) FROM m_ok) <> 44251 OR
       EXISTS (SELECT 1 FROM m_ok WHERE geom IS NULL OR ST_IsEmpty(geom)
               OR NOT ST_IsValid(geom) OR ST_Area(geom)<=0) THEN
        RAISE EXCEPTION 'Hay manzanas sin polígono válido';
    END IF;
END $$;
SELECT count(*) AS upl, sum(p) AS habitantes_2024 FROM p_ok;
SELECT count(*) AS manzanas, count(DISTINCT uid) AS upl_con_manzanas FROM m_ok;
