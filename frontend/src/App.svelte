<script lang="ts">
  import { indicatorKey, loadCityData, parseIndicator, type CityData, type Decay, type Layer, type Method, type Unit } from './lib/data'
  import IncomeChart from './lib/IncomeChart.svelte'
  import Legend from './lib/Legend.svelte'
  import LisaLegend from './lib/LisaLegend.svelte'
  import MapView from './lib/MapView.svelte'
  import { quantileClasses } from './lib/scale'

  // User-facing text stays in Spanish (D13)
  const CITY = 'madrid'
  const THRESHOLDS = [1000, 1500, 2000]
  const DECAY_LABELS: Record<Decay, string> = {
    gaussian: 'Gaussiano (pesa la cercanía)',
    binary: 'Binario (dentro o fuera)',
  }
  const METHOD_LABELS: Record<Method, string> = {
    '3sfca': 'Con competencia entre centros (3SFCA)',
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
  }

  let data: CityData | undefined = $state()
  let loadError = $state('')
  let method: Method = $state('3sfca')
  let decay: Decay = $state('gaussian')
  let threshold = $state(1500)
  let unit: Unit = $state('zones')
  let layer: Layer = $state('access')
  let fadeByDensity = $state(true)

  $effect(() => {
    loadCityData(CITY)
      .then((d) => {
        data = d
        ;({ method, decay, threshold } = parseIndicator(d.summary.default))
      })
      .catch((e: unknown) => {
        loadError = `No se han podido cargar los datos (${String(e)}). ¿Has ejecutado el pipeline?`
      })
  })

  let indicator = $derived(indicatorKey(method, decay, threshold))
  let shown = $derived(data ? (unit === 'zones' ? data.zones : data.sections) : undefined)
  let classes = $derived(
    shown ? quantileClasses(shown.features.map((f) => Number(f.properties[indicator as `access_${string}`]))) : undefined,
  )

  const format = new Intl.NumberFormat('es-ES')
  const formatPercent = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })
  const formatSigned = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 3, signDisplay: 'exceptZero' })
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

<main>
  <aside>
    <h1>Acceso a centros de salud · Madrid</h1>

    {#if loadError}
      <p class="error">{loadError}</p>
    {:else if !data}
      <p>Cargando…</p>
    {:else}
      {@const s = data.summary}
      <p class="intro">
        Índice de accesibilidad: médicos de los centros de salud (medicina de familia y pediatría) disponibles por cada 10 000 habitantes, teniendo en cuenta
        la distancia a pie y la población que compite por cada centro. Con el modelo con competencia, cada persona se reparte entre
        los centros que tiene cerca en lugar de contar entera en todos. Se calcula por sección censal; el valor de
        cada barrio es la media de sus secciones ponderada por población. El modelo «oficial» no usa la distancia: reparte los
        médicos de cada centro entre la población de las zonas básicas de salud que tiene asignadas.
      </p>

      <fieldset>
        <legend>Qué mostrar</legend>
        {#each Object.entries(LAYER_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={layer} value={key} /> {label}</label>
        {/each}
      </fieldset>

      <label class="check">
        <input type="checkbox" bind:checked={fadeByDensity} /> Atenuar las zonas poco pobladas
      </label>

      <fieldset>
        <legend>Unidad en el mapa</legend>
        {#each Object.entries(UNIT_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={unit} value={key} /> {label}</label>
        {/each}
      </fieldset>

      <fieldset>
        <legend>Modelo</legend>
        {#each Object.entries(METHOD_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={method} value={key} /> {label}</label>
        {/each}
      </fieldset>

      <fieldset disabled={method === 'official'}>
        <legend>Distancia máxima a pie</legend>
        {#each THRESHOLDS as t (t)}
          <label><input type="radio" bind:group={threshold} value={t} /> {format.format(t)} m</label>
        {/each}
      </fieldset>

      <fieldset disabled={method === 'official'}>
        <legend>Peso de la distancia</legend>
        {#each Object.entries(DECAY_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={decay} value={key} /> {label}</label>
        {/each}
      </fieldset>

      {#if layer === 'lisa'}
        <LisaLegend counts={s.lisa_clusters[unit][indicator]} unitLabel={UNIT_PLURAL[unit]} />
      {:else if classes}
        <Legend {classes} />
      {/if}

      <dl>
        <dt>Desigualdad (Gini ponderado)</dt>
        <dd>
          {s.gini.sections[indicator]?.toFixed(3)} por sección · {s.gini.zones[indicator]?.toFixed(3)} por barrio
        </dd>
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
          Correlación de rangos entre la demanda de cada modelo y la población asignada a cada centro, con esta distancia y este peso:
          {s.validation.indicators[indicatorKey('3sfca', decay, threshold)]?.demand.spearman.toFixed(2)} con competencia (3SFCA) ·
          {s.validation.indicators[indicatorKey('2sfca', decay, threshold)]?.demand.spearman.toFixed(2)} clásico (2SFCA) ·
          {s.validation.nearest.spearman.toFixed(2)} asignando cada sección a su centro más cercano
          <small>({s.validation.centres} centros con dato del SERMAS)</small>
        </dd>
        {#if s.income}
          {@const income = s.income.measures[s.income.main]}
          {@const robust = Object.entries(s.income.measures).find(([key]) => key !== s.income?.main)?.[1]}
          {@const byIncome = income.indicators[indicator]}
          {@const q = byIncome.quantile_means}
          <dt>Acceso según la renta de la sección</dt>
          <dd>
            Médicos por 10 000 hab. en cada quinto de la población, ordenada de menor a mayor renta
            <small>(mediana por unidad de consumo, INE {s.income.year})</small>:
            <IncomeChart means={q} incomes={income.quantile_income} yLabel="Médicos / 10 000 hab." />
            El 20 % con menos renta tiene {formatPercent.format(Math.abs(q[0] / q[q.length - 1] - 1))}
            {q[0] >= q[q.length - 1] ? 'más' : 'menos'} acceso que el 20 % con más renta.
            Índice de concentración: {formatSigned.format(byIncome.concentration)}
            <small>
              (negativo: el acceso se concentra en la población con menos renta; positivo, en la de más{robust
                ? `; con la renta neta media por persona, ${formatSigned.format(robust.indicators[indicator].concentration)}`
                : ''}).
            </small>
            <br />
            <small>
              Distancia media al centro más cercano, del quinto con menos renta al de más:
              {income.distances.nearest_centre_m.quantile_means.map((d) => format.format(Math.round(d))).join(' · ')} m.
              Sin contraste de significación (pregunta abierta 11).
            </small>
          </dd>
        {/if}
        {#if s.age_groups}
          {@const ages = s.age_groups}
          <dt>Acceso por edad</dt>
          <dd>
            <table class="ages">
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
            <small>Acceso: médicos por habitante del grupo frente a la media de toda la población, con el modelo, la distancia y el peso elegidos. Sin centro: parte del grupo sin ningún centro a su alcance. Distancia: media a pie al centro más cercano. Por sección censal.</small>
          </dd>
        {/if}
        <dt>Población sin centro a su alcance</dt>
        <dd>
          {format.format(s.zero_access_population[indicator])}
          ({formatPercent.format(s.zero_access_population[indicator] / s.population)})
        </dd>
        <dt>Datos</dt>
        <dd>
          {format.format(s.sections)} secciones en {s.zones} barrios · {s.facilities} centros con {format.format(s.total_capacity)} médicos · padrón a {s.population_date}
        </dd>
      </dl>

      <p class="note">
        Prototipo. Distancias a pie desde el centroide de cada sección censal por la red peatonal de
        OpenStreetMap. Médicos según la plantilla orgánica del SERMAS (plazas dotadas). No incluye centros de municipios limítrofes.
      </p>
    {/if}
  </aside>

  <MapView
    center={[-3.7038, 40.4168]}
    zoom={10.5}
    zones={shown}
    centres={data?.centres}
    {indicator}
    {classes}
    {layer}
    {fadeByDensity}
  />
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

  h1 {
    font-size: 1.15rem;
    margin: 0 0 0.5rem;
  }

  .intro,
  .note {
    opacity: 0.8;
  }

  .note {
    font-size: 0.8rem;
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

  dl {
    margin: 1rem 0;
  }

  dt {
    font-weight: 600;
  }

  dd {
    margin: 0 0 0.5rem;
  }

  .check {
    display: block;
    margin: -0.25rem 0 0.75rem;
  }

  .ages {
    border-collapse: collapse;
    font-size: 0.8rem;
    margin: 0.25rem 0;
  }

  .ages th,
  .ages td {
    padding: 0.1rem 0.3rem;
    text-align: right;
    vertical-align: bottom;
  }

  .ages thead th {
    font-weight: 400;
    opacity: 0.75;
  }

  .ages tbody th {
    text-align: left;
    font-weight: 400;
  }

  .ages .total {
    border-top: 1px solid rgb(127 127 127 / 0.35);
  }

  .error {
    color: #c0392b;
  }

  @media (max-width: 700px) {
    main {
      grid-template-columns: 1fr;
      grid-template-rows: auto 60vh;
    }

    aside {
      border-right: none;
      border-bottom: 1px solid rgb(127 127 127 / 0.25);
    }
  }
</style>
