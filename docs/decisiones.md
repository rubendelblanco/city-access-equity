# Registro de decisiones

Cada decisión no trivial (de método, de datos o de alcance) se apunta aquí con su motivo. Sirve para no volver a discutir lo mismo y como material para la memoria (justificación de la metodología).

**Estados:** `provisional` (pendiente de validar; puede cambiar cuando haya tutor) · `aceptada` · `sustituida por Dn`.

Las decisiones no se borran: si cambian, se marcan como sustituidas y se añade una nueva.

---

## Plantilla

```
## Dn · Título corto
- **Fecha:** AAAA-MM-DD
- **Estado:** provisional | aceptada | sustituida por Dm
- **Decisión:**
- **Motivo:**
- **Alternativas descartadas:**
```

---

## D1 · Unidad espacial: barrio o sección censal, no distrito
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:** el análisis se hace por barrio (131 en Madrid), con la opción de bajar a sección censal.
- **Motivo:** con 21 distritos hay muy pocas observaciones para la estadística espacial (I de Moran, LISA) y para medir la desigualdad. Además, el distrito agrega zonas muy heterogéneas.
- **Alternativas descartadas:** distrito (demasiado grueso).

## D2 · La ciudad es un parámetro
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** el código no contiene nada específico de Madrid; cada ciudad tiene su configuración (fuentes, CRS, unidad espacial…).
- **Motivo:** el proyecto se plantea para varias ciudades a medio plazo, aunque se empiece solo con Madrid.

## D3 · Distancias por red viaria, no euclídeas
- **Fecha:** 2026-11-19
- **Estado:** provisional
- **Decisión:** $d_{ij}$ se calcula como camino mínimo sobre el grafo de calles de OpenStreetMap.
- **Motivo:** la distancia en línea recta subestima el coste real de desplazarse, sobre todo cerca de barreras como la M-30, las vías del tren o el río.
- **Alternativas descartadas:** distancia euclídea (se puede usar como referencia para compararla).

## D4 · El núcleo del TFG son los modelos; el monitor es la capa de presentación
- **Fecha:** 2026-11-19
- **Estado:** provisional (validar con el futuro tutor)
- **Decisión:** el peso del trabajo recae en la medición (2SFCA), la desigualdad (Gini, Moran/LISA) y la optimización (p-mediana, MCLP). El monitor visualiza los resultados.
- **Motivo:** un monitor que solo cuente recursos tiene poco contenido de matemática computacional.

## D5 · Stack: Python
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** Python 3.13 con geopandas, osmnx/networkx, PuLP u OR-Tools y Streamlit/Folium.

## D6 · Los datos no se versionan
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** `data/raw/` y `data/processed/` quedan fuera de git. Todo se regenera con scripts y cada fuente se documenta en `datos.md`.
- **Motivo:** tamaño del repositorio, licencias y reproducibilidad.

## D7 · Documentación por capas; las skills, más adelante
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** `CLAUDE.md` funciona como índice breve que apunta a `docs/`. Las skills (`/nueva-fuente`, `/nuevo-recurso`…) se crearán después de haber hecho cada tarea al menos una vez a mano.
- **Motivo:** CLAUDE.md se carga en todas las sesiones, así que conviene que sea corto. Una skill escrita antes de conocer el proceso real suele acabar reescrita.

## D8 · Primer prototipo: centros de salud en Madrid
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** el primer recurso que se implementa de principio a fin es el de los centros de salud.
- **Motivo:** es el recurso con más bibliografía de accesibilidad (el 2SFCA nació para la atención primaria) y con más interés social.

## D9 · Adelantar el trabajo antes de tener tutor, como propuesta modular
- **Fecha:** 2026-11-19
- **Estado:** aceptada
- **Decisión:** se trabaja desde ahora, sin tutor asignado (quedan unos curso y medio de grado), con el objetivo de presentar una propuesta y un prototipo cuando toque elegir tutor.
- **Motivo:** si la propuesta se acepta, aunque sea parcialmente, se ahorra trabajo después. Que sea modular permite aprovechar los bloques que interesen al tutor.
- **Consecuencias:**
  - El enfoque puede cambiar cuando haya tutor; las decisiones de método se mantienen como `provisional`.
  - Hay que priorizar un prototipo demostrable (centros de salud) frente a cerrar todos los bloques.
  - Pendiente: revisar la normativa de TFG de la facultad sobre el trabajo previo a la asignación.
