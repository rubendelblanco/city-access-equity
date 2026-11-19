<script lang="ts">
  import MapView from './lib/MapView.svelte'

  // User-facing text stays in Spanish (D13)
  let apiStatus = $state('comprobando…')

  $effect(() => {
    fetch('/api/health')
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((d: { status: string }) => (apiStatus = d.status))
      .catch(() => (apiStatus = 'sin conexión'))
  })
</script>

<main>
  <header>
    <h1>Recursos ciudad · Madrid</h1>
    <span class="api-status">API: {apiStatus}</span>
  </header>
  <MapView center={[-3.7038, 40.4168]} zoom={11} />
</main>

<style>
  main {
    display: grid;
    grid-template-rows: auto 1fr;
    height: 100%;
  }

  header {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.5rem 1rem;
  }

  h1 {
    font-size: 1.1rem;
    margin: 0;
  }

  .api-status {
    font-size: 0.85rem;
    opacity: 0.7;
  }
</style>
