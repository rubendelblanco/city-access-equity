import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [svelte()],
  // MapLibre loads its worker from a URL relative to its own module. If Vite
  // pre-bundles it into .vite/deps that URL no longer exists and the map stays blank.
  optimizeDeps: {
    exclude: ['maplibre-gl'],
  },
  server: {
    // In development, /api is proxied to the FastAPI server (uvicorn on :8000)
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
