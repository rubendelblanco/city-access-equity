// Spanish interface text, the reference dictionary (D33). Functions take
// numbers already formatted for the language.
import type { Cluster, Decay, Layer, LocationModel, Method, Unit } from '../lib/data'

export const es = {
  title: 'Acceso a centros de salud · Madrid',
  language: 'Idioma',
  loading: 'Cargando…',
  loadError: (error: string) => `No se han podido cargar los datos (${error}). ¿Has ejecutado el pipeline?`,
  scenariosError: (error: string) => `No se han podido cargar los escenarios (${error}).`,
  intro: 'Médicos de los centros de salud públicos a un paseo, por cada 10 000 habitantes.',
  storyButton: 'Entender el mapa',
  storySteps: (n: number) => `(${n} pasos)`,

  layerLegend: 'Qué mostrar',
  layers: {
    access: 'Accesibilidad',
    lisa: 'Agrupaciones espaciales (LISA)',
    extra: 'Distancia de más al centro asignado',
    new: 'Centros nuevos propuestos',
  } satisfies Record<Layer, string>,
  unitLegend: 'Unidad en el mapa',
  units: { zones: 'Barrio', sections: 'Sección censal' } satisfies Record<Unit, string>,
  unitsPlural: { zones: 'barrios', sections: 'secciones' } satisfies Record<Unit, string>,

  locationLegend: 'Dónde abrir centros nuevos',
  locations: {
    coverage: 'Que más gente tenga un centro cerca',
    distance: 'Que se camine menos en total',
    equity: 'Que el acceso quede lo más igualado posible',
  } satisfies Record<LocationModel, string>,
  newCentres: 'Centros nuevos:',
  newCentresHint: (capacity: string) =>
    `Cada uno con ${capacity} médicos, la plantilla típica. Los centros actuales no se tocan.`,
  equityHint:
    'Busca el menor Gini con heurísticas (búsqueda local y recocido simulado), así que no se garantiza que sea la mejor solución posible.',
  noCentreWithin: (metres: string) => `Sin ningún centro a ${metres} m`,
  people: 'personas',
  meanNearest: 'Distancia media al centro más cercano',
  giniBySection: 'Desigualdad (Gini por sección)',
  where: 'Dónde',

  methodLegend: 'Modelo',
  methods: {
    '3sfca': 'Con competencia entre centros (3SFCA)',
    '3sfca_age': 'Con competencia y demanda por edad (los mayores cuentan más)',
    '2sfca': 'Clásico, sin competencia (2SFCA)',
    official: 'Según la zona básica asignada (oficial)',
  } satisfies Record<Method, string>,
  ageWeightHint: (olderAge: number, older: string, adults: string, children: string) =>
    `Cada persona cuenta según lo que va al médico su grupo de edad: un mayor de ${olderAge} años, ${older} veces la media; un adulto, ${adults}; un niño, ${children}. Los valores son médicos por 10 000 habitantes equivalentes.`,
  thresholdLegend: 'Distancia máxima a pie',
  decayLegend: 'Peso de la distancia',
  decays: {
    gaussian: 'Gaussiano (pesa la cercanía)',
    binary: 'Binario (dentro o fuera)',
  } satisfies Record<Decay, string>,
  fade: 'Atenuar las zonas poco pobladas',

  giniTitle: 'Desigualdad (Gini, de 0 a 1)',
  bySectionAndZone: (section: string, zone: string) => `${section} por sección · ${zone} por barrio`,
  zeroAccessTitle: 'Sin ningún centro a su alcance',
  peopleWithShare: (people: string, share: string) => `${people} personas (${share})`,

  moreDetails: 'Más detalles',
  detailsIntro:
    'El índice cuenta los médicos (medicina de familia y pediatría) de los centros a distancia de paseo y los reparte entre la población que compite por ellos. Con el modelo con competencia, cada persona se reparte entre los centros que tiene cerca en lugar de contar entera en todos. Se calcula por sección censal; el valor de cada barrio es la media de sus secciones ponderada por población. El modelo «oficial» no usa la distancia: reparte los médicos de cada centro entre la población de las zonas básicas de salud que tiene asignadas.',
  moranTitle: 'Autocorrelación espacial (I de Moran)',
  moranRobustness: (logSection: string, logZone: string, influenceSection: string, influenceZone: string) =>
    `Robustez, sobre log(1 + A): ${logSection} por sección · ${logZone} por barrio. La zona más influyente aporta el ${influenceSection} (sección) y el ${influenceZone} (barrio) de la varianza.`,
  validationTitle: 'Validación con la población asignada',
  validationIntro:
    'Correlación de rangos entre la demanda de cada modelo y la población asignada a cada centro, con esta distancia y este peso:',
  validationModels: {
    '3sfca': 'con competencia (3SFCA)',
    '3sfca_age': 'con demanda por edad',
    '2sfca': 'clásico (2SFCA)',
    nearest: 'asignando cada sección a su centro más cercano',
  },
  validationCentres: (n: number) => `(${n} centros con dato del SERMAS)`,
  incomeTitle: 'Acceso según la renta de la sección',
  incomeIntro: 'Médicos por 10 000 hab. en cada quinto de la población, de menor a mayor renta',
  incomeSource: (year: number | string) => `(mediana por unidad de consumo, INE ${year})`,
  concentration: (value: string) => `Índice de concentración: ${value}`,
  concentrationInterval: (level: string, low: string, high: string, significant: boolean) =>
    `(intervalo al ${level}: de ${low} a ${high}; ${significant ? 'la relación no es casualidad' : 'no se puede descartar que sea casualidad'})`,
  concentrationNote: (robust: string | undefined) =>
    `(negativo: el acceso se concentra en la población con menos renta${robust ? `; con la renta neta media por persona, ${robust}` : ''}).`,
  incomeDistances: (list: string) =>
    `Distancia media al centro más cercano, del quinto con menos renta al de más: ${list} m.`,
  bootstrapNote: (blocks: string) => `Intervalo por bootstrap, remuestreando ${blocks} barrios enteros.`,
  ageTitle: 'Acceso por edad',
  ageNote:
    'Acceso: médicos por habitante del grupo frente a la media de toda la población. Sin centro: parte del grupo sin ningún centro a su alcance. Distancia: media a pie al centro más cercano.',
  dataTitle: 'Datos',
  dataLine: (sections: string, zones: string, centres: string, doctors: string, date: string) =>
    `${sections} secciones en ${zones} barrios · ${centres} centros con ${doctors} médicos · padrón a ${date}`,
  note: 'Prototipo. Distancias a pie desde cada sección censal por la red peatonal de OpenStreetMap. Médicos según la plantilla orgánica del SERMAS (plazas dotadas). Incluye los centros de salud de los municipios vecinos y a su población (en blanco en el mapa).',

  legend: { title: 'Médicos por 10 000 hab.', noAccess: 'Sin centro a su alcance' },
  lisa: {
    title: 'Agrupaciones LISA (p ≤ 0,05)',
    clusters: {
      'low-low': 'Bolsa de mal acceso (bajo-bajo)',
      'low-high': 'Islote mal servido (bajo-alto)',
      'high-low': 'Islote bien servido (alto-bajo)',
      'high-high': 'Zona bien servida (alto-alto)',
      not_significant: 'No significativo',
    } satisfies Record<Cluster, string>,
  },
  extra: {
    title: 'Distancia de más al centro asignado',
    nearest: 'Le toca el centro más cercano',
    moreThan: (metres: string) => `Más de ${metres} m de más`,
    range: (from: string, to: string) => `${from} – ${to} m de más`,
    note: 'Frente al centro más cercano, según la zona básica de salud de cada sección.',
  },
  ages: {
    access: 'Acceso',
    noCentre: 'Sin centro',
    distance: 'Distancia',
    under: (age: number) => `Menores de ${age}`,
    range: (first: number, last: number) => `De ${first} a ${last} años`,
    over: (age: number) => `${age} años o más`,
    total: 'Toda la población',
  },
  chart: {
    yLabel: 'Médicos / 10 000 hab.',
    quintile: (n: number) => `${n}.º`,
    euros: (amount: string) => `${amount} €`,
  },
  story: {
    label: 'Recorrido guiado',
    close: 'Cerrar el recorrido',
    steps: 'Pasos',
    previous: 'Anterior',
    next: 'Siguiente',
    explore: 'Explorar el mapa',
  },
  popup: {
    section: (id: string) => `Sección ${id}`,
    population: (people: string, density: string) => `Población: ${people} (${density} hab./km²)`,
    access: (value: string) => `Accesibilidad: ${value} médicos / 10 000 hab.`,
    walk: (metres: string) => `${metres} m a pie`,
    nearestCentre: (distance: string) => `Centro más cercano: ${distance}`,
    meanNearest: (distance: string) => `Distancia media al centro más cercano: ${distance}`,
    assignedCentre: (metres: string) => `Centro asignado: ${metres} m`,
    meanAssigned: (metres: string) => `Distancia media al centro asignado: ${metres} m`,
    extra: (metres: string) => ` (${metres} m más)`,
    lisa: (label: string) => `Agrupación LISA: ${label}`,
    income: (euros: string) => `Renta mediana por unidad de consumo: ${euros} €`,
    doctors: (family: number, paediatrics: number) => `Medicina de familia: ${family} · Pediatría: ${paediatrics}`,
    nurses: (n: number) => `Enfermería: ${n}`,
    assignedPopulation: (people: string) => `Población asignada (SERMAS): ${people}`,
    noData: 'sin dato',
    nearestPopulation: (people: string) => `Población por cercanía: ${people}`,
    neighbour: 'Municipio vecino: cuenta para el acceso de los barrios cercanos.',
    proposal: 'Centro nuevo propuesto',
    capacity: (doctors: string) => `${doctors} médicos (la plantilla típica de un centro)`,
    covers: (metres: string, people: string) =>
      `Da un centro a menos de ${metres} m a ${people} personas que hoy no lo tienen`,
    coversNone: (metres: string) =>
      `Alrededor todos tenían ya un centro a menos de ${metres} m: este reparte la demanda de los centros cercanos`,
  },
}

export type Messages = typeof es
