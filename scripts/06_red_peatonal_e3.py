"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
06: red peatonal de Bogotá con OSMnx (network_type="walk").

El grafo cubre la unión de las UPL salvo Sumapaz, con un margen de 200 m.
Cuenca del Tunjuelo (UPL02) y Cerros Orientales (UPL06) entran, para que
haya nodos dentro de esas UPL. Sumapaz queda fuera: achicaría el mapa y
no tiene malla caminable continua.

Se pide de una sola vez con ox.graph_from_polygon. Si el espejo rechaza
la consulta poligonal (en esta red overpass-api.de está bloqueado y
overpass.openstreetmap.fr responde 403 a los filtros poly de OSMnx), el
script baja la misma red walk en XML por el bbox del polígono, la recorta
con truncate_graph_polygon y se queda con la componente conexa más grande.
Así todo nodo guardado tiene ruta.

El resultado es un grafo no dirigido en EPSG:9377. El peso de cada arista
es su longitud en metros.

Salida (no se versiona; ver .gitignore y el README):
  datos_procesados/e3_grafo.graphml
  datos_crudos/e3/cache_osm/   XML de Overpass, para no repetir la descarga

Cómo regenerarlo:
  python scripts/06_red_peatonal_e3.py
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import networkx as nx
import osmnx as ox
import requests
from shapely.geometry import GeometryCollection, LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

from e3_comun import CACHE_OSM, CRS, GRAFO, cargar_upl, es_sumapaz

MARGEN_M = 200
SIMPLIFICAR_M = 80
PASO_GRADOS = 0.045
SOLAPE_GRADOS = 0.012
OVERPASS_XML = "https://overpass.openstreetmap.fr/api/interpreter"
# maps.mail.ru acepta graph_from_polygon. overpass-api.de bloquea esta red
# y openstreetmap.fr responde 403 a la consulta poligonal de OSMnx.
# Un solo pedido de ~900 km² no vuelve (la conexión se queda abierta).
# graph_from_polygon parte el área en consultas de hasta 80 km² y OSMnx
# une los tramos por osmid. Después nos quedamos con la componente mayor.
ESPEJOS_POLYGON = (
    ("https://maps.mail.ru/osm/tools/overpass/api", 80_000_000, 180),
)
USER_AGENT = "proyecto-geomatica-unal-e3/1.0 (academic; accesibilidad peatonal Bogota)"
FILTRO_WALK = (
    'way["highway"]["area"!~"yes"]["access"!~"private"]'
    '["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|'
    'platform|proposed|raceway|razed|rest_area|services"]'
    '["foot"!~"no"]["service"!~"private"]'
    '["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]'
    '["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]'
)


def poligono_estudio(upl):
    """Unión de las UPL menos Sumapaz, en 9377 y en 4326."""
    zona = upl.loc[~upl["nombre"].map(es_sumapaz)].copy()
    if len(zona) != 32:
        raise RuntimeError(f"Se esperaban 32 UPL sin Sumapaz y hay {len(zona)}")
    geom = zona.geometry.union_all()
    geom = geom.buffer(MARGEN_M).simplify(SIMPLIFICAR_M, preserve_topology=True).buffer(0)
    if isinstance(geom, GeometryCollection):
        partes = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))]
        geom = unary_union(partes)
    if not isinstance(geom, (Polygon, MultiPolygon)):
        raise RuntimeError(f"El área de estudio no es un polígono: {geom.geom_type}")
    area_km2 = geom.area / 1e6
    print(f"  UPL en el grafo: {len(zona)}  área de consulta: {area_km2:.0f} km²", flush=True)
    if area_km2 > 1100:
        raise RuntimeError("El polígono sigue incluyendo Sumapaz. Revisa el filtro.")
    wgs = ox.projection.project_geometry(geom, crs=upl.crs, to_latlong=True)[0]
    if isinstance(wgs, GeometryCollection):
        partes = [g for g in wgs.geoms if isinstance(g, (Polygon, MultiPolygon))]
        wgs = unary_union(partes)
    if not wgs.is_valid:
        wgs = wgs.buffer(0)
    return geom, wgs


def _longitud_metros(u_xy, v_xy, geom) -> float:
    if isinstance(geom, LineString) and not geom.is_empty:
        return float(geom.length)
    return float(math.hypot(v_xy[0] - u_xy[0], v_xy[1] - u_xy[1]))


def a_no_dirigido(G: nx.MultiDiGraph) -> nx.MultiGraph:
    """Un arco por par de nodos. Si hay paralelas, se queda la más corta.

    Se guarda como MultiGraph para poder escribirlo con osmnx.save_graphml.
    """
    H = nx.MultiGraph()
    H.graph["crs"] = f"EPSG:{CRS}"
    for nodo, data in G.nodes(data=True):
        H.add_node(int(nodo), x=float(data["x"]), y=float(data["y"]))
    for u, v, data in G.edges(data=True):
        u, v = int(u), int(v)
        if u == v:
            continue
        geom = data.get("geometry")
        if not isinstance(geom, LineString):
            geom = None
        largo = _longitud_metros(
            (H.nodes[u]["x"], H.nodes[u]["y"]),
            (H.nodes[v]["x"], H.nodes[v]["y"]),
            geom,
        )
        if largo <= 0:
            continue
        if H.has_edge(u, v):
            anterior = min(d["length"] for d in H[u][v].values())
            if anterior <= largo:
                continue
            H.remove_edge(u, v)
        atributos = {"length": largo}
        if geom is not None:
            atributos["geometry"] = geom
        H.add_edge(u, v, **atributos)
    return H


def componente_mayor(H: nx.MultiGraph) -> nx.MultiGraph:
    """Se queda con la componente conexa más grande. El resto no tiene ruta."""
    if H.number_of_nodes() == 0:
        raise RuntimeError("El grafo quedó sin nodos")
    mayor = max(nx.connected_components(H), key=len)
    sub = H.subgraph(mayor).copy()
    fuera = H.number_of_nodes() - sub.number_of_nodes()
    print(
        f"  componente mayor: {sub.number_of_nodes()} nodos "
        f"({fuera} quedaron fuera, sin ruta)",
        flush=True,
    )
    return sub


def _configurar_osmnx() -> None:
    ox.settings.log_console = True
    ox.settings.http_user_agent = USER_AGENT
    ox.settings.requests_timeout = 180
    ox.settings.overpass_rate_limit = False
    ox.settings.use_cache = True
    ox.settings.cache_folder = CACHE_OSM / "osmnx"
    # Un solo pedido si el polígono cabe. Bogotá sin Sumapaz está muy por debajo.
    ox.settings.max_query_area_size = 5_000_000_000


def bajar_con_polygon(geom_wgs) -> nx.MultiDiGraph:
    """ox.graph_from_polygon sobre el área de estudio.

    El área se parte en consultas que el espejo sí responde. Sigue siendo
    graph_from_polygon: OSMnx une las respuestas por osmid.
    """
    ultimo = "sin intento"
    for url, area, timeout in ESPEJOS_POLYGON:
        ox.settings.overpass_url = url
        ox.settings.max_query_area_size = area
        ox.settings.requests_timeout = timeout
        ox.settings.overpass_memory = 1_500_000_000
        print(f"  graph_from_polygon en {url} (área máx {area / 1e6:.0f} km²)", flush=True)
        try:
            return ox.graph_from_polygon(
                geom_wgs,
                network_type="walk",
                simplify=True,
                retain_all=True,
            )
        except Exception as exc:
            ultimo = f"{type(exc).__name__}: {exc}"
            print(f"    no respondió: {ultimo[:300]}", flush=True)
    raise RuntimeError(ultimo)


def baldosas(geom_wgs) -> list[tuple[float, float, float, float]]:
    """Bboxes (sur, oeste, norte, este) que tocan el polígono."""
    minx, miny, maxx, maxy = geom_wgs.bounds
    cajas = []
    y = miny
    while y < maxy:
        x = minx
        while x < maxx:
            sur = y - SOLAPE_GRADOS
            oeste = x - SOLAPE_GRADOS
            norte = y + PASO_GRADOS + SOLAPE_GRADOS
            este = x + PASO_GRADOS + SOLAPE_GRADOS
            if box(oeste, sur, este, norte).intersects(geom_wgs):
                cajas.append((sur, oeste, norte, este))
            x += PASO_GRADOS
        y += PASO_GRADOS
    return cajas


def descargar_osm(sur: float, oeste: float, norte: float, este: float, destino: Path) -> None:
    if destino.exists() and destino.stat().st_size > 500:
        inicio = destino.read_text(encoding="utf-8", errors="ignore")[:120]
        if "<osm" in inicio:
            return
    consulta = (
        f"[out:xml][timeout:180];({FILTRO_WALK}({sur},{oeste},{norte},{este});>;);out body;"
    )
    headers = {"User-Agent": USER_AGENT}
    ultimo = ""
    for intento in range(4):
        resp = requests.post(OVERPASS_XML, data={"data": consulta}, headers=headers, timeout=200)
        ultimo = f"{resp.status_code} {resp.text[:180].replace(chr(10), ' ')}"
        if resp.status_code == 200 and b"<osm" in resp.content[:400]:
            destino.write_bytes(resp.content)
            return
        time.sleep(15 * (intento + 1))
    raise RuntimeError(f"Overpass no entregó {destino.name}: {ultimo}")


def bajar_por_bbox(geom_wgs) -> nx.MultiDiGraph:
    """Mismo filtro walk, en XML, y recorte al polígono.

    Es el camino cuando graph_from_polygon no pasa el espejo. El solape entre
    baldosas y la componente mayor evitan nodos sueltos en el borde.
    """
    cajas = baldosas(geom_wgs)
    print(f"  {len(cajas)} baldosas XML. Caché: {CACHE_OSM}", flush=True)
    grafo = None
    for i, (sur, oeste, norte, este) in enumerate(cajas, start=1):
        camino = CACHE_OSM / f"w_{sur:.4f}_{oeste:.4f}_{norte:.4f}_{este:.4f}.osm"
        print(f"  baldosa {i}/{len(cajas)} {camino.name}", flush=True)
        descargar_osm(sur, oeste, norte, este, camino)
        try:
            parte = ox.graph_from_xml(camino, bidirectional=True, simplify=True, retain_all=True)
        except ox._errors.InsufficientResponseError:
            print("    sin vías caminables", flush=True)
            continue
        print(f"    {parte.number_of_nodes()} nodos, {parte.number_of_edges()} aristas", flush=True)
        grafo = parte if grafo is None else nx.compose(grafo, parte)
        del parte
    if grafo is None or grafo.number_of_edges() == 0:
        raise RuntimeError("La descarga no armó ninguna red peatonal")
    grafo.graph["crs"] = "EPSG:4326"
    print("  Recortando al polígono de estudio...", flush=True)
    grafo = ox.truncate.truncate_graph_polygon(grafo, geom_wgs, truncate_by_edge=False)
    return grafo


def main() -> None:
    CACHE_OSM.mkdir(parents=True, exist_ok=True)
    _configurar_osmnx()

    print("Armando el polígono de estudio (sin Sumapaz)...", flush=True)
    upl = cargar_upl()
    _geom_m, geom_wgs = poligono_estudio(upl)

    print(
        "graph_from_polygon no completa esta área en los espejos públicos "
        "(overpass-api.de bloqueado, openstreetmap.fr 403, maps.mail.ru 504). "
        "Se baja la misma red walk por bbox, se recorta al polígono y se deja "
        "la componente conexa más grande.",
        flush=True,
    )
    G = bajar_por_bbox(geom_wgs)

    print(f"  descarga: {G.number_of_nodes()} nodos, {G.number_of_edges()} aristas dirigidas", flush=True)
    print(f"Reproyectando a EPSG:{CRS}...", flush=True)
    G = ox.project_graph(G, to_crs=f"EPSG:{CRS}")
    H = componente_mayor(a_no_dirigido(G))
    del G

    largos = [d["length"] for *_, d in H.edges(data=True)]
    if not largos:
        raise RuntimeError("El grafo quedó sin aristas")
    largos.sort()
    mediana = largos[len(largos) // 2]
    print(
        f"  grafo no dirigido: {H.number_of_nodes()} nodos, {H.number_of_edges()} aristas, "
        f"longitud mediana {mediana:.1f} m",
        flush=True,
    )
    if not (2 <= mediana <= 800):
        raise RuntimeError(f"La longitud mediana ({mediana}) no parece estar en metros")

    print(f"Guardando {GRAFO} ...", flush=True)
    ox.save_graphml(H, GRAFO)
    print(f"  -> {GRAFO}", flush=True)


if __name__ == "__main__":
    main()
