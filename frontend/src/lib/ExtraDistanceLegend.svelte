<script lang="ts">
  import { EXTRA_DISTANCE_CLASSES } from './scale'

  const format = new Intl.NumberFormat('es-ES', { useGrouping: 'always' })

  // User-facing text stays in Spanish (D13)
  function label(i: number): string {
    const from = EXTRA_DISTANCE_CLASSES[i].from
    const next = EXTRA_DISTANCE_CLASSES[i + 1]?.from
    if (from === 0) return 'Le toca el centro más cercano'
    if (next === undefined) return `Más de ${format.format(from)} m de más`
    return `${format.format(from === 1 ? 0 : from)} – ${format.format(next)} m de más`
  }
</script>

<div class="legend">
  <p class="title">Distancia de más al centro asignado</p>
  <ul>
    {#each EXTRA_DISTANCE_CLASSES as c, i (c.from)}
      <li><span class="swatch" style:background={c.colour}></span> {label(i)}</li>
    {/each}
  </ul>
  <p class="note">Frente al centro más cercano, según la zona básica de salud de cada sección.</p>
</div>

<style>
  .legend {
    font-size: 0.8rem;
  }

  .title {
    margin: 0 0 0.25rem;
    font-weight: 600;
  }

  .note {
    margin: 0.25rem 0 0;
    opacity: 0.75;
  }

  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  li {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    line-height: 1.6;
  }

  .swatch {
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 2px;
    border: 1px solid rgb(0 0 0 / 0.15);
  }
</style>
