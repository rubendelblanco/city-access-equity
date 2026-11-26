# Guía de estudio

Para entender y poder defender lo hecho hasta ahora. No sustituye a [metodologia.md](metodologia.md), que es la referencia formal: aquí va la idea de cada bloque, por qué se eligió así, qué alternativas había y las preguntas que es fácil que te haga un tutor.

**Cómo usarla:** lee cada bloque y, antes de abrir las respuestas (los desplegables), intenta contestar tú. Si no te sale, vuelve a la sección de la metodología que se indica.

Las cifras son las de los hallazgos de la metodología a 2026-11-25. Si se recalcula algo, manda la metodología.

---

## Mapa general

El trabajo responde a tres preguntas, una por bloque:

1. **¿Cuánto acceso tiene cada sitio?** Un índice por sección censal: médicos por 10 000 habitantes a los que se llega andando, teniendo en cuenta que otros vecinos compiten por los mismos médicos (3SFCA).
2. **¿Está bien repartido?** Cuánta desigualdad hay (Gini), si está agrupada en el espacio (Moran, LISA) y a quién le toca la peor parte (renta y edad).
3. **¿Dónde habría que abrir centros nuevos?** Programación lineal entera (MCLP y p-mediana) para elegir $k$ ubicaciones, y otra vez el bloque 1 para medir cuánto mejora el reparto.

Todo descansa en una **matriz de distancias a pie** $d_{ij}$ entre los puntos de demanda (secciones) y los de oferta (centros), calculada sobre la red de calles de OpenStreetMap.

**Cifras básicas de Madrid:** 2462 secciones censales, 131 barrios, 3 535 865 habitantes (padrón, 1-10-2026), 129 centros de salud con 2366 médicos de familia y pediatras (entre 3 y 43 por centro; mediana 17). Con el efecto borde se añaden 63 centros y 815 secciones de 20 municipios vecinos.

---

## Bloque 0 · Datos y distancias

### Ideas clave
- **Unidad: sección censal**, no barrio ni distrito ([D1](decisiones.md#d1), [D15](decisiones.md#d15)). El modelo reduce cada zona a un punto y supone que toda su población vive ahí. En un barrio grande ese punto puede caer en un parque, lejos de la gente (hallazgo H1: Casa de Campo salía sin acceso). La sección tiene unos 1400 habitantes de mediana y encaja exactamente dentro del barrio, así que el error del punto es pequeño y se puede agregar a barrio sin pérdidas.
- **Distancia por la red, no en línea recta** ([D3](decisiones.md#d3)). A pie, el camino real es en mediana 1,4 veces la línea recta hasta el centro más cercano, y llega a 2,3 veces en el 5 % peor (barreras como la M-30, las vías del tren o el río).
- **Capacidad = médicos** ([D17](decisiones.md#d17)): plazas de medicina de familia más pediatría de la plantilla del SERMAS. Es la capacidad *prevista*, que no depende de la demanda. Las consultas sí dependen de ella, y por eso no se usan como capacidad.
- **La red de OSM cambia** entre descargas, y no por calles nuevas, sino por ediciones del mapa que osmnx convierte en cortes (una calle marcada con aceras aparte). Por eso se guarda en caché y los resultados finales usarán una sola versión.

### Preguntas de defensa

<details><summary>¿Por qué no usar el distrito, que es lo que usa el Ayuntamiento para casi todo?</summary>

Con 21 distritos no hay observaciones suficientes para la estadística espacial, y cada distrito mezcla zonas muy distintas, así que la media tapa las bolsas de mal acceso. Por sección se ven; por barrio ya se diluyen (el I de Moran por barrio no es significativo y por sección sí).
</details>

<details><summary>Si el punto de demanda es el centroide de la sección, ¿no tienes el mismo problema que con el barrio?</summary>

Es el mismo tipo de error, pero mucho menor, porque la sección es pequeña. Además se usa un punto *interior* cuando el centroide cae fuera del polígono. La mejora se comprobó: con secciones, la población sin acceso bajó del 14,3 % al 7,6 % y la conservación de la oferta pasó a cumplirse.
</details>

<details><summary>¿Por qué médicos y no número de centros?</summary>

Con $S_j = 1$, un centro de 3 médicos cuenta igual que uno de 43. El caso de El Pardo lo mostró: su centro pequeño hacía de su sección un valor atípico enorme que dominaba el I de Moran. Con médicos, el atípico desaparece.
</details>

<details><summary>¿Y si la plantilla dotada no está cubierta (vacantes)?</summary>

Es un supuesto declarado: se tratan las plazas como ocupadas. En la ciudad de Madrid las vacantes deberían ser pocas, porque se concentran en municipios pequeños. Si apareciera un dato de plazas cubiertas, bastaría con cambiar $S_j$.
</details>

---

## Bloque 1 · Accesibilidad

Referencia: [metodologia.md](metodologia.md), secciones 1.1 a 1.9.

### 2SFCA: la idea en dos pasos
1. **Cada centro** calcula cuántos médicos tiene por cada habitante de su alrededor: $R_j = S_j / (\text{población a menos de } d_0)$.
2. **Cada sección** suma los $R_j$ de los centros que tiene a menos de $d_0$.

$A_i$ se lee como médicos por habitante a tu alcance, ya descontada la competencia de tus vecinos. Con **decaimiento** $W(d)$, lo cercano pesa más que lo lejano. El gaussiano vale 1 en $d = 0$ y 0 en $d = d_0$.

**Conservación:** $\sum_i P_i A_i = \sum_j S_j$, porque cada médico se reparte entero entre la población que lo tiene a su alcance. Es el test automático más útil: si no se cumple, hay un error en el código o en los datos (así se detectó H1).

### 3SFCA: por qué es el indicador principal
En el 2SFCA, una persona con cinco centros cerca cuenta **entera en los cinco**. La **validación** ([D19](decisiones.md#d19)) lo mostró con datos: la demanda que el 2SFCA atribuye a cada centro no se parece a su población asignada real (Spearman 0,03). El 3SFCA reparte a cada persona entre sus centros con un peso $G_{kj} = W(d_{kj}) / \sum_l W(d_{kl})$, que suma 1 por sección. Así la correlación sube a 0,58 y el error típico baja del 61 % al 23 % ([D20](decisiones.md#d20)).

### Validación
Se compara la demanda del modelo con la **población asignada** de cada centro (tarjetas sanitarias, Observatorio de Resultados del SERMAS). Se usa la correlación de rangos porque las escalas no coinciden, y un error relativo después de reescalar. La referencia mínima es asignar cada sección a su centro más cercano: Spearman 0,67, mejor que cualquier modelo. Tiene sentido, porque la asignación real es por zona básica y se parece mucho a la cercanía.

### Acceso según la asignación oficial
Médicos del grupo de centros que te toca, divididos entre la población de ese grupo ([D21](decisiones.md#d21)). Es el acceso *real* dentro de la organización, frente al *potencial* del 3SFCA. Su Gini es 0,110, frente al 0,281 del 3SFCA. **Conclusión central:** el SERMAS reparte bien los médicos por paciente; la desigualdad viene de *dónde están los centros* respecto a la población.

### Efecto borde
Los de la periferia pueden ir a centros del municipio de al lado, que también atienden a su propia población. Se añaden los centros a menos de $3\bar{d} = 6$ km y las secciones a menos de $2\bar{d} = 4$ km, con $\bar{d} = 2000$ m el mayor umbral ([D24](decisiones.md#d24)).
- **Por qué esas bandas:** un $A_i$ usa centros a $\bar{d}$; cada uno de esos $R_j$ usa secciones a $\bar{d}$ del centro (ya van $2\bar{d}$); y en el 3SFCA el peso $G$ de esas secciones mira todos sus centros ($3\bar{d}$). Se miden en línea recta, que nunca es mayor que la distancia a pie, así que son suficientes, no una aproximación.
- **Resultado:** en Madrid el efecto en el índice es pequeño (el Gini no se mueve), porque el borde es casi todo monte o autopista. Sí cambia la distancia: para 119 000 madrileños el centro más cercano está en otro municipio (El Cañaveral: Coslada a 2,9 km frente a Madrid a 5,5 km).

### Demanda ponderada por edad
Los mayores van más al médico. Una variante del 3SFCA cuenta a cada persona según la frecuentación de su grupo de edad, estimada con las consultas del Observatorio ([D27](decisiones.md#d27)): un mayor de 65 pesa 1,63, un adulto 0,80 y un niño 1,09, normalizado para que la demanda total siga siendo la población.
- **Cómo se estiman los pesos:** pediatría solo ve niños, así que su tasa es una división. Medicina de familia ve adultos y mayores mezclados: se separan con una regresión entre centros (mínimos cuadrados no negativos, sin término independiente).
- **Resultado:** casi no cambia nada (mismo Gini, correlación 0,99 entre barrios). Es una **prueba de robustez**: la conclusión no depende de contar a todos igual.

### Preguntas de defensa

<details><summary>¿No deberían contar más los mayores, que van más al médico?</summary>

Se ha hecho: el 3SFCA ponderado por edad (sección 1.10). Los pesos salen de los propios datos del SERMAS, y el resultado apenas cambia, porque las secciones tienen mezclas de edad parecidas y el 3SFCA promedia sobre muchas secciones. Límites: mide uso, no necesidad, y los pesos de adultos y mayores salen de una regresión ecológica entre centros.
</details>

<details><summary>¿Por qué 1500 m?</summary>

Unos 20 minutos andando ([D29](decisiones.md#d29), sección 1.11). No hay una norma que fije el umbral de este modelo, así que se apoya en cinco argumentos:
- **Normativa:** el Real Decreto 137/1984 solo pone 30 minutos con cualquier medio de transporte; 1500 m a pie quedan por debajo.
- **Urbanismo:** el estándar de proximidad es 600 m, pero solo lo cumple el 41 % de Madrid. Es lo deseable, no un umbral de acceso; el decaimiento gaussiano ya premia estar cerca (un centro a 600 m pesa 0,80).
- **Ayuntamiento:** su estudio de los 15 minutos usa 1,2 km por las calles y da un 87,7 % con centro de salud. Con nuestras distancias sale el 87,2 %, lo que valida la red.
- **El propio sistema:** el 89 % tiene su centro *asignado* a menos de 1500 m.
- **La validación** ajusta mejor con 1500 y 2000 m que con 1000 m.

Y se dan siempre los tres umbrales: las conclusiones se mantienen, las magnitudes no.
</details>

<details><summary>¿Por qué el resultado es tan sensible al umbral?</summary>

Porque el umbral decide quién tiene algún centro a su alcance. Con 1000 m, el 20,9 % de la población no tiene ninguno; con 2000 m, el 5 %. El Gini por sección del 2SFCA gaussiano va de 0,49 a 0,20. Por eso se presentan varios umbrales y no uno solo.
</details>

<details><summary>El 3SFCA cuenta la distancia dos veces (en G y en W). ¿No es un error?</summary>

Es la formulación original de Wan, Zou y Sternberg (2012), y se documenta como límite. La alternativa (el 2SFCA con modelo de Huff, Luo 2014) la cuenta una vez, y en la exploración validó casi igual. Si el tutor lo prefiere, se añade como tercera variante sin tocar lo demás.
</details>

<details><summary>¿Por qué no calibrar el umbral para que la validación salga lo mejor posible?</summary>

Con 129 centros y un modelo tan simple se ajustaría ruido, y se mezclaría la validación con el ajuste: ya no se podría usar como prueba independiente. La validación *informa* la elección del umbral, pero no la fija.
</details>

<details><summary>¿Por qué no se valida el indicador oficial con la población asignada?</summary>

Porque la tabla zona–centro se construyó en parte con ese mismo dato (evidencia «población» en [D21](decisiones.md#d21)). Sería circular.
</details>

<details><summary>¿Qué diferencia hay entre «sin acceso» en el 2SFCA y en el 3SFCA?</summary>

Ninguna: estar sin acceso depende solo de si tienes algún centro a menos de $d_0$, no de cómo se reparte la demanda. Por eso es el mismo porcentaje en los dos (un 7,5 % con el efecto borde).
</details>

---

## Bloque 2 · Desigualdad

Referencia: [metodologia.md](metodologia.md), sección 2.

### Gini ponderado
Cuánto difiere en promedio el acceso entre dos personas al azar, dividido por el doble del acceso medio. 0 es igualdad perfecta. Se pondera por población, porque una sección con 3000 habitantes debe pesar más que una con 300.
- **Por sección 0,281, por barrio 0,142.** No es una contradicción: la media del barrio compensa sus secciones buenas y malas. Es el **MAUP** (problema de la unidad espacial modificable): el resultado depende de la unidad. Se presentan los dos.

### I de Moran y LISA
- **Moran global:** ¿los sitios con acceso parecido tienden a estar juntos? Se usa la contigüidad *queen*: dos zonas son vecinas si comparten algún punto de la frontera ([D16](decisiones.md#d16)). Por sección, $I = 0{,}625$ (agrupación clara); por barrio, $-0{,}023$ (nada).
- **LISA:** el mismo cálculo zona a zona. Clasifica como **bajo-bajo** (bolsa de mal acceso), alto-alto, o islotes. Significación por **999 permutaciones**, porque no hay una distribución teórica fiable.
- **Robustez** ([D18](decisiones.md#d18)): el I depende de $z_i^2$, y una zona extrema puede cambiarle el signo (El Pardo con $S_j = 1$). Se calcula también sobre $\ln(1 + A_i)$ y se informa de cuánto pesa la zona más influyente.
- **Contraste con PySAL:** el I global y la matriz de pesos coinciden exactamente con `esda` y `libpysal`.

### Renta: índice de concentración
Se ordena a la población de la sección más pobre a la más rica y se mira cómo se reparte el acceso ([D22](decisiones.md#d22)). $C < 0$ quiere decir que el acceso se concentra en los de menos renta. **Resultado:** $C = -0{,}044$; el quinto más pobre tiene un 26 % más de acceso que el más rico. Es pequeño frente al Gini (0,28): la desigualdad es sobre todo geográfica, no de renta.
- **Solo el orden de la renta, no su valor**, porque el INE recorta las rentas altas y redondea las medianas.
- **Significación por bootstrap por barrios** ([D28](decisiones.md#d28)). El error típico habitual sería falsamente preciso, porque el acceso y la renta están autocorrelacionados en el espacio. Por eso se remuestrean barrios enteros, no secciones: intervalo de $C$ de −0,071 a −0,019, $p < 0{,}001$. Sale significativo con todos los indicadores.

### Edad
El cociente entre el acceso medio de un grupo y el de toda la población ([D23](decisiones.md#d23)). **Los niños son el grupo peor servido:** −4,8 % de acceso, y un 12,1 % sin centro a 1500 m, frente al 7,5 % general. Viven en los barrios nuevos (Valdebebas, El Cañaveral, Ensanche de Vallecas), donde los equipamientos llegan después que las familias.

### Preguntas de defensa

<details><summary>Si el Gini por barrio es la mitad, ¿cuál es el «verdadero»?</summary>

Ninguno: miden cosas distintas. Por sección mide la desigualdad entre vecindarios pequeños; por barrio, entre barrios, una vez promediado lo de dentro. La sección es la referencia, porque es la unidad en la que se calcula el modelo. Esa dependencia de la unidad es el MAUP, y presentarla es parte del resultado.
</details>

<details><summary>¿Por qué permutaciones y no la aproximación normal del I de Moran?</summary>

La aproximación normal supone condiciones (normalidad, muchas zonas regulares) que con datos asimétricos y muchas secciones a 0 no se cumplen bien. Las permutaciones no suponen ninguna distribución: comparan con lo que saldría si los valores estuvieran colocados al azar.
</details>

<details><summary>Con 2462 contrastes LISA al 5 %, ¿no habrá falsos positivos?</summary>

Sí, del orden del 5 %. Está documentado como limitación, y la corrección FDR es la mejora prevista. También se vio que las clasificaciones cerca de $p = 0{,}05$ cambian según la semilla, así que los recuentos LISA se presentan como aproximados.
</details>

<details><summary>¿El resultado de la renta quiere decir que los ricos están peor atendidos?</summary>

No necesariamente. Hay dos explicaciones que estos datos no distinguen: la red se planificó con más densidad donde vive más gente de renta baja y media, o los ricos usan más la sanidad privada y su demanda real de la pública es menor que la que supone el modelo. Además la relación es ecológica: renta de la sección, no de cada persona.
</details>

<details><summary>¿Por qué el índice de concentración y no una correlación con la renta?</summary>

La correlación pesa igual cada sección, tenga la población que tenga, y no se lee como un reparto entre ricos y pobres. $C$ pondera por población, se interpreta con una curva como la de Lorenz y es la medida estándar de desigualdad socioeconómica en salud (Wagstaff y otros, 1991).
</details>

<details><summary>¿Es significativo un $C$ de −0,044? ¿Por qué remuestreas barrios y no secciones?</summary>

Sí: con el bootstrap por barrios el intervalo al 95 % va de −0,071 a −0,019. Se remuestrean barrios porque las secciones vecinas comparten centros y renta, así que no son observaciones independientes. Remuestreando secciones sueltas el intervalo sale la mitad de ancho, con una precisión que no es real. Por barrio, en cambio, el acceso ya casi no está autocorrelacionado, y hay 131, bastantes para remuestrear. Con distritos como bloques sale casi lo mismo. Límite: la renta sigue algo autocorrelacionada entre barrios vecinos; una regresión espacial sería la comprobación siguiente.
</details>

---

## Bloque 3 · Optimización: dónde abrir centros nuevos

Referencia: [metodologia.md](metodologia.md), sección 3, y [D25](decisiones.md#d25).

### El escenario
**Ampliar la red:** se abren $k$ centros nuevos con médicos nuevos, sin tocar los que ya hay (tampoco los de fuera). Es la pregunta realista: nadie cierra un centro para abrir otro.
- **Candidatos:** el punto de demanda de cada sección del municipio (2462). Ya están sobre la red y son más densos donde vive la gente. Los solares reales quedan como mejora.
- **Tamaño de un centro nuevo:** 17 médicos, la mediana de los centros de Madrid. **Los modelos de localización no lo usan**; solo sirve para evaluar después cada solución con el 3SFCA.

### Los dos modelos
Lo único que necesitan es, para cada sección $i$, su población $P_i$, la distancia a su centro actual más cercano $D_i$ y la distancia a cada candidato $d_{ic}$.

- **MCLP, máxima cobertura** (Church y ReVelle, 1974). **Pregunta:** ¿qué $k$ sitios dan un centro a menos de 1500 m al mayor número de personas que hoy no lo tienen? Solo entran las secciones sin cobertura ($D_i > 1500$). **Por qué es el principal:** con el decaimiento gaussiano y el corte en $d_0$, una sección tiene acceso 0 si y solo si no tiene ningún centro a menos de $d_0$. Así que maximiza *exactamente* cuánto baja la población sin acceso.
- **p-mediana** (Hakimi, 1964). **Pregunta:** ¿qué $k$ sitios reducen más la distancia total a pie, ponderada por población? Cada sección solo puede pasar a un candidato que le quede **más cerca que su centro actual**. Ese recorte deja el problema en 30 789 asignaciones posibles, frente a unos 6 millones sin él.

### Variables y restricciones, en palabras
- $x_c = 1$ si se abre el candidato $c$. Se abren $k$.
- **MCLP:** $z_i = 1$ si la sección $i$ queda cubierta, y solo puede valer 1 si se abre algún candidato a menos de $d_0$ de ella ($z_i \le \sum_{c \in N_i} x_c$). Se maximiza $\sum P_i z_i$.
- **p-mediana:** $y_{ic} = 1$ si la sección $i$ pasa a usar el candidato $c$. Cada sección usa como mucho uno ($\sum_c y_{ic} \le 1$), y solo si está abierto ($y_{ic} \le x_c$). Se maximiza el ahorro $\sum P_i (D_i - d_{ic})\, y_{ic}$.

### Cómo se resuelven
- **Exacto:** programación lineal entera con HiGHS (`scipy.optimize.milp`). **Solo las $x$ se declaran enteras:** fijado qué se abre, la mejor asignación y la cobertura ya salen enteras solas, y declarar menos variables enteras acelera mucho la ramificación. Tarda 0,1 s (MCLP) y 2 s (p-mediana).
- **Voraz:** abrir de uno en uno el que más mejora. Los dos objetivos son **submodulares**, es decir, de rendimientos decrecientes: un sitio aporta menos cuantos más hay ya abiertos. Por eso el voraz garantiza al menos el $1 - 1/e \approx 63\,\%$ del óptimo (Nemhauser, Wolsey y Fisher, 1978). En la práctica: igual que el óptimo en el MCLP, y como mucho a un 0,15 % en la p-mediana.
- **Contraste con `spopt`** (PySAL, con el resolvedor CBC): el mismo óptimo en todos los casos probados.

### Resultados

| | Sin acceso | Distancia media | Gini por sección |
|---|---|---|---|
| Red actual | 264 484 | 820 m | 0,281 |
| MCLP, 5 centros | 158 364 | 752 m | 0,263 |
| MCLP, 10 centros | 116 481 | 735 m | 0,260 |

- Los centros van a los **barrios nuevos**: Ensanche de Vallecas el primero, y luego Mirasierra, Valdefuentes, Lucero y El Cañaveral.
- **Rendimientos decrecientes:** los 5 primeros cubren a 106 000 personas; los 5 siguientes, solo a 42 000 más.
- **Los dos objetivos se separan a partir de 5 centros:** la p-mediana empieza a poner centros en barrios densos que ya están cubiertos, porque acortan el paseo de mucha gente. Es el dilema entre eficiencia y cobertura.
- **El Gini no baja siempre:** un centro de 17 médicos en un barrio poco poblado da allí un acceso muy alto y aumenta la dispersión. Es el argumento para optimizar directamente la equidad (siguiente apartado).

### El modelo de equidad ([D26](decisiones.md#d26))
**Pregunta:** ¿qué $k$ sitios dejan el acceso del 3SFCA lo más igualado posible, es decir, con el menor Gini por sección?
- **Por qué hacen falta heurísticas:** el 3SFCA divide por una demanda que depende de qué se abre, y el Gini ordena los valores. El objetivo no es lineal, así que no vale la programación lineal entera. Tampoco es submodular, así que el voraz no tiene garantía.
- **Tres métodos:**
  - **voraz;**
  - **búsqueda local por intercambio** (Teitz-Bart): se cambia un centro por otro mientras mejore, hasta un óptimo local;
  - **recocido simulado:** como la búsqueda local, pero a veces acepta empeorar, cada vez menos, para salir de los óptimos locales.

  Que métodos distintos lleguen a lo mismo es la señal de calidad, porque el óptimo solo se conoce con 1 o 2 centros.
- **El truco para que sea rápido:** reescribir el 3SFCA con $Q = W^2$ en matriz dispersa y calcular el Gini ordenando ($O(n \log n)$ en vez de $O(n^2)$). Cada evaluación tarda 0,3 ms, y las heurísticas hacen decenas de miles.
- **Resultado:**
  - con 10 centros, Gini por sección 0,242 (MCLP: 0,260) y por barrio 0,102 (MCLP: 0,130);
  - pero 163 000 personas sin acceso, 47 000 más que con el MCLP;
  - los primeros centros van a los mismos barrios nuevos, y los siguientes, a barrios densos ya cubiertos donde muchos compiten por pocos médicos (Guindalera, Delicias, Almagro…).
- **Conclusión:** equidad y cobertura son objetivos distintos, y elegir entre ellos es una decisión política, no técnica.

### Preguntas de defensa

<details><summary>¿Por qué basta con que las x sean enteras?</summary>

Si fijas qué candidatos se abren ($x$ enteras), en el MCLP lo mejor es poner $z_i = 1$ en toda sección que tenga un candidato abierto cerca, y en la p-mediana, mandar cada sección a su candidato abierto que más ahorre. Las dos cosas son enteras sin pedirlo. Así el resolvedor solo ramifica sobre las $x$.
</details>

<details><summary>¿Por qué la solución con 6 centros no contiene siempre a la de 5?</summary>

Porque el óptimo con $k + 1$ puede reorganizar los sitios: dos centros bien colocados pueden sustituir a uno que era el mejor en solitario. Por eso cada $k$ se resuelve por separado. El voraz, en cambio, sí da soluciones anidadas, porque nunca deshace lo que abrió.
</details>

<details><summary>Si el voraz es casi óptimo, ¿para qué el exacto?</summary>

Precisamente para poder afirmar que es casi óptimo: sin el exacto no se puede medir el gap. Con este tamaño el exacto tarda segundos. Las heurísticas tendrán sentido con problemas más grandes o con objetivos no lineales, como la equidad.
</details>

<details><summary>¿Qué es la submodularidad y por qué da el 63 %?</summary>

Una función de conjuntos es submodular si añadir un elemento aporta menos cuanto más grande es el conjunto. La población cubierta lo es: un sitio nuevo cubre a menos gente nueva si ya hay otros abiertos cerca. Para funciones submodulares, monótonas y no negativas con una restricción de cardinalidad, el voraz consigue al menos $(1 - 1/e)$ del óptimo. La cota sale de que cada paso voraz cierra al menos una fracción $1/k$ de lo que falta para el óptimo, y $(1 - 1/k)^k \le 1/e$.
</details>

<details><summary>¿Por qué el MCLP y spopt eligen sitios distintos si dan el mismo óptimo?</summary>

Hay **óptimos alternativos**: dos secciones vecinas que cubren exactamente a la misma población sin cobertura valen lo mismo. Se comprobó que las secciones cubiertas son idénticas; solo cambia cuál de los empatados se elige.
</details>

<details><summary>¿Por qué no se usan las capacidades en los modelos de localización?</summary>

El MCLP y la p-mediana clásicos deciden solo dónde, no cuánto. El efecto en médicos por habitante se mide después, recalculando el 3SFCA con los centros nuevos. Elegir también el tamaño de cada centro con un presupuesto de médicos es una extensión prevista (sección 3.5 de la metodología).
</details>

<details><summary>¿Por qué no se cierran o se mueven centros actuales?</summary>

Porque no es un plan aplicable: los centros tienen edificio y personal. El escenario de reubicar la misma plantilla sí sirve para medir cuánto se pierde por la ubicación actual, y queda como comparación ([D25](decisiones.md#d25)).
</details>

<details><summary>¿Por qué el modelo de equidad deja a más gente sin acceso que el MCLP? ¿No es peor?</summary>

Mide otra cosa. El Gini compara a todos con todos, pesando por población: subir un barrio denso con acceso bajo (decenas de miles de personas) iguala más que dar cobertura a una bolsa pequeña de la periferia. Ninguno de los dos domina al otro: con 10 centros, el MCLP cubre a 47 000 personas más y el de equidad deja el Gini en 0,242 frente a 0,260. Una salida es combinarlos: minimizar el Gini con un mínimo de cobertura, o dibujar la frontera de Pareto (sección 3.5 de la metodología).
</details>

<details><summary>¿Cómo sabes que las heurísticas dan una buena solución si no conoces el óptimo?</summary>

Por tres vías:
- con 1 centro el voraz es exacto, y con 2 se comprobó por fuerza bruta;
- tres métodos distintos llegan al mismo Gini hasta 5 centros, y desde ahí difieren menos de un 0,4 %;
- el recocido, arrancado desde la mejor solución, no la mejora.

No es una demostración, y conviene decirlo así.
</details>

<details><summary>¿Por qué el Gini y no maximizar el acceso del peor (criterio de Rawls)?</summary>

Con 10 centros siguen quedando secciones sin ningún centro a 1500 m, así que el mínimo es 0 para cualquier solución: el objetivo no distingue entre ellas. Los índices de Atkinson con $\varepsilon \ge 1$ o la desviación logarítmica media no están definidos con acceso 0. El Gini funciona con ceros y es la medida que se usa en el resto del trabajo.
</details>

<details><summary>¿Cómo se elige la temperatura del recocido?</summary>

Tiene que ir acorde con cuánto cambia el objetivo entre soluciones vecinas. En Madrid, cambiar un centro mueve el Gini del orden de $10^{-3}$, así que la temperatura baja de $10^{-3}$ a $10^{-6}$. En una instancia pequeña de los tests, donde los cambios son de $10^{-2}$, esa temperatura dejaba el recocido atascado y hubo que subirla. Es un parámetro ajustado a mano, y se dice así.
</details>

---

## Bloque 4 · Arquitectura (por si sale)

- **Los modelos son una librería pura** ([D12](decisiones.md#d12)): reciben matrices y devuelven resultados. No saben de qué ciudad son ni de dónde salen los datos. Por eso se pueden testear con ejemplos a mano y contrastar con PySAL.
- **La ciudad es un parámetro** ([D2](decisiones.md#d2)): todo lo de Madrid está en su configuración y en sus adaptadores de datos.
- **Todo se precalcula** en un pipeline reproducible ([D6](decisiones.md#d6), [D10](decisiones.md#d10)); la web solo muestra. La API queda para los escenarios a medida.
- **Tests de propiedades matemáticas:** la conservación de la oferta, $\sum_i I_i = n I$ en LISA, y el exacto contra la fuerza bruta en problemas pequeños.

---

## Puntos débiles que conviene tener preparados

Mejor sacarlos tú que esperar a que te los saquen:

1. **El umbral de 1500 m** se justifica con argumentos indirectos ([D29](decisiones.md#d29)). No hay datos de cuánto anda de verdad la gente hasta su centro, y se usa una sola velocidad para todos.
2. **Toda la población cuenta como demanda de la sanidad pública**, aunque parte usa seguros privados, sobre todo en los barrios ricos.
3. **Adultos y niños, juntos:** médicos de familia y pediatras se suman frente a toda la población. La demanda ponderada por edad corrige en parte la diferencia de uso, pero no separa la oferta.
4. **La inferencia con la renta es por bootstrap por barrios,** que supone barrios independientes; la renta sigue algo autocorrelacionada entre barrios vecinos. La regresión espacial queda como comprobación ([D28](decisiones.md#d28)).
5. **Los candidatos no son solares reales**, y no se sabe si hay suelo disponible.
6. **La tabla zona–centro está hecha a mano** a partir de evidencias indirectas; el 1,1 % de la población está en zonas sin resolver.
7. **Las referencias bibliográficas están por verificar** antes de citarlas en la memoria.

---

## Autoevaluación rápida

Si puedes contestar esto sin mirar, tienes el trabajo dominado:

1. ¿Qué mide $A_i$ y en qué unidades?
2. ¿Qué propiedad se usa como test del 2SFCA y por qué se cumple?
3. ¿Qué dato demostró que el 2SFCA reparte mal la demanda?
4. ¿Por qué 6 km y 4 km en el efecto borde?
5. ¿Por qué el Gini por barrio es menor que por sección?
6. ¿Qué significa una sección bajo-bajo y cómo se decide que es significativa?
7. ¿Qué signo tiene el índice de concentración y qué significa?
8. ¿Por qué el MCLP maximiza exactamente la reducción de la población sin acceso?
9. ¿Qué garantiza el voraz y por qué?
10. ¿Por qué el modelo de equidad y el MCLP proponen sitios distintos a partir del cuarto centro?
11. ¿Cuál es la conclusión principal del trabajo hasta ahora? *(Pista: la desigualdad de acceso viene de dónde están los centros, no de cuántos médicos tiene cada uno; y los barrios nuevos, con muchos niños, son los peor servidos.)*
