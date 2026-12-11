import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  // Fix: @react-three/drei imports packages (hls.js, @mediapipe/tasks-vision)
  // that have broken ESM exports. Exclude them from Vite's pre-bundling step.
  optimizeDeps: {
    exclude: ['@mediapipe/tasks-vision', 'hls.js'],
  },
  build: {
    sourcemap: process.env.VITE_SOURCEMAP === 'true',
    rollupOptions: {
      // Remove manualChunks - it conflicts with optimizeDeps.exclude
      external: [],
    },
  },
  define: {
    __APP_VERSION__: JSON.stringify('2.2.0'),
  },
})
