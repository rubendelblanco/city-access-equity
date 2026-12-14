<script lang="ts">
  import AgeTable from './lib/AgeTable.svelte'
  import type { FeatureCollection, Point } from 'geojson'
  import {
    indicatorKey,
    loadCityData,
    loadScenarios,
    parseIndicator,
    type CityData,
    type Decay,
    type Layer,
    type LocationModel,
    type Method,
    type ProposalProperties,
    type Scenarios,
    type Unit,
  } from './lib/data'
  import IncomeChart from './lib/IncomeChart.svelte'
  import ExtraDistanceLegend from './lib/ExtraDistanceLegend.svelte'
  import { i18n, LANGS, numberFormat } from './lib/i18n.svelte'
  import Legend from './lib/Legend.svelte'
  import LisaLegend from './lib/LisaLegend.svelte'
  import MapView from './lib/MapView.svelte'
  import { quantileClasses } from './lib/scale'
  import { DEFAULT_INDICATOR, DEFAULT_NEW_CENTRES, focusZoneIds } from './lib/story'
  import StoryCard from './lib/StoryCard.svelte'
  import { STORIES } from './stories'

  // User-facing text comes from the dictionaries in src/i18n/ (D13, D33)
  const CITY = 'madrid'
  const THRESHOLDS = [1000, 1500, 2000]
  let t = $derived(i18n.t)
  // Remembers that this browser has already seen the story (a convenience only).
  const STORY_SEEN_KEY = `story-seen-${CITY}`
  const steps = STORIES[CITY]

  let data: CityData | undefined = $state()
  // Raw error; the message comes from the dictionary
  let loadError = $state('')
  let method: Method = $state('3sfca')
  let decay: Decay = $state('gaussian')
  let threshold = $state(1500)
  let unit: Unit = $state('zones')
  let layer = $state<Layer>('access')
  let fadeByDensity = $state(true)
  let locationModel: LocationModel = $state('coverage')
  let newCentres = $state(DEFAULT_NEW_CENTRES)
  let scenarios: Scenarios | undefined = $state()
  let scenariosError = $state('')

  let storyOpen = $state(false)
  let storyIndex = $state(0)
  let saved: { method: Method; decay: Decay; threshold: number; unit: Unit; layer: Layer } | undefined
  let mapWidth = $state(0)
  let mapHeight = $state(0)

  $effect(() => {
    loadCityData(CITY)
      .then((d) => {
        data = d
        ;({ method, decay, threshold } = parseIndicator(d.summary.default))
        if (steps && !storySeen()) openStory()
      })
      .catch((e: unknown) => {
        loadError = String(e)
      })
  })

  function storySeen(): boolean {
    try {
      return localStorage.getItem(STORY_SEEN_KEY) === '1'
    } catch {
      return false
    }
  }

  function openStory() {
    saved = { method, decay, threshold, unit, layer }
    storyIndex = 0
    storyOpen = true
  }

  function closeStory() {
    storyOpen = false
    if (saved) ({ method, decay, threshold, unit, layer } = saved)
    try {
      localStorage.setItem(STORY_SEEN_KEY, '1')
    } catch {
      // Storage may be unavailable (private mode); the story just shows again.
    }
  }

  // Each step sets what the map shows.
  $effect(() => {
    if (!storyOpen || !data || !steps) return
    const view = steps[storyIndex].view
    const key = view.indicator === DEFAULT_INDICATOR ? data.summary.default : view.indicator
    ;({ method, decay, threshold } = parseIndicator(key))
    unit = view.unit
    layer = view.layer
    if (view.layer === 'new') {
      locationModel = 'coverage'
      newCentres = DEFAULT_NEW_CENTRES
    }
  })

  let optimization = $derived(data?.summary.optimization ?? undefined)
  let scenarioMode = $derived(layer === 'new' && optimization !== undefined)

  // The scenarios are only computed for one indicator: show it, and load the
  // per-section values the first time they are needed.
  $effect(() => {
    if (!scenarioMode || !optimization) return
    ;({ method, decay, threshold } = parseIndicator(optimization.indicator))
    if (scenarios || scenariosError) return
    loadScenarios(CITY)
      .then((s) => (scenarios = s))
      .catch((e: unknown) => (scenariosError = String(e)))
  })

  let solution = $derived(optimization?.models[locationModel][newCentres - 1])
  let proposals: FeatureCollection<Point, ProposalProperties> | undefined = $derived(
    scenarioMode && solution && optimization
      ? {
          type: 'FeatureCollection',
          features: solution.sites.map((site) => ({
            type: 'Feature',
            geometry: { type: 'Point', coordinates: [site.lon, site.lat] },
            properties: {
              zone: site.zone,
              district: site.district,
              covered_population: site.covered_population,
              capacity: optimization.new_centre_capacity,
              threshold_m: optimization.threshold_m,
            },
          })),
        }
      : undefined,
  )

  /** "A, B (2), C": zone names in order, repeated ones counted once. */
  function siteList(zones: string[]): string {
    const counts = new Map<string, number>()
    for (const zone of zones) counts.set(zone, (counts.get(zone) ?? 0) + 1)
    return [...counts].map(([zone, n]) => (n > 1 ? `${zone} (${n})` : zone)).join(', ')
  }

  let focus = $derived(storyOpen && data && steps ? focusZoneIds(steps[storyIndex], data) : undefined)
  // Keep framed zones clear of the story card: on the left on wide screens, at the bottom on narrow ones.
  let padding = $derived(
    mapWidth > 700
      ? { top: 50, right: 60, bottom: 50, left: 410 }
      : { top: 30, right: 30, bottom: Math.round(mapHeight * 0.58), left: 30 },
  )

  let indicator = $derived(indicatorKey(method, decay, threshold))
  let base = $derived(data ? (unit === 'zones' ? data.zones : data.sections) : undefined)
  // In scenario mode, each unit also carries its accessibility after opening
  // the proposed centres, as `access_scenario`.
  const SCENARIO_KEY = 'access_scenario'
  let shown = $derived.by(() => {
    if (!base || !scenarioMode || !scenarios) return base
    const values = scenarios.models[locationModel][String(newCentres)]?.[unit]
    if (!values) return base
    const ids = unit === 'zones' ? scenarios.zones : scenarios.sections
    const position = new Map(ids.map((id, i) => [id, i]))
    const idOf = (p: object) => String(unit === 'zones' ? (p as { zone_id: string }).zone_id : (p as { section_id: string }).section_id)
    return {
      ...base,
      features: base.features.map((f) => ({
        ...f,
        properties: { ...f.properties, [SCENARIO_KEY]: values[position.get(idOf(f.properties)) ?? -1] ?? 0 },
      })),
    } as typeof base
  })
  let mapIndicator = $derived(scenarioMode && scenarios ? SCENARIO_KEY : indicator)
  let classes = $derived(
    // Same classes as the current network, so the scenario map shows the change.
    base ? quantileClasses(base.features.map((f) => Number(f.properties[indicator as `access_${string}`]))) : undefined,
  )

  let format = $derived(numberFormat())
  let formatWeight = $derived(numberFormat({ maximumFractionDigits: 2 }))
  let formatGini = $derived(numberFormat({ minimumFractionDigits: 3, maximumFractionDigits: 3 }))
  let formatPercent = $derived(numberFormat({ style: 'percent', maximumFractionDigits: 1 }))
  let formatSigned = $derived(numberFormat({ maximumFractionDigits: 3, signDisplay: 'exceptZero' }))
  let fixed2 = $derived(numberFormat({ minimumFractionDigits: 2, maximumFractionDigits: 2 }))
  let fixed3 = $derived(numberFormat({ minimumFractionDigits: 3, maximumFractionDigits: 3 }))
  /** Fixed decimals in the current language; '—' when missing. */
  const fixed = (n: number | undefined, digits: 2 | 3) => (n == null ? '—' : (digits === 2 ? fixed2 : fixed3).format(n))
</script>

<main>
  <aside>
    <header class="title">
      <h1>{t.title}</h1>
      <div class="lang" role="group" aria-label={t.language}>
        {#each LANGS as lang (lang)}
          <button aria-pressed={i18n.lang === lang} onclick={() => i18n.set(lang)}>{lang.toUpperCase()}</button>
        {/each}
      </div>
    </header>

    {#if loadError}
      <p class="error">{t.loadError(loadError)}</p>
    {:else if !data}
      <p>{t.loading}</p>
    {:else}
      {@const s = data.summary}
      <p class="intro">{t.intro}</p>

      {#if steps}
        <button class="story-button" onclick={openStory} disabled={storyOpen}>
          ▶ {t.storyButton} <small>{t.storySteps(steps.length)}</small>
        </button>
      {/if}

      <fieldset>
        <legend>{t.layerLegend}</legend>
        {#each Object.entries(t.layers) as [key, label] (key)}
          {#if key !== 'new' || s.optimization}
            <label><input type="radio" bind:group={layer} value={key} /> {label}</label>
          {/if}
        {/each}
      </fieldset>

      <fieldset>
        <legend>{t.unitLegend}</legend>
        {#each Object.entries(t.units) as [key, label] (key)}
          <label><input type="radio" bind:group={unit} value={key} /> {label}</label>
        {/each}
      </fieldset>

      {#if scenarioMode && optimization && solution}
        {@const before = optimization.baseline}
        <fieldset>
          <legend>{t.locationLegend}</legend>
          {#each Object.entries(t.locations) as [key, label] (key)}
            <label><input type="radio" bind:group={locationModel} value={key} /> {label}</label>
          {/each}
          <label class="range">
            {t.newCentres} <strong>{newCentres}</strong>
            <input type="range" min="1" max={optimization.max_k} bind:value={newCentres} />
          </label>
          <p class="hint">{t.newCentresHint(format.format(optimization.new_centre_capacity))}</p>
          {#if locationModel === 'equity'}
            <p class="hint">{t.equityHint}</p>
          {/if}
        </fieldset>
        <dl class="key">
          <dt>{t.noCentreWithin(format.format(optimization.threshold_m))}</dt>
          <dd>
            {format.format(before.zero_access_population)} → <strong>{format.format(solution.zero_access_population)}</strong>
            {t.people}
          </dd>
          <dt>{t.meanNearest}</dt>
          <dd>{format.format(Math.round(before.mean_nearest_m))} → <strong>{format.format(Math.round(solution.mean_nearest_m))}</strong> m</dd>
          <dt>{t.giniBySection}</dt>
          <dd>{formatGini.format(before.gini)} → <strong>{formatGini.format(solution.gini)}</strong></dd>
          <dt>{t.where}</dt>
          <dd>{siteList(solution.sites.map((site) => site.zone))}</dd>
        </dl>
        {#if scenariosError}<p class="error">{t.scenariosError(scenariosError)}</p>{/if}
      {/if}

      <fieldset disabled={scenarioMode}>
        <legend>{t.methodLegend}</legend>
        {#each Object.entries(t.methods) as [key, label] (key)}
          <label><input type="radio" bind:group={method} value={key} /> {label}</label>
        {/each}
        {#if method === '3sfca_age' && data?.summary.age_weighted_demand}
          {@const groups = data.summary.age_weighted_demand.groups}
          <p class="hint">
            {t.ageWeightHint(
              groups.older.first_age,
              formatWeight.format(groups.older.weight),
              formatWeight.format(groups.adults.weight),
              formatWeight.format(groups.children.weight),
            )}
          </p>
        {/if}
      </fieldset>

      <fieldset disabled={method === 'official' || scenarioMode}>
        <legend>{t.thresholdLegend}</legend>
        {#each THRESHOLDS as t (t)}
          <label><input type="radio" bind:group={threshold} value={t} /> {format.format(t)} m</label>
        {/each}
      </fieldset>

      <fieldset disabled={method === 'official' || scenarioMode}>
        <legend>{t.decayLegend}</legend>
        {#each Object.entries(t.decays) as [key, label] (key)}
          <label><input type="radio" bind:group={decay} value={key} /> {label}</label>
        {/each}
      </fieldset>

      <label class="check">
        <input type="checkbox" bind:checked={fadeByDensity} /> {t.fade}
      </label>

      {#if layer === 'lisa'}
        <LisaLegend counts={s.lisa_clusters[unit][indicator]} unitLabel={t.unitsPlural[unit]} />
      {:else if layer === 'extra'}
        <ExtraDistanceLegend />
      {:else if classes}
        <Legend {classes} />
      {/if}

      <dl class="key" hidden={scenarioMode}>
        <dt>{t.giniTitle}</dt>
        <dd>{t.bySectionAndZone(fixed(s.gini.sections[indicator], 2), fixed(s.gini.zones[indicator], 2))}</dd>
        <dt>{t.zeroAccessTitle}</dt>
        <dd>
          {t.peopleWithShare(
            format.format(s.zero_access_population[indicator]),
            formatPercent.format(s.zero_access_population[indicator] / s.population),
          )}
        </dd>
      </dl>

      <details>
        <summary>{t.moreDetails}</summary>
        <p>{t.detailsIntro}</p>
        <dl>
          <dt>{t.moranTitle}</dt>
          <dd>
            {t.bySectionAndZone(fixed(s.moran.sections[indicator]?.i, 3), fixed(s.moran.zones[indicator]?.i, 3))}
            <small>(p ≤ {fixed(Math.max(s.moran.sections[indicator]?.p_value, s.moran.zones[indicator]?.p_value), 3)})</small>
            <br />
            <small>
              {t.moranRobustness(
                fixed(s.moran.sections[indicator]?.log.i, 3),
                fixed(s.moran.zones[indicator]?.log.i, 3),
                formatPercent.format(s.moran.sections[indicator]?.max_influence),
                formatPercent.format(s.moran.zones[indicator]?.max_influence),
              )}
            </small>
          </dd>
          <dt>{t.validationTitle}</dt>
          <dd>
            {t.validationIntro}
            {fixed(s.validation.indicators[indicatorKey('3sfca', decay, threshold)]?.demand.spearman, 2)}
            {t.validationModels['3sfca']} ·
            {#if s.validation.indicators[indicatorKey('3sfca_age', decay, threshold)]}
              {fixed(s.validation.indicators[indicatorKey('3sfca_age', decay, threshold)].demand.spearman, 2)}
              {t.validationModels['3sfca_age']} ·
            {/if}
            {fixed(s.validation.indicators[indicatorKey('2sfca', decay, threshold)]?.demand.spearman, 2)}
            {t.validationModels['2sfca']} ·
            {fixed(s.validation.nearest.spearman, 2)} {t.validationModels.nearest}
            <small>{t.validationCentres(s.validation.centres)}</small>
          </dd>
          {#if s.income}
            {@const income = s.income.measures[s.income.main]}
            {@const robust = Object.entries(s.income.measures).find(([key]) => key !== s.income?.main)?.[1]}
            {@const byIncome = income.indicators[indicator]}
            <dt>{t.incomeTitle}</dt>
            <dd>
              {t.incomeIntro}
              <small>{t.incomeSource(s.income.year)}</small>:
              <IncomeChart means={byIncome.quantile_means} incomes={income.quantile_income} yLabel={t.chart.yLabel} />
              {t.concentration(formatSigned.format(byIncome.concentration))}
              {#if byIncome.concentration_ci && s.income.bootstrap}
                <small>
                  {t.concentrationInterval(
                    formatPercent.format(s.income.bootstrap.level),
                    formatSigned.format(byIncome.concentration_ci[0]),
                    formatSigned.format(byIncome.concentration_ci[1]),
                    byIncome.concentration_ci[0] > 0 || byIncome.concentration_ci[1] < 0,
                  )}
                </small>
              {/if}
              <small>
                {t.concentrationNote(robust ? formatSigned.format(robust.indicators[indicator].concentration) : undefined)}
                {t.incomeDistances(
                  income.distances.nearest_centre_m.quantile_means.map((d) => format.format(Math.round(d))).join(' · '),
                )}
                {#if s.income.bootstrap}
                  {t.bootstrapNote(format.format(s.income.bootstrap.blocks))}
                {/if}
              </small>
            </dd>
          {/if}
          {#if s.age_groups}
            <dt>{t.ageTitle}</dt>
            <dd>
              <AgeTable ages={s.age_groups} {indicator} />
              <small>{t.ageNote}</small>
            </dd>
          {/if}
          <dt>{t.dataTitle}</dt>
          <dd>
            {t.dataLine(
              format.format(s.sections),
              format.format(s.zones),
              format.format(s.facilities),
              format.format(s.total_capacity),
              s.population_date,
            )}
          </dd>
        </dl>
        <p class="note">{t.note}</p>
      </details>
    {/if}
  </aside>

  <div class="map-area" bind:clientWidth={mapWidth} bind:clientHeight={mapHeight}>
    <MapView
      center={[-3.7038, 40.4168]}
      zoom={10.5}
      zones={shown}
      centres={data?.centres}
      {proposals}
      indicator={mapIndicator}
      {classes}
      {layer}
      {fadeByDensity}
      {focus}
      {padding}
    />
    {#if storyOpen && data && steps}
      <StoryCard {steps} {data} {indicator} bind:index={storyIndex} onclose={closeStory} />
    {/if}
  </div>
</main>

<style>
  main {
    display: grid;
    grid-template-columns: 20rem 1fr;
    height: 100%;
  }

  aside {
    overflow-y: auto;
    padding: 1rem;
    border-right: 1px solid rgb(127 127 127 / 0.25);
    font-size: 0.9rem;
  }

  .map-area {
    position: relative;
    min-height: 0;
  }

  .title {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.5rem;
  }

  h1 {
    font-size: 1.15rem;
    margin: 0 0 0.35rem;
  }

  .lang {
    display: flex;
    flex: none;
    border: 1px solid rgb(127 127 127 / 0.4);
    border-radius: 6px;
    overflow: hidden;
  }

  .lang button {
    font: inherit;
    font-size: 0.75rem;
    padding: 0.15rem 0.45rem;
    border: none;
    background: transparent;
    color: inherit;
    cursor: pointer;
    opacity: 0.7;
  }

  .lang button[aria-pressed='true'] {
    background: #3a7ca5;
    color: #ffffff;
    opacity: 1;
  }

  .intro {
    margin: 0 0 0.75rem;
    opacity: 0.8;
  }

  .story-button {
    width: 100%;
    font: inherit;
    font-weight: 600;
    padding: 0.55rem 0.75rem;
    border-radius: 8px;
    border: none;
    background: #3a7ca5;
    color: #ffffff;
    cursor: pointer;
  }

  .story-button:disabled {
    opacity: 0.5;
    cursor: default;
  }

  .story-button small {
    font-weight: 400;
    opacity: 0.85;
  }

  fieldset {
    border: none;
    margin: 0.75rem 0;
    padding: 0;
  }

  fieldset legend {
    font-weight: 600;
    margin-bottom: 0.25rem;
  }

  fieldset label {
    display: block;
  }

  fieldset .range {
    margin-top: 0.4rem;
  }

  .range input {
    display: block;
    width: 100%;
  }

  .hint {
    margin: 0.3rem 0 0;
    font-size: 0.8rem;
    opacity: 0.75;
  }

  .check {
    display: block;
    margin: 0 0 0.75rem;
  }

  dl {
    margin: 1rem 0;
  }

  dt {
    font-weight: 600;
  }

  dd {
    margin: 0 0 0.5rem;
  }

  details {
    border-top: 1px solid rgb(127 127 127 / 0.25);
    padding-top: 0.5rem;
  }

  summary {
    cursor: pointer;
    font-weight: 600;
  }

  details > p {
    opacity: 0.8;
  }

  .note {
    font-size: 0.8rem;
  }

  .error {
    color: #c0392b;
  }

  @media (max-width: 700px) {
    main {
      grid-template-columns: 1fr;
      grid-template-rows: 70vh auto;
    }

    aside {
      border-right: none;
      border-top: 1px solid rgb(127 127 127 / 0.25);
      order: 2;
    }
  }
</style>
