// English interface text (D33). Same shape as the Spanish dictionary.
import type { Messages } from './es'

export const en: Messages = {
  title: 'Access to health centres · Madrid',
  language: 'Language',
  loading: 'Loading…',
  loadError: (error: string) => `The data could not be loaded (${error}). Has the pipeline been run?`,
  scenariosError: (error: string) => `The scenarios could not be loaded (${error}).`,
  intro: 'Doctors at public health centres within walking distance, per 10,000 residents.',
  storyButton: 'Understand the map',
  storySteps: (n: number) => `(${n} steps)`,

  layerLegend: 'Show',
  layers: {
    access: 'Accessibility',
    lisa: 'Spatial clusters (LISA)',
    extra: 'Extra distance to the assigned centre',
    new: 'Proposed new centres',
  },
  unitLegend: 'Map unit',
  units: { zones: 'Neighbourhood', sections: 'Census section' },
  unitsPlural: { zones: 'neighbourhoods', sections: 'sections' },

  locationLegend: 'Where to open new centres',
  locations: {
    coverage: 'As many people as possible with a centre nearby',
    distance: 'As little walking as possible in total',
    equity: 'Access as even as possible',
  },
  newCentres: 'New centres:',
  newCentresHint: (capacity: string) =>
    `Each with ${capacity} doctors, the typical staffing. Existing centres are left as they are.`,
  equityHint:
    'It looks for the lowest Gini with heuristics (local search and simulated annealing), so the best possible solution is not guaranteed.',
  noCentreWithin: (metres: string) => `No centre within ${metres} m`,
  people: 'people',
  meanNearest: 'Mean distance to the nearest centre',
  giniBySection: 'Inequality (Gini by section)',
  where: 'Where',

  methodLegend: 'Model',
  methods: {
    '3sfca': 'With competition between centres (3SFCA)',
    '3sfca_age': 'With competition and age-weighted demand (older people count more)',
    '2sfca': 'Classic, without competition (2SFCA)',
    official: 'By assigned basic health zone (official)',
  },
  ageWeightHint: (olderAge: number, older: string, adults: string, children: string) =>
    `Each person counts by how often their age group sees a doctor: someone over ${olderAge}, ${older} times the average; an adult, ${adults}; a child, ${children}. Values are doctors per 10,000 equivalent residents.`,
  thresholdLegend: 'Maximum walking distance',
  decayLegend: 'Distance weighting',
  decays: {
    gaussian: 'Gaussian (closer counts more)',
    binary: 'Binary (in or out)',
  },
  fade: 'Fade sparsely populated areas',

  giniTitle: 'Inequality (Gini, 0 to 1)',
  bySectionAndZone: (section: string, zone: string) => `${section} by section · ${zone} by neighbourhood`,
  zeroAccessTitle: 'No centre within reach',
  peopleWithShare: (people: string, share: string) => `${people} people (${share})`,

  moreDetails: 'More details',
  detailsIntro:
    'The index counts the doctors (family medicine and paediatrics) at centres within walking distance and shares them among the population competing for them. In the model with competition, each person is split among the centres nearby instead of counting in full at every one. It is computed by census section; each neighbourhood’s value is the population-weighted mean of its sections. The “official” model does not use distance: it shares each centre’s doctors among the population of the basic health zones assigned to it.',
  moranTitle: 'Spatial autocorrelation (Moran’s I)',
  moranRobustness: (logSection: string, logZone: string, influenceSection: string, influenceZone: string) =>
    `Robustness, on log(1 + A): ${logSection} by section · ${logZone} by neighbourhood. The most influential zone accounts for ${influenceSection} (section) and ${influenceZone} (neighbourhood) of the variance.`,
  validationTitle: 'Validation against registered population',
  validationIntro:
    'Rank correlation between the demand each model assigns to a centre and the population registered there, with this distance and weighting:',
  validationModels: {
    '3sfca': 'with competition (3SFCA)',
    '3sfca_age': 'with age-weighted demand',
    '2sfca': 'classic (2SFCA)',
    nearest: 'assigning each section to its nearest centre',
  },
  validationCentres: (n: number) => `(${n} centres with SERMAS data)`,
  incomeTitle: 'Access by the section’s income',
  incomeIntro: 'Doctors per 10,000 residents in each fifth of the population, from lowest to highest income',
  incomeSource: (year: number | string) => `(median per consumption unit, INE ${year})`,
  concentration: (value: string) => `Concentration index: ${value}`,
  concentrationInterval: (level: string, low: string, high: string, significant: boolean) =>
    `(${level} interval: ${low} to ${high}; ${significant ? 'the relationship is not chance' : 'chance cannot be ruled out'})`,
  concentrationNote: (robust: string | undefined) =>
    `(negative: access is concentrated among lower-income people${robust ? `; with mean net income per person, ${robust}` : ''}).`,
  incomeDistances: (list: string) =>
    `Mean distance to the nearest centre, from the lowest-income fifth to the highest: ${list} m.`,
  bootstrapNote: (blocks: string) => `Bootstrap interval, resampling ${blocks} whole neighbourhoods.`,
  ageTitle: 'Access by age',
  ageNote:
    'Access: doctors per resident in the group compared with the whole population. No centre: share of the group with no centre within reach. Distance: mean walk to the nearest centre.',
  dataTitle: 'Data',
  dataLine: (sections: string, zones: string, centres: string, doctors: string, date: string) =>
    `${sections} sections in ${zones} neighbourhoods · ${centres} centres with ${doctors} doctors · population register as of ${date}`,
  note: 'Prototype. Walking distances from each census section along the OpenStreetMap pedestrian network. Doctors from the SERMAS staffing plan (funded posts). Includes the health centres of neighbouring municipalities and their population (white on the map).',

  legend: { title: 'Doctors per 10,000 residents', noAccess: 'No centre within reach' },
  lisa: {
    title: 'LISA clusters (p ≤ 0.05)',
    clusters: {
      'low-low': 'Pocket of poor access (low-low)',
      'low-high': 'Poorly served island (low-high)',
      'high-low': 'Well served island (high-low)',
      'high-high': 'Well served area (high-high)',
      not_significant: 'Not significant',
    },
  },
  extra: {
    title: 'Extra distance to the assigned centre',
    nearest: 'Assigned to the nearest centre',
    moreThan: (metres: string) => `More than ${metres} m extra`,
    range: (from: string, to: string) => `${from} – ${to} m extra`,
    note: 'Compared with the nearest centre, by each section’s basic health zone.',
  },
  ages: {
    access: 'Access',
    noCentre: 'No centre',
    distance: 'Distance',
    under: (age: number) => `Under ${age}`,
    range: (first: number, last: number) => `${first} to ${last}`,
    over: (age: number) => `${age} and over`,
    total: 'Whole population',
  },
  chart: {
    yLabel: 'Doctors / 10,000 res.',
    quintile: (n: number) => `Q${n}`,
    euros: (amount: string) => `€${amount}`,
  },
  story: {
    label: 'Guided tour',
    close: 'Close the tour',
    steps: 'Steps',
    previous: 'Back',
    next: 'Next',
    explore: 'Explore the map',
  },
  popup: {
    section: (id: string) => `Section ${id}`,
    population: (people: string, density: string) => `Population: ${people} (${density} per km²)`,
    access: (value: string) => `Accessibility: ${value} doctors / 10,000 residents`,
    walk: (metres: string) => `${metres} m walk`,
    nearestCentre: (distance: string) => `Nearest centre: ${distance}`,
    meanNearest: (distance: string) => `Mean distance to the nearest centre: ${distance}`,
    assignedCentre: (metres: string) => `Assigned centre: ${metres} m`,
    meanAssigned: (metres: string) => `Mean distance to the assigned centre: ${metres} m`,
    extra: (metres: string) => ` (${metres} m more)`,
    lisa: (label: string) => `LISA cluster: ${label}`,
    income: (euros: string) => `Median income per consumption unit: €${euros}`,
    doctors: (family: number, paediatrics: number) => `Family medicine: ${family} · Paediatrics: ${paediatrics}`,
    nurses: (n: number) => `Nursing: ${n}`,
    assignedPopulation: (people: string) => `Registered population (SERMAS): ${people}`,
    noData: 'no data',
    nearestPopulation: (people: string) => `Population by proximity: ${people}`,
    neighbour: 'Neighbouring municipality: counts towards access in nearby neighbourhoods.',
    proposal: 'Proposed new centre',
    capacity: (doctors: string) => `${doctors} doctors (a centre’s typical staffing)`,
    covers: (metres: string, people: string) =>
      `Gives ${people} people who have none today a centre within ${metres} m`,
    coversNone: (metres: string) =>
      `Everyone around already had a centre within ${metres} m: this one shares the load of nearby centres`,
  },
}
