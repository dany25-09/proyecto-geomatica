"""Conteos reales y carga inicial opcional. Solo usa el servicio Compose del proyecto."""
import argparse
import csv
import sqlite3
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CMD = ["docker", "compose", "exec", "-T", "postgis", "psql", "-X", "-v",
       "ON_ERROR_STOP=1", "-U", "geomatica", "-d", "geomatica"]
IDS = {f"UPL{i:02}" for i in range(1, 34)}


def validar(ok, mensaje):
    if not ok:
        raise ValueError(mensaje)


def ejecutar(archivo):
    archivo.seek(0)
    subprocess.run(CMD, cwd=ROOT, stdin=archivo, check=True)


def conteos():
    with (ROOT / "sql/14_conteos.sql").open("rb") as archivo:
        ejecutar(archivo)
    grafo = PROC / "e3_grafo.graphml"
    print("Grafo local:", "presente" if grafo.is_file() else "ausente", flush=True)


def capa(nombre, tabla, campos, tipo):
    ruta = PROC / (nombre + ".gpkg")
    with sqlite3.connect(ruta.as_uri() + "?mode=ro", uri=True) as db:
        meta = db.execute("SELECT geometry_type_name,srs_id FROM gpkg_geometry_columns "
                          "WHERE table_name=? AND column_name='geom'", (tabla,)).fetchone()
        validar(meta == (tipo, 9377), f"Revisar capa o CRS de {nombre}")
        for *attrs, g in db.execute(f"SELECT {campos},geom FROM {tabla}"):
            validar(g and g[:2] == b"GP" and not g[3] & 48, f"Geometría inválida en {nombre}")
            offset = 8 + (0, 32, 48, 48, 64)[(g[3] >> 1) & 7]
            validar(struct.unpack_from("<i" if g[3] & 1 else ">i", g, 4)[0] == 9377,
                    "SRID inesperado")
            yield (*attrs, g[offset:].hex())


def transporte():
    filas = []
    for nombre, uid, geom in capa("estaciones_tm_9377", "estaciones", "nombre,upl_id", "POINT"):
        filas.append(("TM", nombre, uid, geom))
    validar(len(filas) == 152 and sum(x[2] in IDS for x in filas) == 148, "Revisar TM")
    claves = set()
    for tipo, nombre, uid, clave, geom in capa("e3_estaciones_transporte", "estaciones",
                                              "tipo,nombre,upl_id,id_fuente", "POINT"):
        if tipo == "SITP":
            validar(uid in IDS and clave is not None and clave not in claves, "Revisar paraderos")
            claves.add(clave)
            filas.append((tipo, nombre, uid, geom))
    zonas = list(capa("zonas_sitp_9377", "sitp", "nombre", "MULTIPOLYGON"))
    validar(len(claves) == 7598 and len(zonas) == 9, "Revisar puntos y zonas SITP")
    validar(all(n and (u is None or u in IDS) for _, n, u, _ in filas), "Nombre o UPL no válido")
    print("E2: 152 TM, 7598 paraderos, 9 zonas. Se omiten las 148 TM repetidas en E3.", flush=True)
    # Los nombres pueden traer saltos de línea en las fuentes.
    return [(t, " ".join(n.split()), u, g) for t,n,u,g in filas], [
        (" ".join(n.split()), g) for n,g in zonas
    ]


def poblacion():
    import pandas as pd
    d = pd.read_csv(ROOT / "csv/e1_socioeconomico.csv", index_col="upl_id")
    validar(len(d) == 33 and set(d.index) == IDS and d.poblacion.notna().all()
            and d.poblacion.sum() == 7918660, "Revisar población 2024")
    return d[["poblacion", "estrato_moda", "n_manzanas"]].astype("Int64")


def manzanas(d):
    import geopandas as gpd
    import pandas as pd
    import shapely
    m = gpd.read_file(ROOT / "datos_crudos/manzanaestratificacion.gpkg",
                      layer="ManzanaEstratificacion", columns=["ESTRATO"]).to_crs(9377)
    u = gpd.read_file(PROC / "upl_9377.gpkg", layer="upl")
    validar(u.crs.to_epsg() == 9377 and set(u.upl_id) == IDS, "Revisar capa UPL")
    m["ESTRATO"] = pd.to_numeric(m.ESTRATO, errors="coerce")
    m = m.dropna(subset=["ESTRATO"]).copy()
    validar(m.ESTRATO.isin(range(7)).all(), "Estrato fuera del rango 0 a 6")
    pts = m.copy()
    pts["geometry"] = m.geometry.representative_point()
    j = gpd.sjoin(pts, u[["upl_id", "geometry"]], how="inner", predicate="within")
    validar(j.index.is_unique and len(j) == 44251, "Revisar asignación de manzanas")
    grupos = j.groupby("upl_id").ESTRATO
    n = grupos.size().reindex(d.index, fill_value=0)
    moda = grupos.apply(lambda x: x.mode().iloc[0]).reindex(d.index).astype("Int64")
    validar(n.eq(d.n_manzanas.fillna(0)).all() and moda.equals(d.estrato_moda),
            "El conteo o la moda difieren del CSV de E1")
    print(f"E1: {len(j)} manzanas asignadas, {len(m)-len(j)} sin asignar.", flush=True)
    for idx, uid, estrato in j[["upl_id","ESTRATO"]].itertuples(name=None):
        geom = m.geometry.at[idx]
        yield uid, int(estrato), shapely.to_wkb(geom, hex=True, output_dimension=2)


def copiar(f, tabla, filas):
    f.write(f"COPY {tabla} FROM STDIN WITH (FORMAT csv);\n")
    w = csv.writer(f, lineterminator="\n")
    for fila in filas:
        validar(not any(isinstance(x, str) and any(c in x for c in "\r\n\x00")
                        for x in fila), "Caracteres no admitidos en COPY")
        w.writerow(fila)
    f.write("\\.\n")


def resumen_red():
    """Verifica agregados sin inferir la topología que falta."""
    import pandas as pd
    red = pd.read_csv(ROOT / "csv/e3_acceso_red_upl.csv", index_col="upl_id")
    validar(len(red) == 33 and set(red.index) == IDS, "Revisar claves E3")
    con = red.loc[red.idx_red.notna()]
    validar(set(red.index)-set(con.index) == {"UPL01","UPL02","UPL06"},
            "Revisar exclusiones de E3")
    validar(con.n_nodos.sum() == 150302 and con.n_manzanas_res.sum() == 38636,
            "Revisar totales de E3")
    for col, referencia in [("pct_red_tm_500", 11.5), ("pct_red_sitp_500", 94.1),
                            ("pct_recta_tm_500", 25.9), ("pct_recta_sitp_500", 97.8)]:
        validar(con[col].between(0,100).all(), f"Revisar {col}")
        pct = (con[col] * con.n_nodos).sum() / con.n_nodos.sum()
        validar(abs(pct - referencia) <= 0.1, f"Revisar {col}")
    print("E3 (CSV): 150302 nodos y 38636 manzanas residenciales conectadas. Sin validar topología.",
          flush=True)


def preparar(f, eje, guardar):
    f.write("BEGIN; SET LOCAL lock_timeout='8s'; SET LOCAL client_encoding='UTF8';\n")
    f.write("""DO $$ BEGIN
    IF (SELECT count(*) FROM comun.upl) <> 33 OR
       (SELECT count(*) FROM e4.acceso_upl JOIN comun.upl USING(upl_id)) <> 33 THEN
        RAISE EXCEPTION 'Revisar comun.upl y E4 antes de continuar';
    END IF; END $$;
""")
    if eje in ("e1", "ambos"):
        d = poblacion()
        f.write("CREATE TEMP TABLE pob(uid text PRIMARY KEY,p integer,m smallint);\n")
        copiar(f, "pob", ((i, int(r.poblacion), None if str(r.estrato_moda) == "<NA>"
                          else int(r.estrato_moda)) for i, r in d.iterrows()))
        f.write("CREATE TEMP TABLE mz(uid text,e smallint,w text);\n")
        copiar(f, "mz", manzanas(d))
        f.write((ROOT / "sql/14_e1.sql").read_text(encoding="utf-8") + "\n")
    if eje in ("e2", "ambos"):
        puntos, zonas = transporte()
        f.write("CREATE TEMP TABLE puntos(t text,n text,uid text,w text);\n")
        copiar(f, "puntos", puntos)
        f.write("CREATE TEMP TABLE zonas(n text,w text);\n")
        copiar(f, "zonas", zonas)
        f.write((ROOT / "sql/14_e2.sql").read_text(encoding="utf-8") + "\n")
    if guardar:
        tablas = []
        if eje in ("e1", "ambos"):
            tablas.extend([("e1.poblacion", "upl_id,anio,poblacion,estrato_moda", "p_ok"),
                           ("e1.estrato", "upl_id,estrato,geom", "m_ok")])
        if eje in ("e2", "ambos"):
            tablas.extend([("e2.estaciones_transporte", "tipo,nombre,upl_id,geom", "t_ok"),
                           ("e2.sitp", "nombre,geom", "z_ok")])
        for tabla, _, _ in tablas:
            f.write(f"""LOCK TABLE {tabla} IN SHARE ROW EXCLUSIVE MODE;
DO $$ BEGIN IF EXISTS (SELECT 1 FROM {tabla}) THEN
RAISE EXCEPTION '{tabla} contiene datos. Se cancela toda la carga';
END IF; END $$;
""")
        for tabla, cols, origen in tablas:
            f.write(f"INSERT INTO {tabla} ({cols}) SELECT * FROM {origen};\n")
        f.write("COMMIT;\n")
    else:
        f.write("ROLLBACK;\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--solo-csv", action="store_true", help="Validar E3 sin acceder a PostGIS")
    grupo.add_argument("--probar", action="store_true")
    grupo.add_argument("--cargar", action="store_true")
    p.add_argument("--eje", choices=["e1","e2","ambos"], default="ambos")
    args = p.parse_args()
    if args.solo_csv:
        resumen_red()
        raise SystemExit(0)
    conteos()
    if args.probar or args.cargar:
        resumen_red()
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="") as f:
            preparar(f, args.eje, args.cargar)
            f.flush()
            ejecutar(f)
        if args.cargar:
            conteos()
        else:
            print("Prueba terminada sin guardar cambios.")
