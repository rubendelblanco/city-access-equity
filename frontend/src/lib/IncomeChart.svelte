<script lang="ts">
  import * as Plot from '@observablehq/plot'
  import { i18n, numberFormat } from './i18n.svelte'

  interface Props {
    // Mean of the shown value per income quintile, poorest first (section 2.3)
    means: number[]
    // Mean income of each quintile, in euros
    incomes: number[]
    yLabel: string
  }

  let { means, incomes, yLabel }: Props = $props()
  let container: HTMLDivElement | undefined = $state()

  let formatEuros = $derived(numberFormat({ maximumFractionDigits: 0 }))
  let formatValue = $derived(numberFormat({ maximumFractionDigits: 1 }))

  $effect(() => {
    if (!container) return
    const t = i18n.t.chart
    const data = means.map((value, i) => ({
      quintile: `${t.quintile(i + 1)}\n${t.euros(formatEuros.format(incomes[i]))}`,
      value,
    }))
    const chart = Plot.plot({
      width: 280,
      height: 160,
      marginTop: 28,
      marginLeft: 36,
      marginBottom: 34,
      style: { background: 'transparent', fontSize: '10px' },
      x: { label: null, domain: data.map((d) => d.quintile) },
      y: { label: yLabel, grid: true, zero: true },
      marks: [
        Plot.barY(data, { x: 'quintile', y: 'value', fill: '#3a7ca5' }),
        Plot.text(data, {
          x: 'quintile',
          y: 'value',
          text: (d: { value: number }) => formatValue.format(d.value),
          dy: -6,
        }),
        Plot.ruleY([0]),
      ],
    })
    container.replaceChildren(chart)
    return () => chart.remove()
  })
</script>

<div bind:this={container} class="chart"></div>

<style>
  .chart {
    margin: 0.25rem 0;
  }

  .chart :global(svg) {
    max-width: 100%;
    height: auto;
    overflow: visible;
  }
</style>
