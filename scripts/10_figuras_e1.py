"""
Proyecto Geomática 2026-II — Eje socioeconómico (Daniel, e1_)
T4 + T5: Figuras del eje socioeconómico.

Figuras que produce este script (las que NO dependen de otros ejes):
  - Fig. 1  (T4): Mapa de localización — Bogotá + sus 33 UPL, etiquetadas y coloreadas por estrato moda.
  - Fig. 11 (T5): Barras de % de población por estrato socioeconómico.

Figura preparada pero BLOQUEADA (depende del índice de acceso de Sebastián/Edwin, aún inexistente):
  - Fig. 9 (T5): Acceso promedio por estrato. Requiere la columna de acceso por UPL
    (p. ej. cob_transporte o idx_acceso). Se genera cuando exista csv/acceso_upl.csv.

Entradas:
  - datos_procesados/upl_9377.gpkg      (capa base UPL, EPSG:9377)
  - csv/e1_socioeconomico.csv           (upl_id, nombre, estrato_moda, poblacion, ...)
  - csv/e1_estadistica_estrato.csv      (estrato, n_upl, poblacion, pct_poblacion)

Salidas (carpeta figuras/):
  - figuras/fig01_localizacion.png
  - figuras/fig11_poblacion_estrato.png
  - figuras/fig09_acceso_estrato.png    (solo si hay datos de acceso)
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # backend no interactivo: genera PNG a archivo sin ventana/Tk

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"
FIG = ROOT / "figuras"
FIG.mkdir(exist_ok=True)

UPL_GPKG = PROC / "upl_9377.gpkg"
SOCIO_CSV = CSV / "e1_socioeconomico.csv"
ESTRATO_CSV = CSV / "e1_estadistica_estrato.csv"
ACCESO_CSV = CSV / "acceso_upl.csv"  # lo produce el cierre integrador (otros ejes)

DPI = 300

# Paleta por estrato (1-6); 0 = sin estrato, NaN = sin dato (rural)
COLOR_ESTRATO = {
    0: "#bdbdbd",   # gris: sin estrato
    1: "#d73027",   # rojo
    2: "#fc8d59",   # naranja
    3: "#fee090",   # amarillo
    4: "#e0f3f8",   # azul claro
    5: "#91bfdb",   # azul
    6: "#4575b4",   # azul oscuro
}
COLOR_SINDATO = "#f0f0f0"  # casi blanco: sin dato (rural)


def cargar():
    upl = gpd.read_file(UPL_GPKG, layer="upl")
    socio = pd.read_csv(SOCIO_CSV, dtype={"upl_id": str})
    upl = upl.merge(socio, on="upl_id", how="left", suffixes=("", "_csv"))
    # 'nombre' puede venir de ambos; conservar el de la capa
    if "nombre_csv" in upl.columns:
        upl = upl.drop(columns=["nombre_csv"])
    return upl, socio


def color_de(estrato) -> str:
    if pd.isna(estrato):
        return COLOR_SINDATO
    return COLOR_ESTRATO.get(int(estrato), COLOR_SINDATO)


# ---------------------------------------------------------------------------
# Fig. 1 — Mapa de localización: Bogotá + 33 UPL (color por estrato moda)
#
# Autocontenido (sin tiles externos): muestra las 33 UPL coloreadas por estrato
# y etiquetadas con su número, con flecha de norte y barra de escala. Reproducible
# sin depender de servidores de basemap (que bloquean el acceso programático).
# ---------------------------------------------------------------------------
def _barra_escala(ax, gdf, frac=0.25):
    """Dibuja una barra de escala simple en metros (CRS métrico, EPSG:9377)."""
    xmin, ymin, xmax, ymax = gdf.total_bounds
    ancho = xmax - xmin
    # Longitud "redonda" cercana a frac del ancho
    objetivo = ancho * frac
    pasos = [1000, 2000, 5000, 10000, 20000, 50000]
    L = min(pasos, key=lambda p: abs(p - objetivo))
    x0 = xmin + ancho * 0.05
    y0 = ymin + (ymax - ymin) * 0.04
    h = (ymax - ymin) * 0.008
    ax.add_patch(plt.Rectangle((x0, y0), L, h, facecolor="#111111", edgecolor="#111111"))
    ax.text(x0 + L / 2, y0 + h * 2.2, f"{L/1000:.0f} km",
            ha="center", va="bottom", fontsize=7)


def _flecha_norte(ax, gdf):
    xmin, ymin, xmax, ymax = gdf.total_bounds
    x = xmax - (xmax - xmin) * 0.06
    y0 = ymin + (ymax - ymin) * 0.06
    dy = (ymax - ymin) * 0.06
    ax.annotate("N", xy=(x, y0 + dy), xytext=(x, y0),
                ha="center", va="center", fontsize=10, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.5))


def fig01_localizacion(upl: gpd.GeoDataFrame):
    g = upl.copy()  # EPSG:9377 (métrico) — bueno para escala y forma
    g["_color"] = g["estrato_moda"].apply(color_de)

    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    g.plot(ax=ax, color=g["_color"], edgecolor="#333333", linewidth=0.5)

    # Etiquetas: código UPL (número) en el punto representativo
    for _, r in g.iterrows():
        c = r.geometry.representative_point()
        ax.annotate(r["upl_id"].replace("UPL", ""), xy=(c.x, c.y),
                    ha="center", va="center", fontsize=5.5, color="#111111")

    _barra_escala(ax, g)
    _flecha_norte(ax, g)

    ax.set_title("Bogotá D.C. — 33 Unidades de Planeamiento Local (UPL)\n"
                 "coloreadas por estrato socioeconómico (moda)", fontsize=10)
    ax.set_axis_off()
    ax.set_aspect("equal")

    # Leyenda de estratos presentes
    presentes = sorted({int(e) for e in upl["estrato_moda"].dropna().unique()})
    handles = [Patch(facecolor=COLOR_ESTRATO[e], edgecolor="#333333",
                     label=("0 (sin estrato)" if e == 0 else f"Estrato {e}"))
               for e in presentes]
    if upl["estrato_moda"].isna().any():
        handles.append(Patch(facecolor=COLOR_SINDATO, edgecolor="#333333",
                             label="Sin dato (rural)"))
    ax.legend(handles=handles, loc="upper left", fontsize=7, title="Estrato (moda)",
              title_fontsize=7, framealpha=0.95)

    out = FIG / "fig01_localizacion.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


# ---------------------------------------------------------------------------
# Fig. 11 — % de población por estrato (barras)
# ---------------------------------------------------------------------------
def fig11_poblacion_estrato():
    tab = pd.read_csv(ESTRATO_CSV)
    # Ordenar: estratos 0..6 primero, "Sin dato" al final
    def orden(v):
        s = str(v)
        if s.startswith("0"):
            return 0
        if s[0].isdigit():
            return int(s[0])
        return 99
    tab = tab.sort_values(by="estrato", key=lambda col: col.map(orden)).reset_index(drop=True)

    colores = []
    for v in tab["estrato"]:
        s = str(v)
        if s[0].isdigit():
            colores.append(COLOR_ESTRATO.get(int(s[0]), COLOR_SINDATO))
        else:
            colores.append(COLOR_SINDATO)

    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    barras = ax.bar(tab["estrato"].astype(str), tab["pct_poblacion"],
                    color=colores, edgecolor="#333333", linewidth=0.6)

    for b, pct, pob in zip(barras, tab["pct_poblacion"], tab["poblacion"]):
        ax.annotate(f"{pct:.1f}%\n({int(pob):,})".replace(",", "."),
                    xy=(b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=7)

    ax.set_xlabel("Estrato socioeconómico (moda por UPL)", fontsize=9)
    ax.set_ylabel("% de la población de Bogotá (2024)", fontsize=9)
    ax.set_title("Distribución de la población por estrato socioeconómico\n"
                 "Bogotá D.C., proyección DANE 2024 por UPL", fontsize=10)
    ax.set_ylim(0, max(tab["pct_poblacion"]) * 1.2)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    fig.tight_layout()
    out = FIG / "fig11_poblacion_estrato.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


# ---------------------------------------------------------------------------
# Fig. 9 — Acceso promedio por estrato (BLOQUEADA hasta tener acceso por UPL)
# ---------------------------------------------------------------------------
def fig09_acceso_estrato(socio: pd.DataFrame):
    if not ACCESO_CSV.exists():
        print(f"  [Fig.9] PENDIENTE: no existe {ACCESO_CSV.name} "
              "(índice de acceso de otros ejes). Se omite por ahora.")
        return
    acc = pd.read_csv(ACCESO_CSV, dtype={"upl_id": str})
    col_acc = next((c for c in ("idx_acceso", "cob_transporte", "dist_red")
                    if c in acc.columns), None)
    if col_acc is None:
        print("  [Fig.9] PENDIENTE: acceso_upl.csv no trae columna de acceso reconocida.")
        return

    df = socio.merge(acc[["upl_id", col_acc]], on="upl_id", how="inner").dropna(
        subset=["estrato_moda", col_acc])
    prom = df.groupby("estrato_moda")[col_acc].mean().reset_index()

    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    ax.bar(prom["estrato_moda"].astype(int).astype(str), prom[col_acc],
           color=[COLOR_ESTRATO.get(int(e), COLOR_SINDATO) for e in prom["estrato_moda"]],
           edgecolor="#333333", linewidth=0.6)
    ax.set_xlabel("Estrato socioeconómico (moda por UPL)", fontsize=9)
    ax.set_ylabel(f"Acceso promedio ({col_acc})", fontsize=9)
    ax.set_title("Acceso promedio al transporte público por estrato", fontsize=10)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    out = FIG / "fig09_acceso_estrato.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def main():
    upl, socio = cargar()
    print("Generando figuras del eje socioeconómico (e1_)...")
    fig01_localizacion(upl)
    fig11_poblacion_estrato()
    fig09_acceso_estrato(socio)
    print("Listo.")


if __name__ == "__main__":
    main()
