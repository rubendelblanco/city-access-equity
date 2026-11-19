# tfg-recursos-ciudad

TFG de Matemática Computacional: equidad espacial en el acceso a recursos públicos (centros de salud, juntas municipales, equipamientos…) por barrio. Ciudad inicial: Madrid.

**Contexto:** todavía no hay tutor asignado (faltan unos curso y medio). El trabajo se adelanta como propuesta modular para presentarla al futuro tutor (D9 en `docs/decisiones.md`). Prioriza lo que se pueda demostrar y no des por cerrado un enfoque que el tutor podría cambiar.

## Reglas que siempre aplican

- La ciudad es un parámetro. Nada específico de Madrid va fijado en el código; va en la configuración de cada ciudad.
- Unidad espacial por defecto: barrio (o sección censal), nunca distrito. Ver D1 en `docs/decisiones.md`.
- `data/raw/` y `data/processed/` no se versionan. Todo dato procesado tiene que poder regenerarse con un script.
- Cada implementación de un modelo tiene que corresponder exactamente a su formulación en `docs/metodologia.md`. Si hay que cambiar la fórmula, se cambia primero el documento.
- Idioma: documentación y memoria en español.

## Dónde está cada cosa (léelo cuando la tarea lo requiera)

| Si vas a… | Lee antes |
|---|---|
| Entender el objetivo y el alcance del TFG | `docs/planteamiento.md` |
| Descargar, limpiar o usar cualquier fuente de datos | `docs/datos.md` |
| Implementar o modificar un modelo (accesibilidad, desigualdad, optimización) | `docs/metodologia.md` |
| Proponer un cambio de enfoque, o saber por qué algo se hizo así | `docs/decisiones.md` |

## Mantener la documentación al día

- Fuente de datos nueva o problema encontrado en una existente → actualizar `docs/datos.md`.
- Decisión no trivial (de método, de datos o de alcance) → añadir una entrada en `docs/decisiones.md`.
- Pregunta abierta resuelta → moverla de «Preguntas abiertas» al apartado correspondiente y registrarla como decisión.

## Estructura

- `src/`: código del paquete
- `notebooks/`: exploración
- `app/`: monitor interactivo
- `docs/`: documentación y memoria
- `data/`: `raw/` y `processed/`
