// Colour classification for the choropleth.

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
