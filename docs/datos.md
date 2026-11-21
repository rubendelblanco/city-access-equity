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

### Límites de barrios
- **Estado:** en uso
- **Qué contiene:** polígonos de los 131 barrios, con el código de barrio y de distrito
- **Proveedor:** Ayuntamiento de Madrid, Geoportal (ficha en datos.madrid.es: `300496-0-barrios-madrid`)
- **URL exacta del dataset:** https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/LIMITES_ADMINISTRATIVOS/Barrios/Barrios.zip
- **Formato:** shapefile dentro de un ZIP (también se ofrece en KML, CSV, XLSX y TXT)
- **Sistema de referencia (CRS):** EPSG:25830 (ETRS89 / UTM 30N)
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver `data/raw/madrid/manifest.json` (primera descarga: 2026-11-19; ficha modificada el 2026-07-27)
- **Granularidad / cobertura:** barrio; término municipal completo
- **Script que la descarga / procesa:** `backend/src/city_resources/sources/madrid.py` (`load_zones`)
- **Problemas conocidos:**
  - La codificación de los textos está rota: el `.cpg` declara UTF-8, pero hay bytes mezclados y algunos nombres salen corruptos («Pac�fico»). **Solo se usan el código y la geometría**; los nombres se toman del fichero de población.
  - `COD_BAR` viene con ceros a la izquierda (`011`), mientras que en el fichero de población no los lleva (`11`). Se normaliza como entero.

### Población por barrio (padrón)
- **Estado:** en uso
- **Qué contiene:** población empadronada a 1 de enero por distrito y barrio, total y por sexo; serie anual
- **Proveedor:** Ayuntamiento de Madrid (datos.madrid.es: `300557-0-poblacion-distrito-barrio`)
- **URL exacta del dataset:** https://datos.madrid.es/dataset/300557-0-poblacion-distrito-barrio/resource/300557-0-poblacion-distrito-barrio-csv/download/300557-0-poblacion-distrito-barrio-csv.csv
- **Formato:** CSV separado por `;`, UTF-8 con BOM, con punto como separador de miles
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest. Se usa el último año disponible (1 de enero de 2026: 3 497 277 habitantes).
- **Granularidad / cobertura:** barrio (131); sin desglose por edad
- **Script:** `sources/madrid.py` (`_load_population`)
- **Problemas conocidos:** la fecha viene como texto («1 de enero de 2026») y el nombre del distrito lleva un espacio inicial.
- **Notas:** el desglose por edad (para ponderar la demanda) está en otro dataset del padrón, pendiente de incorporar.

### Centros de salud
- **Estado:** en uso
- **Qué contiene:** 130 centros de salud de atención primaria del municipio, con coordenadas
- **Proveedor:** Ayuntamiento de Madrid, «Sedes. Centros de atención médica» (datos.madrid.es: `212769-0-atencion-medica`). Recoge centros de varios tipos, públicos y privados.
- **URL exacta del dataset:** https://datos.madrid.es/dataset/212769-0-atencion-medica/resource/212769-0-atencion-medica-csv/download/212769-0-atencion-medica.csv
- **Formato:** CSV separado por `;`, codificación cp1252 (aunque el servidor dice UTF-8). También hay JSON en UTF-8.
- **Sistema de referencia:** columnas `LATITUD`/`LONGITUD` (WGS84) y `COORDENADA-X`/`COORDENADA-Y` (UTM)
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest (la ficha se actualiza casi a diario)
- **Script:** `sources/madrid.py` (`load_health_centres`)
- **Filtro aplicado:** `TIPO` termina en `/CentrosSalud` **y** el nombre contiene «Centro de Salud». La categoría incluye además un centro de especialidades (Vicente Soldevilla), que se descarta. Resultado: 130 de 131.
- **Problemas conocidos / limitaciones:**
  - Es un dataset **municipal**, no del SERMAS (Comunidad de Madrid), que es quien gestiona los centros. Falta contrastarlo con una fuente oficial del SERMAS.
  - **No trae capacidad** (profesionales, consultas) ni **zona básica de salud**, así que de momento $S_j = 1$ (pregunta abierta 2).
  - **Solo cubre el municipio:** no aparecen los centros de municipios limítrofes (efecto borde, pregunta abierta 5).

### Hospitales
- **Estado:** candidata (pregunta abierta 8 en `metodologia.md`)
- **Qué contiene:** la categoría `HospitalesClinicasSanatorios` del mismo fichero que los centros de salud (`212769-0-atencion-medica`): 53 registros con coordenadas.
- **Problemas conocidos / limitaciones:**
  - Mezcla hospitales públicos (Clínico San Carlos, Gregorio Marañón…) con privados (HM, HLA…) y con clínicas; el fichero no dice cuál es cuál.
  - No trae capacidad (camas).
  - Solo cubre el término municipal; varios hospitales de referencia de barrios periféricos están fuera (efecto borde, pregunta abierta 5).
- **Fuente complementaria:** Catálogo Nacional de Hospitales (Ministerio de Sanidad), que publica cada año la dependencia funcional (pública o privada) y el número de camas de cada hospital. URL y formato pendientes de verificar; habría que cruzarlo con el fichero municipal por nombre o por coordenadas.
- **Otras categorías del mismo fichero** que podrían ser recursos aparte: salud mental (26), especialidades (19), prevención (27), drogodependencias (18).

### Equipamientos municipales (juntas de distrito, bibliotecas, polideportivos…)
- **Estado:** candidata
- **Proveedor:** Ayuntamiento de Madrid (datos.madrid.es)
- **URL exacta del dataset:** pendiente

### Población por sección censal y renta
- **Estado:** candidata
- **Proveedor:** INE (padrón por sección censal; Atlas de Distribución de Renta de los Hogares)
- **URL exacta del dataset:** pendiente
- **Notas:** necesario si se baja de barrio a sección censal y para el cruce con la renta

### Red viaria peatonal
- **Estado:** en uso
- **Qué contiene:** grafo de calles y caminos transitables a pie (`network_type="walk"` de osmnx)
- **Proveedor:** OpenStreetMap, descargado con osmnx desde la Overpass API
- **Licencia:** ODbL (obliga a atribuir: «© colaboradores de OpenStreetMap»)
- **Fecha de descarga / versión:** ver el manifest (`osm_walk.graphml`, con la versión de osmnx)
- **Cobertura:** término municipal más un margen de 2 km, para que los caminos puedan salir brevemente del municipio
- **Script:** `backend/src/city_resources/network.py`. Se guarda en caché como GraphML en `data/raw/madrid/`.
- **Notas:** el grafo se trata como no dirigido, porque a pie las calles se recorren en ambos sentidos.

### Transporte público (opcional)
- **Estado:** candidata
- **Proveedor:** Consorcio Regional de Transportes de Madrid (GTFS)
- **URL exacta del dataset:** pendiente

---

## Otras ciudades

(vacío)
