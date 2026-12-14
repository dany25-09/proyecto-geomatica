"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
07: distancia real caminando desde cada nodo hasta la estación TM más cercana
y el paradero SITP más cercano.

Pasos:
  1. Carga el grafo no dirigido (EPSG:9377, peso = longitud en metros).
  2. Engancha cada estación y paradero a su nodo más cercano y guarda
     la distancia de ese enganche.
  3. Conecta cada paradero al grafo con una arista de ese largo y calcula
     la ruta más corta con networkx.multi_source_dijkstra_path_length.
  4. Mide también la distancia en línea recta. El factor de rodeo
     (red / recta) solo entra si la recta supera 100 m.
  5. Resume por UPL: medianas, % de nodos a 300, 500 y 800 m, medianas
     sobre manzanas residenciales (estrato 1 a 6) e idx_red.
  6. Sumapaz queda sin métricas: no entra al grafo. UPL02 y UPL06
     conservan los nodos que caen dentro.

dist_red es la mediana, por UPL, de la distancia de red a la estación TM
más cercana. La distancia a SITP va en dist_red_sitp.
idx_red = 0,5 * TM normalizado + 0,5 * SITP normalizado, con min-max
invertido (1 = más cerca, 0 = más lejos), sobre las UPL que tienen las dos
distancias.

Manzanas: datos_crudos/manzanaestratificacion.gpkg (DEC-532).
Si no está, se baja de
https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data

Salidas:
  csv/e3_acceso_red_upl.csv
  csv/e3_sensibilidad_red.csv          (detalle por UPL)
  csv/e3_sensibilidad_ciudad.csv       (Tabla V, toda la ciudad)
  csv/e3_resumen.json
  datos_procesados/e3_estaciones_transporte.gpkg  (se reescribe con el enganche)
"""

from __future__ import annotations

import json

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from scipy.spatial import cKDTree
from shapely import points as shp_points
from shapely.strtree import STRtree

from e3_comun import (
    ACCESO_CSV,
    CRS,
    ESTACIONES_GPKG,
    GRAFO,
    MANZANAS_GEOJSON,
    MANZANAS_GPKG,
    MANZANAS_URL,
    N_UPL,
    RESUMEN_JSON,
    SENS_CIUDAD_CSV,
    SENS_CSV,
    SOCIO_CSV,
    UMBRAL_ENGANCHE_M,
    UMBRAL_RODEO_M,
    UMBRALES_M,
    cargar_upl,
    es_sumapaz,
)

SNAP_MANZANA_M = 400.0


def cargar_grafo() -> nx.Graph:
    if not GRAFO.exists():
        raise FileNotFoundError(
            f"No está {GRAFO}. Generarlo con: python scripts/06_red_peatonal_e3.py"
        )
    G = ox.load_graphml(GRAFO)
    H = nx.Graph()
    H.graph["crs"] = G.graph.get("crs", f"EPSG:{CRS}")
    for nodo, data in G.nodes(data=True):
        H.add_node(int(nodo), x=float(data["x"]), y=float(data["y"]))
    for u, v, data in G.edges(data=True):
        largo = float(data["length"])
        u, v = int(u), int(v)
        if u == v or largo <= 0:
            continue
        if H.has_edge(u, v) and H[u][v]["length"] <= largo:
            continue
        H.add_edge(u, v, length=largo)
    return H


def coordenadas(G: nx.Graph) -> tuple[np.ndarray, np.ndarray]:
    ids = np.empty(G.number_of_nodes(), dtype=np.int64)
    xy = np.empty((G.number_of_nodes(), 2), dtype=np.float64)
    for i, (nodo, data) in enumerate(G.nodes(data=True)):
        ids[i] = int(nodo)
        xy[i, 0] = data["x"]
        xy[i, 1] = data["y"]
    return ids, xy


def enganchar(gdf: gpd.GeoDataFrame, ids: np.ndarray, xy: np.ndarray) -> gpd.GeoDataFrame:
    """Nodo más cercano en el plano 9377 y distancia del enganche, en metros."""
    arbol = cKDTree(xy)
    dist, pos = arbol.query(np.column_stack([gdf.geometry.x, gdf.geometry.y]), k=1)
    gdf = gdf.copy()
    gdf["nodo_id"] = ids[pos]
    gdf["dist_enganche_m"] = np.round(dist, 1)
    gdf["en_red"] = gdf["dist_enganche_m"] <= UMBRAL_ENGANCHE_M
    return gdf


def distancia_recta(origen_xy: np.ndarray, destinos: gpd.GeoDataFrame) -> np.ndarray:
    """Metros en línea recta al punto de transporte más cercano."""
    if destinos.empty:
        return np.full(len(origen_xy), np.nan)
    arbol = STRtree(list(destinos.geometry))
    consulta = shp_points(origen_xy[:, 0], origen_xy[:, 1])
    ind, dist = arbol.query_nearest(consulta, return_distance=True, all_matches=False)
    salida = np.full(len(origen_xy), np.nan)
    salida[ind[0]] = dist
    return salida


def conectar_fuentes(G: nx.Graph, gdf: gpd.GeoDataFrame) -> list[int]:
    """Arista estación→nodo con peso = distancia de enganche. Devuelve las fuentes."""
    fuentes = []
    sid = -1
    for fila in gdf.loc[gdf["en_red"]].itertuples(index=False):
        G.add_node(sid, x=float(fila.geometry.x), y=float(fila.geometry.y))
        G.add_edge(sid, int(fila.nodo_id), length=float(fila.dist_enganche_m))
        fuentes.append(sid)
        sid -= 1
    return fuentes


def dijkstra(G: nx.Graph, fuentes: list[int], ids: np.ndarray) -> np.ndarray:
    if not fuentes:
        return np.full(len(ids), np.nan)
    dist = nx.multi_source_dijkstra_path_length(G, fuentes, weight="length")
    return np.array([dist.get(int(n), np.nan) for n in ids], dtype=float)


def factor(red: np.ndarray, recta: np.ndarray) -> np.ndarray:
    """Red / recta. Vacío si la recta no supera el umbral o el cociente no es usable."""
    with np.errstate(divide="ignore", invalid="ignore"):
        cociente = red / recta
    malo = (recta <= UMBRAL_RODEO_M) | ~np.isfinite(cociente) | (cociente < 1)
    cociente = cociente.astype(float)
    cociente[malo] = np.nan
    return cociente


def asignar_upl(ids: np.ndarray, xy: np.ndarray, upl: gpd.GeoDataFrame) -> pd.DataFrame:
    nodos = gpd.GeoDataFrame(
        {"nodo_id": ids},
        geometry=gpd.points_from_xy(xy[:, 0], xy[:, 1]),
        crs=CRS,
    )
    cruzado = gpd.sjoin(
        nodos,
        upl[["upl_id", "es_rural", "geometry"]],
        predicate="within",
        how="inner",
    )
    cruzado = cruzado.drop(columns=["index_right"], errors="ignore")
    return cruzado.drop_duplicates("nodo_id")


def asegurar_manzanas() -> None:
    """Usa la capa del repo. Si no está, la baja de datos.gov.co (DEC-532)."""
    if MANZANAS_GPKG.exists():
        return
    print(f"No está la capa de manzanas. Descargando {MANZANAS_URL}", flush=True)
    mz = gpd.read_file(MANZANAS_GEOJSON)
    if "ESTRATO" not in mz.columns:
        raise RuntimeError(
            "La descarga no trae ESTRATO. Bajar el GPKG a mano desde " + MANZANAS_URL
        )
    MANZANAS_GPKG.parent.mkdir(parents=True, exist_ok=True)
    mz.to_file(MANZANAS_GPKG, layer="ManzanaEstratificacion", driver="GPKG")


def manzanas_residenciales(
    G_ids: np.ndarray,
    xy: np.ndarray,
    distancias: pd.DataFrame,
    upl: gpd.GeoDataFrame,
    tm: gpd.GeoDataFrame,
    sitp: gpd.GeoDataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Mediana por UPL y el detalle para el porcentaje de la ciudad.

    Una manzana residencial (estrato 1 a 6) es un peso. El punto es el
    representative_point. La distancia de red es la del nodo enganchado
    si ese enganche no pasa de 400 m; si no, la manzana queda fuera del
    umbral. La recta se mide desde el punto de la manzana.
    """
    asegurar_manzanas()
    mz = gpd.read_file(MANZANAS_GPKG, layer="ManzanaEstratificacion", columns=["ESTRATO"])
    if mz.crs is None:
        raise RuntimeError("manzanaestratificacion.gpkg no trae CRS")
    mz = mz.to_crs(epsg=CRS)
    mz["estrato"] = pd.to_numeric(mz["ESTRATO"], errors="coerce")
    mz = mz.loc[mz["estrato"].between(1, 6), ["estrato", "geometry"]].copy()
    mz["geometry"] = mz.geometry.representative_point()

    mz = gpd.sjoin(mz, upl[["upl_id", "nombre", "geometry"]], predicate="within", how="inner")
    mz = mz.drop(columns=["index_right"], errors="ignore")
    mz = mz.loc[~mz["nombre"].map(es_sumapaz)].copy()

    arbol = cKDTree(xy)
    coords = np.column_stack([mz.geometry.x, mz.geometry.y])
    dist, pos = arbol.query(coords, k=1)
    mz["nodo_id"] = G_ids[pos]
    mz["snap_m"] = dist
    mz = mz.merge(distancias, on="nodo_id", how="left")
    lejos = mz["snap_m"] > SNAP_MANZANA_M
    mz.loc[lejos, ["dist_tm", "dist_sitp"]] = np.nan
    mz["recta_tm"] = distancia_recta(coords, tm)
    mz["recta_sitp"] = distancia_recta(coords, sitp)

    enganchadas = mz.loc[~lejos]
    por_upl = enganchadas.groupby("upl_id", as_index=False).agg(
        dist_red_mz=("dist_tm", "median"),
        dist_red_tm_mz=("dist_tm", "median"),
        dist_red_sitp_mz=("dist_sitp", "median"),
        n_manzanas_res=("nodo_id", "size"),
    )
    detalle = mz[
        ["upl_id", "dist_tm", "dist_sitp", "recta_tm", "recta_sitp", "snap_m"]
    ].copy()
    return por_upl, detalle


def tabla_sensibilidad(acceso: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for fila in acceso.itertuples(index=False):
        for modo in ("TM", "SITP"):
            for medida in ("red", "recta"):
                for umbral in UMBRALES_M:
                    col = f"pct_{medida}_{modo.lower()}_{umbral}"
                    filas.append(
                        {
                            "upl_id": fila.upl_id,
                            "modo": modo,
                            "medida": medida,
                            "umbral_m": umbral,
                            "pct_nodos": getattr(fila, col),
                        }
                    )
    return pd.DataFrame(filas)


def tabla_ciudad(nodos: pd.DataFrame, manzanas: pd.DataFrame) -> pd.DataFrame:
    """Porcentajes de la Tabla V para toda la ciudad, nodos y manzanas."""
    filas = []
    fuentes = (
        ("nodos", nodos),
        ("manzanas", manzanas),
    )
    for unidad, df in fuentes:
        for modo, red, recta in (
            ("TM", "dist_tm", "recta_tm"),
            ("SITP", "dist_sitp", "recta_sitp"),
        ):
            for medida, col in (("red", red), ("recta", recta)):
                for umbral in UMBRALES_M:
                    pct = float(df[col].le(umbral).mean() * 100) if len(df) else np.nan
                    filas.append(
                        {
                            "unidad": unidad,
                            "modo": modo,
                            "medida": medida,
                            "umbral_m": umbral,
                            "pct": round(pct, 1),
                            "n": int(len(df)),
                        }
                    )
    return pd.DataFrame(filas)


def redondear(df: pd.DataFrame) -> pd.DataFrame:
    metros = [
        "dist_red",
        "dist_red_tm",
        "dist_red_sitp",
        "dist_recta_tm",
        "dist_recta_sitp",
        "dist_red_mz",
        "dist_red_tm_mz",
        "dist_red_sitp_mz",
    ]
    factores = ["factor_rodeo", "factor_rodeo_tm", "factor_rodeo_sitp"]
    pct = [c for c in df.columns if c.startswith("pct_")]
    for col in metros:
        df[col] = df[col].round(1)
    for col in factores:
        df[col] = df[col].round(3)
    for col in pct:
        df[col] = df[col].round(1)
    df["idx_red"] = df["idx_red"].round(3)
    return df


def norm_inv(serie: pd.Series) -> pd.Series:
    """Min-max invertido: 1 es el más cerca y 0 el más lejos."""
    dmax = float(serie.max())
    dmin = float(serie.min())
    if not np.isfinite(dmax) or not np.isfinite(dmin):
        return pd.Series(np.nan, index=serie.index)
    if dmax == dmin:
        return pd.Series(1.0, index=serie.index)
    return (dmax - serie) / (dmax - dmin)


def cruzar_con_daniel(acceso: pd.DataFrame) -> None:
    socio = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})
    cruce = socio.merge(acceso, on="upl_id", how="outer", indicator=True)
    solo_daniel = cruce.loc[cruce["_merge"] == "left_only", "upl_id"].tolist()
    solo_e3 = cruce.loc[cruce["_merge"] == "right_only", "upl_id"].tolist()
    ambos = int((cruce["_merge"] == "both").sum())
    print(f"Cruce con e1_socioeconomico.csv: {ambos} de {N_UPL} UPL", flush=True)
    if ambos != N_UPL or solo_daniel or solo_e3 or acceso["upl_id"].nunique() != N_UPL:
        raise AssertionError(
            f"El cruce por upl_id no cierra. Solo Daniel: {solo_daniel}. Solo e3: {solo_e3}."
        )
    malos = acceso.loc[~acceso["upl_id"].str.match(r"^UPL\d{2}$"), "upl_id"].tolist()
    if malos:
        raise AssertionError(f"upl_id con formato distinto al de Daniel: {malos}")


def resumir(
    acceso: pd.DataFrame,
    nodos: pd.DataFrame,
    estaciones: gpd.GeoDataFrame,
    G: nx.Graph,
    ciudad: pd.DataFrame,
    cobertura_nodos: float,
) -> dict:
    urbano = acceso.loc[acceso["es_rural"] == 0].copy()
    nodos_urban = nodos.loc[~nodos["es_rural"].astype(bool)]
    mejor = urbano.loc[urbano["dist_red"].idxmin()]
    peor = urbano.loc[urbano["dist_red"].idxmax()]

    def pct_global(col: str) -> float:
        return round(float(nodos_urban[col].mean() * 100), 1)

    def ciudad_pct(unidad: str, modo: str, medida: str, umbral: int) -> float:
        fila = ciudad.loc[
            (ciudad["unidad"] == unidad)
            & (ciudad["modo"] == modo)
            & (ciudad["medida"] == medida)
            & (ciudad["umbral_m"] == umbral),
            "pct",
        ]
        return float(fila.iloc[0]) if len(fila) else float("nan")

    return {
        "crs": f"EPSG:{CRS}",
        "n_upl": int(len(acceso)),
        "n_upl_urbanas": int((acceso["es_rural"] == 0).sum()),
        "upl_rurales": acceso.loc[acceso["es_rural"] == 1, ["upl_id", "nombre", "dist_red"]].to_dict(
            "records"
        ),
        "n_nodos_urbanos": int(len(nodos_urban)),
        "n_aristas": int(G.number_of_edges()),
        "n_estaciones_tm": int((estaciones["tipo"] == "TM").sum()),
        "n_paraderos_sitp": int((estaciones["tipo"] == "SITP").sum()),
        "n_tm_en_red": int(((estaciones["tipo"] == "TM") & estaciones["en_red"]).sum()),
        "n_sitp_en_red": int(((estaciones["tipo"] == "SITP") & estaciones["en_red"]).sum()),
        "umbral_enganche_m": UMBRAL_ENGANCHE_M,
        "umbral_rodeo_m": UMBRAL_RODEO_M,
        "pct_nodos_con_ruta_tm": round(cobertura_nodos * 100, 1),
        "mediana_nodos_dist_red_m": round(float(nodos_urban["dist_tm"].median()), 1),
        "mediana_nodos_dist_tm_m": round(float(nodos_urban["dist_tm"].median()), 1),
        "mediana_nodos_dist_sitp_m": round(float(nodos_urban["dist_sitp"].median()), 1),
        "mediana_nodos_recta_tm_m": round(float(nodos_urban["recta_tm"].median()), 1),
        "mediana_nodos_recta_sitp_m": round(float(nodos_urban["recta_sitp"].median()), 1),
        "mediana_nodos_factor_rodeo_tm": round(float(nodos_urban["factor_tm"].median()), 3),
        "pct_nodos_red_tm_500": pct_global("bajo_tm_500"),
        "pct_nodos_red_sitp_500": pct_global("bajo_sitp_500"),
        "pct_nodos_recta_tm_500": pct_global("recta_tm_500"),
        "pct_nodos_recta_sitp_500": pct_global("recta_sitp_500"),
        "pct_manzanas_red_tm_500": ciudad_pct("manzanas", "TM", "red", 500),
        "pct_manzanas_recta_tm_500": ciudad_pct("manzanas", "TM", "recta", 500),
        "mediana_upl_dist_red_m": round(float(urbano["dist_red"].median()), 1),
        "mediana_upl_dist_sitp_m": round(float(urbano["dist_red_sitp"].median()), 1),
        "mediana_upl_factor_rodeo": round(float(urbano["factor_rodeo"].median()), 3),
        "mejor_upl_tm": {
            "upl_id": mejor["upl_id"],
            "nombre": mejor["nombre"],
            "dist_red_m": round(float(mejor["dist_red"]), 1),
            "idx_red": round(float(mejor["idx_red"]), 3),
        },
        "peor_upl_tm": {
            "upl_id": peor["upl_id"],
            "nombre": peor["nombre"],
            "dist_red_m": round(float(peor["dist_red"]), 1),
            "idx_red": round(float(peor["idx_red"]), 3),
        },
    }


def main() -> None:
    print("Cargando grafo, UPL y estaciones...", flush=True)
    G = cargar_grafo()
    print(f"  {G.number_of_nodes()} nodos, {G.number_of_edges()} aristas", flush=True)
    upl = cargar_upl()
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")
    if estaciones.crs is None or estaciones.crs.to_epsg() != CRS:
        estaciones = estaciones.to_crs(epsg=CRS)
    # Si el gpkg ya trae upl_id de una corrida anterior, el sjoin no debe
    # partir la columna en upl_id_left / upl_id_right.
    estaciones = estaciones.drop(columns=["upl_id", "index_right"], errors="ignore")

    ids, xy = coordenadas(G)
    print("Enganchando estaciones y paraderos...", flush=True)
    estaciones = enganchar(estaciones, ids, xy)
    for tipo in ("TM", "SITP"):
        sub = estaciones.loc[estaciones["tipo"] == tipo, "dist_enganche_m"]
        print(
            f"  {tipo}: {len(sub)} en el área, "
            f"{int((sub <= UMBRAL_ENGANCHE_M).sum())} a ≤ {UMBRAL_ENGANCHE_M:.0f} m del grafo, "
            f"enganche mediano {sub.median():.0f} m",
            flush=True,
        )

    print("Dijkstra de fuente múltiple (TM y SITP)...", flush=True)
    fuentes_tm = conectar_fuentes(G, estaciones.loc[estaciones["tipo"] == "TM"])
    dist_tm = dijkstra(G, fuentes_tm, ids)
    sinteticos = [n for n in G.nodes if int(n) < 0]
    G.remove_nodes_from(sinteticos)
    fuentes_sitp = conectar_fuentes(G, estaciones.loc[estaciones["tipo"] == "SITP"])
    dist_sitp = dijkstra(G, fuentes_sitp, ids)
    G.remove_nodes_from([n for n in G.nodes if int(n) < 0])

    cobertura = float(np.isfinite(dist_tm).mean())
    print(f"  nodos con ruta a TM: {cobertura * 100:.1f}%", flush=True)
    if cobertura < 0.999:
        raise RuntimeError(
            f"La componente mayor dejó {100 - cobertura * 100:.1f}% de nodos sin ruta a TM"
        )

    print("Línea recta, factor de rodeo y unión con las UPL...", flush=True)
    tm = estaciones.loc[estaciones["tipo"] == "TM"]
    sitp = estaciones.loc[estaciones["tipo"] == "SITP"]
    recta_tm = distancia_recta(xy, tm)
    recta_sitp = distancia_recta(xy, sitp)

    nodos = asignar_upl(ids, xy, upl)
    base = pd.DataFrame(
        {
            "nodo_id": ids,
            "dist_tm": dist_tm,
            "dist_sitp": dist_sitp,
            "recta_tm": recta_tm,
            "recta_sitp": recta_sitp,
            "factor_tm": factor(dist_tm, recta_tm),
            "factor_sitp": factor(dist_sitp, recta_sitp),
        }
    )
    for umbral in UMBRALES_M:
        base[f"bajo_tm_{umbral}"] = base["dist_tm"].le(umbral)
        base[f"bajo_sitp_{umbral}"] = base["dist_sitp"].le(umbral)
        base[f"recta_tm_{umbral}"] = base["recta_tm"].le(umbral)
        base[f"recta_sitp_{umbral}"] = base["recta_sitp"].le(umbral)
    nodos = nodos.merge(base, on="nodo_id", how="left")

    print("Manzanas residenciales (estrato 1-6)...", flush=True)
    mz_upl, mz_det = manzanas_residenciales(
        ids,
        xy,
        base[["nodo_id", "dist_tm", "dist_sitp"]],
        upl,
        tm,
        sitp,
    )
    print(f"  manzanas en el estudio (sin Sumapaz): {len(mz_det)}", flush=True)

    agg = {
        "dist_red": ("dist_tm", "median"),
        "dist_red_tm": ("dist_tm", "median"),
        "dist_red_sitp": ("dist_sitp", "median"),
        "dist_recta_tm": ("recta_tm", "median"),
        "dist_recta_sitp": ("recta_sitp", "median"),
        "factor_rodeo": ("factor_tm", "median"),
        "factor_rodeo_tm": ("factor_tm", "median"),
        "factor_rodeo_sitp": ("factor_sitp", "median"),
        "n_nodos": ("nodo_id", "size"),
    }
    for umbral in UMBRALES_M:
        agg[f"pct_red_tm_{umbral}"] = (f"bajo_tm_{umbral}", "mean")
        agg[f"pct_red_sitp_{umbral}"] = (f"bajo_sitp_{umbral}", "mean")
        agg[f"pct_recta_tm_{umbral}"] = (f"recta_tm_{umbral}", "mean")
        agg[f"pct_recta_sitp_{umbral}"] = (f"recta_sitp_{umbral}", "mean")
    por_upl = nodos.groupby("upl_id").agg(**agg).reset_index()
    for col in por_upl.columns:
        if col.startswith("pct_"):
            por_upl[col] = por_upl[col] * 100

    acceso = upl[["upl_id", "nombre", "es_rural", "geometry"]].merge(por_upl, on="upl_id", how="left")
    acceso = acceso.merge(mz_upl, on="upl_id", how="left")
    acceso["es_rural"] = acceso["es_rural"].astype(int)
    metricas = [c for c in acceso.columns if c not in ("upl_id", "nombre", "es_rural", "geometry")]
    fuera = acceso["nombre"].map(es_sumapaz)
    acceso.loc[fuera, metricas] = np.nan
    acceso.loc[fuera, "n_nodos"] = 0

    con_dato = acceso["dist_red"].notna() & acceso["dist_red_sitp"].notna() & ~fuera
    acceso["idx_red"] = np.nan
    if not con_dato.any():
        raise RuntimeError("No hay dist_red para armar idx_red")
    acceso.loc[con_dato, "idx_red"] = (
        0.5 * norm_inv(acceso.loc[con_dato, "dist_red"]).to_numpy()
        + 0.5 * norm_inv(acceso.loc[con_dato, "dist_red_sitp"]).to_numpy()
    )

    for uid in ("UPL02", "UPL06"):
        valor = acceso.loc[acceso["upl_id"] == uid, "dist_red"]
        if valor.empty or pd.isna(valor.iloc[0]):
            raise RuntimeError(f"{uid} quedó sin distancia de red. Faltan nodos dentro de la UPL.")
    if acceso.loc[fuera, "dist_red"].notna().any():
        raise RuntimeError("Sumapaz no debería tener dist_red")

    acceso = redondear(acceso)
    tabla = acceso.drop(columns=["geometry"]).sort_values("upl_id")
    sensibilidad = tabla_sensibilidad(tabla)
    sumapaz_ids = set(upl.loc[upl["nombre"].map(es_sumapaz), "upl_id"])
    nodos_ciudad = nodos.loc[~nodos["upl_id"].isin(sumapaz_ids)].copy()
    ciudad = tabla_ciudad(nodos_ciudad, mz_det)

    ACCESO_CSV.parent.mkdir(exist_ok=True)
    tabla.to_csv(ACCESO_CSV, index=False, encoding="utf-8")
    sensibilidad.to_csv(SENS_CSV, index=False, encoding="utf-8")
    ciudad.to_csv(SENS_CIUDAD_CSV, index=False, encoding="utf-8")
    print(f"  -> {ACCESO_CSV}", flush=True)
    print(f"  -> {SENS_CSV}", flush=True)
    print(f"  -> {SENS_CIUDAD_CSV}", flush=True)

    estaciones = gpd.sjoin(
        estaciones,
        upl[["upl_id", "geometry"]],
        predicate="within",
        how="left",
    ).drop(columns=["index_right"], errors="ignore")
    estaciones = estaciones.drop_duplicates(["tipo", "id_fuente"])
    if "upl_id_left" in estaciones.columns or "upl_id_right" in estaciones.columns:
        raise RuntimeError("El cruce de estaciones partió upl_id. Hay que quitarla antes del sjoin.")
    if ESTACIONES_GPKG.exists():
        ESTACIONES_GPKG.unlink()
    estaciones.to_file(ESTACIONES_GPKG, layer="estaciones", driver="GPKG")

    cruzar_con_daniel(tabla)
    idx = tabla.loc[tabla["idx_red"].notna(), "idx_red"]
    if ((idx < 0) | (idx > 1)).any():
        raise RuntimeError("idx_red salió del intervalo 0 a 1")
    resumen = resumir(tabla, nodos, estaciones, G, ciudad, cobertura)
    RESUMEN_JSON.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  -> {RESUMEN_JSON}", flush=True)
    print(json.dumps(resumen, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
