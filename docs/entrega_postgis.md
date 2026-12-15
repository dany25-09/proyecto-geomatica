# Accesibilidad al transporte público en Bogotá

## Abrir la entrega del 15 de diciembre de 2026

El equipo distribuye `Geomatica_Equipo.zip` por separado. Contiene la copia de PostgreSQL, el código de restauración, la suma de verificación y el proyecto QGIS. Para consultar el resultado archivado se necesita Docker Desktop, Python 3.12 y QGIS.

1. Desde la raíz del repositorio, configure la variable `POSTGRES_PASSWORD` en el archivo local `.env` para la primera inicialización. Si ya existe un volumen, use la clave con que se creó. Mantenga el archivo fuera de Git.
2. Ejecute `docker compose up -d --wait postgis`. El servicio expone PostgreSQL en `127.0.0.1`, puerto `15432`.
3. Extraiga el ZIP completo. Desde esa carpeta ejecute `python restaurar.py`. El script comprueba el SHA-256, crea la base `geomatica_entrega` y verifica los resultados. Se detiene si la base ya existe.
4. Abra `Accesibilidad_Bogota.qgz` del paquete o `qgis/accesibilidad_bogota.qgz` del repositorio. Ingrese con el usuario `geomatica` y la clave local. Evite guardar la contraseña en el archivo compartido.

Los scripts de procesamiento pueden usar la base de trabajo `geomatica`. El mapa de entrega consulta `geomatica_entrega`, con las capas `e3.estaciones_transporte`, `e3.red_peatonal` y `e4.acceso_upl`.

## Alcance y comparación con la V5

La red regenerada conserva 154.470 nodos totales, de los cuales 150.302 corresponden al cálculo urbano. Tiene 228.655 aristas que suman 12.908,59 km. Los 148 puntos TM y 7.596 de 7.598 paraderos SITP cumplen el umbral de enganche de 400 m. Br. La Fiscala y Cementerio Parque Serafín permanecen en la capa, fuera del umbral.

El índice combina 60 % de cobertura y 40 % de accesibilidad peatonal. Se calcularon 30 índices para las 33 UPL. UPL01, UPL02 y UPL06 se representan sin índice. La media pasó de 0,4951 a 0,4955. Cambiaron 18 índices, con una diferencia absoluta máxima de 0,0024.

La V5 reportaba 259.209 aristas. Esta ejecución tiene 30.554 menos. La causa sigue pendiente de contraste con el grafo original. Una nueva consulta de OpenStreetMap puede producir otra red. Para comparar las cifras del artículo use el respaldo y los CSV de la misma ejecución. La validación geométrica y los contrastes estadísticos no establecen equivalencia topológica entre versiones.

## Verificación

Ejecute `python scripts/12_carga_e4.py` para validar los CSV y `python scripts/13_contrastes.py` para reproducir los contrastes. Las figuras 7 y 12 se generan con `python scripts/11_figuras_e3.py` y requieren el GraphML de la misma corrida en `datos_procesados/e3_grafo.graphml`. Para las figuras 9 y 10 use `python scripts/10_figuras_e1.py --solo-acceso`. El GraphML se conserva fuera de Git y del paquete de restauración.

| Archivo | SHA-256 |
|---|---|
| candidata.backup | `35f151680d4fc75f0a4b171e186766a798b56ba4fcef420bdeb7626437db611c` |
| e3_grafo.graphml | `70cfc1e69801a50f799423a77e426c722610fc4252e5a25ee7585debd3bf6dc4` |
