"""
Proyecto Geomática 2026-II — Eje de buffers (Sebastián, e2)
Paso 3: figuras y Tabla IV. No recalcula coberturas: dibuja lo ya guardado.

Entrada:
  - datos_procesados/upl_9377.gpkg             (33 UPL, EPSG:9377)
  - datos_procesados/estaciones_tm_9377.gpkg   (152 estaciones)
  - datos_procesados/buffers_tm_9377.gpkg      (capa buffer_500)
  - csv/e2_sensibilidad_buffer.csv             (cob_300, cob_500, cob_800)

Salida (carpeta figuras/):
  - figuras/fig05_estaciones_tm.png
  - figuras/fig06_areas_servicio.png
  - figuras/fig08_desigualdad.png
  - figuras/tabla4_cobertura.png

Clases del mapa de desigualdad (Fig. 8), sobre la cobertura a 500 m:
  - Alto:  >= 30 % del área de la UPL
  - Medio: 10 % a menos de 30 %
  - Bajo:  < 10 %
Los cortes son redondos y se leen directo en el mapa. No dependen de
cuartiles, que cambiarían si se agrega o quita una UPL.
"""

from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "datos_procesados"
CSV = ROOT / "csv"
FIG = ROOT / "figuras"
FIG.mkdir(exist_ok=True)

UPL_GPKG = PROC / "upl_9377.gpkg"
ESTACIONES_GPKG = PROC / "estaciones_tm_9377.gpkg"
BUFFERS_GPKG = PROC / "buffers_tm_9377.gpkg"
SENS_CSV = CSV / "e2_sensibilidad_buffer.csv"

DPI = 300
COLOR_ESTACION = "#e31a1c"
COLOR_BUFFER = "#2b8cbe"
COLOR_UPL = "#f4f4f4"
COLOR_BORDE = "#333333"

# Acceso alto en verde, bajo en rojo: el mapa se lee como desigualdad.
CLASES = (
    ("Bajo", 0.00, 0.10, "#d73027"),
    ("Medio", 0.10, 0.30, "#fee08b"),
    ("Alto", 0.30, 1.01, "#1a9850"),
)
FUENTE = "Fuente: TransMilenio S.A., Datos Abiertos Bogotá. SRID: EPSG:9377 (CTM12)."


def _barra_escala(ax, gdf, frac=0.25):
    """Barra de escala en metros. Misma lógica que la Fig. 1."""
    xmin, ymin, xmax, ymax = gdf.total_bounds
    ancho = xmax - xmin
    objetivo = ancho * frac
    pasos = [1000, 2000, 5000, 10000, 20000, 50000]
    largo = min(pasos, key=lambda p: abs(p - objetivo))
    x0 = xmin + ancho * 0.05
    y0 = ymin + (ymax - ymin) * 0.04
    h = (ymax - ymin) * 0.008
    ax.add_patch(plt.Rectangle((x0, y0), largo, h, facecolor="#111111", edgecolor="#111111", zorder=5))
    ax.text(x0 + largo / 2, y0 + h * 2.2, f"{largo / 1000:.0f} km",
            ha="center", va="bottom", fontsize=7, zorder=5)


def _flecha_norte(ax, gdf):
    xmin, ymin, xmax, ymax = gdf.total_bounds
    x = xmax - (xmax - xmin) * 0.06
    y0 = ymin + (ymax - ymin) * 0.06
    dy = (ymax - ymin) * 0.06
    ax.annotate(
        "N", xy=(x, y0 + dy), xytext=(x, y0),
        ha="center", va="center", fontsize=10, fontweight="bold",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.5),
        zorder=5,
    )


def _etiquetas_upl(ax, gdf):
    for _, fila in gdf.iterrows():
        punto = fila.geometry.representative_point()
        ax.annotate(
            str(fila["upl_id"]).replace("UPL", ""),
            xy=(punto.x, punto.y),
            ha="center", va="center", fontsize=5.5, color="#111111", zorder=4,
        )


def _cerrar_mapa(fig, ax, gdf, titulo, salida):
    _barra_escala(ax, gdf)
    _flecha_norte(ax, gdf)
    ax.set_title(titulo, fontsize=10)
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.text(0.01, 0.005, FUENTE, fontsize=6, color="#333333")
    fig.savefig(salida, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {salida}")


def clase_de(cob: float) -> str:
    for nombre, minimo, maximo, _color in CLASES:
        if minimo <= cob < maximo:
            return nombre
    return "Bajo"


def color_de(cob: float) -> str:
    return dict((nombre, color) for nombre, _a, _b, color in CLASES)[clase_de(cob)]


def cargar():
    upl = gpd.read_file(UPL_GPKG, layer="upl")
    estaciones = gpd.read_file(ESTACIONES_GPKG, layer="estaciones")
    buffer_500 = gpd.read_file(BUFFERS_GPKG, layer="buffer_500")
    sensibilidad = pd.read_csv(SENS_CSV, dtype={"upl_id": str})
    upl["upl_id"] = upl["upl_id"].astype(str).str.strip()
    return upl, estaciones, buffer_500, sensibilidad


def fig05_estaciones(upl, estaciones):
    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    upl.plot(ax=ax, color=COLOR_UPL, edgecolor=COLOR_BORDE, linewidth=0.5)
    estaciones.plot(ax=ax, color=COLOR_ESTACION, markersize=8, zorder=3)
    _etiquetas_upl(ax, upl)
    ax.legend(
        handles=[
            Patch(facecolor=COLOR_UPL, edgecolor=COLOR_BORDE, label="UPL"),
            plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=COLOR_ESTACION,
                       markersize=6, label="Estación troncal TransMilenio"),
        ],
        loc="upper left", fontsize=7, framealpha=0.95,
    )
    _cerrar_mapa(
        fig, ax, upl,
        "Estaciones troncales de TransMilenio\nBogotá D.C., por Unidad de Planeamiento Local",
        FIG / "fig05_estaciones_tm.png",
    )


def fig06_areas_servicio(upl, estaciones, buffer_500):
    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    upl.plot(ax=ax, color=COLOR_UPL, edgecolor=COLOR_BORDE, linewidth=0.5)
    buffer_500.plot(ax=ax, color=COLOR_BUFFER, alpha=0.45, edgecolor="#08519c", linewidth=0.3, zorder=2)
    estaciones.plot(ax=ax, color=COLOR_ESTACION, markersize=6, zorder=3)
    _etiquetas_upl(ax, upl)
    ax.legend(
        handles=[
            Patch(facecolor=COLOR_BUFFER, edgecolor="#08519c", alpha=0.45,
                  label="Área de servicio (500 m)"),
            plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=COLOR_ESTACION,
                       markersize=5, label="Estación troncal"),
        ],
        loc="upper left", fontsize=7, framealpha=0.95,
    )
    _cerrar_mapa(
        fig, ax, upl,
        "Áreas de servicio de 500 m a estaciones de TransMilenio\nBogotá D.C.",
        FIG / "fig06_areas_servicio.png",
    )


def fig08_desigualdad(upl, sensibilidad):
    g = upl.merge(
        sensibilidad[["upl_id", "cob_500"]],
        on="upl_id",
        how="left",
    )
    g["_color"] = g["cob_500"].apply(color_de)

    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    g.plot(ax=ax, color=g["_color"], edgecolor=COLOR_BORDE, linewidth=0.5)
    _etiquetas_upl(ax, g)

    handles = []
    for nombre, minimo, maximo, color in CLASES:
        if nombre == "Bajo":
            etiqueta = "Bajo (< 10 % del área)"
        elif nombre == "Medio":
            etiqueta = "Medio (10 % a < 30 %)"
        else:
            etiqueta = "Alto (≥ 30 % del área)"
        handles.append(Patch(facecolor=color, edgecolor=COLOR_BORDE, label=etiqueta))
    ax.legend(handles=handles, loc="upper left", fontsize=7,
              title="Cobertura a 500 m", title_fontsize=7, framealpha=0.95)
    _cerrar_mapa(
        fig, ax, g,
        "Desigualdad territorial en el acceso a TransMilenio\n"
        "cobertura del área de cada UPL a 500 m de una estación",
        FIG / "fig08_desigualdad.png",
    )


def tabla_iv(sensibilidad):
    tabla = sensibilidad.sort_values("cob_500", ascending=False).reset_index(drop=True)
    celdas = []
    for _, fila in tabla.iterrows():
        celdas.append([
            fila["upl_id"],
            fila["nombre"],
            str(int(fila["n_estaciones"])),
            f"{100 * fila['cob_300']:.1f}",
            f"{100 * fila['cob_500']:.1f}",
            f"{100 * fila['cob_800']:.1f}",
        ])
    columnas = ["UPL", "Nombre", "Estaciones", "300 m (%)", "500 m (%)", "800 m (%)"]

    fig, ax = plt.subplots(figsize=(8.4, 11.8))
    ax.axis("off")
    ax.set_title(
        "Tabla IV. Cobertura de las áreas de servicio de TransMilenio por UPL",
        fontsize=11, loc="left", pad=12,
    )
    grafica = ax.table(
        cellText=celdas,
        colLabels=columnas,
        loc="upper center",
        cellLoc="center",
        colWidths=[0.12, 0.30, 0.14, 0.14, 0.15, 0.15],
    )
    grafica.auto_set_font_size(False)
    grafica.set_fontsize(7)
    grafica.scale(1, 1.18)
    for (fila, col), celda in grafica.get_celld().items():
        if fila == 0:
            celda.set_facecolor("#333333")
            celda.set_text_props(color="white", fontweight="bold")
        elif col == 4:
            celda.set_facecolor("#eef6fb")
        celda.set_edgecolor("#cccccc")

    fig.text(
        0.02, 0.02,
        "Cobertura = porcentaje del área de la UPL dentro del buffer. "
        "La columna 500 m es el valor oficial (cob_transporte). "
        "Estaciones = estaciones cuyo punto cae dentro de la UPL. "
        + FUENTE,
        fontsize=6, color="#333333", wrap=True,
    )
    salida = FIG / "tabla4_cobertura.png"
    fig.savefig(salida, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {salida}")


def main():
    print("Leyendo capas y cobertura...")
    upl, estaciones, buffer_500, sensibilidad = cargar()
    fig05_estaciones(upl, estaciones)
    fig06_areas_servicio(upl, estaciones, buffer_500)
    fig08_desigualdad(upl, sensibilidad)
    tabla_iv(sensibilidad)
    print("Listo.")


if __name__ == "__main__":
    main()
