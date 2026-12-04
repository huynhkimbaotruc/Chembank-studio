import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Chế độ dev: frontend ở :5173, gọi API qua proxy tới backend :8765
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8765',
      '/images': 'http://127.0.0.1:8765',
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    chunkSizeWarningLimit: 1500,
  },
});
