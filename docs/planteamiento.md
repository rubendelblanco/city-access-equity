# Planteamiento del TFG

**Título provisional:** Equidad espacial en el acceso a servicios públicos en Madrid: medición, análisis y optimización

**Grado:** Matemática Computacional
**Estado:** idea inicial (2026-11-19). Todavía no hay tutor asignado.

## Contexto y estrategia

- Desde noviembre de 2026 quedan unos **curso y medio** de grado. Previsiblemente, el tutor se asignará durante el curso 2027-28.
- El trabajo se adelanta ahora con un objetivo: **llegar a la elección de tutor con una propuesta sólida y un prototipo que funcione**, de modo que se acepte total o parcialmente y se ahorre trabajo después.
- Por eso, el proyecto tiene que ser:
  - **Una propuesta, no un trabajo cerrado.** El futuro tutor debe poder reorientarlo; conviene presentarlo como «esto es lo que hay, ¿qué enfoque te interesa más?».
  - **Modular.** Los bloques (medición, desigualdad, optimización, monitor) se pueden separar. Si el tutor solo quiere uno, se aprovecha ese y el resto queda como contexto.
- Perfiles de tutor afines: investigación operativa u optimización (bloque 3), estadística espacial (bloque 2), métodos numéricos o grafos (cálculo de distancias, heurísticas).
- **Pendiente:** consultar la normativa de TFG de la facultad sobre el trabajo previo a la asignación y sobre quién propone el tema.
- Las asignaturas que quedan (programación entera, heurísticas, estadística…) se irán incorporando al proyecto a medida que se cursen. La optimización puede esperar a que se haya dado la materia.

## Idea

Un monitor de recursos públicos por zona de una ciudad. Se empieza con Madrid, pero el diseño debe permitir añadir otras ciudades (la ciudad es un parámetro).

El monitor (mapa/dashboard) es la parte visible. El núcleo del TFG son los modelos matemáticos que hay detrás: medir el acceso, analizar la desigualdad y optimizar la localización.

## Recursos a analizar

- Centros de salud (**prototipo inicial**)
- Juntas municipales de distrito
- Otros equipamientos: bibliotecas, polideportivos, colegios, centros de mayores…

## Unidad espacial

Barrio (131 en Madrid) o sección censal, no distrito (ver D1 en [decisiones.md](decisiones.md)).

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
- Es el bloque que más aporta desde el punto de vista de la matemática computacional; es la mejor carta para un tutor de investigación operativa.

### 4. Monitor
- Mapa interactivo con los índices por barrio.
- Filtros por tipo de recurso.
- Simulación de escenarios: «¿qué pasa si abro un centro aquí?».

## Más detalle

- Fuentes de datos → [datos.md](datos.md)
- Formulación matemática y preguntas abiertas → [metodologia.md](metodologia.md)
- Decisiones tomadas y su motivo → [decisiones.md](decisiones.md)

## Próximos pasos

1. Prototipo con centros de salud: descargar los datos, calcular el 2SFCA por barrio y pintar un mapa.
2. Preparar la propuesta para posibles tutores (planteamiento + prototipo) y consultar la normativa de TFG.
3. Ampliar a otros recursos y añadir el análisis de desigualdad.
4. Optimización.
5. Monitor y redacción de la memoria.
