"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
08: carga del eje a PostGIS (esquema e3).

Requiere sql/e3_esquema.sql ya ejecutado, o lo ejecuta él mismo si hay conexión.

No abre una base si no se define POSTGIS_DSN. Ejemplo:

  set POSTGIS_DSN=postgresql://usuario:clave@localhost:5432/geomatica
  python scripts/08_carga_postgis_e3.py

Dependencias opcionales (no hacen falta para el CSV ni las figuras):
  sqlalchemy, psycopg2-binary, geoalchemy2
"""

from __future__ import annotations

import os

import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd
from shapely.geometry import LineString, MultiLineString
from shapely import wkt

from e3_comun import ACCESO_CSV, CRS, ESQUEMA_SQL, ESTACIONES_GPKG, GRAFO, UPL_GPKG


def _linea(valor):
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, str):
        valor = wkt.loads(valor)
    if isinstance(valor, LineString):
        return MultiLineString([valor])
    if isinstance(valor, MultiLineString):
        return valor
    return None


def capas():
    """Arma las cuatro capas del esquema a partir del grafo, las estaciones y el CSV."""
    if not GRAFO.exists():
        raise FileNotFoundError("Falta el grafo. Corre scripts/06_red_peatonal_e3.py")
    G = ox.load_graphml(GRAFO)
    acceso = pd.read_csv(ACCESO_CSV, dtype={"upl_id": str})
    upl = gpd.read_file(UPL_GPKG, layer="upl")[["upl_id", "geometry"]]
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")

    nodos = gpd.GeoDataFrame(
        {
            "nodo_id": [int(n) for n in G.nodes],
            "x": [float(d["x"]) for _, d in G.nodes(data=True)],
            "y": [float(d["y"]) for _, d in G.nodes(data=True)],
        },
        geometry=gpd.points_from_xy(
            [float(d["x"]) for _, d in G.nodes(data=True)],
            [float(d["y"]) for _, d in G.nodes(data=True)],
        ),
        crs=CRS,
    )
    # upl_id del nodo: el CSV de acceso no trae el nodo. Se asigna por dentro de la UPL.
    asignados = gpd.sjoin(
        nodos[["nodo_id", "geometry"]],
        upl,
        predicate="within",
        how="left",
    ).drop(columns=["index_right"], errors="ignore")
    asignados = asignados.drop_duplicates("nodo_id")
    nodos = nodos.drop(columns=["x", "y"]).merge(
        asignados[["nodo_id", "upl_id"]], on="nodo_id", how="left"
    )
    nodos = nodos.rename_geometry("geom")

    origen, destino, largo, geom = [], [], [], []
    for u, v, data in G.edges(data=True):
        linea = _linea(data.get("geometry"))
        if linea is None:
            linea = MultiLineString(
                [
                    LineString(
                        [
                            (float(G.nodes[u]["x"]), float(G.nodes[u]["y"])),
                            (float(G.nodes[v]["x"]), float(G.nodes[v]["y"])),
                        ]
                    )
                ]
            )
        origen.append(int(u))
        destino.append(int(v))
        largo.append(float(data["length"]))
        geom.append(linea)
    red = gpd.GeoDataFrame(
        {
            "nodo_origen": origen,
            "nodo_destino": destino,
            "longitud_m": largo,
            "tipo": "osm_walk",
        },
        geometry=geom,
        crs=CRS,
    ).rename_geometry("geom")

    if estaciones.crs is None or estaciones.crs.to_epsg() != CRS:
        estaciones = estaciones.to_crs(epsg=CRS)
    estaciones = estaciones.rename_geometry("geom")

    acceso_gdf = upl.merge(acceso.drop(columns=["nombre"], errors="ignore"), on="upl_id", how="right")
    acceso_gdf = acceso_gdf.rename_geometry("geom")
    return nodos, red, estaciones, acceso_gdf


def main() -> None:
    dsn = os.environ.get("POSTGIS_DSN", "").strip()
    if not dsn:
        print(
            "No hay POSTGIS_DSN. El esquema queda en sql/e3_esquema.sql "
            "y no se abrió ninguna base.\n"
            "Para cargar: define POSTGIS_DSN y vuelve a correr este script. "
            "Hacen falta sqlalchemy, psycopg2-binary y geoalchemy2.",
            flush=True,
        )
        return

    from sqlalchemy import create_engine, text

    nodos, red, estaciones, acceso = capas()
    print(
        f"Cargando a {dsn.split('@')[-1]}: "
        f"{len(nodos)} nodos, {len(red)} aristas, {len(estaciones)} paraderos, {len(acceso)} UPL",
        flush=True,
    )
    engine = create_engine(dsn)
    sql = ESQUEMA_SQL.read_text(encoding="utf-8")
    # Quita el bloque de consultas de ejemplo antes de ejecutarlo.
    sql = sql.split("/*", 1)[0]
    with engine.begin() as con:
        con.execute(text(sql))
        nodos.to_postgis("nodos_peatonales", con, schema="e3", if_exists="append", index=False)
        red.to_postgis("red_peatonal", con, schema="e3", if_exists="append", index=False)
        estaciones.to_postgis(
            "estaciones_transporte", con, schema="e3", if_exists="append", index=False
        )
        acceso.to_postgis("acceso_red_upl", con, schema="e3", if_exists="append", index=False)
    print("Carga a e3 terminada.", flush=True)


if __name__ == "__main__":
    main()
