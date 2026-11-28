import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In dev (npm run dev) /api calls go to the backend on port 3000.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:3000' } },
})
