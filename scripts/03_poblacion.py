"""
Proyecto Geomática 2026-II — Eje socioeconómico (Daniel, e1_)
T2: Población 2024 por UPL (proyección DANE).

MEJORA sobre el plan original (Proyecto_Geomatica_Plan.md §4.1):
  El plan asumía que la población solo estaba disponible por LOCALIDAD y debía
  repartirse a UPL por área (aproximación con el supuesto de densidad homogénea,
  declarado como limitación). La actualización DANE de agosto de 2025 publica las
  proyecciones de población DIRECTAMENTE POR UPL (33 UPL, 2005-2035), de modo que
  ese reparto por área YA NO ES NECESARIO y la limitación asociada desaparece.

Entrada:
  - datos_crudos/202512_upl_proyeccion_retroproyeccion_poblacion_2005_2035_ago25.xlsx
    "ACTUALIZACIÓN DANE AGOSTO DE 2025. PROYECCIONES DE POBLACIÓN BOGOTÁ"
    Estimación del número de personas 2005-2035 por Unidad de Planeamiento Local (UPL).
    Encabezado en la fila 6 (índice 5). Una fila por (UPL, Área Geográfica, AÑO).
    Columnas relevantes: 'Código UPL' (1-33), 'Nombre UPL', 'Área Geográfica', 'AÑO', 'Total'.

Proceso:
  1. Lee la hoja con encabezado en la fila 6.
  2. Filtra el año 2024 (último año observado/proyectado base del contrato de datos §5.1).
  3. SUMA las dos categorías de 'Área Geográfica' (Cabecera Municipal + Centro Poblado y
     Rural Disperso) por UPL, para no perder la población rural de las UPL Sumapaz,
     Cerros Orientales y Torca.
  4. Normaliza 'Código UPL' (entero 1-33) al formato del contrato: upl_id = 'UPLnn' (texto, 2 dígitos).
  5. Actualiza csv/e1_socioeconomico.csv añadiendo la columna 'poblacion'.

Salida:
  - csv/e1_poblacion.csv            (upl_id, nombre_dane, poblacion)  -- traza del eje de población
  - csv/e1_socioeconomico.csv       (actualizado con la columna 'poblacion')
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CRUDOS = ROOT / "datos_crudos"
CSV = ROOT / "csv"

XLSX = CRUDOS / "202512_upl_proyeccion_retroproyeccion_poblacion_2005_2035_ago25.xlsx"
SOCIO_CSV = CSV / "e1_socioeconomico.csv"
POB_CSV = CSV / "e1_poblacion.csv"

ANIO = 2024  # contrato de datos §5.1


def main():
    print("Leyendo proyección DANE por UPL...")
    df = pd.read_excel(XLSX, header=5)

    # Columnas de interés
    cols = ["Código UPL", "Nombre UPL", "Área Geográfica", "AÑO", "Total"]
    d = df[cols].copy()

    # Descartar filas sin código o sin año (pie de página)
    d = d.dropna(subset=["Código UPL", "AÑO"])
    d["Código UPL"] = d["Código UPL"].astype(int)
    d["AÑO"] = d["AÑO"].astype(int)

    # Filtrar 2024
    y = d[d["AÑO"] == ANIO].copy()

    # Sumar categorías de Área Geográfica (cabecera + rural) por UPL
    pob = (y.groupby(["Código UPL", "Nombre UPL"], as_index=False)["Total"]
             .sum()
             .rename(columns={"Nombre UPL": "nombre_dane", "Total": "poblacion"}))

    # upl_id formato contrato: 'UPLnn'
    pob["upl_id"] = pob["Código UPL"].map(lambda c: f"UPL{int(c):02d}")
    pob["poblacion"] = pob["poblacion"].round().astype(int)
    pob = pob[["upl_id", "nombre_dane", "poblacion"]].sort_values("upl_id").reset_index(drop=True)

    pob.to_csv(POB_CSV, index=False, encoding="utf-8")
    print(f"  -> {POB_CSV}  ({len(pob)} UPL)")
    print(f"  Población total Bogotá {ANIO}: {pob['poblacion'].sum():,}".replace(",", "."))

    # --- Integrar la columna 'poblacion' en el CSV socioeconómico ---
    socio = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})
    socio = socio.drop(columns=[c for c in ["poblacion"] if c in socio.columns])
    socio = socio.merge(pob[["upl_id", "poblacion"]], on="upl_id", how="left")

    # Reordenar columnas: upl_id, nombre, localidad, estrato_moda, poblacion, n_manzanas
    orden = ["upl_id", "nombre", "localidad", "localidad_pct", "estrato_moda", "poblacion", "n_manzanas"]
    socio = socio[[c for c in orden if c in socio.columns]]
    socio = socio.sort_values("upl_id").reset_index(drop=True)
    socio.to_csv(SOCIO_CSV, index=False, encoding="utf-8")
    print(f"  -> {SOCIO_CSV} (actualizado con 'poblacion')")

    # --- Verificación: ¿alguna UPL quedó sin población? ---
    faltan = socio[socio["poblacion"].isna()]
    if len(faltan):
        print("\nAVISO: UPL sin población asignada:")
        print(faltan[["upl_id", "nombre"]].to_string(index=False))
    else:
        print("\nOK: las 33 UPL tienen población asignada.")

    print("\nResultado:")
    print(socio.to_string(index=False))


if __name__ == "__main__":
    main()
