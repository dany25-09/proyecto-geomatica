# Notas del eje e3 para el grupo

Edwin. Accesibilidad peatonal por red a TransMilenio y a los paraderos SITP, por UPL, en EPSG:9377.

## Clave y columnas

La unión con el resto del proyecto es `upl_id` (`UPL01` … `UPL33`), la misma de `csv/e1_socioeconomico.csv`.

- `dist_red` es la mediana, por UPL, de la distancia **caminando** a la estación **troncal de TM** más cercana. No es el mínimo entre TM y SITP.
- `dist_red_sitp` es la mediana caminando al paradero SITP más cercano.
- `dist_recta_tm` y `dist_recta_sitp` son las mismas medianas en línea recta.
- `factor_rodeo` es la mediana de (distancia de red / línea recta) hacia TM. Solo entra si la recta supera 100 m.
- `idx_red` = 0,5 × TM normalizado + 0,5 × SITP normalizado. El min-max está invertido: 1 es la UPL más cerca y 0 la más lejos. Se calcula sobre las UPL que tienen las dos distancias.

## UPL rurales

Sumapaz no entra al grafo: en el CSV queda con métricas vacías y en la Fig. 7 no se dibuja, para que no achique el mapa.

Cuenca del Tunjuelo (UPL02) y Cerros Orientales (UPL06) sí entran. Sus valores son la mediana de los nodos de la red que caen dentro.

## Cómo se arma la red

`scripts/06_red_peatonal_e3.py` arma la red walk de OSMnx sobre la unión de las UPL menos Sumapaz y se queda con la componente conexa más grande. Así los nodos que se guardan tienen ruta.

`ox.graph_from_polygon` no termina en esta red: `overpass-api.de` está bloqueado, `overpass.openstreetmap.fr` responde 403 a la consulta poligonal de OSMnx y `maps.mail.ru` responde 504 en las piezas grandes (y OSMnx reintenta sin salir). El script baja el mismo filtro walk en XML por bbox, recorta con `truncate_graph_polygon` y aplica la componente mayor.

No se versionan `datos_crudos/e3/` ni `datos_procesados/e3_grafo.graphml`. Se regeneran con los scripts 05 y 06.

## Manzanas

La capa es `datos_crudos/manzanaestratificacion.gpkg` (DEC-532, la que ya usa Daniel). El porcentaje de la Tabla V usa manzanas de estrato 1 a 6, sin Sumapaz. La distancia de red es la del nodo enganchado (hasta 400 m). La recta sale del punto de la manzana.

Fuente: https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data

## PostGIS

`sql/e3_esquema.sql` no toca `sql/schema.sql`. `nodo_id` queda en INTEGER, como lo definió Kevin. El osmid de OSM no cabe en ese tipo: al cargar, el script 08 numera 1..n.

La cadena de conexión es `postgresql+psycopg2://usuario:clave@localhost:5432/geomatica` en la variable `POSTGIS_DSN`.

La tabla `e3.estaciones_transporte` tiene la columna `en_red`. `e3.acceso_red_upl.nombre` se llena con el nombre de la UPL.

## Orden

```bash
pip install -r requirements.txt
python scripts/05_descarga_e3.py
python scripts/06_red_peatonal_e3.py
python scripts/07_accesibilidad_red_e3.py
python scripts/11_figuras_e3.py
python scripts/08_carga_postgis_e3.py
```

Salidas de ciudad para la Tabla V: `csv/e3_sensibilidad_ciudad.csv` (300, 500 y 800 m, red y recta, nodos y manzanas). El detalle por UPL sigue en `csv/e3_sensibilidad_red.csv`.
