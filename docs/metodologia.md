# Metodología

Formulación matemática de los modelos del TFG. **El código debe implementar exactamente lo que se describe aquí.** Si hay que cambiar un modelo, primero se actualiza este documento (y, si la decisión es relevante, se registra en `decisiones.md`).

Este documento sirve también como borrador del capítulo de metodología de la memoria.

> Las referencias bibliográficas están por verificar antes de citarlas en la memoria.

---

## 0. Notación

| Símbolo | Significado |
|---|---|
| $i \in I$ | zonas de demanda (barrios o secciones censales) |
| $j \in J$ | puntos de oferta (centros de salud, bibliotecas…) |
| $P_i$ | población (o demanda ponderada) de la zona $i$ |
| $S_j$ | capacidad de la oferta $j$ (1 si no hay dato de capacidad) |
| $d_{ij}$ | distancia o tiempo por la red viaria entre $i$ y $j$ |
| $d_0$ | umbral de captación (distancia o tiempo máximo razonable) |
| $W(d)$ | función de decaimiento con la distancia, $W(d) \in [0,1]$ |

El punto representativo de cada zona $i$ es su centroide. Lo deseable es usar el centroide ponderado por población (por ejemplo, a partir de las secciones censales) en lugar del geométrico; ver preguntas abiertas.

---

## 1. Accesibilidad: 2SFCA y variantes

### 1.1 2SFCA clásico (Luo y Wang, 2003)

**Paso 1.** Para cada oferta $j$, se calcula la ratio oferta/demanda dentro de su área de captación:

$$R_j = \frac{S_j}{\sum_{k \,:\, d_{kj} \le d_0} P_k}$$

**Paso 2.** Para cada zona $i$, la accesibilidad es la suma de las ratios de las ofertas que tiene a su alcance:

$$A_i = \sum_{j \,:\, d_{ij} \le d_0} R_j$$

Interpretación: $A_i$ es la oferta disponible por habitante en la zona $i$ (por ejemplo, centros por cada 10 000 habitantes si se reescala).

### 1.2 Con decaimiento por distancia (E2SFCA, 2SFCA gaussiano)

Se sustituye el corte binario por un peso $W(d)$:

$$R_j = \frac{S_j}{\sum_{k \,:\, d_{kj} \le d_0} P_k \, W(d_{kj})}, \qquad A_i = \sum_{j \,:\, d_{ij} \le d_0} R_j \, W(d_{ij})$$

Funciones de decaimiento candidatas:
- **Por tramos (E2SFCA, Luo y Qi, 2009):** pesos constantes en bandas de distancia, por ejemplo $W = 1;\ 0{,}68;\ 0{,}22$.
- **Gaussiana (Dai, 2010):**
$$W(d) = \frac{e^{-\frac{1}{2}(d/d_0)^2} - e^{-\frac{1}{2}}}{1 - e^{-\frac{1}{2}}}, \quad d \le d_0$$

### 1.3 Propiedad de conservación (útil como test)

En el 2SFCA, la oferta total se conserva al ponderar por población:

$$\sum_i P_i A_i = \sum_j S_j$$

siempre que toda oferta tenga al menos una zona dentro de su umbral y toda la demanda relevante esté incluida. Es una buena **comprobación automática** de la implementación. En la versión con decaimiento la igualdad se mantiene usando $W$ en ambos pasos.

---

## 2. Desigualdad

### 2.1 Índice de Gini ponderado por población

$$G = \frac{\sum_i \sum_k P_i P_k \, |A_i - A_k|}{2 \, P^2 \, \bar{A}}, \qquad P = \sum_i P_i, \quad \bar{A} = \frac{\sum_i P_i A_i}{P}$$

Se acompaña de la **curva de Lorenz** correspondiente.

### 2.2 Autocorrelación espacial

**I de Moran global** (Moran, 1950), con matriz de pesos espaciales $w_{ik}$ (contigüidad queen o $k$ vecinos más próximos, por decidir):

$$I = \frac{n}{\sum_i \sum_k w_{ik}} \cdot \frac{\sum_i \sum_k w_{ik}(A_i - \bar{A})(A_k - \bar{A})}{\sum_i (A_i - \bar{A})^2}$$

La significación se evalúa por permutaciones.

**LISA** (Anselin, 1995): versión local del I de Moran, para clasificar cada zona como alto-alto, bajo-bajo, alto-bajo o bajo-alto.

### 2.3 Relación con la renta

Correlación (y, posiblemente, regresión espacial) entre $A_i$ y la renta media de la zona $i$.

---

## 3. Optimización de la localización

Conjunto de localizaciones candidatas $J' \supseteq J$: los centros existentes más los posibles emplazamientos nuevos (cómo generarlos es una pregunta abierta).

### 3.1 p-mediana (Hakimi, 1964; ReVelle y Swain, 1970)

Minimizar la distancia total ponderada por población:

$$\min \sum_{i}\sum_{j} P_i \, d_{ij} \, y_{ij}$$

sujeto a:

$$\sum_j y_{ij} = 1 \;\; \forall i, \qquad y_{ij} \le x_j \;\; \forall i,j, \qquad \sum_j x_j = p, \qquad x_j, y_{ij} \in \{0,1\}$$

Para **ampliar** la red existente: $x_j = 1$ para los centros actuales y $\sum_j x_j = |J| + k$.

### 3.2 Máxima cobertura, MCLP (Church y ReVelle, 1974)

Maximizar la población cubierta dentro de $d_0$ con $p$ instalaciones. Sea $N_i = \{ j : d_{ij} \le d_0 \}$:

$$\max \sum_i P_i z_i \quad \text{s.a.} \quad z_i \le \sum_{j \in N_i} x_j \;\; \forall i, \qquad \sum_j x_j = p, \qquad x_j, z_i \in \{0,1\}$$

### 3.3 Métodos de resolución a comparar
- Exacto: programación lineal entera (PuLP con CBC, o OR-Tools).
- Heurísticas: voraz (*greedy*), intercambio de Teitz-Bart, metaheurística (por ejemplo, recocido simulado o GRASP).
- Comparación de calidad de la solución (gap respecto al óptimo) y de tiempo de cómputo según crece el tamaño del problema.

### 3.4 Posible extensión
Optimizar directamente un objetivo de **equidad** (por ejemplo, minimizar el Gini o maximizar la accesibilidad mínima), que es no lineal. Encaja bien con la parte de heurísticas.

---

## Hallazgos del prototipo (centros de salud, Madrid, 2026-11-19)

Resultados preliminares con los parámetros de [D14](decisiones.md#d14). Sirven para orientar el trabajo, no como conclusiones.

- **Red frente a línea recta.** La distancia por la red peatonal es, en mediana, 1,26 veces la distancia en línea recta (percentil 5: 1,13; percentil 95: 1,66). Es coherente con la bibliografía y justifica [D3](decisiones.md#d3).
- **Desigualdad.** Gini ponderado de 0,344 (gaussiano, 1500 m). Baja a 0,289 con 2000 m y sube a 0,50 con 1000 m: el resultado es **muy sensible al umbral**, y eso hay que discutirlo.
- **Población sin acceso.** El 14,3 % de la población (≈ 500 000 personas) vive en barrios sin ningún centro a 1500 m a pie del centroide.
- **H1 · El centroide del barrio como punto de demanda falla en barrios grandes.**
  - **Barrios afectados:** Casa de Campo (13 530 hab.), El Goloso, Ciudad Universitaria, El Pardo…
  - **El problema:** el centroide cae en zonas casi vacías (parques, campus, monte), lejos de donde vive la gente. Esos barrios aparecen sin acceso aunque parte de su población tenga un centro cerca.
  - **El efecto inverso:** la propiedad de conservación (sección 1.3) no se cumple del todo. Con 1500 m solo se reparten 118 de los 130 centros, porque 12 no tienen ningún centroide a su alcance y su oferta «se pierde».
  - **Solución prevista:** usar **secciones censales** (unas 2 400 en Madrid) o centroides ponderados por población. Esto resuelve la pregunta abierta 4 y sube su prioridad.

---

## Preguntas abiertas

1. **Asignación administrativa frente a libre elección.** En Madrid, cada residente tiene asignado un centro de salud según su *zona básica de salud*. El 2SFCA supone que la población puede ir a cualquier centro dentro del umbral. Hay que decidir si se modela el acceso «potencial» (2SFCA), el «real» (por asignación) o los dos y se comparan; compararlos podría ser una aportación interesante.
2. **Capacidad $S_j$:** ¿hay datos de profesionales o consultas por centro, o se toma $S_j = 1$?
3. **Umbral $d_0$:** ¿qué distancia o tiempo (a pie o en transporte público)? Habrá que justificarlo con bibliografía o normativa y hacer un análisis de sensibilidad.
4. **Punto representativo de la zona:** ¿centroide geométrico o ponderado por población?
5. **Efecto borde:** los residentes de la periferia pueden usar recursos de municipios vecinos. ¿Se incluyen los recursos cercanos fuera del término municipal?
6. **Demanda ponderada:** ¿población total o ponderada por edad según el tipo de recurso?
7. **Candidatos para la optimización:** ¿solares municipales reales, una rejilla regular o los centroides de las zonas?
8. **Hospitales como recurso aparte.** El prototipo solo incluye atención primaria. Los hospitales se tratarían como un recurso distinto, nunca mezclado con los centros de salud, porque cambian todos los parámetros del modelo:
   - **Umbral $d_0$:** al hospital no se va andando; habría que medir en tiempo de transporte público (o en coche) y con un umbral mucho mayor.
   - **Capacidad $S_j$:** con $S_j = 1$ un gran hospital contaría igual que un centro de salud; lo natural es usar camas.
   - **Solo públicos:** la fuente municipal mezcla hospitales públicos y privados; hay que filtrarlos con otra fuente (ver `datos.md`).
   - **Asignación por área:** cada zona tiene un hospital de referencia, así que la pregunta 1 (acceso potencial frente a real) pesa todavía más.

   Comparar los mapas de primaria y de hospitales (barrios bien servidos en uno y mal en el otro) podría ser un apartado de la memoria. Prioridad: después de resolver H1, que afecta a cualquier recurso.

---

## Referencias (por verificar)

- Anselin, L. (1995). Local indicators of spatial association—LISA. *Geographical Analysis*.
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*.
- Dai, D. (2010). Black residential segregation, disparities in spatial access to health care facilities, and late-stage breast cancer diagnosis in metropolitan Detroit. *Health & Place*.
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*.
- Luo, W. y Wang, F. (2003). Measures of spatial accessibility to health care in a GIS environment. *Environment and Planning B*.
- Luo, W. y Qi, Y. (2009). An enhanced two-step floating catchment area (E2SFCA) method for measuring spatial accessibility to primary care physicians. *Health & Place*.
- Moran, P. A. P. (1950). Notes on continuous stochastic phenomena. *Biometrika*.
- ReVelle, C. y Swain, R. (1970). Central facilities location. *Geographical Analysis*.
