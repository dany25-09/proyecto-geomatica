"""
Proyecto Geomática 2026-II — Eje e3 (Edwin)
06: red peatonal de Bogotá con OSMnx (network_type="walk").

El grafo cubre la unión de las UPL urbanas, con un margen de 200 m.
Sumapaz, Cerros Orientales y Cuenca del Tunjuelo quedan fuera: se reportan
aparte y no tienen malla caminable continua en este eje.

El resultado es un grafo no dirigido en EPSG:9377. El peso de cada arista
es su longitud en metros.

Salida (no se versiona; ver .gitignore y el README):
  datos_procesados/e3_grafo.graphml
  datos_crudos/e3/cache_osm/   XML de Overpass, para no repetir la descarga

La consulta usa el filtro walk de OSMnx. El espejo público no acepta la
consulta poligonal de graph_from_polygon, así que el script baja la misma
red por baldosas en OSM XML y la arma con graph_from_xml.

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

from e3_comun import CACHE_OSM, CRS, GRAFO, cargar_upl

# Baldosas de ~5 km. overpass-api.de bloquea esta red y el espejo de OSM Francia
# rechaza las consultas poligonales de OSMnx (403), pero sí responde un bbox.
PASO_GRADOS = 0.045
SOLAPE_GRADOS = 0.004
MARGEN_M = 200
SIMPLIFICAR_M = 120
OVERPASS = "https://overpass.openstreetmap.fr/api/interpreter"
USER_AGENT = "proyecto-geomatica-unal-e3/1.0 (academic; accesibilidad peatonal Bogota)"
# Mismo filtro que OSMnx network_type="walk".
FILTRO_WALK = (
    'way["highway"]["area"!~"yes"]["access"!~"private"]'
    '["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|'
    'platform|proposed|raceway|razed|rest_area|services"]'
    '["foot"!~"no"]["service"!~"private"]'
    '["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]'
    '["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]'
)


def poligono_urbano(upl):
    """Unión de las UPL urbanas, en 9377 y en 4326 (OSMnx pide grados)."""
    urban = upl.loc[~upl["es_rural"]]
    geom = urban.geometry.union_all()
    geom = geom.buffer(MARGEN_M).simplify(SIMPLIFICAR_M, preserve_topology=True).buffer(0)
    if isinstance(geom, GeometryCollection):
        partes = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))]
        geom = unary_union(partes)
    if not isinstance(geom, (Polygon, MultiPolygon)):
        raise RuntimeError(f"El área urbana no es un polígono: {geom.geom_type}")
    area_km2 = geom.area / 1e6
    print(f"  UPL urbanas: {len(urban)}  área de consulta: {area_km2:.0f} km²", flush=True)
    if area_km2 > 1200:
        raise RuntimeError(
            "El polígono urbano sigue incluyendo el área rural. "
            "Revisa el filtro de Sumapaz, Cerros Orientales y Cuenca del Tunjuelo."
        )
    wgs = ox.projection.project_geometry(geom, crs=upl.crs, to_latlong=True)[0]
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


def baldosas(geom_wgs) -> list[tuple[float, float, float, float]]:
    """Bboxes (sur, oeste, norte, este) que tocan el polígono urbano."""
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
        resp = requests.post(OVERPASS, data={"data": consulta}, headers=headers, timeout=200)
        ultimo = f"{resp.status_code} {resp.text[:180].replace(chr(10), ' ')}"
        if resp.status_code == 200 and b"<osm" in resp.content[:400]:
            destino.write_bytes(resp.content)
            return
        time.sleep(20 * (intento + 1))
    raise RuntimeError(f"Overpass no entregó la baldosa {destino.name}: {ultimo}")


def descargar_grafo(geom_wgs) -> nx.MultiDiGraph:
    cajas = baldosas(geom_wgs)
    print(f"  {len(cajas)} baldosas. Caché: {CACHE_OSM}", flush=True)
    grafo = None
    for i, (sur, oeste, norte, este) in enumerate(cajas, start=1):
        camino = CACHE_OSM / f"walk_{i:02d}.osm"
        print(f"  baldosa {i}/{len(cajas)} {camino.name}", flush=True)
        descargar_osm(sur, oeste, norte, este, camino)
        try:
            parte = ox.graph_from_xml(
                camino,
                bidirectional=True,
                simplify=True,
                retain_all=True,
            )
        except ox._errors.InsufficientResponseError:
            print("    sin vías caminables", flush=True)
            continue
        print(f"    {parte.number_of_nodes()} nodos, {parte.number_of_edges()} aristas", flush=True)
        grafo = parte if grafo is None else nx.compose(grafo, parte)
        del parte
    if grafo is None or grafo.number_of_edges() == 0:
        raise RuntimeError("La descarga no armó ninguna red peatonal")
    grafo.graph["crs"] = "EPSG:4326"
    return grafo


def main() -> None:
    CACHE_OSM.mkdir(parents=True, exist_ok=True)
    ox.settings.log_console = False
    ox.settings.http_user_agent = USER_AGENT

    print("Armando el polígono urbano...", flush=True)
    upl = cargar_upl()
    _geom_m, geom_wgs = poligono_urbano(upl)
    print("Descargando la red walk por baldosas (OSM XML, filtro walk de OSMnx)...", flush=True)
    G = descargar_grafo(geom_wgs)
    print(f"  descarga: {G.number_of_nodes()} nodos, {G.number_of_edges()} aristas dirigidas", flush=True)

    print(f"Reproyectando a EPSG:{CRS}...", flush=True)
    G = ox.project_graph(G, to_crs=f"EPSG:{CRS}")
    H = a_no_dirigido(G)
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
