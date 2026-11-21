<script lang="ts">
  import type { Cluster } from './data'
  import { LISA_COLOURS } from './scale'

  interface Props {
    counts: Partial<Record<Cluster, number>>
    unitLabel: string
  }

  let { counts, unitLabel }: Props = $props()
  const format = new Intl.NumberFormat('es-ES')

  // User-facing text stays in Spanish (D13)
  const LABELS: Record<Cluster, string> = {
    'low-low': 'Bolsa de mal acceso (bajo-bajo)',
    'low-high': 'Islote mal servido (bajo-alto)',
    'high-low': 'Islote bien servido (alto-bajo)',
    'high-high': 'Zona bien servida (alto-alto)',
    not_significant: 'No significativo',
  }
</script>

<div class="legend">
  <p class="title">Agrupaciones LISA (p ≤ 0,05)</p>
  <ul>
    {#each Object.entries(LABELS) as [cluster, label] (cluster)}
      <li>
        <span class="swatch" style:background={LISA_COLOURS[cluster as Cluster]}></span>
        {label}
        <span class="count">{format.format(counts[cluster as Cluster] ?? 0)} {unitLabel}</span>
      </li>
    {/each}
  </ul>
</div>

<style>
  .legend {
    font-size: 0.8rem;
  }

  .title {
    margin: 0 0 0.25rem;
    font-weight: 600;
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

  .count {
    margin-left: auto;
    opacity: 0.7;
  }

  .swatch {
    width: 0.9rem;
    height: 0.9rem;
    flex: none;
    border-radius: 2px;
    border: 1px solid rgb(0 0 0 / 0.15);
  }
</style>
