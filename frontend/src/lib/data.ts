// Static data produced by the backend pipeline (frontend/public/data/<city>/).
import type { FeatureCollection, MultiPolygon, Point, Polygon } from 'geojson'

export type Decay = 'binary' | 'gaussian'
/** Spatial unit shown on the map: neighbourhoods or census sections (D15). */
export type Unit = 'zones' | 'sections'
/** What the map colours: the accessibility index or its LISA clusters (D16). */
export type Layer = 'access' | 'lisa'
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
}

export interface MoranSummary {
  i: number
  expected: number
  p_value: number
  // Robustness (D18): Moran on log(1 + A) and the largest share of one zone in sum z^2
  log: { i: number; p_value: number }
  max_influence: number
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

export function indicatorKey(decay: Decay, threshold: number): string {
  return `access_${decay}_${threshold}`
}

/** Parse an indicator key such as `access_gaussian_1500`. */
export function parseIndicator(key: string): { decay: Decay; threshold: number } {
  const [, decay, threshold] = key.split('_')
  return { decay: decay as Decay, threshold: Number(threshold) }
}

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`)
  return response.json() as Promise<T>
}

export async function loadCityData(city: string): Promise<CityData> {
  const base = `/data/${city}`
  const [zones, sections, centres, summary] = await Promise.all([
    getJson<Zones>(`${base}/zones_health_centres.geojson`),
    getJson<Sections>(`${base}/sections_health_centres.geojson`),
    getJson<Centres>(`${base}/health_centres.geojson`),
    getJson<Summary>(`${base}/summary_health_centres.json`),
  ])
  return { zones, sections, centres, summary }
}
