# II. Marco conceptual y estado del arte

## A. Accesibilidad y equidad territorial

Dos hogares pueden encontrarse a la misma distancia de una estación de TransMilenio y enfrentar recorridos muy distintos. Si una avenida separa a uno de ellos de la entrada y el cruce más cercano queda varias cuadras al norte, la distancia en línea recta oculta parte del trayecto. Aun después de llegar a la estación, los dos hogares pueden disponer de tiempos y presupuestos diferentes para completar el viaje. Esta distinción permite precisar qué aspecto de la accesibilidad se evalúa en Bogotá.

Geurs y van Wee [E4-1] relacionan la accesibilidad con la distribución de las actividades, el sistema de transporte, las restricciones de tiempo y las características individuales. Desde esta perspectiva, la distancia a una parada describe la primera etapa del viaje. Para establecer cuántos empleos están al alcance de una persona también se necesita conocer la ubicación de las vacantes, las conexiones disponibles y el tiempo que puede dedicar al desplazamiento [E4-1].

La elección del indicador influye en la interpretación de la equidad. Pereira, Schwanen y Banister [E4-2] proponen prestar especial atención a las oportunidades de los grupos en desventaja. En una ciudad donde la oferta se distribuye de forma desigual, un promedio favorable puede coexistir con trayectos largos en determinados sectores. Por ello, interesa examinar cómo varía el acceso entre territorios y qué diferencias quedan ocultas al agruparlos por estrato [E4-2].

## B. Antecedentes en Bogotá

Bocarejo y Oviedo [E4-3] incorporaron el tiempo disponible para viajar y la proporción del ingreso destinada al transporte en una medida de acceso al mercado laboral. Guzman, Oviedo y Rivera [E4-4] estudiaron el acceso potencial al empleo y a la educación en la región de Bogotá, con comparaciones entre zonas, niveles de ingreso y modos de transporte. Ambos trabajos permiten entender por qué dos sectores con una oferta similar de paraderos pueden presentar diferencias en las oportunidades que sus habitantes alcanzan.

Teunissen y colaboradores [E4-5] abordaron una pregunta más cercana a la distribución de la infraestructura. Compararon el acceso a TransMilenio, la red de ciclorrutas y el programa de Ciclovía según el estrato socioeconómico. Encontraron un acceso similar a TransMilenio entre estratos, mientras que las dos iniciativas relacionadas con la bicicleta mostraron desventajas para los estratos bajos. El contraste muestra que una conclusión sobre la distribución de un servicio puede cambiar al examinar otro [E4-5].

En este estudio se retoma la comparación territorial de Teunissen y colaboradores [E4-5] y se distingue entre estaciones troncales y paraderos zonales del SITP. Esta separación permite identificar sectores donde el recorrido al paradero más próximo es corto, aunque llegar a una estación troncal exige caminar más. La comparación se limita al acceso peatonal inicial. Evaluar la asequibilidad o las oportunidades alcanzables exigiría incorporar las variables económicas y de viaje usadas en [E4-3] y [E4-4].

## C. Cobertura superficial y recorridos peatonales

Gutiérrez y García-Palomares [E4-6] mostraron que delimitar áreas de servicio mediante distancias en línea recta puede sobreestimar la población cubierta frente al cálculo sobre la red de calles. La diferencia depende de la configuración de la red y de la ubicación de las estaciones. Un río con pocos puentes, por ejemplo, puede dividir un área de influencia circular en sectores con condiciones de acceso muy distintas.

El umbral de distancia también afecta la cobertura estimada. En Montreal, El-Geneidy y colaboradores [E4-7] encontraron diferencias en las distancias caminadas según el servicio de transporte. El percentil 85 de los recorridos desde el hogar fue de 524 m para el autobús y de 1.259 m para el tren de cercanías. Estos valores ilustran la variabilidad entre servicios. Para Bogotá se comparan radios de 300, 500 y 800 m como escenarios de sensibilidad, sin atribuirles el carácter de límites universales de caminata [E4-7].

La comparación exige conservar la unidad de medida. El porcentaje de superficie de una UPL dentro de los radios de cobertura describe el territorio. El porcentaje de nodos que alcanzan una estación a pie describe la red. Para aislar el efecto de la distancia se deben contrastar los mismos orígenes, destinos y umbrales [E4-6]. Estimar la proporción de habitantes cubiertos requeriría además conocer su distribución dentro de cada UPL.

## D. Representación de la red y alcance del análisis

Boeing [E4-8] describe cómo construir grafos de calles con OSMnx a partir de OpenStreetMap. Esta representación permite calcular rutas a lo largo de los tramos disponibles y examinar el efecto de la conectividad. Un paso peatonal ausente en la cartografía puede alargar el recorrido calculado, de modo que la interpretación depende también de la calidad de los datos [E4-8].

En cuanto al almacenamiento, Pietroń [E4-9] comparó operaciones espaciales en PostGIS y MongoDB sobre un conjunto común de datos. En este proyecto, PostGIS permite vincular geometrías e indicadores mediante una clave territorial y comprobar la validez de los polígonos. La comparación por UPL conserva una limitación de escala. El estrato modal resume las manzanas y puede ocultar diferencias internas. Por tanto, una asociación territorial entre estrato y distancia debe interpretarse como una característica de las UPL, sin extrapolarla a cada hogar [E4-2].

## Referencias del eje 4

[E4-1] K. T. Geurs and B. van Wee, “Accessibility evaluation of land-use and transport strategies: Review and research directions,” Journal of Transport Geography, vol. 12, no. 2, pp. 127–140, 2004, doi: [10.1016/j.jtrangeo.2003.10.005](https://doi.org/10.1016/j.jtrangeo.2003.10.005).

[E4-2] R. H. M. Pereira, T. Schwanen, and D. Banister, “Distributive justice and equity in transportation,” Transport Reviews, vol. 37, no. 2, pp. 170–191, 2017, doi: [10.1080/01441647.2016.1257660](https://doi.org/10.1080/01441647.2016.1257660).

[E4-3] J. P. Bocarejo S. and D. R. Oviedo H., “Transport accessibility and social inequities: A tool for identification of mobility needs and evaluation of transport investments,” Journal of Transport Geography, vol. 24, pp. 142–154, 2012, doi: [10.1016/j.jtrangeo.2011.12.004](https://doi.org/10.1016/j.jtrangeo.2011.12.004).

[E4-4] L. A. Guzman, D. Oviedo, and C. Rivera, “Assessing equity in transport accessibility to work and study: The Bogotá region,” Journal of Transport Geography, vol. 58, pp. 236–246, 2017, doi: [10.1016/j.jtrangeo.2016.12.016](https://doi.org/10.1016/j.jtrangeo.2016.12.016).

[E4-5] T. Teunissen, O. Sarmiento, M. Zuidgeest, and M. Brussel, “Mapping equality in access: The case of Bogotá’s sustainable transportation initiatives,” International Journal of Sustainable Transportation, vol. 9, no. 7, pp. 457–467, 2015, doi: [10.1080/15568318.2013.808388](https://doi.org/10.1080/15568318.2013.808388).

[E4-6] J. Gutiérrez and J. C. García-Palomares, “Distance-measure impacts on the calculation of transport service areas using GIS,” Environment and Planning B: Planning and Design, vol. 35, no. 3, pp. 480–503, 2008, doi: [10.1068/b33043](https://doi.org/10.1068/b33043).

[E4-7] A. El-Geneidy, M. Grimsrud, R. Wasfi, P. Tétreault, and J. Surprenant-Legault, “New evidence on walking distances to transit stops: Identifying redundancies and gaps using variable service areas,” Transportation, vol. 41, no. 1, pp. 193–210, 2014, doi: [10.1007/s11116-013-9508-z](https://doi.org/10.1007/s11116-013-9508-z).

[E4-8] G. Boeing, “OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks,” Computers, Environment and Urban Systems, vol. 65, pp. 126–139, 2017, doi: [10.1016/j.compenvurbsys.2017.05.004](https://doi.org/10.1016/j.compenvurbsys.2017.05.004).

[E4-9] M. Pietroń, “Analysis of performance of selected geospatial analyses implemented on the basis of relational and NoSQL databases,” Polish Cartographical Review, vol. 51, no. 4, pp. 167–179, 2019, doi: [10.2478/pcr-2019-0014](https://doi.org/10.2478/pcr-2019-0014).

## Control bibliográfico para la integración

| Clave | Año | DOI | SCImago 2025 | Categoría |
|---|---|---|---|---|
| E4-1 | 2004 | [10.1016/j.jtrangeo.2003.10.005](https://doi.org/10.1016/j.jtrangeo.2003.10.005) | [Q1](https://www.scimagojr.com/journalsearch.php?q=29295&tip=sid) | Geography, Planning and Development |
| E4-2 | 2017 | [10.1080/01441647.2016.1257660](https://doi.org/10.1080/01441647.2016.1257660) | [Q1](https://www.scimagojr.com/journalsearch.php?q=98982&tip=sid) | Transportation |
| E4-3 | 2012 | [10.1016/j.jtrangeo.2011.12.004](https://doi.org/10.1016/j.jtrangeo.2011.12.004) | [Q1](https://www.scimagojr.com/journalsearch.php?q=29295&tip=sid) | Geography, Planning and Development |
| E4-4 | 2017 | [10.1016/j.jtrangeo.2016.12.016](https://doi.org/10.1016/j.jtrangeo.2016.12.016) | [Q1](https://www.scimagojr.com/journalsearch.php?q=29295&tip=sid) | Geography, Planning and Development |
| E4-5 | 2015 | [10.1080/15568318.2013.808388](https://doi.org/10.1080/15568318.2013.808388) | [Q1](https://www.scimagojr.com/journalsearch.php?q=19400158456&tip=sid) | Geography, Planning and Development |
| E4-6 | 2008 | [10.1068/b33043](https://doi.org/10.1068/b33043) | Sin confirmar | — |
| E4-7 | 2014 | [10.1007/s11116-013-9508-z](https://doi.org/10.1007/s11116-013-9508-z) | [Q1](https://www.scimagojr.com/journalsearch.php?q=20864&tip=sid) | Development |
| E4-8 | 2017 | [10.1016/j.compenvurbsys.2017.05.004](https://doi.org/10.1016/j.compenvurbsys.2017.05.004) | [Q1](https://www.scimagojr.com/journalsearch.php?q=23269&tip=sid) | Urban Studies |
| E4-9 | 2019 | [10.2478/pcr-2019-0014](https://doi.org/10.2478/pcr-2019-0014) | Sin confirmar | — |

El cuartil corresponde a la categoría indicada en 2025. La numeración E4 es provisional. Antes de integrar, comprobar duplicados por DOI, en especial el caso de 2015 y OSMnx. El artículo de Pietroń corresponde al volumen de 2019 y se publicó en línea en 2020.
