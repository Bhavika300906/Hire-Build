import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { host: true, port: 3000, allowedHosts: ['.vusercontent.net', '.vercel.run', '.v0.app', '.v0.build'] },
})
