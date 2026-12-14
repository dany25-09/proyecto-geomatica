"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
11: figuras del eje de accesibilidad peatonal por red.

  - Fig. 2  Diagrama del flujo metodológico del proyecto completo.
  - Fig. 7  Mapa coroplético de idx_red por UPL.
  - Fig. 12 Red peatonal y rutas más cortas: una UPL periférica del sur
            y una del nororiente.

Las tres salen a 300 dpi. Los mapas llevan norte, escala, leyenda, fuente
y el SRID de cálculo (EPSG:9377). El diagrama no es un mapa: lo dice en
el pie, junto con la fuente y el SRID.

Salidas:
  figuras/fig02_flujo_metodologico.png
  figuras/fig07_acceso_red_upl.png
  figuras/fig12_rutas_peatonales.png
"""

from __future__ import annotations

import numpy as np
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
import osmnx as ox
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
from shapely import contains_xy
from shapely.geometry import LineString

from e3_comun import ACCESO_CSV, CRS, ESTACIONES_GPKG, FIG, GRAFO, cargar_upl

DPI = 300
FUENTE = (
    "Fuentes: UPL, SDP/IDECA (POT, Decreto 555 de 2021); "
    "estaciones y paraderos, TransMilenio S.A.; red peatonal, OpenStreetMap vía OSMnx (walk). "
    f"Cálculo en EPSG:{CRS}."
)


def _barra_escala(ax, bounds, frac=0.22):
    xmin, ymin, xmax, ymax = bounds
    ancho = xmax - xmin
    alto = ymax - ymin
    objetivo = ancho * frac
    pasos = [200, 500, 1000, 2000, 5000, 10000, 20000]
    largo = min(pasos, key=lambda p: abs(p - objetivo))
    x0 = xmin + ancho * 0.05
    y0 = ymin + alto * 0.05
    h = alto * 0.012
    ax.add_patch(plt.Rectangle((x0, y0), largo, h, facecolor="#111111", edgecolor="#111111", zorder=5))
    texto = f"{largo / 1000:.0f} km" if largo >= 1000 else f"{largo:.0f} m"
    ax.text(x0 + largo / 2, y0 + h * 2.4, texto, ha="center", va="bottom", fontsize=7, zorder=5)


def _flecha_norte(ax, bounds):
    xmin, ymin, xmax, ymax = bounds
    x = xmax - (xmax - xmin) * 0.07
    y0 = ymin + (ymax - ymin) * 0.08
    dy = (ymax - ymin) * 0.07
    ax.annotate(
        "N",
        xy=(x, y0 + dy),
        xytext=(x, y0),
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4),
        zorder=5,
    )


def fig02_flujo() -> None:
    fig, ax = plt.subplots(figsize=(10.5, 7.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 78)
    ax.set_axis_off()

    def caja(x, y, w, h, texto, color):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.3,rounding_size=0.8",
                facecolor=color,
                edgecolor="#333333",
                linewidth=0.8,
            )
        )
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=8)

    def flecha(x1, y1, x2, y2):
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=12,
                linewidth=0.9,
                color="#333333",
            )
        )

    caja(3, 62, 18, 12, "UPL\ny población\nDANE 2024", "#d6e6f5")
    caja(24, 62, 22, 12, "Estrato\npor manzana\n(DEC-532)", "#d6e6f5")
    caja(49, 62, 22, 12, "Estaciones TM\ny paraderos\nSITP", "#d6e6f5")
    caja(74, 62, 22, 12, "Red peatonal\nOSMnx walk", "#d6e6f5")
    for x in (12, 35, 60, 85):
        flecha(x, 62, x, 56)

    caja(18, 44, 64, 12, "Limpieza, reproyección a EPSG:9377\ny carga en PostGIS (esquemas e1–e4)", "#f6e7c1")
    flecha(38, 44, 28, 38)
    flecha(62, 44, 72, 38)

    caja(8, 24, 36, 14, "Accesibilidad por buffers\n300, 500 y 800 m\n(cobertura del transporte)", "#c7eae5")
    caja(56, 24, 36, 14, "Accesibilidad por red peatonal\nDijkstra, peso = metros\n(distancia real caminando)", "#f6cfc4")
    flecha(26, 24, 42, 18)
    flecha(74, 24, 58, 18)

    caja(28, 8, 44, 10, "Índice de acceso por UPL\ny cruce con estrato y población", "#d9ead3")

    ax.set_title(
        "Flujo metodológico: desigualdad en el acceso al transporte público\nBogotá D.C., por Unidad de Planeamiento Local",
        fontsize=11,
        pad=8,
    )
    leyenda = [
        Patch(facecolor="#d6e6f5", edgecolor="#333333", label="Datos"),
        Patch(facecolor="#f6e7c1", edgecolor="#333333", label="PostGIS"),
        Patch(facecolor="#c7eae5", edgecolor="#333333", label="Buffers"),
        Patch(facecolor="#f6cfc4", edgecolor="#333333", label="Red peatonal"),
        Patch(facecolor="#d9ead3", edgecolor="#333333", label="Índice y cruce con estrato"),
    ]
    ax.legend(handles=leyenda, loc="lower left", fontsize=7, framealpha=0.95, title="Etapas")
    fig.text(
        0.01,
        0.012,
        "Figura esquemática: no tiene norte ni escala territorial. " + FUENTE,
        fontsize=6.5,
        ha="left",
        va="bottom",
    )
    out = FIG / "fig02_flujo_metodologico.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> {out}", flush=True)


def fig07_coropletico(upl: gpd.GeoDataFrame, acceso: pd.DataFrame) -> None:
    g = upl.drop(columns=["es_rural"], errors="ignore").merge(
        acceso[["upl_id", "idx_red", "es_rural", "dist_red"]],
        on="upl_id",
        how="left",
    )
    fig, ax = plt.subplots(figsize=(7.4, 8.6))
    urbanas = g.loc[g["es_rural"] == 0]
    rurales = g.loc[g["es_rural"] == 1]
    rurales.plot(ax=ax, color="#d9d9d9", edgecolor="#555555", linewidth=0.4, zorder=2)
    urbanas.plot(
        ax=ax,
        column="idx_red",
        cmap="RdYlGn",
        vmin=0,
        vmax=1,
        edgecolor="#333333",
        linewidth=0.45,
        legend=True,
        legend_kwds={
            "label": "idx_red  (1 = menor distancia caminando)",
            "shrink": 0.55,
            "orientation": "horizontal",
            "pad": 0.02,
        },
        zorder=3,
        missing_kwds={"color": "#f0f0f0", "label": "Sin dato"},
    )
    for _, fila in g.iterrows():
        punto = fila.geometry.representative_point()
        ax.annotate(
            str(fila["upl_id"]).replace("UPL", ""),
            xy=(punto.x, punto.y),
            ha="center",
            va="center",
            fontsize=5.5,
            color="#111111",
            zorder=4,
        )
    bounds = tuple(g.total_bounds)
    _barra_escala(ax, bounds)
    _flecha_norte(ax, bounds)
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_title(
        "Acceso peatonal por red al transporte público\nÍndice idx_red por UPL, Bogotá D.C.",
        fontsize=11,
    )
    rural = Patch(facecolor="#d9d9d9", edgecolor="#555555", label="UPL rural (fuera del grafo)")
    ax.legend(handles=[rural], loc="upper left", fontsize=7, framealpha=0.95)
    fig.text(0.01, 0.01, FUENTE, fontsize=6, ha="left")
    out = FIG / "fig07_acceso_red_upl.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> {out}", flush=True)


def _elegir_upl(upl: gpd.GeoDataFrame, acceso: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    g = upl.copy()
    g["x"] = g.geometry.centroid.x
    g["y"] = g.geometry.centroid.y
    m = g.merge(acceso, on="upl_id", suffixes=("", "_csv"))
    urb = m.loc[(m["es_rural"] == 0) & m["dist_red"].notna()].copy()
    sur_corte = urb["y"].quantile(0.35)
    sur = urb.loc[urb["y"] <= sur_corte].sort_values("dist_red", ascending=False).iloc[0]
    ne = urb.loc[(urb["x"] >= urb["x"].median()) & (urb["y"] >= urb["y"].median())]
    if ne.empty:
        ne = urb
    ne = ne.loc[ne["upl_id"] != sur["upl_id"]]
    nor = ne.sort_values("dist_red", ascending=True).iloc[0]
    return sur, nor


def _muestra_origenes(nodos: pd.DataFrame, k: int = 5) -> list[int]:
    xy = nodos[["x", "y"]].to_numpy()
    centro = xy.mean(axis=0)
    elegidos = [int(np.argmin(np.hypot(xy[:, 0] - centro[0], xy[:, 1] - centro[1])))]
    for _ in range(k - 1):
        dist = np.min(
            [np.hypot(xy[:, 0] - xy[i, 0], xy[:, 1] - xy[i, 1]) for i in elegidos],
            axis=0,
        )
        dist[elegidos] = -1
        elegidos.append(int(np.argmax(dist)))
    return nodos.iloc[elegidos]["nodo_id"].astype(int).tolist()


def _grafo_en(G, poligono) -> nx.Graph:
    ids, xs, ys = [], [], []
    for nodo, data in G.nodes(data=True):
        ids.append(int(nodo))
        xs.append(float(data["x"]))
        ys.append(float(data["y"]))
    xs = np.asarray(xs)
    ys = np.asarray(ys)
    dentro = set(int(n) for n, ok in zip(ids, contains_xy(poligono, xs, ys)) if ok)
    H = nx.Graph()
    for nodo in dentro:
        H.add_node(nodo, x=float(G.nodes[nodo]["x"]), y=float(G.nodes[nodo]["y"]))
    for u, v, data in G.edges(data=True):
        u, v = int(u), int(v)
        if u in dentro and v in dentro:
            largo = float(data["length"])
            if H.has_edge(u, v) and H[u][v]["length"] <= largo:
                continue
            geom = data.get("geometry")
            if isinstance(geom, str):
                from shapely import wkt

                geom = wkt.loads(geom)
            if not isinstance(geom, LineString):
                geom = LineString([(H.nodes[u]["x"], H.nodes[u]["y"]), (H.nodes[v]["x"], H.nodes[v]["y"])])
            H.add_edge(u, v, length=largo, geometry=geom)
    return H


def _rutas(H: nx.Graph, origenes: list[int], fuentes: list[int]) -> list:
    if not fuentes or not origenes:
        return []
    presentes = [n for n in fuentes if n in H]
    if not presentes:
        return []
    _dist, caminos = nx.multi_source_dijkstra(H, presentes, weight="length")
    lineas = []
    for origen in origenes:
        camino = caminos.get(origen)
        if not camino or len(camino) < 2:
            continue
        tramos = []
        for a, b in zip(camino[:-1], camino[1:]):
            geom = H[a][b].get("geometry")
            if geom is None:
                continue
            coords = list(geom.coords)
            if tramos and coords[0] != tramos[-1]:
                coords = list(reversed(coords))
            tramos.extend(coords if not tramos else coords[1:])
        if len(tramos) >= 2:
            lineas.append(LineString(tramos))
    return lineas


def _panel(ax, H, upl_geom, titulo, rutas_tm, rutas_sitp, estaciones, origenes):
    if H.number_of_edges():
        lineas = [d["geometry"] for *_, d in H.edges(data=True) if isinstance(d.get("geometry"), LineString)]
        if lineas:
            gpd.GeoSeries(lineas, crs=CRS).plot(ax=ax, color="#bdbdbd", linewidth=0.35, zorder=2)
    gpd.GeoSeries([upl_geom], crs=CRS).plot(
        ax=ax, facecolor="#fff3c4", edgecolor="#222222", linewidth=0.9, alpha=0.35, zorder=1
    )
    for grupo, color, lw in ((rutas_sitp, "#6a3d9a", 1.3), (rutas_tm, "#e31a1c", 1.6)):
        if grupo:
            gpd.GeoSeries(grupo, crs=CRS).plot(ax=ax, color=color, linewidth=lw, zorder=4)
    if not estaciones.empty:
        tm = estaciones.loc[estaciones["tipo"] == "TM"]
        sitp = estaciones.loc[estaciones["tipo"] == "SITP"]
        if not sitp.empty:
            sitp.plot(ax=ax, color="#1f78b4", markersize=8, zorder=5)
        if not tm.empty:
            tm.plot(ax=ax, color="#e31a1c", markersize=28, marker="s", zorder=6)
    if origenes:
        ox_ = [H.nodes[n]["x"] for n in origenes if n in H]
        oy_ = [H.nodes[n]["y"] for n in origenes if n in H]
        ax.scatter(ox_, oy_, s=18, c="#111111", zorder=7)
    piezas = [upl_geom, *rutas_tm, *rutas_sitp]
    marco = gpd.GeoSeries(piezas, crs=CRS)
    xmin, ymin, xmax, ymax = marco.total_bounds
    pad = 0.06 * max(xmax - xmin, ymax - ymin)
    ax.set_xlim(xmin - pad, xmax + pad)
    ax.set_ylim(ymin - pad, ymax + pad)
    bounds = (xmin - pad, ymin - pad, xmax + pad, ymax + pad)
    _barra_escala(ax, bounds)
    _flecha_norte(ax, bounds)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(titulo, fontsize=9)


def fig12_rutas(upl: gpd.GeoDataFrame, acceso: pd.DataFrame) -> None:
    if not GRAFO.exists():
        raise FileNotFoundError(f"No está {GRAFO}. Corre scripts/06_red_peatonal_e3.py")
    sur, nor = _elegir_upl(upl, acceso)
    print(f"  Fig. 12: sur {sur['upl_id']} {sur['nombre']} / nororiente {nor['upl_id']} {nor['nombre']}", flush=True)

    print("  Cargando el grafo para las rutas...", flush=True)
    G = ox.load_graphml(GRAFO)
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")
    if estaciones.crs is None or estaciones.crs.to_epsg() != CRS:
        estaciones = estaciones.to_crs(epsg=CRS)

    fig, ejes = plt.subplots(1, 2, figsize=(12.2, 7.2))
    for ax, fila, lado in ((ejes[0], sur, "sur, periférica"), (ejes[1], nor, "nororiente")):
        geom = upl.loc[upl["upl_id"] == fila["upl_id"], "geometry"].iloc[0]
        radio = float(np.clip(float(fila["dist_red_tm"]) * 3 if pd.notna(fila["dist_red_tm"]) else 8000, 8000, 14000))
        H = _grafo_en(G, geom.buffer(radio))
        dentro = _grafo_en(G, geom)
        origenes = _muestra_origenes(
            pd.DataFrame(
                {"nodo_id": list(dentro.nodes), "x": [dentro.nodes[n]["x"] for n in dentro.nodes], "y": [dentro.nodes[n]["y"] for n in dentro.nodes]}
            )
        ) if dentro.number_of_nodes() else []
        cerca = estaciones.loc[estaciones.geometry.intersects(geom.buffer(radio))].copy()
        def _si_en_red(serie: pd.Series) -> pd.Series:
            return serie.map(lambda v: str(v).strip().lower() in {"true", "1", "1.0"})

        en_red = _si_en_red(cerca["en_red"]) if "en_red" in cerca.columns else pd.Series(True, index=cerca.index)
        fuentes_tm = cerca.loc[(cerca["tipo"] == "TM") & en_red, "nodo_id"].dropna().astype(int).tolist()
        fuentes_sitp = cerca.loc[(cerca["tipo"] == "SITP") & en_red, "nodo_id"].dropna().astype(int).tolist()
        rutas_tm = _rutas(H, origenes, fuentes_tm)
        rutas_sitp = _rutas(H, origenes, fuentes_sitp)
        visibles = estaciones.loc[estaciones.geometry.intersects(geom.buffer(600))]
        titulo = (
            f"{fila['upl_id']} {fila['nombre']} ({lado})\n"
            f"mediana caminando a TM {fila['dist_red_tm']:.0f} m · "
            f"a SITP {fila['dist_red_sitp']:.0f} m"
        )
        _panel(ax, dentro, geom, titulo, rutas_tm, rutas_sitp, visibles, origenes)

    fig.suptitle(
        "Accesibilidad peatonal: red caminable y rutas a la estación más cercana",
        fontsize=12,
        y=0.96,
    )
    leyenda = [
        Line2D([0], [0], color="#bdbdbd", lw=1.5, label="Red peatonal"),
        Line2D([0], [0], color="#e31a1c", lw=1.6, label="Ruta más corta a TM"),
        Line2D([0], [0], color="#6a3d9a", lw=1.4, label="Ruta más corta a SITP"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor="#e31a1c", markersize=6, label="Estación TM"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#1f78b4", markersize=5, label="Paradero SITP"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#111111", markersize=4, label="Origen"),
    ]
    fig.legend(
        handles=leyenda,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.08),
        ncol=3,
        fontsize=8,
        frameon=False,
    )
    fig.text(0.01, 0.012, FUENTE, fontsize=6, ha="left", va="bottom")
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.14, top=0.88, wspace=0.08)
    out = FIG / "fig12_rutas_peatonales.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> {out}", flush=True)


def main() -> None:
    FIG.mkdir(exist_ok=True)
    print("Generando figuras del eje e3...", flush=True)
    fig02_flujo()
    upl = cargar_upl()
    acceso = pd.read_csv(ACCESO_CSV, dtype={"upl_id": str})
    fig07_coropletico(upl, acceso)
    fig12_rutas(upl, acceso)
    print("Listo.", flush=True)


if __name__ == "__main__":
    main()
