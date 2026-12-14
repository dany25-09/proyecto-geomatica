# Base geoespacial y arquitectura

## Tabla I. Fuentes utilizadas
| Insumo | Procedencia o archivo de referencia | Uso |
|---|---|---|
| Límites UPL | unidadplaneamientolocal.gpkg | Delimitación y clave territorial |
| Población | Proyecciones DANE por UPL, actualización de agosto de 2025 | Corte 2024 |
| Estratificación | Estratificación por manzana, DEC-532 | Moda por UPL |
| Transporte troncal | estaciones_troncal.geojson | Cobertura superficial |
| Estaciones y paraderos | Servicios ArcGIS de TransMilenio, script 05 | Destinos de la red |
| Red caminable | OpenStreetMap, perfil walk | Recorridos peatonales |
| Zonas SITP | Zonas_SITP.geojson | Contexto territorial |

## Tabla II. Esquema relacional propuesto
| Tabla | Clave primaria | Geometría | Unidad de registro |
|---|---|---|---|
| comun.upl | upl_id | MultiPolygon | UPL |
| e1.estrato | est_id | MultiPolygon | Manzana |
| e1.poblacion | upl_id | Sin geometría | Proyección por UPL |
| e2.estaciones_transporte | est_id | Point | Estación o paradero |
| e2.sitp | sitp_id | MultiPolygon | Zona SITP |
| e3.nodos_peatonales | nodo_id | Point | Nodo |
| e3.red_peatonal | arista_id | MultiLineString | Tramo entre nodos |
| e3.ciclorruta | cr_id | MultiLineString | Tramo opcional |
| e4.acceso_upl | upl_id | MultiPolygon | Resultado agregado previsto |

## III-D. Diseño de la base de datos geoespacial

El modelo toma como unidad de análisis la Unidad de Planeamiento Local (UPL). La tabla comun.upl identifica cada territorio mediante upl_id y conserva su geometría multipoligonal. Esta clave permite relacionar fuentes que emplean nombres distintos para un mismo territorio. La comparación de los identificadores de la capa base con los tres archivos de indicadores confirmó la presencia de 33 unidades únicas en cada fuente.

La separación de las manzanas y la población evita repetir la proyección demográfica por cada manzana. Una UPL puede agrupar varias manzanas, mientras que e1.poblacion admite un único registro por UPL para el corte de 2024. Para almacenar varios años se requeriría ampliar su clave primaria. La red peatonal representa cada tramo mediante dos referencias a la tabla de nodos, una para el origen y otra para el destino. La asociación de una estación con un nodo es lógica y el esquema actual no exige su integridad mediante una clave foránea.

Las geometrías emplean el sistema proyectado EPSG:9377. El diseño incluye índices GiST para las consultas espaciales. Para estimar la cobertura troncal a 500 m, la consulta une las áreas de influencia antes de intersectarlas con cada UPL. Así, una superficie cubierta por dos estaciones se contabiliza una sola vez. El cociente entre el área intersectada y el área de la UPL mide la fracción territorial cubierta. Su interpretación debe distinguirse del porcentaje de nodos alcanzables a pie.

## III-F. Arquitectura e implementación tecnológica

El procesamiento se organiza en tres flujos de Python que comparten la delimitación de las UPL. El primero vincula la estratificación de las manzanas con la proyección demográfica. El segundo utiliza GeoPandas y Shapely para calcular áreas de influencia alrededor de las estaciones troncales. El tercero emplea OSMnx y NetworkX para representar la red peatonal y estimar recorridos hasta estaciones y paraderos. Los flujos intercambian capas GeoPackage e indicadores tabulares en CSV.

Antes de integrar los resultados, una rutina comprueba la unicidad y correspondencia de los códigos territoriales. La carga opcional en PostgreSQL con PostGIS permite conservar la capa base y consultar su geometría mediante SQL. Esta separación permite verificar las claves de los archivos sin disponer de un servidor de base de datos.

## Reproducción

Desde la raíz del proyecto, ejecutar `python scripts/01_base_upl.py`. Esta comprobación revisa metadatos, presencia de geometrías y claves. La validación topológica requiere el modo de carga.

Para probar en una base local de desarrollo con PostGIS instalado, ejecutar `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/schema.sql`. Instalar requirements.txt y configurar POSTGIS_DSN con la URL SQLAlchemy de la misma base. Ejecutar `python scripts/01_base_upl.py --cargar`. La transacción actualiza nombre, geometría y área en hectáreas, conservando otros atributos existentes. Ejecutar después `psql -v ON_ERROR_STOP=1 -d geomatica -f sql/consultas_kevin.sql`. Las dos consultas de transporte requieren que el equipo haya cargado estaciones de tipo TM en e2.estaciones_transporte.

El modelo representa el diseño de schema.sql. No acredita que las nueve tablas estén pobladas. La integración final de e4 y la revisión de las distancias quedan pendientes.
