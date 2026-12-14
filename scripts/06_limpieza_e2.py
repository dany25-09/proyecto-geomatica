"""
Proyecto Geomática 2026-II — Eje de buffers (Sebastián, e2)
Paso 1: limpieza y reproyección a EPSG:9377.

Entrada:
  - datos_crudos/Estaciones_troncal.geojson   (152 puntos, CRS84 = lon/lat)
  - datos_crudos/Zonas_SITP.geojson           (9 polígonos de zona, CRS84)
  - datos_procesados/upl_9377.gpkg            (33 UPL ya en EPSG:9377)

Proceso:
  1. Lee las dos capas. El GeoJSON viene en grados (CRS84), no en metros.
  2. Reproyecta a EPSG:9377 (CTM12, oficial IGAC). Ahí la unidad es el metro,
     que es lo que hace válido un buffer de 500 m.
  3. Asigna a cada estación la UPL que la contiene (upl_id). Si la estación
     cae fuera de Bogotá (extensión a Soacha), upl_id queda vacío: no se
     inventa un código ni se pone 0.
  4. Las zonas SITP no reciben un solo upl_id: cada zona cubre muchas UPL.

Salida:
  - datos_procesados/estaciones_tm_9377.gpkg
  - datos_procesados/zonas_sitp_9377.gpkg

Este script no calcula buffers. Eso es el paso siguiente.
"""

from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
CRUDOS = ROOT / "datos_crudos"
PROC = ROOT / "datos_procesados"
PROC.mkdir(exist_ok=True)

ESTACIONES_IN = CRUDOS / "Estaciones_troncal.geojson"
SITP_IN = CRUDOS / "Zonas_SITP.geojson"
UPL_GPKG = PROC / "upl_9377.gpkg"

CRS_CALCULO = 9377  # CTM12, metros. Contrato de datos del grupo.


def a_9377(gdf: gpd.GeoDataFrame, nombre: str) -> gpd.GeoDataFrame:
    """Pasa una capa de grados (lon/lat) a metros (EPSG:9377)."""
    print(f"  {nombre}: {len(gdf)} registros, CRS de origen = {gdf.crs}")
    if gdf.crs is None:
        # CRS84 del GeoJSON es longitud/latitud. Si el lector no lo declara,
        # se asigna EPSG:4326, que en la práctica es el mismo eje.
        gdf = gdf.set_crs(4326)
        print("    (CRS vacío: se asignó EPSG:4326, equivalente práctico de CRS84)")
    gdf = gdf.to_crs(epsg=CRS_CALCULO)
    print(f"    -> CRS de cálculo = {gdf.crs}")
    return gdf


def main():
    print("Leyendo capas...")
    estaciones = gpd.read_file(ESTACIONES_IN)
    sitp = gpd.read_file(SITP_IN)
    upl = gpd.read_file(UPL_GPKG, layer="upl")

    # Ejemplo concreto, antes de reproyectar: la primera estación en grados.
    p0 = estaciones.geometry.iloc[0]
    print(f"\nEjemplo en grados (antes): {estaciones['nom_est'].iloc[0]}")
    print(f"  longitud = {p0.x:.5f}   latitud = {p0.y:.5f}")

    print("\nReproyectando a EPSG:9377...")
    estaciones = a_9377(estaciones, "Estaciones TM")
    sitp = a_9377(sitp, "Zonas SITP")

    p1 = estaciones.geometry.iloc[0]
    print(f"\nEjemplo en metros (después): {estaciones['nom_est'].iloc[0]}")
    print(f"  este = {p1.x:,.1f} m   norte = {p1.y:,.1f} m")

    if upl.crs is None or upl.crs.to_epsg() != CRS_CALCULO:
        raise SystemExit(
            f"La capa UPL no está en EPSG:{CRS_CALCULO} (tiene {upl.crs}). "
            "Regenera datos_procesados/upl_9377.gpkg con scripts/02_limpieza.py."
        )

    # Campos que sí usa el eje. El resto (capacidad de buses, fechas de edición)
    # no entra al análisis de cobertura.
    estaciones = estaciones.rename(columns={"nom_est": "nombre"})
    estaciones["tipo"] = "TM"
    estaciones = estaciones[["num_est", "nombre", "ub_est", "tipo", "geometry"]].copy()

    print("\nAsignando upl_id a cada estación...")
    unidas = gpd.sjoin(
        estaciones,
        upl[["upl_id", "geometry"]],
        how="left",
        predicate="intersects",
    )
    # Un punto justo sobre el límite de dos UPL puede unirse dos veces.
    # Se conserva una sola fila por estación.
    duplicadas = int(unidas["num_est"].duplicated().sum())
    unidas = unidas.drop_duplicates(subset=["num_est"], keep="first")
    unidas = unidas.drop(columns=["index_right"])

    fuera = int(unidas["upl_id"].isna().sum())
    print(f"  Estaciones dentro de alguna UPL: {len(unidas) - fuera}")
    print(f"  Estaciones fuera de Bogotá (upl_id vacío): {fuera}")
    if duplicadas:
        print(f"  Estaciones sobre el límite de dos UPL (se dejó una): {duplicadas}")
    if fuera:
        print("  Fuera de Bogotá:")
        print(unidas.loc[unidas["upl_id"].isna(), ["num_est", "nombre", "ub_est"]]
              .to_string(index=False))

    sitp = sitp[["nombre", "zona", "letra", "geometry"]].copy()
    # Cada zona SITP cruza varias UPL: no se le asigna un único upl_id.

    est_out = PROC / "estaciones_tm_9377.gpkg"
    sitp_out = PROC / "zonas_sitp_9377.gpkg"
    unidas.to_file(est_out, layer="estaciones", driver="GPKG")
    sitp.to_file(sitp_out, layer="sitp", driver="GPKG")
    print(f"\n  -> {est_out}")
    print(f"  -> {sitp_out}")
    print(f"\nListo: {len(unidas)} estaciones y {len(sitp)} zonas en EPSG:{CRS_CALCULO}.")


if __name__ == "__main__":
    main()
