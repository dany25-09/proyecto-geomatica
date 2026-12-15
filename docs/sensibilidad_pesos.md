# Sensibilidad del índice de acceso de Bogotá

Desde la raíz, con las dependencias de requirements.txt instaladas, ejecutar en PowerShell.

```powershell
.\.venv\Scripts\python.exe scripts/12_carga_e4.py
.\.venv\Scripts\python.exe scripts/13_contrastes.py
.\.venv\Scripts\python.exe scripts/14_verificar_cargar.py --solo-csv
.\.venv\Scripts\python.exe scripts/15_sensibilidad_pesos.py
```

Estos comandos leen los CSV y no acceden a PostgreSQL. El último regenera únicamente los dos archivos de [resultados](../csv/sensibilidad_pesos). El 14 comprueba agregados de la red del 15 de diciembre de 2026. Las 38.636 manzanas conectadas aportan a las medianas. El denominador de la cobertura por ciudad incluye las cuatro restantes y suma 38.640. El grafo completo tiene 154.470 nodos y el análisis urbano utiliza 150.302.

## Interpretación

El índice es la suma de la cobertura territorial troncal a 500 m multiplicada por su peso y el índice de red multiplicado por el peso restante. Se redondea a cuatro decimales antes de comparar posiciones. El escenario 60/40 reproduce acceso_upl.csv y conserva la simbología del mapa.

| Peso troncal | Media de 30 UPL | Spearman con estrato (29 UPL) | Cambios de clase frente a 60/40 |
|---|---:|---:|---:|
| 40 % | 0,6384 | 0,381 | 25 |
| 50 % | 0,5669 | 0,431 | 18 |
| 60 % | 0,4955 | 0,468 | 0 |
| 70 % | 0,4240 | 0,488 | 20 |
| 80 % | 0,3526 | 0,488 | 27 |

El contraste con el estrato excluye Torca (código 0). El cálculo de cambios incluye Torca y excluye las tres UPL rurales sin índice. Los intervalos empiezan en 0, 0,35, 0,45, 0,55 y 0,65. Los valores iguales al corte pertenecen a la clase superior. Los valores p son exploratorios y carecen de ajuste por dependencia espacial y comparaciones múltiples.

Con pesos iguales, la correlación de rangos respecto al escenario base es 0,996. Cambian 18 clases por efecto del peso. En la comparación independiente entre ejecuciones de la red, también cambiaron 18 valores del índice base, pero ninguna clase.
