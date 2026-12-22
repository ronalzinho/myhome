import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // 개발 중에는 /api 요청을 FastAPI 서버로 넘겨요.
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
