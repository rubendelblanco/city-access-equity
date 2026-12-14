<script lang="ts">
  import { i18n, numberFormat } from './i18n.svelte'
  import { NO_ACCESS_COLOUR, PALETTE, type Classes } from './scale'

  interface Props {
    classes: Classes
  }

  let { classes }: Props = $props()
  let format = $derived(numberFormat({ maximumFractionDigits: 2 }))

  // Labels for each colour: [lower, upper) ranges between the class breaks.
  let rows = $derived.by(() => {
    const bounds = [classes.min, ...classes.breaks, classes.max]
    return PALETTE.slice(0, bounds.length - 1).map((colour, i) => ({
      colour,
      label: `${format.format(bounds[i])} – ${format.format(bounds[i + 1])}`,
    }))
  })
</script>

<div class="legend">
  <p class="title">{i18n.t.legend.title}</p>
  <ul>
    <li><span class="swatch" style:background={NO_ACCESS_COLOUR}></span> {i18n.t.legend.noAccess}</li>
    {#each rows as row (row.colour)}
      <li><span class="swatch" style:background={row.colour}></span> {row.label}</li>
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

  .swatch {
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 2px;
    border: 1px solid rgb(0 0 0 / 0.15);
  }
</style>
