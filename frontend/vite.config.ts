import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => ({
  cacheDir: mode === 'test' ? 'node_modules/.vite-test' : undefined,
  plugins: [react()],
  server: { port: 5176, strictPort: true },
}));
