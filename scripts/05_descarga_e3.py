"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
05: descarga estaciones troncales de TransMilenio y paraderos zonales SITP.

Las UPL no se vuelven a descargar: se usa datos_procesados/upl_9377.gpkg (Daniel).

Fuentes (ArcGIS REST, GeoJSON paginado con resultOffset):
  - Estaciones TM:
    https://gis.transmilenio.gov.co/arcgis/rest/services/ConsultaSubgerenciaPlanificacionSITP/Consulta_Planificacion_SITP/FeatureServer/2/query
  - Paraderos SITP:
    https://gis.transmilenio.gov.co/arcgis/rest/services/Zonal/consulta_paraderos/FeatureServer/0/query

Proceso:
  1. Descarga todas las páginas (where=1=1, outFields=*, f=geojson).
  2. Lee los puntos en EPSG:4326 y los reproyecta a EPSG:9377.
  3. Recorta al área de estudio (unión de las 33 UPL).

Salida:
  datos_procesados/e3_estaciones_transporte.gpkg  (capa estaciones; tipo TM o SITP)
"""

from __future__ import annotations

import requests
import geopandas as gpd
import pandas as pd
from shapely.geometry import shape

from e3_comun import CRS, ESTACIONES_GPKG, cargar_upl

URL_TM = (
    "https://gis.transmilenio.gov.co/arcgis/rest/services/"
    "ConsultaSubgerenciaPlanificacionSITP/Consulta_Planificacion_SITP/FeatureServer/2/query"
)
URL_SITP = (
    "https://gis.transmilenio.gov.co/arcgis/rest/services/"
    "Zonal/consulta_paraderos/FeatureServer/0/query"
)
PAGINA = 1000


def _excedio(payload: dict) -> bool:
    valor = payload.get("exceededTransferLimit")
    if valor is None and isinstance(payload.get("properties"), dict):
        valor = payload["properties"].get("exceededTransferLimit")
    if isinstance(valor, str):
        return valor.strip().lower() == "true"
    return bool(valor)


def descargar_puntos(url: str, tipo: str, campo_nombre: str, campo_id: str) -> gpd.GeoDataFrame:
    """Pagina el FeatureServer hasta agotar el conjunto."""
    filas = []
    offset = 0
    vistos = set()
    for _ in range(300):
        resp = requests.get(
            url,
            params={
                "where": "1=1",
                "outFields": "*",
                "f": "geojson",
                "returnGeometry": "true",
                "resultOffset": offset,
                "resultRecordCount": PAGINA,
            },
            timeout=180,
        )
        resp.raise_for_status()
        payload = resp.json()
        if "error" in payload:
            raise RuntimeError(f"{tipo}: {payload['error']}")
        batch = payload.get("features") or []
        if not batch:
            break
        nuevos = 0
        for feat in batch:
            props = feat.get("properties") or {}
            geom = feat.get("geometry")
            if not geom:
                continue
            id_fuente = str(props.get(campo_id) or props.get("objectid") or "")
            coords = geom.get("coordinates")
            if isinstance(coords, list):
                coords = tuple(coords)
            llave = (tipo, id_fuente, coords)
            if llave in vistos:
                continue
            vistos.add(llave)
            nuevos += 1
            filas.append(
                {
                    "tipo": tipo,
                    "nombre": props.get(campo_nombre),
                    "id_fuente": id_fuente,
                    "geometry": shape(geom),
                }
            )
        print(f"  {tipo}: offset {offset}, página {len(batch)}, nuevos {nuevos}", flush=True)
        offset += len(batch)
        if nuevos == 0 or not _excedio(payload):
            break
    else:
        raise RuntimeError(f"{tipo}: se cortó la paginación por seguridad")

    if not filas:
        raise RuntimeError(f"{tipo}: la descarga no trajo puntos")
    gdf = gpd.GeoDataFrame(filas, geometry="geometry", crs=4326)
    gdf["nombre"] = gdf["nombre"].fillna("").astype(str).str.strip()
    return gdf


def recortar_al_estudio(gdf: gpd.GeoDataFrame, upl: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    gdf = gdf.to_crs(epsg=CRS)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    estudio = upl.geometry.union_all()
    dentro = gdf.geometry.intersects(estudio)
    return gdf.loc[dentro].reset_index(drop=True)


def main() -> None:
    print("Descargando estaciones y paraderos...", flush=True)
    tm = descargar_puntos(URL_TM, "TM", "nom_est", "num_est")
    sitp = descargar_puntos(URL_SITP, "SITP", "nombre", "cenefa")
    print(f"  crudos: TM {len(tm)}, SITP {len(sitp)}", flush=True)

    upl = cargar_upl()
    puntos = pd.concat([tm, sitp], ignore_index=True)
    puntos = gpd.GeoDataFrame(puntos, geometry="geometry", crs=4326)
    puntos = recortar_al_estudio(puntos, upl)
    puntos["tipo"] = puntos["tipo"].astype(str)
    puntos["id_fuente"] = puntos["id_fuente"].astype(str)

    ESTACIONES_GPKG.parent.mkdir(exist_ok=True)
    if ESTACIONES_GPKG.exists():
        ESTACIONES_GPKG.unlink()
    puntos.to_file(ESTACIONES_GPKG, layer="estaciones", driver="GPKG")
    print(
        f"  -> {ESTACIONES_GPKG}  "
        f"TM {(puntos.tipo == 'TM').sum()}, SITP {(puntos.tipo == 'SITP').sum()}  "
        f"(EPSG:{CRS}, recortados a las 33 UPL)",
        flush=True,
    )


if __name__ == "__main__":
    main()
