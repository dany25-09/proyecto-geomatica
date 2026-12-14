# proyecto-geomatica

## Eje e3 — accesibilidad peatonal por red (Edwin)

Distancia real caminando, sobre la red de calles, desde cada UPL hasta la estación de TransMilenio más cercana y, por separado, hasta el paradero SITP más cercano. El grafo es la red walk de OpenStreetMap (`ox.graph_from_polygon`, `network_type="walk"`), en EPSG:9377, reducido a la componente conexa más grande. La clave de unión es `upl_id` (`UPL01` … `UPL33`), la misma del CSV de Daniel.

`dist_red` es la mediana caminando a la estación TM. `dist_red_sitp` es la mediana al paradero SITP. `idx_red` (0 a 1) es 0,5 × TM normalizado + 0,5 × SITP normalizado, con min-max invertido: 1 es más cerca.

Sumapaz no entra al grafo ni a la Fig. 7. Cuenca del Tunjuelo (UPL02) y Cerros Orientales (UPL06) sí: se les asignan los nodos que caen dentro.

```bash
pip install -r requirements.txt
python scripts/05_descarga_e3.py
python scripts/06_red_peatonal_e3.py
python scripts/07_accesibilidad_red_e3.py
python scripts/11_figuras_e3.py
python scripts/08_carga_postgis_e3.py
```

El script 08 carga a PostGIS si existe `POSTGIS_DSN`:

```bash
set POSTGIS_DSN=postgresql+psycopg2://usuario:clave@localhost:5432/geomatica
python scripts/08_carga_postgis_e3.py
```

El esquema, los índices y las consultas de ejemplo están en `sql/e3_esquema.sql`. `nodo_id` es INTEGER, como en `sql/schema.sql`.

No se versionan la caché de Overpass ni el grafo (`datos_crudos/e3/` y `datos_procesados/e3_grafo.graphml`). Se regeneran con los scripts 05 y 06. `graph_from_polygon` no completa esta área en los espejos públicos (`overpass-api.de` bloquea la red, OSM Francia responde 403 y Mail.ru responde 504). El script 06 baja la misma red walk por bbox, la recorta al polígono y se queda con la componente conexa más grande.

La estratificación por manzana está en `datos_crudos/manzanaestratificacion.gpkg` (DEC-532). Fuente: [Estratificación manzana, datos.gov.co](https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data).

Produce:

- `csv/e3_acceso_red_upl.csv` — una fila por UPL, con `dist_red`, `dist_red_sitp` e `idx_red`
- `csv/e3_sensibilidad_red.csv` — porcentajes por UPL: 300, 500 y 800 m, red contra línea recta
- `csv/e3_sensibilidad_ciudad.csv` — Tabla V a nivel ciudad, nodos y manzanas
- `csv/e3_resumen.json` — medianas, cobertura a 500 m y UPL mejor y peor servidas a TM
- `figuras/fig02_flujo_metodologico.png`, `figuras/fig07_acceso_red_upl.png`, `figuras/fig12_rutas_peatonales.png`

Notas del eje y lineamientos de la entrega: [docs/NOTAS_GRUPO.md](docs/NOTAS_GRUPO.md) y [docs/Lineamientos Entrega Final Geomatica 2026-II.docx.pdf](docs/Lineamientos%20Entrega%20Final%20Geomatica%202026-II.docx.pdf).
