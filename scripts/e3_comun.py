"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
Rutas, CRS y UPL compartidos por los scripts 05 a 11.

No modifica archivos de otros ejes. La clave de unión es la de Daniel:
upl_id = CODIGO_UPL, texto 'UPLnn'.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CRUDOS = ROOT / "datos_crudos"
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"
FIG = ROOT / "figuras"
SQL = ROOT / "sql"

# Caché de Overpass y descargas crudas del eje. No se versionan (.gitignore).
E3_RAW = CRUDOS / "e3"
CACHE_OSM = E3_RAW / "cache_osm"

CRS = 9377  # MAGNA-SIRGAS / CTM12, contrato de datos
N_UPL = 33

UPL_GPKG = PROC / "upl_9377.gpkg"
SOCIO_CSV = CSV / "e1_socioeconomico.csv"
MANZANAS_GPKG = CRUDOS / "manzanaestratificacion.gpkg"

GRAFO = PROC / "e3_grafo.graphml"
ESTACIONES_GPKG = PROC / "e3_estaciones_transporte.gpkg"
ACCESO_CSV = CSV / "e3_acceso_red_upl.csv"
SENS_CSV = CSV / "e3_sensibilidad_red.csv"
SENS_CIUDAD_CSV = CSV / "e3_sensibilidad_ciudad.csv"
RESUMEN_JSON = CSV / "e3_resumen.json"
ESQUEMA_SQL = SQL / "e3_esquema.sql"

# Estratificación por manzana (DEC-532). La capa ya está en el repo (Daniel).
# Si falta, se descarga desde Datos Abiertos / datos.gov.co.
MANZANAS_URL = (
    "https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data"
)
MANZANAS_GEOJSON = (
    "https://www.datos.gov.co/api/geospatial/jq9g-vpwb?method=export&format=GeoJSON"
)

# Las tres UPL rurales se marcan para el reporte. Solo Sumapaz queda fuera
# del grafo: Cuenca del Tunjuelo y Cerros Orientales sí entran, para que
# los nodos que caen dentro tengan distancia.
_RURALES = ("sumapaz", "cerros orientales", "cuenca del tunjuelo")

# Un paradero a más de esta distancia de la red no se usa como fuente de Dijkstra:
# el tramo de enganche dejaría de ser un acceso real a la calle.
UMBRAL_ENGANCHE_M = 400.0
# El factor de rodeo solo se calcula si la recta supera este umbral.
UMBRAL_RODEO_M = 100.0
UMBRALES_M = (300, 500, 800)


def _sin_tilde(texto: str) -> str:
    base = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in base if not unicodedata.combining(c)).lower().strip()


def es_nombre_rural(nombre: str) -> bool:
    limpio = _sin_tilde(nombre)
    return any(marca in limpio for marca in _RURALES)


def es_sumapaz(nombre: str) -> bool:
    return "sumapaz" in _sin_tilde(nombre)


def cargar_upl() -> gpd.GeoDataFrame:
    """33 UPL en EPSG:9377, con el nombre y la clave del CSV socioeconómico."""
    upl = gpd.read_file(UPL_GPKG, layer="upl")
    socio = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})
    upl["upl_id"] = upl["upl_id"].astype(str).str.strip()
    socio["upl_id"] = socio["upl_id"].str.strip()

    if upl["upl_id"].duplicated().any() or socio["upl_id"].duplicated().any():
        raise RuntimeError("upl_id duplicado en la capa UPL o en e1_socioeconomico.csv")

    upl = upl.drop(columns=["nombre"], errors="ignore")
    upl = upl.merge(socio[["upl_id", "nombre"]], on="upl_id", how="left")
    if upl["nombre"].isna().any() or len(upl) != N_UPL:
        faltan = sorted(set(upl["upl_id"]) ^ set(socio["upl_id"]))
        raise RuntimeError(f"La capa UPL no cruza 1 a 1 con el CSV de Daniel: {faltan}")

    if upl.crs is None or upl.crs.to_epsg() != CRS:
        upl = upl.to_crs(epsg=CRS)

    upl["es_rural"] = upl["nombre"].map(es_nombre_rural).astype(bool)
    rurales = upl.loc[upl["es_rural"], "nombre"].tolist()
    if len(rurales) != 3:
        raise RuntimeError(
            "Se esperaban 3 UPL rurales (Sumapaz, Cerros Orientales, "
            f"Cuenca del Tunjuelo). Encontradas: {rurales}"
        )
    return upl.sort_values("upl_id").reset_index(drop=True)
