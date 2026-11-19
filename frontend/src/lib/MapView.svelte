<script lang="ts">
  import { Map as MapLibreMap, NavigationControl } from 'maplibre-gl'
  import 'maplibre-gl/dist/maplibre-gl.css'

  interface Props {
    center: [number, number]
    zoom: number
  }

  let { center, zoom }: Props = $props()
  let container: HTMLDivElement

  // MapLibre is used imperatively: the component creates the instance
  // and destroys it on unmount (D10).
  $effect(() => {
    const map = new MapLibreMap({
      container,
      // Free vector basemap, no API key required
      style: 'https://tiles.openfreemap.org/styles/positron',
      center,
      zoom,
    })
    map.addControl(new NavigationControl(), 'top-right')
    return () => map.remove()
  })
</script>

<div class="map" bind:this={container}></div>

<style>
  .map {
    width: 100%;
    height: 100%;
  }
</style>
