-- =====================================================================
-- Proyecto Geomática 2026-II
-- Eje e3 — Edwin: accesibilidad peatonal por red
--
-- SRID de cálculo: EPSG:9377 (MAGNA-SIRGAS / CTM12)
-- Clave de unión: upl_id (texto = CODIGO_UPL, p. ej. 'UPL25'), la misma
-- que usa Daniel en csv/e1_socioeconomico.csv.
--
-- Este archivo no modifica sql/schema.sql. Crea solo el esquema e3.
-- nodo_id, nodo_origen y nodo_destino son INTEGER, como los definió Kevin.
-- El osmid de OpenStreetMap no cabe en INTEGER: al cargar, 08 asigna un
-- id entero correlativo (1..n) y aristas y estaciones apuntan a ese id.
--
-- Requiere el esquema común inicializado con schema.sql y las 33 UPL.
--   psql -d geomatica -f sql/e3_esquema.sql
--   POSTGIS_DSN=postgresql+psycopg2://usuario:clave@127.0.0.1:15432/geomatica \
--     python scripts/08_carga_postgis_e3.py
--
-- El grafo y la caché de OSM no van en git. Se regeneran con
-- scripts/06_red_peatonal_e3.py (ver README).
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS e3;

-- La carga preserva las tablas y sus dependencias. El script 08
-- comprueba que los destinos estén vacíos antes de insertar.
-- Vértices del grafo peatonal (intersecciones de la red walk).
CREATE TABLE IF NOT EXISTS e3.nodos_peatonales (
    nodo_id    INTEGER PRIMARY KEY,
    upl_id     TEXT REFERENCES comun.upl(upl_id),
    geom       geometry(Point, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_nodos_geom ON e3.nodos_peatonales USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e3_nodos_upl  ON e3.nodos_peatonales (upl_id);

COMMENT ON TABLE e3.nodos_peatonales IS
    'Nodos de la red peatonal OSMnx (network_type=walk), EPSG:9377. '
    'nodo_id es INTEGER (schema.sql de Kevin), no el osmid. '
    'upl_id es la clave de Daniel (UPLnn).';

-- Aristas caminables. tipo = osm_walk (plan B del proyecto: OSMnx).
CREATE TABLE IF NOT EXISTS e3.red_peatonal (
    arista_id     SERIAL PRIMARY KEY,
    nodo_origen   INTEGER REFERENCES e3.nodos_peatonales (nodo_id),
    nodo_destino  INTEGER REFERENCES e3.nodos_peatonales (nodo_id),
    longitud_m    DOUBLE PRECISION CHECK (longitud_m >= 0),
    tipo          TEXT NOT NULL DEFAULT 'osm_walk'
                  CHECK (tipo IN ('anden', 'puente', 'calzada', 'osm_walk')),
    geom          geometry(MultiLineString, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_red_geom    ON e3.red_peatonal USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e3_red_origen  ON e3.red_peatonal (nodo_origen);
CREATE INDEX IF NOT EXISTS idx_e3_red_destino ON e3.red_peatonal (nodo_destino);

COMMENT ON TABLE e3.red_peatonal IS
    'Aristas del grafo peatonal. Peso de ruteo = longitud_m. Fuente: OSMnx walk.';

-- Estaciones troncales TM y paraderos zonales SITP, ya enganchados al grafo.
CREATE TABLE IF NOT EXISTS e3.estaciones_transporte (
    est_id           SERIAL PRIMARY KEY,
    nombre           TEXT,
    tipo             TEXT NOT NULL CHECK (tipo IN ('TM', 'SITP')),
    id_fuente        TEXT,
    upl_id           TEXT REFERENCES comun.upl(upl_id),
    nodo_id          INTEGER REFERENCES e3.nodos_peatonales (nodo_id),
    dist_enganche_m  DOUBLE PRECISION CHECK (dist_enganche_m >= 0),
    en_red           BOOLEAN NOT NULL DEFAULT FALSE,
    geom             geometry(Point, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_est_geom ON e3.estaciones_transporte USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e3_est_upl  ON e3.estaciones_transporte (upl_id);
CREATE INDEX IF NOT EXISTS idx_e3_est_tipo ON e3.estaciones_transporte (tipo);

COMMENT ON TABLE e3.estaciones_transporte IS
    'Estaciones TM y paraderos SITP recortados a las 33 UPL. '
    'nodo_id es el nodo peatonal más cercano; dist_enganche_m es esa distancia. '
    'en_red es verdadero si el enganche no supera 400 m.';

-- Una fila por UPL. dist_red es la mediana de los mínimos por nodo entre TM y SITP.
-- UPL01, UPL02 y UPL06 quedan sin métricas de red.
CREATE TABLE IF NOT EXISTS e3.acceso_red_upl (
    upl_id              TEXT PRIMARY KEY REFERENCES comun.upl(upl_id),
    nombre              TEXT,
    es_rural            BOOLEAN NOT NULL,
    dist_red            DOUBLE PRECISION,
    dist_red_tm         DOUBLE PRECISION,
    dist_red_sitp       DOUBLE PRECISION,
    dist_recta_tm       DOUBLE PRECISION,
    dist_recta_sitp     DOUBLE PRECISION,
    factor_rodeo        DOUBLE PRECISION,
    factor_rodeo_tm     DOUBLE PRECISION,
    factor_rodeo_sitp   DOUBLE PRECISION,
    pct_red_tm_300      DOUBLE PRECISION,
    pct_red_tm_500      DOUBLE PRECISION,
    pct_red_tm_800      DOUBLE PRECISION,
    pct_red_sitp_300    DOUBLE PRECISION,
    pct_red_sitp_500    DOUBLE PRECISION,
    pct_red_sitp_800    DOUBLE PRECISION,
    pct_recta_tm_300    DOUBLE PRECISION,
    pct_recta_tm_500    DOUBLE PRECISION,
    pct_recta_tm_800    DOUBLE PRECISION,
    pct_recta_sitp_300  DOUBLE PRECISION,
    pct_recta_sitp_500  DOUBLE PRECISION,
    pct_recta_sitp_800  DOUBLE PRECISION,
    dist_red_mz         DOUBLE PRECISION,
    dist_red_tm_mz      DOUBLE PRECISION,
    dist_red_sitp_mz    DOUBLE PRECISION,
    idx_red             DOUBLE PRECISION CHECK (idx_red IS NULL OR idx_red BETWEEN 0 AND 1),
    n_nodos             INTEGER,
    n_manzanas_res      INTEGER,
    geom                geometry(MultiPolygon, 9377)
);

CREATE INDEX IF NOT EXISTS idx_e3_acceso_geom ON e3.acceso_red_upl USING GIST (geom);

COMMENT ON TABLE e3.acceso_red_upl IS
    'Accesibilidad peatonal por UPL. dist_red = mediana de la distancia caminando '
    'al servicio más cercano entre TM y SITP por nodo. '
    'idx_red aplica a dist_red el min-max invertido de las 30 UPL con datos '
    '(1 = más cerca).';

-- =====================================================================
-- Consultas de ejemplo. No se ejecutan al crear el esquema.
-- =====================================================================
/*
-- (1) Enganche KNN: nodo peatonal más cercano a cada estación o paradero.
SELECT e.est_id,
       e.nombre,
       e.tipo,
       n.nodo_id,
       ST_Distance(e.geom, n.geom) AS dist_m
FROM e3.estaciones_transporte e
CROSS JOIN LATERAL (
    SELECT nodo_id, geom
    FROM e3.nodos_peatonales
    ORDER BY e.geom <-> geom
    LIMIT 1
) AS n;

-- (2) Conteo de estaciones TM y paraderos SITP por UPL.
--     upl_id es la misma clave que en el eje de Daniel.
SELECT u.upl_id,
       e.tipo,
       COUNT(e.est_id) AS n_estaciones
FROM e3.acceso_red_upl u
LEFT JOIN e3.estaciones_transporte e ON u.upl_id = e.upl_id
GROUP BY u.upl_id, e.tipo
ORDER BY u.upl_id, e.tipo;

-- (3) Longitud de red peatonal por UPL.
--     Una arista que cruza el límite se cuenta en cada UPL que toca.
SELECT u.upl_id,
       SUM(r.longitud_m) AS m_red_peatonal
FROM e3.acceso_red_upl u
JOIN e3.red_peatonal r ON ST_Intersects(u.geom, r.geom)
GROUP BY u.upl_id
ORDER BY u.upl_id;
*/
