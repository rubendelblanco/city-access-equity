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

  // User-facing text stays in Spanish (D13)
  const CLUSTER_LABELS: Record<Cluster, string> = {
    'low-low': 'bolsa de mal acceso (bajo-bajo)',
    'low-high': 'islote mal servido (bajo-alto)',
    'high-low': 'islote bien servido (alto-bajo)',
    'high-high': 'zona bien servida (alto-alto)',
    not_significant: 'no significativa',
  }
  const EMPTY: FeatureCollection<Point, ProposalProperties> = { type: 'FeatureCollection', features: [] }
  let container: HTMLDivElement
  let map: MapLibreMap | undefined = $state()
  let styleReady = $state(false)

  const formatNumber = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 2 })
  const formatInteger = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0 })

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
    m.addLayer({
      id: 'centres',
      type: 'circle',
      source: 'centres',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 2.5, 15, 6],
        // Neighbouring municipalities' centres (section 1.9): hollow
        'circle-color': ['case', ['get', 'in_city'], '#1b1b1b', '#ffffff'],
        'circle-stroke-color': ['case', ['get', 'in_city'], '#ffffff', '#1b1b1b'],
        'circle-stroke-width': ['case', ['get', 'in_city'], 1, 1.5],
      },
    })

    m.addLayer({
      id: 'proposals',
      type: 'circle',
      source: 'proposals',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 6, 15, 11],
        'circle-color': '#d7301f',
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 2,
      },
    })

    m.on('click', 'zones-fill', (e) => {
      const p = e.features?.[0]?.properties as (ZoneProperties | SectionProperties) | undefined
      if (!p || !indicator) return
      const isSection = 'section_id' in p
      const distance = p.nearest_centre_m == null ? '—' : `${formatInteger.format(p.nearest_centre_m)} m a pie`
      const title = isSection
        ? `<strong>Sección ${p.section_id}</strong><br><small>${p.name} (${p.district_name})</small>`
        : `<strong>${p.name}</strong> <small>(${p.district_name})</small>`
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `${title}<br>` +
            `Población: ${formatInteger.format(p.population)} (${formatInteger.format(p.density)} hab./km²)<br>` +
            `Accesibilidad: ${formatNumber.format(Number(p[indicator as `access_${string}`]))} médicos / 10 000 hab.<br>` +
            (isSection ? `Centro más cercano: ${distance}` : `Distancia media al centro más cercano: ${distance}`) +
            (p.assigned_centre_m == null
              ? ''
              : `<br>${isSection ? 'Centro asignado' : 'Distancia media al centro asignado'}: ${formatInteger.format(p.assigned_centre_m)} m` +
                (p.extra_distance_m && p.extra_distance_m > 0 ? ` (${formatInteger.format(p.extra_distance_m)} m más)` : '')) +
            `<br>Agrupación LISA: ${CLUSTER_LABELS[p[`lisa_${indicator}` as `lisa_${string}`]] ?? '—'}` +
            ('income_median_equivalised' in p && p.income_median_equivalised != null
              ? `<br>Renta mediana por unidad de consumo: ${formatInteger.format(p.income_median_equivalised)} €`
              : ''),
        )
        .addTo(m)
    })
    m.on('click', 'centres', (e) => {
      const c = e.features?.[0]?.properties as CentreProperties | undefined
      if (!c) return
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>${c.name}</strong><br>` +
            `Medicina de familia: ${c.family_doctors} · Pediatría: ${c.paediatricians}<br>` +
            `Enfermería: ${c.nurses}` +
            (c.in_city
              ? `<br>Población asignada (SERMAS): ${c.assigned_population == null ? 'sin dato' : formatInteger.format(c.assigned_population)}<br>` +
                `Población por cercanía: ${formatInteger.format(c.nearest_population)}`
              : '<br><small>Municipio vecino: cuenta para el acceso de los barrios cercanos.</small>'),
        )
        .addTo(m)
    })
    m.on('click', 'proposals', (e) => {
      const c = e.features?.[0]?.properties as ProposalProperties | undefined
      if (!c) return
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>Centro nuevo propuesto</strong><br><small>${c.zone} (${c.district})</small><br>` +
            `${formatInteger.format(c.capacity)} médicos (la plantilla típica de un centro)<br>` +
            (c.covered_population > 0
              ? `Da un centro a menos de ${formatInteger.format(c.threshold_m)} m a ` +
                `${formatInteger.format(c.covered_population)} personas que hoy no lo tienen`
              : `Alrededor todos tenían ya un centro a menos de ${formatInteger.format(c.threshold_m)} m: ` +
                `este reparte la demanda de los centros cercanos`),
        )
        .addTo(m)
    })
    for (const layer of ['zones-fill', 'centres', 'proposals']) {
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
