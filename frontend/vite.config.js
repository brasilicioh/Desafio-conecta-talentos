import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Em dev, /api vai para o FastAPI local (uvicorn na porta 8000).
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
