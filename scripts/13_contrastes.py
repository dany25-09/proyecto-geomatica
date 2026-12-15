"""Reproduce los contrastes del artículo desde los CSV, sin conexión a PostGIS."""
from pathlib import Path

import pandas as pd
from scipy.stats import pearsonr, spearmanr

CSV = Path(__file__).resolve().parents[1] / "csv"


def leer(nombre):
    tabla = pd.read_csv(CSV / nombre, index_col="upl_id")
    if len(tabla) != 33 or set(tabla.index) != {f"UPL{i:02}" for i in range(1, 34)}:
        raise ValueError(f"Claves incorrectas en {nombre}")
    return tabla


def contraste(etiqueta, x, y):
    r, p = pearsonr(x, y)
    rho, ps = spearmanr(x, y)
    print(f"{etiqueta} | n={len(x)} | Pearson {r:.5f} p={p:.6g} | Spearman {rho:.5f} p={ps:.6g}")


def main():
    datos = leer("acceso_upl.csv")
    radios = leer("e2_sensibilidad_buffer.csv")
    validas = datos.estrato_moda.isin(range(1, 7))
    for campo in ["cob_transporte", "idx_acceso"]:
        for grupo, mascara in [("1 a 6", validas), ("sensibilidad con 0", datos.estrato_moda.notna())]:
            t = datos.loc[mascara & datos[campo].notna()]
            contraste(f"{campo}, {grupo}", t.estrato_moda, t[campo])
    for a, b in [(300, 500), (500, 800), (300, 800)]:
        contraste(f"Radios {a} y {b}", radios[f"cob_{a}"], radios[f"cob_{b}"])


if __name__ == "__main__":
    main()
