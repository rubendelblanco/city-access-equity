// Static data produced by the backend pipeline (frontend/public/data/<city>/).
import type { FeatureCollection, MultiPolygon, Point, Polygon } from 'geojson'

export type Decay = 'binary' | 'gaussian'

export interface ZoneProperties {
  zone_id: string
  name: string
  district_id: string
  district_name: string
  population: number
  population_date: string
  nearest_centre_m: number | null
  // access_<decay>_<threshold>: facilities per 10,000 inhabitants
  [indicator: `access_${string}`]: number
}

export interface CentreProperties {
  facility_id: string
  name: string
  kind: string
  capacity: number
}

export interface Summary {
  city: string
  resource: string
  generated_at: string
  zones: number
  facilities: number
  population: number
  population_date: string
  units: string
  default: string
  indicators: string[]
  gini: Record<string, number>
  zero_access_population: Record<string, number>
}

export type Zones = FeatureCollection<Polygon | MultiPolygon, ZoneProperties>
export type Centres = FeatureCollection<Point, CentreProperties>

export interface CityData {
  zones: Zones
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
  const [zones, centres, summary] = await Promise.all([
    getJson<Zones>(`${base}/zones_health_centres.geojson`),
    getJson<Centres>(`${base}/health_centres.geojson`),
    getJson<Summary>(`${base}/summary_health_centres.json`),
  ])
  return { zones, centres, summary }
}
