# Planteamiento

**Título:** Equidad espacial en el acceso a servicios públicos: medición, análisis y optimización

**Estado:** proyecto personal, empezado el 2026-11-19. Primera ciudad: Madrid; primer recurso: centros de salud.

## Contexto y objetivo

- La idea: medir con modelos matemáticos quién tiene buen acceso a los servicios públicos de su ciudad, si ese acceso se reparte de forma justa y dónde convendría abrir servicios nuevos.
- El objetivo del proyecto es comprobar si la idea funciona de verdad con datos reales, y no solo sobre el papel. Por eso:
  - **Un prototipo completo, de principio a fin:** descarga de datos, modelos, validación con datos reales y un mapa interactivo.
  - **Modular.** Los bloques (medición, desigualdad, optimización, monitor) se pueden usar por separado.
  - **Decisiones provisionales y documentadas.** Cada elección de método queda registrada con su motivo y sus alternativas, para poder cambiarla sin rehacer nada ([D9](decisiones.md#d9)).

## Idea

Un monitor de recursos públicos por zona de una ciudad. Se empieza con Madrid, pero el diseño debe permitir añadir otras ciudades (la ciudad es un parámetro).

El monitor (mapa/dashboard) es la parte visible. El núcleo del proyecto son los modelos matemáticos que hay detrás: medir el acceso, analizar la desigualdad y optimizar la localización.

## Recursos a analizar

- Centros de salud (**prototipo inicial**)
- Juntas municipales de distrito
- Otros equipamientos: bibliotecas, polideportivos, colegios, centros de mayores…

## Unidad espacial

Barrio (131 en Madrid) o sección censal, no distrito (ver [D1](decisiones.md#d1)).

## Bloques del trabajo

### 1. Medición de la accesibilidad
- Contar recursos por zona no basta: hay que tener en cuenta la población, la distancia y la competencia entre zonas por el mismo recurso.
- Método **2SFCA** (*Two-Step Floating Catchment Area*) y sus variantes: E2SFCA, con decaimiento por distancia.
- Las distancias se calculan sobre la **red de calles** (un grafo, a partir de OpenStreetMap), no en línea recta.
- Opcional: distancias en transporte público (GTFS).

### 2. Análisis de la desigualdad
- Índice de Gini y curvas de Lorenz del acceso.
- Autocorrelación espacial: I de Moran y LISA, para detectar agrupaciones de zonas infradotadas.
- Cruce con la renta: ¿tienen peor acceso los barrios más pobres?

### 3. Optimización de la localización
- Pregunta: si se abren *k* centros nuevos, ¿dónde conviene ponerlos?
- Modelos: **p-mediana** y **máxima cobertura**.
- Resolución con programación lineal entera y con heurísticas, comparando métodos exactos y aproximados.
- Es el bloque con más contenido de matemática computacional.

### 4. Monitor
- Mapa interactivo con los índices por barrio.
- Filtros por tipo de recurso.
- Simulación de escenarios: «¿qué pasa si abro un centro aquí?».

## Más detalle

- Fuentes de datos → [datos.md](datos.md)
- Formulación matemática y preguntas abiertas → [metodologia.md](metodologia.md)
- Decisiones tomadas y su motivo → [decisiones.md](decisiones.md)
- Resumen del proyecto con preguntas y respuestas → [guia-estudio.md](guia-estudio.md)

## Estado y próximos pasos

1. ~~Prototipo con centros de salud en Madrid.~~ Hecho: acceso con el 3SFCA y sus variantes, validación con la población asignada, desigualdad (Gini, LISA, renta y edad), localización de centros nuevos (exacta y con heurísticas) y mapa interactivo.
2. Ampliar a otros recursos (equipamientos municipales) y a otra ciudad, para comprobar que el diseño es de verdad genérico.
3. Transporte público y hospitales (pregunta abierta 8 de `metodologia.md`).
