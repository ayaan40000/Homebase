import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  base: '/Homebase/',
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        // React is stable across weekly publishes; the scored-data chunk
        // (dynamic import in lib/data.ts) is what changes. Splitting them
        // means repeat visitors re-download data, not the framework.
        manualChunks(id) {
          if (id.includes('node_modules')) return 'vendor'
        },
      },
    },
  },
})
