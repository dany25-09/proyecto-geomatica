# Proyecto Geomática 2026-II — Plan y Prompt Maestro

**Tema:** Análisis de la desigualdad en el acceso al transporte público (TransMilenio troncal + SITP) en Bogotá D.C.
**Alcance:** el eje central es el **transporte público masivo y zonal**. La infraestructura ciclista se menciona como complemento de movilidad sostenible, con un peso **menor** en el análisis (no es un estudio de *bikeability* ni de movilidad en bicicleta).
**Formato de entrega:** Artículo científico IEEE Transactions and Journals (2022), doble columna, español.
**Plazo:** 2 días (artículo + presentación). Alcance deliberadamente acotado al mínimo que cumple los lineamientos.
**Herramientas:** Python para todo (análisis **y** figuras). PostGIS como base de datos geoespacial. QGIS NO se usa.

---

## 0. Cómo usar este documento

Este archivo tiene cinco partes:

1. **Prompt maestro** reutilizable (para pedir ayuda a una IA sección por sección).
2. **Pregunta de investigación, objetivos e hipótesis.**
3. **Estructura del paper IEEE** con conteo de palabras exacto por sección y qué va en cada una.
4. **Plan técnico** (datos, base de datos PostGIS, flujo de análisis en Python, figuras).
5. **Reparto de tareas** (4 integrantes) y **cronograma de 2 días**.

> **Regla de oro del profesor:** el producto NO es un informe de actividades, es un artículo que demuestre cómo la geomática resuelve un problema real. Se privilegia calidad, reproducibilidad e integración tecnológica sobre volumen.

---

## 1. Prompt maestro (reutilizable)

Copia y pega esto cuando pidas ayuda para redactar una sección concreta. Rellena lo que está entre `{ }`.

```
Actúa como un investigador en ingeniería geomática y redactor de artículos científicos IEEE.

CONTEXTO DEL PROYECTO
- Artículo científico IEEE (plantilla Transactions and Journals 2022), doble columna, en español.
- Tema: desigualdad en el acceso al transporte público (TransMilenio troncal + SITP) en Bogotá,
  cruzada con estrato socioeconómico y población. La infraestructura ciclista (ciclorrutas) se
  menciona solo como complemento de movilidad sostenible, con un peso menor; NO es un estudio de
  bikeability ni de movilidad en bicicleta.
- Pregunta: ¿Todas las personas de Bogotá tienen las mismas posibilidades de acceder al transporte
  público según su ubicación y contexto socioeconómico?
- Caso de referencia: "Mapping Equality in Access: The Case of Bogotá's Sustainable Transportation
  Initiatives" (2015), que analiza equidad de acceso a TransMilenio, SITP y ciclorruta entre grupos
  socioeconómicos. Nuestro trabajo retoma de él el eje de transporte público; el componente ciclista
  se trata de forma marginal.
- ÉNFASIS: el transporte público masivo y zonal es el objeto central. Las ciclorrutas se nombran de
  pasada como parte del ecosistema de movilidad sostenible, sin desarrollar bikeability ni análisis
  de red ciclista.
- Unidad de análisis: UPL (Unidad de Planeamiento Local), definida por el POT (Decreto 555 de 2021);
  reemplaza a la antigua UPZ, que dejó de ser la unidad vigente de planeación. Bogotá se divide hoy
  en 33 UPL. Población proveniente de proyecciones DANE-SDP (base CNPV 2018), originalmente por UPZ/
  localidad, reconciliada a UPL (ver nota de limitación). Estrato socioeconómico de Datos Abiertos
  Bogotá (capa de manzanas, moda por UPL).
- Implementación 100% en Python (GeoPandas, Shapely, NetworkX/OSMnx, pandas, matplotlib/contextily,
  folium) con base de datos PostGIS (consultas SQL espaciales). QGIS no se usa.
- Métodos: (a) accesibilidad por áreas de servicio / buffers (p. ej. 500 m) a estaciones de
  transporte público; (b) accesibilidad por red vial (distancia de red con NetworkX/OSMnx); (c)
  cruce con estrato y población para construir un índice de acceso e indicadores de (in)equidad. La
  cobertura de ciclorrutas se incluye solo como variable complementaria de bajo peso.

LINEAMIENTOS DE FORMATO (obligatorios)
- Extensión total 4.000–7.000 palabras (meta 5.500).
- Citas estilo numérico IEEE entre corchetes [n]; 25–50 referencias distintas (meta 35),
  ≥60% artículos científicos, ≥60% de 2010–2026, ≥40% de los artículos en revistas Q1/Q2.
- Debe declararse el uso de IA (herramienta, aporte y verificación del grupo).

TAREA
Redacta la sección "{nombre de la sección}" respetando su rango de palabras
({mín}–{máx}, ideal {ideal}). Escribe en español técnico, claro y en voz activa, sin relleno.
Inserta marcadores [CITA: tema] donde haga falta una referencia y [FIG n]/[TABLA n] donde
corresponda una figura o tabla. No inventes referencias ni datos: usa marcadores para que el
grupo los complete con fuentes verificables.

ENTRADA DEL GRUPO (resultados reales obtenidos)
{pega aquí los números/indicadores/mapas que ya calculaste en Python para esta sección}
```

---

## 2. Título, pregunta, objetivos e hipótesis

**Título sugerido (elige uno):**
1. *Desigualdad territorial en el acceso al transporte público en Bogotá: un análisis geoespacial por estrato socioeconómico* **(recomendado)**
2. *Análisis geoespacial de la accesibilidad al transporte público (TransMilenio y SITP) y su relación con el estrato socioeconómico en Bogotá D.C.*
3. *Equidad en el acceso al transporte público en Bogotá: accesibilidad espacial y contexto socioeconómico por Unidad de Planeamiento Local*

> Los tres evitan cualquier término ciclista en el título y sitúan el transporte público y la equidad socioeconómica como foco. El (1) es el más corto y legible para la plantilla IEEE.

**Index Terms (palabras clave, 4–6, orden alfabético):**
*accesibilidad espacial, análisis geoespacial, equidad en el transporte, estrato socioeconómico, PostGIS, transporte público.*

**Problema:** ¿Todas las personas de Bogotá tienen las mismas posibilidades de acceder al transporte público?

**Pregunta de investigación:** ¿Cómo varía la accesibilidad espacial al transporte público (TransMilenio troncal y SITP) entre las UPL de Bogotá, y existe una relación entre esa accesibilidad y el estrato socioeconómico de la población?

**Objetivo general:** Analizar la desigualdad territorial en el acceso al transporte público en Bogotá mediante análisis espacial de accesibilidad, relacionándolo con estrato socioeconómico y población.

**Objetivos específicos:**
1. Construir una base de datos geoespacial (PostGIS) con transporte público, red vial, estrato y población por UPL (la capa de ciclorrutas se incluye solo como referencia complementaria).
2. Calcular la accesibilidad por áreas de servicio (buffers) y por red vial a las estaciones de transporte público.
3. Construir un índice de acceso al transporte público por UPL y cruzarlo con estrato y población.
4. Identificar y mapear las zonas con mayor y menor acceso (mapa de desigualdad territorial).

**Hipótesis:** las UPL de estratos bajos o periféricas presentan menor accesibilidad al transporte público que las centrales/de estratos medios-altos (o la relación es más compleja: amplia cobertura de SITP pero acceso desigual a troncales de TransMilenio) — se confirma/rechaza con los datos.

> **Nota de alcance:** las ciclorrutas se mencionan como parte del ecosistema de movilidad sostenible y pueden aparecer en un mapa de contexto, pero NO son objeto de análisis de *bikeability*. Su único uso cuantitativo es, opcionalmente, una variable de bajo peso en el índice; puede omitirse sin afectar la tesis del trabajo.

---

## 3. Estructura del paper IEEE (con conteo de palabras)

> Conteo oficial: desde el Resumen hasta las Conclusiones. NO cuentan título, autores, palabras clave, referencias, contenido de tablas, pies de figura ni anexos.

Cada sección tiene **un único dueño** (sin co-redacción). En Resultados y Métodos, cada dueño escribe la parte de **su propio eje** y no espera a nadie.

| Sección | Mín | **Ideal** | Máx | Responsable (único) |
|---|---|---|---|---|
| Resumen (Abstract) + 4–6 Index Terms | 150 | **200** | 250 | Daniel |
| I. Introducción | 500 | **650** | 800 | Daniel |
| II. Marco conceptual y estado del arte | 600 | **800** | 1000 | Kevin |
| III. Materiales y métodos | 1000 | **1350** | 1700 | Edwin (A,B,C,E) · Kevin (D,F) · Sebastián (G) |
| IV. Resultados | 900 | **1250** | 1600 | Sebastián (buffers) · Edwin (red) · Daniel (socioecon.) — cada uno su parte |
| V. Discusión | 650 | **950** | 1300 | Sebastián |
| VI. Conclusiones | 200 | **300** | 350 | Daniel |
| **Total** | 4000 | **5500** | 7000 | — |

### Qué va en cada sección

**Resumen (150–250, 1 párrafo):** contexto, objetivo, metodología, **resultados cuantitativos principales** y conclusión. Sin citas ni ecuaciones. Luego 4–6 *Index Terms* en orden alfabético, centradas en transporte público y accesibilidad (p. ej.: *accesibilidad espacial, análisis geoespacial, equidad en el transporte, estrato socioeconómico, PostGIS, transporte público*). No incluir términos ciclistas (bikeability, ciclorruta) en las palabras clave: desvían el foco del trabajo.

**I. Introducción (500–800):** contexto de la movilidad y la inequidad en Bogotá, por qué importa desde la ingeniería, pregunta de investigación, objetivos y contribución. Explicar **por qué la geomática es pertinente**. (8–15 menciones bibliográficas.)

**II. Marco conceptual y estado del arte (600–1000):** fundamentos de accesibilidad espacial al **transporte público**, áreas de servicio, análisis de redes y equidad en el transporte; revisión **crítica** de trabajos previos (incluido el caso de referencia 2015) comparando metodologías y señalando vacíos. No es un glosario. (12–25 menciones.)

**III. Materiales y métodos (1000–1700)** — subsecciones con rango sugerido:
- **A. Área de estudio y contextualización geográfica** (100–150): Bogotá, UPL (33 unidades, POT Decreto 555 de 2021; sustituyen a las UPZ), SRID.
- **B. Fuentes de información y caracterización de datos** (150–250): tabla de datasets, formato, fecha, SRID, resolución.
- **C. Diseño metodológico y flujo de procesamiento** (200–350): diagrama de flujo (adquisición → limpieza → carga en PostGIS → análisis → índice → mapas).
- **D. Diseño de la base de datos geoespacial** (200–350): modelo E-R, esquema relacional, SRID/EPSG, tipos de geometría, consultas SQL/PostGIS.
- **E. Modelamiento y análisis espacial** (150–250): buffers/áreas de servicio, **grafo de la red peatonal y accesibilidad real caminando** (NetworkX/OSMnx), índice multicriterio.
- **F. Arquitectura e implementación tecnológica** (100–200): diagrama Python + PostGIS + librerías.
- **G. Métodos de validación y evaluación** (100–150): correlación acceso–estrato, análisis de sensibilidad del radio de buffer, limitaciones.

**IV. Resultados (900–1600):** indicadores, mapas y estadísticas reales. Cada evidencia explicada con unidades y relación con los objetivos. (0–5 menciones.)

**V. Discusión (650–1300):** interpretación crítica, contraste con la literatura (coincidencias/diferencias con el caso 2015), ventajas del método, limitaciones de datos/algoritmos, incertidumbre, escalabilidad, aporte desde la ingeniería. (10–20 menciones.)

**VI. Conclusiones (200–350, obligatoria):** responder objetivos, sintetizar hallazgos y contribución, trabajo futuro. No repetir el resumen ni introducir resultados nuevos. (0–2 menciones.)

### Figuras y tablas (meta: 12 figuras, 6 tablas)

Cada integrante genera sus figuras **solo con los datos de su propio eje** (sin esperar scripts ajenos). La única excepción es la Fig. 10, que cruza acceso y estrato: la hace Daniel en el cierre, cuando ya tiene el CSV integrado por `upl_id`.

| Figura | Contenido | Genera (eje) |
|---|---|---|
| Fig. 1 | Mapa de localización (Bogotá + UPL) | Daniel (socioecon.) |
| Fig. 2 | Diagrama metodológico (flujo de procesamiento) | Edwin (red) |
| Fig. 3 | Diagrama de arquitectura (Python + PostGIS) | Kevin (BD) |
| Fig. 4 | Modelo E-R / esquema de la base de datos | Kevin (BD) |
| Fig. 5 | Mapa de estaciones TM/SITP (ciclorrutas solo como capa de contexto) | Sebastián (buffers) |
| Fig. 6 | Mapa de áreas de servicio (buffers 500 m) | Sebastián (buffers) |
| Fig. 7 | Mapa coroplético: índice de acceso por UPL (datos de red) | Edwin (red) |
| Fig. 8 | **Mapa de desigualdad territorial** (acceso alto/bajo) | Sebastián (buffers) |
| Fig. 9 | Gráfica: acceso promedio por estrato | Daniel (socioecon.) |
| Fig. 10 | Dispersión acceso vs. estrato (correlación por UPL) | Daniel (cierre, CSV integrado) |
| Fig. 11 | Barras: % población por estrato | Daniel (socioecon.) |
| Fig. 12 | Accesibilidad peatonal: red por donde camina la gente + rutas a estaciones | Edwin (red) |

| Tabla | Contenido |
|---|---|
| I | Fuentes de datos (dataset, fuente, formato, SRID, fecha) |
| II | Esquema de tablas de la base de datos PostGIS |
| III | Estadísticas descriptivas por estrato (población, UPL) |
| IV | Indicadores de acceso por UPL (resumen) |
| V | Correlación acceso–estrato / resultados de validación |
| VI | Comparación con el caso de referencia 2015 |

---

## 4. Plan técnico

### 4.1 Fuentes de datos (todas abiertas y verificables)

Orden por relevancia: primero el transporte público (eje central), luego socioeconómico y red, y al final las capas complementarias/opcionales.

| Dato | Fuente | URL | Uso |
|---|---|---|---|
| Estaciones troncales TransMilenio | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/estaciones-troncales-de-transmilenio1 | **Central** — nodos de acceso TM |
| Zonas SITP | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/en/dataset/zonas-sitp | **Central** — cobertura SITP |
| Estratificación por manzana (capa espacial) | datos.gov.co (SDP, vía IDECA) | https://www.datos.gov.co/dataset/Estratificaci-n-Manzana-Bogot-D-C-/jq9g-vpwb/about_data | **Variable socioeconómica** — GPKG, 44.260 manzanas (MultiPolygon), campos `CODIGO_MANZANA` y `ESTRATO` (0–6), normativa DEC-532 (vigente 2025). Archivo: `datos_crudos/manzanaestratificacion.gpkg`. Nota: el CRS viene mal declarado; asignar el de origen antes de reproyectar a 9377. El estrato por UPL se obtiene por join espacial manzana→UPL (moda). |
| Calzada / red vial | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/calzada-bogota-d-c | Red para accesibilidad por red |
| Ciclorruta | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/cicloruta-bogota-d-c | **Complementaria** — capa de contexto; variable de bajo peso opcional |
| Red biciusuarios | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/red-biciusuarios-bogota-d-c | Opcional — solo si se amplía el contexto ciclista |
| Andén | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/anden-bogota-d-c | Caminabilidad (opcional) |
| Puente | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/dataset/puente-bogota-d-c | Conectividad (opcional) |

**Geometría de la unidad de análisis (UPL):**

| Dato | Fuente | URL | Uso |
|---|---|---|---|
| Unidad de Planeamiento Local (UPL) — POT Bogotá D.C. | Datos Abiertos Bogotá (IDECA/SDP) | https://datosabiertos.bogota.gov.co/dataset/unidad-planeamiento-local-bogota-d-c | **Capa base** — 33 UPL, GeoPackage, SRID EPSG:4686, campos `CODIGO_UPL` (p. ej. `UPL25`), `NOMBRE`, `SECTOR`, `AREA_HA`, `VOCACION`; normativa Decreto 555 de 2021. Archivo: `datos_crudos/unidadplaneamientolocal.gpkg`. Es la unidad vigente de planeación; reemplaza a la UPZ. |

**Datos de población (DANE, proyecciones por UPL — fuente definitiva adoptada):**

| Dato | Fuente | Archivo / URL |
|---|---|---|
| **Proyecciones de población por UPL 2005–2035 (DANE, actualización ago. 2025)** | DANE | `datos_crudos/202512_upl_proyeccion_retroproyeccion_poblacion_2005_2035_ago25.xlsx` — "ACTUALIZACIÓN DANE AGOSTO DE 2025. PROYECCIONES DE POBLACIÓN BOGOTÁ". Estimación del número de personas **por UPL** (33 UPL), una fila por (UPL, Área Geográfica, AÑO); columna `Total`. **Fuente usada para `poblacion`.** |
| Proyecciones de población por UPZ (DANE–SDP, base CNPV 2018) | Datos Abiertos Bogotá / SDP | https://bogota.gov.co/mi-ciudad/planeacion/visor-de-poblacion-informacion-poblacional-por-localidades-y-upz — *solo histórico/contexto; ya no se usa para calcular población.* |
| Proyecciones de hogares y viviendas por UPZ 2018–2035 | Datos Abiertos Bogotá | https://datosabiertos.bogota.gov.co/id/dataset/proyecciones-de-hogares-y-viviendas-2018-2035 — *opcional, contexto.* |

> **Nota sobre la unidad territorial y la población (DECISIÓN ACTUALIZADA del grupo).** Desde el POT de 2021 (Decreto 555), Bogotá se planea por **UPL** (33 unidades), no por UPZ. **La unidad de análisis y la medición del acceso son siempre por UPL.** La población también se toma **directamente por UPL**:
> - **Método adoptado — población DANE por UPL (directo, sin reparto):** la actualización DANE de agosto de 2025 publica las proyecciones de población **directamente por UPL** (2005–2035). Se toma el `Total` del año **2024** por UPL. No hace falta ningún reparto de localidad→UPL.
> - **Procedimiento concreto (T2 de Daniel, `scripts/03_poblacion.py`):** (1) leer el Excel DANE (encabezado en la fila 6); (2) filtrar `AÑO = 2024`; (3) **sumar las dos categorías de `Área Geográfica`** (Cabecera Municipal + Centro Poblado y Rural Disperso) por UPL, para conservar la población rural de Sumapaz, Cerros Orientales y Torca; (4) mapear `Código UPL` (entero 1–33) al formato del contrato `upl_id = UPLnn`; (5) salida `upl_id, poblacion`. Total Bogotá 2024 = **7 918 660** (coincide con DANE).
> - **Ventaja sobre el método anterior:** desaparece el supuesto de densidad homogénea dentro de la localidad y su limitación asociada; el dato es oficial y está medido en la propia unidad de análisis (UPL). Solo se declara el año (2024) y que la base censal subyacente es el CNPV 2018.
> - **Método anterior (DESCARTADO, documentado):** repartir la población 2024 por **localidad** entre sus UPL en proporción al área (`poblacion_upl = poblacion_localidad × area_upl / area_total_localidad`). Se descartó al disponer de la proyección DANE directamente por UPL, que es más precisa. **Además se verificó empíricamente que ese método habría sido inválido:** contra el supuesto inicial, con la capa de localidades vigente de IDECA **10 de las 33 UPL cruzan el límite de una localidad** (p. ej. UPL20 Rafael Uribe: 61% Usme / 38% Rafael Uribe Uribe; UPL22 Restrepo: 55% / 45%; UPL23 Centro Histórico se reparte entre Santa Fe, Los Mártires y Candelaria; UPL06 Cerros Orientales cruza 5 localidades), de modo que la suma de las UPL de una localidad NO reconstruye su población sin fugas. El dato DANE por UPL elude por completo este problema.
>
> **Columna `localidad` (etiqueta de contexto, no analítica).** Para rotular mapas/tablas se asigna a cada UPL su localidad **dominante por mayor solape de área** (script `02b_localidad_upl.py`), descargando la capa oficial de localidades del Mapa de Referencia de IDECA (ArcGIS REST, capa `Localidad`, campos `LOCNOMBRE`/`LOCCODIGO`). Se guarda además `localidad_pct` = % del área de la UPL en esa localidad, para dejar traza de las UPL repartidas. Esta columna NO interviene en la población ni en el cálculo de acceso.

**Para citar como fuentes institucionales/oficiales (el profesor lo pide):** DANE, Secretaría Distrital de Planeación (SDP), IDECA, TransMilenio S.A. Documentación técnica de software: GeoPandas, NetworkX/OSMnx, PostGIS/PostgreSQL.

### 4.2 Sistema de referencia (SRID)

- Datos de origen: **EPSG:4686** (MAGNA-SIRGAS geográficas) — como vienen de Datos Abiertos.
- Para **cálculos de distancia/buffer/área**: reproyectar a un CRS métrico. Opciones: **EPSG:9377** (CTM12, oficial IGAC para Colombia) o un UTM local. Declarar cuál se usa y por qué (buffers en metros requieren CRS proyectado).

### 4.3 Base de datos PostGIS

```
CREATE EXTENSION postgis;
```

Tablas (acotadas, suficientes para cumplir III-D y modelar la accesibilidad peatonal real):

| Tabla | Geometría (SRID 9377) | Campos clave |
|---|---|---|
| `upl` | MultiPolygon | `upl_id` (`CODIGO_UPL`), `nombre`, `localidad`, `sector`, `area_ha`, `poblacion`, `estrato_moda` |
| `estaciones_transporte` | Point | `est_id`, `nombre`, `tipo` (TM/SITP), `upl_id`, `nodo_id` (nodo peatonal más cercano) |
| `estrato` | MultiPolygon | `est_id`, `estrato`, `upl_id` |
| `red_peatonal` (aristas del grafo) | MultiLineString | `arista_id`, `nodo_origen`, `nodo_destino`, `longitud_m` (peso), `tipo` (andén/puente/calzada peatonal) |
| `nodos_peatonales` (vértices del grafo) | Point | `nodo_id`, `upl_id` |
| `ciclorruta` *(opcional)* | MultiLineString | `cr_id`, `nombre`, `long_m`, `tipo` — solo contexto/variable de bajo peso |
| `acceso_upl` (resultado) | MultiPolygon | `upl_id`, `idx_acceso`, `dist_peatonal_m`, `pob_cubierta`, `estrato_moda` |

**Red peatonal (por dónde camina la gente).** Las tablas `red_peatonal` y `nodos_peatonales` representan un **grafo** de la malla caminable: las aristas son los segmentos por los que una persona puede caminar (andenes, puentes peatonales, calzadas transitables a pie) y los nodos son sus intersecciones. Cada estación se engancha al nodo peatonal más cercano (`estaciones_transporte.nodo_id`). Con esto, la accesibilidad deja de ser un buffer en línea recta y pasa a ser la **distancia real caminando** hasta la estación (ruta más corta sobre el grafo). Esto vive **íntegramente en el esquema `e3_` de Edwin**; no depende de ningún otro eje.

Modelo E-R: `upl` 1—N `estaciones_transporte`, `upl` 1—N `estrato`, `upl` 1—N `nodos_peatonales`, `upl` 1—1 `acceso_upl`; `nodos_peatonales` N—N `red_peatonal` (un nodo conecta varias aristas; cada arista une dos nodos vía `nodo_origen`/`nodo_destino`); `estaciones_transporte` N—1 `nodos_peatonales` (cada estación se asocia a su nodo de acceso).

**Ejemplos de consultas SQL/PostGIS a incluir en el paper (III-D y IV):**

```sql
-- 1. Estaciones dentro de un buffer de 500 m (área de servicio)
SELECT u.upl_id, COUNT(e.est_id) AS n_estaciones
FROM upl u
LEFT JOIN estaciones_transporte e
  ON ST_DWithin(u.geom, e.geom, 500)
GROUP BY u.upl_id;

-- 2. (OPCIONAL, contexto) Longitud de ciclorruta por UPL
SELECT u.upl_id,
       SUM(ST_Length(ST_Intersection(c.geom, u.geom))) AS m_cicloruta
FROM upl u JOIN ciclorruta c ON ST_Intersects(u.geom, c.geom)
GROUP BY u.upl_id;

-- 3. Población con acceso (dentro de 500 m de alguna estación) por estrato
SELECT e.estrato, SUM(u.poblacion) AS pob_con_acceso
FROM upl u JOIN estrato e ON u.upl_id = e.upl_id
WHERE EXISTS (
  SELECT 1 FROM estaciones_transporte t
  WHERE ST_DWithin(u.geom, t.geom, 500)
)
GROUP BY e.estrato;

-- 4. Nodo peatonal de acceso más cercano a cada estación (engancha la estación al grafo)
UPDATE estaciones_transporte e
SET nodo_id = (
  SELECT n.nodo_id FROM nodos_peatonales n
  ORDER BY e.geom <-> n.geom   -- operador KNN de PostGIS
  LIMIT 1
);

-- 5. Longitud total de red peatonal por UPL (densidad de la malla caminable)
SELECT u.upl_id, SUM(r.longitud_m) AS m_red_peatonal
FROM upl u JOIN red_peatonal r ON ST_Intersects(u.geom, r.geom)
GROUP BY u.upl_id;
```

> El cálculo de la **ruta más corta sobre la red peatonal** (de cada UPL a su estación) se hace en Python con NetworkX usando `longitud_m` como peso; PostGIS guarda el grafo y resuelve el enganche estación→nodo (consulta 4). Si se prefiere resolver el ruteo dentro de la BD, puede usarse la extensión `pgRouting`, pero no es obligatorio para el alcance del curso.

### 4.4 Flujo de análisis en Python

Librerías: `geopandas`, `shapely`, `pandas`, `sqlalchemy` + `psycopg2`/`geoalchemy2`, `networkx` + `osmnx`, `matplotlib`, `contextily`, `folium`.

Pipeline (scripts numerados, reproducibles):

1. `01_descarga_datos.py` — descarga/organiza los datasets.
2. `02_limpieza.py` — valida geometrías, reproyecta a EPSG:9377, homogeniza campos. Para el eje socioeconómico: estrato moda por UPL (join espacial manzana→UPL por centroide) → `csv/e1_socioeconomico.csv` y capa base `datos_procesados/upl_9377.gpkg`.
2b. `02b_localidad_upl.py` — descarga la capa oficial de localidades (IDECA, Mapa de Referencia) y asigna a cada UPL su **localidad dominante por mayor solape de área** → rellena `localidad` y `localidad_pct` en `csv/e1_socioeconomico.csv`. (Etiqueta de contexto; verifica que 10 UPL cruzan localidades.)
3. `03_poblacion.py` — lee el Excel DANE de proyecciones **por UPL** (§4.1), extrae la población **2024** (suma Cabecera + rural por UPL), la mapea a `upl_id = UPLnn` → `csv/e1_poblacion.csv` y añade la columna `poblacion` a `csv/e1_socioeconomico.csv`.
4. `04_estadistica_socioeconomica.py` — **T3 (cierre del eje socioeconómico):** consolida y VALIDA el contrato (`upl_id, poblacion, estrato_moda`; 33 UPL; clave única; población sin nulos; estrato 0–6 o NULL) y genera la estadística descriptiva. Salidas: `csv/e1_socioeconomico.csv` (canónico), `csv/e1_estadistica_estrato.csv` (**Tabla III**) y `csv/e1_estadistica_localidad.csv` (contexto). Regla de nulos aplicada: Sumapáz (100% rural, sin manzanas) queda con `estrato_moda` NULL; estrato 0 = "sin estrato" se conserva (Torca).
5. `05_carga_postgis.py` — carga las capas a PostGIS (`to_postgis`).
6. `06_accesibilidad_buffer.py` — áreas de servicio (buffer 500 m) a estaciones y ciclorrutas; % de población/UPL cubierta.
7. `07_accesibilidad_red.py` — construye el **grafo peatonal** (red por la que camina la gente) y calcula la **distancia real caminando** de cada UPL a la estación más cercana con NetworkX (ruta más corta ponderada por `longitud_m`). Dos vías de construcción del grafo:
   - **Plan A (ideal):** red peatonal a partir de **andén + puente + calzada** de Datos Abiertos Bogotá.
   - **Plan B (respaldo):** red caminable descargada con **OSMnx** (`network_type="walk"`), ya lista para routing, si los datos de andén dan problemas de topología.
   Salida: `upl_id, dist_red` (distancia peatonal). Todo dentro del esquema `e3_`.
8. `08_indice_acceso.py` — índice multicriterio por UPL, dominado por el transporte público (cobertura TM/SITP + distancia de red). La longitud de ciclorruta per cápita entra, si acaso, como variable **opcional de bajo peso**. Normalizado 0–1.
9. `09_cruce_estrato.py` — correlación índice vs. estrato (Pearson/Spearman), tablas por estrato.
10. `10_figuras.py` — todos los mapas y gráficas (matplotlib + contextily; folium para versión interactiva opcional).

**Índice de acceso (propuesta simple y defendible), centrado en transporte público:**
`idx_acceso = w1·cob_transporte + w2·(1 − dist_red_norm) [+ w3·cob_cicloruta]`
con `w1 + w2 (+ w3) = 1`. El peso del transporte público domina (p. ej. `w1≈0,6`, `w2≈0,4`); el término de ciclorruta entre corchetes es **opcional y de bajo peso** (p. ej. `w3≤0,1`, reescalando los otros) y puede omitirse sin afectar la tesis. Justificar pesos en III-E; probar sensibilidad en G.

### 4.5 Validación (III-G)

- Correlación entre índice de acceso y estrato (coeficiente + significancia).
- Análisis de sensibilidad del radio del buffer (300 / 500 / 800 m).
- Chequeo de geometrías inválidas y cobertura de datos faltantes (limitación declarada).

---

## 5. Reparto de tareas (4 integrantes) — mínimo acoplamiento

Criterio: **cada integrante es dueño de un eje completo del problema, de punta a punta** (descarga sus datos → los prepara y carga → su análisis → sus figuras → sus secciones del paper). Nadie depende del entregable intermedio de otro para poder avanzar. El único punto común es un **contrato de datos** que se acuerda en la primera hora, y la **integración final**, que es de Daniel (Int. 1) y ocurre al cierre, cuando cada quien ya terminó lo suyo. Todos los ejes se cruzan por `upl_id` (código `CODIGO_UPL`, 33 UPL).

**Integrantes:** 1 = **Daniel** · 2 = **Sebastián** · 3 = **Edwin** · 4 = **Kevin**.

**Carga equitativa.** Cada quien tiene aproximadamente el mismo volumen: 1 eje técnico completo + 3 figuras + ~2 productos (tabla/diagrama) + sus secciones del paper. Daniel asume además la integración final (acordado), y a cambio lleva las secciones de redacción más cortas; la validación (III-G) se movió de Edwin a Sebastián para no sobrecargar a Edwin, que concentra la metodología.

### 5.1 Contrato de datos (DEFINIDO)

Para que cada quien trabaje aislado, el grupo adopta estas reglas fijas y la **capa base de UPL** (un solo archivo `upl.gpkg`, derivado de `datos_crudos/unidadplaneamientolocal.gpkg`, que todos usan como referencia espacial, publicado al inicio por Kevin). Estos valores ya están acordados; no se renegocian durante el desarrollo.

| Parámetro | Valor definido | Nota |
|---|---|---|
| Unidad de análisis | **UPL** (Unidad de Planeamiento Local, POT Decreto 555 de 2021; 33 unidades) | Unidad territorial vigente de todo el estudio; reemplaza a la UPZ. |
| Clave de unión | **`upl_id`** = `CODIGO_UPL` (p. ej. `UPL25`) guardado como **texto** | Idéntico en los 4 ejes; como string para conservar el formato `UPLnn`. |
| CRS de almacenamiento | **EPSG:4686** (MAGNA-SIRGAS) | Como vienen los datos de origen. |
| CRS de cálculo (métrico) | **EPSG:9377 (CTM12)** | Buffers, distancias y áreas se calculan aquí (oficial IGAC). |
| Radio de buffer principal | **500 m** (300 m y 800 m para sensibilidad) | ≈ 5–7 min caminando; estándar en acceso a transporte. |
| Formato geométrico común | **GeoPackage (`.gpkg`)** | `upl.gpkg` como capa base; no Shapefile. |
| Formato tabular de intercambio | **CSV UTF-8**, una fila por `upl_id` | Salida estándar de cada eje. |
| Columnas de salida (nombres fijos) | `upl_id`, `cob_transporte`, `dist_red`, `poblacion`, `estrato_moda`, `m_cicloruta` (opcional) | Nombres exactos para que el merge final no falle. |
| Esquemas PostGIS | `e1_` Daniel · `e2_` Sebastián · `e3_` Edwin · `e4_` Kevin | Cada quien en el suyo; nadie escribe en el de otro. |
| Esquema de tablas completo (fijado hora 0) | incluye las del **grafo peatonal** (`red_peatonal`, `nodos_peatonales`) en `e3_` — ver §4.3 | Declaradas de entrada para que Kevin dibuje el E-R sin esperar la carga de Edwin. |
| Manejo de nulos | `NULL`/vacío = "sin dato" (no se imputa 0) | Evita falsear la cobertura. |
| Año de población | **2024** | La población DANE se toma **directamente por UPL** (proyección DANE ago. 2025, §4.1); no se reparte desde localidad. Base censal subyacente: CNPV 2018. |
| Estructura de carpetas (repo/Drive compartido) | `/datos_crudos`, `/datos_procesados`, `/figuras`, `/csv`, `/sql`, `/scripts` | Misma estructura para todos. |

**Cómo fluye sin bloqueos:**
- Cada análisis produce un **CSV `upl_id → métrica`** que se cruza al final sin tocar geometrías ajenas.
- Cada integrante entrega además sus figuras en `/figuras` y sus tablas.
- Cada integrante crea su **propio esquema** PostGIS y carga ahí sus capas. La vista integrada final (`acceso_upl`) la arma Daniel uniendo los CSV por `upl_id`.

> Con esto, la base de datos deja de ser "tarea de una persona de la que dependen los demás": es una habilidad que cada quien ejerce en su propio esquema.

### 5.2 Ejes independientes

Cada eje es autocontenido: sus datos, su script, sus figuras, sus tablas y sus secciones del paper.

### Integrante 1 — Daniel — Eje SOCIOECONÓMICO + coordinación e integración
- **Datos:** estrato socioeconómico (capa de manzanas) + población 2024 **directamente por UPL** (proyección DANE ago. 2025, ver §4.1; sin reparto desde localidad).
- **BD:** esquema `e1_` (tablas `e1_estrato`, `e1_poblacion`).
- **Análisis:** estadística por estrato/población por UPL (independiente de los cálculos de acceso de los demás; solo necesita `upl_id`).
- **Figuras propias:** Fig. 1 (localización + UPL), Fig. 9 (acceso promedio por estrato), Fig. 11 (% población por estrato). Tabla III.
- **Paper:** Resumen, I. Introducción, VI. Conclusiones.
- **Rol de cierre (al final, no bloquea a nadie):** une los CSV de los 4 ejes por `upl_id`, arma el índice integrado y la vista `acceso_upl`, monta el `.docx` IEEE y controla conteo de palabras/formato. Declaración de uso de IA.

> Carga de redacción de criterio para Daniel: Resumen + Intro + Conclusiones ≈ 1.150 palabras (secciones cortas, a cambio de asumir la integración final). La Discusión la lleva Sebastián.

### Integrante 2 — Sebastián — Eje ACCESIBILIDAD POR ÁREAS DE SERVICIO (buffers)
- **Datos:** estaciones troncales TransMilenio + zonas SITP.
- **BD:** esquema `e2_` (`e2_estaciones`, `e2_sitp`).
- **Análisis:** buffers 300/500/800 m, % de cada UPL cubierta → CSV `upl_id, cob_transporte`. Incluye el **análisis de sensibilidad del radio de buffer** (insumo de III-G).
- **Figuras propias:** Fig. 5 (estaciones TM/SITP, ciclorrutas de contexto), Fig. 6 (áreas de servicio), Fig. 8 (**mapa de desigualdad**). Tabla IV.
- **Paper:** III-G (validación y evaluación), V. Discusión (es quien mejor interpreta el mapa de desigualdad) + su parte de IV. Resultados (acceso por buffer).

### Integrante 3 — Edwin — Eje ACCESIBILIDAD PEATONAL POR RED (al transporte público)
- **Datos:** andén + puente + calzada (red por donde camina la gente), con **OSMnx `walk` como respaldo**. La ciclorruta como capa de contexto es **opcional**.
- **BD:** esquema `e3_` (`e3_red_peatonal` = aristas del grafo, `e3_nodos_peatonales` = vértices; `e3_ciclorruta` opcional). Edwin construye y carga el grafo peatonal completo en su esquema; no depende de nadie.
- **Análisis:** arma el **grafo peatonal** (la malla caminable), engancha cada estación a su nodo más cercano y calcula con NetworkX la **distancia real caminando** de cada UPL a la estación de transporte público más cercana → CSV `upl_id, dist_red`. Plan A (andén/puente/calzada) / Plan B (OSMnx) para no quedar bloqueado por la calidad de los datos.
- **Figuras propias:** Fig. 2 (diagrama metodológico), Fig. 7 (coroplético índice por UPL, con los datos de red), Fig. 12 (accesibilidad peatonal: red + rutas a estaciones). Tabla V (resultados de validación/sensibilidad).
- **Paper:** III-A, III-B, III-C, III-E (área de estudio, fuentes, flujo metodológico y modelamiento espacial, incluido el grafo peatonal) + su parte de IV. Resultados (acceso peatonal por red).

> **Independencia:** la red peatonal es íntegramente de Edwin (datos, grafo, routing y figura). El único contacto con otro eje es que las dos tablas del grafo (`red_peatonal`, `nodos_peatonales`) ya están **declaradas en el contrato de datos y en el modelo E-R desde la hora 0**, de modo que Kevin las dibuja en el E-R / Tabla II sin esperar a que Edwin termine su carga.

### Integrante 4 — Kevin — Eje BASE DE DATOS + ARQUITECTURA + ESTADO DEL ARTE + referencias
- **Datos:** consolida la capa base `upl.gpkg` (derivada de `unidadplaneamientolocal.gpkg`, contrato de datos) y publica el esquema de referencia; capas de andén/puente (opcionales).
- **BD:** diseña el modelo E-R global (incluye las tablas del grafo peatonal `red_peatonal` y `nodos_peatonales`, ya fijadas en el contrato de datos), el `schema.sql` y las consultas SQL de ejemplo (cada quien las adapta a su esquema). Puede dibujarlo completo desde la hora 0 sin esperar la carga de Edwin, porque el esquema está acordado de entrada.
- **Figuras propias:** Fig. 3 (arquitectura), Fig. 4 (modelo E-R con el grafo peatonal). Tablas I (fuentes de datos) y II (esquema de tablas).
- **Paper:** II. Marco conceptual y estado del arte (completo) + III-D y III-F.
- **Gestor de referencias:** recibe los lotes de ~9 de cada integrante, los unifica, deduplica, verifica (DOI/año/cuotas) y mantiene la lista maestra. La renumeración final la hace Daniel al cierre.

### 5.2.1 Resumen de carga por integrante

| Integrante | Eje técnico | Figuras | Tablas/diagramas | Secciones del paper |
|---|---|---|---|---|
| Daniel (1) | Socioeconómico + integración final | 1, 9, 11 (y 10 al cierre) | Tabla III | Resumen, I, VI |
| Sebastián (2) | Buffers + sensibilidad | 5, 6, 8 | Tabla IV | III-G, V, parte de IV |
| Edwin (3) | Accesibilidad peatonal por red (grafo) | 2, 7, 12 | Tabla V | III-A/B/C/E, parte de IV |
| Kevin (4) | Base de datos + estado del arte + gestor de referencias | 3, 4 | Tablas I, II | II, III-D/F |

Cada uno: **1 eje + 3 figuras + 1–2 tablas + un bloque de secciones comparable** (Daniel compensa su integración con secciones más cortas; Kevin suma la consolidación de referencias, que encaja con su estado del arte).

### 5.3 Qué se independiza respecto del reparto anterior
- **Se eliminaron las co-redacciones.** Antes II y IV se escribían "entre dos"; ahora cada sección tiene **un único dueño**.
- **Las figuras ya no dependen de scripts ajenos:** cada integrante genera las suyas con sus propios datos y su propio CSV.
- **La BD ya no es de una sola persona:** contrato común + esquemas separados. Kevin diseña el modelo, pero cada quien carga lo suyo.
- **Único punto de confluencia:** el cruce final por `upl_id`, que es una operación trivial (merge de 4 CSV) a cargo de Daniel al cierre.

### Referencias (25–50, meta 35)
Cada integrante **aporta y verifica ~9 referencias de su propio eje**, de forma independiente (Daniel: equidad/accesibilidad socioeconómica y caso 2015; Sebastián: áreas de servicio/cobertura; Edwin: análisis de redes/OSMnx/movilidad; Kevin: bases de datos espaciales/PostGIS/SIG y estado del arte). Respetar: ≥60% artículos revisados por pares, ≥60% de 2010–2026, ≥40% Q1/Q2, estilo numérico IEEE. Cada quien numera con un prefijo (`[E1-1]`, `[E2-1]`...) para trabajar sin pisarse.

**Gestor de referencias: Kevin.** Como dueño del estado del arte (II) —la sección que más bibliografía concentra—, Kevin **consolida** las ~36 referencias de los cuatro: recibe los cuatro lotes de ~9, los unifica en un solo archivo (`.bib`/gestor), **deduplica**, verifica DOI/año/autoría, comprueba que se cumplan las cuotas del profesor (≥60% artículos, ≥60% 2010–2026, ≥40% Q1/Q2) y mantiene la lista maestra. La **renumeración final en orden de aparición** (de prefijos `[E#-n]` a `[1], [2]...`) la hace Daniel en el cierre, sobre la lista ya consolidada por Kevin. Así el aporte sigue repartido 9+9+9+9, pero hay un único responsable de que la bibliografía quede coherente y cumpla las reglas.

---

## 6. Cronograma de 2 días

> **Hora 0 (todos juntos, ~1 h):** acordar el contrato de datos (§5.1) y publicar `upl.gpkg`. Es la única reunión de sincronización obligatoria. A partir de ahí, cada eje avanza solo.

### Día 1 — Cada quien monta su eje completo (en paralelo, sin dependencias)
| Bloque | Daniel (Socioeconómico) | Sebastián (Buffers) | Edwin (Red vial) | Kevin (BD + estado del arte) |
|---|---|---|---|---|
| Mañana | Descarga estrato (manzanas) + población por localidad; estrato moda por UPL y reparto de población a UPL por área; carga `e1_` | Descarga TM+SITP, carga `e2_` | Descarga andén/puente/calzada (plan A) o OSMnx `walk` (plan B), carga `e3_` | Capa base `upl.gpkg` + modelo E-R (con grafo peatonal) + `schema.sql` |
| Tarde | Estadística por estrato → CSV | Buffers + sensibilidad → CSV cobertura | Construye grafo peatonal + distancia caminando → CSV | Diagramas arquitectura/E-R + Tablas I, II |
| Noche | Fig. 1, 9, 11 + Intro (borrador) | Fig. 5, 6 | Fig. 2, 12 (red peatonal + rutas) + III-A/B/C (borrador) | II. Estado del arte (borrador) |

### Día 2 — Figuras finales, redacción de cada dueño y cierre
| Bloque | Daniel | Sebastián | Edwin | Kevin |
|---|---|---|---|---|
| Mañana | Tabla III + afina Intro/Resumen | Fig. 8 (desigualdad) + Tabla IV + III-G | Fig. 7 + III-E + Tabla V | III-D/F + cierra II |
| Tarde | **Integra los 4 CSV por `upl_id`** + índice global | Discusión (V) + su parte de Resultados | Su parte de Resultados (red) | Consolida referencias (unifica/dedup/verifica) + revisa SQL en el paper |
| Noche | **Cierre:** `.docx` IEEE, conteo de palabras, renumera referencias, PDF, declaración de IA, **presentación** | Apoya presentación | Apoya presentación | Apoya presentación |

**Entregables finales:** `.docx` editable + PDF en plantilla IEEE, material suplementario (scripts Python por eje + `schema.sql` + CSV por `upl_id`), y presentación. Declarar uso de IA.

---

## 7. Checklist de cumplimiento (antes de entregar)

- [ ] 4.000–7.000 palabras (meta 5.500), contadas Resumen→Conclusiones.
- [ ] Las 7 secciones + subsecciones A–G en Métodos.
- [ ] 25–50 referencias (meta 35), IEEE numérico, ≥60% artículos, ≥60% 2010–2026, ≥40% Q1/Q2.
- [ ] ≥8 figuras (meta 12): mapas con elementos cartográficos, fuente y SRID.
- [ ] ≥4 tablas (meta 6): numeradas en romanos, título superior.
- [ ] Modelo E-R + esquema relacional + SRID + consultas SQL/PostGIS presentes.
- [ ] Resultados con unidades y significado (no capturas sueltas).
- [ ] Conclusiones responden a los objetivos (obligatoria).
- [ ] Declaración de uso de IA.
- [ ] Fuentes oficiales citadas (DANE, SDP, IDECA, TransMilenio; docs de software).
- [ ] `.docx` + PDF + material suplementario.
