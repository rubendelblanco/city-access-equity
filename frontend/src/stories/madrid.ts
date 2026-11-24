// Guided story for Madrid. The text is user-facing, so it is in Spanish (D13);
// every figure is computed from the pipeline output, so it follows the data.
// Place names are part of the narrative and were picked from the findings in
// docs/metodologia.md ("Hallazgos del prototipo").
import type { CityData } from '../lib/data'
import { DEFAULT_INDICATOR, DEFAULT_NEW_CENTRES as NEW_CENTRES, type StoryStep } from '../lib/story'

const integer = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0, useGrouping: 'always' })
const decimal = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 })
const percent = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })
const thousands = (n: number) => `${integer.format(Math.round(n / 1000))} 000`

const gini = (d: CityData, key: string) => d.summary.gini.sections[key].toFixed(2).replace('.', ',')

/** Population whose assigned centre is more than `metres` farther than the nearest one. */
function extraDistancePopulation(d: CityData, metres: number): number {
  return d.sections.features
    .filter((f) => (f.properties.extra_distance_m ?? 0) > metres)
    .reduce((sum, f) => sum + f.properties.population, 0)
}

export const story: StoryStep[] = [
  {
    title: '¿Tiene todo Madrid el mismo acceso a su centro de salud?',
    paragraphs: (d) => [
      `Madrid tiene ${d.summary.facilities} centros de salud públicos, con ${integer.format(d.summary.total_capacity)} médicos de familia y pediatras para ${integer.format(d.summary.population)} vecinos.`,
      'Este mapa mide si esos médicos están igual de a mano para todos, barrio a barrio. En unos minutos, lo que se ve en él.',
    ],
    view: { indicator: DEFAULT_INDICATOR, unit: 'zones', layer: 'access' },
  },
  {
    title: 'Cómo se mide',
    paragraphs: () => [
      'Para cada trocito de ciudad (una sección censal, unas pocas manzanas) se cuentan los médicos que hay a un paseo: unos 1,5 km, veinte minutos andando, y los más cercanos pesan más.',
      'Esos médicos se reparten entre todos los vecinos que también los tienen cerca. Quien tiene varios centros alrededor se reparte entre ellos, como haría en la realidad.',
      'Cuanto más oscuro, más médicos por cada 10 000 habitantes. En rojo, las zonas sin ningún centro a esa distancia.',
    ],
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'access' },
  },
  {
    title: 'Un reparto desigual, y agrupado',
    paragraphs: (d) => {
      const zero = d.summary.zero_access_population[d.summary.default]
      return [
        `${integer.format(zero)} personas (${percent.format(zero / d.summary.population)}) no tienen ningún centro de salud a 1,5 km andando.`,
        'Y las zonas mal servidas no están sueltas: forman bolsas. En rojo, zonas con poco acceso rodeadas de otras igual; en azul, lo contrario.',
      ]
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'lisa' },
  },
  {
    title: 'Barrios nuevos, todavía sin centro',
    paragraphs: (d) => {
      const ages = d.summary.age_groups
      const text = [
        'Las bolsas más grandes están en los barrios construidos en los últimos años: el Ensanche de Vallecas, El Cañaveral, Valdebebas… Las familias han llegado antes que los centros de salud.',
      ]
      if (ages) {
        const kids = ages.groups.age_0_13
        const key = d.summary.default
        text.push(
          `Por eso los niños son el grupo peor servido: el ${percent.format(kids.indicators[key].zero_access_share)} de los menores de 14 no tiene ningún centro a 1,5 km (el ${percent.format(ages.total.indicators[key].zero_access_share)} en toda la población), y viven de media a ${integer.format(kids.distances.nearest_centre_m)} m del más cercano.`,
        )
      }
      return text
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'access' },
    focus: { zones: ['Ensanche de Vallecas', 'El Cañaveral'] },
    chart: 'ages',
  },
  {
    title: 'Faltan centros, no médicos',
    paragraphs: (d) => [
      'Cada vecino tiene asignado un centro según su zona básica de salud. Si se reparten los médicos de cada centro solo entre la gente que tiene asignada, el mapa se iguala mucho.',
      `La desigualdad (índice de Gini, de 0 a 1) baja de ${gini(d, d.summary.default)} a ${gini(d, 'access_official')}. La plantilla de cada centro va bastante acorde con su población; lo que marca la diferencia es dónde están los centros.`,
    ],
    view: { indicator: 'access_official', unit: 'zones', layer: 'access' },
  },
  {
    title: 'La frontera de la zona',
    paragraphs: (d) => {
      const far = extraDistancePopulation(d, 500)
      return [
        `A ${thousands(far)} madrileños (${percent.format(far / d.summary.population)}) les toca un centro que está más de 500 m más lejos que el que tienen más cerca, por cómo se trazó el límite de su zona.`,
        'En el mapa, cuántos metros de más recorre cada sección. Pasa sobre todo en Lucero, El Goloso y Marroquina: son candidatos a revisar el límite. En El Cañaveral, el centro más cercano ni siquiera está en Madrid, sino en Coslada. Pincha en una sección para ver los detalles.',
      ]
    },
    view: { indicator: 'access_official', unit: 'sections', layer: 'extra' },
    focus: { zones: ['Lucero'] },
  },
  {
    title: '¿Y la renta?',
    paragraphs: (d) => {
      const income = d.summary.income
      if (!income) return []
      const q = income.measures[income.main].indicators[d.summary.default].quantile_means
      return [
        `El 20 % con menos renta tiene ${decimal.format(q[0])} médicos por 10 000 habitantes a su alcance; el 20 % con más, ${decimal.format(q[q.length - 1])}. La sanidad pública de cercanía no está peor en los barrios con menos renta, sino al revés.`,
        'Salamanca, uno de los distritos con más renta, es una bolsa de poco acceso. Puede que la red se planificara donde más se usa, o que allí mucha gente vaya a la privada: con estos datos no se puede saber.',
      ]
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'lisa' },
    focus: { districts: ['Salamanca'] },
    chart: 'income',
  },
  {
    title: '¿Dónde harían falta centros nuevos?',
    paragraphs: (d) => {
      const o = d.summary.optimization
      const solution = o?.models.coverage[NEW_CENTRES - 1]
      if (!o || !solution) return []
      const zones = [...new Set(solution.sites.map((site) => site.zone))]
      const list = zones.length > 1 ? `${zones.slice(0, -1).join(', ')} y ${zones[zones.length - 1]}` : zones[0]
      return [
        `Un modelo de optimización busca dónde abrir ${NEW_CENTRES} centros nuevos, de ${integer.format(o.new_centre_capacity)} médicos cada uno, para que el máximo de gente pase a tener uno a menos de 1,5 km andando. Sin tocar los que ya hay.`,
        `Los pone en ${list}: casi todos, barrios construidos en los últimos años, como se vio antes. Las personas sin ningún centro cerca bajarían de ${integer.format(o.baseline.zero_access_population)} a ${integer.format(solution.zero_access_population)}.`,
        'Los puntos rojos son los centros propuestos. En el panel puedes cambiar cuántos se abren y el objetivo: que más gente tenga uno cerca, o que se camine menos en total.',
      ]
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'new' },
  },
  {
    title: 'Lo que este mapa no dice',
    paragraphs: (d) => [
      'Es un modelo: mide lo que hay a mano andando, no las listas de espera ni la calidad de la atención.',
      d.summary.edge
        ? `Los vecinos del borde también pueden ir a centros de otros municipios, y esos centros atienden a su propia gente: el cálculo incluye los ${d.summary.edge.facilities} centros de salud de alrededor (en blanco en el mapa) y a sus ${decimal.format(d.summary.edge.population / 1e6)} millones de vecinos. Cambia poco: casi todo el límite de Madrid es campo o autovía.`
        : 'No cuenta los centros de los municipios vecinos.',
      'Combina datos de fechas distintas: padrón de 2026, renta y población de los municipios vecinos de 2024, zonas de salud de 2021.',
      'Ahora, explora tú: cambia el modelo, la distancia o la unidad en el panel, y pincha en cualquier zona para ver sus datos.',
    ],
    view: { indicator: DEFAULT_INDICATOR, unit: 'zones', layer: 'access' },
  },
]
