"""
Proyecto Geomática 2026-II — Eje socioeconómico (Daniel, e1_)
T3: Estadística socioeconómica por UPL (consolidación y validación del eje).

NOTA DE ACTUALIZACIÓN: la descripción original de T3 hablaba de "por UPZ" y de una capa
base `upz.gpkg`. Con la actualización del POT (Decreto 555 de 2021) la unidad vigente es la
**UPL** (33 unidades); la capa base es `datos_procesados/upl_9377.gpkg` y la clave es `upl_id`
(= CODIGO_UPL, formato 'UPLnn'). No se usa UPZ.

Esta tarea NO recalcula nada: consolida lo que produjeron T1 (estrato moda, 02_limpieza.py)
y T2 (población 2024 DANE por UPL, 03_poblacion.py), VALIDA el contrato de datos y genera la
estadística descriptiva que alimenta la Tabla III del artículo.

Entrada:
  - csv/e1_socioeconomico.csv  (ya con upl_id, nombre, localidad, localidad_pct, estrato_moda, poblacion, n_manzanas)
  - datos_procesados/upl_9377.gpkg  (capa base UPL; para validar que las 33 UPL cuadran)

Contrato mínimo exigido por el grupo (§5.1): columnas upl_id, poblacion, estrato_moda.

Reglas de datos aplicadas:
  - 33 UPL, clave upl_id única, formato 'UPLnn'.
  - poblacion: entero >= 0, sin nulos (DANE por UPL, año 2024).
  - estrato_moda: entero 0-6; se CONSERVA NULL donde no hay manzanas (contrato: NULL = sin dato,
    no se imputa 0). Estrato 0 = "sin estrato" es dato real y distinto de NULL.
      * UPL01 Sumapáz: 100% rural, sin manzanas de estratificación -> estrato_moda NULL (correcto).
      * UPL07 Torca: estrato_moda 0 (sin estrato), dato real.

Salida:
  - csv/e1_socioeconomico.csv          (reescrito canónico, columnas ordenadas y tipadas)
  - csv/e1_estadistica_estrato.csv     (Tabla III: n_upl, poblacion y % por estrato)
  - csv/e1_estadistica_localidad.csv   (resumen por localidad dominante; contexto)
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"

SOCIO_CSV = CSV / "e1_socioeconomico.csv"
UPL_GPKG = PROC / "upl_9377.gpkg"
OUT_ESTRATO = CSV / "e1_estadistica_estrato.csv"
OUT_LOCALIDAD = CSV / "e1_estadistica_localidad.csv"

N_UPL = 33


def validar(df: pd.DataFrame) -> None:
    """Chequeos del contrato de datos. Lanza AssertionError si algo no cumple."""
    errores = []

    # Columnas mínimas del contrato
    for col in ("upl_id", "poblacion", "estrato_moda"):
        if col not in df.columns:
            errores.append(f"falta columna obligatoria '{col}'")

    # 33 UPL, clave única
    if len(df) != N_UPL:
        errores.append(f"se esperaban {N_UPL} UPL, hay {len(df)}")
    if df["upl_id"].duplicated().any():
        errores.append("upl_id duplicado")

    # Formato de la clave
    malformados = df.loc[~df["upl_id"].str.match(r"^UPL\d{2}$"), "upl_id"].tolist()
    if malformados:
        errores.append(f"upl_id con formato inválido: {malformados}")

    # Población: sin nulos, entero no negativo
    if df["poblacion"].isna().any():
        errores.append("hay poblacion nula")
    elif (df["poblacion"] < 0).any():
        errores.append("hay poblacion negativa")

    # Estrato: cuando existe, entero 0-6
    est = df["estrato_moda"].dropna()
    fuera = est[(est < 0) | (est > 6)]
    if len(fuera):
        errores.append(f"estrato_moda fuera de rango 0-6: {fuera.tolist()}")

    if errores:
        raise AssertionError("Validación del contrato fallida:\n  - " + "\n  - ".join(errores))


def main():
    df = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})

    # --- Tipado consistente ---
    df["upl_id"] = df["upl_id"].str.strip()
    df["poblacion"] = pd.to_numeric(df["poblacion"], errors="coerce").astype("Int64")
    df["estrato_moda"] = pd.to_numeric(df["estrato_moda"], errors="coerce").astype("Int64")
    if "n_manzanas" in df.columns:
        df["n_manzanas"] = pd.to_numeric(df["n_manzanas"], errors="coerce").astype("Int64")
    if "localidad_pct" in df.columns:
        df["localidad_pct"] = pd.to_numeric(df["localidad_pct"], errors="coerce").round(1)

    # --- Cruce de control con la capa base UPL (las 33 UPL deben coincidir) ---
    upl = gpd.read_file(UPL_GPKG, layer="upl")
    base_ids = set(upl["upl_id"].astype(str).str.strip())
    csv_ids = set(df["upl_id"])
    faltan = base_ids - csv_ids
    sobran = csv_ids - base_ids
    if faltan or sobran:
        print(f"AVISO: desajuste con upl_9377.gpkg. Faltan={faltan} Sobran={sobran}")

    # --- Validación del contrato ---
    validar(df)

    # --- Reescritura canónica (orden de columnas fijo) ---
    orden = ["upl_id", "nombre", "localidad", "localidad_pct",
             "estrato_moda", "poblacion", "n_manzanas"]
    df = df[[c for c in orden if c in df.columns]].sort_values("upl_id").reset_index(drop=True)
    df.to_csv(SOCIO_CSV, index=False, encoding="utf-8")
    print(f"OK contrato validado -> {SOCIO_CSV}  ({len(df)} UPL)")

    # --- Tabla III: estadística por estrato ---
    pob_total = int(df["poblacion"].sum())
    g = df.groupby("estrato_moda", dropna=False)
    tab = g.agg(
        n_upl=("upl_id", "count"),
        poblacion=("poblacion", "sum"),
    ).reset_index()
    tab["poblacion"] = tab["poblacion"].astype("Int64")
    tab["pct_poblacion"] = (tab["poblacion"].astype(float) / pob_total * 100).round(1)
    # Etiqueta legible del estrato
    tab["estrato"] = tab["estrato_moda"].apply(
        lambda v: "Sin dato (rural)" if pd.isna(v) else ("0 (sin estrato)" if v == 0 else str(int(v)))
    )
    tab = tab[["estrato", "n_upl", "poblacion", "pct_poblacion"]]
    tab.to_csv(OUT_ESTRATO, index=False, encoding="utf-8")
    print(f"  -> {OUT_ESTRATO}")

    # --- Resumen por localidad dominante (contexto) ---
    if "localidad" in df.columns:
        loc = (df.groupby("localidad")
                 .agg(n_upl=("upl_id", "count"), poblacion=("poblacion", "sum"))
                 .reset_index()
                 .sort_values("poblacion", ascending=False))
        loc["poblacion"] = loc["poblacion"].astype("Int64")
        loc.to_csv(OUT_LOCALIDAD, index=False, encoding="utf-8")
        print(f"  -> {OUT_LOCALIDAD}")

    # --- Reporte en consola ---
    print(f"\nPoblación total Bogotá 2024 (suma UPL): {pob_total:,}".replace(",", "."))
    print("\nTabla III — Estadística por estrato (moda por UPL):")
    print(tab.to_string(index=False))
    print("\nEstadísticos de población por UPL:")
    desc = df["poblacion"].astype(float).describe()[["mean", "min", "50%", "max"]]
    print(f"  media={desc['mean']:,.0f}  min={desc['min']:,.0f}  "
          f"mediana={desc['50%']:,.0f}  max={desc['max']:,.0f}".replace(",", "."))
    nulos_est = int(df["estrato_moda"].isna().sum())
    print(f"\nUPL sin estrato (NULL, rural sin manzanas): {nulos_est} "
          f"-> {df.loc[df['estrato_moda'].isna(),'nombre'].tolist()}")


if __name__ == "__main__":
    main()
