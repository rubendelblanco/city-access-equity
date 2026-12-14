// Guided story for Madrid, in every interface language (D13, D33). Every
// figure is computed from the pipeline output, so it follows the data.
// Place names are part of the narrative and were picked from the findings in
// docs/metodologia.md ("Hallazgos del prototipo").
import type { CityData } from '../lib/data'
import type { Lang } from '../lib/i18n.svelte'
import { DEFAULT_INDICATOR, DEFAULT_NEW_CENTRES as NEW_CENTRES, type StoryStep } from '../lib/story'

/** Number formatting for one language. */
function formats(locale: string) {
  const integer = new Intl.NumberFormat(locale, { maximumFractionDigits: 0, useGrouping: 'always' })
  const decimal = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
  const twoDecimals = new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return {
    integer: (n: number) => integer.format(n),
    decimal: (n: number) => decimal.format(n),
    percent: new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: 1 }).format,
    /** Rounded to thousands, e.g. 264 000 or 264,000. */
    thousands: (n: number) => integer.format(Math.round(n / 1000) * 1000),
    gini: (d: CityData, key: string) => twoDecimals.format(d.summary.gini.sections[key]),
  }
}

const f: Record<Lang, ReturnType<typeof formats>> = { es: formats('es-ES'), en: formats('en-GB') }

/** Population whose assigned centre is more than `metres` farther than the nearest one. */
function extraDistancePopulation(d: CityData, metres: number): number {
  return d.sections.features
    .filter((feature) => (feature.properties.extra_distance_m ?? 0) > metres)
    .reduce((sum, feature) => sum + feature.properties.population, 0)
}

/** "A, B and C" in the given language. */
function list(items: string[], and: string): string {
  return items.length > 1 ? `${items.slice(0, -1).join(', ')} ${and} ${items[items.length - 1]}` : items[0]
}

/** Zones where the coverage model puts the default number of new centres. */
function proposedZones(d: CityData): string[] {
  const solution = d.summary.optimization?.models.coverage[NEW_CENTRES - 1]
  return solution ? [...new Set(solution.sites.map((site) => site.zone))] : []
}

export const story: StoryStep[] = [
  {
    text: {
      es: {
        title: '¿Tiene todo Madrid el mismo acceso a su centro de salud?',
        paragraphs: (d) => [
          `Madrid tiene ${d.summary.facilities} centros de salud públicos, con ${f.es.integer(d.summary.total_capacity)} médicos de familia y pediatras para ${f.es.integer(d.summary.population)} vecinos.`,
          'Este mapa mide si esos médicos están igual de a mano para todos, barrio a barrio. En unos minutos, lo que se ve en él.',
        ],
      },
      en: {
        title: 'Does all of Madrid have the same access to its health centre?',
        paragraphs: (d) => [
          `Madrid has ${d.summary.facilities} public health centres, with ${f.en.integer(d.summary.total_capacity)} family doctors and paediatricians for ${f.en.integer(d.summary.population)} residents.`,
          'This map measures whether those doctors are equally within reach for everyone, neighbourhood by neighbourhood. In a few minutes, here is what it shows.',
        ],
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'zones', layer: 'access' },
  },
  {
    text: {
      es: {
        title: 'Cómo se mide',
        paragraphs: () => [
          'Para cada trocito de ciudad (una sección censal, unas pocas manzanas) se cuentan los médicos que hay a un paseo: unos 1,5 km, veinte minutos andando, y los más cercanos pesan más.',
          'Esos médicos se reparten entre todos los vecinos que también los tienen cerca. Quien tiene varios centros alrededor se reparte entre ellos, como haría en la realidad.',
          'Cuanto más oscuro, más médicos por cada 10 000 habitantes. En rojo, las zonas sin ningún centro a esa distancia.',
        ],
      },
      en: {
        title: 'How it is measured',
        paragraphs: () => [
          'For each small piece of the city (a census section, a few blocks) we count the doctors within a walk: about 1.5 km, twenty minutes on foot, with the closest ones weighing more.',
          'Those doctors are shared among all the residents who also have them nearby. Someone with several centres around is split among them, as they would be in real life.',
          'The darker, the more doctors per 10,000 residents. In red, areas with no centre within that distance.',
        ],
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'access' },
  },
  {
    text: {
      es: {
        title: 'Un reparto desigual, y agrupado',
        paragraphs: (d) => {
          const zero = d.summary.zero_access_population[d.summary.default]
          return [
            `${f.es.integer(zero)} personas (${f.es.percent(zero / d.summary.population)}) no tienen ningún centro de salud a 1,5 km andando.`,
            'Y las zonas mal servidas no están sueltas: forman bolsas. En rojo, zonas con poco acceso rodeadas de otras igual; en azul, lo contrario.',
          ]
        },
      },
      en: {
        title: 'Unevenly shared, and clustered',
        paragraphs: (d) => {
          const zero = d.summary.zero_access_population[d.summary.default]
          return [
            `${f.en.integer(zero)} people (${f.en.percent(zero / d.summary.population)}) have no health centre within a 1.5 km walk.`,
            'And poorly served areas are not scattered: they form pockets. In red, areas with low access surrounded by others like them; in blue, the opposite.',
          ]
        },
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'lisa' },
  },
  {
    text: {
      es: {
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
              `Por eso los niños son el grupo peor servido: el ${f.es.percent(kids.indicators[key].zero_access_share)} de los menores de 14 no tiene ningún centro a 1,5 km (el ${f.es.percent(ages.total.indicators[key].zero_access_share)} en toda la población), y viven de media a ${f.es.integer(kids.distances.nearest_centre_m)} m del más cercano.`,
            )
          }
          return text
        },
      },
      en: {
        title: 'New neighbourhoods, still without a centre',
        paragraphs: (d) => {
          const ages = d.summary.age_groups
          const text = [
            'The largest pockets are in neighbourhoods built in recent years: Ensanche de Vallecas, El Cañaveral, Valdebebas… Families have arrived before the health centres.',
          ]
          if (ages) {
            const kids = ages.groups.age_0_13
            const key = d.summary.default
            text.push(
              `That is why children are the worst served group: ${f.en.percent(kids.indicators[key].zero_access_share)} of under-14s have no centre within 1.5 km (${f.en.percent(ages.total.indicators[key].zero_access_share)} across the whole population), and they live on average ${f.en.integer(kids.distances.nearest_centre_m)} m from the nearest one.`,
            )
          }
          return text
        },
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'access' },
    focus: { zones: ['Ensanche de Vallecas', 'El Cañaveral'] },
    chart: 'ages',
  },
  {
    text: {
      es: {
        title: 'Faltan centros, no médicos',
        paragraphs: (d) => [
          'Cada vecino tiene asignado un centro según su zona básica de salud. Si se reparten los médicos de cada centro solo entre la gente que tiene asignada, el mapa se iguala mucho.',
          `La desigualdad (índice de Gini, de 0 a 1) baja de ${f.es.gini(d, d.summary.default)} a ${f.es.gini(d, 'access_official')}. La plantilla de cada centro va bastante acorde con su población; lo que marca la diferencia es dónde están los centros.`,
        ],
      },
      en: {
        title: 'Centres are missing, not doctors',
        paragraphs: (d) => [
          'Each resident is assigned a centre by their basic health zone. If each centre’s doctors are shared only among the people assigned to it, the map evens out a lot.',
          `Inequality (Gini index, 0 to 1) drops from ${f.en.gini(d, d.summary.default)} to ${f.en.gini(d, 'access_official')}. Each centre’s staffing is fairly in line with its population; what makes the difference is where the centres are.`,
        ],
      },
    },
    view: { indicator: 'access_official', unit: 'zones', layer: 'access' },
  },
  {
    text: {
      es: {
        title: 'La frontera de la zona',
        paragraphs: (d) => {
          const far = extraDistancePopulation(d, 500)
          return [
            `A ${f.es.thousands(far)} madrileños (${f.es.percent(far / d.summary.population)}) les toca un centro que está más de 500 m más lejos que el que tienen más cerca, por cómo se trazó el límite de su zona.`,
            'En el mapa, cuántos metros de más recorre cada sección. Pasa sobre todo en Lucero, El Goloso y Marroquina: son candidatos a revisar el límite. En El Cañaveral, el centro más cercano ni siquiera está en Madrid, sino en Coslada. Pincha en una sección para ver los detalles.',
          ]
        },
      },
      en: {
        title: 'The zone boundary',
        paragraphs: (d) => {
          const far = extraDistancePopulation(d, 500)
          return [
            `${f.en.thousands(far)} people in Madrid (${f.en.percent(far / d.summary.population)}) are assigned a centre more than 500 m farther than their nearest one, because of where their zone’s boundary was drawn.`,
            'The map shows how many extra metres each section walks. It happens mostly in Lucero, El Goloso and Marroquina: candidates for redrawing the boundary. In El Cañaveral the nearest centre is not even in Madrid, but in Coslada. Click a section for the details.',
          ]
        },
      },
    },
    view: { indicator: 'access_official', unit: 'sections', layer: 'extra' },
    focus: { zones: ['Lucero'] },
  },
  {
    text: {
      es: {
        title: '¿Y la renta?',
        paragraphs: (d) => {
          const income = d.summary.income
          if (!income) return []
          const q = income.measures[income.main].indicators[d.summary.default].quantile_means
          return [
            `El 20 % con menos renta tiene ${f.es.decimal(q[0])} médicos por 10 000 habitantes a su alcance; el 20 % con más, ${f.es.decimal(q[q.length - 1])}. La sanidad pública de cercanía no está peor en los barrios con menos renta, sino al revés.`,
            'Salamanca, uno de los distritos con más renta, es una bolsa de poco acceso. Puede que la red se planificara donde más se usa, o que allí mucha gente vaya a la privada: con estos datos no se puede saber.',
          ]
        },
      },
      en: {
        title: 'What about income?',
        paragraphs: (d) => {
          const income = d.summary.income
          if (!income) return []
          const q = income.measures[income.main].indicators[d.summary.default].quantile_means
          return [
            `The lowest-income 20% have ${f.en.decimal(q[0])} doctors per 10,000 residents within reach; the highest-income 20%, ${f.en.decimal(q[q.length - 1])}. Local public healthcare is not worse in lower-income neighbourhoods; if anything, the reverse.`,
            'Salamanca, one of the wealthiest districts, is a pocket of low access. The network may have been planned where it is used most, or many people there may use private care: these data cannot tell.',
          ]
        },
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'lisa' },
    focus: { districts: ['Salamanca'] },
    chart: 'income',
  },
  {
    text: {
      es: {
        title: '¿Dónde harían falta centros nuevos?',
        paragraphs: (d) => {
          const o = d.summary.optimization
          const solution = o?.models.coverage[NEW_CENTRES - 1]
          if (!o || !solution) return []
          return [
            `Un modelo de optimización busca dónde abrir ${NEW_CENTRES} centros nuevos, de ${f.es.integer(o.new_centre_capacity)} médicos cada uno, para que el máximo de gente pase a tener uno a menos de 1,5 km andando. Sin tocar los que ya hay.`,
            `Los pone en ${list(proposedZones(d), 'y')}: casi todos, barrios construidos en los últimos años, como se vio antes. Las personas sin ningún centro cerca bajarían de ${f.es.integer(o.baseline.zero_access_population)} a ${f.es.integer(solution.zero_access_population)}.`,
            'Los puntos rojos son los centros propuestos. En el panel puedes cambiar cuántos se abren y el objetivo: que más gente tenga uno cerca, o que se camine menos en total.',
          ]
        },
      },
      en: {
        title: 'Where would new centres be needed?',
        paragraphs: (d) => {
          const o = d.summary.optimization
          const solution = o?.models.coverage[NEW_CENTRES - 1]
          if (!o || !solution) return []
          return [
            `An optimisation model looks for where to open ${NEW_CENTRES} new centres, with ${f.en.integer(o.new_centre_capacity)} doctors each, so that as many people as possible get one within a 1.5 km walk. Existing centres are left as they are.`,
            `It places them in ${list(proposedZones(d), 'and')}: nearly all neighbourhoods built in recent years, as seen earlier. People with no centre nearby would drop from ${f.en.integer(o.baseline.zero_access_population)} to ${f.en.integer(solution.zero_access_population)}.`,
            'The red points are the proposed centres. In the panel you can change how many open and the goal: more people with one nearby, or less walking in total.',
          ]
        },
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'sections', layer: 'new' },
  },
  {
    text: {
      es: {
        title: 'Lo que este mapa no dice',
        paragraphs: (d) => [
          'Es un modelo: mide lo que hay a mano andando, no las listas de espera ni la calidad de la atención.',
          d.summary.edge
            ? `Los vecinos del borde también pueden ir a centros de otros municipios, y esos centros atienden a su propia gente: el cálculo incluye los ${d.summary.edge.facilities} centros de salud de alrededor (en blanco en el mapa) y a sus ${f.es.decimal(d.summary.edge.population / 1e6)} millones de vecinos. Cambia poco: casi todo el límite de Madrid es campo o autovía.`
            : 'No cuenta los centros de los municipios vecinos.',
          'Combina datos de fechas distintas: padrón de 2026, renta y población de los municipios vecinos de 2024, zonas de salud de 2021.',
          'Ahora, explora tú: cambia el modelo, la distancia o la unidad en el panel, y pincha en cualquier zona para ver sus datos.',
        ],
      },
      en: {
        title: 'What this map does not say',
        paragraphs: (d) => [
          'It is a model: it measures what is within walking reach, not waiting lists or the quality of care.',
          d.summary.edge
            ? `Residents near the edge can also use centres in other municipalities, and those centres serve their own people: the calculation includes the ${d.summary.edge.facilities} surrounding health centres (white on the map) and their ${f.en.decimal(d.summary.edge.population / 1e6)} million residents. It changes little: almost all of Madrid’s boundary is countryside or motorway.`
            : 'It does not count the centres of neighbouring municipalities.',
          'It combines data from different dates: 2026 population register, 2024 income and neighbouring population, 2021 health zones.',
          'Now explore it yourself: change the model, distance or unit in the panel, and click any area to see its data.',
        ],
      },
    },
    view: { indicator: DEFAULT_INDICATOR, unit: 'zones', layer: 'access' },
  },
]
