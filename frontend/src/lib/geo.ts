// Small geometry helpers for framing the map.
import type { Feature, MultiPolygon, Polygon, Position } from 'geojson'

/** [[west, south], [east, north]] */
export type Bounds = [[number, number], [number, number]]

function visit(coordinates: Position[][] | Position[][][], extend: (p: Position) => void): void {
  for (const part of coordinates) {
    for (const ring of part) {
      if (typeof ring[0] === 'number') extend(ring as Position)
      else for (const point of ring as Position[]) extend(point)
    }
  }
}

/** Bounding box of polygon features, or undefined when there are none. */
export function featureBounds(features: Feature<Polygon | MultiPolygon>[]): Bounds | undefined {
  let west = Infinity
  let south = Infinity
  let east = -Infinity
  let north = -Infinity
  const extend = ([x, y]: Position) => {
    west = Math.min(west, x)
    south = Math.min(south, y)
    east = Math.max(east, x)
    north = Math.max(north, y)
  }
  for (const feature of features) visit(feature.geometry.coordinates, extend)
  return Number.isFinite(west) ? [[west, south], [east, north]] : undefined
}
