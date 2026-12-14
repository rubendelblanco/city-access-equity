<script lang="ts">
  import {
    Map as MapLibreMap,
    NavigationControl,
    Popup,
    setWorkerUrl,
    type ExpressionSpecification,
    type GeoJSONSource,
  } from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  // MapLibre looks for its worker next to its own module. In a production
  // build that module is merged into the app bundle and the worker file is not
  // emitted, so the map stays blank. Importing it with ?url makes Vite emit it.
  import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

  setWorkerUrl(workerUrl)
  import type { FeatureCollection, Point } from 'geojson'
  import type {
    CentreProperties,
    Centres,
    Cluster,
    Layer,
    ProposalProperties,
    SectionProperties,
    Sections,
    ZoneProperties,
    Zones,
  } from './data'
  import { featureBounds } from './geo'
  import { i18n, numberFormat } from './i18n.svelte'
  import {
    densityOpacityExpression,
    extraDistanceExpression,
    fillColourExpression,
    FILL_OPACITY,
    lisaColourExpression,
    type Classes,
  } from './scale'

  interface Props {
    center: [number, number]
    zoom: number
    // Polygons to colour: neighbourhoods or census sections
    zones?: Zones | Sections
    centres?: Centres
    // Proposed new centres (section 3), drawn on top; empty when not shown
    proposals?: FeatureCollection<Point, ProposalProperties>
    indicator?: string
    classes?: Classes
    layer?: Layer
    // Fade sparsely populated areas
    fadeByDensity?: boolean
    // Guided story: frame and outline these zones (by zone_id); an empty list
    // frames the whole city, undefined leaves the camera alone.
    focus?: string[]
    // Room (in pixels) taken by panels over the map, so framing avoids them.
    padding?: { top: number; right: number; bottom: number; left: number }
  }

  let {
    center,
    zoom,
    zones,
    centres,
    proposals,
    indicator,
    classes,
    layer = 'access',
    fadeByDensity = true,
    focus,
    padding = { top: 40, right: 40, bottom: 40, left: 40 },
  }: Props = $props()

  const EMPTY: FeatureCollection<Point, ProposalProperties> = { type: 'FeatureCollection', features: [] }
  let container: HTMLDivElement
  let map: MapLibreMap | undefined = $state()
  let styleReady = $state(false)

  // From this zoom on, centres are drawn as icons instead of dots: zoomed
  // out there is no room for them without hiding the map underneath.
  const ICON_ZOOM = 13
  const ICON_PIXEL_RATIO = 2

  /** A health-centre icon: a rounded square with a cross, drawn on a canvas. */
  function centreIcon(background: string, border: string, cross: string): ImageData {
    const size = 22 * ICON_PIXEL_RATIO
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = size
    const ctx = canvas.getContext('2d')!
    ctx.scale(ICON_PIXEL_RATIO, ICON_PIXEL_RATIO)
    ctx.beginPath()
    ctx.roundRect(1, 1, 20, 20, 4)
    ctx.fillStyle = background
    ctx.fill()
    ctx.lineWidth = 1.5
    ctx.strokeStyle = border
    ctx.stroke()
    ctx.fillStyle = cross
    ctx.fillRect(9, 5, 4, 12)
    ctx.fillRect(5, 9, 12, 4)
    return ctx.getImageData(0, 0, size, size)
  }

  let formatNumber = $derived(numberFormat({ maximumFractionDigits: 2 }))
  let formatInteger = $derived(numberFormat({ maximumFractionDigits: 0 }))

  // MapLibre is used imperatively: the component creates the instance
  // and destroys it on unmount (D10).
  $effect(() => {
    const instance = new MapLibreMap({
      container,
      // Free vector basemap, no API key required
      style: 'https://tiles.openfreemap.org/styles/positron',
      center,
      zoom,
    })
    instance.addControl(new NavigationControl(), 'top-right')
    instance.on('load', () => (styleReady = true))
    map = instance
    return () => {
      styleReady = false
      instance.remove()
    }
  })

  // Add sources and layers once the style and the data are available.
  $effect(() => {
    if (!map || !styleReady || !zones || !centres) return
    const m = map

    const zonesSource = m.getSource('zones') as GeoJSONSource | undefined
    if (zonesSource) {
      zonesSource.setData(zones)
      ;(m.getSource('centres') as GeoJSONSource).setData(centres)
      return
    }

    m.addSource('zones', { type: 'geojson', data: zones })
    m.addSource('centres', { type: 'geojson', data: centres })
    m.addSource('proposals', { type: 'geojson', data: proposals ?? EMPTY })
    // Insert below the basemap labels so street names stay readable.
    const firstSymbol = m.getStyle().layers.find((l) => l.type === 'symbol')?.id
    m.addLayer(
      { id: 'zones-fill', type: 'fill', source: 'zones', paint: { 'fill-opacity': FILL_OPACITY } },
      firstSymbol,
    )
    m.addLayer(
      {
        id: 'zones-outline',
        type: 'line',
        source: 'zones',
        paint: { 'line-color': '#ffffff', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.3, 14, 1] },
      },
      firstSymbol,
    )
    m.addLayer(
      {
        id: 'zones-focus',
        type: 'line',
        source: 'zones',
        filter: ['in', ['get', 'zone_id'], ['literal', []]],
        paint: { 'line-color': '#1b1b1b', 'line-width': 2.5 },
      },
      firstSymbol,
    )
    // Same colours for dots and icons. Neighbouring municipalities' centres
    // (section 1.9) are hollow; proposed ones are red.
    const pixelRatio = ICON_PIXEL_RATIO
    m.addImage('centre-city', centreIcon('#1b1b1b', '#ffffff', '#ffffff'), { pixelRatio })
    m.addImage('centre-neighbour', centreIcon('#ffffff', '#1b1b1b', '#1b1b1b'), { pixelRatio })
    m.addImage('centre-proposal', centreIcon('#d7301f', '#ffffff', '#ffffff'), { pixelRatio })
    const iconSize: ExpressionSpecification = ['interpolate', ['linear'], ['zoom'], ICON_ZOOM, 0.8, 16, 1.1]
    m.addLayer({
      id: 'centres',
      type: 'circle',
      source: 'centres',
      maxzoom: ICON_ZOOM,
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 2.5, ICON_ZOOM, 5],
        'circle-color': ['case', ['get', 'in_city'], '#1b1b1b', '#ffffff'],
        'circle-stroke-color': ['case', ['get', 'in_city'], '#ffffff', '#1b1b1b'],
        'circle-stroke-width': ['case', ['get', 'in_city'], 1, 1.5],
      },
    })
    m.addLayer({
      id: 'centres-icon',
      type: 'symbol',
      source: 'centres',
      minzoom: ICON_ZOOM,
      layout: {
        'icon-image': ['case', ['get', 'in_city'], 'centre-city', 'centre-neighbour'],
        'icon-size': iconSize,
        'icon-allow-overlap': true,
        'icon-ignore-placement': true,
      },
    })

    m.addLayer({
      id: 'proposals',
      type: 'circle',
      source: 'proposals',
      maxzoom: ICON_ZOOM,
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 6, ICON_ZOOM, 9],
        'circle-color': '#d7301f',
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 2,
      },
    })
    m.addLayer({
      id: 'proposals-icon',
      type: 'symbol',
      source: 'proposals',
      minzoom: ICON_ZOOM,
      layout: {
        'icon-image': 'centre-proposal',
        'icon-size': iconSize,
        'icon-allow-overlap': true,
        'icon-ignore-placement': true,
      },
    })

    m.on('click', 'zones-fill', (e) => {
      const p = e.features?.[0]?.properties as (ZoneProperties | SectionProperties) | undefined
      if (!p || !indicator) return
      const t = i18n.t.popup
      const integer = (n: number) => formatInteger.format(n)
      const isSection = 'section_id' in p
      const distance = p.nearest_centre_m == null ? '—' : t.walk(integer(p.nearest_centre_m))
      const title = isSection
        ? `<strong>${t.section(p.section_id)}</strong><br><small>${p.name} (${p.district_name})</small>`
        : `<strong>${p.name}</strong> <small>(${p.district_name})</small>`
      const cluster = i18n.t.lisa.clusters[p[`lisa_${indicator}` as `lisa_${string}`] as Cluster] as string | undefined
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `${title}<br>` +
            `${t.population(integer(p.population), integer(p.density))}<br>` +
            `${t.access(formatNumber.format(Number(p[indicator as `access_${string}`])))}<br>` +
            (isSection ? t.nearestCentre(distance) : t.meanNearest(distance)) +
            (p.assigned_centre_m == null
              ? ''
              : `<br>${isSection ? t.assignedCentre(integer(p.assigned_centre_m)) : t.meanAssigned(integer(p.assigned_centre_m))}` +
                (p.extra_distance_m && p.extra_distance_m > 0 ? t.extra(integer(p.extra_distance_m)) : '')) +
            `<br>${t.lisa(cluster ? cluster.charAt(0).toLowerCase() + cluster.slice(1) : '—')}` +
            ('income_median_equivalised' in p && p.income_median_equivalised != null
              ? `<br>${t.income(integer(p.income_median_equivalised))}`
              : ''),
        )
        .addTo(m)
    })
    m.on('click', ['centres', 'centres-icon'], (e) => {
      const c = e.features?.[0]?.properties as CentreProperties | undefined
      if (!c) return
      const t = i18n.t.popup
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>${c.name}</strong><br>` +
            `${t.doctors(c.family_doctors, c.paediatricians)}<br>` +
            t.nurses(c.nurses) +
            (c.in_city
              ? `<br>${t.assignedPopulation(c.assigned_population == null ? t.noData : formatInteger.format(c.assigned_population))}<br>` +
                t.nearestPopulation(formatInteger.format(c.nearest_population))
              : `<br><small>${t.neighbour}</small>`),
        )
        .addTo(m)
    })
    m.on('click', ['proposals', 'proposals-icon'], (e) => {
      const c = e.features?.[0]?.properties as ProposalProperties | undefined
      if (!c) return
      const t = i18n.t.popup
      const threshold = formatInteger.format(c.threshold_m)
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>${t.proposal}</strong><br><small>${c.zone} (${c.district})</small><br>` +
            `${t.capacity(formatInteger.format(c.capacity))}<br>` +
            (c.covered_population > 0
              ? t.covers(threshold, formatInteger.format(c.covered_population))
              : t.coversNone(threshold)),
        )
        .addTo(m)
    })
    for (const layer of ['zones-fill', 'centres', 'centres-icon', 'proposals', 'proposals-icon']) {
      m.on('mouseenter', layer, () => (m.getCanvas().style.cursor = 'pointer'))
      m.on('mouseleave', layer, () => (m.getCanvas().style.cursor = ''))
    }
  })

  $effect(() => {
    if (!map || !styleReady) return
    ;(map.getSource('proposals') as GeoJSONSource | undefined)?.setData(proposals ?? EMPTY)
  })

  // Recolour whenever the indicator, its classes or the layer change.
  $effect(() => {
    if (!map || !styleReady || !indicator || !classes || !zones) return
    if (!map.getLayer('zones-fill')) return
    const expression =
      layer === 'lisa'
        ? lisaColourExpression(`lisa_${indicator}`)
        : layer === 'extra'
          ? extraDistanceExpression()
          : fillColourExpression(indicator, classes)
    map.setPaintProperty('zones-fill', 'fill-color', expression as ExpressionSpecification)
  })

  // Story focus: outline the zones and fly to them (or to the whole city).
  $effect(() => {
    if (!map || !styleReady || !zones || !map.getLayer('zones-focus')) return
    const ids = focus ?? []
    map.setFilter('zones-focus', ['in', ['get', 'zone_id'], ['literal', ids]])
    if (focus === undefined) return
    const features = ids.length ? zones.features.filter((f) => ids.includes(f.properties.zone_id)) : zones.features
    const bounds = featureBounds(features)
    if (bounds) map.fitBounds(bounds, { padding, duration: 1800, maxZoom: 13.5 })
  })

  $effect(() => {
    if (!map || !styleReady || !zones || !map.getLayer('zones-fill')) return
    const opacity = fadeByDensity ? (densityOpacityExpression() as ExpressionSpecification) : FILL_OPACITY
    map.setPaintProperty('zones-fill', 'fill-opacity', opacity)
  })
</script>

<div class="map" bind:this={container}></div>

<style>
  .map {
    width: 100%;
    height: 100%;
  }
</style>
