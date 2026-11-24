// Colour classification for the choropleth.
import type { Cluster } from './data'

// Sequential palette (light = low access, dark = high access), colour-blind safe.
export const PALETTE = ['#edf8fb', '#b3cde3', '#8c96c6', '#8856a7', '#810f7c']
// Zones with no facility within the catchment get their own colour.
export const NO_ACCESS_COLOUR = '#e4572e'

export interface Classes {
  /** Upper bounds of every class except the last one (length = PALETTE.length - 1). */
  breaks: number[]
  min: number
  max: number
}

/** Quantile breaks over the strictly positive values. */
export function quantileClasses(values: number[], k = PALETTE.length): Classes {
  const positive = values.filter((v) => v > 0).sort((a, b) => a - b)
  if (positive.length === 0) return { breaks: [], min: 0, max: 0 }
  const breaks: number[] = []
  for (let i = 1; i < k; i++) {
    breaks.push(positive[Math.floor((i * positive.length) / k)])
  }
  return { breaks, min: positive[0], max: positive[positive.length - 1] }
}

/** MapLibre expression colouring `property` according to `classes`. */
export function fillColourExpression(property: string, classes: Classes): unknown[] {
  const step: unknown[] = ['step', ['get', property], PALETTE[0]]
  classes.breaks.forEach((b, i) => step.push(b, PALETTE[i + 1]))
  return ['case', ['<=', ['get', property], 0], NO_ACCESS_COLOUR, step]
}

// LISA clusters. Here "high" means good access, so the usual red/blue
// convention is flipped: pockets of poor access (low-low) are the ones in red.
export const LISA_COLOURS: Record<Cluster, string> = {
  'low-low': '#d7191c',
  'low-high': '#fdae61',
  'high-low': '#abd9e9',
  'high-high': '#2c7bb6',
  not_significant: '#e8e8e8',
}

/** MapLibre expression colouring a LISA cluster `property`. */
export function lisaColourExpression(property: string): unknown[] {
  const match: unknown[] = ['match', ['get', property]]
  for (const [cluster, colour] of Object.entries(LISA_COLOURS)) match.push(cluster, colour)
  match.push(LISA_COLOURS.not_significant)
  return match
}

// Extra distance to the assigned centre over the nearest one (section 1.8), in
// metres: class lower bounds and their colours. 0 means the assigned centre is
// the nearest one.
export const EXTRA_DISTANCE_CLASSES: { from: number; colour: string }[] = [
  { from: 0, colour: '#e8e8e8' },
  { from: 1, colour: '#fdd49e' },
  { from: 250, colour: '#fc8d59' },
  { from: 500, colour: '#d7301f' },
  { from: 1000, colour: '#7f0000' },
]

/** MapLibre expression colouring the extra distance `extra_distance_m`. */
export function extraDistanceExpression(): unknown[] {
  const step: unknown[] = ['step', ['coalesce', ['get', 'extra_distance_m'], 0], EXTRA_DISTANCE_CLASSES[0].colour]
  for (const c of EXTRA_DISTANCE_CLASSES.slice(1)) step.push(c.from, c.colour)
  return step
}

// Fill opacity used when areas are not faded by density.
export const FILL_OPACITY = 0.75

/**
 * Fill opacity growing with population density (inhabitants per km2), so that
 * large, almost empty areas (woodland, parks, airport) do not dominate the map.
 * In Madrid the median census section has about 33,000 inhabitants/km2 and
 * only 10 % are below 9,000.
 */
export function densityOpacityExpression(): unknown[] {
  return ['interpolate', ['linear'], ['get', 'density'], 0, 0.12, 1000, 0.25, 5000, 0.55, 10000, FILL_OPACITY]
}
