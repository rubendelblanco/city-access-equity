<script lang="ts">
  import { indicatorKey, loadCityData, parseIndicator, type CityData, type Decay } from './lib/data'
  import Legend from './lib/Legend.svelte'
  import MapView from './lib/MapView.svelte'
  import { quantileClasses } from './lib/scale'

  // User-facing text stays in Spanish (D13)
  const CITY = 'madrid'
  const THRESHOLDS = [1000, 1500, 2000]
  const DECAY_LABELS: Record<Decay, string> = {
    gaussian: 'Gaussiano (pesa la cercanía)',
    binary: 'Binario (dentro o fuera)',
  }

  let data: CityData | undefined = $state()
  let loadError = $state('')
  let decay: Decay = $state('gaussian')
  let threshold = $state(1500)

  $effect(() => {
    loadCityData(CITY)
      .then((d) => {
        data = d
        ;({ decay, threshold } = parseIndicator(d.summary.default))
      })
      .catch((e: unknown) => {
        loadError = `No se han podido cargar los datos (${String(e)}). ¿Has ejecutado el pipeline?`
      })
  })

  let indicator = $derived(indicatorKey(decay, threshold))
  let classes = $derived(
    data ? quantileClasses(data.zones.features.map((f) => Number(f.properties[indicator as `access_${string}`]))) : undefined,
  )

  const format = new Intl.NumberFormat('es-ES')
  const formatPercent = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })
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
        Índice de accesibilidad 2SFCA por barrio: centros de salud disponibles por cada 10 000 habitantes,
        teniendo en cuenta la distancia a pie y la población que compite por cada centro.
      </p>

      <fieldset>
        <legend>Distancia máxima a pie</legend>
        {#each THRESHOLDS as t (t)}
          <label><input type="radio" bind:group={threshold} value={t} /> {format.format(t)} m</label>
        {/each}
      </fieldset>

      <fieldset>
        <legend>Peso de la distancia</legend>
        {#each Object.entries(DECAY_LABELS) as [key, label] (key)}
          <label><input type="radio" bind:group={decay} value={key} /> {label}</label>
        {/each}
      </fieldset>

      {#if classes}
        <Legend {classes} />
      {/if}

      <dl>
        <dt>Desigualdad (Gini ponderado)</dt>
        <dd>{s.gini[indicator]?.toFixed(3)}</dd>
        <dt>Población sin centro a su alcance</dt>
        <dd>
          {format.format(s.zero_access_population[indicator])}
          ({formatPercent.format(s.zero_access_population[indicator] / s.population)})
        </dd>
        <dt>Datos</dt>
        <dd>
          {s.zones} barrios · {s.facilities} centros · padrón a {s.population_date}
        </dd>
      </dl>

      <p class="note">
        Prototipo. Distancias desde el centroide de cada barrio por la red peatonal de OpenStreetMap. No incluye
        centros de municipios limítrofes.
      </p>
    {/if}
  </aside>

  <MapView
    center={[-3.7038, 40.4168]}
    zoom={10.5}
    zones={data?.zones}
    centres={data?.centres}
    {indicator}
    {classes}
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
