# Registro de decisiones

Cada decisión no trivial (de método, de datos o de alcance) se apunta aquí con su motivo. Sirve para no volver a discutir lo mismo y como justificación de la metodología.

**Estados:** `provisional` (pendiente de validar; puede cambiar) · `aceptada` · `sustituida por Dn`.

Las decisiones no se borran: si cambian, se marcan como sustituidas y se añade una nueva.

Cada decisión lleva un ancla fija (`<a id="d3"></a>`) para poder enlazarla desde cualquier documento: `[D3](decisiones.md#d3)`. Al citar una decisión, enlázala siempre.

---

## Plantilla

```
<a id="dn"></a>

## Dn · Título corto
- **Fecha:** AAAA-MM-DD
- **Estado:** provisional | aceptada | sustituida por Dm
- **Decisión:**
- **Motivo:**
- **Alternativas descartadas:**
```

---

<a id="d1"></a>

## D1 · Unidad espacial: barrio o sección censal, no distrito
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:** el análisis se hace por barrio (131 en Madrid), con la opción de bajar a sección censal.
- **Motivo:** con 21 distritos hay muy pocas observaciones para la estadística espacial (I de Moran, LISA) y para medir la desigualdad. Además, el distrito agrega zonas muy heterogéneas.
- **Alternativas descartadas:** distrito (demasiado grueso).

<a id="d2"></a>

## D2 · La ciudad es un parámetro
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** el código no contiene nada específico de Madrid; cada ciudad tiene su configuración (fuentes, CRS, unidad espacial…).
- **Motivo:** el proyecto se plantea para varias ciudades a medio plazo, aunque se empiece solo con Madrid.

<a id="d3"></a>

## D3 · Distancias por red viaria, no euclídeas
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:** $d_{ij}$ se calcula como camino mínimo sobre el grafo de calles de OpenStreetMap.
- **Motivo:** la distancia en línea recta subestima el coste real de desplazarse, sobre todo cerca de barreras como la M-30, las vías del tren o el río.
- **Alternativas descartadas:** distancia euclídea (se puede usar como referencia para compararla).

<a id="d4"></a>

## D4 · El núcleo del proyecto son los modelos; el monitor es la capa de presentación
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:** el peso del trabajo recae en la medición (2SFCA), la desigualdad (Gini, Moran/LISA) y la optimización (p-mediana, MCLP). El monitor visualiza los resultados.
- **Motivo:** un monitor que solo cuente recursos tiene poco contenido de matemática computacional.

<a id="d5"></a>

## D5 · Stack: Python
- **Fecha:** 2026-11-19
- **Estado:** sustituida por [D10](#d10)
- **Decisión:** Python 3.13 con geopandas, osmnx/networkx, PuLP u OR-Tools y Streamlit/Folium.

<a id="d6"></a>

## D6 · Los datos no se versionan
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** `data/raw/` y `data/processed/` quedan fuera de git. Todo se regenera con scripts y cada fuente se documenta en `datos.md`.
- **Motivo:** tamaño del repositorio, licencias y reproducibilidad.

<a id="d7"></a>

## D7 · Documentación por capas; las skills, más adelante
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** `CLAUDE.md` funciona como índice breve que apunta a `docs/`. Las skills (`/nueva-fuente`, `/nuevo-recurso`…) se crearán después de haber hecho cada tarea al menos una vez a mano.
- **Motivo:** CLAUDE.md se carga en todas las sesiones, así que conviene que sea corto. Una skill escrita antes de conocer el proceso real suele acabar reescrita.

<a id="d8"></a>

## D8 · Primer prototipo: centros de salud en Madrid
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** el primer recurso que se implementa de principio a fin es el de los centros de salud.
- **Motivo:** es el recurso con más bibliografía de accesibilidad (el 2SFCA nació para la atención primaria) y con más interés social.

<a id="d9"></a>

## D9 · Un prototipo modular, con decisiones provisionales
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** el proyecto se plantea como un prototipo modular para comprobar si la idea funciona con datos reales. Los bloques se pueden usar por separado.
- **Motivo:** comprobar pronto si la idea es viable importa más que cerrar todos los bloques. Que sea modular permite aprovechar cada bloque por su cuenta.
- **Consecuencias:**
  - Las decisiones de método se mantienen como `provisional`, con sus alternativas documentadas, para poder cambiar de enfoque sin rehacer nada.
  - Hay que priorizar un prototipo demostrable (centros de salud) frente a cerrar todos los bloques.

<a id="d10"></a>

## D10 · Stack y arquitectura: pipeline + API ligera + SPA
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:**
  - **Backend** (`backend/`): Python 3.13, gestionado con `uv`. geopandas, osmnx/networkx y PuLP/OR-Tools para el pipeline y los modelos (*al final, la optimización usa `scipy.optimize.milp` con HiGHS y no PuLP: ver [D25](#d25)*); **FastAPI** para la API.
  - **Frontend** (`frontend/`): **Svelte 5 + TypeScript + Vite** (SPA, sin SvelteKit), con **MapLibre GL JS** para el mapa (usado directamente, sin wrappers) y **Observable Plot** para los gráficos. Los tipos de la API se generan a partir del esquema OpenAPI de FastAPI.
  - **Separación de cálculo:** todo lo que no depende de la interacción (accesibilidad, desigualdad, LISA) se **precalcula** en el pipeline. La API solo calcula lo interactivo: simulación de escenarios y optimización.
  - **Toda la matemática vive en Python, una sola vez.** No se reimplementan modelos en JS.
- **Motivo:** el autor es desarrollador web y prefiere herramientas ligeras. Streamlit resulta demasiado rígido para la aplicación final (sigue sirviendo para exploración en `notebooks/`). Svelte es lo más cercano a vanilla JS, pero resuelve la sincronización de estado entre mapa, panel y gráficos. TypeScript detecta en compilación los desajustes con los datos del backend y no tiene coste en tiempo de ejecución.
- **Alternativas descartadas:** Streamlit (rígido), Django (aporta administración, usuarios y ORM, que no hacen falta), vanilla JS (viable, pero obliga a escribir un store y eventos a mano), SvelteKit (rutas y SSR innecesarios), JS con JSDoc (más incómodo que TS con tipos generados).

<a id="d11"></a>

## D11 · Almacenamiento: GeoParquet + DuckDB, sin servidor de base de datos
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** los datos procesados se guardan como **GeoParquet** en `data/processed/<city>/`. Las consultas se hacen con **DuckDB** (embebido, extensión `spatial`). La red viaria se guarda como caché de osmnx (GraphML).
- **Motivo:** el volumen es pequeño (MB), los datos son casi siempre de solo lectura y los escenarios son efímeros. No hace falta un servidor, y GeoParquet se exporta fácilmente a GeoJSON para una versión estática del frontend.
- **Alternativas descartadas:** PostgreSQL + PostGIS (servidor, Docker y migraciones sin beneficio con el volumen actual; queda como salida prevista, ver [D12](#d12)), SQLite/SpatiaLite (peor para análisis).

<a id="d12"></a>

## D12 · Escalabilidad: preparar los puntos de cambio, no la infraestructura
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** los modelos matemáticos son una **librería pura** (reciben matrices y tablas, devuelven resultados) y no saben nada de almacenamiento, API ni ciudad concreta. A su alrededor van capas intercambiables: adaptadores de datos por ciudad y fuente, almacenamiento y API. No se monta infraestructura «por si acaso».
- **Plan si crece:**

| Si pasa… | Cambiamos… |
|---|---|
| Más recursos | Nada: mismo pipeline y misma red |
| Más ciudades | Un adaptador por fuente y ciudad que normaliza a un formato común (el coste está en la heterogeneidad de los datos, no en el cálculo) |
| Más resolución (secciones censales, rejillas) | Calcular la matriz de distancias por lotes o en paralelo; sigue siendo un proceso por lotes |
| Optimización demasiado lenta | Algoritmos (heurísticas, reducir candidatos) y ejecutarla como tarea en segundo plano |
| Más usuarios | Datos estáticos en una CDN; más workers o instancias para la API; caché de escenarios; cola de tareas |
| Cuentas, escenarios guardados, escrituras concurrentes | Migrar a PostgreSQL + PostGIS |
| Hace falta un panel de administración o usuarios | Reconsiderar Django |

- **Motivo:** el valor del proyecto está en los modelos, así que conviene aislarlos. Este plan sirve además como lista de trabajo futuro.

<a id="d13"></a>

## D13 · Idioma: desarrollo en inglés, documentación en español
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** todo lo relativo al desarrollo va **siempre en inglés**: código, identificadores, comentarios, docstrings, mensajes de log y error, tests, endpoints y campos de la API, claves de configuración, mensajes de commit y nombres de rama. La documentación (`docs/`, CLAUDE.md) y los textos visibles de la interfaz van en español. *El README pasa al inglés en [D30](#d30). La interfaz pasa a estar en español e inglés en [D33](#d33).*
- **Motivo:** convención estándar del desarrollo de software. Facilita reutilizar el código, que lo lean otras personas y usarlo como portfolio.
- **Consecuencia:** el paquete pasa a llamarse `city_resources` (antes `recursos_ciudad`) y sus subpaquetes se renombran (`modelos` → `models`, `datos` → `sources`, `almacen` → `storage`, `ciudades` → `cities`).

<a id="d14"></a>

## D14 · Parámetros del prototipo de centros de salud
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:**
  - **Fuente de los centros:** dataset municipal «Sedes. Centros de atención médica» (130 centros de salud), a falta de una fuente del SERMAS. Ver `datos.md`.
  - **Capacidad:** $S_j = 1$ para todos los centros, porque no hay datos de capacidad. *Sustituido por [D17](#d17): plazas de medicina de familia y pediatría.*
  - **Punto de demanda:** el centroide de cada barrio, o un punto interior cuando el centroide cae fuera del polígono. *Sustituido por [D15](#d15): centroides de secciones censales.*
  - **Distancia:** a pie por la red de OpenStreetMap (grafo no dirigido), más la distancia en línea recta desde cada punto a su nodo más cercano. La red cubre el municipio más un margen de 2 km (ampliado a 7 km en [D24](#d24)).
  - **Umbrales y decaimiento:** se calculan $d_0 \in \{1000, 1500, 2000\}$ m con decaimiento binario y gaussiano. Por defecto se muestra gaussiano con 1500 m (unos 20 minutos andando). El análisis de sensibilidad lo hace la propia interfaz. *El umbral se justifica en [D29](#d29).*
  - **Unidades:** centros por cada 10 000 habitantes.
- **Motivo:** cerrar un prototipo completo de principio a fin con los datos disponibles. Cada punto está ligado a una pregunta abierta de `metodologia.md`.
- **Alternativas pendientes:** secciones censales como puntos de demanda (ver el hallazgo H1 en `metodologia.md`), capacidad real de los centros, centros de municipios limítrofes.

<a id="d15"></a>

## D15 · Demanda en secciones censales, resultados agregados por barrio
- **Fecha:** 2026-11-21
- **Estado:** provisional
- **Decisión:** los puntos de demanda del 2SFCA son los centroides de las **secciones censales** (2 462 en Madrid), con la población del padrón por sección. La accesibilidad de cada barrio es la media de sus secciones ponderada por población (`metodologia.md`, sección 1.4). La población de un barrio es la suma de la de sus secciones. Se publican los dos niveles.
- **Motivo:** el centroide del barrio cae en zonas vacías en los barrios grandes (hallazgo H1). La sección censal es la unidad más fina con población oficial, encaja exactamente dentro de los barrios y la publica el propio Ayuntamiento. Con la media ponderada se conserva la oferta total por barrios.
- **Alternativas descartadas:**
  - Centroide del barrio ponderado por población: sigue siendo un único punto, que en barrios con varios núcleos de población puede caer entre ellos.
  - Rejilla regular con población estimada (*dasimetría*): más fina, pero la población de cada celda no es un dato oficial, sino una estimación que habría que justificar.
- **Consecuencia:** resuelve la pregunta abierta 4 y sustituye el punto de demanda de [D14](#d14).

<a id="d16"></a>

## D16 · Autocorrelación espacial: contigüidad queen y 999 permutaciones
- **Fecha:** 2026-11-21
- **Estado:** provisional
- **Decisión:**
  - **Pesos:** contigüidad *queen* (vecinas si comparten al menos un punto de frontera), estandarizada por filas.
  - **Inferencia:** 999 permutaciones con semilla fija; permutación condicional para LISA; $\alpha = 0{,}05$ sin corrección por comparaciones múltiples.
  - **Niveles:** secciones censales y barrios, para todos los indicadores.
  - **Implementación propia** en `models`, sin `libpysal` ni `esda`.
  - Formulación exacta en `metodologia.md`, sección 2.2.
- **Motivo:**
  - Queen es la opción estándar para polígonos que cubren todo el territorio. Además, la cartografía municipal comparte bordes exactos y no tiene islas: cada sección tiene entre 2 y 32 vecinas (mediana 6).
  - Los $k$ vecinos más próximos se pensaron para el caso contrario, con zonas aisladas o de tamaños muy distintos.
  - Implementarlo a mano mantiene la fórmula a la vista, como el resto de modelos, y son pocas líneas.
- **Alternativas descartadas:** $k$ vecinos más próximos, pesos por distancia inversa (introducen otro parámetro sin justificación clara), `esda` (dependencia pesada para dos estadísticos).
- **Pendiente:** corrección FDR, y comprobar si el resultado cambia con contigüidad *rook* o con $k$ vecinos (análisis de sensibilidad).

<a id="d17"></a>

## D17 · Capacidad de los centros de salud: plazas de medicina de familia y pediatría
- **Fecha:** 2026-11-22
- **Estado:** provisional
- **Decisión:** $S_j$ es la suma de plazas de medicina de familia y de pediatría de cada centro, según la plantilla orgánica de personal estatutario de Atención Primaria del SERMAS (`metodologia.md`, sección 1.5). La enfermería se guarda aparte. Las consultas y la población asignada del Observatorio de Resultados se usarán para validar, no como capacidad.
- **Motivo:**
  - Con $S_j = 1$, un centro con 6 médicos cuenta igual que uno con 30; la plantilla corrige esa debilidad del modelo (pregunta abierta 2).
  - Es la capacidad *prevista* por la administración, independiente de la demanda. La actividad (consultas) depende de la propia demanda y mezclaría causa y efecto.
  - Se cruza bien con los centros municipales: 124 de 129 por nombre y los otros 5 con una tabla de equivalencias.
- **Supuesto:** las plazas dotadas se tratan como ocupadas. En la ciudad de Madrid las vacantes deberían ser pocas; son más frecuentes en municipios pequeños y zonas rurales.
- **Alternativas descartadas:**
  - Actividad (consultas ÷ presión asistencial): depende de la demanda.
  - Solo medicina de familia: deja fuera la atención infantil.
  - Separar adultos y niños en dos índices: más preciso, pero duplica el análisis. Queda como mejora.

<a id="d18"></a>

## D18 · Robustez del I de Moran: logaritmo e influencia máxima
- **Fecha:** 2026-11-23
- **Estado:** provisional
- **Decisión:** el I de Moran sobre $A_i$ sigue siendo el resultado principal. Como análisis de robustez, se calcula también sobre $\ln(1 + A_i)$, con $A_i$ en médicos por cada 10 000 habitantes, y se informa de la mayor cuota de una zona en $\sum_i z_i^2$ (`metodologia.md`, sección 2.2). Resuelve la pregunta abierta 9.
- **Motivo:**
  - Con $S_j = 1$, una sola sección (El Pardo) aportaba el 42 % de $\sum_i z_i^2$ y hundía el I. Hace falta un diagnóstico que lo detecte y una versión del estadístico menos sensible a los atípicos.
  - El logaritmo conserva la magnitud de las diferencias (los rangos la pierden) y admite zonas con acceso nulo gracias al $1 +$.
- **Limitación:** $\ln(1 + A_i)$ depende de las unidades de $A_i$: con valores grandes se parece a $\ln A_i$ y comprime mucho; con valores pequeños se parece a $A_i$ y casi no comprime. Por eso se fijan las unidades del indicador.
- **Alternativas descartadas por ahora:**
  - Rangos: más robustos y sin dependencia de unidades, pero pierden la magnitud. Se descartan al cerrar la pregunta abierta 9 (2026-11-25): el logaritmo y la influencia máxima bastan para detectar los atípicos y ver si cambian la conclusión.
  - Excluir zonas aisladas con poca población: exige un criterio de exclusión que habría que justificar.
- **Resultado (2026-11-25, con el 3SFCA):** por barrio, la influencia máxima marca los dos únicos I significativos (Pavones, 12,9 %, con el gaussiano de 1000 m; El Goloso, 13,6 %, con el binario de 2000 m), y los dos dejan de ser significativos sobre el logaritmo. Por sección, todo es robusto (`metodologia.md`, pregunta abierta 9).

<a id="d19"></a>

## D19 · Validación de los modelos de accesibilidad con la población asignada a cada centro
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Decisión:** comparar la demanda que cada modelo atribuye a cada centro ($D_j = \sum_k P_k W(d_{kj})$ en el 2SFCA; $D_j = \sum_k G_{kj} P_k W(d_{kj})$ en el 3SFCA) con su población asignada según el Observatorio de Resultados del SERMAS, mediante la correlación de rangos y un error relativo típico tras reescalar. Se validan **los dos modelos con todos sus umbrales y decaimientos**, siempre frente a la misma referencia, y se compara también con la asignación de cada sección a su centro más cercano. Formulación en `metodologia.md`, sección 1.6.
- **Historia:** se planteó para el 2SFCA, el único modelo que había entonces. Su resultado (correlación de 0,03) motivó el 3SFCA ([D20](#d20)), y desde ese momento la validación se aplica a los dos; es lo que permite justificar el cambio de modelo con datos.
- **Motivo:**
  - Es la única referencia observada de cuánta población atiende cada centro; sin ella, el umbral y el decaimiento solo se justifican con la bibliografía.
  - La correlación de rangos no depende de la escala, y hace falta porque las áreas de captación del modelo se solapan y la asignación real no.
  - La regla del centro más cercano da un punto de comparación: indica cuánto se acerca a la realidad un modelo sin parámetros.
  - Validar los modelos frente a la misma referencia y con las mismas métricas permite compararlos entre sí, no solo con la realidad.
- **Alternativas descartadas:**
  - Calibrar $d_0$ minimizando el error: con 129 centros y un modelo tan simple, ajustaría ruido y mezclaría la validación con el ajuste. Se deja como información para la pregunta abierta 3.
  - Usar las consultas como referencia: dependen de la frecuentación y de la plantilla, no solo de la población.

<a id="d20"></a>

## D20 · Indicador principal: 3SFCA, con el 2SFCA como comparación
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Decisión:** el indicador de accesibilidad principal pasa a ser el 3SFCA de Wan, Zou y Sternberg (2012), que reparte la población de cada sección entre los centros a su alcance con el peso de selección $G_{kj} = W(d_{kj}) / \sum_l W(d_{kl})$ (`metodologia.md`, sección 1.7). El 2SFCA se sigue calculando con los mismos umbrales y decaimientos, para comparar. Resuelve la pregunta abierta 10.
- **Motivo:**
  - La validación ([D19](#d19)) muestra que la demanda que el 2SFCA atribuye a cada centro no se parece a la población asignada real (correlación de rangos de 0,03), por el doble recuento de quien tiene varios centros cerca. Repartiendo la demanda, como hace el 3SFCA, sube a 0,58 en la exploración.
  - Conserva lo bueno del 2SFCA: la misma unidad (médicos por 10 000 habitantes), la conservación de la oferta y la misma población sin acceso.
  - Mantener las dos versiones permite enseñar el problema y su corrección, y cambiar la elección sin rehacer nada ([D9](#d9)).
- **Alternativas descartadas por ahora:**
  - 2SFCA con modelo de Huff (Luo, 2014): reparte la demanda sin contar la distancia dos veces. En la exploración valida casi igual; se puede añadir como tercera variante.
  - Incluir el tamaño del centro en la elección: tiene sentido para hospitales, no para la atención primaria, donde la asignación es por zona.

<a id="d21"></a>

## D21 · Tabla zona básica de salud–centro, construida a mano con tres tipos de evidencia
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Resuelve:** la pregunta abierta 1 de `metodologia.md` (acceso potencial frente a asignación oficial): se calculan los dos y se comparan (sección 1.8).
- **Decisión:** relacionar cada una de las 136 zonas básicas de salud que tocan Madrid con el centro o centros que la atienden, en una tabla versionada (`backend/src/city_resources/cities/madrid_health_zones.csv`). Cada fila indica la evidencia y la confianza:
  - **nombre** (alta): la zona y el centro se llaman igual tras normalizar; 94 filas.
  - **ubicación** (30 filas; alta en 28): el centro está dentro de la zona y es el único candidato razonable, o los centros que comparten la zona suman su población.
  - **población** (18 filas): zonas sin centro propio en los datos, o centros situados fuera de su zona. Se asigna la zona al centro vecino cuya población asignada (Observatorio de Resultados) excede la de sus propias zonas en una cantidad parecida a la población de la zona. Alta cuando el exceso coincide y no hay otro candidato (por ejemplo, Montecarmelo y Mirasierra, General Moscardó e Infanta Mercedes); media o baja cuando hay varios candidatos o el ajuste es flojo.
  - **sin resolver**: Antonio Leyva y Peña Prieta (ningún vecino tiene el exceso necesario), y Pozuelo-Estación y Rivas-1º de Mayo, atendidas por centros de fuera del municipio.
- **Comprobación:** agrupando centros y zonas conectados por la tabla, la población asignada dividida entre la de las zonas tiene mediana 1,05 y rango intercuartílico 0,99–1,11 (119 grupos), frente a 1,06 y 0,98–1,15 con solo las coincidencias de nombre, que además dejaban casos de 0,32 y 2,38. Quedan cinco grupos fuera de 0,8–1,3 sin explicar (Gandhi y Simancas comparten el desajuste; Los Rosales 1,93; Castelló 1,44; San Andrés 1,39; General Oráa 0,72). Por población, el 94,9 % de los habitantes vive en zonas con relación de confianza alta, el 2,5 % media, el 1,5 % baja y el 1,1 % (37 500 personas) en zonas sin resolver.
- **Motivo:** ninguna fuente pública encontrada da esta relación (ver `datos.md`). La población asignada permite contrastar la tabla con un dato independiente de cómo se construyó por nombre y ubicación.
- **Riesgo:** la evidencia por población usa el mismo dato que la validación del modelo ([D19](#d19)). Para no mezclar, la tabla no debe usarse para validar el 2SFCA o el 3SFCA, solo para construir un indicador basado en la asignación oficial.
- **Alternativas descartadas:**
  - Asignar cada zona al centro que cae dentro de su polígono: falla en 41 casos, porque muchos centros están en el límite de su zona.
  - Preguntar a la Consejería de Sanidad por la relación oficial: sería lo mejor, pero no depende de nosotros; queda como mejora.

<a id="d22"></a>

## D22 · Relación con la renta: índice de concentración y quintiles, por sección
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Decisión:** medir si el peor acceso les toca a los que tienen menos renta con el índice de concentración $C$ del acceso ordenado por la renta de la sección y con el acceso medio por quintil de renta, sin contraste de significación por ahora (`metodologia.md`, sección 2.3). Detalles:
  - **Renta:** Atlas de Distribución de Renta de los Hogares (INE), último año disponible (2024), que usa el mismo seccionado que el padrón y los límites municipales.
  - **Medida principal:** mediana de la renta por unidad de consumo. **Robustez:** renta neta media por persona.
  - **Nivel:** solo sección censal.
  - **Indicadores:** todos (3SFCA, 2SFCA y oficial), más la distancia al centro más cercano y la distancia de más al centro asignado.
- **Motivo:**
  - El índice de concentración es la medida estándar de desigualdad *socioeconómica* en salud: resume en un número con signo si algo se concentra en los ricos o en los pobres, y se lee en una curva, como el Gini.
  - Los quintiles se entienden sin fórmulas («el 20 % más pobre tiene X médicos por 10 000 habitantes; el 20 % más rico, Y»).
  - La renta por unidad de consumo tiene en cuenta el tamaño del hogar, así que compara mejor el nivel de vida que la renta por persona o por hogar. La mediana se ve menos afectada que la media por unas pocas rentas muy altas dentro de la sección.
  - Por sección porque es la unidad del dato: el barrio exigiría promediar medianas.
  - Medidas basadas en el orden de la renta, no en su valor: el INE recorta las rentas más altas y agrupa las medianas en tramos (`datos.md`), así que una correlación lineal o una regresión sobre el valor estarían distorsionadas en la cola alta.
  - Sin p-valores porque el acceso y la renta están autocorrelacionados en el espacio, y el error típico habitual sería demasiado optimista (pregunta abierta 11).
- **Alternativas descartadas por ahora:**
  - Solo la correlación entre acceso y renta: no se interpreta como reparto entre ricos y pobres y pesa igual cada sección, tenga la población que tenga.
  - Regresión espacial del acceso sobre la renta: más potente, pero añade un modelo con sus propios supuestos; queda como extensión.
  - Índice de concentración corregido (Erreygers o Wagstaff): pensados para variables acotadas, como una proporción; el acceso no tiene máximo natural.

<a id="d23"></a>

## D23 · Acceso por grupos de edad: menores de 14, 65 o más y 80 o más
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Decisión:** comparar el acceso medio de tres grupos de edad con el de toda la población: menores de 14 años (0 a 13), 65 o más y 80 o más (`metodologia.md`, sección 2.4). Para cada uno: el cociente $\bar{A}_g / \bar{A}$, la proporción sin acceso y en secciones bajo-bajo, y la distancia media al centro más cercano y al asignado. Para todos los indicadores, por sección, con el padrón por edad simple.
- **Motivo:**
  - Son los grupos que más usan la atención primaria. Los de 80 o más son además los que peor andan, así que la distancia a pie les pesa más.
  - El corte en los 14 años sigue los tramos del Observatorio de Resultados (pediatría hasta los 13 años), lo que deja preparada una extensión con la oferta de pediatría separada. Se aparta del grupo demográfico habitual de 0 a 14 años, que mezclaría un año de población adulta para el centro de salud.
  - El cociente es fácil de leer y de explicar («los mayores tienen un X % menos de acceso que la media»), y el padrón por sección ya trae la edad: no hace falta ninguna fuente nueva.
- **Alternativas descartadas por ahora:**
  - Ponderar la demanda por edad: cambia el modelo de acceso, no cómo se reparte; es la pregunta abierta 6.
  - Un índice de concentración ordenado por la proporción de mayores de la sección: mezcla la composición de la sección con el acceso y se lee peor que el cociente.
  - Grupos por nacionalidad: el padrón la trae y sería fácil añadirlos, pero la pregunta es la edad; quedan como extensión.

<a id="d24"></a>

## D24 · Efecto borde: centros a menos de 6 km y secciones a menos de 4 km del municipio
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Resuelve:** la pregunta abierta 5 de `metodologia.md`.
- **Decisión:** calcular el acceso con los centros públicos de atención primaria a menos de 6 km del límite municipal ($3\bar{d}$) y las secciones censales a menos de 4 km ($2\bar{d}$), con la red peatonal a menos de 7 km, y dar resultados solo para las secciones del municipio (`metodologia.md`, sección 1.9). Detalles:
  - **Centros de fuera:** ubicación del registro de centros sanitarios de la Comunidad de Madrid (tipo «Centro de salud», dependencia del SERMAS). Ese registro no trae el nombre, así que cada centro se cruza con la plantilla del SERMAS mediante una tabla versionada (`backend/src/city_resources/cities/madrid_neighbour_centres.csv`), con la evidencia de cada fila: el nombre de la zona básica de salud en la que está el centro, el nombre del centro en OpenStreetMap a menos de 200 m, la dirección o la población asignada (como en [D21](#d21)).
  - **Centros sin fila propia en la plantilla:** se excluyen, porque sus médicos ya cuentan en el centro del que dependen. La población de la zona lo confirma en Boadilla («Infante Don Luis de Borbón», anexo de «Condes de Barcelona») y en Velilla de San Antonio (de Mejorada del Campo).
  - **Secciones de fuera:** límites del INE a 1 de enero de 2024 y población del Atlas de Distribución de Renta del INE de 2024.
- **Motivo:**
  - Las bandas son las mínimas que dejan exactos los índices de las secciones del municipio, y no dependen de la ciudad: salen del mayor umbral.
  - Sin ellas, las secciones del borde pierden la oferta de al lado y los centros del borde, la demanda de al lado: los dos errores van en sentidos opuestos y no se compensan.
- **Alternativas descartadas:**
  - Solo los centros de fuera, sin su población: daría a los vecinos del borde una oferta que en realidad comparten, y sobrestimaría su acceso.
  - Toda la Comunidad de Madrid: mucho más cálculo (red y distancias) sin cambiar nada dentro del municipio.
  - Geocodificar los nombres de la plantilla: los nombres son ambiguos fuera de contexto y los geocodificadores públicos no reconocen centros de salud de forma fiable.
- **Resultado:** en Madrid el efecto es pequeño en el acceso (el Gini y la población sin acceso apenas cambian) y grande en la distancia al centro más cercano en algunos barrios del borde, como El Cañaveral (`metodologia.md`, hallazgos).


<a id="d25"></a>

## D25 · Optimización: ampliar la red con centros nuevos de plantilla típica
- **Fecha:** 2026-11-24
- **Estado:** provisional
- **Decisión:** el escenario principal de optimización es **abrir $k$ centros nuevos**, con médicos nuevos, manteniendo abiertos y con su plantilla todos los centros actuales, incluidos los de fuera del municipio ([D24](#d24)). Detalles (`metodologia.md`, secciones 3.0 a 3.3):
  - **Modelos:** máxima cobertura (MCLP) con $d_0 = 1500$ m como principal, porque maximiza exactamente cuánto baja la población sin acceso, y p-mediana como segundo objetivo (distancia total).
  - **Tamaño de un centro nuevo:** la mediana de la plantilla de los centros del municipio (17 médicos de familia y pediatras en Madrid). Solo se usa para evaluar las soluciones con el 3SFCA; los modelos de localización no la usan.
  - **Candidatos:** los puntos de demanda de las secciones censales del municipio.
  - **Resolución:** exacta con programación lineal entera (`scipy.optimize.milp`, con HiGHS) y voraz para comparar. Se usa scipy y no PuLP porque PuLP no trae ningún resolvedor instalado en este entorno, y scipy ya es dependencia.
  - **Cálculo:** el pipeline precalcula las soluciones para $k = 1, \dots, 10$ y las evalúa. La API calculará más adelante los escenarios a medida ([D10](#d10)).
- **Motivo:**
  - Es la pregunta realista: los centros se abren con plantilla propia, nadie cierra uno para abrir otro.
  - Encaja con el hallazgo de [D21](#d21): la plantilla de cada centro va acorde con su población, y lo que marca la diferencia es dónde están los centros.
  - Las secciones como candidatos ya están sobre la red, son más densas donde vive la gente y no necesitan datos nuevos.
- **Alternativas:**
  - **Reubicar la misma plantilla** entre centros actuales y nuevos. Mide cuánto se pierde por la ubicación actual, pero no es un plan aplicable. Queda como escenario de comparación (sección 3.5).
  - **Solares de equipamiento reales** como candidatos: más realistas, pero hace falta encontrar y limpiar ese dato (pregunta abierta 7).
  - **Rejilla regular:** no aporta nada frente a las secciones y pone candidatos en zonas sin vivienda.

<a id="d26"></a>

## D26 · Objetivo de equidad: minimizar el Gini del 3SFCA con heurísticas
- **Fecha:** 2026-11-25
- **Estado:** provisional
- **Decisión:** añadir un tercer modelo de localización que elige los $k$ centros nuevos que dejan el menor Gini ponderado por población del 3SFCA por sección (gaussiano, 1500 m), en el mismo escenario de ampliación de [D25](#d25) (`metodologia.md`, sección 3.4). Se resuelve con un voraz, una búsqueda local por intercambio desde el voraz y un recocido simulado desde soluciones al azar, y se presenta la mejor solución encontrada.
- **Motivo:**
  - El Gini es la medida de desigualdad que ya se usa en todo el trabajo, así que el objetivo y su evaluación hablan el mismo idioma.
  - El MCLP y la p-mediana no miran el reparto, y con ellos el Gini no baja de forma monótona (hallazgos de «Centros nuevos»).
  - El objetivo no es lineal ni submodular, así que es el caso natural para comparar heurísticas, que era un objetivo del bloque 3 desde el principio.
  - La reescritura del 3SFCA con matrices dispersas y el Gini por ordenación hacen que cada evaluación cueste menos de un milisegundo, y así las heurísticas caben en el pipeline.
- **Alternativas descartadas por ahora:**
  - **Maximizar el acceso mínimo** (criterio de Rawls): con 10 centros siguen quedando secciones sin ningún centro a 1500 m, así que el mínimo es 0 para cualquier solución y el objetivo no distingue entre ellas.
  - **Índice de Atkinson o desviación logarítmica media (Theil L):** con $\varepsilon \ge 1$ el de Atkinson, y la desviación logarítmica siempre, no están definidos con acceso 0, que tienen 264 000 personas. El Theil T sí lo está, pero no aporta nada claro frente al Gini, que ya es la medida del resto del trabajo.
  - **Gini por barrio:** depende de cómo se agrupan las secciones (MAUP); la sección es el nivel de referencia.
  - **GRASP:** otra metaheurística posible; con dos métodos que se contrastan entre sí basta por ahora.
  - **Combinar equidad y cobertura** (Gini con un mínimo de población cubierta, o frontera de Pareto): queda como extensión (sección 3.5).
- **Resultado:** con 10 centros, el Gini por sección baja a 0,242 (MCLP: 0,260), pero quedan 47 000 personas más sin acceso que con el MCLP: a partir del cuarto centro, el modelo prefiere barrios densos ya cubiertos con poco acceso por habitante (`metodologia.md`, hallazgos de «Equidad»).

<a id="d27"></a>

## D27 · Demanda ponderada por edad, con la frecuentación del Observatorio de Resultados
- **Fecha:** 2026-11-26
- **Estado:** provisional
- **Resuelve:** la pregunta abierta 6 de `metodologia.md`.
- **Decisión:** añadir un modelo de acceso más, el 3SFCA con la demanda de cada sección ponderada por edad (`metodologia.md`, sección 1.10). Los pesos son la frecuentación relativa de tres grupos (0 a 13, 14 a 64 y 65 o más años), estimada con los centros de toda la Comunidad en el Observatorio de Resultados:
  - pediatría: consultas de pediatría entre la población asignada de 0 a 13 años;
  - adultos y mayores: mínimos cuadrados no negativos de las consultas de medicina de familia de cada centro sobre su población asignada de 14 a 64 y de 65 o más.

  Se normalizan para que la demanda del municipio sume su población. El 3SFCA sin ponderar sigue siendo el indicador principal; el ponderado se calcula para todos los umbrales y decaimientos y se compara con él.
- **Motivo:**
  - Los mayores van más al médico, y el acceso sin ponderar trata igual a un barrio de jubilados que a uno de veinteañeros.
  - El Observatorio ya se descarga para la validación ([D19](#d19)): no hace falta ninguna fuente nueva, y los pesos son de la propia Comunidad y del mismo año.
  - Tres grupos son los que los datos identifican: con tramos más finos (65 a 74 y 75 o más) la regresión da estimaciones inestables, con los de 75 o más por debajo de los de 65 a 74.
- **Alternativas descartadas por ahora:**
  - **Frecuentación nacional por edad del SIAP** (Ministerio de Sanidad): no es de Madrid y habría que añadir una fuente. Sirve para contrastar los pesos.
  - **Pesos de fórmulas de capitación** de la bibliografía: de otros sistemas sanitarios, y suelen incluir sexo y morbilidad, que aquí no hay.
  - **Separar la oferta de pediatría y la de medicina de familia,** cada una con su población: más preciso para los niños, pero cambia también la oferta; queda como extensión (sección 2.4).
- **Resultado (2026-11-26):** pesos de 1,09 (0 a 13 años), 0,80 (14 a 64) y 1,63 (65 o más), con $R^2 = 0{,}83$ en 261 centros. El acceso apenas cambia: mismo Gini por sección (0,281), correlación de 0,99 entre barrios y validación algo mejor (0,586 frente a 0,579). Sirve como prueba de robustez del indicador principal (`metodologia.md`, hallazgos).

<a id="d28"></a>

## D28 · Inferencia de la relación con la renta: bootstrap por barrios
- **Fecha:** 2026-11-26
- **Estado:** provisional
- **Resuelve:** la pregunta abierta 11 de `metodologia.md`.
- **Decisión:** dar intervalos de confianza al 95 % y p-valores del índice de concentración, del cociente entre el quintil de menos renta y el de más, y de la correlación de rangos, remuestreando barrios enteros con reemplazamiento ($B = 2000$, intervalo de percentiles, semilla fija). Sección 2.3 de `metodologia.md`.
- **Motivo:**
  - Las secciones no son independientes: un error típico que lo suponga daría una precisión falsa.
  - Por barrio, la autocorrelación del acceso es casi nula, y hay 131: bloques grandes y numerosos a la vez.
  - Se aplica tal cual al índice de concentración, sin suponer ninguna distribución, y se explica en dos frases.
- **Alternativas descartadas por ahora:**
  - **Regresión espacial** (modelo de error espacial del acceso sobre la renta): es lo estándar en econometría espacial, pero mide otra cosa (una pendiente, no el índice de concentración) y depende de la matriz de pesos. Queda como comprobación.
  - **Permutaciones que conservan la autocorrelación** (por ejemplo, rotando el mapa de la renta): más difíciles de hacer bien en un municipio de forma irregular.
  - **Distritos como bloques:** solo 21, demasiado pocos para el bootstrap.
- **Resultado (2026-11-26):** la relación es significativa con todos los indicadores de acceso y las dos medidas de renta. Con el 3SFCA gaussiano de 1500 m, $C = -0{,}044$, con un intervalo de −0,071 a −0,019 y $p < 0{,}001$. Con distritos como bloques sale casi igual; con secciones sueltas, el intervalo sería la mitad de ancho (`metodologia.md`, hallazgos).

<a id="d29"></a>

## D29 · Umbral de captación: 1500 m a pie
- **Fecha:** 2026-11-26
- **Estado:** provisional
- **Resuelve:** la pregunta abierta 3 de `metodologia.md`.
- **Decisión:** el umbral principal de la atención primaria es 1500 m a pie por la red de calles, unos 20 minutos. Se mantienen 1000 y 2000 m, con los dos decaimientos, como análisis de sensibilidad. No se usa el transporte público para la atención primaria en ciudad. Justificación completa en la sección 1.11 de `metodologia.md`.
- **Motivo:**
  - **Normativa:** el Real Decreto 137/1984 solo fija 30 minutos con cualquier medio, entre municipios de una misma zona; 1500 m a pie quedan por debajo.
  - **Estándares urbanísticos:** 600 m es la proximidad deseable, pero en Madrid solo la cumple el 41 % de la población. Como umbral mediría el estándar, no el acceso.
  - **Estudio municipal de los 15 minutos (2023):** 1,2 km por la red de calles, con el 87,7 % de la población a esa distancia de un centro de salud. Con nuestras distancias sale el 87,2 %, lo que también valida la red.
  - **Distancia al centro asignado:** el 89 % de la población lo tiene a menos de 1500 m (percentil 90: 1563 m).
  - **Validación:** 1500 y 2000 m ajustan mejor que 1000 m ([D19](#d19)).
- **Alternativas descartadas por ahora:**
  - **600 m (estándar urbanístico):** deja sin acceso a la mayoría.
  - **2000 m:** ajusta algo mejor en la validación, pero son más de 30 minutos a ritmo lento, y 1500 m ya cubren casi el percentil 90 de la distancia al centro asignado.
  - **Calibrar $d_0$ con la validación:** el ajuste mejora poco de 1500 a 2000 m, y elegir el umbral solo por ajuste dejaría el indicador sin una interpretación clara.
  - **Tiempo en transporte público:** apenas acorta recorridos de 1 a 2 km y complica el modelo; queda para los hospitales.

<a id="d30"></a>

## D30 · Repositorio público en GitHub, con el README en inglés
- **Fecha:** 2026-11-26
- **Estado:** aceptada
- **Decisión:** el proyecto se publica como repositorio público, `city-access-equity`. El `README.md` va en inglés, con capturas del mapa, y presenta el proyecto a cualquier lector. La documentación técnica de `docs/` sigue en español, y el desarrollo, en inglés ([D13](#d13)). El código se publica con licencia MIT; los datos conservan la licencia de cada fuente.
- **Motivo:** el README es lo que lee quien llega al repositorio, y en inglés lo entiende cualquiera. Traducir toda la documentación no compensa por ahora.
- **Alternativas descartadas por ahora:** traducir `docs/` al inglés; mantener el repositorio privado.

<a id="d31"></a>

## D31 · Despliegue: imagen Docker estática con nginx
- **Fecha:** 2026-11-27
- **Estado:** aceptada (provisional)
- **Decisión:** el mapa se despliega como una imagen Docker con nginx que sirve el frontend compilado y los datos del pipeline (`Dockerfile` y `deploy/nginx.conf.template` en la raíz). No incluye la API: hoy solo tiene `/health`, y los escenarios de centros nuevos se precalculan en el pipeline ([D10](#d10)). Los datos se toman, por defecto, de los que ya ha generado el pipeline en `frontend/public/data/<ciudad>/`; con `--build-arg DATA=pipeline` se ejecuta el pipeline completo dentro de la propia construcción. El contenedor escucha en el puerto de la variable `PORT` (8080 por defecto), como piden la mayoría de plataformas. Una GitHub Action (`.github/workflows/docker.yml`) construye la imagen, la prueba y la publica en GitHub Container Registry (`ghcr.io/rubendelblanco/city-access-equity`) como imagen pública. Los datos los toma de la release `data` del repositorio (`web-data-<ciudad>.tar.gz`, la salida del pipeline para el mapa), no de una ejecución del pipeline: la plantilla del SERMAS en comunidad.madrid no se puede descargar desde las máquinas de GitHub: un filtro antibots de la web rechaza las peticiones automáticas que vienen de servidores en la nube (detalles en `datos.md`; las otras 11 fuentes sí responden). Se ejecuta cuando cambia el código que entra en la imagen, o a mano después de subir datos nuevos.
- **Motivo:** la aplicación que ve el usuario es estática (unos 9 MB de datos), así que una imagen de nginx de unos 100 MB basta y se puede desplegar en cualquier sitio. Construir a partir de los datos ya generados es rápido y despliega exactamente los resultados revisados. El pipeline dentro de Docker tarda unos 20 minutos, descarga cerca de 1 GB de fuentes externas y puede dar cifras algo distintas si OpenStreetMap ha cambiado (ver `datos.md`, «Red viaria peatonal»), por eso queda como opción.
- **Sobre GitHub Container Registry:** para imágenes públicas, el almacenamiento y la descarga son gratis, se pueden descargar sin cuenta y GitHub se compromete a avisar con un mes de antelación si cambia la política (documentación de facturación de GitHub Packages, consultada el 2026-11-27). Los minutos de Actions son gratis en repositorios públicos.
- **Alternativas descartadas por ahora:** alojamiento estático sin Docker (GitHub Pages, Netlify…), igual de válido pero más atado a una plataforma (después se adoptó GitHub Pages como demo pública, junto a la imagen: [D32](#d32)); incluir la API en la imagen, que tendrá sentido cuando calcule escenarios a demanda; ejecutar siempre el pipeline al construir; ejecutar el pipeline en la Action con una copia del PDF de la plantilla como respaldo (reproducible desde cero, pero 15 minutos por construcción, dependiente de 11 servidores externos y con cifras que pueden diferir algo de las documentadas); publicar en Docker Hub, que limita las descargas anónimas; reconstruir la imagen en cada push, que descargaría los datos aunque solo cambie la documentación.

<a id="d32"></a>

## D32 · Demo pública en GitHub Pages
- **Fecha:** 2026-12-13
- **Estado:** aceptada (provisional)
- **Decisión:** el mapa se publica también como web estática en GitHub Pages (https://rubendelblanco.github.io/city-access-equity/). Una GitHub Action (`.github/workflows/pages.yml`) descarga los datos de la release `data`, como la de la imagen Docker ([D31](#d31)), compila el frontend con la ruta base del repositorio (`vite build --base=/city-access-equity/`) y lo despliega. El frontend construye las rutas de los datos a partir de `import.meta.env.BASE_URL`, así que funciona igual en la raíz de un dominio (Docker, desarrollo) que bajo una subruta (Pages). Se ejecuta cuando cambia el frontend, o a mano después de subir datos nuevos.
- **Motivo:** quien visita el repositorio puede ver el mapa con un clic, sin Docker ni servidor propio. Es gratis para repositorios públicos y no hay nada que mantener. La imagen Docker sigue siendo la forma de desplegarlo en una infraestructura propia.
- **Alternativas:** Cloudflare Pages o Netlify (requieren otra cuenta y no aportan nada para una web de este tamaño); un servidor propio con la imagen Docker (coste y mantenimiento sin necesidad mientras no haya API a demanda).

<a id="d33"></a>

## D33 · Interfaz en español e inglés
- **Fecha:** 2026-12-14
- **Estado:** aceptada (provisional)
- **Decisión:** el mapa tiene un selector ES/EN. Los textos de la interfaz salen de dos diccionarios con la misma forma (`frontend/src/i18n/es.ts`, la referencia, y `en.ts`, tipado contra él para que no falte ninguna clave), y el recorrido guiado de cada ciudad guarda el texto de cada paso en los dos idiomas (`frontend/src/stories/madrid.ts`), mientras que la vista del mapa, el foco y el gráfico de cada paso son comunes. Los números se formatean según el idioma (`es-ES` o `en-GB`). Al abrir el mapa se usa, por orden: `?lang=` en la URL (para enlaces compartidos), la última elección guardada en el navegador y el idioma del navegador (español si empieza por `es`, inglés si no). Los nombres de lugares, barrios y centros no se traducen.
- **Motivo:** el repositorio es público y su README está en inglés ([D30](#d30)); quien llega desde él no tiene por qué leer español. Con dos idiomas y unos cien textos, un módulo propio de unas decenas de líneas basta.
- **Alternativas descartadas por ahora:** una librería de internacionalización (svelte-i18n, Paraglide), que tendrá sentido si se añaden más idiomas o formas plurales complejas; traducir solo el panel y dejar el recorrido en español.
