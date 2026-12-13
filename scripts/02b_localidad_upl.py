"""
Proyecto Geomática 2026-II — Eje socioeconómico (Daniel, e1_)
Complemento: asigna la LOCALIDAD a cada UPL (rellena la columna 'localidad').

Motivación:
  La capa cruda de UPL (unidadplaneamientolocal.gpkg) NO trae el nombre de la localidad
  (solo 'SECTOR', que es una agrupación administrativa de la SDP, no la localidad).
  La relación UPL->localidad NO es 1:1 por nombre (p. ej. Torca, Britalia, Porvenir,
  Edén son UPL sin localidad homónima), así que NO puede codificarse a mano con fiabilidad.

  IMPORTANTE (verificado con los datos): contra la creencia habitual, con la capa de
  localidades VIGENTE de IDECA varias UPL SÍ se reparten entre dos o más localidades
  (p. ej. UPL20 Rafael Uribe: 61% Usme / 38% Rafael Uribe Uribe; UPL22 Restrepo: 55% / 45%;
  UPL23 Centro Histórico se reparte entre Santa Fe, Los Mártires y Candelaria; UPL06 Cerros
  Orientales cruza 5 localidades). Por eso la localidad se asigna por MAYOR SOLAPE DE ÁREA
  (no por el punto representativo, que en UPL repartidas puede caer en la localidad minoritaria),
  y se guarda 'localidad_pct' = % del área de la UPL que cae en la localidad asignada, para
  dejar traza de los casos divididos. Es una etiqueta de contexto: NO interviene en la población
  (que viene oficial por UPL) ni en el cálculo de acceso.

Fuente de localidades (oficial, IDECA / Catastro Bogotá, Mapa de Referencia):
  ArcGIS REST, capa 'Localidad' (id 4), campos LOCNOMBRE y LOCCODIGO.
  https://serviciosgis.catastrobogota.gov.co/arcgis/rest/services/Mapa_Referencia/mapa_base_3857/MapServer/4

Entrada:
  - datos_procesados/upl_9377.gpkg (capa base UPL en EPSG:9377, generada por 02_limpieza.py)
  - csv/e1_socioeconomico.csv

Salida:
  - datos_procesados/localidades_9377.gpkg (capa de localidades descargada y reproyectada; traza)
  - csv/e1_socioeconomico.csv (columnas 'localidad' y 'localidad_pct' rellenadas)
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"

UPL_GPKG = PROC / "upl_9377.gpkg"
LOC_GPKG = PROC / "localidades_9377.gpkg"
SOCIO_CSV = CSV / "e1_socioeconomico.csv"

CRS_CALCULO = 9377  # CTM12 (contrato de datos)

QUERY_URL = (
    "https://serviciosgis.catastrobogota.gov.co/arcgis/rest/services/"
    "Mapa_Referencia/mapa_base_3857/MapServer/4/query"
)


def descargar_localidades() -> gpd.GeoDataFrame:
    """Descarga la capa de localidades (GeoJSON) del Mapa de Referencia de IDECA."""
    params = {
        "where": "1=1",
        "outFields": "LOCNOMBRE,LOCCODIGO",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    print("Descargando capa de localidades (IDECA)...")
    r = requests.get(QUERY_URL, params=params, timeout=120)
    r.raise_for_status()
    gdf = gpd.read_file(r.text)
    gdf = gdf.set_crs(epsg=4326, allow_override=True)
    print(f"  Localidades descargadas: {len(gdf)}")
    return gdf


def main():
    loc = descargar_localidades()

    # Reproyectar a métrico y guardar traza
    loc = loc.to_crs(epsg=CRS_CALCULO)
    loc = loc.rename(columns={"LOCNOMBRE": "localidad", "LOCCODIGO": "loc_codigo"})
    loc["localidad"] = loc["localidad"].astype(str).str.strip().str.title()
    loc.to_file(LOC_GPKG, layer="localidades", driver="GPKG")
    print(f"  -> {LOC_GPKG}")

    # UPL base
    upl = gpd.read_file(UPL_GPKG, layer="upl")
    if upl.crs is None or upl.crs.to_epsg() != CRS_CALCULO:
        upl = upl.to_crs(epsg=CRS_CALCULO)

    # Asignación por MAYOR SOLAPE DE ÁREA (robusto a UPL que cruzan varias localidades).
    area_upl = upl.set_index("upl_id").geometry.area

    inter = gpd.overlay(
        upl[["upl_id", "geometry"]],
        loc[["localidad", "geometry"]],
        how="intersection",
        keep_geom_type=True,
    )
    inter["area_int"] = inter.geometry.area
    # Sumar área por (upl_id, localidad) por si quedan múltiples trozos
    agg = (inter.groupby(["upl_id", "localidad"], as_index=False)["area_int"].sum())
    agg["pct"] = agg.apply(lambda r: r["area_int"] / area_upl[r["upl_id"]] * 100, axis=1)

    # Localidad dominante por UPL
    best = agg.sort_values("area_int").groupby("upl_id").tail(1)
    mapa_loc = dict(zip(best["upl_id"], best["localidad"]))
    mapa_pct = dict(zip(best["upl_id"], best["pct"].round(1)))

    # Actualizar el CSV socioeconómico
    socio = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})
    socio["localidad"] = socio["upl_id"].map(mapa_loc)
    socio["localidad_pct"] = socio["upl_id"].map(mapa_pct)

    # Orden de columnas
    orden = ["upl_id", "nombre", "localidad", "localidad_pct",
             "estrato_moda", "poblacion", "n_manzanas"]
    socio = socio[[c for c in orden if c in socio.columns]]
    socio.to_csv(SOCIO_CSV, index=False, encoding="utf-8")
    print(f"  -> {SOCIO_CSV} (columnas 'localidad' y 'localidad_pct' rellenadas)")

    sin = socio["localidad"].isna().sum()
    print(f"\nUPL sin localidad: {sin}")
    print("\nUPL -> localidad (dominante por área):")
    print(socio[["upl_id", "nombre", "localidad", "localidad_pct"]].to_string(index=False))

    # Avisar de las UPL repartidas (solape < 90%), por transparencia
    repartidas = socio[socio["localidad_pct"] < 90]
    if len(repartidas):
        print("\nAVISO: UPL que se reparten entre varias localidades (solape < 90%):")
        print(repartidas[["upl_id", "nombre", "localidad", "localidad_pct"]].to_string(index=False))
        print("  -> La 'localidad' asignada es la dominante; ver localidad_pct. "
              "No afecta población ni acceso (etiqueta de contexto).")


if __name__ == "__main__":
    main()
