<script lang="ts">
  import type { AgeGroups } from './data'

  interface Props {
    ages: AgeGroups
    indicator: string
  }

  let { ages, indicator }: Props = $props()

  // User-facing text stays in Spanish (D13)
  const format = new Intl.NumberFormat('es-ES')
  const formatPercent = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })
  const formatSignedPercent = new Intl.NumberFormat('es-ES', {
    style: 'percent',
    maximumFractionDigits: 1,
    signDisplay: 'exceptZero',
  })

  function ageLabel(first: number, last: number | null): string {
    if (last === null) return `${first} años o más`
    if (first === 0) return `Menores de ${last + 1}`
    return `De ${first} a ${last} años`
  }
</script>

<table>
  <thead>
    <tr><th></th><th>Acceso</th><th>Sin centro</th><th>Distancia</th></tr>
  </thead>
  <tbody>
    {#each Object.values(ages.groups) as group (group.first_age)}
      {@const g = group.indicators[indicator]}
      <tr>
        <th>{ageLabel(group.first_age, group.last_age)}</th>
        <td>{formatSignedPercent.format(g.ratio - 1)}</td>
        <td>{formatPercent.format(g.zero_access_share)}</td>
        <td>{format.format(Math.round(group.distances.nearest_centre_m))} m</td>
      </tr>
    {/each}
    <tr class="total">
      <th>Toda la población</th>
      <td>—</td>
      <td>{formatPercent.format(ages.total.indicators[indicator].zero_access_share)}</td>
      <td>{format.format(Math.round(ages.total.distances.nearest_centre_m))} m</td>
    </tr>
  </tbody>
</table>

<style>
  table {
    border-collapse: collapse;
    font-size: 0.8rem;
    margin: 0.25rem 0;
  }

  th,
  td {
    padding: 0.1rem 0.3rem;
    text-align: right;
    vertical-align: bottom;
  }

  thead th {
    font-weight: 400;
    opacity: 0.75;
  }

  tbody th {
    text-align: left;
    font-weight: 400;
  }

  .total {
    border-top: 1px solid rgb(127 127 127 / 0.35);
  }
</style>
