"""
Proyecto Geomática 2026-II — Integración final (Daniel, rol de cierre)
Une los CSV de los ejes por upl_id y construye el índice de acceso por UPL.

Entradas:
  - csv/e1_socioeconomico.csv   (upl_id, nombre, localidad, estrato_moda, poblacion, ...)
  - csv/e2_cob_transporte.csv   (upl_id, cob_transporte)            [Sebastián, buffers]
  - csv/e3_acceso_red_upl.csv   (upl_id, ..., idx_red)              [Edwin, red peatonal]

Índice de acceso (plan §4.4), dominado por el transporte público:
    idx_acceso = w1 * cob_transporte + w2 * idx_red          con w1 + w2 = 1
    w1 = 0.60  (cobertura por áreas de servicio a estaciones troncales TM)
    w2 = 0.40  (accesibilidad real por red peatonal)
Ambos insumos están en escala 0–1 (cob_transporte es fracción cubierta; idx_red ya normalizado).

Manejo de nulos (contrato §5.1: NULL = sin dato, no se imputa 0):
  - Las UPL rurales sin red peatonal (idx_red vacío) quedan con idx_acceso NULL.
  - No se fuerza a 0 para no falsear el acceso.

Salida:
  - csv/acceso_upl.csv  (upl_id, nombre, estrato_moda, poblacion, cob_transporte, idx_red, idx_acceso)
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "csv"

W1_TRANSPORTE = 0.60
W2_RED = 0.40

OUT = CSV / "acceso_upl.csv"


def main():
    e1 = pd.read_csv(CSV / "e1_socioeconomico.csv", dtype={"upl_id": str})
    e2 = pd.read_csv(CSV / "e2_cob_transporte.csv", dtype={"upl_id": str})
    e3 = pd.read_csv(CSV / "e3_acceso_red_upl.csv", dtype={"upl_id": str})

    df = (e1[["upl_id", "nombre", "estrato_moda", "poblacion"]]
          .merge(e2[["upl_id", "cob_transporte"]], on="upl_id", how="left")
          .merge(e3[["upl_id", "idx_red"]], on="upl_id", how="left"))

    # Índice de acceso integrado (NaN si falta cualquiera de los dos insumos)
    df["idx_acceso"] = (W1_TRANSPORTE * df["cob_transporte"]
                        + W2_RED * df["idx_red"]).round(4)

    df = df.sort_values("upl_id").reset_index(drop=True)
    df.to_csv(OUT, index=False, encoding="utf-8")
    print(f"-> {OUT}  ({len(df)} UPL)")

    sin = df["idx_acceso"].isna().sum()
    print(f"UPL sin idx_acceso (sin red/cobertura, rural): {sin} "
          f"-> {df.loc[df['idx_acceso'].isna(),'nombre'].tolist()}")

    val = df.dropna(subset=["idx_acceso"])
    print(f"\nidx_acceso: min={val['idx_acceso'].min():.3f} "
          f"media={val['idx_acceso'].mean():.3f} max={val['idx_acceso'].max():.3f}")
    print("\nTop 5 mayor acceso:")
    print(val.nlargest(5, "idx_acceso")[["upl_id", "nombre", "estrato_moda", "idx_acceso"]].to_string(index=False))
    print("\nTop 5 menor acceso:")
    print(val.nsmallest(5, "idx_acceso")[["upl_id", "nombre", "estrato_moda", "idx_acceso"]].to_string(index=False))


if __name__ == "__main__":
    main()
