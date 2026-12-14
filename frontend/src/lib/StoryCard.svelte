<script lang="ts">
  import { fade, fly } from 'svelte/transition'
  import AgeTable from './AgeTable.svelte'
  import type { CityData } from './data'
  import { i18n } from './i18n.svelte'
  import IncomeChart from './IncomeChart.svelte'
  import type { StoryStep } from './story'

  interface Props {
    steps: StoryStep[]
    data: CityData
    // Indicator currently on the map (set by the step)
    indicator: string
    index: number
    onclose: () => void
  }

  let { steps, data, indicator, index = $bindable(), onclose }: Props = $props()

  let step = $derived(steps[index])
  let text = $derived(step.text[i18n.lang])
  let t = $derived(i18n.t.story)
  let last = $derived(index === steps.length - 1)
  let income = $derived(data.summary.income ? data.summary.income.measures[data.summary.income.main] : undefined)

  function go(to: number) {
    index = Math.max(0, Math.min(steps.length - 1, to))
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.target instanceof HTMLInputElement) return
    if (event.key === 'ArrowRight') go(index + 1)
    else if (event.key === 'ArrowLeft') go(index - 1)
    else if (event.key === 'Escape') onclose()
  }
</script>

<svelte:window {onkeydown} />

<section class="card" aria-label={t.label} transition:fly={{ y: 24, duration: 300 }}>
  <header>
    <span class="counter">{index + 1} / {steps.length}</span>
    <button class="close" onclick={onclose} aria-label={t.close}>×</button>
  </header>

  {#key index}
    <div class="content" in:fade={{ duration: 350, delay: 100 }}>
      <h2>{text.title}</h2>
      {#each text.paragraphs(data) as paragraph, i (i)}
        <p>{paragraph}</p>
      {/each}
      {#if step.chart === 'income' && income && income.indicators[indicator]}
        <IncomeChart
          means={income.indicators[indicator].quantile_means}
          incomes={income.quantile_income}
          yLabel={i18n.t.chart.yLabel}
        />
      {:else if step.chart === 'ages' && data.summary.age_groups}
        <AgeTable ages={data.summary.age_groups} {indicator} />
      {/if}
    </div>
  {/key}

  <footer>
    <div class="dots" role="tablist" aria-label={t.steps}>
      {#each steps as s, i (i)}
        <button
          class="dot"
          class:active={i === index}
          role="tab"
          aria-selected={i === index}
          aria-label={s.text[i18n.lang].title}
          onclick={() => go(i)}
        ></button>
      {/each}
    </div>
    <div class="nav">
      <button onclick={() => go(index - 1)} disabled={index === 0}>{t.previous}</button>
      {#if last}
        <button class="primary" onclick={onclose}>{t.explore}</button>
      {:else}
        <button class="primary" onclick={() => go(index + 1)}>{t.next}</button>
      {/if}
    </div>
  </footer>
</section>

<style>
  .card {
    --card-bg: #ffffff;
    --card-fg: #1b1b1b;
    position: absolute;
    left: 1rem;
    bottom: 1.5rem;
    width: min(23rem, calc(100% - 2rem));
    max-height: calc(100% - 3rem);
    display: flex;
    flex-direction: column;
    background: var(--card-bg);
    color: var(--card-fg);
    border-radius: 10px;
    box-shadow: 0 6px 24px rgb(0 0 0 / 0.22);
    padding: 0.9rem 1.1rem 0.8rem;
    font-size: 0.95rem;
    z-index: 2;
  }

  @media (prefers-color-scheme: dark) {
    .card {
      --card-bg: #23262b;
      --card-fg: #f1f1f1;
    }
  }

  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .counter {
    font-size: 0.75rem;
    opacity: 0.6;
  }

  .close {
    border: none;
    background: none;
    color: inherit;
    font-size: 1.4rem;
    line-height: 1;
    cursor: pointer;
    opacity: 0.6;
  }

  .content {
    overflow-y: auto;
  }

  h2 {
    font-size: 1.15rem;
    margin: 0.2rem 0 0.5rem;
    line-height: 1.25;
  }

  p {
    margin: 0 0 0.55rem;
    line-height: 1.45;
  }

  footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
    margin-top: 0.4rem;
  }

  .dots {
    display: flex;
    gap: 0.3rem;
    flex-wrap: wrap;
  }

  .dot {
    width: 0.55rem;
    height: 0.55rem;
    padding: 0;
    border-radius: 50%;
    border: none;
    background: currentColor;
    opacity: 0.25;
    cursor: pointer;
  }

  .dot.active {
    opacity: 0.9;
  }

  .nav {
    display: flex;
    gap: 0.4rem;
  }

  .nav button {
    font: inherit;
    font-size: 0.85rem;
    padding: 0.35rem 0.75rem;
    border-radius: 6px;
    border: 1px solid rgb(127 127 127 / 0.4);
    background: transparent;
    color: inherit;
    cursor: pointer;
  }

  .nav button:disabled {
    opacity: 0.35;
    cursor: default;
  }

  .nav .primary {
    background: #3a7ca5;
    border-color: #3a7ca5;
    color: #ffffff;
  }

  @media (max-width: 700px) {
    .card {
      left: 0.5rem;
      right: 0.5rem;
      bottom: 0.5rem;
      width: auto;
      max-height: 55%;
      font-size: 0.9rem;
    }
  }
</style>
