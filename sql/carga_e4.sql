-- Plantilla para scripts/12_carga_e4.py. El script inserta las filas de COPY.
BEGIN;
CREATE TEMP TABLE entrada_e4 (
    upl_id text PRIMARY KEY,
    cob_transporte double precision NOT NULL CHECK (cob_transporte BETWEEN 0 AND 1),
    dist_peatonal_m double precision CHECK (dist_peatonal_m >= 0),
    poblacion integer NOT NULL,
    estrato_moda smallint,
    idx_acceso double precision CHECK (idx_acceso BETWEEN 0 AND 1)
) ON COMMIT DROP;
COPY entrada_e4 FROM STDIN WITH (FORMAT csv);
-- FILAS_CSV
\.

INSERT INTO e4.acceso_upl AS a
    (upl_id, cob_transporte, dist_peatonal_m, poblacion, estrato_moda, idx_acceso, geom)
SELECT i.upl_id, i.cob_transporte, i.dist_peatonal_m, i.poblacion, i.estrato_moda,
       i.idx_acceso, u.geom
FROM entrada_e4 i JOIN comun.upl u USING (upl_id)
ON CONFLICT (upl_id) DO UPDATE SET
    cob_transporte = EXCLUDED.cob_transporte,
    dist_peatonal_m = EXCLUDED.dist_peatonal_m,
    poblacion = EXCLUDED.poblacion,
    estrato_moda = EXCLUDED.estrato_moda,
    idx_acceso = EXCLUDED.idx_acceso,
    geom = EXCLUDED.geom;

DO $$
BEGIN
    IF (SELECT count(*) FROM comun.upl) <> 33 OR
       (SELECT count(*) FROM e4.acceso_upl) <> 33 OR
       (SELECT count(*) FROM entrada_e4 JOIN comun.upl USING (upl_id)) <> 33 OR
       EXISTS (
           SELECT 1 FROM e4.acceso_upl
           WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom)
              OR ST_SRID(geom) <> 9377 OR GeometryType(geom) <> 'MULTIPOLYGON'
              OR (idx_acceso IS NULL) <> (upl_id IN ('UPL01','UPL02','UPL06'))
              OR (dist_peatonal_m IS NULL) <> (idx_acceso IS NULL)
       ) THEN
        RAISE EXCEPTION 'Revisar comun.upl, geometrías e índices de E4';
    END IF;
END $$;

SELECT count(*) AS total, count(idx_acceso) AS con_indice,
       count(*) - count(idx_acceso) AS sin_indice,
       round(avg(idx_acceso)::numeric, 4) AS promedio
FROM e4.acceso_upl;
COMMIT;
