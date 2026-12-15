"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
08: carga del eje a PostGIS (esquema e3).

Requiere sql/e3_esquema.sql ya ejecutado, o lo ejecuta él mismo si hay conexión.

No abre una base si no se define POSTGIS_DSN. Ejemplo:

  set POSTGIS_DSN=postgresql+psycopg2://usuario:clave@127.0.0.1:15432/geomatica
  python scripts/08_carga_postgis_e3.py

Hacen falta sqlalchemy, psycopg2-binary y geoalchemy2.

nodo_id se guarda como INTEGER, el tipo de Kevin en sql/schema.sql.
El osmid no cabe en ese tipo: aquí se numera 1..n y las aristas y las
estaciones usan el mismo número. La columna en_red sí va a la tabla.
El nombre de la UPL se conserva.
"""

from __future__ import annotations

import os

import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon
from shapely import wkt

from e3_comun import ACCESO_CSV, CRS, ESQUEMA_SQL, ESTACIONES_GPKG, GRAFO, UPL_GPKG

# Tope de INTEGER en PostgreSQL. Los osmid de OSM lo superan.
INT_MAX = 2_147_483_647

COLUMNAS_NODOS = ["nodo_id", "upl_id", "geom"]
COLUMNAS_RED = ["nodo_origen", "nodo_destino", "longitud_m", "tipo", "geom"]
COLUMNAS_EST = [
    "nombre",
    "tipo",
    "id_fuente",
    "upl_id",
    "nodo_id",
    "dist_enganche_m",
    "en_red",
    "geom",
]
COLUMNAS_ACCESO = [
    "upl_id",
    "nombre",
    "es_rural",
    "dist_red",
    "dist_red_tm",
    "dist_red_sitp",
    "dist_recta_tm",
    "dist_recta_sitp",
    "factor_rodeo",
    "factor_rodeo_tm",
    "factor_rodeo_sitp",
    "pct_red_tm_300",
    "pct_red_tm_500",
    "pct_red_tm_800",
    "pct_red_sitp_300",
    "pct_red_sitp_500",
    "pct_red_sitp_800",
    "pct_recta_tm_300",
    "pct_recta_tm_500",
    "pct_recta_tm_800",
    "pct_recta_sitp_300",
    "pct_recta_sitp_500",
    "pct_recta_sitp_800",
    "dist_red_mz",
    "dist_red_tm_mz",
    "dist_red_sitp_mz",
    "idx_red",
    "n_nodos",
    "n_manzanas_res",
    "geom",
]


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


def _multipol(geom):
    if geom is None or geom.is_empty:
        return None
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    if isinstance(geom, MultiPolygon):
        return geom
    return None


def _como_bool(serie: pd.Series) -> pd.Series:
    return serie.map(lambda v: str(v).strip().lower() in {"true", "1", "1.0"})


def _vaciar_nulos(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """NaN no entra en PostgreSQL. La geometría se deja como está."""
    salida = gdf.copy()
    for col in salida.columns:
        if col == "geom":
            continue
        salida[col] = salida[col].where(salida[col].notna(), None)
    return salida


def _mapa_entero(ids) -> dict[int, int]:
    """osmid -> 1..n, todos dentro de INTEGER."""
    vistos = []
    ya = set()
    for valor in ids:
        if valor is None or (isinstance(valor, float) and pd.isna(valor)):
            continue
        nodo = int(valor)
        if nodo not in ya:
            ya.add(nodo)
            vistos.append(nodo)
    mapa = {osm: i for i, osm in enumerate(vistos, start=1)}
    if mapa and max(mapa.values()) > INT_MAX:
        raise RuntimeError("Hay más nodos que los que caben en INTEGER")
    return mapa


def capas():
    """Arma las cuatro capas del esquema a partir del grafo, las estaciones y el CSV."""
    if not GRAFO.exists():
        raise FileNotFoundError("Falta el grafo. Corre scripts/06_red_peatonal_e3.py")
    G = ox.load_graphml(GRAFO)
    acceso = pd.read_csv(ACCESO_CSV, dtype={"upl_id": str})
    upl = gpd.read_file(UPL_GPKG, layer="upl")[["upl_id", "geometry"]]
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")

    nodos = gpd.GeoDataFrame(
        {"nodo_id": [int(n) for n in G.nodes]},
        geometry=gpd.points_from_xy(
            [float(d["x"]) for _, d in G.nodes(data=True)],
            [float(d["y"]) for _, d in G.nodes(data=True)],
        ),
        crs=CRS,
    )
    asignados = gpd.sjoin(
        nodos[["nodo_id", "geometry"]],
        upl,
        predicate="within",
        how="left",
    ).drop(columns=["index_right"], errors="ignore")
    asignados = asignados.drop_duplicates("nodo_id")
    nodos = nodos.merge(asignados[["nodo_id", "upl_id"]], on="nodo_id", how="left")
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
    if "en_red" not in estaciones.columns:
        estaciones["en_red"] = False
    estaciones["en_red"] = _como_bool(estaciones["en_red"])
    estaciones["nombre"] = estaciones["nombre"].fillna("").astype(str) if "nombre" in estaciones.columns else ""

    # El nombre viene del CSV de acceso. No se borra.
    if "nombre" not in acceso.columns or acceso["nombre"].isna().any() or (acceso["nombre"].astype(str).str.strip() == "").any():
        raise RuntimeError("e3_acceso_red_upl.csv no trae nombre para todas las UPL")
    acceso_gdf = upl.merge(acceso, on="upl_id", how="right")
    acceso_gdf["geometry"] = acceso_gdf.geometry.map(_multipol)
    acceso_gdf["es_rural"] = _como_bool(acceso_gdf["es_rural"])
    for col in ("n_nodos", "n_manzanas_res"):
        acceso_gdf[col] = pd.to_numeric(acceso_gdf[col], errors="coerce").round().astype("Int64")
    acceso_gdf = acceso_gdf.rename_geometry("geom")

    mapa = _mapa_entero(list(nodos["nodo_id"]) + list(red["nodo_origen"]) + list(red["nodo_destino"]))
    nodos["nodo_id"] = nodos["nodo_id"].map(mapa).astype(int)
    red["nodo_origen"] = red["nodo_origen"].map(mapa).astype(int)
    red["nodo_destino"] = red["nodo_destino"].map(mapa).astype(int)
    if "nodo_id" in estaciones.columns:
        estaciones["nodo_id"] = pd.to_numeric(estaciones["nodo_id"], errors="coerce")
        estaciones["nodo_id"] = estaciones["nodo_id"].map(
            lambda v: mapa.get(int(v)) if pd.notna(v) and int(v) in mapa else None
        )
    else:
        estaciones["nodo_id"] = None

    nodos = _vaciar_nulos(nodos[COLUMNAS_NODOS])
    red = _vaciar_nulos(red[COLUMNAS_RED])
    estaciones = _vaciar_nulos(estaciones[COLUMNAS_EST])
    acceso_gdf = _vaciar_nulos(acceso_gdf[COLUMNAS_ACCESO])
    return nodos, red, estaciones, acceso_gdf


def validar(nodos, red, estaciones, acceso) -> None:
    """El gpkg no puede mandar columnas que la tabla no tiene, ni perder el nombre."""
    if "en_red" not in estaciones.columns:
        raise RuntimeError("Falta en_red en estaciones; la tabla e3.estaciones_transporte la espera")
    if list(estaciones.columns) != COLUMNAS_EST:
        raise RuntimeError(f"Columnas de estaciones distintas al esquema: {list(estaciones.columns)}")
    if acceso["nombre"].isna().any():
        raise RuntimeError("e3.acceso_red_upl.nombre quedaría vacía")
    for serie in (nodos["nodo_id"], red["nodo_origen"], red["nodo_destino"]):
        if serie.max() > INT_MAX or serie.min() < 1:
            raise RuntimeError("nodo_id no cabe en INTEGER o no es el id correlativo")
    print(
        f"Capas listas: {len(nodos)} nodos, {len(red)} aristas, "
        f"{len(estaciones)} paraderos, {len(acceso)} UPL. "
        f"en_red={int(estaciones['en_red'].sum())} nombre UPL completo.",
        flush=True,
    )


def main() -> None:
    nodos, red, estaciones, acceso = capas()
    validar(nodos, red, estaciones, acceso)

    dsn = os.environ.get("POSTGIS_DSN", "").strip()
    if not dsn:
        print(
            "No hay POSTGIS_DSN. El esquema queda en sql/e3_esquema.sql "
            "y no se abrió ninguna base.\n"
            "Para cargar:\n"
            "  set POSTGIS_DSN=postgresql+psycopg2://usuario:clave@127.0.0.1:15432/geomatica\n"
            "  python scripts/08_carga_postgis_e3.py",
            flush=True,
        )
        return
    if not dsn.startswith("postgresql+psycopg2://"):
        raise RuntimeError("POSTGIS_DSN debe empezar por postgresql+psycopg2://")

    from sqlalchemy import create_engine, text

    print(
        f"Cargando a {dsn.split('@')[-1]}: "
        f"{len(nodos)} nodos, {len(red)} aristas, {len(estaciones)} paraderos, {len(acceso)} UPL",
        flush=True,
    )
    engine = create_engine(dsn)
    sql = ESQUEMA_SQL.read_text(encoding="utf-8")
    sql = sql.split("/*", 1)[0]
    with engine.begin() as con:
        con.execute(text(sql))
        for tabla in ("nodos_peatonales", "red_peatonal", "estaciones_transporte", "acceso_red_upl"):
            con.execute(text(f"LOCK TABLE e3.{tabla} IN SHARE ROW EXCLUSIVE MODE"))
            if con.execute(text(f"SELECT EXISTS (SELECT 1 FROM e3.{tabla})")).scalar_one():
                raise RuntimeError(f"e3.{tabla} contiene datos. Carga cancelada sin reemplazarlos.")
        nodos.to_postgis("nodos_peatonales", con, schema="e3", if_exists="append", index=False)
        red.to_postgis("red_peatonal", con, schema="e3", if_exists="append", index=False)
        estaciones.to_postgis(
            "estaciones_transporte", con, schema="e3", if_exists="append", index=False
        )
        acceso.to_postgis("acceso_red_upl", con, schema="e3", if_exists="append", index=False)
    print("Carga a e3 terminada.", flush=True)


if __name__ == "__main__":
    main()
