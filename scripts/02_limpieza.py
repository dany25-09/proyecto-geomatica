"""
Proyecto Geomática 2026-II — Eje socioeconómico (Daniel, e1_)
T1: Estrato socioeconómico (moda) por UPL.

Entrada:
  - datos_crudos/manzanaestratificacion.gpkg  (capa ManzanaEstratificacion, ~44.260 manzanas, campo ESTRATO 0-6)
  - datos_crudos/unidadplaneamientolocal.gpkg  (capa UnidadPlaneamientoLocal, 33 UPL, campo CODIGO_UPL)

Proceso (contrato de datos, Proyecto_Geomatica_Plan.md §5.1):
  1. Lee ambas capas con GeoPandas.
  2. Fuerza CRS de origen correcto y reproyecta todo a EPSG:9377 (CTM12, métrico).
  3. Asigna cada manzana a su UPL por el centroide de la manzana (join espacial puntual,
     evita doble conteo de manzanas que tocan dos UPL).
  4. Calcula la MODA del estrato por UPL (estrato predominante).
  5. Escribe csv/e1_socioeconomico.csv con columnas: upl_id, nombre, localidad(vacío, se llena en T2),
     estrato_moda, n_manzanas.

Salida:
  - csv/e1_socioeconomico.csv   (una fila por UPL)
  - datos_procesados/upl_9377.gpkg  (capa base UPL reproyectada, reutilizable)

Nota: el estrato 0 = "sin estrato"; se conserva porque es información real (zonas no residenciales).
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

# --- Rutas (relativas a la raíz del proyecto) ---
ROOT = Path(__file__).resolve().parents[1]
CRUDOS = ROOT / "datos_crudos"
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"
PROC.mkdir(exist_ok=True)
CSV.mkdir(exist_ok=True)

MANZANAS_GPKG = CRUDOS / "manzanaestratificacion.gpkg"
UPL_GPKG = CRUDOS / "unidadplaneamientolocal.gpkg"

CRS_CALCULO = 9377  # CTM12 (oficial IGAC, métrico) — contrato de datos

# El gpkg de manzanas viene con un CRS proyectado de Bogotá correctamente definido
# (GeoPandas lo lee como PCS_CarMAGBOG métrico); el de UPL viene en EPSG:4686 geográfico.
# Reproyectamos ambos a 9377 para trabajar en metros.


def main():
    print("Leyendo capas...")
    manzanas = gpd.read_file(MANZANAS_GPKG, layer="ManzanaEstratificacion")
    upl = gpd.read_file(UPL_GPKG, layer="UnidadPlaneamientoLocal")

    print(f"  Manzanas: {len(manzanas)}  CRS={manzanas.crs}")
    print(f"  UPL:      {len(upl)}  CRS={upl.crs}")

    # --- Reproyectar a CRS métrico de cálculo ---
    manzanas = manzanas.to_crs(epsg=CRS_CALCULO)
    upl = upl.to_crs(epsg=CRS_CALCULO)

    # --- Normalizar campos de la UPL (contrato: upl_id = CODIGO_UPL como texto) ---
    upl = upl.rename(columns={"CODIGO_UPL": "upl_id", "NOMBRE": "nombre"})
    upl["upl_id"] = upl["upl_id"].astype(str).str.strip()
    upl_base = upl[["upl_id", "nombre", "geometry"]].copy()

    # --- Guardar capa base UPL reproyectada (reutilizable por todos) ---
    upl_out = PROC / "upl_9377.gpkg"
    upl_base.to_file(upl_out, layer="upl", driver="GPKG")
    print(f"  -> capa base UPL reproyectada: {upl_out}")

    # --- Estrato por manzana: usar el centroide para asignar a UNA sola UPL ---
    manz = manzanas[["ESTRATO", "geometry"]].copy()
    manz["ESTRATO"] = pd.to_numeric(manz["ESTRATO"], errors="coerce")
    manz = manz.dropna(subset=["ESTRATO"])
    manz["ESTRATO"] = manz["ESTRATO"].astype(int)

    # Centroide de cada manzana (punto) para el join espacial
    manz_pts = manz.copy()
    manz_pts["geometry"] = manz_pts.geometry.representative_point()

    print("Join espacial manzana (centroide) -> UPL...")
    join = gpd.sjoin(manz_pts, upl_base[["upl_id", "geometry"]],
                     how="inner", predicate="within")
    print(f"  Manzanas asignadas a alguna UPL: {len(join)} de {len(manz_pts)}")

    # --- Moda del estrato por UPL ---
    def moda(s: pd.Series) -> int:
        m = s.mode()
        return int(m.iloc[0]) if not m.empty else None

    agg = (join.groupby("upl_id")["ESTRATO"]
           .agg(estrato_moda=moda, n_manzanas="count")
           .reset_index())

    # --- Unir con la lista completa de UPL (para no perder UPL sin manzanas) ---
    out = upl_base[["upl_id", "nombre"]].merge(agg, on="upl_id", how="left")
    out["localidad"] = ""  # se completa en T2 (reparto de población por localidad)
    out = out[["upl_id", "nombre", "localidad", "estrato_moda", "n_manzanas"]]
    out = out.sort_values("upl_id").reset_index(drop=True)

    csv_out = CSV / "e1_socioeconomico.csv"
    out.to_csv(csv_out, index=False, encoding="utf-8")
    print(f"  -> {csv_out}")

    # --- Resumen en consola ---
    print("\nResultado (estrato moda por UPL):")
    print(out.to_string(index=False))
    sin = out["estrato_moda"].isna().sum()
    if sin:
        print(f"\nAVISO: {sin} UPL sin manzanas asignadas (estrato_moda vacío).")
    print(f"\nTotal UPL: {len(out)}  |  manzanas usadas: {len(join)}")


if __name__ == "__main__":
    main()
