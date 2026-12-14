"""Valida la capa compartida. Con --cargar actualiza comun.upl en PostGIS."""
import argparse
import csv
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = {f"UPL{i:02}" for i in range(1, 34)}


def verificar(ids, fuente):
    if len(ids) != len(IDS) or set(ids) != IDS:
        raise ValueError(f"{fuente}: se esperaba una fila por UPL01–UPL33")


def leer():
    ruta = ROOT / "datos_procesados/upl_9377.gpkg"
    with sqlite3.connect(ruta.as_uri() + "?mode=ro", uri=True) as db:
        meta = db.execute("SELECT geometry_type_name,srs_id FROM gpkg_geometry_columns "
                          "WHERE table_name='upl' AND column_name='geom'").fetchone()
        if meta != ("MULTIPOLYGON", 9377):
            raise ValueError(f"Geometría o SRID inesperado: {meta}")
        filas = db.execute("SELECT upl_id,nombre,geom FROM upl ORDER BY upl_id").fetchall()
    verificar([f[0] for f in filas], ruta)
    for uid, nombre, geom in filas:
        if not nombre or not geom or geom[:2] != b"GP" or geom[3] & 16:
            raise ValueError(f"{uid}: falta nombre o geometría válida")
    for archivo in ("e1_socioeconomico", "e2_cob_transporte", "e3_acceso_red_upl"):
        with (ROOT / "csv" / (archivo + ".csv")).open(encoding="utf-8-sig") as f:
            verificar([r["upl_id"] for r in csv.DictReader(f)], archivo)
    return ruta


def atributos():
    """Localidad de mayor intersección territorial según el eje E1."""
    ruta = ROOT / "datos_crudos/unidadplaneamientolocal.gpkg"
    with sqlite3.connect(ruta.as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT trim(CODIGO_UPL), SECTOR, VOCACION FROM UnidadPlaneamientoLocal"
        ).fetchall()
    verificar([r[0] for r in rows], ruta)
    with (ROOT / "csv/e1_socioeconomico.csv").open(encoding="utf-8-sig") as f:
        socio = list(csv.DictReader(f))
    verificar([r["upl_id"] for r in socio], "e1_socioeconomico")
    localidades = {r["upl_id"]: r["localidad"] for r in socio}
    resultado = {}
    for uid, sector, vocacion in rows:
        campos = dict(localidad=localidades[uid], sector=sector, vocacion=vocacion)
        for campo, valor in campos.items():
            if not valor or not valor.strip():
                raise ValueError(f"{uid}: falta {campo} en los insumos")
        resultado[uid] = {k: v.strip() for k, v in campos.items()}
    return resultado


def cargar(ruta, atributos_upl):
    import geopandas as gpd
    from sqlalchemy import create_engine, text
    upl = gpd.read_file(ruta, layer="upl")
    if not (upl.geometry.is_valid & ~upl.geometry.is_empty &
            upl.geom_type.eq("MultiPolygon")).all():
        raise ValueError("Revisar geometrías de la capa upl")
    datos = [dict(uid=r.upl_id, nombre=r.nombre, wkb=r.geometry.wkb,
                  **atributos_upl[r.upl_id])
             for r in upl.itertuples()]
    with create_engine(os.environ["POSTGIS_DSN"]).begin() as db:
        db.execute(text("""
            INSERT INTO comun.upl (upl_id,nombre,geom,area_ha,localidad,sector,vocacion)
            SELECT :uid,:nombre,g,ST_Area(g)/10000,:localidad,:sector,:vocacion
            FROM (SELECT ST_GeomFromWKB(:wkb,9377) AS g) AS fuente
            ON CONFLICT (upl_id) DO UPDATE SET nombre=excluded.nombre,
                geom=excluded.geom,area_ha=excluded.area_ha,
                localidad=excluded.localidad,sector=excluded.sector,vocacion=excluded.vocacion
        """), datos)
        verificar(list(db.execute(text("SELECT upl_id FROM comun.upl")).scalars()), "comun.upl")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cargar", action="store_true")
    args = parser.parse_args()
    ruta = leer()
    print("33 UPL únicas en la capa y los tres CSV. MultiPolygon, EPSG:9377.")
    attrs = atributos()
    print("33 UPL con localidad, sector y vocación completos en las fuentes.")
    if args.cargar:
        cargar(ruta, attrs)
        print("Carga confirmada en comun.upl.")
