"""
Proyecto Geomática 2026-II — Eje de buffers (Sebastián, e2)
Paso 2: áreas de servicio y cobertura por UPL.

Entrada que recibe el script:
  - datos_procesados/estaciones_tm_9377.gpkg  (152 estaciones, EPSG:9377)
  - datos_procesados/upl_9377.gpkg            (33 UPL, EPSG:9377)

Qué es un buffer en nuestro contexto:
  un círculo de radio fijo alrededor de cada estación. 500 m equivale,
  en orden de magnitud, a unos 5–7 minutos caminando en línea recta.

Proceso, para cada radio (300, 500 y 800 m):
  1. Dibuja el círculo de cada estación.
  2. Une los círculos que se pisan (union). Si no se unieran, el área
     compartida por dos estaciones se contaría dos veces.
  3. Para cada UPL: cob = área de la UPL dentro de esa unión / área de la UPL.
     El resultado queda entre 0 y 1. Cero es cobertura medida, no dato faltante.

El valor oficial del grupo es el de 500 m y se guarda como cob_transporte.
300 m y 800 m son el análisis de sensibilidad: sirven para ver si el
orden de las UPL cambia al mover el radio.

Las zonas SITP no entran en este cálculo. Son polígonos de zona, no paraderos.

Salida:
  - csv/e2_cob_transporte.csv          (contrato: upl_id, cob_transporte)
  - csv/e2_sensibilidad_buffer.csv     (cob_300, cob_500, cob_800, n_estaciones)
  - datos_procesados/buffers_tm_9377.gpkg  (la unión de círculos, una capa por radio)
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"
CSV.mkdir(exist_ok=True)

ESTACIONES_GPKG = PROC / "estaciones_tm_9377.gpkg"
UPL_GPKG = PROC / "upl_9377.gpkg"

CRS_CALCULO = 9377
RADIOS_M = (300, 500, 800)
RADIO_OFICIAL = 500


def cobertura(upl: gpd.GeoDataFrame, area_servicio) -> pd.Series:
    """Fracción del área de cada UPL que cae dentro del área de servicio."""
    dentro = upl.geometry.intersection(area_servicio)
    cob = dentro.area / upl.geometry.area
    return cob.clip(lower=0, upper=1)


def main():
    print("Leyendo capas en EPSG:9377...")
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")
    upl = gpd.read_file(UPL_GPKG, layer="upl")

    if estaciones.crs.to_epsg() != CRS_CALCULO or upl.crs.to_epsg() != CRS_CALCULO:
        raise SystemExit(
            "Estaciones o UPL no están en EPSG:9377. "
            "Corre primero scripts/06_limpieza_e2.py."
        )

    print(f"  Estaciones: {len(estaciones)}   UPL: {len(upl)}")

    # Una fila por UPL, en el orden del contrato (upl_id de texto).
    out = upl[["upl_id", "nombre"]].copy()
    out["upl_id"] = out["upl_id"].astype(str).str.strip()
    n_por_upl = (
        estaciones.dropna(subset=["upl_id"])
        .groupby("upl_id")
        .size()
        .rename("n_estaciones")
    )
    out = out.merge(n_por_upl, on="upl_id", how="left")
    out["n_estaciones"] = out["n_estaciones"].fillna(0).astype(int)

    capas_buffer = {}
    for radio in RADIOS_M:
        print(f"Buffer de {radio} m: uniendo {len(estaciones)} círculos...")
        area = estaciones.geometry.buffer(radio).union_all()
        out[f"cob_{radio}"] = cobertura(upl, area).to_numpy()
        capas_buffer[radio] = area
        print(f"  cobertura media = {out[f'cob_{radio}'].mean():.3f}")

    # Contrato de datos: una sola columna, la del radio oficial.
    contrato = out[["upl_id"]].copy()
    contrato["cob_transporte"] = out[f"cob_{RADIO_OFICIAL}"]
    contrato = contrato.sort_values("upl_id").reset_index(drop=True)

    sensibilidad = out[
        ["upl_id", "nombre", "n_estaciones", "cob_300", "cob_500", "cob_800"]
    ].sort_values("upl_id").reset_index(drop=True)

    csv_contrato = CSV / "e2_cob_transporte.csv"
    csv_sens = CSV / "e2_sensibilidad_buffer.csv"
    contrato.to_csv(csv_contrato, index=False, encoding="utf-8")
    sensibilidad.to_csv(csv_sens, index=False, encoding="utf-8")

    # Geometría de las áreas de servicio, para el mapa del paso siguiente.
    buffer_out = PROC / "buffers_tm_9377.gpkg"
    for radio, area in capas_buffer.items():
        gdf = gpd.GeoDataFrame(
            {"radio_m": [radio]},
            geometry=[area],
            crs=f"EPSG:{CRS_CALCULO}",
        )
        gdf.to_file(buffer_out, layer=f"buffer_{radio}", driver="GPKG")

    rho_300 = sensibilidad["cob_300"].corr(sensibilidad["cob_500"], method="spearman")
    rho_800 = sensibilidad["cob_500"].corr(sensibilidad["cob_800"], method="spearman")

    print(f"\n  -> {csv_contrato}")
    print(f"  -> {csv_sens}")
    print(f"  -> {buffer_out}")
    print("\nCobertura a 500 m (cob_transporte), de mayor a menor:")
    orden = sensibilidad.sort_values("cob_500", ascending=False)
    vista = orden[["upl_id", "nombre", "n_estaciones", "cob_300", "cob_500", "cob_800"]]
    print(vista.to_string(index=False, formatters={
        "cob_300": "{:.3f}".format,
        "cob_500": "{:.3f}".format,
        "cob_800": "{:.3f}".format,
    }))
    print(f"\nSensibilidad (Spearman del ranking):")
    print(f"  300 m vs 500 m: {rho_300:.3f}")
    print(f"  500 m vs 800 m: {rho_800:.3f}")
    print(f"UPL con cobertura 0 a 500 m: {(sensibilidad['cob_500'] == 0).sum()}")


if __name__ == "__main__":
    main()
