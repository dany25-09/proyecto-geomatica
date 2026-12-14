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

Las claves upl_id referencian comun.upl. Los campos nodo_origen y nodo_destino referencian e3.nodos_peatonales. El vínculo de estaciones mediante nodo_id es lógico. Ocho tablas tienen geometría en SRID 9377 e índice GiST. La tabla e4.acceso_upl se reservó para la integración final.

### Fuentes y trazabilidad

- [UPL](https://datosabiertos.bogota.gov.co/dataset/unidad-planeamiento-local-bogota-d-c)
- [Localidades](https://serviciosgis.catastrobogota.gov.co/arcgis/rest/services/Mapa_Referencia/mapa_base_3857/MapServer/4)
- [Proyecciones DANE](https://www.dane.gov.co/index.php/estadisticas-por-tema/demografia-y-poblacion/proyecciones-de-poblacion)
- [Estratificación](https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb)
- [Zonas SITP](https://datosabiertos.bogota.gov.co/dataset/zonas-sitp)
- [OpenStreetMap](https://www.openstreetmap.org/copyright)
- E2 emplea estaciones_troncal.geojson. E3 descarga estaciones y paraderos desde los dos servicios identificados en scripts/05_descarga_e3.py.

## III-D. Diseño de la base de datos geoespacial

El modelo toma como unidad de análisis la Unidad de Planeamiento Local (UPL). La tabla comun.upl identifica cada territorio mediante upl_id y conserva su geometría multipoligonal. Esta clave permite relacionar fuentes que emplean nombres distintos para un mismo territorio. La comparación de los identificadores de la capa base con los tres archivos de indicadores confirmó la presencia de 33 unidades únicas en cada fuente.

La separación de las manzanas y la población evita repetir la proyección demográfica por cada manzana. Una UPL puede agrupar varias manzanas, mientras que e1.poblacion admite un único registro por UPL para el corte de 2024. Para almacenar varios años se requeriría ampliar su clave primaria. La red peatonal representa cada tramo mediante dos referencias a la tabla de nodos, una para el origen y otra para el destino. La asociación de una estación con un nodo es lógica y el esquema actual no exige su integridad mediante una clave foránea.

Las geometrías emplean el sistema proyectado EPSG:9377. El diseño incluye índices GiST para las consultas espaciales. Para estimar la cobertura troncal a 500 m, la consulta une las áreas de influencia antes de intersectarlas con cada UPL. Así, una superficie cubierta por dos estaciones se contabiliza una sola vez. El cociente entre el área intersectada y el área de la UPL mide la fracción territorial cubierta. Su interpretación debe distinguirse del porcentaje de nodos alcanzables a pie.

## III-F. Arquitectura e implementación tecnológica

El procesamiento se organiza en tres flujos de Python que comparten la delimitación de las UPL. El primero vincula la estratificación de las manzanas con la proyección demográfica. El segundo utiliza GeoPandas y Shapely para calcular áreas de influencia alrededor de las estaciones troncales. El tercero emplea OSMnx y NetworkX para representar la red peatonal y estimar recorridos hasta estaciones y paraderos. Los flujos intercambian capas GeoPackage e indicadores tabulares en CSV.

Antes de integrar los resultados, una rutina comprueba la unicidad y correspondencia de los códigos territoriales. La carga opcional en PostgreSQL con PostGIS permite conservar la capa base y consultar su geometría mediante SQL. Esta separación permite verificar las claves de los archivos sin disponer de un servidor de base de datos.

## Reproducción

Desde la raíz del proyecto, ejecutar `python scripts/01_base_upl.py`. Esta comprobación revisa metadatos, presencia de geometrías y claves. La validación topológica requiere el modo de carga.

Para probar en una base local de desarrollo con PostGIS instalado, ejecutar `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/schema.sql`. Instalar requirements.txt y configurar POSTGIS_DSN con la URL SQLAlchemy de la misma base. Ejecutar `python scripts/01_base_upl.py --cargar`. La transacción actualiza nombre, localidad de mayor solape, sector, vocación, geometría y área en hectáreas. Ejecutar después `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/consultas_kevin.sql`. Las dos consultas de transporte requieren que el equipo haya cargado estaciones de tipo TM en e2.estaciones_transporte.

El modelo representa el diseño de schema.sql. No acredita que las nueve tablas estén pobladas. La integración final de e4 y la revisión de las distancias quedan pendientes.
