"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
11: figuras del eje de accesibilidad peatonal por red.

  - Fig. 2  Flujo del eje: descarga, grafo, Dijkstra multi-origen,
            cruce con UPL, PostGIS y figuras.
  - Fig. 7  Tres paneles (distancia a TM, distancia a SITP, idx_red)
            recortados al área sin Sumapaz.
  - Fig. 12 Rutas completas en Usme-Entrenubes y Chapinero.
            La red de cada ruta se dibuja entera, también fuera de la UPL.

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
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from shapely import contains_xy, wkt
from shapely.geometry import LineString
from shapely.ops import unary_union

from e3_comun import ACCESO_CSV, CRS, ESTACIONES_GPKG, FIG, GRAFO, cargar_upl, es_sumapaz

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
    fig, ax = plt.subplots(figsize=(11.2, 7.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 72)
    ax.set_axis_off()

    def caja(x, y, w, h, texto, color):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.35,rounding_size=0.7",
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

    caja(4, 52, 28, 14, "1. Descarga\nUPL, estaciones TM,\nparaderos SITP y manzanas", "#d6e6f5")
    caja(36, 52, 28, 14, "2. Grafo peatonal\nOSMnx walk, recorte al polígono\ncomponente conexa mayor", "#f6e7c1")
    caja(68, 52, 28, 14, "3. Dijkstra multi-origen\ndistancia a TM y a SITP\nrecta y factor de rodeo", "#f6cfc4")
    flecha(32, 59, 36, 59)
    flecha(64, 59, 68, 59)
    flecha(82, 52, 82, 36)

    caja(68, 22, 28, 14, "4. Cruce con las 33 UPL\nmediana por UPL\nidx_red = 0,5 TM + 0,5 SITP", "#c7eae5")
    caja(36, 22, 28, 14, "5. PostGIS\nesquema e3: nodos, red,\nestaciones y acceso_red_upl", "#f6e7c1")
    caja(4, 22, 28, 14, "6. Figuras y CSV\nFig. 2, Fig. 7, Fig. 12\nTabla V por umbral", "#d9ead3")
    flecha(68, 29, 64, 29)
    flecha(36, 29, 32, 29)

    ax.set_title(
        "Flujo del eje e3: accesibilidad peatonal por red\nBogotá D.C., TransMilenio y SITP por UPL",
        fontsize=12,
        pad=8,
    )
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


def _panel_upl(ax, g, columna, titulo, etiqueta, cmap, vmin, vmax):
    g.plot(
        ax=ax,
        column=columna,
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        edgecolor="#333333",
        linewidth=0.35,
        legend=True,
        legend_kwds={
            "label": etiqueta,
            "shrink": 0.55,
            "orientation": "horizontal",
            "pad": 0.02,
        },
        missing_kwds={"color": "#d9d9d9", "label": "Sin dato"},
    )
    for _, fila in g.iterrows():
        punto = fila.geometry.representative_point()
        ax.annotate(
            str(fila["upl_id"]).replace("UPL", ""),
            xy=(punto.x, punto.y),
            ha="center",
            va="center",
            fontsize=5,
            color="#111111",
            zorder=4,
        )
    bounds = tuple(g.total_bounds)
    ax.set_xlim(bounds[0], bounds[2])
    ax.set_ylim(bounds[1], bounds[3])
    _barra_escala(ax, bounds, frac=0.28)
    _flecha_norte(ax, bounds)
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_title(titulo, fontsize=10)


def fig07_coropletico(upl: gpd.GeoDataFrame, acceso: pd.DataFrame) -> None:
    cols = ["upl_id", "dist_red", "dist_red_sitp", "idx_red"]
    g = upl.merge(acceso[cols], on="upl_id", how="left")
    g = g.loc[~g["nombre"].map(es_sumapaz)].copy()
    if g.empty:
        raise RuntimeError("No quedó área urbana para la Fig. 7")

    fig, ejes = plt.subplots(1, 3, figsize=(14.2, 7.6))
    _panel_upl(
        ejes[0],
        g,
        "dist_red",
        "Distancia por red a TM",
        "Mediana caminando a TM (m)",
        "YlOrRd",
        float(np.nanmin(g["dist_red"])),
        float(np.nanmax(g["dist_red"])),
    )
    _panel_upl(
        ejes[1],
        g,
        "dist_red_sitp",
        "Distancia por red a SITP",
        "Mediana caminando a SITP (m)",
        "YlOrRd",
        float(np.nanmin(g["dist_red_sitp"])),
        float(np.nanmax(g["dist_red_sitp"])),
    )
    _panel_upl(
        ejes[2],
        g,
        "idx_red",
        "Índice idx_red",
        "idx_red  (1 = más cerca)",
        "RdYlGn",
        0,
        1,
    )
    fig.suptitle(
        "Acceso peatonal por red, por UPL\nSin Sumapaz, para no achicar el mapa. EPSG:9377",
        fontsize=12,
        y=0.98,
    )
    fig.text(0.01, 0.005, FUENTE, fontsize=6, ha="left")
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.08, top=0.86, wspace=0.06)
    out = FIG / "fig07_acceso_red_upl.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> {out}", flush=True)


def _fila(acceso: pd.DataFrame, fragmento: str) -> pd.Series:
    def limpio(texto: str) -> str:
        import unicodedata

        base = unicodedata.normalize("NFKD", str(texto))
        return "".join(c for c in base if not unicodedata.combining(c)).lower()

    hit = acceso.loc[acceso["nombre"].map(lambda s: fragmento in limpio(s))]
    if hit.empty:
        raise RuntimeError(f"No está la UPL {fragmento} en el CSV de acceso")
    return hit.iloc[0]


def _muestra_origenes(nodos: pd.DataFrame, k: int = 5) -> list[int]:
    if len(nodos) == 0:
        return []
    k = min(k, len(nodos))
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
                geom = wkt.loads(geom)
            if not isinstance(geom, LineString):
                geom = LineString(
                    [(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])]
                )
            H.add_edge(u, v, length=largo, geometry=geom)
    return H


def _geom_arista(H, a, b) -> LineString:
    data = H[a][b]
    geom = data.get("geometry") if isinstance(data, dict) else data.get("geometry")
    if isinstance(geom, str):
        geom = wkt.loads(geom)
    if isinstance(geom, LineString) and len(geom.coords) >= 2:
        return geom
    return LineString([(H.nodes[a]["x"], H.nodes[a]["y"]), (H.nodes[b]["x"], H.nodes[b]["y"])])


def _rutas(H: nx.Graph, origenes: list[int], fuentes: list[int]) -> tuple[list, list]:
    """Rutas completas y las aristas que las forman, sin recortarlas a la UPL."""
    if not fuentes or not origenes:
        return [], []
    presentes = [n for n in fuentes if n in H]
    if not presentes:
        return [], []
    _dist, caminos = nx.multi_source_dijkstra(H, presentes, weight="length")
    lineas = []
    aristas = []
    for origen in origenes:
        camino = caminos.get(origen)
        if not camino or len(camino) < 2:
            continue
        coords = []
        for a, b in zip(camino[:-1], camino[1:]):
            aristas.append((a, b))
            seg = list(_geom_arista(H, a, b).coords)
            if coords and seg[0] != coords[-1]:
                if seg[-1] == coords[-1]:
                    seg = list(reversed(seg))
            coords.extend(seg if not coords else seg[1:])
        if len(coords) >= 2:
            lineas.append(LineString(coords))
    return lineas, aristas


def _con_rutas(dentro: nx.Graph, H: nx.Graph, aristas: list) -> nx.Graph:
    """La red de adentro de la UPL más cada arista de las rutas, aunque salga."""
    visible = dentro.copy()
    for a, b in aristas:
        if a not in visible:
            visible.add_node(a, **H.nodes[a])
        if b not in visible:
            visible.add_node(b, **H.nodes[b])
        if not visible.has_edge(a, b):
            visible.add_edge(a, b, geometry=_geom_arista(H, a, b), length=float(H[a][b]["length"]))
    return visible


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
    pad = 0.06 * max(xmax - xmin, ymax - ymin, 1)
    ax.set_xlim(xmin - pad, xmax + pad)
    ax.set_ylim(ymin - pad, ymax + pad)
    bounds = (xmin - pad, ymin - pad, xmax + pad, ymax + pad)
    _barra_escala(ax, bounds)
    _flecha_norte(ax, bounds)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(titulo, fontsize=9)


def _si_en_red(serie: pd.Series) -> pd.Series:
    return serie.map(lambda v: str(v).strip().lower() in {"true", "1", "1.0"})


def fig12_rutas(upl: gpd.GeoDataFrame, acceso: pd.DataFrame) -> None:
    if not GRAFO.exists():
        raise FileNotFoundError(f"No está {GRAFO}. Corre scripts/06_red_peatonal_e3.py")
    sur = _fila(acceso, "usme")
    chapinero = _fila(acceso, "chapinero")
    print(
        f"  Fig. 12: {sur['upl_id']} {sur['nombre']} / {chapinero['upl_id']} {chapinero['nombre']}",
        flush=True,
    )

    print("  Cargando el grafo para las rutas...", flush=True)
    G = ox.load_graphml(GRAFO)
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")
    if estaciones.crs is None or estaciones.crs.to_epsg() != CRS:
        estaciones = estaciones.to_crs(epsg=CRS)

    fig, ejes = plt.subplots(1, 2, figsize=(12.2, 7.2))
    for ax, fila in ((ejes[0], sur), (ejes[1], chapinero)):
        geom = upl.loc[upl["upl_id"] == fila["upl_id"], "geometry"].iloc[0]
        alcance = float(fila["dist_red_tm"]) if pd.notna(fila["dist_red_tm"]) else 4000.0
        radio = float(np.clip(alcance * 2.0, 4000, 18000))
        H = _grafo_en(G, geom.buffer(radio))
        dentro = _grafo_en(G, geom)
        origenes = _muestra_origenes(
            pd.DataFrame(
                {
                    "nodo_id": list(dentro.nodes),
                    "x": [dentro.nodes[n]["x"] for n in dentro.nodes],
                    "y": [dentro.nodes[n]["y"] for n in dentro.nodes],
                }
            )
        )
        cerca = estaciones.loc[estaciones.geometry.intersects(geom.buffer(radio))].copy()
        en_red = _si_en_red(cerca["en_red"]) if "en_red" in cerca.columns else pd.Series(True, index=cerca.index)
        fuentes_tm = cerca.loc[(cerca["tipo"] == "TM") & en_red, "nodo_id"].dropna().astype(int).tolist()
        fuentes_sitp = cerca.loc[(cerca["tipo"] == "SITP") & en_red, "nodo_id"].dropna().astype(int).tolist()
        rutas_tm, aristas_tm = _rutas(H, origenes, fuentes_tm)
        rutas_sitp, aristas_sitp = _rutas(H, origenes, fuentes_sitp)
        visible = _con_rutas(dentro, H, aristas_tm + aristas_sitp)
        piezas = [geom, *rutas_tm, *rutas_sitp]
        zona = unary_union(piezas).buffer(200)
        sitp_cerca = estaciones.loc[
            (estaciones["tipo"] == "SITP") & estaciones.geometry.intersects(geom.buffer(500))
        ]
        tm_cerca = estaciones.loc[(estaciones["tipo"] == "TM") & estaciones.geometry.intersects(zona)]
        visibles = pd.concat([tm_cerca, sitp_cerca], ignore_index=True)
        if not visibles.empty:
            visibles = gpd.GeoDataFrame(visibles, geometry="geometry", crs=estaciones.crs)
        titulo = (
            f"{fila['upl_id']} {fila['nombre']}\n"
            f"mediana caminando a TM {fila['dist_red_tm']:.0f} m · "
            f"a SITP {fila['dist_red_sitp']:.0f} m"
        )
        _panel(ax, visible, geom, titulo, rutas_tm, rutas_sitp, visibles, origenes)

    fig.suptitle(
        "Rutas peatonales completas a la estación más cercana\nUsme-Entrenubes y Chapinero",
        fontsize=12,
        y=0.96,
    )
    leyenda = [
        Line2D([0], [0], color="#bdbdbd", lw=1.5, label="Red peatonal de la ruta"),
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
    fig.subplots_adjust(left=0.02, right=0.98, bottom=0.14, top=0.86, wspace=0.08)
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
