import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { loadReplay } from './replay-loader.mjs';

export default defineConfig({
  plugins: [react()],
  define: { __HK_REPLAY__: JSON.stringify(loadReplay()) },
  build: {
    target: 'es2022',
    sourcemap: true,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.ts'],
    css: true,
    restoreMocks: true,
  },
});
