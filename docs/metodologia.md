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
- **Actividad como validación, no como capacidad.** El Observatorio de Resultados del SERMAS publica consultas y presión asistencial por centro. Con ellas se puede estimar la actividad realmente ejercida (consultas ÷ presión = profesionales-día efectivos). No se usa como $S_j$ porque depende de la propia demanda: un centro con más pacientes hace más consultas. Sí sirve para contrastar el modelo, igual que la **población asignada** de cada centro, que se puede comparar con la demanda que le atribuye el 2SFCA ($\sum_k P_k W(d_{kj})$). Ver la sección 1.6.

### 1.6 Validación con la población asignada

Los modelos de accesibilidad suponen que cada centro atiende a la población que tiene alrededor, pesada por la distancia. En la realidad, cada persona tiene asignado un centro (por su zona básica de salud), y el SERMAS publica cuántas personas tiene asignadas cada centro ([D19](decisiones.md#d19)). Comparar las dos cosas indica si un modelo reparte la demanda de forma realista. Se validan **el 2SFCA y el 3SFCA** (sección 1.7), con todos sus umbrales y decaimientos, frente a la misma referencia y con las mismas métricas, de modo que también se pueden comparar entre sí.

**Lo que dice cada modelo.** La demanda que «ve» el centro $j$ es el denominador del paso 1, y su cociente oferta-demanda es $R_j = S_j / D_j$:

$$D_j^{\text{2SFCA}} = \sum_k P_k\, W(d_{kj}) \quad \text{(secciones 1.1 y 1.2)}, \qquad D_j^{\text{3SFCA}} = \sum_k G_{kj}\, P_k\, W(d_{kj}) \quad \text{(sección 1.7)}$$

**La referencia.** $N_j$ es la población asignada al centro $j$ (suma de los tramos de edad del Observatorio de Resultados: 0–2, 3–6, 7–13, 14–64 y 65 o más años). Su cociente real es $S_j / N_j$, los médicos por persona asignada.

**Problema de escala.** En el 2SFCA las áreas de captación se solapan: una persona con dos centros a su alcance cuenta en los dos, así que $\sum_j D_j$ es mayor que la población. En el 3SFCA la población se reparte, pero $\sum_j D_j$ tampoco coincide con ella, porque $W$ entra dos veces. En cambio, la asignación real reparte a cada persona en un solo centro. Por eso se compara la *forma* y no los valores absolutos:

- **Correlación de rangos (Spearman)** entre $D_j$ y $N_j$: ¿los centros a los que el modelo atribuye más demanda son los que más población tienen asignada? Es la comprobación principal.
- **Correlación de rangos entre $R_j$ y $S_j / N_j$:** es la cantidad que pasa al paso 2 y, por tanto, a $A_i$. Hay que leerla con cuidado: las dos llevan $S_j$ en el numerador, lo que infla algo la correlación.
- **Error relativo típico.** Se reescala la demanda del modelo para que sume lo mismo que la asignada, $\tilde{D}_j = D_j \sum_l N_l / \sum_l D_l$, y se calcula la mediana de $|\ln(\tilde{D}_j / N_j)|$. Con $e^{x} - 1$ se lee como un error relativo (por ejemplo, $0{,}2$ equivale a un 22 %). Permite comparar umbrales y decaimientos entre sí: la correlación de rangos puede variar poco y esta cifra no.

**Referencia mínima.** Para saber si el 2SFCA aporta algo, se compara también con la regla más simple: asignar cada sección entera a su centro más cercano por la red,

$$\hat{N}_j = \sum_{k \,:\, j = \arg\min_l d_{kl}} P_k$$

Esta regla sí reparte a cada persona en un solo centro, así que sus valores se comparan directamente con $N_j$. Si el 2SFCA no se acerca a ella, la estructura de captación del modelo no refleja la asignación real.

**Limitaciones de la comparación:**
- $N_j$ son tarjetas sanitarias, no padrón: incluye a personas de municipios vecinos asignadas a centros de la ciudad y excluye a vecinos de la ciudad asignados fuera (efecto borde, pregunta abierta 5).
- Las fechas no coinciden: la población asignada es la media o el corte del año del Observatorio, y el padrón es mensual.
- Se excluyen los centros sin dato en el Observatorio.
- No se calibra nada automáticamente: el resultado informa la elección del umbral (pregunta abierta 3), pero no la fija.

### 1.7 3SFCA: competencia entre centros (Wan, Zou y Sternberg, 2012)

**Problema que resuelve.** En el 2SFCA, una persona con varios centros a su alcance cuenta entera en todos ellos, así que la demanda se infla donde los centros están juntos. La validación (sección 1.6) muestra que, por eso, la demanda del 2SFCA no se parece a la población asignada real. El 3SFCA **reparte** a cada persona entre los centros que tiene a su alcance, dando más peso a los más cercanos ([D20](decisiones.md#d20)).

**Paso 0: peso de selección.** Para cada zona $k$ y centro $j$, la parte de la población de $k$ que elige $j$:

$$G_{kj} = \frac{W(d_{kj})}{\sum_{l} W(d_{kl})}$$

Si la zona no tiene ningún centro a su alcance (todos los $W(d_{kl}) = 0$), se toma $G_{kj} = 0$. En otro caso, $\sum_j G_{kj} = 1$: la población se reparte, no se multiplica. Con el decaimiento binario, $G_{kj} = 1/n_k$, donde $n_k$ es el número de centros a menos de $d_0$; con el gaussiano, el centro más cercano se lleva la parte mayor. Es un modelo gravitatorio en forma de probabilidad, como el de Huff, con $W$ como atracción y sin tener en cuenta el tamaño del centro.

**Pasos 1 y 2**, como en la sección 1.2 pero multiplicando por $G$:

$$R_j = \frac{S_j}{D_j}, \qquad D_j = \sum_k G_{kj}\, P_k\, W(d_{kj}), \qquad A_i = \sum_j G_{ij}\, R_j\, W(d_{ij})$$

Un centro sin demanda a su alcance ($D_j = 0$) recibe $R_j = 0$, igual que en el 2SFCA.

**Conservación.** Se sigue cumpliendo, y sirve igual como test:

$$\sum_i P_i A_i = \sum_j R_j \sum_i P_i\, G_{ij}\, W(d_{ij}) = \sum_j R_j\, D_j = \sum_{j \,:\, D_j > 0} S_j$$

**Qué cambia en la interpretación.** $A_i$ sigue midiéndose en médicos por cada 10 000 habitantes, y la población sin acceso es la misma (depende solo de la distancia). Cambia el reparto: las zonas con muchos centros cerca ya no se benefician de contar varias veces, y los centros de la periferia, que atienden a áreas extensas sin competencia, dejan de parecer infrautilizados.

**Límites:**
- $G_{kj}$ multiplica a $W$ en los dos pasos, así que la distancia pesa dos veces: en elegir el centro y en llegar a él. Es la formulación original. La alternativa con el modelo de Huff (Luo, 2014) reparte la demanda con $G$ solo una vez; en la exploración (sección de hallazgos) daba una validación casi igual.
- El tamaño del centro no influye en la elección: un centro grande no atrae más que uno pequeño a la misma distancia. Es razonable para la atención primaria, donde cada persona tiene asignado su centro, pero no lo sería para hospitales.
- Supone que la gente elige el centro según la distancia. En la realidad se asigna por zona básica de salud, que se parece a la cercanía, pero no es lo mismo.

Las dos versiones se calculan siempre. El **3SFCA es el indicador principal**, y el 2SFCA se mantiene como comparación.

### 1.8 Acceso según la asignación oficial

El 2SFCA y el 3SFCA miden el acceso **potencial**: lo que habría si cada persona pudiera usar los centros que tiene cerca. En la realidad, cada persona tiene asignado el centro de su zona básica de salud. Este indicador mide el acceso que da esa asignación, usando la tabla zona–centro de [D21](decisiones.md#d21). No tiene umbral, decaimiento ni ningún otro parámetro.

**Asignación de cada sección.** Cada sección censal $i$ pertenece a la zona básica que contiene su punto representativo (un punto interior del polígono). Las zonas y los centros se enlazan según la tabla, en la que una zona puede tener varios centros y un centro varias zonas.

**Grupos.** Si dos centros comparten una zona, o un centro atiende a dos zonas, su población y sus médicos no se pueden separar con los datos disponibles. Por eso se forman **grupos**: las componentes conexas del grafo bipartito que une zonas y centros. Casi todos los grupos son una zona con su centro; algunos reúnen dos o tres de cada.

**Indicador.** Para una sección $i$ del grupo $g(i)$:

$$A_i^{\text{oficial}} = \frac{\sum_{j \in g(i)} S_j}{\sum_{k \in g(i)} P_k}$$

Son los médicos del grupo por habitante del grupo: todas las secciones de un grupo tienen el mismo valor. La oferta se conserva, como en las secciones 1.3 y 1.7: $\sum_i P_i A_i^{\text{oficial}} = \sum_j S_j$.

**Zonas sin resolver** (1,1 % de la población, [D21](decisiones.md#d21)). Sus secciones se asignan al grupo de su centro más cercano por la red. Es una aproximación y se indica en los resultados.

**Distancia al centro asignado.** Para cada sección, $d_i^{\text{asig}}$ es la distancia por la red al más cercano de los centros de su grupo, y $\Delta_i = d_i^{\text{asig}} - \min_j d_{ij}$ es la **distancia de más** que recorre por ir a su centro asignado en lugar de al más cercano. $\Delta_i > 0$ señala secciones a las que la frontera de la zona manda a un centro que no es el más próximo: candidatas a revisar en una reasignación.

**Qué mide y qué no.** Mide la oferta por persona dentro de la organización real, no la cercanía: una sección lejos de su centro tiene el mismo valor que una que está al lado. Por eso se presenta junto a la distancia al centro asignado y al 3SFCA. Como la plantilla se dimensiona según la población asignada ([D19](decisiones.md#d19)), se espera que este indicador varíe poco entre grupos: si es así, la desigualdad de acceso viene de la geografía, no del reparto de médicos.

No se valida contra la población asignada, porque la tabla zona–centro se construyó en parte con ese mismo dato ([D21](decisiones.md#d21)).

### 1.9 Efecto borde: oferta y demanda fuera del municipio ([D24](decisiones.md#d24))

Los vecinos de la periferia pueden ir a centros de los municipios de al lado, y esos centros también atienden a la población de su municipio. Si solo se cuenta lo que hay dentro del término municipal, el acceso de las secciones del borde sale artificialmente bajo, porque falta la oferta de al lado. Y la demanda de los centros del borde sale baja también, porque falta la población de al lado. Es el **efecto borde** (pregunta abierta 5).

**Qué hay que incluir.** Sea $\bar{d} = \max d_0$ el mayor umbral calculado (2000 m). Los resultados se dan solo para las secciones del municipio, pero para calcularlos bien hacen falta tres anillos:

- $A_i$, para una sección $i$ del municipio, usa los centros $j$ con $d_{ij} \le \bar{d}$: **oferta** a menos de $\bar{d}$ del municipio.
- Cada $R_j$ usa la demanda $D_j$, que suma las secciones $k$ con $d_{kj} \le \bar{d}$: **demanda** a menos de $2\bar{d}$ del municipio.
- En el 3SFCA, el peso de selección $G_{kj}$ de esas secciones reparte su población entre *todos* los centros a su alcance: **oferta** a menos de $3\bar{d}$ del municipio.

Así, se incluyen los centros públicos de atención primaria a menos de $3\bar{d} = 6$ km del límite municipal y las secciones censales cuyo punto de demanda (el mismo que se usa para las distancias, sección 1.4) está a menos de $2\bar{d} = 4$ km. Las bandas se miden en línea recta. Como la distancia a pie nunca es menor que la distancia en línea recta, nada que quede fuera puede estar a menos de $\bar{d}$ andando de algo que importe: las bandas son suficientes, no aproximadas. Las fórmulas de las secciones 1.1 a 1.7 no cambian; solo se amplían los conjuntos de secciones y de centros.

**La red peatonal** tiene que cubrir los caminos de hasta $\bar{d}$ entre esos puntos. Todo punto de un camino de longitud $L \le \bar{d}$ está a menos de $L/2$ de uno de sus extremos, así que basta con la red a menos de $3\bar{d} + \bar{d}/2 = 7$ km del municipio.

**Qué se calcula con la ampliación y qué no:**
- **Sí:** los índices de acceso de los dos modelos ($A_i$ de las secciones del municipio), la distancia al centro más cercano (que puede estar en otro municipio) y la validación: la demanda $D_j$ de los centros del municipio incluye ahora a la población de fuera, y se compara con la población asignada solo en los centros del municipio, porque la demanda de los centros de fuera queda truncada por la banda.
- **No:** el indicador oficial (sección 1.8) sigue usando solo las zonas básicas y los centros del municipio. Su distancia de más se mide frente al centro más cercano, esté donde esté: si el más cercano está en otro municipio, ese recorrido de más es real.
- Todas las medidas de desigualdad (sección 2) se calculan solo con las secciones del municipio.

**Conservación.** La propiedad de la sección 1.3 se cumple sobre el conjunto ampliado: $\sum_k P_k A_k = \sum_j S_j$, con $k$ y $j$ en todo el conjunto. Sumada solo sobre el municipio da menos que la plantilla del municipio, porque parte de su oferta la usan vecinos de fuera, y parte de la oferta de fuera la usan los de dentro.

**Datos de fuera.** Los centros salen del registro de centros sanitarios de la Comunidad de Madrid (ubicación) y de la plantilla del SERMAS (médicos); las secciones y su población, del INE (`datos.md`). La población de fuera es de 2024, y la del municipio, del padrón de 2026.

### 1.10 Demanda ponderada por edad ([D27](decisiones.md#d27))

Los modelos anteriores cuentan a cada habitante como una unidad de demanda. Pero no todos van igual al médico: un mayor de 65 años genera unas dos veces más consultas de medicina de familia que un adulto joven. Esta variante sustituye la población de cada sección por su **demanda ponderada por edad**.

**Grupos y frecuentación.** Se usan tres grupos de edad $g$: de 0 a 13 años (los que atiende pediatría), de 14 a 64 y de 65 o más. $f_g$ es el número de consultas al año por persona del grupo. Se estima con el Observatorio de Resultados del SERMAS, que da para cada centro $j$ de la Comunidad su población asignada por tramos de edad, $N_{jg}$, y sus consultas anuales de pediatría, $C_j^{\text{ped}}$, y de medicina de familia, $C_j^{\text{mf}}$:

- **Niños.** Las consultas de pediatría son todas de menores de 14 años, así que $f_{0\text{–}13} = \sum_j C_j^{\text{ped}} / \sum_j N_{j,0\text{–}13}$.
- **Adultos y mayores.** El Observatorio no separa las consultas de medicina de familia por edad. Se estiman por mínimos cuadrados no negativos, sin término independiente, con todos los centros de la Comunidad:

  $$(f_{14\text{–}64},\, f_{65+}) = \arg\min_{f \ge 0} \sum_j \big( C_j^{\text{mf}} - f_{14\text{–}64}\, N_{j,14\text{–}64} - f_{65+}\, N_{j,65+} \big)^2$$

  La frecuentación de cada grupo sale de cómo cambian las consultas entre centros con más o menos mayores.

**Pesos.** Se normalizan para que la demanda total del municipio sea su población:

$$w_g = \frac{f_g}{\bar{f}}, \qquad \bar{f} = \frac{\sum_g f_g P_g}{P}, \qquad \tilde{P}_i = \sum_g w_g\, P_{ig}$$

donde $P_g$ es la población del municipio en el grupo $g$ y $P_{ig}$, la de la sección $i$. Así $\sum_i \tilde{P}_i = P$ en el municipio, y $\tilde{P}_i$ se lee en **habitantes equivalentes**: una sección de mayores tiene más habitantes equivalentes que personas.

**Secciones de fuera del municipio** (sección 1.9). El INE solo da el porcentaje de menores de 18 años, $s_k^{<18}$, y de 65 o más, $s_k^{65+}$. El peso del grupo de menores de 18 años, que mezcla pediatría (0 a 13) y adultos (14 a 17), se toma de la composición del municipio:

$$w_{<18} = \frac{w_{0\text{–}13}\, P_{0\text{–}13} + w_{14\text{–}64}\, P_{14\text{–}17}}{P_{0\text{–}17}}, \qquad \tilde{P}_k = P_k \big( s_k^{<18}\, w_{<18} + (1 - s_k^{<18} - s_k^{65+})\, w_{14\text{–}64} + s_k^{65+}\, w_{65+} \big)$$

**Modelo.** El 3SFCA de la sección 1.7, con $\tilde{P}_k$ en lugar de $P_k$ en la demanda de cada centro:

$$D_j = \sum_k G_{kj}\, \tilde{P}_k\, W(d_{kj}), \qquad R_j = \frac{S_j}{D_j}, \qquad A_i = \sum_j G_{ij}\, R_j\, W(d_{ij})$$

El peso de selección $G$ no cambia, porque depende solo de las distancias. $A_i$ pasa a medirse en **médicos por cada 10 000 habitantes equivalentes**: la oferta disponible por unidad de necesidad. La conservación se cumple con la demanda ponderada: $\sum_i \tilde{P}_i A_i = \sum_j S_j$.

**Qué no cambia.**
- **La población sin acceso:** depende solo de la distancia.
- **Las medidas de desigualdad** (sección 2) se siguen ponderando por **personas**, $P_i$: interesa cómo se reparte el acceso entre la gente, no entre unidades de demanda.
- **La agregación a barrio** (sección 1.4) también pondera por personas. Por eso la conservación solo se cumple por sección, con $\tilde{P}_i$.

**Validación** (sección 1.6). La demanda $D_j$ del modelo se compara con la población asignada ponderada igual, $\tilde{N}_j = \sum_g w_g N_{jg}$.

**Se calcula** para el 3SFCA con todos los umbrales y decaimientos, como un modelo más. El 3SFCA sin ponderar sigue siendo el indicador principal.

**Límites:**
- **Uso, no necesidad.** La frecuentación mide las consultas que se hacen, que dependen también de la oferta y de las costumbres, no solo de la necesidad de salud.
- **Regresión ecológica.** Los pesos de adultos y mayores salen de comparar centros, no personas. Si los centros con más mayores difieren en otras cosas (por ejemplo, en renta y en uso de la sanidad privada), el peso de los mayores lo recoge.
- **Solo tres grupos.** Con tramos más finos (65 a 74 y 75 o más) la regresión no los separa: los tramos varían casi a la par entre centros, y las estimaciones salen inestables.
- **Solo la edad.** No se tienen en cuenta el sexo ni la morbilidad.
- **Oferta conjunta.** Los médicos de familia y los pediatras siguen sumados frente a toda la demanda; separarlos es otra extensión (sección 2.4).

### 1.11 Umbral de captación $d_0$ ([D29](decisiones.md#d29))

$d_0$ es la mayor distancia a la que un centro se considera accesible. No es la distancia ideal a un centro, sino la mayor que se considera razonable recorrer: con el decaimiento gaussiano (sección 1.2), dentro del umbral el peso ya baja con la distancia.

**Umbral principal: 1500 m a pie por la red de calles.** A 4,5 km/h son unos 20 minutos, y unos 25 a 3,6 km/h, un ritmo más propio de personas mayores (la velocidad cómoda al andar baja con la edad; Bohannon y Andrews, 2011). Se calculan también 1000 y 2000 m, con los dos decaimientos, como análisis de sensibilidad.

**Por qué 1500 m.** Ninguna norma fija un umbral para este tipo de modelo. Se apoya en cinco argumentos, de la normativa a los propios datos:

1. **La normativa sanitaria da una cota superior.** El Real Decreto 137/1984 sobre estructuras básicas de salud solo fija un tiempo: en las zonas de varios municipios, el municipio cabecera no debe estar a más de treinta minutos del resto «con los medios habituales de locomoción» (art. 1.3). Está pensado para zonas rurales y para cualquier medio de transporte, así que es una cota generosa. 1500 m a pie quedan por debajo incluso a ritmo lento.
2. **Los estándares urbanísticos marcan la proximidad deseable, no un umbral.** El *Sistema de indicadores y condicionantes para ciudades grandes y medianas* (Agencia de Ecología Urbana de Barcelona, para los ministerios de Medio Ambiente y de Fomento) pide que los centros de salud estén a menos de 600 m (unos 10 minutos). El manual andaluz de estándares urbanísticos para la salud (Madrid Verdugo y Moya Ruano, 2023) recoge el mismo valor, y Gutiérrez Puebla y otros (2002) lo usaron para Madrid. Pero en Madrid solo el 41 % de la población tiene un centro a menos de 600 m. Como umbral, dejaría sin acceso a la mayoría y mediría si se cumple el estándar, no el acceso. Se refleja de otra forma: con el gaussiano de 1500 m, un centro a 600 m pesa 0,80, y uno a 1200 m, 0,30.
3. **El estudio municipal de la ciudad de 15 minutos** (Ayuntamiento de Madrid, 2023) toma 15 minutos como 1,2 km por el trazado real de las calles, con la velocidad media de personas de distintas edades. Según el estudio, el 87,7 % de la población llega a pie a un centro de salud en ese tiempo. Con las distancias de este trabajo sale el 87,2 %: además de dar una referencia de distancia, **valida de forma independiente la red y el cálculo de distancias**. El umbral de 1000 m de la sensibilidad corresponde a esa idea de 15 minutos.
4. **La propia organización del sistema.** Con la asignación oficial (sección 1.8), el 89 % de la población tiene su centro asignado a menos de 1500 m, y el percentil 90 de la distancia es de 1563 m. El sistema ya espera que 9 de cada 10 personas recorran hasta 1,5 km. Un umbral menor declararía sin acceso a gente que va a su centro asignado.
5. **La validación** (sección 1.6, [D19](decisiones.md#d19)) ajusta mejor con 1500 y 2000 m que con 1000 m: con umbrales cortos, los centros pierden demanda que de verdad atienden.

**Por qué no 2000 m**, aunque ajuste algo mejor en la validación (0,61 frente a 0,58): son 27 minutos a 4,5 km/h y más de media hora a ritmo lento, ya en el límite de la normativa. Además, 1500 m ya cubren casi el percentil 90 de la distancia al centro asignado. Las conclusiones cualitativas (dónde falta acceso, quién está peor, signo de la relación con la renta) se mantienen con los tres umbrales, pero las magnitudes cambian (el Gini por sección va de 0,48 con 1000 m a 0,20 con 2000 m), así que se dan siempre los tres.

**A pie, no en transporte público.** Para la atención primaria en ciudad se mide andando: el sistema está organizado para que casi todos tengan su centro a una distancia que se puede recorrer a pie (argumento 4), y el transporte público apenas acorta recorridos de 1 a 2 km. El transporte público queda para los hospitales (pregunta abierta 8).

**Se calcula** en el pipeline: el reparto de la distancia al centro más cercano y al asignado, con estas distancias de referencia, se guarda en el resumen (`distance_profile`).

**Límites:**
- **Distancia, no tiempo.** No se tienen en cuenta pendientes, semáforos ni esperas.
- **Una sola velocidad para todos.** Los tiempos citados son orientativos.
- **No hay datos de cuánto se anda realmente** hasta el centro de salud en Madrid. El argumento 4 mide la distancia al centro asignado, no la que la gente recorre ni el medio que usa.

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

**Significación por permutaciones**, con $R = 999$ permutaciones y semilla fija para que el resultado sea reproducible. Cada indicador usa su propia semilla, derivada de la semilla común y de su nombre, para que sus p-valores no dependan de qué otros indicadores se calculen ni en qué orden:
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

### 2.3 Relación con la renta ([D22](decisiones.md#d22))

El Gini dice *cuánto* varía el acceso, pero no *si* el peor acceso les toca a los que tienen menos renta. Para responderlo se ordena a la población por la renta de su sección y se mira cómo se reparte el acceso a lo largo de esa ordenación.

**Datos.** $Y_i$ es la renta de la sección $i$ según el Atlas de Distribución de Renta de los Hogares del INE. La medida principal es la **mediana de la renta por unidad de consumo**, y como comprobación de robustez se repite todo con la **renta neta media por persona** (`datos.md`). Todas las personas de una sección reciben la renta de su sección: es una medida *ecológica*, y no dice nada de la relación entre renta y acceso dentro de una sección. El INE recorta las rentas más altas (todas las secciones por encima de un umbral comparten el mismo valor) y publica las medianas en tramos de 350 €: por eso las medidas de esta sección usan solo el **orden** de la renta, no su valor, y tratan los empates explícitamente.

**Rango fraccionario.** Se ordenan las secciones por $Y_i$ de menor a mayor. El rango fraccionario de la sección $i$ es la posición media de sus habitantes en esa ordenación, como fracción de la población total:

$$R_i = \frac{1}{P}\left( \sum_{k:\, Y_k < Y_i} P_k + \frac{1}{2} \sum_{k:\, Y_k = Y_i} P_k \right)$$

Va de 0 (los más pobres) a 1 (los más ricos). Las secciones con la misma renta comparten rango. Con pesos de población, su media es exactamente $\sum_i P_i R_i / P = 1/2$.

**Índice de concentración** (Wagstaff, van Doorslaer y Paci, 1991; O'Donnell y otros, 2008):

$$C = \frac{2}{P \, \bar{A}} \sum_i P_i \, (A_i - \bar{A}) \left(R_i - \tfrac{1}{2}\right), \qquad \bar{A} = \frac{\sum_i P_i A_i}{P}$$

Es el doble de la covarianza ponderada entre el acceso y el rango de renta, dividida por el acceso medio. Va de $-1$ a $1$:
- $C > 0$: el acceso se concentra en la población con más renta.
- $C < 0$: se concentra en la población con menos renta.
- $C = 0$: el acceso no depende de la renta (aunque pueda ser muy desigual: el Gini lo mide aparte).

Se interpreta con la **curva de concentración**: el eje horizontal es la proporción acumulada de población ordenada por renta, y el vertical, la proporción acumulada de acceso ($\sum P_i A_i$). $C$ es el doble del área entre la diagonal y la curva, positiva si la curva queda por debajo de la diagonal. Es como la curva de Lorenz del Gini, pero ordenando por renta en lugar de por acceso; por eso $|C| \le G$.

Si $\bar{A} = 0$, $C$ no está definido.

**Acceso por quintiles de renta.** Para una lectura directa, la sección $i$ se asigna al quintil $q = \lceil 5 R_i \rceil$ y se calcula el acceso medio de cada quintil:

$$\bar{A}_q = \frac{\sum_{i \in q} P_i A_i}{\sum_{i \in q} P_i}, \qquad q = 1, \dots, 5$$

El cociente $\bar{A}_1 / \bar{A}_5$ compara el 20 % con menos renta con el 20 % con más: si es menor que 1, el quintil más pobre tiene peor acceso. Como las secciones no se parten, cada quintil tiene aproximadamente, no exactamente, el 20 % de la población. Lo mismo se calcula para la distancia al centro más cercano y la distancia de más al centro asignado (sección 1.8).

**Correlación de rangos** (Spearman) entre $A_i$ y $Y_i$, sin ponderar, como medida descriptiva.

**Qué se calcula.** Para todos los indicadores de acceso (los dos modelos con sus umbrales y decaimientos, y el oficial), con las dos medidas de renta, solo por sección: la renta es un dato de sección y agregarla a barrio exigiría promediar medianas.

**Inferencia: bootstrap por barrios ([D28](decisiones.md#d28)).** Las fórmulas habituales del error típico de $C$ suponen secciones independientes. Aquí no lo son: dos secciones vecinas comparten casi los mismos centros, y la renta también va por zonas (sección 2.2). Esas fórmulas darían una precisión falsa. En su lugar se remuestrean **barrios enteros** (bootstrap por conglomerados; Efron y Tibshirani, 1993; Field y Welsh, 2007):

1. Se sortean, con reemplazamiento, tantos barrios como hay en la ciudad, $m$. Un barrio puede salir varias veces o ninguna.
2. La réplica son todas las secciones de los barrios sorteados, repetidas tantas veces como salga su barrio, con su población, su acceso y su renta.
3. En la réplica se recalcula todo desde el principio: los rangos fraccionarios $R_i$, el índice $C^*$, el cociente de quintiles $\bar{A}_1^* / \bar{A}_5^*$ y la correlación de rangos $\rho^*$.

Se repite $B = 2000$ veces, con todos los indicadores sobre las mismas réplicas y una semilla fija ([D16](decisiones.md#d16)).

- **Intervalo de confianza al 95 %:** los percentiles 2,5 y 97,5 de las $B$ réplicas (intervalo de percentiles).
- **p-valor bootstrap** de la hipótesis «no hay relación» ($C = 0$; para el cociente, $\bar{A}_1 / \bar{A}_5 = 1$; para $\rho$, $\rho = 0$):

  $$p = \min\left(1,\; \frac{2}{B} \min\big(\#\{C^* \le 0\},\; \#\{C^* \ge 0\}\big)\right)$$

  Es el menor nivel $lpha$ para el que el intervalo de percentiles al $1 - lpha$ deja fuera el 0. Con $B = 2000$, el menor p-valor distinguible es 0,001.

**Por qué barrios.** Los bloques tienen que ser lo bastante grandes para que lo que pasa en uno se parezca poco a lo que pasa en otro, y tiene que haber bastantes para que el remuestreo funcione. Con 131 barrios se cumplen las dos cosas: por barrio, la autocorrelación del acceso es casi nula (sección 2.2), mientras que por sección es muy fuerte. Los distritos (21) serían bloques más seguros, pero demasiado pocos.

**Límites:**
- **Barrios vecinos no son independientes del todo.** La renta sigue teniendo autocorrelación entre barrios, así que el intervalo puede quedar algo estrecho. Una regresión espacial del acceso sobre la renta (modelo de error espacial) sería la comprobación natural; queda como extensión.
- **El número de secciones varía entre réplicas,** porque los barrios no tienen todos las mismas. Es lo habitual en el bootstrap por conglomerados.
- **Inferencia sobre la ciudad, no sobre una población mayor.** Las secciones son todas las de Madrid, no una muestra. El intervalo responde a otra pregunta: si la relación observada es robusta a qué barrios concretos hay, o si la sostienen unos pocos.

Lo mismo se calcula para el índice de concentración de las distancias.

### 2.4 Acceso por grupos de edad ([D23](decisiones.md#d23))

El Gini y el LISA dicen *cuánto* y *dónde* es desigual el acceso, pero no *a quién* le toca el peor. Aquí se mira por edad, porque niños y mayores son los que más usan la atención primaria y los mayores son los que peor andan.

**Grupos.** Con $P_{ig}$ personas del grupo $g$ en la sección $i$ (padrón por edad simple):
- **Menores de 14 años (0 a 13):** la población que atiende pediatría en atención primaria. El corte sigue los tramos del Observatorio de Resultados del SERMAS ([D19](decisiones.md#d19)), donde la pediatría llega hasta los 13 años y el tramo de adultos empieza en los 14.
- **65 años o más:** la población mayor.
- **80 años o más:** la más dependiente y con más problemas de movilidad; está dentro del grupo anterior.

**Acceso medio del grupo** y su cociente con el de toda la población:

$$\bar{A}_g = \frac{\sum_i P_{ig} A_i}{\sum_i P_{ig}}, \qquad \frac{\bar{A}_g}{\bar{A}}, \qquad \bar{A} = \frac{\sum_i P_i A_i}{\sum_i P_i}$$

Si el cociente es menor que 1, el grupo vive, en promedio, en secciones peor servidas que la población total. Es una medida de *exposición* como las de la literatura sobre segregación (paquete `segregation` de PySAL), aplicada al acceso.

**Además, para cada grupo:**
- la **proporción sin acceso** ($A_i = 0$), frente a la de la población total;
- la **proporción en secciones bajo-bajo** del LISA (sección 2.2), frente a la de la población total;
- la **distancia media** al centro más cercano y la **distancia de más** al centro asignado (sección 1.8), ponderadas por la población del grupo. Para los mayores, la distancia a pie importa por sí misma, no solo a través del índice.

**Qué se calcula.** Para todos los indicadores, solo por sección: los barrios no añaden información, porque la media del grupo es la misma calculada desde secciones o desde barrios ponderados por el grupo.

**Qué no hace.** La edad solo sirve aquí para *repartir* el resultado entre grupos. El acceso $A_i$ es el de toda la población, con la demanda sin ponderar por edad. Ponderar la demanda (los mayores van más al médico) es otro modelo de acceso (sección 1.10), y separar la oferta de pediatría de la de medicina de familia para calcular un acceso propio de los niños es una posible extensión: el grupo de menores de 14 años coincide con el que atiende la pediatría.

### 2.5 Posible extensión: regionalización

Agrupar secciones contiguas en regiones homogéneas en acceso, con algoritmos como SKATER o max-p (paquete `spopt` de PySAL). Las regiones resultantes no dependerían de los límites administrativos, lo que da una respuesta al problema de la unidad espacial (MAUP, sección 1.4). Queda como trabajo futuro: es interesante, pero no es central para el TFG.

---

## 3. Optimización de la localización

### 3.0 Escenario: ampliar la red ([D25](decisiones.md#d25))

La pregunta es dónde abrir $k$ centros **nuevos**, con médicos nuevos, sin tocar los que ya hay. La alternativa de repartir la misma plantilla en otros sitios queda como escenario de comparación, todavía sin calcular.

- **Centros existentes** $J$: todos los de la sección 1.9, los del municipio y los de fuera. Siguen abiertos y con su plantilla.
- **Candidatos** $C$: el punto de demanda de cada sección censal del municipio (sección 1.4). Es una rejilla irregular, más densa donde vive más gente, que ya está sobre la red peatonal. Se dejan para más adelante los solares de equipamiento reales (pregunta abierta 7).
- **Demanda del objetivo:** solo las secciones $i$ del municipio, con su población $P_i$. Los vecinos de fuera no entran en el objetivo, pero sí en la evaluación con el 3SFCA.
- **Distancias** $d_{ic}$ a pie de cada sección a cada candidato, por la misma red que $d_{ij}$.
- **Distancia actual** al centro más cercano: $D_i = \min_{j \in J} d_{ij}$.
- **Capacidad de un centro nuevo:** $S_c = n$, por defecto la mediana de la plantilla de los centros del municipio (17 médicos en Madrid).

Los dos modelos deciden solo **dónde** van los centros: no tienen en cuenta la capacidad ni la competencia entre centros. El efecto en médicos por habitante se mide después, recalculando el 3SFCA (sección 1.7) con los centros nuevos y comparando su desigualdad (sección 2) con la de la red actual.

### 3.1 p-mediana con la red actual fija (Hakimi, 1964; ReVelle y Swain, 1970)

Minimiza la distancia total, ponderada por población, al centro más cercano. Como los centros actuales siguen abiertos, a cada sección solo le interesan los candidatos más cercanos que su centro actual: $C_i = \{c \in C : d_{ic} < D_i\}$. Con $x_c = 1$ si se abre el candidato $c$, e $y_{ic} = 1$ si la sección $i$ pasa a usarlo:

$$\min \sum_i P_i \Big( D_i \big(1 - \textstyle\sum_{c \in C_i} y_{ic}\big) + \sum_{c \in C_i} d_{ic}\, y_{ic} \Big)$$

sujeto a:

$$\sum_{c \in C_i} y_{ic} \le 1 \;\; \forall i, \qquad y_{ic} \le x_c \;\; \forall i,\, c \in C_i, \qquad \sum_{c \in C} x_c = k, \qquad x_c, y_{ic} \in \{0,1\}$$

Es la p-mediana clásica con $p = |J| + k$ y los centros actuales fijados a 1. Las asignaciones que nunca pueden ser óptimas (a un candidato más lejano que el centro actual) se quitan, y así el problema es mucho más pequeño.

### 3.2 Máxima cobertura con la red actual fija, MCLP (Church y ReVelle, 1974)

Maximiza la población que pasa a tener un centro a menos de $d_0$ andando. Sean $U = \{ i : D_i > d_0 \}$ las secciones sin cobertura y $N_i = \{ c \in C : d_{ic} \le d_0 \}$:

$$\max \sum_{i \in U} P_i z_i \quad \text{s.a.} \quad z_i \le \sum_{c \in N_i} x_c \;\; \forall i \in U, \qquad \sum_{c \in C} x_c = k, \qquad x_c, z_i \in \{0,1\}$$

Las secciones ya cubiertas no cambian el óptimo, así que se dejan fuera. Por defecto $d_0 = 1500$ m, el umbral principal ([D14](decisiones.md#d14)). Con el decaimiento gaussiano y el corte en $d_0$, una sección tiene $A_i = 0$ si y solo si no tiene ningún centro a menos de $d_0$. Por eso el MCLP maximiza exactamente cuánto baja la población sin acceso.

### 3.3 Métodos de resolución a comparar
- **Exacto:** programación lineal entera con `scipy.optimize.milp` (HiGHS), que ya viene con scipy. Solo las $x_c$ son enteras: fijadas las $x$, la mejor asignación $y$ y la cobertura $z$ ya salen enteras. Si el óptimo abre algún candidato que no mejora nada, se quita, así que se abren menos de $k$ solo cuando ningún otro mejora el objetivo.
- **Voraz (*greedy*):** abre los candidatos de uno en uno, cada vez el que más mejora el objetivo. Los dos objetivos, la población cubierta y la reducción de la distancia total, son funciones submodulares del conjunto abierto, así que el voraz garantiza al menos un $1 - 1/e \approx 63\,\%$ de la mejora óptima (Nemhauser, Wolsey y Fisher, 1978). En la práctica suele quedar mucho más cerca. Se mide el *gap* frente al exacto.
- **Heurísticas:** el objetivo de equidad (sección 3.4) no es lineal, así que no se puede resolver con programación lineal entera; se resuelve con heurísticas.
- **Contraste:** el paquete `spopt` de PySAL implementa la p-mediana y el MCLP. Igual que con Moran y LISA (sección 2.2), la implementación propia se contrasta con él en un entorno aparte, sin añadirlo como dependencia del proyecto. Se resuelve con CBC, un resolvedor distinto de HiGHS, para que el contraste no dependa del mismo resolvedor. La red actual entra en `spopt` como un único centro fijado cuya distancia a cada sección $i$ es $D_i$: en los dos modelos solo importa el centro actual más cercano, así que es equivalente a fijarlos todos. Los scripts están en `notebooks/spopt_contrast/` y el resultado, en los hallazgos («Contraste con `spopt`»).
- Las soluciones para distintos $k$ no tienen por qué estar anidadas: el óptimo con $k + 1$ centros puede no contener al de $k$. Por eso cada $k$ se resuelve por separado. El voraz, en cambio, sí da soluciones anidadas.

### 3.4 Equidad: minimizar el Gini del acceso ([D26](decisiones.md#d26))

El MCLP y la p-mediana miden distancias, pero no cómo queda repartido el acceso. Abrir un centro puede incluso aumentar la desigualdad (hallazgos: el Gini sube de 7 a 8 centros con el MCLP). Este modelo elige los centros nuevos que dejan el acceso **lo más igualado posible**:

$$\min_{O \subseteq C,\ |O| = k} \; G\big(A(O)\big)$$

donde:
- $A(O)$ es el 3SFCA (sección 1.7, gaussiano con $d_0 = 1500$ m) con los centros actuales $J$ y los nuevos $O$, cada uno con capacidad $S_c = n$ (sección 3.0). Se calcula sobre el conjunto ampliado de la sección 1.9.
- $G$ es el Gini ponderado por población (sección 2.1) de $A_i$ en las secciones del municipio, el nivel de referencia (sección 1.4).

Se abren exactamente $k$ centros, aunque alguno no baje el Gini.

**Por qué no tiene solución exacta práctica.** $G(A(O))$ no es lineal en las $x_c$: el 3SFCA divide por la demanda, que depende de qué centros se abren, y el Gini ordena los valores. Tampoco es submodular, así que el voraz no tiene garantía. Con $k = 1$ se resuelve probando todos los candidatos, y con $k = 2$ se puede comprobar por fuerza bruta (unos 3 millones de pares); a partir de ahí, solo heurísticas.

**Evaluación rápida.** Cada heurística evalúa el objetivo decenas de miles de veces, así que se reescriben las dos fórmulas de forma equivalente:

- **3SFCA.** Como $G_{kj} W(d_{kj}) = W(d_{kj})^2 / \sum_l W(d_{kl})$, con $Q_{kj} = W(d_{kj})^2$ y $\rho_k = \sum_l W(d_{kl})$:

  $$D_j = \sum_k \frac{P_k\, Q_{kj}}{\rho_k}, \qquad A_i = \frac{1}{\rho_i} \sum_j Q_{ij}\, R_j$$

  $Q$ es dispersa (cada sección alcanza pocos centros), y abrir el candidato $c$ solo añade su columna $Q_{\cdot c}$ y suma $W(d_{kc})$ a $\rho_k$. Cada evaluación cuesta unos productos de matriz dispersa por vector.
- **Gini.** Con las secciones ordenadas de menor a mayor $A_i$, y $P_i^{<}$ y $P_i^{>}$ la población de las secciones anteriores y posteriores:

  $$G = \frac{\sum_i P_i A_i \,(P_i^{<} - P_i^{>})}{P^2 \bar{A}}$$

  Es la misma fórmula de la sección 2.1 en $O(n \log n)$ en lugar de $O(n^2)$: cada par $(i, k)$ con $A_i > A_k$ aporta $P_i P_k (A_i - A_k)$, y los empates no aportan nada.

**Heurísticas** (todas devuelven $k$ candidatos distintos):

1. **Voraz:** abre los candidatos de uno en uno, cada vez el que deja el menor Gini. Empates, al de menor índice. Para $k = 1$ es exacto.
2. **Búsqueda local por intercambio** (Teitz y Bart, 1968), desde la solución voraz. Para cada centro abierto se prueba a cambiarlo por cada candidato cerrado y se hace el mejor cambio si baja el Gini. Se repite hasta que ningún cambio lo baja: el resultado es un óptimo local respecto al intercambio de un centro.
3. **Recocido simulado** (Kirkpatrick, Gelatt y Vecchi, 1983), desde una solución al azar. En cada paso se propone cambiar un centro abierto al azar por un candidato cerrado al azar. El cambio se acepta si baja el Gini y, si lo sube en $\Delta$, con probabilidad $e^{-\Delta / T}$. La temperatura baja de forma geométrica de $T_0 = 10^{-3}$ a $T_1 = 10^{-6}$ en 20 000 pasos, y se guarda la mejor solución vista. Se repite con 3 semillas fijas.

**Solución que se presenta:** la mejor que encuentren la búsqueda local y el recocido. Se informa del Gini y del tiempo de cada método. Como no se conoce el óptimo salvo con $k \le 2$, que distintas heurísticas lleguen a lo mismo es la principal señal de calidad.

**Qué no mide.** El Gini no depende de la escala, y bajarlo no obliga a dar cobertura a nadie: una solución puede reducir la desigualdad dejando a más gente sin acceso que el MCLP. Por eso cada solución se presenta con la población sin acceso y la distancia media, igual que las de las secciones 3.1 y 3.2, y el contraste entre los dos modelos es parte del resultado.

### 3.5 Posibles extensiones
- **Reubicar:** la misma plantilla total, repartida entre los centros actuales y los nuevos (el escenario alternativo de [D25](decisiones.md#d25)).
- **Equidad y cobertura a la vez:** minimizar el Gini con un mínimo de población cubierta, o calcular la frontera de Pareto entre los dos objetivos.
- **Capacidad:** elegir también el tamaño $n$ de cada centro nuevo, con un presupuesto total de médicos.
- **Candidatos reales:** solares de equipamiento sanitario del planeamiento municipal (pregunta abierta 7).

---

## Hallazgos del prototipo (centros de salud, Madrid)

Resultados preliminares con los parámetros de [D14](decisiones.md#d14). Sirven para orientar el trabajo, no como conclusiones.

### Significación de la relación con la renta (2026-11-26, [D28](decisiones.md#d28))

Sección 2.3: bootstrap por barrios (131 bloques, 2000 réplicas), con la mediana de la renta por unidad de consumo. Intervalos al 95 %.

| | $C$ | Intervalo | $p$ | 1.º / 5.º quintil | Intervalo |
|---|---|---|---|---|---|
| 3SFCA gaussiano, 1500 m | −0,044 | −0,071 a −0,019 | < 0,001 | 1,26 | 1,09 a 1,47 |
| 2SFCA gaussiano, 1500 m | −0,065 | −0,093 a −0,039 | < 0,001 | 1,45 | 1,24 a 1,70 |
| Asignación oficial | −0,029 | −0,043 a −0,015 | < 0,001 | 1,16 | 1,08 a 1,24 |
| 3SFCA por edad, gaussiano, 1500 m | −0,052 | −0,078 a −0,027 | < 0,001 | 1,31 | 1,13 a 1,52 |
| Distancia al centro más cercano | +0,074 | +0,017 a +0,133 | 0,006 | | |
| Distancia de más al centro asignado | +0,135 | +0,030 a +0,234 | 0,011 | | |

- **La relación es real, no un efecto de unos pocos barrios.** Con los 19 indicadores y las dos medidas de renta, el intervalo de $C$ queda entero por debajo de 0. Los menos claros son los de 1000 m con decaimiento gaussiano: $p$ entre 0,014 y 0,044.
- **El cociente de quintiles también,** salvo en dos casos con la renta media por persona y 1000 m (3SFCA gaussiano, $p = 0{,}11$; ídem por edad, $p = 0{,}06$), donde el intervalo roza el 1.
- **La distancia al centro más cercano es la menos robusta.** Con la mediana de la renta es significativa ($p = 0{,}006$); con la renta media por persona, no ($C = +0{,}048$, $p = 0{,}07$).
- **Contar las secciones como independientes habría exagerado la precisión.** Remuestreando secciones sueltas, el intervalo de $C$ del 3SFCA (−0,057 a −0,031) sale la mitad de ancho que por barrios. Con distritos como bloques (21) sale casi igual que por barrios (−0,072 a −0,020), así que la elección del bloque no cambia la conclusión.
- **Qué no cambia.** El efecto sigue siendo pequeño frente al Gini (0,28), y la interpretación sigue abierta: planificación de la red o uso de la sanidad privada (hallazgo «Acceso según la renta»). Lo que el bootstrap añade es que el signo no es casualidad.

### Demanda ponderada por edad (2026-11-26, [D27](decisiones.md#d27))

Sección 1.10, con el Observatorio de Resultados de 2025 (261 centros de la Comunidad con todos los datos) y el padrón de 2026.

| | 0 a 13 | 14 a 64 | 65 o más |
|---|---|---|---|
| Consultas por persona y año, $f_g$ | 4,46 | 3,28 | 6,69 |
| Peso, $w_g$ | 1,09 | 0,80 | 1,63 |
| Personas en Madrid | 368 946 | 2 437 578 | 729 341 |

- **Los pesos son razonables.** Un mayor de 65 años cuenta el doble que un adulto (6,69 frente a 3,28 consultas al año), y la regresión explica el 83 % de la variación de las consultas de medicina de familia entre centros ($R^2 = 0{,}83$). El peso de los menores de 18 de las secciones vecinas sale 1,01.
- **Las secciones se parecen más de lo que parece.** Los habitantes equivalentes por persona van de 0,89 a 1,24 según la sección (mediana 1,01; desviación típica 0,06).
- **El acceso apenas cambia.**

  | 3SFCA gaussiano, 1500 m | Sin ponderar | Ponderado por edad |
  |---|---|---|
  | Gini por sección | 0,281 | 0,281 |
  | Gini por barrio | 0,142 | 0,140 |
  | Correlación de rangos con la validación | 0,579 | 0,586 |
  | Error típico de la validación | 23,3 % | 22,1 % |
  | Mayores de 65 frente a la media | +4,7 % | +3,8 % |
  | Menores de 14 frente a la media | −4,8 % | −4,5 % |
  | Quintil de menos renta / de más renta | 1,26 | 1,31 |

  La correlación de rangos entre los dos indicadores por barrio es 0,99, y 107 de los 125 barrios con acceso cambian menos de un 5 %. Con los otros umbrales y decaimientos pasa lo mismo: el Gini se mueve menos de una centésima y la validación queda en ±0,015.
- **Dónde cambia.** Baja hasta un 8 % en barrios con más mayores que sus vecinos (La Paz, Pilar, El Pardo y Fuentelarreina, en Fuencarral; Santa Eugenia) y sube hasta un 8 % en San Cristóbal y Butarque (Villaverde), Ensanche de Vallecas y Rejas.
- **Por qué cambia tan poco.** Los pesos van de 0,8 a 1,6, pero la mezcla de edades de las secciones varía poco, y el 3SFCA promedia sobre áreas de captación que juntan muchas secciones: lo que gana un barrio envejecido en demanda lo comparten sus centros con los barrios de alrededor.
- **Conclusión provisional.** Ponderar por edad no cambia ninguna conclusión. Si acaso, reduce algo la ventaja de los mayores y refuerza que el acceso es algo mejor en las secciones de menos renta. Es un resultado de robustez: el indicador sin ponderar sigue siendo el principal, y la crítica «no tenéis en cuenta la edad» tiene respuesta.

### Centros nuevos (2026-11-24, [D25](decisiones.md#d25))

Secciones 3.0 a 3.3: centros nuevos de 17 médicos, 2462 candidatos (las secciones del municipio), $d_0 = 1500$ m. Cada solución se evalúa con el 3SFCA gaussiano de 1500 m. Red actual: 264 484 personas sin acceso, 820 m de distancia media al centro más cercano y un Gini por sección de 0,281.

| Centros nuevos | MCLP: sin acceso | MCLP: distancia media | MCLP: Gini | p-mediana: sin acceso | p-mediana: distancia media | p-mediana: Gini |
|---|---|---|---|---|---|---|
| 1 | 234 049 | 800 m | 0,274 | 234 049 | 799 m | 0,274 |
| 3 | 187 830 | 768 m | 0,265 | 188 720 | 767 m | 0,266 |
| 5 | 158 364 | 752 m | 0,263 | 159 254 | 748 m | 0,262 |
| 10 | 116 481 | 735 m | 0,260 | 143 109 | 718 m | 0,260 |

- **Los centros van a los barrios nuevos.** El primero, con los dos modelos, va al Ensanche de Vallecas (30 435 personas pasan a tener un centro a 1,5 km). Con cinco, el MCLP añade Mirasierra, Valdefuentes (Valdebebas), Lucero y El Cañaveral. Son las mismas bolsas sin acceso de los hallazgos por edad.
- **Rendimientos decrecientes.** Los cinco primeros centros dan cobertura a 106 000 personas, y los cinco siguientes solo a 42 000 más. Aun con diez, quedan 116 000 personas sin acceso, repartidas en bolsas pequeñas que ningún centro cubre a la vez.
- **Los dos objetivos coinciden al principio y luego se separan.** Hasta cinco centros eligen casi los mismos barrios: la p-mediana pone en El Goloso el que el MCLP pone en Mirasierra, al lado. A partir de ahí, la p-mediana pone centros en barrios densos y ya cubiertos, como Vista Alegre y Pueblo Nuevo: no dan cobertura a nadie nuevo, pero acortan el paseo de mucha gente. Es el dilema clásico entre eficiencia (distancia total) y cobertura.
- **Bajar la población sin acceso no siempre baja la desigualdad.** El Gini por sección cae de 0,281 a 0,260, pero no de forma monótona: pasa de 0,261 con 7 centros a 0,262 con 8 (MCLP). El Gini por barrio sube de 0,121 con 4 centros a 0,130 con 10. Un centro de 17 médicos en un barrio poco poblado da allí un acceso muy alto y aumenta la dispersión. Es un argumento para optimizar también un objetivo de equidad (sección 3.4, resultados en «Equidad»).
- **El voraz es casi óptimo.** En el MCLP consigue exactamente la misma cobertura que el óptimo para todos los $k$, aunque no siempre con los mismos candidatos: hay óptimos alternativos con secciones vecinas que cubren lo mismo. En la p-mediana coincide hasta $k = 6$, y desde ahí queda como mucho a un 0,15 % del óptimo. Con este tamaño, el exacto tarda 0,1 s (MCLP) y 2 s (p-mediana), así que el voraz no hace falta. Las heurísticas tendrán interés con problemas más grandes: más candidatos, toda la Comunidad o un objetivo de equidad no lineal.
- **Contraste con `spopt` (2026-11-25).** Con `spopt` 0.8 y CBC, en un entorno aparte (`notebooks/spopt_contrast/`):
  - **MCLP, instancia completa, $k = 1, \dots, 10$:** el mismo óptimo en los diez casos, con la misma población cubierta y las mismas secciones cubiertas. Los sitios no son siempre los mismos (6 de 10 compartidos con $k = 10$), porque hay óptimos alternativos: secciones vecinas, normalmente a menos de 80 m por la red, que cubren a la misma gente. Desde $k = 4$, uno de los sitios de `spopt` está a 1,5 km del más cercano de los propios, pero cubre exactamente las mismas secciones.
  - **p-mediana:** `spopt` crea todas las variables de asignación, unos 6 millones en la instancia completa (2462 × 2463), frente a las 30 789 que quedan aquí tras quitar las asignaciones imposibles (sección 3.1). No cabe resolverla así, de modo que se compara con 3 muestras aleatorias de 200 candidatos y $k = 1, 3, 5, 10$. Las 12 combinaciones dan el mismo óptimo y los mismos sitios.
  - **Tiempo:** `spopt` tarda unos 45 s por caso en el MCLP y 4 minutos en la p-mediana con 200 candidatos, casi todo en construir el modelo. La formulación recortada resuelve la instancia completa en 0,1 s y 2 s.
- **Cautela.** Los candidatos son puntos de demanda de secciones, no solares reales. La plantilla de 17 médicos es una hipótesis. Y el modelo no sabe si hay suelo disponible ni si el centro de al lado está saturado.

### Equidad (2026-11-25, [D26](decisiones.md#d26))

Sección 3.4, con los mismos candidatos, centros de 17 médicos e indicador que en «Centros nuevos». Se presenta la mejor solución de la búsqueda local y del recocido simulado; en todos los casos ha sido la de la búsqueda local.

| Centros nuevos | Equidad: Gini por sección | Equidad: Gini por barrio | Equidad: sin acceso | MCLP: Gini por sección | MCLP: Gini por barrio | MCLP: sin acceso |
|---|---|---|---|---|---|---|
| 0 | 0,281 | 0,142 | 264 484 | 0,281 | 0,142 | 264 484 |
| 1 | 0,274 | 0,137 | 234 049 | 0,274 | 0,137 | 234 049 |
| 3 | 0,265 | 0,127 | 188 720 | 0,265 | 0,128 | 187 830 |
| 5 | 0,256 | 0,118 | 188 720 | 0,263 | 0,126 | 158 364 |
| 10 | 0,242 | 0,102 | 163 388 | 0,260 | 0,130 | 116 481 |

- **Hasta tres centros, los tres modelos van a los mismos barrios nuevos:** Ensanche de Vallecas, El Goloso y Valdefuentes. Ahí cubrir a quien no tiene centro es también lo que más iguala.
- **A partir del cuarto, el de equidad va a barrios densos ya cubiertos.** Con 5 centros añade Guindalera y Adelfas; con 10, seis de los centros van a barrios así: Guindalera, Delicias, Castilla, Berruguete, Almagro y Numancia. Son barrios densos que ya tienen un centro a menos de 1500 m, pero en los que muchos vecinos compiten por pocos médicos, así que su acceso por habitante es bajo (las bolsas bajo-bajo de los hallazgos anteriores). Subirlos iguala más que dar cobertura a bolsas pequeñas de la periferia.
- **Equidad y cobertura son objetivos distintos.** Con 10 centros, el de equidad baja el Gini por sección a 0,242 (MCLP: 0,260) y el Gini por barrio a 0,102 (MCLP: 0,130), pero deja sin acceso a 163 388 personas, 47 000 más que el MCLP. Con el de equidad el Gini baja con cada centro; con el MCLP, no (por barrio sube de 0,121 con 4 centros a 0,130 con 10). Ninguno es mejor en todo: hay que elegir qué se quiere, o buscar un compromiso (sección 3.5).
- **Las heurísticas coinciden casi siempre.**
  - **Óptimo comprobado con 1 y 2 centros:** con 1 el voraz prueba todos los candidatos, y con 2 la fuerza bruta (los 3 millones de pares, 32 minutos) da la misma solución que las tres heurísticas: El Goloso y Ensanche de Vallecas, con un Gini de 0,26902.
  - **Hasta 5 centros:** el voraz, la búsqueda local y el recocido dan el mismo Gini.
  - **Desde 6:** la búsqueda local mejora al voraz como mucho un 0,12 % (con 10 centros, 0,24214 frente a 0,24244). El recocido, con 20 000 pasos desde una solución al azar, queda como mucho un 0,4 % por encima (0,24303 con 10 centros).
  - **Arrancado desde la solución de la búsqueda local,** el recocido no encuentra nada mejor, ni con 5 ni con 10 centros (3 semillas cada uno). Es un indicio, no una prueba, de que esas soluciones son muy buenas.
  - **No hay anidamiento:** la solución con 10 centros no contiene a la de 9: quita Adelfas y Recoletos y añade Delicias, Almagro y Numancia.
- **Tiempo:** cada evaluación del objetivo cuesta 0,3 ms con la reescritura de la sección 3.4. Para $k = 1, \dots, 10$, el voraz tarda 15 s en total, la búsqueda local entre 2 y 35 s por $k$ y el recocido unos 40 s por $k$ con 3 semillas. En total, unos 9 minutos en este equipo; el pipeline guarda el resultado en caché y solo lo recalcula si cambian los datos o los parámetros.
- **Cautela: hereda los supuestos del 3SFCA.** Varios centros van a barrios de renta alta (Guindalera y Recoletos, en Salamanca; Almagro, en Chamberí), porque el modelo cuenta a todos los empadronados como demanda de la sanidad pública. Si parte de esa población usa seguros privados (hallazgos de la renta), su acceso real es mejor que el medido, y esos centros serían menos necesarios de lo que dice el modelo.

### Efecto borde (2026-11-24, [D24](decisiones.md#d24))

Sección 1.9. Entran 63 centros de fuera (1155 médicos) y 815 secciones de fuera (1 312 481 habitantes en 2024) de 20 municipios. Para separar el efecto borde del cambio de red, porque la red de 7 km es una descarga de OpenStreetMap más reciente, se compara con el cálculo solo del municipio sobre la misma red nueva.

| 3SFCA gaussiano 1500 m | Sin efecto borde | Con efecto borde |
|---|---|---|
| Gini por sección | 0,281 | 0,281 |
| Población sin acceso | 266 982 | 264 484 |
| Spearman de la validación (128 centros) | 0,578 | 0,579 |
| Población cuyo centro más cercano está fuera del municipio | — | 118 871 (75 secciones) |
| Población con más de 500 m de más hasta su centro asignado | 223 503 | 258 610 |

- **En Madrid el efecto borde es pequeño.** Solo cambian dos barrios más de un 5 %: Cuatro Vientos (de 3,82 a 4,65; una sección de 2498 personas pasa de no tener acceso a tener el C.S. Marie Curie de Leganés a 1,3 km) y Campamento (de 6,96 a 6,56, porque sus centros también atienden ahora a vecinos de Pozuelo). Con el umbral binario de 2000 m se suman El Cañaveral (+1,65), Buenavista (+0,20) y Aravaca (−0,38), y la población sin acceso baja de 177 557 a 167 727.
- **Por qué es pequeño.** Casi todo el límite del municipio es suelo sin vivienda (Casa de Campo, El Pardo, Monte de Valdelatas, el Jarama, Barajas) o queda detrás de la M-40 y la M-50. Pocas secciones de un lado y centros del otro están a menos de 2 km andando.
- **Donde sí cambia es la distancia.** Para 119 000 madrileños el centro más cercano está en otro municipio. El caso más claro es **El Cañaveral**: el C.S. El Puerto de Coslada está a 2,9 km, y el centro de Madrid más cercano, que es el asignado, a 5,5 km. Aun así, El Cañaveral sigue sin acceso, porque los dos quedan a más de 2 km. En Butarque, el C.S. Perales del Río (Getafe) está unos 600 m más cerca que el asignado.
- **Los indicadores de acceso de los demás hallazgos apenas cambian:** como mucho en la segunda cifra decimal. Las distancias sí: la del centro más cercano baja donde hay uno en otro municipio (la de los niños, de 994 a 945 m, por El Cañaveral), y con ella sube la distancia de más al centro asignado (más de 500 m de más: de 224 000 a 259 000 personas). Las cifras de distancia de «Acceso por edad», «Acceso según la renta» y «Acceso según la asignación oficial» se actualizaron el 2026-11-26.
- **La versión de OpenStreetMap también cuenta.** Entre la red del 19 de noviembre y la del 24, algunas secciones del centro cambian hasta 0,8 médicos por 10 000 habitantes (Cuatro Caminos, Castillejos, El Viso), aunque el Gini y la población sin acceso no se mueven. Es una fuente de variación del mismo orden que el efecto borde en las secciones afectadas. La causa no son calles nuevas, sino ediciones del mapa que osmnx convierte en cortes de la red: por ejemplo, una calle marcada con aceras aparte cuyo paso de peatones no está unido a esas aceras (`datos.md`, «Red viaria peatonal»). Por eso los resultados finales tienen que usar una sola versión de la red.

### Acceso por edad (2026-11-24, [D23](decisiones.md#d23))

Sección 2.4, con el padrón del 1 de octubre de 2026, por sección censal. Cifras actualizadas el 2026-11-26 con el efecto borde ([D24](decisiones.md#d24)).

| | Menores de 14 | 65 o más | 80 o más | Toda la población |
|---|---|---|---|---|
| Personas | 368 946 | 729 341 | 254 063 | 3 535 865 |
| Acceso frente a la media, 3SFCA gaussiano 1500 m | −4,8 % | +4,7 % | +6,0 % | |
| Ídem, asignación oficial | −2,5 % | +2,0 % | +2,7 % | |
| Sin centro a menos de 1500 m | 12,1 % | 4,3 % | 3,6 % | 7,5 % |
| En secciones bajo-bajo (3SFCA) | 22,3 % | 15,2 % | 14,3 % | 18,1 % |
| Distancia media al centro más cercano | 945 m | 744 m | 730 m | 820 m |

- **Los niños son el grupo peor servido.** Tienen menos acceso que la media con los 19 indicadores (de −2,5 % a −5,7 %), viven un 15 % más lejos de su centro más cercano y la proporción de niños sin ningún centro a 1500 m (12,1 %; 45 000 menores de 14) es más del doble que la de los mayores.
- **Se concentran en los barrios nuevos sin centro.** Los barrios con más niños sin acceso son Valdefuentes (con Valdebebas), El Cañaveral, Ensanche de Vallecas, El Goloso y Mirasierra. Allí entre el 17 % y el 24 % de la población sin acceso tiene menos de 14 años, frente al 10,4 % del conjunto de la ciudad. Los equipamientos llegan después que las familias jóvenes.
- **Los mayores están algo mejor que la media.** Tienen entre un 2 % y un 8 % más de acceso según el indicador, viven más cerca de un centro y hay menos sin acceso. Se concentran en barrios consolidados y densos, con la red de centros ya hecha.
- **La desventaja de los niños no es grande en médicos por habitante (−5 %), pero sí en distancia y en falta de centro.** Con el 3SFCA, la diferencia de acceso queda amortiguada porque los barrios nuevos tienen poca población compitiendo; lo que les falta es tener un centro cerca.
- **Cautela.** El acceso es el de toda la población, con médicos de familia y pediatras sumados. Un acceso propio de los niños, con solo la oferta de pediatría, podría dar un resultado distinto (sección 2.4, «Qué no hace»).

### Acceso según la renta (2026-11-24, [D22](decisiones.md#d22))

Sección 2.3, con la renta del Atlas del INE de 2024 y el padrón de 2026, por sección censal. Quintiles de población ordenada por la mediana de la renta por unidad de consumo (renta media de cada quintil: 15 540, 19 100, 24 110, 31 162 y 41 598 €). Cifras actualizadas el 2026-11-26 con el efecto borde ([D24](decisiones.md#d24)).

| Médicos por 10 000 hab. | 1.º (menos renta) | 2.º | 3.º | 4.º | 5.º (más renta) | 1.º / 5.º | $C$ |
|---|---|---|---|---|---|---|---|
| 3SFCA gaussiano, 1500 m | 6,95 | 7,26 | 7,14 | 6,58 | 5,53 | 1,26 | −0,044 |
| 2SFCA gaussiano, 1500 m | 7,31 | 7,36 | 7,14 | 6,58 | 5,05 | 1,45 | −0,065 |
| Asignación oficial | 7,03 | 7,02 | 6,75 | 6,58 | 6,07 | 1,16 | −0,029 |
| Distancia al centro más cercano (m) | 715 | 763 | 789 | 790 | 1051 | | +0,074 |
| Distancia de más al centro asignado (m) | 63 | 128 | 102 | 180 | 134 | | +0,135 |

- **El acceso a la atención primaria pública no es peor para la población con menos renta; es algo mejor.** El índice de concentración es negativo en los 19 indicadores (de −0,029 a −0,066) y con las dos medidas de renta (con la renta neta media por persona, −0,041 para el 3SFCA). El quinto con menos renta tiene entre un 16 % (oficial) y un 45 % (2SFCA) más médicos por habitante a su alcance que el quinto con más (26 % con el 3SFCA). La correlación de rangos con la renta es negativa en todos los casos (de −0,10 a −0,34).
- **El efecto es pequeño frente a la desigualdad total.** $|C| \approx 0{,}04$ frente a un Gini de 0,28: la renta explica una parte pequeña de las diferencias de acceso, que son sobre todo geográficas.
- **No es una línea recta.** Con el 3SFCA, el máximo está en los quintiles 2.º y 3.º; la caída fuerte es en el 5.º.
- **El quinto más rico vive más lejos de su centro y más disperso.** Su distancia media al más cercano es un 47 % mayor (1051 m frente a 715 m) y su densidad ponderada, la mitad (21 500 frente a 44 300 hab./km²). Con 1500 m a pie, 114 000 personas del 5.º quintil no tienen ningún centro a su alcance, frente a 21 000 del 1.º. También le toca más a menudo un centro asignado que no es el más cercano: el 10 % recorre más de 500 m de más, frente al 2,9 % del 1.º. Con la distancia de más, el máximo no está en el 5.º quintil sino en el 4.º (11 % por encima de 500 m; 180 m de media), casi todo por El Cañaveral: con el efecto borde, su centro más cercano está en Coslada (hallazgo «Efecto borde»). Coincide con lo visto en Salamanca (bolsa bajo-bajo con el 3SFCA).
- **Interpretación, con cautela.** Dos explicaciones posibles, que estos datos no distinguen:
  - la red pública se ha planificado con más densidad donde vive más población de rentas bajas y medias, y donde más se usa;
  - la población con más renta usa más la sanidad privada (mutualidades y seguros), así que su demanda real de la pública es menor que la que supone el modelo, que cuenta a todos los empadronados.

  En el segundo caso, el menor acceso medido en los barrios ricos sería en parte un artefacto. Separar las dos explicaciones necesitaría datos de aseguramiento privado por zona, que no tenemos.
- **Cautelas de los datos.** La relación es ecológica (renta de la sección, no de cada persona), con su significación comprobada después por bootstrap (hallazgo de [D28](decisiones.md#d28)), y el INE recorta las rentas más altas: 87 secciones (152 000 personas, sobre todo en Chamartín, Salamanca, Chamberí y Moncloa-Aravaca) comparten el valor máximo de la mediana. Como solo se usa el orden y todas caen en el 5.º quintil, el recorte no cambia los quintiles y apenas afecta a $C$.

### Acceso según la asignación oficial (2026-11-24, [D21](decisiones.md#d21))

Indicador de la sección 1.8, con la tabla zona–centro. 37 510 personas (1,1 %) están en zonas sin resolver y se asignan al grupo de su centro más cercano.

| | Asignación oficial | 3SFCA (gaussiano, 1500 m) |
|---|---|---|
| Gini por sección / por barrio | 0,110 / 0,094 | 0,281 / 0,142 |
| I de Moran por sección / por barrio | 0,807 / 0,203 ($p = 0{,}001$) | 0,625 / −0,023 |
| Médicos por 10 000 hab. (percentiles 5, 50 y 95, por población) | 4,3 · 6,7 · 8,7 | — |

- **Dentro de la organización oficial, los médicos están bastante bien repartidos.** El Gini por sección es 0,110, menos de la mitad que con el 3SFCA (0,281). Confirma lo que adelantaba la validación: la plantilla se dimensiona según la población asignada, y casi toda la desigualdad que mide el 3SFCA viene de la geografía (dónde están los centros respecto a la población), no del número de médicos por paciente. Aun así, entre el 5 % peor y el 5 % mejor servido hay el doble de médicos por habitante (4,3 frente a 8,7). La diferencia con la validación (variación del 15 %) se explica porque aquí la población es la del padrón y allí la de tarjeta sanitaria.
- **Los dos indicadores miden cosas distintas.** Su correlación de rangos por sección es solo 0,21. Uno dice cuántos médicos hay por persona en tu centro; el otro, cuánta oferta tienes cerca compitiendo con tus vecinos. Hay que presentarlos juntos.
- **El I de Moran por sección está inflado por construcción.** Todas las secciones de un grupo tienen el mismo valor, así que son vecinas parecidas por definición. El I por barrio (0,203, significativo) es más informativo: los barrios con pocos médicos por persona asignada tienden a estar juntos, a diferencia de lo que pasa con el 3SFCA.
- **Distancia de más por la frontera de la zona.** Cifras actualizadas el 2026-11-26 con el efecto borde, que cuenta como «más cercano» también un centro de otro municipio. El 27 % de la población tiene asignado un centro que no es el más cercano; para el 14,3 % la diferencia supera los 250 m, para el 7,3 % (259 000 personas) los 500 m y para el 2,7 % (95 000) 1 km. La mediana, ponderada por población, es de 734 m al centro asignado frente a 682 m al más cercano. Donde más población recorre más de 500 m de más: El Cañaveral (Vicálvaro, por Coslada), Lucero (Latina), El Goloso (Fuencarral), Marroquina (Moratalaz), Butarque (Villaverde, por Getafe), Valdefuentes (Hortaleza), El Salvador (San Blas) y Bellas Vistas (Tetuán). Son candidatos a revisar en una reasignación, aunque parte puede ser un artefacto de la tabla o de límites de 2021 desactualizados (Butarque tiene centro nuevo desde entonces).

### Con 3SFCA como indicador principal (2026-11-24, [D20](decisiones.md#d20))

Gaussiano con 1500 m salvo que se indique otra cosa. Las cifras del 2SFCA son las de la misma ejecución.

| | 3SFCA | 2SFCA |
|---|---|---|
| Validación: Spearman con la población asignada | **0,58** | 0,03 |
| Validación: error relativo típico | **23 %** | 61 % |
| Gini por sección / por barrio | 0,281 / 0,142 | 0,293 / 0,160 |
| I de Moran por sección | 0,625 | 0,680 |
| I de Moran por barrio | −0,023 ($p = 0{,}40$) | −0,035 ($p = 0{,}29$) |
| Secciones bajo-bajo / alto-alto (LISA) | 395 / 331 | 474 / 408 |
| Población sin acceso | 7,6 % | 7,6 % |

- **La validación confirma la corrección.** Con los seis umbrales y decaimientos, la correlación con la población asignada pasa de entre −0,06 y 0,09 a entre 0,42 y 0,60, y el error típico baja del 51–71 % al 22–37 %. El mejor ajuste es el gaussiano con 2000 m (0,60; error del 22 %), seguido del gaussiano con 1500 m (0,58; 23 %). Sigue por debajo de la asignación al centro más cercano (0,67), lo que es razonable: la asignación real es por zona, y el modelo deja que la gente se reparta entre varios centros.
- **Las conclusiones de fondo se mantienen.** La correlación de rangos entre los dos índices es 0,81 por sección y 0,86 por barrio. La desigualdad baja un poco (Gini por sección de 0,293 a 0,281); la agrupación por sección sigue siendo clara y robusta (sobre $\log(1 + A_i)$, 0,652), y por barrio sigue sin haber autocorrelación significativa. La conservación se cumple: se reparten los 2 366 médicos.
- **Quién gana y quién pierde.** Pierden los distritos centrales y densos, con muchos centros cerca, que con el 2SFCA contaban varias veces a la misma población: Salamanca (−10 % en la media ponderada), Tetuán (−8 %), Vicálvaro (−5 %) y Centro (−3 %). Ganan los que tienen centros con áreas extensas y poca competencia: Retiro (+10 %), Moncloa-Aravaca (+8 %), Ciudad Lineal, Chamartín y Moratalaz (+5 %).
- **Salamanca queda peor que antes.** Su acceso mediano por sección baja a 4,9 médicos por 10 000 habitantes (ciudad: 6,8), y sus secciones bajo-bajo pasan de 34 a 46 de 124. Con el reparto de la demanda el resultado se refuerza: no era un efecto del doble recuento. La explicación de la demanda real (seguro privado), pendiente de contrastar con la renta, gana peso.
- **Las clasificaciones LISA dependen algo del azar.** Al cambiar la forma de fijar la semilla, las secciones bajo-bajo de Salamanca con el 2SFCA pasaron de 26 a 34, sin cambiar los datos: hay bastantes secciones con un p-valor cercano a 0,05, y con 999 permutaciones su clasificación puede cambiar entre ejecuciones con semillas distintas. Conviene presentar los recuentos LISA como aproximados, o aumentar las permutaciones y aplicar la corrección FDR ([D16](decisiones.md#d16)).

### Validación con la población asignada (2026-11-24, [D19](decisiones.md#d19))

Población asignada del Observatorio de Resultados (2025) para 128 de los 129 centros (falta Butarque): 3 476 819 personas, el 98,3 % del padrón. Método en la sección 1.6. Se validan los dos modelos con los seis umbrales y decaimientos.

**Demanda de cada centro, $D_j$, frente a la población asignada, $N_j$:**

| Decaimiento y umbral | 3SFCA: Spearman | 3SFCA: error típico | 2SFCA: Spearman | 2SFCA: error típico |
|---|---|---|---|---|
| Gaussiano, 1000 m | 0,42 | 37 % | 0,09 | 51 % |
| Gaussiano, 1500 m | **0,58** | **23 %** | 0,03 | 61 % |
| Gaussiano, 2000 m | **0,60** | **22 %** | −0,01 | 58 % |
| Binario, 1000 m | 0,44 | 31 % | 0,05 | 71 % |
| Binario, 1500 m | 0,53 | 23 % | 0,01 | 59 % |
| Binario, 2000 m | 0,45 | 28 % | −0,06 | 58 % |
| *Referencia: centro más cercano, $\hat{N}_j$* | *0,67* | *23 %* | | |

- **El 2SFCA no reproduce el reparto real de la demanda.** Su correlación es prácticamente nula con todos los umbrales y decaimientos. Una persona con cinco centros a su alcance cuenta entera en los cinco, así que $D_j$ mide la población que hay alrededor del centro (sobre todo, la densidad del entorno), no la que lo usa: en el centro de la ciudad, donde los centros están juntos, todos ven mucha demanda; en la periferia, un centro grande que atiende a un área extensa ve poca. Es un problema conocido en la bibliografía (sobreestimación de la demanda por solapamiento de áreas de captación), que motivó las variantes con competencia, como el 3SFCA (Wan, Zou y Sternberg, 2012) y el 2SFCA con modelo de Huff (Luo, 2014).
- **El 3SFCA sí lo reproduce en buena medida.** Repartir la población de cada sección entre los centros a su alcance sube la correlación a entre 0,42 y 0,60 y baja el error típico a entre el 22 % y el 37 %. La competencia explica casi toda la diferencia. Este resultado es el que justifica el cambio de indicador principal ([D20](decisiones.md#d20)).
- **Ningún modelo supera a la regla del centro más cercano** (0,67, sin parámetros). Es razonable: la asignación real es por zona básica de salud, que se parece mucho a la cercanía, mientras que el 3SFCA deja que la gente se reparta entre varios centros. Indica que hay margen de mejora, por ejemplo con decaimientos más pronunciados o con el modelo de Huff.
- **Umbral (pregunta abierta 3).** Con el 3SFCA, el gaussiano con 1500 y 2000 m ajusta mejor que con 1000 m; los umbrales cortos dejan a muchos centros sin la demanda que realmente atienden. Es un argumento a favor de no bajar de 1500 m, aunque no fija el valor.
- **El cociente $R_j$ frente a $S_j / N_j$ correlaciona poco en los dos modelos** (entre 0,10 y 0,22). No es un fallo del modelo: la plantilla está dimensionada según la población asignada (la correlación de rangos entre $S_j$ y $N_j$ es 0,93), así que los médicos por persona asignada son casi iguales en todos los centros (variación típica del 15 %), y con tan poca variación el orden entre centros es casi aleatorio.
- **Consecuencia sobre la equidad:** como el SERMAS reparte los médicos en proporción a quien tiene asignado cada centro, las diferencias de acceso no vienen tanto de que unos centros tengan menos médicos por paciente como de dónde están los centros respecto a la población.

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

1. ~~**Asignación administrativa frente a libre elección.**~~ *Resuelta: se calculan y comparan los dos ([D21](decisiones.md#d21), sección 1.8).* En Madrid, cada residente tiene asignado un centro de salud según su *zona básica de salud*. El 2SFCA supone que la población puede ir a cualquier centro dentro del umbral. Hay que decidir si se modela el acceso «potencial» (2SFCA), el «real» (por asignación) o los dos y se comparan; compararlos podría ser una aportación interesante.
2. ~~**Capacidad $S_j$:** ¿hay datos de profesionales o consultas por centro, o se toma $S_j = 1$?~~ **Resuelta:** plazas de medicina de familia y pediatría de la plantilla orgánica (sección 1.5 y [D17](decisiones.md#d17)).
3. ~~**Umbral $d_0$:** ¿qué distancia o tiempo (a pie o en transporte público)? Habrá que justificarlo con bibliografía o normativa y hacer un análisis de sensibilidad.~~ **Resuelta:** 1500 m a pie, con 1000 y 2000 m como sensibilidad, justificado con la normativa, los estándares urbanísticos, el estudio municipal de los 15 minutos y la distancia al centro asignado (sección 1.11 y [D29](decisiones.md#d29)). El transporte público queda para los hospitales.
4. ~~**Punto representativo de la zona:** ¿centroide geométrico o ponderado por población?~~ **Resuelta:** demanda en secciones censales y agregación a barrio (sección 1.4 y [D15](decisiones.md#d15)).
5. ~~**Efecto borde:** los residentes de la periferia pueden usar recursos de municipios vecinos. ¿Se incluyen los recursos cercanos fuera del término municipal?~~ *Resuelta: [D24](decisiones.md#d24), sección 1.9.*
6. ~~**Demanda ponderada:** ¿población total o ponderada por edad según el tipo de recurso?~~ **Resuelta:** para los centros de salud, un modelo más con la demanda ponderada por la frecuentación de cada grupo de edad (sección 1.10 y [D27](decisiones.md#d27)). Para otros recursos habrá que elegir sus propios pesos.
7. **Candidatos para la optimización:** ¿solares municipales reales, una rejilla regular o los centroides de las zonas? *En parte resuelta: por ahora, los puntos de demanda de las secciones censales ([D25](decisiones.md#d25), sección 3.0). Quedan los solares reales como mejora.*
8. **Hospitales como recurso aparte.** El prototipo solo incluye atención primaria. Los hospitales se tratarían como un recurso distinto, nunca mezclado con los centros de salud, porque cambian todos los parámetros del modelo:
   - **Umbral $d_0$:** al hospital no se va andando; habría que medir en tiempo de transporte público (o en coche) y con un umbral mucho mayor.
   - **Capacidad $S_j$:** con $S_j = 1$ un gran hospital contaría igual que un centro de salud; lo natural es usar camas.
   - **Solo públicos:** la fuente municipal mezcla hospitales públicos y privados; hay que filtrarlos con otra fuente (ver `datos.md`).
   - **Asignación por área:** cada zona tiene un hospital de referencia, así que la pregunta 1 (acceso potencial frente a real) pesa todavía más.

   Comparar los mapas de primaria y de hospitales (barrios bien servidos en uno y mal en el otro) podría ser un apartado de la memoria. Prioridad: después de resolver H1, que afecta a cualquier recurso.
9. ~~**Valores atípicos en el I de Moran.** El I de Moran depende de $z_i^2$, así que una sola zona extrema (El Pardo) puede cambiarle el signo. Opciones: calcularlo también sobre rangos o sobre $\log(1 + A_i)$ como análisis de robustez, o tratar aparte las zonas aisladas con poca población. Habría que decidir qué se presenta como resultado principal.~~ *Resuelta: [D18](decisiones.md#d18). El resultado principal es el I sobre $A_i$; la robustez se comprueba con el I sobre $\log(1 + A_i)$ y la influencia máxima (sección 2.2), y los rangos se descartan. Con el 3SFCA y los datos actuales el procedimiento hace lo que se esperaba. Por sección, ninguna zona pesa más del 6,5 % y el I sobre el logaritmo es parecido al principal con todos los indicadores. Por barrio, los dos únicos I significativos dependen de un barrio: con el gaussiano de 1000 m, $I = -0{,}098$ ($p = 0{,}03$) y Pavones pesa el 12,9 %; con el binario de 2000 m, $I = 0{,}131$ ($p = 0{,}005$) y El Goloso pesa el 13,6 %. Sobre el logaritmo dejan de ser significativos ($p = 0{,}22$ y $p = 0{,}09$), así que no se presentan como hallazgo.*
10. ~~**Variante del 2SFCA con competencia entre centros.**~~ *Resuelta: [D20](decisiones.md#d20), sección 1.7.* La validación ([D19](decisiones.md#d19)) muestra que el 2SFCA clásico no reparte la demanda como la realidad, y que repartirla entre los centros alcanzables (3SFCA, o 2SFCA con modelo de Huff) se acerca mucho más. Se decidió pasar al 3SFCA como indicador principal, manteniendo el 2SFCA calculado al lado.
11. ~~**Inferencia con autocorrelación espacial** (sección 2.3).~~ **Resuelta:** bootstrap por barrios (sección 2.3 y [D28](decisiones.md#d28)); la regresión espacial queda como comprobación posible. El índice de concentración y la correlación con la renta se presentan sin contraste de significación, porque el acceso y la renta están autocorrelacionados espacialmente y el error típico habitual sería demasiado optimista. Opciones: bootstrap por bloques espaciales (por ejemplo, remuestreando barrios enteros), permutaciones que conserven la autocorrelación, o una regresión espacial (modelo de error espacial) del acceso sobre la renta.

---

## Referencias (por verificar)

- Anselin, L. (1995). Local indicators of spatial association—LISA. *Geographical Analysis*.
- Church, R. y ReVelle, C. (1974). The maximal covering location problem. *Papers of the Regional Science Association*.
- Dai, D. (2010). Black residential segregation, disparities in spatial access to health care facilities, and late-stage breast cancer diagnosis in metropolitan Detroit. *Health & Place*.
- Hakimi, S. L. (1964). Optimum locations of switching centers and the absolute centers and medians of a graph. *Operations Research*.
- Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. *Science*.
- Luo, W. y Wang, F. (2003). Measures of spatial accessibility to health care in a GIS environment. *Environment and Planning B*.
- Luo, J. (2014). Integrating the Huff model and floating catchment area methods to analyze spatial access to healthcare services. *Transactions in GIS*.
- Luo, W. y Qi, Y. (2009). An enhanced two-step floating catchment area (E2SFCA) method for measuring spatial accessibility to primary care physicians. *Health & Place*.
- Moran, P. A. P. (1950). Notes on continuous stochastic phenomena. *Biometrika*.
- Nemhauser, G. L., Wolsey, L. A. y Fisher, M. L. (1978). An analysis of approximations for maximizing submodular set functions—I. *Mathematical Programming*.
- Efron, B. y Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Field, C. A. y Welsh, A. H. (2007). Bootstrapping clustered data. *Journal of the Royal Statistical Society: Series B*, 69(3).
- O'Donnell, O., van Doorslaer, E., Wagstaff, A. y Lindelow, M. (2008). *Analyzing Health Equity Using Household Survey Data*. Banco Mundial (capítulo 8: el índice de concentración).
- ReVelle, C. y Swain, R. (1970). Central facilities location. *Geographical Analysis*.
- Teitz, M. B. y Bart, P. (1968). Heuristic methods for estimating the generalized vertex median of a weighted graph. *Operations Research*.
- Wagstaff, A., van Doorslaer, E. y Paci, P. (1991). On the measurement of horizontal inequity in the delivery of health care. *Journal of Health Economics*.
- Wan, N., Zou, B. y Sternberg, T. (2012). A three-step floating catchment area method for analyzing spatial access to health services. *International Journal of Geographical Information Science*.

Umbral de captación (sección 1.11); estas se comprobaron en la fuente el 2026-11-26:

- Agencia de Ecología Urbana de Barcelona (2010). *Sistema de indicadores y condicionantes para ciudades grandes y medianas*. Ministerio de Medio Ambiente y Medio Rural y Marino, Ministerio de Fomento y Red de Redes de Desarrollo Local Sostenible. Indicador «Proximidad de la población a equipamientos públicos», p. 79: centro de salud a menos de 600 m. *(El manual andaluz lo cita como Ministerio de Fomento, 2011: año por confirmar.)*
- Ayuntamiento de Madrid (2023). *Madrid en 15 minutos* (primera fase), Dirección General de Planificación Estratégica. Nota de prensa del 2 de marzo de 2023 (diario.madrid.es): 15 minutos equivalen a 1,2 km por la red de calles; el 87,7 % llega a un centro de salud. *El informe completo no se ha consultado.*
- Bohannon, R. W. y Andrews, A. W. (2011). Normal walking speed: a descriptive meta-analysis. *Physiotherapy*, 97(3), 182–189.
- España. Real Decreto 137/1984, de 11 de enero, sobre Estructuras Básicas de Salud. *BOE* n.º 27, de 1 de febrero de 1984. Art. 1.3.
- Gutiérrez Puebla, J., Alventosa, C., Redondo, J. C., Paniagua, E. y García Palomares, J. C. (2002). Accesibilidad peatonal a la red sanitaria de asistencia primaria en Madrid. *Anales de Geografía de la Universidad Complutense*, extra 1, 269–280.
- Madrid Verdugo, E. y Moya Ruano, L. A. (2023). *Manual de estándares urbanísticos para potenciar la salud en nuestras ciudades*. Consejería de Salud y Consumo, Junta de Andalucía. Ficha 2.9, p. 70: equipamientos básicos a menos de 600 m.
