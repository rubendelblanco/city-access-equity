<script lang="ts">
  import {
    Map as MapLibreMap,
    NavigationControl,
    Popup,
    type ExpressionSpecification,
    type GeoJSONSource,
  } from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'
  import type { Centres, ZoneProperties, Zones } from './data'
  import { fillColourExpression, type Classes } from './scale'

  interface Props {
    center: [number, number]
    zoom: number
    zones?: Zones
    centres?: Centres
    indicator?: string
    classes?: Classes
  }

  let { center, zoom, zones, centres, indicator, classes }: Props = $props()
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
    // Insert below the basemap labels so street names stay readable.
    const firstSymbol = m.getStyle().layers.find((l) => l.type === 'symbol')?.id
    m.addLayer(
      { id: 'zones-fill', type: 'fill', source: 'zones', paint: { 'fill-opacity': 0.75 } },
      firstSymbol,
    )
    m.addLayer(
      {
        id: 'zones-outline',
        type: 'line',
        source: 'zones',
        paint: { 'line-color': '#ffffff', 'line-width': 0.8 },
      },
      firstSymbol,
    )
    m.addLayer({
      id: 'centres',
      type: 'circle',
      source: 'centres',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 2.5, 15, 6],
        'circle-color': '#1b1b1b',
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 1,
      },
    })

    m.on('click', 'zones-fill', (e) => {
      const p = e.features?.[0]?.properties as ZoneProperties | undefined
      if (!p || !indicator) return
      const nearest = p.nearest_centre_m == null ? '—' : `${formatInteger.format(p.nearest_centre_m)} m`
      new Popup()
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>${p.name}</strong> <small>(${p.district_name})</small><br>` +
            `Población: ${formatInteger.format(p.population)}<br>` +
            `Accesibilidad: ${formatNumber.format(Number(p[indicator as `access_${string}`]))} centros / 10 000 hab.<br>` +
            `Centro más cercano: ${nearest} a pie`,
        )
        .addTo(m)
    })
    m.on('click', 'centres', (e) => {
      const name = e.features?.[0]?.properties?.name
      if (name) new Popup().setLngLat(e.lngLat).setText(name).addTo(m)
    })
    for (const layer of ['zones-fill', 'centres']) {
      m.on('mouseenter', layer, () => (m.getCanvas().style.cursor = 'pointer'))
      m.on('mouseleave', layer, () => (m.getCanvas().style.cursor = ''))
    }
  })

  // Recolour whenever the indicator or its classes change.
  $effect(() => {
    if (!map || !styleReady || !indicator || !classes || !zones) return
    if (!map.getLayer('zones-fill')) return
    map.setPaintProperty(
      'zones-fill',
      'fill-color',
      fillColourExpression(indicator, classes) as ExpressionSpecification,
    )
  })
</script>

<div class="map" bind:this={container}></div>

<style>
  .map {
    width: 100%;
    height: 100%;
  }
</style>
