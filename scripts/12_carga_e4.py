"""Valida los cuatro CSV y, con --cargar, actualiza E4 en el Compose local."""
import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IDS = {f"UPL{i:02}" for i in range(1, 34)}
RURALES = {"UPL01", "UPL02", "UPL06"}


def verificar(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def validar(carpeta):
    def leer(nombre):
        df = pd.read_csv(carpeta / nombre, index_col="upl_id")
        verificar(len(df) == 33 and set(df.index) == IDS, f"Claves incorrectas en {nombre}")
        return df.sort_index()

    socio = leer("e1_socioeconomico.csv")
    cob = leer("e2_cob_transporte.csv")["cob_transporte"]
    red = leer("e3_acceso_red_upl.csv")
    final = leer("acceso_upl.csv")
    rural = red.index.isin(RURALES)
    verificar(red.es_rural.eq(rural).all(), "Revisar clasificación rural")
    verificar(cob.between(0, 1).all(), "Cobertura fuera de rango")
    for campo in ["dist_red", "idx_red"]:
        verificar(red[campo].isna().eq(rural).all(), f"Nulos inesperados en {campo}")
    dist = red.dist_red
    verificar(np.isfinite(dist[~rural]).all() and dist.min() >= 0, "Distancia inválida")
    normal = ((dist.max() - dist) / (dist.max() - dist.min())
              if dist.max() > dist.min() else dist.where(rural, 1.0))
    # dist_red se publica con un decimal e idx_red con tres.
    verificar(red.idx_red.dropna().between(0, 1).all() and
              np.allclose(normal, red.idx_red, atol=0.00065, rtol=0, equal_nan=True),
              "idx_red no corresponde al min-max invertido")
    esperado = socio[["estrato_moda", "poblacion"]].copy()
    esperado["cob_transporte"] = cob
    esperado["idx_red"] = red.idx_red
    esperado["idx_acceso"] = (0.60 * cob + 0.40 * red.idx_red).round(4)
    for campo in esperado:
        verificar(np.allclose(esperado[campo], final[campo], equal_nan=True, atol=1e-10, rtol=0),
                  f"Revisar {campo} en acceso_upl.csv")
    verificar(final.nombre.equals(socio.nombre), "Nombres diferentes de E1")
    salida = esperado.drop(columns="idx_red")
    salida["dist_peatonal_m"] = dist
    for c in ["poblacion", "estrato_moda"]:
        salida[c] = salida[c].astype("Int64")
    verificar(salida.poblacion.notna().all() and salida.poblacion.ge(0).all(), "Población inválida")
    verificar(salida.estrato_moda.dropna().between(0, 6).all(), "Estrato inválido")
    return salida


def cargar(datos):
    # Solo se envían claves validadas y campos numéricos por COPY.
    columnas = ["cob_transporte", "dist_peatonal_m", "poblacion", "estrato_moda", "idx_acceso"]
    filas = datos[columnas].to_csv(header=False, lineterminator="\n")
    sql = (ROOT / "sql" / "carga_e4.sql").read_text(encoding="utf-8")
    verificar(sql.count("-- FILAS_CSV") == 1, "Plantilla SQL incompleta")
    subprocess.run(
        ["docker", "compose", "exec", "-T", "postgis", "psql", "-X",
         "-v", "ON_ERROR_STOP=1", "-U", "geomatica", "-d", "geomatica"],
        input=sql.replace("-- FILAS_CSV\n", filas).encode("utf-8"), cwd=ROOT, check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cargar", action="store_true")
    args = parser.parse_args()
    datos = validar(ROOT / "csv")
    print("CSV verificados. 33 UPL, 30 índices y 3 rurales sin índice.", flush=True)
    if args.cargar:
        cargar(datos)
        print("Carga confirmada en e4.acceso_upl.")
