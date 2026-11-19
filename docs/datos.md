# Fuentes de datos

Catálogo de todas las fuentes que usa el proyecto. Cada fuente debe tener una ficha completa **antes** de que el código dependa de ella.

Estados posibles: `candidata` (pensamos usarla, sin verificar) → `verificada` (descargada y revisada) → `en uso` (hay un script que la procesa).

---

## Plantilla de ficha

```
### <Nombre corto>
- **Estado:** candidata | verificada | en uso
- **Qué contiene:**
- **Proveedor:**
- **URL exacta del dataset:**
- **Formato:** (CSV, GeoJSON, SHP, API…)
- **Sistema de referencia (CRS):**
- **Licencia:**
- **Fecha de descarga / versión:**
- **Granularidad / cobertura:**
- **Script que la descarga / procesa:** `src/...`
- **Problemas conocidos:** (codificación, campos vacíos, cambios de formato…)
```

---

## Madrid

### Límites de barrios y distritos
- **Estado:** candidata
- **Qué contiene:** polígonos de los 21 distritos y los 131 barrios
- **Proveedor:** Ayuntamiento de Madrid, portal de datos abiertos (datos.madrid.es)
- **URL exacta del dataset:** pendiente
- **Problemas conocidos:** —

### Población por barrio (padrón)
- **Estado:** candidata
- **Qué contiene:** población empadronada por barrio, con desglose por edad si existe
- **Proveedor:** Ayuntamiento de Madrid (datos.madrid.es)
- **URL exacta del dataset:** pendiente
- **Notas:** el desglose por edad interesa para ponderar la demanda (por ejemplo, población mayor en el caso de centros de salud)

### Centros de salud
- **Estado:** candidata
- **Qué contiene:** ubicación de los centros de atención primaria
- **Proveedor:** Comunidad de Madrid, portal de datos abiertos
- **URL exacta del dataset:** pendiente
- **Notas:** comprobar si incluye la **zona básica de salud** asignada y algún indicador de capacidad (número de profesionales, consultas…). Ver preguntas abiertas en `metodologia.md`.

### Equipamientos municipales (juntas de distrito, bibliotecas, polideportivos…)
- **Estado:** candidata
- **Proveedor:** Ayuntamiento de Madrid (datos.madrid.es)
- **URL exacta del dataset:** pendiente

### Población por sección censal y renta
- **Estado:** candidata
- **Proveedor:** INE (padrón por sección censal; Atlas de Distribución de Renta de los Hogares)
- **URL exacta del dataset:** pendiente
- **Notas:** necesario si se baja de barrio a sección censal y para el cruce con la renta

### Red viaria
- **Estado:** candidata
- **Proveedor:** OpenStreetMap, a través de osmnx
- **Licencia:** ODbL (obliga a atribuir la fuente)
- **Notas:** incluir un margen alrededor del término municipal para evitar el efecto borde

### Transporte público (opcional)
- **Estado:** candidata
- **Proveedor:** Consorcio Regional de Transportes de Madrid (GTFS)
- **URL exacta del dataset:** pendiente

---

## Otras ciudades

(vacío)
