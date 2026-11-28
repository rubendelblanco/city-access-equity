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
- **Notas:** desde [D15](decisiones.md#d15) **solo se usan los nombres** de barrio y distrito. La población de cada barrio es la suma de sus secciones censales (ficha «Padrón por sección censal»), para que los dos niveles sean coherentes.

### Secciones censales (límites)
- **Estado:** en uso
- **Qué contiene:** polígonos de las 2 462 secciones censales, con el código de sección (`COD_SECCIO`: distrito + sección, por ejemplo `17120`), de barrio (`COD_BAR`) y de distrito
- **Proveedor:** Ayuntamiento de Madrid, Geoportal (datos.madrid.es: `300724-0-seccionado-censal-mapas`). Las genera de forma integrada con distritos y barrios.
- **URL exacta del dataset:** https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/LIMITES_ADMINISTRATIVOS/Seccionado/Secciones_Censales.zip (no aparece en la ficha, que solo enlaza TopoJSON y KML, pero sigue el mismo patrón que el de barrios)
- **Formato:** shapefile dentro de un ZIP
- **Sistema de referencia (CRS):** EPSG:25830
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest (primera descarga: 2026-11-21; ficheros del 2026-09-18)
- **Granularidad / cobertura:** sección censal; término municipal completo
- **Script:** `sources/madrid.py` (`load_sections`)
- **Comprobado:** cada sección cae entera dentro de un barrio (solapamiento con su barrio del 100 % en las 2 462).
- **Problemas conocidos:** como en el de barrios, solo se usan códigos y geometría.

### Padrón por sección censal
- **Estado:** en uso
- **Qué contiene:** población empadronada por distrito, barrio, sección censal y edad (año a año, «100 o +» al final), separada en españoles y extranjeros por sexo. Se actualiza cada mes.
- **Proveedor:** Ayuntamiento de Madrid, «Padrón municipal» (datos.madrid.es: `200076-0-padron`)
- **URL exacta del dataset:** https://datos.madrid.es/dataset/200076-0-padron/resource/200076-2-padron-csv/download/padron.csv
- **Formato:** CSV separado por `;`, UTF-8 con BOM; una fila por sección, barrio y edad (unas 241 000 filas, 34 MB)
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest. Columna `FX_DATOS_INI` (en la primera descarga, 1 de octubre de 2026: 3 535 865 habitantes).
- **Granularidad / cobertura:** sección censal y edad simple; término municipal completo
- **Script:** `sources/madrid.py` (`_load_section_population`)
- **Problemas conocidos:**
  - La ficha enlaza un nombre de fichero con fecha (`200076_20261029_160704.csv`) que cambia con cada actualización. Cualquier nombre tras `/download/` sirve, así que se usa uno fijo (`padron.csv`).
  - Los códigos de barrio no siguen el formato del shapefile: `COD_DIST_BARRIO` es distrito × 100 + barrio (`1902`), y en el shapefile, distrito × 10 + barrio (`192`). Por eso el barrio de cada sección se toma del shapefile.
  - Una sección (`19036`) tiene 3 habitantes asignados a un barrio distinto del de su geometría. Se suman todos a la sección.
  - Unas pocas filas no tienen sección censal (3 personas en la descarga del 1 de octubre de 2026: una en Tetuán y dos en Villaverde). Se descartan.
- **Notas:** trae la edad simple, que se usa para el acceso por grupos de edad (`metodologia.md`, sección 2.4, [D23](decisiones.md#d23); `load_section_age`) y servirá para ponderar la demanda (pregunta abierta 6). La última edad es «100 o +».

### Centros de salud
- **Estado:** en uso
- **Qué contiene:** 129 centros de salud de atención primaria del municipio, con coordenadas
- **Proveedor:** Ayuntamiento de Madrid, «Sedes. Centros de atención médica» (datos.madrid.es: `212769-0-atencion-medica`). Recoge centros de varios tipos, públicos y privados.
- **URL exacta del dataset:** https://datos.madrid.es/dataset/212769-0-atencion-medica/resource/212769-0-atencion-medica-csv/download/212769-0-atencion-medica.csv
- **Formato:** CSV separado por `;`, codificación cp1252 (aunque el servidor dice UTF-8). También hay JSON en UTF-8.
- **Sistema de referencia:** columnas `LATITUD`/`LONGITUD` (WGS84) y `COORDENADA-X`/`COORDENADA-Y` (UTM)
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest (la ficha se actualiza casi a diario)
- **Script:** `sources/madrid.py` (`load_health_centres`)
- **Filtro aplicado:** `TIPO` termina en `/CentrosSalud` **y** el nombre contiene «Centro de Salud». La categoría incluye además un centro de especialidades (Vicente Soldevilla), que se descarta. Además se elimina un duplicado (ver abajo). Resultado: 129 de 131.
- **Problemas conocidos / limitaciones:**
  - Es un dataset **municipal**, no del SERMAS (Comunidad de Madrid), que es quien gestiona los centros. Falta contrastarlo con una fuente oficial del SERMAS.
  - **No trae capacidad** (profesionales, consultas) ni **zona básica de salud**. La capacidad se toma de la plantilla orgánica del SERMAS (ficha siguiente, [D17](decisiones.md#d17)).
  - **Solo cubre el municipio:** no aparecen los centros de municipios limítrofes (efecto borde, pregunta abierta 5).
  - **Registros duplicados:** el centro de Ventura Rodríguez aparece dos veces con la misma dirección; el segundo registro no tiene barrio y está geolocalizado a unos 9 km. Se eliminan los duplicados por nombre normalizado y dirección, quedándose con el registro que tiene barrio.

### Plantilla orgánica de Atención Primaria (SERMAS)
- **Estado:** en uso
- **Qué contiene:** plazas de personal estatutario por centro de salud de toda la Comunidad de Madrid (267 centros): medicina de familia, pediatría, enfermería, enfermería familiar y comunitaria, auxiliares administrativos, técnicos en cuidados auxiliares de enfermería y celadores.
- **Proveedor:** Comunidad de Madrid, Dirección General de Recursos Humanos del SERMAS, página «Plantillas orgánicas de los centros sanitarios del Servicio Madrileño de Salud» (https://www.comunidad.madrid/salud/plantillas-organicas-centros-sanitarios-servicio-madrileno-salud).
- **URL exacta del dataset:** https://www.comunidad.madrid/docs/2026-06/rrhh-plantillas_organicas-estatutarios-at-primariar.pdf
- **Formato:** PDF de 15 páginas. La tabla por centro (Anexo I, «Plazas estatutarias en centro de salud») está en las páginas 4 a 9; se extrae con `pdfplumber`, que respeta las celdas vacías.
- **Licencia:** pendiente de verificar. Es información publicada por transparencia (Ley 9/2015 de la Comunidad de Madrid).
- **Fecha de descarga / versión:** ver el manifest. Fecha de efectos del documento: 15/10/2026.
- **Granularidad / cobertura:** centro de salud; toda la Comunidad de Madrid.
- **Script:** `sources/madrid.py` (`_load_staffing`)
- **Problemas conocidos:**
  - La URL lleva la fecha de publicación (`/docs/2026-06/`) y cambia con cada actualización. La página enlaza además un parámetro `VersionId`, que no hace falta.
  - **Rechaza las descargas automáticas desde servidores en la nube.** Desde una máquina de GitHub Actions (AWS, Virginia), todo `www.comunidad.madrid`, portada incluida, responde 404 con su página «Página no encontrada» cuando la petición lleva el User-Agent del pipeline. Desde la misma máquina, con un User-Agent de navegador, responde 200, y desde una conexión doméstica en España también responde 200 con el del pipeline (comprobado el 2026-11-28). Es un filtro antibots de CloudFront que combina el User-Agent con el origen de la petición; con estas pruebas no se puede saber si mira el país o si la IP es de un centro de datos. El pipeline no se hace pasar por un navegador para saltárselo: sigue identificándose como lo que es. Por eso la imagen Docker publicada se construye con los datos de la release `data` y no ejecutando el pipeline ([D31](decisiones.md#d31)). Es la única de las fuentes de Madrid con este problema: `datos.comunidad.madrid` sí responde.
  - Son **plazas dotadas, no ocupadas** (supuesto en [D17](decisiones.md#d17)).
  - Los nombres van en mayúsculas y sin tildes, y no tienen coordenadas. Se cruzan con los centros municipales por nombre normalizado: 124 de 129 coinciden y los otros 5 se resuelven con una tabla de equivalencias en el adaptador (por ejemplo, «Arroyo Medialegua» → «ARROYO DE LA MEDIA LEGUA», «Nuestra Señora de Fátima» → «NTRA. SRA. DE FATIMA»).
  - Algunos centros no tienen plazas de pediatría (celda vacía, que se toma como 0).
- **Notas:** los totales de la comunidad (4 267 médicos de familia, 1 030 pediatras) son mayores que la suma por centros porque incluyen puestos fuera de los centros (apoyo, atención domiciliaria).

### Observatorio de Resultados de Atención Primaria (SERMAS)
- **Estado:** en uso (validación del modelo, [D19](decisiones.md#d19); pesos de la demanda por edad, [D27](decisiones.md#d27))
- **Qué contiene:** indicadores anuales por centro de salud (269 centros, 2014–2025):
  - población asignada por tramos de edad;
  - consultas anuales y presión asistencial ajustada (consultas por profesional y día efectivo), separadas en medicina de familia, pediatría y enfermería;
  - indicadores de calidad, eficiencia y satisfacción.
- **Proveedor:** Servicio Madrileño de Salud, Observatorio de Resultados (https://observatorioresultados.sanidadmadrid.org/AtencionPrimariaLista.aspx)
- **URL exacta del dataset:** https://observatorioresultados.sanidadmadrid.org/Descargas/resultados_ap_2025.csv (un fichero por año)
- **Formato:** CSV separado por `;`, codificación cp1252, en formato largo (apartado, indicador, centro, resultado del año, valor de la Comunidad). Los números usan punto de miles y coma decimal.
- **Licencia:** pendiente de verificar.
- **Granularidad / cobertura:** centro de salud; toda la Comunidad de Madrid.
- **Usos previstos ([D17](decisiones.md#d17)):** validar el modelo comparando la población asignada de cada centro con la demanda que le atribuye el 2SFCA, y estimar la actividad ejercida (consultas ÷ presión asistencial).
- **Qué se usa:** la población asignada de cada centro, como suma de los tramos 0–2, 3–6, 7–13, 14–64 y 65 o más años (el tramo de 75 o más ya está dentro del de 65 o más). Se guarda como `primary_care_results.csv`.
  - Para la demanda ponderada por edad ([D27](decisiones.md#d27)): la población asignada en tres grupos (0 a 13, 14 a 64 y 65 o más) y las consultas anuales de pediatría y de medicina de familia, de todos los centros de la Comunidad que tienen los siete datos (261).
- **Problemas conocidos:**
  - Nombres con el prefijo «C.S.» y variantes respecto al fichero municipal: 123 de 129 coinciden tras normalizar; otros 5 se cruzan con una tabla de equivalencias (`ASSIGNED_POPULATION_NAME_ALIASES`; Artilleros figura como «Vicálvaro-Artilleros» y Doctor Castroviejo como «Dr. Castroviejo»). El centro de Butarque no aparece y queda sin dato.
  - La columna de valores mezcla recuentos con punto de miles («1.832») y porcentajes con coma decimal («77,23%»), así que se lee como texto y solo se convierten las filas de población y de consultas, comprobando su formato.
  - No todos los centros tienen todos los indicadores: para estimar la frecuentación se usan los que tienen los siete.
  - El nombre de la columna de valores lleva el año («Resultado 2025»), y la URL también: al cambiar de año hay que actualizar la configuración.
  - La población asignada de los 128 centros suma 3 476 819 personas, el 98,3 % del padrón; la diferencia se explica por Butarque, por residentes asignados a centros de otros municipios y por la distinta fecha de referencia.

### Zonas básicas de salud (límites)
- **Estado:** en uso: indicador de acceso según la asignación oficial (`metodologia.md`, sección 1.8), con la tabla zona–centro de [D21](decisiones.md#d21)
- **Qué contiene:** los polígonos de las 286 zonas básicas de salud (ZBS) de la Comunidad de Madrid, con su nombre, su código y la población del padrón. Cada persona tiene asignado el centro de salud de la zona en la que vive, así que permitiría saber a qué centro va cada sección censal sin suponerlo con un modelo.
- **Proveedor:** Comunidad de Madrid (Consejería de Sanidad, D. G. de Salud Pública; geometrías de la D. G. de Economía, Estadística). Se publican como anexo de los datos de COVID-19 por zona básica.
- **URL exacta del dataset:** hay dos versiones:
  - 2019: https://datos.comunidad.madrid/dataset/924044d0-b75e-402c-8c13-96ace11da0ff/resource/79a88736-b7c9-44e9-aca4-3b1d145ec5f0/download/zonas_basicas_salud.zip (dataset `covid19_tia_zonas_basicas_salud`, licencia CC BY 4.0).
  - 2021, la más reciente: https://datos.comunidad.madrid/dataset/0fb0c380-477c-4396-b2d1-f0f2ed90bb38/resource/8c510ba5-fb50-4237-a6db-08be69159b8e/download/zonas_basicas_salud_21_60ymas.zip (dataset `covid19_tia_zonas_basicas_salud_60ymas`, población a 1 de enero de 2021).
- **Formato:** shapefile en ZIP, en EPSG:25830, el mismo sistema que usamos. Campos: `codigo_geo`, `cod_zbs`, `zona_basic` (nombre) y `pob_pad19` (en la versión de 2021 se llama igual, aunque la población es de 2021).
- **Licencia:** la versión de 2019, CC BY 4.0. La de 2021 figura con la «Licencia de datos abiertos» del Consorcio Regional de Transportes, que parece un error del catálogo; hay que confirmarla antes de publicar nada con ella.
- **Granularidad / cobertura:** zona básica de salud; toda la Comunidad. 136 zonas tocan el término municipal de Madrid. Dos de ellas son mayoritariamente de otro municipio (Pozuelo-Estación y Rivas-1º de Mayo): atienden a parte de la población de Madrid, lo que es el efecto borde (pregunta abierta 5 de `metodologia.md`).
- **Problemas conocidos:**
  - **No dice qué centro atiende cada zona.** El nombre de la zona no suele coincidir con el del centro: 94 de los 129 centros coinciden por nombre, y en el resto la zona lleva el nombre del barrio y el centro el de una calle o una persona («Pilar» y Barrio del Pilar, «Prosperidad» y Santa Hortensia). Se ha construido a mano una tabla de equivalencias, `backend/src/city_resources/cities/madrid_health_zones.csv` ([D21](decisiones.md#d21)), con la evidencia y la confianza de cada fila. Ni las fichas por zona del Instituto de Estadística (`zbs13_*.pdf`, que son mapas) ni el Decreto 52/2010 (la versión publicada no incluye el anexo con las zonas) traen esta relación.
  - **El shapefile está en UTF-8**, a diferencia de los del geoportal municipal; se lee con esa codificación.
  - **Los centros no siempre están dentro de su zona.** Muchos están en el límite, así que el cruce por posición falla: en la versión de 2021, 13 zonas contienen dos o tres centros y otras quedan sin ninguno.
  - **Hay zonas sin centro propio.** Unas 12 zonas de Madrid no tienen un centro con su nombre ni en el fichero municipal ni en el Observatorio de Resultados (Acacias, Antonio Leyva, Estrella, General Moscardó, La Elipa, Monforte de Lemos, Montecarmelo, Méndez Álvaro, Peña Prieta, Quinta de los Molinos, Simancas, Valderribas). En toda la Comunidad hay 286 zonas y 264 centros en el Observatorio, así que algunas zonas se atienden desde un centro de otra zona o desde un consultorio. Hay que averiguar cuál.
  - **Puede estar desactualizada.** La geometría más reciente es de 2021; desde entonces pueden haberse creado o redibujado zonas (por ejemplo, la de Butarque).
  - **Encaje con las secciones censales:** 66 de las 2 462 secciones (96 000 habitantes) quedan repartidas entre dos zonas (menos del 95 % de su superficie en una), así que habría que asignarlas por mayor superficie o repartir su población.

### Hospitales
- **Estado:** candidata (pregunta abierta 8 en `metodologia.md`)
- **Qué contiene:** la categoría `HospitalesClinicasSanatorios` del mismo fichero que los centros de salud (`212769-0-atencion-medica`): 53 registros con coordenadas.
- **Problemas conocidos / limitaciones:**
  - Mezcla hospitales públicos (Clínico San Carlos, Gregorio Marañón…) con privados (HM, HLA…) y con clínicas; el fichero no dice cuál es cuál.
  - No trae capacidad (camas).
  - Solo cubre el término municipal; varios hospitales de referencia de barrios periféricos están fuera (efecto borde, pregunta abierta 5).
- **Fuente complementaria:** Catálogo Nacional de Hospitales (Ministerio de Sanidad), que publica cada año la dependencia funcional (pública o privada) y el número de camas de cada hospital. URL y formato pendientes de verificar; habría que cruzarlo con el fichero municipal por nombre o por coordenadas.
- **Otras categorías del mismo fichero** que podrían ser recursos aparte: salud mental (26), especialidades (19), prevención (27), drogodependencias (18).

### Registro de centros sanitarios (Comunidad de Madrid)
- **Estado:** en uso (centros de fuera del municipio, [D24](decisiones.md#d24))
- **Qué contiene:** los 15 901 centros, servicios y establecimientos sanitarios autorizados en la Comunidad de Madrid, públicos y privados, con su número de registro, tipo, dependencia funcional, oferta asistencial (una fila por oferta), municipio, dirección y coordenadas UTM.
- **Proveedor:** Comunidad de Madrid, «Centros, servicios y establecimientos sanitarios» (datos.comunidad.madrid: `centros_servicios_establecimientos_sanitarios`)
- **URL exacta del dataset:** https://datos.comunidad.madrid/dataset/d8a0a444-adf5-4c04-8999-0eac3de52cb7/resource/2948b4da-8b39-42b7-b667-779a5284f39d/download/centros_servicios_establecimientos_sanitarios.csv
- **Formato:** CSV separado por `;`, UTF-8 con BOM, unos 8 MB
- **Sistema de referencia:** columnas `localizacion_coordenada_x` y `localizacion_coordenada_y` en ETRS89 / UTM 30N (EPSG:25830)
- **Licencia:** CC BY 4.0
- **Fecha de descarga / versión:** ver el manifest (se actualiza a diario)
- **Granularidad / cobertura:** centro; toda la Comunidad de Madrid
- **Script:** `sources/madrid.py` (`load_neighbour_centres`)
- **Qué se usa:** los centros de tipo «Centro de salud» con dependencia «Servicios o Institutos de Salud de las CC.AA» (272 en la Comunidad), fuera del municipio y a menos de 6 km de su límite: 67 en la primera descarga, de los que se usan 63 (los otros 4 son anexos). Los «Consultorios de atención primaria» (153, sobre todo rurales) no se usan.
- **Problemas conocidos:**
  - **No trae el nombre del centro**, solo el número de registro y la dirección. Para saber sus médicos hay que cruzarlo con la plantilla del SERMAS, que va por nombre: se hace con una tabla a mano (`cities/madrid_neighbour_centres.csv`). En la primera versión, 31 centros se identifican por el nombre de su zona básica de salud y por OpenStreetMap a la vez (sin ninguna contradicción), 27 por una sola de las dos fuentes y 9 a mano.
  - Hay puntos del registro sin fila propia en la plantilla (anexos que dependen de otro centro). Se excluyen.
  - 6 centros de salud públicos no tienen coordenadas (4 en Madrid y 2 en Alcalá de Henares, fuera de la banda). Se dejan fuera con un aviso en el log.
  - Si aparece en la banda un centro que no está en la tabla, el pipeline se para: hay que añadir su fila a mano.
  - Dentro del municipio de Madrid tiene 123 centros de salud públicos, frente a los 129 del fichero municipal. No se usa para Madrid.

### Secciones censales del INE
- **Estado:** en uso (secciones de fuera del municipio, [D24](decisiones.md#d24))
- **Qué contiene:** los límites de todas las secciones censales de España a 1 de enero de 2024, con su código (`CUSEC`: provincia, municipio, distrito y sección) y el nombre del municipio.
- **Proveedor:** INE, cartografía digitalizada del seccionado censal
- **URL exacta del dataset:** https://www.ine.es/prodyser/cartografia/seccionado_2024.zip
- **Formato:** shapefile comprimido, 66 MB (110 MB sin comprimir)
- **Sistema de referencia:** ETRS89 / UTM 30N (EPSG:25830)
- **Licencia:** reutilización libre citando la fuente («Fuente: INE»); pendiente de verificar el texto exacto, como en el resto del INE.
- **Granularidad / cobertura:** sección censal; toda España (se filtra la provincia y se descarta el municipio)
- **Script:** `sources/ine.py` (`read_census_sections`, válida para cualquier municipio) y `sources/madrid.py` (`load_neighbour_sections`)
- **Qué se usa:** las secciones de la provincia de Madrid fuera del municipio cuyo punto de demanda (el de las distancias) está a menos de 4 km de su límite (815 secciones de 20 municipios y 1 312 481 habitantes en la primera ejecución).
- **Notas:** el año del seccionado tiene que coincidir con el de la población (Atlas de Distribución de Renta de 2024), para que los códigos casen.

### Población por sección censal del INE (Atlas de Distribución de Renta, indicadores demográficos)
- **Estado:** en uso (población de las secciones de fuera del municipio, [D24](decisiones.md#d24), y su estructura por edad, [D27](decisiones.md#d27))
- **Qué contiene:** por sección censal, de 2015 a 2024: población, edad media, porcentaje de menores de 18 y de mayores de 65, tamaño medio del hogar, porcentaje de hogares unipersonales y de población española.
- **Proveedor:** INE, Atlas de Distribución de Renta de los Hogares, tabla 31105 «Indicadores demográficos» de la provincia de Madrid
- **URL exacta del dataset:** https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/31105.csv
- **Formato:** el mismo que el de la renta (CSV largo separado por `;`, punto de miles, «.» o vacío sin dato). Los porcentajes y medias usan coma decimal.
- **Licencia:** como el resto del INE
- **Script:** `sources/ine.py` y `sources/madrid.py` (`load_neighbour_sections`)
- **Qué se usa:** los indicadores «Población», «Porcentaje de población menor de 18 años» y «Porcentaje de población de 65 y más años» (este último para la demanda ponderada por edad, [D27](decisiones.md#d27)), del último año con dato para todas las secciones de la banda.
- **Notas:** dentro del municipio sirvió para comprobar que el seccionado del Atlas coincide con el municipal (ficha de la renta).

### Equipamientos municipales (juntas de distrito, bibliotecas, polideportivos…)
- **Estado:** candidata
- **Proveedor:** Ayuntamiento de Madrid (datos.madrid.es)
- **URL exacta del dataset:** pendiente

### Renta por sección censal
- **Estado:** en uso (relación entre acceso y renta, `metodologia.md` sección 2.3, [D22](decisiones.md#d22))
- **Qué contiene:** indicadores de renta media y mediana por municipio, distrito y sección censal, de 2015 a 2024: renta neta y bruta media por persona y por hogar, y media y mediana de la renta por unidad de consumo (escala de la OCDE modificada). Proceden de los datos tributarios de la AEAT y las haciendas forales.
- **Proveedor:** INE, Atlas de Distribución de Renta de los Hogares (ADRH), tabla 31097 «Indicadores de renta media y mediana» de la provincia de Madrid. Hay una tabla por provincia.
- **URL exacta del dataset:** https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/31097.csv
- **Formato:** CSV separado por `;`, UTF-8 con BOM, en formato largo (municipio, distrito, sección, indicador, periodo, valor). Los valores usan punto de miles («31.340» son 31 340 euros) y «.» o una celda vacía cuando no hay dato. Unos 37 MB.
- **Licencia:** reutilización libre citando la fuente («Fuente: INE»), según el aviso legal del INE; pendiente de verificar el texto exacto.
- **Fecha de descarga / versión:** ver el manifest. Se usa el último año con dato para todas las secciones (2024 en la primera descarga).
- **Granularidad / cobertura:** sección censal; toda la provincia (se filtra el municipio 28079).
- **Script:** `sources/ine.py` (lectura, válida para cualquier municipio) y `sources/madrid.py` (`load_section_income`).
- **Qué se usa:** la mediana de la renta por unidad de consumo (principal) y la renta neta media por persona (robustez).
- **Comprobado:**
  - El código de sección es municipio (5 cifras) + distrito (2) + sección (3); las cinco últimas cifras coinciden con `COD_SECCIO` del seccionado municipal con ceros a la izquierda.
  - En 2024 las 2 462 secciones coinciden exactamente con las del padrón y los límites municipales. La tabla trae otras 50 secciones antiguas que ya no existen, sin dato en 2024; en 2022 y 2023 faltan unas 20 de las actuales.
  - Mismos límites, no solo mismos códigos: comparando la población del ADRH de 2024 (tabla 31105, «Indicadores demográficos») con la del padrón de 2026, la mediana del cociente es 1,02 y solo 12 secciones cambian más de un 50 %, todas creciendo (zonas de nueva construcción).
- **Problemas conocidos:**
  - **Rentas altas recortadas:** cada año, las secciones más ricas comparten el mismo valor máximo en todos los indicadores (en 2024, 100 secciones y 154 000 personas con 40 089 € de renta neta media por persona, y 87 con 47 250 € de mediana por unidad de consumo), sobre todo en Chamartín, Salamanca, Chamberí y Moncloa-Aravaca. No se pueden ordenar entre sí. Por eso solo se usan medidas basadas en el orden ([D22](decisiones.md#d22)).
  - **Medianas en tramos:** la mediana por unidad de consumo viene redondeada a múltiplos de 350 €, con solo 87 valores distintos en las 2 462 secciones, así que hay muchos empates. Los quintiles quedan algo desiguales (entre 647 000 y 740 000 personas); con la renta media por persona, que no está agrupada, salen casi iguales.
  - Desfase de fechas: renta de 2024 y padrón de 2026.
  - Es renta declarada (datos fiscales), así que no recoge la economía sumergida.

### Red viaria peatonal
- **Estado:** en uso
- **Qué contiene:** grafo de calles y caminos transitables a pie (`network_type="walk"` de osmnx)
- **Proveedor:** OpenStreetMap, descargado con osmnx desde la Overpass API
- **Licencia:** ODbL (obliga a atribuir: «© colaboradores de OpenStreetMap»)
- **Fecha de descarga / versión:** ver el manifest (`osm_walk_7000m.graphml`, con la versión de osmnx). La red cambia de una descarga a otra: entre dos descargas con cinco días de diferencia, algunas secciones variaron hasta 0,8 médicos por 10 000 habitantes (`metodologia.md`, hallazgos del efecto borde; causa en «Problemas conocidos»)
- **Cobertura:** término municipal más un margen de 7 km, para cubrir los centros y las secciones de fuera del municipio que entran en el cálculo ([D24](decisiones.md#d24)). Se guarda con el margen en el nombre (`osm_walk_7000m.graphml`), así que cambiar el margen obliga a descargarla de nuevo.
- **Script:** `backend/src/city_resources/network.py`. Se guarda en caché como GraphML en `data/raw/madrid/`.
- **Notas:** el grafo se trata como no dirigido, porque a pie las calles se recorren en ambos sentidos.
- **Problemas conocidos:**
  - **La red cambia con las ediciones de OpenStreetMap, aunque no cambien las calles.** Se compararon las distancias de las secciones a los centros de Madrid con la red del 19 de noviembre de 2026 y con la del 24:
    - El 85 % son idénticas.
    - De los 13 188 pares a menos de 2 km, 107 cambian más de 10 m, en 63 secciones.
  - **Caso estudiado (sección 6039, Cuatro Caminos):** con la red nueva queda 784 m más lejos de todos los centros.
    - El 20 de noviembre se editó la Calle de Orense (vía 421898220) para indicar que sus aceras están dibujadas aparte (`sidewalk:both=separate`).
    - osmnx quita de la red peatonal las calles con esa etiqueta, para no duplicar el recorrido por la calzada y por la acera.
    - Allí el paso de peatones (vía 428949465) estaba unido a la calzada y no a las aceras, así que quedó sin conexión.
  - **No es un error del código, sino un mapa a medio editar.** Este tipo de cortes puede aparecer en cualquier descarga.
  - **Cómo se trata:**
    - La red se descarga una vez y se reutiliza mientras exista el fichero, que es lo que hace `network.load_walk_graph`. La fecha queda en el manifest.
    - Para los resultados finales se usa una sola versión, sin volver a descargarla.
    - Si se actualiza, se repite la comparación de distancias con la anterior antes de dar por buenos los resultados.

### Estudio «Madrid en 15 minutos» (Ayuntamiento de Madrid)
- **Estado:** referencia de contraste, no se descarga ([D29](decisiones.md#d29))
- **Qué contiene:** porcentaje de la población que llega a pie en 15 minutos a cada tipo de servicio, entre ellos los centros de salud (87,7 %).
- **Proveedor:** Ayuntamiento de Madrid, Dirección General de Planificación Estratégica (primera fase, presentada el 2 de marzo de 2023)
- **URL exacta:** nota de prensa en https://diario.madrid.es/blog/notas-de-prensa/nueve-de-cada-diez-madrilenos-viven-bajo-la-teoria-de-la-ciudad-de-los-15-minutos/ (el informe completo no se ha localizado)
- **Uso:** contraste independiente del cálculo de distancias. El estudio toma 15 minutos como 1,2 km por la red de calles desde cada portal (154 800 portales). Con nuestra red, el 87,2 % de la población tiene un centro de salud a menos de 1,2 km (`distance_profile` del resumen).
- **Problemas conocidos:** no se sabe qué lista de centros de salud usa ni si incluye los de municipios vecinos; la población es por portal, no por sección.

### Transporte público (opcional)
- **Estado:** candidata
- **Proveedor:** Consorcio Regional de Transportes de Madrid (GTFS)
- **URL exacta del dataset:** pendiente

---

## Otras ciudades

(vacío)
