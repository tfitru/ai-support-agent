import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  devtools: false,
  // uncomment and remove the line above to run devtools
  // devtools: {
  //   // Remove this `apply` property to enable devtools for build as well
  //   apply: 'serve',
  // },
  server: {
    proxy: {
      '/chat': 'http://localhost:8001'
    }
  },
  plugins: [react()],
})
