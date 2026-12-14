<script lang="ts">
  import type { AgeGroups } from './data'
  import { i18n, numberFormat } from './i18n.svelte'

  interface Props {
    ages: AgeGroups
    indicator: string
  }

  let { ages, indicator }: Props = $props()

  let t = $derived(i18n.t.ages)
  let format = $derived(numberFormat())
  let formatPercent = $derived(numberFormat({ style: 'percent', maximumFractionDigits: 1 }))
  let formatSignedPercent = $derived(
    numberFormat({ style: 'percent', maximumFractionDigits: 1, signDisplay: 'exceptZero' }),
  )

  function ageLabel(first: number, last: number | null): string {
    if (last === null) return t.over(first)
    if (first === 0) return t.under(last + 1)
    return t.range(first, last)
  }
</script>

<table>
  <thead>
    <tr><th></th><th>{t.access}</th><th>{t.noCentre}</th><th>{t.distance}</th></tr>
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
      <th>{t.total}</th>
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
