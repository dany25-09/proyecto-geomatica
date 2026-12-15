# Base geoespacial y arquitectura

## Tabla I. Fuentes de información y unidades de análisis

| Insumo | Fuente | Formato | Fecha o corte | Unidad y uso |
|---|---|---|---|---|
| Límites de UPL | SDP, POT Bogotá | GeoPackage | 23 nov. 2022 | 33 UPL para el cruce territorial |
| Localidades | IDECA / Catastro Bogotá | GeoJSON | s. f. | Polígono con mayor área de intersección por UPL |
| Población | DANE, proyecciones por UPL | XLSX | 2024¹ | Habitantes por UPL |
| Estratificación | SDP, Decreto 532 | GeoPackage | s. f. | Manzana para calcular el estrato modal |
| Estaciones troncales | TransMilenio, archivo local | GeoJSON | s. f. | Punto para calcular cobertura a 300, 500 y 800 m |
| Zonas del SITP | TransMilenio | GeoJSON | s. f. | Polígono de contexto zonal |
| Estaciones y paraderos | TransMilenio, servicios ArcGIS | GeoJSON | s. f. | Puntos de destino para el cálculo de rutas |
| Red peatonal | OpenStreetMap vía OSMnx | GraphML² | s. f. | Nodos y tramos para estimar distancias a pie |

Las capas espaciales se procesaron en EPSG:9377 (metros). El XLSX carece de geometría. La fecha de las UPL corresponde a la captura. s. f. indica que no se confirmó la fecha de la versión utilizada. ¹ Actualización de agosto de 2025. ² Formato del grafo procesado.

## Tabla II. Esquema relacional de la base geoespacial en PostGIS

| Tabla | Clave primaria | Claves foráneas | Geometría | Unidad de registro |
|---|---|---|---|---|
| comun.upl | upl_id | — | MultiPolygon | UPL |
| e1.estrato | est_id | upl_id | MultiPolygon | Manzana |
| e1.poblacion | upl_id | upl_id | — | Población por UPL |
| e2.estaciones_transporte | est_id | upl_id | Point | Estación o paradero |
| e2.sitp | sitp_id | upl_id | MultiPolygon | Zona del SITP |
| e3.nodos_peatonales | nodo_id | upl_id | Point | Nodo de la red |
| e3.red_peatonal | arista_id | nodo_origen, nodo_destino | MultiLineString | Tramo entre nodos |
| e3.ciclorruta | cr_id | — | MultiLineString | Tramo opcional |
| e4.acceso_upl | upl_id | upl_id | MultiPolygon | Indicadores por UPL |

Las claves upl_id referencian comun.upl. Los campos nodo_origen y nodo_destino referencian e3.nodos_peatonales. El vínculo de estaciones mediante nodo_id es lógico. Ocho tablas tienen geometría en SRID 9377 e índice GiST. La tabla e4.acceso_upl almacena los indicadores integrados.

### Fuentes y trazabilidad

- [UPL](https://datosabiertos.bogota.gov.co/dataset/unidad-planeamiento-local-bogota-d-c)
- [Localidades](https://serviciosgis.catastrobogota.gov.co/arcgis/rest/services/Mapa_Referencia/mapa_base_3857/MapServer/4)
- [Proyecciones DANE](https://www.dane.gov.co/index.php/estadisticas-por-tema/demografia-y-poblacion/proyecciones-de-poblacion)
- [Estratificación](https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb)
- [Zonas SITP](https://datosabiertos.bogota.gov.co/dataset/zonas-sitp)
- [OpenStreetMap](https://www.openstreetmap.org/copyright)
- E2 emplea estaciones_troncal.geojson. E3 descarga estaciones y paraderos desde los dos servicios identificados en scripts/05_descarga_e3.py.

## III-D. Diseño de la base de datos geoespacial

La Unidad de Planeamiento Local (UPL) se adoptó como unidad de análisis para relacionar las características socioeconómicas de Bogotá con la accesibilidad al transporte público. Cada una de las 33 UPL se identificó mediante la clave upl_id de la tabla comun.upl. El uso de este código permitió cruzar registros de distintas fuentes aun cuando los nombres presentaban diferencias de escritura.

El modelo entidad-relación de la Fig. 4 distribuye nueve tablas en cinco esquemas (Tabla II). El esquema comun contiene los límites territoriales. El esquema e1 separa las manzanas de la proyección de población para evitar que el total de habitantes se repita en cada manzana. En e1.poblacion, upl_id funciona como clave primaria y foránea, lo que permite almacenar una sola proyección por UPL para el corte de 2024.

El esquema e2 distingue los puntos de acceso al transporte de los polígonos de las zonas del SITP. En e3, cada tramo peatonal dispone de dos claves foráneas que identifican sus nodos de origen y destino. La asociación entre estaciones y nodos se representa mediante el campo nodo_id de e2.estaciones_transporte, sin una restricción de integridad referencial. La tabla e4.acceso_upl contiene los indicadores integrados.

Las ocho tablas espaciales se definieron con índices GiST y geometrías Point, MultiLineString o MultiPolygon en EPSG:9377. Para verificar la capa territorial se comprobó la validez de cada geometría con ST_IsValid y se descartó la presencia de geometrías vacías mediante ST_IsEmpty. La superficie conjunta se calculó con ST_Area sobre la unión de los polígonos obtenida con ST_Union, evitando contabilizar dos veces las áreas superpuestas.

## III-F. Arquitectura e implementación tecnológica

La arquitectura de la Fig. 3 organiza el procesamiento en tres flujos de Python que comparten la capa de UPL. El primero empleó pandas y GeoPandas para asociar la población y el estrato predominante a cada unidad. El segundo utilizó GeoPandas y Shapely para calcular la fracción de superficie cubierta alrededor de las estaciones troncales. El tercero empleó OSMnx y NetworkX para estimar las distancias peatonales a estaciones y paraderos.

Las capas se almacenaron en GeoPackage, los indicadores en CSV y el grafo peatonal en GraphML. Los scripts de visualización generaron mapas y gráficos a partir de archivos mediante GeoPandas y Matplotlib.

Docker Compose permitió desplegar PostgreSQL 16.9 con PostGIS 3.5.2 y un volumen persistente. Antes de cargar la capa territorial, el script de Python verificó la correspondencia de las 33 claves entre la capa y los tres CSV. La carga se realizó mediante SQLAlchemy y psycopg2. Desde QGIS se consultaron directamente los registros de comun.upl y sus atributos.

## Reproducción

Desde la raíz del proyecto, ejecutar `python scripts/01_base_upl.py`. Esta comprobación revisa metadatos, presencia de geometrías y claves. La validación topológica requiere el modo de carga.

Para probar en una base local de desarrollo con PostGIS instalado, ejecutar `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/schema.sql`. Instalar requirements.txt y configurar POSTGIS_DSN con la URL SQLAlchemy de la misma base. Ejecutar `python scripts/01_base_upl.py --cargar`. La transacción actualiza nombre, localidad de mayor solape, sector, vocación, geometría y área en hectáreas. Ejecutar después `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/consultas_kevin.sql`. Las dos consultas de transporte requieren que el equipo haya cargado estaciones de tipo TM en e2.estaciones_transporte.

El modelo de nueve tablas corresponde a schema.sql. El respaldo de entrega incluye además e3.estaciones_transporte y e3.acceso_red_upl. En e4.acceso_upl hay 33 UPL, de las cuales 30 tienen índice y tres son rurales sin estimación. Véanse la [restauración](entrega_postgis.md) y la [validación de los pesos](sensibilidad_pesos.md).
