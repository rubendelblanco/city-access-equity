// Guided story over the map. Each city writes its own script (src/stories/),
// since the places and the narrative are city-specific.
import type { CityData, Layer, Unit } from './data'
import type { Lang } from './i18n.svelte'

/** Use the summary's default indicator instead of a fixed key. */
export const DEFAULT_INDICATOR = 'default'

/** New centres shown when a step (or the panel) opens the new-centres layer. */
export const DEFAULT_NEW_CENTRES = 5

export interface StoryText {
  title: string
  /** Paragraphs of user-facing text, computed from the data so the figures
   * follow the pipeline output. */
  paragraphs: (data: CityData) => string[]
}

export interface StoryStep {
  /** The step's text in each interface language (D33). */
  text: Record<Lang, StoryText>
  /** What the map shows during the step. */
  view: { indicator: string; unit: Unit; layer: Layer }
  /** Zones to frame and outline, by name; neither means the whole city. */
  focus?: { zones?: string[]; districts?: string[] }
  /** Optional chart shown below the text. */
  chart?: 'income' | 'ages'
}

/** zone_id of the zones named in a step's focus (empty for the whole city). */
export function focusZoneIds(step: StoryStep, data: CityData): string[] {
  const { zones = [], districts = [] } = step.focus ?? {}
  const features = data.zones.features
  const names = new Set(features.map((f) => f.properties.name))
  const districtNames = new Set(features.map((f) => f.properties.district_name))
  const missing = [...zones.filter((n) => !names.has(n)), ...districts.filter((n) => !districtNames.has(n))]
  if (missing.length) console.warn(`Story focus not found: ${missing.join(', ')}`)
  return features
    .filter((f) => zones.includes(f.properties.name) || districts.includes(f.properties.district_name))
    .map((f) => f.properties.zone_id)
}
