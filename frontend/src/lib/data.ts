// Static data produced by the backend pipeline (frontend/public/data/<city>/).
import type { FeatureCollection, MultiPolygon, Point, Polygon } from 'geojson'

export type Decay = 'binary' | 'gaussian'
/** Accessibility model: 3SFCA (main), classic 2SFCA (comparison, D20) or the
 * official health zone assignment, which has no decay or threshold (D21). */
export type Method = '3sfca' | '3sfca_age' | '2sfca' | 'official'
/** Spatial unit shown on the map: neighbourhoods or census sections (D15). */
export type Unit = 'zones' | 'sections'
/** What the map colours: the accessibility index, its LISA clusters (D16) or the
 * extra distance to the assigned centre over the nearest one (section 1.8). */
// 'new': accessibility after opening the proposed new centres (section 3, D25)
export type Layer = 'access' | 'lisa' | 'extra' | 'new'
export type Cluster = 'high-high' | 'low-low' | 'high-low' | 'low-high' | 'not_significant'

interface UnitProperties {
  zone_id: string
  name: string
  district_name: string
  population: number
  population_date: string
  // Inhabitants per km2
  density: number
  // Sections: distance to the nearest centre. Zones: its population-weighted mean.
  nearest_centre_m: number | null
  // Distance to the assigned centre and extra distance over the nearest one (section 1.8)
  assigned_centre_m: number | null
  extra_distance_m: number | null
  // access_<decay>_<threshold>: facilities per 10,000 inhabitants
  [indicator: `access_${string}`]: number
  // lisa_access_<decay>_<threshold>: LISA cluster of that indicator
  [cluster: `lisa_${string}`]: Cluster
}

export interface ZoneProperties extends UnitProperties {
  district_id: string
}

export interface SectionProperties extends UnitProperties {
  section_id: string
  // INE income atlas, euros per year (D22); absent for cities without income data
  income_median_equivalised?: number
  income_net_mean_per_person?: number
}

export interface CentreProperties {
  facility_id: string
  name: string
  kind: string
  // Family doctors + paediatricians (D17)
  capacity: number
  family_doctors: number
  paediatricians: number
  nurses: number
  // SERMAS Observatorio (D19); null where the centre is missing
  assigned_population: number | null
  // Population of the sections whose nearest centre is this one (section 1.6)
  nearest_population: number
  // false for the neighbouring municipalities' centres (edge effect, section 1.9)
  in_city: boolean
}

export interface MoranSummary {
  i: number
  expected: number
  p_value: number
  // Robustness (D18): Moran on log(1 + A) and the largest share of one zone in sum z^2
  log: { i: number; p_value: number }
  max_influence: number
}

// Model against the population assigned to each centre (section 1.6, D19)
export interface ValidationMetrics {
  spearman: number
  typical_relative_error: number
}

export interface Validation {
  reference: string
  centres: number
  assigned_population: number
  nearest: ValidationMetrics
  indicators: Record<string, { demand: ValidationMetrics; ratio: { spearman: number } }>
}

// Accessibility and distances by income of the census section (section 2.3, D22)
export interface IncomeDescription {
  // Positive: concentrated among the better-off; negative: among the worse-off
  concentration: number
  // Weighted mean per income quintile, poorest first
  quantile_means: number[]
  // Bootstrap interval and p-value resampling whole zones (D28)
  concentration_ci?: [number, number]
  concentration_p?: number
}

// Quintile ratio and Spearman correlation, with their bootstrap inference (D28)
export interface IncomeIndicator extends IncomeDescription {
  spearman: number
  spearman_ci?: [number, number]
  spearman_p?: number
  ratio?: number
  ratio_ci?: [number, number]
  ratio_p?: number
}

export interface IncomeMeasure {
  // Mean income and population of each quintile, poorest first
  quantile_income: number[]
  quantile_population: number[]
  indicators: Record<string, IncomeIndicator>
  distances: Record<'nearest_centre_m' | 'extra_distance_m', IncomeDescription>
}

export interface IncomeRelation {
  year: number
  // Key of the main income measure in `measures`
  main: string
  groups: number
  bootstrap?: { replicates: number; level: number; blocks: number }
  measures: Record<string, IncomeMeasure>
}

// Accessibility of age groups against the whole population (section 2.4, D23)
interface PopulationShares {
  // Share of the population (or group) with zero access / in low-low LISA sections
  zero_access_share: number
  low_low_share: number
}

type DistanceMeans = Record<'nearest_centre_m' | 'extra_distance_m', number>

export interface AgeGroup {
  first_age: number
  // null for an open-ended group ("65 or more")
  last_age: number | null
  population: number
  // mean: group mean; ratio: group mean over the mean of the whole population
  indicators: Record<string, PopulationShares & { mean: number; ratio: number }>
  distances: DistanceMeans
}

export interface AgeGroups {
  total: { population: number; indicators: Record<string, PopulationShares>; distances: DistanceMeans }
  groups: Record<string, AgeGroup>
}

/** Visit rates and demand weights of each age group (section 1.10, D27). */
export interface AgeWeightedDemand {
  facilities: number
  r_squared: number
  groups: Record<
    'children' | 'adults' | 'older',
    { first_age: number; last_age: number | null; population: number; visit_rate: number; weight: number }
  >
  under_18_weight: number
}

export interface Summary {
  city: string
  resource: string
  generated_at: string
  zones: number
  sections: number
  facilities: number
  population: number
  population_date: string
  units: string
  default: string
  indicators: string[]
  gini: Record<Unit, Record<string, number>>
  // Counted by census section
  zero_access_population: Record<string, number>
  // sum_i P_i A_i: equals total_capacity when no supply is lost
  supply_reached: Record<string, number>
  total_capacity: number
  moran: Record<Unit, Record<string, MoranSummary>>
  lisa_clusters: Record<Unit, Record<string, Partial<Record<Cluster, number>>>>
  validation: Validation
  // null for cities without income data
  income: IncomeRelation | null
  // null for cities without population by age
  age_groups: AgeGroups | null
  // What the neighbouring municipalities add (section 1.9, D24); null if nothing
  edge: EdgeEffect | null
  age_weighted_demand?: AgeWeightedDemand | null
  // Location of new centres (sections 3.0-3.3, D25); null if not computed
  optimization?: Optimization | null
}

// Location models (section 3): coverage = MCLP, distance = p-median,
// equity = lowest Gini of the accessibility (section 3.4, heuristics)
export type LocationModel = 'coverage' | 'distance' | 'equity'

// One heuristic's result for the equity objective
export interface HeuristicRun {
  gini: number
  seconds: number
  evaluations: number
  // Whether it found the reported (best) sites
  same_sites: boolean
  // Simulated annealing: best Gini of each seed
  seeds?: number[]
}

export interface LocationSite {
  section_id: string
  zone: string
  district: string
  lon: number
  lat: number
  // Population with no centre within the threshold that this site alone covers
  covered_population: number
}

// A proposed site as drawn on the map
export interface ProposalProperties {
  zone: string
  district: string
  covered_population: number
  // Doctors of a new centre and coverage threshold, for the popup
  capacity: number
  threshold_m: number
}

export interface NetworkMetrics {
  gini: number
  gini_zones: number
  zero_access_population: number
  // Population-weighted mean walking distance to the nearest centre
  mean_nearest_m: number
}

export interface LocationSolution extends NetworkMetrics {
  k: number
  opened: number
  gain: number
  seconds: number
  greedy: { gain: number; gap: number; seconds: number; same_sites: boolean }
  // Equity objective only: which heuristic found the reported sites, and each one's result
  best_method?: 'local_search' | 'annealing'
  methods?: Record<'greedy' | 'local_search' | 'annealing', HeuristicRun>
  sites: LocationSite[]
}

export interface Optimization {
  indicator: string
  threshold_m: number
  new_centre_capacity: number
  max_k: number
  candidates: number
  baseline: NetworkMetrics
  models: Record<LocationModel, LocationSolution[]>
}

// Accessibility after opening each exact solution, in the order of `sections` / `zones`
export interface Scenarios {
  indicator: string
  sections: string[]
  zones: string[]
  models: Record<LocationModel, Record<string, { sections: number[]; zones: number[] }>>
}

export interface EdgeEffect {
  supply_band_m: number
  demand_band_m: number
  facilities: number
  capacity: number
  sections: number
  population: number
  population_date: string
  municipalities: number
}

export type Zones = FeatureCollection<Polygon | MultiPolygon, ZoneProperties>
export type Sections = FeatureCollection<Polygon | MultiPolygon, SectionProperties>
export type Centres = FeatureCollection<Point, CentreProperties>

export interface CityData {
  zones: Zones
  sections: Sections
  centres: Centres
  summary: Summary
}

export function indicatorKey(method: Method, decay: Decay, threshold: number): string {
  if (method === 'official') return 'access_official'
  return `access_${method}_${decay}_${threshold}`
}

/** Parse an indicator key such as `access_3sfca_gaussian_1500`. */
export function parseIndicator(key: string): { method: Method; decay: Decay; threshold: number } {
  if (key === 'access_official') return { method: 'official', decay: 'gaussian', threshold: 1500 }
  // The method may contain underscores (`3sfca_age`); decay and threshold are the last two parts.
  const match = /^access_(.+)_([a-z]+)_(\d+)$/.exec(key)
  if (!match) throw new Error(`Unexpected indicator key: ${key}`)
  const [, method, decay, threshold] = match
  return { method: method as Method, decay: decay as Decay, threshold: Number(threshold) }
}

/** Accessibility under every precomputed new-centre scenario (loaded on demand). */
export function loadScenarios(city: string): Promise<Scenarios> {
  return getJson<Scenarios>(`${dataDir(city)}/scenarios_health_centres.json`)
}

/** Data folder for a city, under the base path the site is served from (/ or /<repo>/). */
function dataDir(city: string): string {
  return `${import.meta.env.BASE_URL}data/${city}`
}

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`)
  return response.json() as Promise<T>
}

export async function loadCityData(city: string): Promise<CityData> {
  const base = dataDir(city)
  const [zones, sections, centres, summary] = await Promise.all([
    getJson<Zones>(`${base}/zones_health_centres.geojson`),
    getJson<Sections>(`${base}/sections_health_centres.geojson`),
    getJson<Centres>(`${base}/health_centres.geojson`),
    getJson<Summary>(`${base}/summary_health_centres.json`),
  ])
  return { zones, sections, centres, summary }
}
