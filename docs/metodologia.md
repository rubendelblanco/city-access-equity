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
| $S_j$ | capacidad de la oferta $j$ (sección 1.5; 1 si no hay dato de capacidad) |
| $d_{ij}$ | distancia o tiempo por la red viaria entre $i$ y $j$ |
| $d_0$ | umbral de captación (distancia o tiempo máximo razonable) |
| $W(d)$ | función de decaimiento con la distancia, $W(d) \in [0,1]$ |

Las zonas de demanda $i$ son **secciones censales**, y su punto representativo es su centroide. Los resultados por barrio se obtienen agregando las secciones (sección 1.4).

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

### 1.4 Unidad de demanda y agregación a barrio

Cada zona se reduce a un único punto, así que el modelo supone que toda su población vive en él. Si la zona es grande y su población está repartida de forma desigual, ese punto puede caer lejos de donde vive la gente (hallazgo H1). Para que el error sea pequeño, la demanda se calcula en **secciones censales**, que son unidades pequeñas (unos 1 400 habitantes de mediana en Madrid) y encajan exactamente dentro de los barrios.

El 2SFCA (secciones 1.1 y 1.2) se calcula con las secciones como zonas $i$. Para un barrio $b$, formado por el conjunto de secciones $I_b$, la accesibilidad es la **media de sus secciones ponderada por población**:

$$A_b = \frac{\sum_{i \in I_b} P_i A_i}{P_b}, \qquad P_b = \sum_{i \in I_b} P_i$$

Con esta definición la conservación (sección 1.3) también se cumple por barrios, porque $\sum_b P_b A_b = \sum_i P_i A_i = \sum_j S_j$.

La población «sin acceso» se cuenta por secciones: la de las secciones con $A_i = 0$. El índice de Gini (sección 2.1) se calcula en los dos niveles, y no tiene por qué coincidir: depende de la unidad elegida (el llamado problema de la unidad espacial modificable, MAUP). La sección censal es el nivel de referencia; el barrio sirve para presentar y comparar resultados.


### 1.5 Capacidad de la oferta

Para los centros de salud, la capacidad es el **número de plazas de medicina de familia y de pediatría** de la plantilla orgánica del SERMAS ([D17](decisiones.md#d17)):

$$S_j = M_j + Q_j$$

donde $M_j$ son las plazas de medicina de familia y $Q_j$ las de pediatría del centro $j$. Con esta definición, $A_i$ pasa a medirse en **médicos por cada 10 000 habitantes** en lugar de centros.

- **Plazas dotadas, no ocupadas.** La plantilla recoge los puestos previstos, no los cubiertos. Se supone que en la ciudad de Madrid las vacantes son pocas, porque se concentran más en municipios pequeños y zonas rurales.
- **Enfermería** no entra en $S_j$: se guarda aparte por si se quiere un indicador propio.
- **Adultos y niños.** Médicos de familia y pediatras atienden a poblaciones distintas, pero aquí se suman frente a la población total. Separarlos (pediatras frente a menores de 14 años, médicos de familia frente al resto) daría dos índices más precisos; queda como mejora.
- **Escala.** Multiplicar todas las $S_j$ por una constante multiplica todas las $A_i$ por esa constante. Por eso el Gini y el I de Moran solo cambian por las diferencias *relativas* de tamaño entre centros, no por las unidades.
- **Actividad como validación, no como capacidad.** El Observatorio de Resultados del SERMAS publica consultas y presión asistencial por centro. Con ellas se puede estimar la actividad realmente ejercida (consultas ÷ presión = profesionales-día efectivos). No se usa como $S_j$ porque depende de la propia demanda: un centro con más pacientes hace más consultas. Sí sirve para contrastar el modelo, igual que la **población asignada** de cada centro, que se puede comparar con la demanda que le atribuye el 2SFCA ($\sum_k P_k W(d_{kj})$).

---

## 2. Desigualdad

### 2.1 Índice de Gini ponderado por población

$$G = \frac{\sum_i \sum_k P_i P_k \, |A_i - A_k|}{2 \, P^2 \, \bar{A}}, \qquad P = \sum_i P_i, \quad \bar{A} = \frac{\sum_i P_i A_i}{P}$$

Se acompaña de la **curva de Lorenz** correspondiente.

### 2.2 Autocorrelación espacial

Se calcula sobre $A_i$ en los dos niveles (secciones y barrios) y para cada indicador. Notación: $n$ es el número de zonas, $\bar{A} = \frac{1}{n}\sum_i A_i$ es la media **sin ponderar** y $z_i = A_i - \bar{A}$. A diferencia del Gini, cada zona cuenta lo mismo; es la definición estándar y, con secciones de población parecida, la diferencia es pequeña.

**Matriz de pesos espaciales** ([D16](decisiones.md#d16)). Contigüidad *queen*: $c_{ik} = 1$ si las zonas $i \ne k$ comparten al menos un punto de su frontera, y $0$ en otro caso ($c_{ii} = 0$). Se estandariza por filas:

$$w_{ik} = \frac{c_{ik}}{\sum_l c_{il}}, \qquad \text{de modo que } \sum_k w_{ik} = 1 \text{ y } S_0 = \sum_i \sum_k w_{ik} = n$$

Así, $\sum_k w_{ik} z_k$ es la media de los vecinos de $i$ (el *retardo espacial*).

**I de Moran global** (Moran, 1950):

$$I = \frac{n}{S_0} \cdot \frac{\sum_i \sum_k w_{ik}\, z_i z_k}{\sum_i z_i^2}$$

$I > 0$ indica que zonas parecidas tienden a ser vecinas (agrupación); $I < 0$, que se alternan; su valor esperado sin autocorrelación es $-1/(n-1)$.

**LISA** (Anselin, 1995), el I de Moran local de cada zona:

$$I_i = \frac{z_i}{m_2} \sum_k w_{ik} z_k, \qquad m_2 = \frac{1}{n}\sum_i z_i^2$$

Con pesos estandarizados por filas se cumple $\sum_i I_i = n \cdot I$, lo que sirve como comprobación automática.

**Significación por permutaciones**, con $R = 999$ permutaciones y semilla fija para que el resultado sea reproducible:
- *Global:* se recalcula $I$ permutando al azar los valores entre todas las zonas.
- *Local (permutación condicional):* se fija $z_i$ y se asignan a los vecinos de $i$ valores tomados al azar, sin reemplazo, de las otras $n-1$ zonas.
- *Pseudo p-valor:* sea $M$ el número de permutaciones con un valor mayor o igual que el observado. Si $M > R/2$, se toma $M \leftarrow R - M$ (es decir, se cuenta en la cola del lado en que cae el valor observado). Entonces $p = (M + 1)/(R + 1)$.

**Clasificación LISA**, con nivel de significación $\alpha = 0{,}05$. Una zona con $p \le \alpha$ se clasifica según el signo de $z_i$ y de su retardo $\sum_k w_{ik} z_k$:

| | Retardo > 0 | Retardo < 0 |
|---|---|---|
| $z_i > 0$ | alto-alto (zona bien servida rodeada de zonas bien servidas) | alto-bajo (islote bien servido) |
| $z_i < 0$ | bajo-alto (islote mal servido) | bajo-bajo (bolsa de mal acceso) |

Las zonas con $p > \alpha$ quedan como no significativas. Con miles de contrastes simultáneos habrá falsos positivos (con $\alpha = 0{,}05$, del orden del 5 %); una corrección por comparaciones múltiples (Bonferroni o FDR) queda como mejora posible.

**Análisis de robustez frente a valores atípicos** ([D18](decisiones.md#d18)). El I depende de $z_i^2$, así que una sola zona muy alejada de la media puede dominar el resultado (pregunta abierta 9). Para cada nivel e indicador se calculan además:

- **Influencia máxima:** la mayor cuota de una zona en el denominador,
  $$\max_i \frac{z_i^2}{\sum_k z_k^2}$$
  Si es grande (por ejemplo, más del 10 %), esa zona sola puede mover el I y hay que mirarla.
- **I de Moran sobre $\log(1 + A_i)$:** la misma fórmula y el mismo contraste por permutaciones, aplicados a $A_i' = \ln(1 + A_i)$ en lugar de $A_i$. El logaritmo comprime los valores altos y reduce el peso de los atípicos; el $1 +$ permite incluir las zonas con $A_i = 0$. La base del logaritmo no importa, porque cambiarla multiplica todos los $A_i'$ por una constante y el I no cambia. Las unidades de $A_i$ sí importan: el resultado depende de ellas, y se fijan en las del indicador (médicos por cada 10 000 habitantes, sección 1.5).

El resultado principal sigue siendo el I sobre $A_i$. Si el I sobre $\log(1 + A_i)$ tiene el mismo signo y una magnitud parecida, la conclusión es robusta; si no, hay que explicar la discrepancia. LISA se calcula solo sobre $A_i$.

### 2.3 Relación con la renta

Correlación (y, posiblemente, regresión espacial) entre $A_i$ y la renta media de la zona $i$.

### 2.4 Acceso por grupos de población (siguiente paso)

El Gini y el LISA dicen *cuánto* y *dónde* es desigual el acceso, pero no *a quién* le toca el peor. Para un grupo $g$ (mayores de 65 años, menores de 15, población extranjera…), con $P_{ig}$ personas del grupo en la sección $i$, su **acceso medio** es:

$$\bar{A}_g = \frac{\sum_i P_{ig} A_i}{\sum_i P_{ig}}$$

Se compara con el del resto de la población, o con el de toda la ciudad ($\bar{A} = \sum_i P_i A_i / \sum_i P_i$), mediante el cociente $\bar{A}_g / \bar{A}$: si es menor que 1, el grupo vive, en promedio, en zonas peor servidas. También se puede calcular qué parte del grupo vive en secciones bajo-bajo o sin acceso, y compararla con la parte de la población total.

- **Datos:** el padrón por sección ya trae la edad y la nacionalidad (`datos.md`), así que no hace falta ninguna fuente nueva.
- **Relación con la pregunta abierta 6:** allí la edad pondera la *demanda* (los mayores usan más el centro de salud); aquí sirve para *repartir* el resultado entre grupos. Son dos usos distintos y compatibles.
- Es una medida próxima a los índices de exposición de la literatura sobre segregación (paquete `segregation` de PySAL), aplicada al acceso en lugar de a la composición de los vecindarios.

### 2.5 Posible extensión: regionalización

Agrupar secciones contiguas en regiones homogéneas en acceso, con algoritmos como SKATER o max-p (paquete `spopt` de PySAL). Las regiones resultantes no dependerían de los límites administrativos, lo que da una respuesta al problema de la unidad espacial (MAUP, sección 1.4). Queda como trabajo futuro: es interesante, pero no es central para el TFG.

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
- **Validación:** el paquete `spopt` de PySAL implementa la p-mediana y el MCLP. Igual que con Moran y LISA (sección 2.2), la implementación propia se contrastará con él en un entorno aparte, sin añadirlo como dependencia del proyecto.

### 3.4 Posible extensión
Optimizar directamente un objetivo de **equidad** (por ejemplo, minimizar el Gini o maximizar la accesibilidad mínima), que es no lineal. Encaja bien con la parte de heurísticas.

---

## Hallazgos del prototipo (centros de salud, Madrid)

Resultados preliminares con los parámetros de [D14](decisiones.md#d14). Sirven para orientar el trabajo, no como conclusiones.

### Con capacidad real (2026-11-22, [D17](decisiones.md#d17))

129 centros con 2 366 médicos (medicina de familia y pediatría; entre 3 y 43 por centro, mediana 17). $A_i$ se mide en médicos por cada 10 000 habitantes.

| Indicador | Gini por sección | Gini por barrio | I de Moran por sección | I de Moran por barrio | Población sin acceso |
|---|---|---|---|---|---|
| Gaussiano, 1000 m | 0,487 | 0,207 | 0,547 | −0,125 ($p = 0{,}01$) | 20,9 % |
| Gaussiano, 1500 m | 0,293 | 0,160 | 0,680 | −0,035 ($p = 0{,}29$) | 7,6 % |
| Gaussiano, 2000 m | 0,200 | 0,133 | 0,726 | 0,041 ($p = 0{,}15$) | 5,0 % |
| Binario, 1500 m | 0,255 | 0,145 | 0,574 | 0,047 ($p = 0{,}14$) | 7,6 % |

- **Cambia el orden de las zonas, no solo la escala.** La correlación de rangos (Spearman) con los resultados de $S_j = 1$ es 0,78 por sección y 0,67 por barrio. Los centros grandes ganan peso, y los barrios servidos por centros pequeños bajan.
- **Desaparece el atípico de El Pardo.** Su centro tiene solo 3 médicos, así que su sección ya no es extrema: ninguna zona concentra más del 1,3 % de $\sum_i z_i^2$ por sección (antes, el 42 %) ni del 6,6 % por barrio (antes, el 70 %). El I de Moran por sección sube a 0,68 y por barrio deja de ser significativamente negativo. Casi todo el problema de la pregunta abierta 9 venía de suponer $S_j = 1$.
- **Robustez del I de Moran ([D18](decisiones.md#d18)), sobre $\ln(1 + A_i)$:**
  - **Por sección, robusto.** Con los seis indicadores el I sobre el logaritmo es parecido al principal y algo mayor (gaussiano con 1500 m: 0,688 frente a 0,680; en general, entre 0,54 y 0,74 frente a entre 0,50 y 0,73), siempre con $p = 0{,}001$. La influencia máxima no pasa del 6,3 %. La agrupación por sección es un resultado sólido.
  - **Por barrio, no hay autocorrelación.** Los dos únicos I significativos, negativos y con umbral de 1000 m (gaussiano: $-0{,}125$, $p = 0{,}01$; binario: $-0{,}084$, $p = 0{,}048$), dejan de serlo sobre el logaritmo ($p = 0{,}10$ y $p = 0{,}39$). No deben presentarse como hallazgo: con 131 barrios y una zona que aporta hasta el 8,7 % de la varianza, dependen de unos pocos valores extremos.
  - **Limitación del logaritmo**, vista en los tests: atenúa un atípico moderado, pero no uno enorme. Si una zona vale cien veces más que las demás, sigue dominando después del logaritmo. Por eso se acompaña de la influencia máxima, que avisa en cualquier caso.
- **La conservación se sigue cumpliendo:** se reparten los 2 366 médicos con los tres umbrales.
- **La población sin acceso no cambia**, como era de esperar: depende de la distancia, no de la capacidad.
- **Salamanca empeora en términos relativos:** su acceso mediano por sección (5,8 médicos por 10 000 habitantes) queda por debajo del de la ciudad (6,9), y las secciones bajo-bajo pasan de 13 a 26 de 124. La explicación de la capacidad (ver el hallazgo de Salamanca más abajo) no se confirma: sus centros no son especialmente grandes para la población que atienden. Gana peso la de la demanda real (seguro privado), que habrá que contrastar con la renta y con la población asignada del Observatorio.
- **Centro duplicado corregido.** El fichero municipal traía dos veces el centro de Ventura Rodríguez (misma dirección), y uno de los registros, sin barrio, estaba geolocalizado a 9 km. Hasta ahora contaba como dos centros (130); ahora son 129. Los resultados anteriores de este documento lo incluyen.

### Con secciones censales y $S_j = 1$ (2026-11-21, [D15](decisiones.md#d15))

Padrón a 1 de octubre de 2026 (3 535 865 habitantes), 2 462 secciones y 130 centros.

| Indicador | Gini por sección | Gini por barrio | Población sin acceso | Oferta repartida |
|---|---|---|---|---|
| Gaussiano, 1000 m | 0,490 | 0,233 | 20,9 % | 130 de 130 |
| Gaussiano, 1500 m | 0,312 | 0,190 | 7,6 % | 130 de 130 |
| Gaussiano, 2000 m | 0,227 | 0,164 | 5,0 % | 130 de 130 |
| Binario, 1500 m | 0,277 | 0,175 | 7,6 % | 130 de 130 |

- **H1 resuelto.** La conservación (sección 1.3) se cumple con los tres umbrales: se reparte toda la oferta. De los 21 barrios que salían sin acceso con el centroide, 15 dejan de estarlo. Casa de Campo pasa de 0 a 0,75 centros por 10 000 habitantes: 11 de sus 12 secciones tienen un centro a menos de 1 500 m. Siguen sin acceso 6 barrios periféricos (El Cañaveral, El Goloso, Valdemarín, Palomas, El Plantío y Aeropuerto).
- **La población sin acceso baja a la mitad** (del 14,3 % al 7,6 % con 1500 m). Buena parte de la cifra anterior era un artefacto del centroide, no un problema real de acceso.
- **El Gini depende de la unidad (MAUP).** Por barrio sale mucho más bajo que por sección (0,190 frente a 0,312), porque la media de cada barrio compensa sus secciones bien y mal servidas. Las dos cifras miden cosas distintas y hay que presentarlas juntas. La sensibilidad al umbral se mantiene.
- **Red frente a línea recta.** Para los pares sección–centro a menos de 2 km en línea recta, la distancia a pie es, en mediana, 1,30 veces la distancia en línea recta. Hasta el centro más cercano, 1,40 (percentil 5: 1,16; percentil 95: 2,32). Justifica [D3](decisiones.md#d3). La cifra de 1,26 que se dio el 2026-11-19 no indicaba sobre qué pares se calculó y no se ha podido reproducir; queda sustituida por estas.
- **Autocorrelación espacial ([D16](decisiones.md#d16)), gaussiano con 1500 m.**
  - **Por sección:** agrupación clara, con $I = 0{,}389$ ($p = 0{,}001$; esperado $\approx 0$). LISA marca 475 secciones bajo-bajo (bolsas de mal acceso, sobre todo en la periferia) y 362 alto-alto. Los demás indicadores dan resultados parecidos ($I$ entre 0,30 y 0,42).
  - **Por barrio:** sale negativo ($I = -0{,}123$, $p = 0{,}003$), pero **es un artefacto de un valor atípico**. El barrio de El Pardo (un pueblo aislado en el monte con su propio centro y 3 485 habitantes) concentra el 70 % de $\sum_i z_i^2$, y sus vecinos tienen acceso nulo. Sin El Pardo, $I = +0{,}094$; calculado sobre los rangos, $I = 0{,}052$ ($p = 0{,}12$, no significativo). Conclusión: por barrio no hay una autocorrelación robusta, porque la media del barrio diluye las bolsas que sí aparecen por sección.
  - **El mismo atípico por sección:** la sección del pueblo de El Pardo tiene $A_i = 8{,}78$ (la mediana es 0,39) y concentra el 42 % de $\sum_i z_i^2$. Aun así, el resultado por sección es robusto: sobre los rangos, $I = 0{,}73$. Ver la pregunta abierta 9.
  - **Validación:** el I global y la matriz de pesos coinciden exactamente con PySAL (`esda` y `libpysal`). El I local de `esda` difiere en un factor $(n-1)/n$, porque usa la varianza muestral; aquí se sigue la fórmula de Anselin con $m_2 = \frac{1}{n}\sum_i z_i^2$. Las clasificaciones coinciden en el 97,7 % de las zonas; la diferencia se debe a que las permutaciones aleatorias son distintas.
- **Salamanca: barrios de renta alta con secciones de acceso bajo.** Llama la atención que salgan bolsas bajo-bajo en el distrito de Salamanca, pero son pocas: 13 de sus 124 secciones. En conjunto, el distrito tiene un acceso mediano algo superior al de la ciudad (0,41 frente a 0,39) y el centro más cercano a la misma distancia (unos 660 m). Las secciones bajas se explican por tres limitaciones del modelo, que conviene discutir en la memoria:
  - **Densidad:** unos 27 000 hab./km², casi cinco veces la media de la ciudad. El 2SFCA mide la oferta por habitante que compite por ella, no la cercanía, así que un centro cercano pero muy compartido da un valor bajo.
  - **Capacidad:** con $S_j = 1$, los centros grandes de las zonas densas cuentan igual que los pequeños (pregunta abierta 2). *Con la capacidad real no se confirma: ver «Con capacidad real».*
  - **Demanda real:** el modelo supone que toda la población usa la sanidad pública. En zonas de renta alta, el uso de seguros privados reduce la demanda efectiva, así que el acceso real probablemente es mejor de lo que indica el índice. El cruce con la renta (sección 2.3) permitiría contrastarlo.
- **Error corregido en las distancias.** Cuando dos calles unían los mismos dos nodos de la red, sus longitudes se sumaban en lugar de tomar la más corta. Afectaba poco: en las distancias entre barrios y centros, la mediana cambia un 0,03 %, el percentil 95 un 1,4 % y el peor caso un 19 %. Hay un test que lo cubre.

### Con centroides de barrio (2026-11-19, superado)

- **Desigualdad.** Gini ponderado de 0,344 (gaussiano, 1500 m). Baja a 0,289 con 2000 m y sube a 0,50 con 1000 m: el resultado es **muy sensible al umbral**, y eso hay que discutirlo.
- **Población sin acceso.** El 14,3 % de la población (≈ 500 000 personas) vive en barrios sin ningún centro a 1500 m a pie del centroide.
- **H1 · El centroide del barrio como punto de demanda falla en barrios grandes.**
  - **Barrios afectados:** Casa de Campo (13 530 hab.), El Goloso, Ciudad Universitaria, El Pardo…
  - **El problema:** el centroide cae en zonas casi vacías (parques, campus, monte), lejos de donde vive la gente. Esos barrios aparecen sin acceso aunque parte de su población tenga un centro cerca.
  - **El efecto inverso:** la propiedad de conservación (sección 1.3) no se cumple del todo. Con 1500 m solo se reparten 118 de los 130 centros, porque 12 no tienen ningún centroide a su alcance y su oferta «se pierde».
  - **Solución:** usar **secciones censales** como puntos de demanda ([D15](decisiones.md#d15)). Resultados en el apartado anterior.

---

## Preguntas abiertas

1. **Asignación administrativa frente a libre elección.** En Madrid, cada residente tiene asignado un centro de salud según su *zona básica de salud*. El 2SFCA supone que la población puede ir a cualquier centro dentro del umbral. Hay que decidir si se modela el acceso «potencial» (2SFCA), el «real» (por asignación) o los dos y se comparan; compararlos podría ser una aportación interesante.
2. ~~**Capacidad $S_j$:** ¿hay datos de profesionales o consultas por centro, o se toma $S_j = 1$?~~ **Resuelta:** plazas de medicina de familia y pediatría de la plantilla orgánica (sección 1.5 y [D17](decisiones.md#d17)).
3. **Umbral $d_0$:** ¿qué distancia o tiempo (a pie o en transporte público)? Habrá que justificarlo con bibliografía o normativa y hacer un análisis de sensibilidad.
4. ~~**Punto representativo de la zona:** ¿centroide geométrico o ponderado por población?~~ **Resuelta:** demanda en secciones censales y agregación a barrio (sección 1.4 y [D15](decisiones.md#d15)).
5. **Efecto borde:** los residentes de la periferia pueden usar recursos de municipios vecinos. ¿Se incluyen los recursos cercanos fuera del término municipal?
6. **Demanda ponderada:** ¿población total o ponderada por edad según el tipo de recurso?
7. **Candidatos para la optimización:** ¿solares municipales reales, una rejilla regular o los centroides de las zonas?
8. **Hospitales como recurso aparte.** El prototipo solo incluye atención primaria. Los hospitales se tratarían como un recurso distinto, nunca mezclado con los centros de salud, porque cambian todos los parámetros del modelo:
   - **Umbral $d_0$:** al hospital no se va andando; habría que medir en tiempo de transporte público (o en coche) y con un umbral mucho mayor.
   - **Capacidad $S_j$:** con $S_j = 1$ un gran hospital contaría igual que un centro de salud; lo natural es usar camas.
   - **Solo públicos:** la fuente municipal mezcla hospitales públicos y privados; hay que filtrarlos con otra fuente (ver `datos.md`).
   - **Asignación por área:** cada zona tiene un hospital de referencia, así que la pregunta 1 (acceso potencial frente a real) pesa todavía más.

   Comparar los mapas de primaria y de hospitales (barrios bien servidos en uno y mal en el otro) podría ser un apartado de la memoria. Prioridad: después de resolver H1, que afecta a cualquier recurso.
9. **Valores atípicos en el I de Moran** (en parte resuelta: [D18](decisiones.md#d18)). El I de Moran depende de $z_i^2$, así que una sola zona extrema (El Pardo) puede cambiarle el signo. Opciones: calcularlo también sobre rangos o sobre $\log(1 + A_i)$ como análisis de robustez, o tratar aparte las zonas aisladas con poca población. Habría que decidir qué se presenta como resultado principal. *Con la capacidad real ([D17](decisiones.md#d17)) el atípico de El Pardo desaparece y ninguna zona pesa más del 6,6 %, así que la pregunta pierde urgencia. El análisis de robustez sobre $\log(1 + A_i)$ y la influencia máxima ya se calculan (sección 2.2); quedan los rangos y decidir qué se presenta en la memoria.*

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
