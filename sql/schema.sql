-- =====================================================================
-- Proyecto Geomática 2026-II
-- Desigualdad en el acceso al transporte público en Bogotá D.C.
-- Esquema de la base de datos geoespacial (PostGIS)
--
-- Autor del diseño: Kevin (Integrante 4)
-- Alineado con el contrato de datos del plan (Proyecto_Geomatica_Plan.md, §5.1)
--   - SRID de cálculo: 9377 (MAGNA-SIRGAS / CTM12, oficial IGAC)
--   - Unidad de análisis: UPL (Unidad de Planeamiento Local, POT Decreto 555 de 2021;
--     33 unidades). Reemplaza a la antigua UPZ.
--   - Clave de unión: upl_id (texto = CODIGO_UPL, p. ej. 'UPL25')
--   - Un esquema por integrante: e1_ Daniel, e2_ Sebastián, e3_ Edwin, e4_ Kevin
--
-- Cómo usar:
--   1) Crear la BD:            CREATE DATABASE geomatica;
--   2) Conectarse a ella y ejecutar este archivo:  \i schema.sql
--   Cada integrante carga SUS capas en SU esquema; nadie escribe en el de otro.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Extensiones
-- ---------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS postgis;
-- Opcional (solo si se decide rutear dentro de la BD en lugar de NetworkX):
-- CREATE EXTENSION IF NOT EXISTS pgrouting;

-- ---------------------------------------------------------------------
-- 1. Esquemas (uno por integrante) + esquema común de referencia
-- ---------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS comun;  -- capa base compartida (upl) publicada por Kevin
CREATE SCHEMA IF NOT EXISTS e1;     -- Daniel  -> socioeconómico (estrato + población)
CREATE SCHEMA IF NOT EXISTS e2;     -- Sebastián -> buffers (TransMilenio + SITP)
CREATE SCHEMA IF NOT EXISTS e3;     -- Edwin   -> red peatonal (grafo) + ciclorruta opcional
CREATE SCHEMA IF NOT EXISTS e4;     -- Kevin   -> resultado integrado + consultas

-- SRID de trabajo para TODAS las geometrías de cálculo: 9377 (CTM12)
-- Los datos crudos vienen en 4686; se reproyectan a 9377 en el script 02_limpieza.py.

-- =====================================================================
-- 2. CAPA BASE COMÚN  (esquema: comun)  -- publicada por Kevin en la hora 0
-- =====================================================================

-- Unidad de Planeamiento Local (UPL): referencia espacial de todo el estudio.
-- Origen: datos_crudos/unidadplaneamientolocal.gpkg (POT Decreto 555 de 2021).
CREATE TABLE IF NOT EXISTS comun.upl (
    upl_id        TEXT PRIMARY KEY,                 -- CODIGO_UPL (p. ej. 'UPL25'), como texto
    nombre        TEXT,                             -- NOMBRE
    localidad     TEXT,                             -- localidad (join espacial; base del reparto de población)
    sector        TEXT,                             -- SECTOR (Norte, Centro Ampliado, ...)
    area_ha       DOUBLE PRECISION,                 -- AREA_HA
    vocacion      TEXT,                             -- VOCACION (Urbano / Urbano-Rural)
    geom          geometry(MultiPolygon, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_upl_geom
    ON comun.upl USING GIST (geom);

COMMENT ON TABLE comun.upl IS
    'Capa base de UPL (upl.gpkg). Referencia espacial común; todos se unen por upl_id. '
    'POT Decreto 555 de 2021; reemplaza a la antigua UPZ.';

-- =====================================================================
-- 3. EJE SOCIOECONÓMICO  (esquema: e1 — Daniel)
--    Estrato socioeconómico + población/proyecciones por UPL.
-- =====================================================================

-- Polígonos de estrato socioeconómico (capa de manzanas de IDECA).
CREATE TABLE IF NOT EXISTS e1.estrato (
    est_id        SERIAL PRIMARY KEY,
    estrato       SMALLINT CHECK (estrato BETWEEN 0 AND 6),  -- 0 = sin estrato
    upl_id        TEXT REFERENCES comun.upl(upl_id),
    geom          geometry(MultiPolygon, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e1_estrato_geom
    ON e1.estrato USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e1_estrato_upl
    ON e1.estrato (upl_id);

-- Población por UPL (proyecciones DANE-SDP, base CNPV 2018; año 2024).
-- Método elegido: población 2024 por LOCALIDAD repartida a cada UPL por área (ver plan §4.1).
-- El DANE publica por localidad/UPZ, no por UPL; el reparto por área es el supuesto declarado.
CREATE TABLE IF NOT EXISTS e1.poblacion (
    upl_id        TEXT PRIMARY KEY REFERENCES comun.upl(upl_id),
    anio          SMALLINT NOT NULL DEFAULT 2024,
    poblacion     INTEGER CHECK (poblacion >= 0),   -- repartida de la localidad por área de la UPL
    estrato_moda  SMALLINT CHECK (estrato_moda BETWEEN 0 AND 6)  -- estrato predominante
);

COMMENT ON TABLE e1.poblacion IS
    'Población por UPL (DANE-SDP, CNPV 2018, proyección 2024). Reparto: población de la '
    'localidad asignada a sus UPL en proporción al area. NULL = sin dato, no imputar 0.';

-- =====================================================================
-- 4. EJE BUFFERS / ÁREAS DE SERVICIO  (esquema: e2 — Sebastián)
--    Estaciones troncales TransMilenio + zonas SITP.
-- =====================================================================

-- Estaciones de transporte público (TM troncal y nodos SITP).
-- nodo_id enlaza cada estación al nodo peatonal más cercano (grafo de Edwin).
CREATE TABLE IF NOT EXISTS e2.estaciones_transporte (
    est_id        SERIAL PRIMARY KEY,
    nombre        TEXT,
    tipo          TEXT CHECK (tipo IN ('TM','SITP')),
    upl_id        TEXT REFERENCES comun.upl(upl_id),
    nodo_id       INTEGER,   -- FK lógica a e3.nodos_peatonales(nodo_id); se llena en el análisis
    geom          geometry(Point, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e2_estaciones_geom
    ON e2.estaciones_transporte USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e2_estaciones_upl
    ON e2.estaciones_transporte (upl_id);

-- Zonas SITP (polígonos de cobertura zonal).
CREATE TABLE IF NOT EXISTS e2.sitp (
    sitp_id       SERIAL PRIMARY KEY,
    nombre        TEXT,
    upl_id        TEXT REFERENCES comun.upl(upl_id),
    geom          geometry(MultiPolygon, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e2_sitp_geom
    ON e2.sitp USING GIST (geom);

-- =====================================================================
-- 5. EJE RED PEATONAL  (esquema: e3 — Edwin)
--    Grafo por donde camina la gente: aristas + nodos.
--    Declarado desde la hora 0 para que Kevin dibuje el E-R sin esperar la carga.
-- =====================================================================

-- Nodos (vértices del grafo): intersecciones de la malla caminable.
CREATE TABLE IF NOT EXISTS e3.nodos_peatonales (
    nodo_id       INTEGER PRIMARY KEY,              -- id del nodo (p. ej. osmid)
    upl_id        TEXT REFERENCES comun.upl(upl_id),
    geom          geometry(Point, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_nodos_geom
    ON e3.nodos_peatonales USING GIST (geom);

-- Aristas (segmentos caminables): andén / puente peatonal / calzada transitable a pie.
-- longitud_m es el peso para la ruta más corta (accesibilidad real caminando).
CREATE TABLE IF NOT EXISTS e3.red_peatonal (
    arista_id     SERIAL PRIMARY KEY,
    nodo_origen   INTEGER REFERENCES e3.nodos_peatonales(nodo_id),
    nodo_destino  INTEGER REFERENCES e3.nodos_peatonales(nodo_id),
    longitud_m    DOUBLE PRECISION CHECK (longitud_m >= 0),  -- peso de la arista
    tipo          TEXT CHECK (tipo IN ('anden','puente','calzada','osm_walk')),
    geom          geometry(MultiLineString, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_red_geom
    ON e3.red_peatonal USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_e3_red_origen
    ON e3.red_peatonal (nodo_origen);
CREATE INDEX IF NOT EXISTS idx_e3_red_destino
    ON e3.red_peatonal (nodo_destino);

COMMENT ON TABLE e3.red_peatonal IS
    'Aristas del grafo peatonal. Plan A: anden/puente/calzada (Datos Abiertos). '
    'Plan B: red walk de OSMnx (tipo = osm_walk). Peso = longitud_m.';

-- Ciclorruta (OPCIONAL): solo contexto / variable de bajo peso. Puede omitirse.
CREATE TABLE IF NOT EXISTS e3.ciclorruta (
    cr_id         SERIAL PRIMARY KEY,
    nombre        TEXT,
    tipo          TEXT,
    long_m        DOUBLE PRECISION,
    geom          geometry(MultiLineString, 9377) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_e3_ciclorruta_geom
    ON e3.ciclorruta USING GIST (geom);

-- =====================================================================
-- 6. RESULTADO INTEGRADO  (esquema: e4 — Kevin; lo llena Daniel al cierre)
--    Una fila por UPL con el índice de acceso y sus insumos.
-- =====================================================================

CREATE TABLE IF NOT EXISTS e4.acceso_upl (
    upl_id            TEXT PRIMARY KEY REFERENCES comun.upl(upl_id),
    cob_transporte    DOUBLE PRECISION,   -- % de la UPL dentro del buffer (eje e2)
    dist_peatonal_m   DOUBLE PRECISION,   -- distancia real caminando a la estación (eje e3)
    m_cicloruta       DOUBLE PRECISION,   -- opcional (contexto)
    poblacion         INTEGER,            -- del eje e1
    estrato_moda      SMALLINT,           -- del eje e1
    idx_acceso        DOUBLE PRECISION CHECK (idx_acceso BETWEEN 0 AND 1),  -- índice 0–1
    geom              geometry(MultiPolygon, 9377)   -- geometría de la UPL (para mapear)
);

CREATE INDEX IF NOT EXISTS idx_e4_acceso_geom
    ON e4.acceso_upl USING GIST (geom);

COMMENT ON TABLE e4.acceso_upl IS
    'Vista integrada final. Se arma uniendo los CSV de los 4 ejes por upl_id (cierre: Daniel).';

-- =====================================================================
-- 7. CONSULTAS DE EJEMPLO (las mismas del plan, para el paper III-D / IV)
--    No se ejecutan al crear el esquema; quedan como referencia documentada.
-- =====================================================================
/*
-- (1) Estaciones dentro de un buffer de 500 m (área de servicio) por UPL
SELECT u.upl_id, COUNT(e.est_id) AS n_estaciones
FROM comun.upl u
LEFT JOIN e2.estaciones_transporte e
  ON ST_DWithin(u.geom, e.geom, 500)
GROUP BY u.upl_id;

-- (2) Población con acceso (dentro de 500 m de alguna estación) por estrato
SELECT p.estrato_moda AS estrato, SUM(p.poblacion) AS pob_con_acceso
FROM comun.upl u
JOIN e1.poblacion p ON u.upl_id = p.upl_id
WHERE EXISTS (
    SELECT 1 FROM e2.estaciones_transporte t
    WHERE ST_DWithin(u.geom, t.geom, 500)
)
GROUP BY p.estrato_moda;

-- (3) Enganchar cada estación a su nodo peatonal más cercano (operador KNN <->)
UPDATE e2.estaciones_transporte e
SET nodo_id = (
    SELECT n.nodo_id FROM e3.nodos_peatonales n
    ORDER BY e.geom <-> n.geom
    LIMIT 1
);

-- (4) Longitud total de red peatonal por UPL (densidad de la malla caminable)
SELECT u.upl_id, SUM(r.longitud_m) AS m_red_peatonal
FROM comun.upl u
JOIN e3.red_peatonal r ON ST_Intersects(u.geom, r.geom)
GROUP BY u.upl_id;

-- (5) (OPCIONAL) Longitud de ciclorruta por UPL (contexto)
SELECT u.upl_id,
       SUM(ST_Length(ST_Intersection(c.geom, u.geom))) AS m_cicloruta
FROM comun.upl u
JOIN e3.ciclorruta c ON ST_Intersects(u.geom, c.geom)
GROUP BY u.upl_id;
*/

-- =====================================================================
-- Fin del esquema.
-- =====================================================================
