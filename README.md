# proyecto-geomatica

## Eje e3 — accesibilidad peatonal por red (Edwin)

Distancia real caminando, sobre la red de calles, desde cada UPL hasta la estación de TransMilenio más cercana y, por separado, hasta el paradero SITP más cercano. El grafo es la red walk de OpenStreetMap (`ox.graph_from_polygon`, `network_type="walk"`), en EPSG:9377, reducido a la componente conexa más grande. La clave de unión es `upl_id` (`UPL01` … `UPL33`), la misma del CSV de Daniel.

En cada nodo se toma la menor distancia caminando entre TransMilenio (TM) y SITP. La mediana de esos mínimos por UPL es `dist_red`. Las medianas independientes se conservan en `dist_red_tm` y `dist_red_sitp`. El factor de rodeo compara la distancia mínima por red con la mínima en línea recta (más de 100 m).

Para las 30 UPL con datos, `idx_red = (máximo - dist_red) / (máximo - mínimo)`, con extremos de `dist_red` y tres decimales. El valor 1 indica mayor proximidad. El CSV conserva las 33 filas. Sumapaz (UPL01), Cuenca del Tunjuelo (UPL02) y Cerros Orientales (UPL06) quedan sin métricas y fuera de los porcentajes de ciudad.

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
set POSTGIS_DSN=postgresql+psycopg2://usuario:clave@127.0.0.1:15432/geomatica
python scripts/08_carga_postgis_e3.py
```

El esquema, los índices y las consultas de ejemplo están en `sql/e3_esquema.sql`. `nodo_id` es INTEGER, como en `sql/schema.sql`.

No se versionan la caché de Overpass ni el grafo (`datos_crudos/e3/` y `datos_procesados/e3_grafo.graphml`). Se regeneran con los scripts 05 y 06. `graph_from_polygon` no completa esta área en los espejos públicos (`overpass-api.de` bloquea la red, OSM Francia responde 403 y Mail.ru responde 504). El script 06 baja la misma red walk por bbox, la recorta al polígono y se queda con la componente conexa más grande.

La estratificación por manzana está en `datos_crudos/manzanaestratificacion.gpkg` (DEC-532). Fuente: [Estratificación manzana, datos.gov.co](https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data).

Produce:

- `csv/e3_acceso_red_upl.csv` — una fila por UPL, con `dist_red`, `dist_red_sitp` e `idx_red`
- `csv/e3_sensibilidad_red.csv` — porcentajes por UPL: 300, 500 y 800 m, red contra línea recta
- `csv/e3_sensibilidad_ciudad.csv` — Tabla V a nivel ciudad, nodos y manzanas
- `csv/e3_resumen.json` — medianas, cobertura a 500 m y UPL mejor y peor servidas por proximidad al transporte
- `figuras/fig02_flujo_metodologico.png`, `figuras/fig07_acceso_red_upl.png`, `figuras/fig12_rutas_peatonales.png`

Notas del eje y lineamientos de la entrega: [docs/NOTAS_GRUPO.md](docs/NOTAS_GRUPO.md) y [docs/Lineamientos Entrega Final Geomatica 2026-II.docx.pdf](docs/Lineamientos%20Entrega%20Final%20Geomatica%202026-II.docx.pdf).

## E4 — Integración y carga local

Con los CSV versionados, basta con ejecutar el script 12. Si cambiaron las fuentes E1, E2 o E3, regenerar antes el archivo integrado con `python scripts/11_integracion_acceso.py`. El índice es `0.60 * cob_transporte + 0.40 * idx_red` redondeado a cuatro decimales. La cobertura mide la fracción de área dentro del buffer de estaciones troncales.

Desde la raíz, con el entorno Python del proyecto y Docker Compose configurado con el archivo local `.env`, ejecutar en orden:

```bash
python scripts/12_carga_e4.py
docker compose up -d --wait postgis
python scripts/12_carga_e4.py --cargar
```

La primera orden solo valida. La carga necesita las 33 geometrías ya cargadas con `scripts/01_base_upl.py --cargar` en `comun.upl`. Usa psql dentro del contenedor. Se actualiza por `upl_id`, se conserva `m_cicloruta` y se copia la geometría en EPSG:9377. En `e4.acceso_upl`, `dist_peatonal_m` corresponde a `dist_red`. Se esperan 33 filas, 30 índices y tres índices nulos. En QGIS, actualizar la conexión local y añadir la capa del esquema e4.

El script 12 comprueba los agregados publicados. La regeneración de las distancias por nodo requiere el grafo y las fuentes de los scripts 05 a 07. Una descarga nueva de OpenStreetMap puede cambiar los resultados.
