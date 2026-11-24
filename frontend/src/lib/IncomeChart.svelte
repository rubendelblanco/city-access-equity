<script lang="ts">
  import * as Plot from '@observablehq/plot'

  interface Props {
    // Mean of the shown value per income quintile, poorest first (section 2.3)
    means: number[]
    // Mean income of each quintile, in euros
    incomes: number[]
    yLabel: string
  }

  let { means, incomes, yLabel }: Props = $props()
  let container: HTMLDivElement | undefined = $state()

  const formatEuros = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0 })
  const formatValue = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 })

  $effect(() => {
    if (!container) return
    // User-facing labels stay in Spanish (D13)
    const data = means.map((value, i) => ({
      quintile: `${i + 1}.º\n${formatEuros.format(incomes[i])} €`,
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
