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
  import Legend from './lib/Legend.svelte'
  import LisaLegend from './lib/LisaLegend.svelte'
  import MapView from './lib/MapView.svelte'
  import { quantileClasses } from './lib/scale'
  import { DEFAULT_INDICATOR, DEFAULT_NEW_CENTRES, focusZoneIds } from './lib/story'
  import StoryCard from './lib/StoryCard.svelte'
  import { STORIES } from './stories'

  // User-facing text stays in Spanish (D13)
  const CITY = 'madrid'
  const THRESHOLDS = [1000, 1500, 2000]
  const DECAY_LABELS: Record<Decay, string> = {
    gaussian: 'Gaussiano (pesa la cercanía)',
    binary: 'Binario (dentro o fuera)',
  }
  const METHOD_LABELS: Record<Method, string> = {
    '3sfca': 'Con competencia entre centros (3SFCA)',
    '3sfca_age': 'Con competencia y demanda por edad (los mayores cuentan más)',
    '2sfca': 'Clásico, sin competencia (2SFCA)',
    official: 'Según la zona básica asignada (oficial)',
  }
  const UNIT_LABELS: Record<Unit, string> = {
    zones: 'Barrio',
    sections: 'Sección censal',
  }
  const UNIT_PLURAL: Record<Unit, string> = { zones: 'barrios', sections: 'secciones' }
  const LAYER_LABELS: Record<Layer, string> = {
    access: 'Accesibilidad',
    lisa: 'Agrupaciones espaciales (LISA)',
    extra: 'Distancia de más al centro asignado',
    new: 'Centros nuevos propuestos',
  }
  const LOCATION_LABELS: Record<LocationModel, string> = {
    coverage: 'Que más gente tenga un centro cerca',
    distance: 'Que se camine menos en total',
    equity: 'Que el acceso quede lo más igualado posible',
  }
  // Remembers that this browser has already seen the story (a convenience only).
  const STORY_SEEN_KEY = `story-seen-${CITY}`
  const steps = STORIES[CITY]

  let data: CityData | undefined = $state()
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
        loadError = `No se han podido cargar los datos (${String(e)}). ¿Has ejecutado el pipeline?`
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
      .catch((e: unknown) => (scenariosError = `No se han podido cargar los escenarios (${String(e)}).`))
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

  const format = new Intl.NumberFormat('es-ES')
  const formatWeight = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 2 })
  const formatGini = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 3, maximumFractionDigits: 3 })
  const formatPercent = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })
  const formatSigned = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 3, signDisplay: 'exceptZero' })
</script>

<main>
  <aside>
    <h1>Acceso a centros de salud · Madrid</h1>

    {#if loadError}
      <p class="error">{loadError}</p>
    {:else if !data}
      <p>Cargando…</p>
    {:else}
      {@const s = data.summary}
      <p class="intro">Médicos de los centros de salud públicos a un paseo, por cada 10 000 habitantes.</p>

      {#if steps}
        <button class="story-button" onclick={openStory} disabled={storyOpen}>
          ▶ Entender el mapa <small>({steps.length} pasos)</small>
        </button>
      {/if}

      <fieldset>
        <legend>Qué mostrar</legend>
        {#each Object.entries(LAYER_LABELS) as [key, label] (key)}
          {#if key !== 'new' || s.optimization}
            <label><input type="radio" bind:group={layer} value={key} /> {label}</label>
          {/if}
        {/each}
      </fieldset>

      <fieldset>
        <legend>Unidad en el mapa</legend>
        {#each Object.entries(UNIT_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={unit} value={key} /> {label}</label>
        {/each}
      </fieldset>

      {#if scenarioMode && optimization && solution}
        {@const before = optimization.baseline}
        <fieldset>
          <legend>Dónde abrir centros nuevos</legend>
          {#each Object.entries(LOCATION_LABELS) as [key, label] (key)}
            <label><input type="radio" bind:group={locationModel} value={key} /> {label}</label>
          {/each}
          <label class="range">
            Centros nuevos: <strong>{newCentres}</strong>
            <input type="range" min="1" max={optimization.max_k} bind:value={newCentres} />
          </label>
          <p class="hint">
            Cada uno con {format.format(optimization.new_centre_capacity)} médicos, la plantilla típica. Los centros actuales
            no se tocan.
          </p>
          {#if locationModel === 'equity'}
            <p class="hint">
              Busca el menor Gini con heurísticas (búsqueda local y recocido simulado), así que no se garantiza que sea la mejor
              solución posible.
            </p>
          {/if}
        </fieldset>
        <dl class="key">
          <dt>Sin ningún centro a {format.format(optimization.threshold_m)} m</dt>
          <dd>
            {format.format(before.zero_access_population)} → <strong>{format.format(solution.zero_access_population)}</strong>
            personas
          </dd>
          <dt>Distancia media al centro más cercano</dt>
          <dd>{format.format(Math.round(before.mean_nearest_m))} → <strong>{format.format(Math.round(solution.mean_nearest_m))}</strong> m</dd>
          <dt>Desigualdad (Gini por sección)</dt>
          <dd>{formatGini.format(before.gini)} → <strong>{formatGini.format(solution.gini)}</strong></dd>
          <dt>Dónde</dt>
          <dd>{siteList(solution.sites.map((site) => site.zone))}</dd>
        </dl>
        {#if scenariosError}<p class="error">{scenariosError}</p>{/if}
      {/if}

      <fieldset disabled={scenarioMode}>
        <legend>Modelo</legend>
        {#each Object.entries(METHOD_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={method} value={key} /> {label}</label>
        {/each}
        {#if method === '3sfca_age' && data?.summary.age_weighted_demand}
          {@const groups = data.summary.age_weighted_demand.groups}
          <p class="hint">
            Cada persona cuenta según lo que va al médico su grupo de edad: un mayor de {groups.older.first_age} años,
            {formatWeight.format(groups.older.weight)} veces la media; un adulto, {formatWeight.format(groups.adults.weight)};
            un niño, {formatWeight.format(groups.children.weight)}. Los valores son médicos por 10 000 habitantes equivalentes.
          </p>
        {/if}
      </fieldset>

      <fieldset disabled={method === 'official' || scenarioMode}>
        <legend>Distancia máxima a pie</legend>
        {#each THRESHOLDS as t (t)}
          <label><input type="radio" bind:group={threshold} value={t} /> {format.format(t)} m</label>
        {/each}
      </fieldset>

      <fieldset disabled={method === 'official' || scenarioMode}>
        <legend>Peso de la distancia</legend>
        {#each Object.entries(DECAY_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={decay} value={key} /> {label}</label>
        {/each}
      </fieldset>

      <label class="check">
        <input type="checkbox" bind:checked={fadeByDensity} /> Atenuar las zonas poco pobladas
      </label>

      {#if layer === 'lisa'}
        <LisaLegend counts={s.lisa_clusters[unit][indicator]} unitLabel={UNIT_PLURAL[unit]} />
      {:else if layer === 'extra'}
        <ExtraDistanceLegend />
      {:else if classes}
        <Legend {classes} />
      {/if}

      <dl class="key" hidden={scenarioMode}>
        <dt>Desigualdad (Gini, de 0 a 1)</dt>
        <dd>{s.gini.sections[indicator]?.toFixed(2)} por sección · {s.gini.zones[indicator]?.toFixed(2)} por barrio</dd>
        <dt>Sin ningún centro a su alcance</dt>
        <dd>
          {format.format(s.zero_access_population[indicator])} personas
          ({formatPercent.format(s.zero_access_population[indicator] / s.population)})
        </dd>
      </dl>

      <details>
        <summary>Más detalles</summary>
        <p>
          El índice cuenta los médicos (medicina de familia y pediatría) de los centros a distancia de paseo y los
          reparte entre la población que compite por ellos. Con el modelo con competencia, cada persona se reparte
          entre los centros que tiene cerca en lugar de contar entera en todos. Se calcula por sección censal; el valor
          de cada barrio es la media de sus secciones ponderada por población. El modelo «oficial» no usa la distancia:
          reparte los médicos de cada centro entre la población de las zonas básicas de salud que tiene asignadas.
        </p>
        <dl>
          <dt>Autocorrelación espacial (I de Moran)</dt>
          <dd>
            {s.moran.sections[indicator]?.i.toFixed(3)} por sección · {s.moran.zones[indicator]?.i.toFixed(3)} por barrio
            <small>(p ≤ {Math.max(s.moran.sections[indicator]?.p_value, s.moran.zones[indicator]?.p_value).toFixed(3)})</small>
            <br />
            <small>
              Robustez, sobre log(1 + A): {s.moran.sections[indicator]?.log.i.toFixed(3)} por sección ·
              {s.moran.zones[indicator]?.log.i.toFixed(3)} por barrio. La zona más influyente aporta el
              {formatPercent.format(s.moran.sections[indicator]?.max_influence)} (sección) y el
              {formatPercent.format(s.moran.zones[indicator]?.max_influence)} (barrio) de la varianza.
            </small>
          </dd>
          <dt>Validación con la población asignada</dt>
          <dd>
            Correlación de rangos entre la demanda de cada modelo y la población asignada a cada centro, con esta
            distancia y este peso:
            {s.validation.indicators[indicatorKey('3sfca', decay, threshold)]?.demand.spearman.toFixed(2)} con competencia (3SFCA) ·
            {#if s.validation.indicators[indicatorKey('3sfca_age', decay, threshold)]}
              {s.validation.indicators[indicatorKey('3sfca_age', decay, threshold)].demand.spearman.toFixed(2)} con demanda por edad ·
            {/if}
            {s.validation.indicators[indicatorKey('2sfca', decay, threshold)]?.demand.spearman.toFixed(2)} clásico (2SFCA) ·
            {s.validation.nearest.spearman.toFixed(2)} asignando cada sección a su centro más cercano
            <small>({s.validation.centres} centros con dato del SERMAS)</small>
          </dd>
          {#if s.income}
            {@const income = s.income.measures[s.income.main]}
            {@const robust = Object.entries(s.income.measures).find(([key]) => key !== s.income?.main)?.[1]}
            {@const byIncome = income.indicators[indicator]}
            <dt>Acceso según la renta de la sección</dt>
            <dd>
              Médicos por 10 000 hab. en cada quinto de la población, de menor a mayor renta
              <small>(mediana por unidad de consumo, INE {s.income.year})</small>:
              <IncomeChart means={byIncome.quantile_means} incomes={income.quantile_income} yLabel="Médicos / 10 000 hab." />
              Índice de concentración: {formatSigned.format(byIncome.concentration)}
              {#if byIncome.concentration_ci && s.income.bootstrap}
                <small>
                  (intervalo al {formatPercent.format(s.income.bootstrap.level)}: de
                  {formatSigned.format(byIncome.concentration_ci[0])} a {formatSigned.format(byIncome.concentration_ci[1])};
                  {byIncome.concentration_ci[0] > 0 || byIncome.concentration_ci[1] < 0
                    ? 'la relación no es casualidad'
                    : 'no se puede descartar que sea casualidad'})
                </small>
              {/if}
              <small>
                (negativo: el acceso se concentra en la población con menos renta{robust
                  ? `; con la renta neta media por persona, ${formatSigned.format(robust.indicators[indicator].concentration)}`
                  : ''}). Distancia media al centro más cercano, del quinto con menos renta al de más:
                {income.distances.nearest_centre_m.quantile_means.map((d) => format.format(Math.round(d))).join(' · ')} m.
                {#if s.income.bootstrap}
                  Intervalo por bootstrap, remuestreando {s.income.bootstrap.blocks} {UNIT_PLURAL.zones} enteros.
                {/if}
              </small>
            </dd>
          {/if}
          {#if s.age_groups}
            <dt>Acceso por edad</dt>
            <dd>
              <AgeTable ages={s.age_groups} {indicator} />
              <small>
                Acceso: médicos por habitante del grupo frente a la media de toda la población. Sin centro: parte del
                grupo sin ningún centro a su alcance. Distancia: media a pie al centro más cercano.
              </small>
            </dd>
          {/if}
          <dt>Datos</dt>
          <dd>
            {format.format(s.sections)} secciones en {s.zones} barrios · {s.facilities} centros con
            {format.format(s.total_capacity)} médicos · padrón a {s.population_date}
          </dd>
        </dl>
        <p class="note">
          Prototipo. Distancias a pie desde cada sección censal por la red peatonal de OpenStreetMap. Médicos según la
          plantilla orgánica del SERMAS (plazas dotadas). Incluye los centros de salud de los municipios vecinos y a su población (círculos huecos en el mapa).
        </p>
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

  h1 {
    font-size: 1.15rem;
    margin: 0 0 0.35rem;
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
