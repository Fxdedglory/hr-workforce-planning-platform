import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const configuredBase = process.env.VITE_BASE_PATH || '/HR/';
const base = configuredBase.endsWith('/') ? configuredBase : `${configuredBase}/`;

export default defineConfig({
  base,
  plugins: [react()],
  preview: {
    host: '127.0.0.1',
    port: 4173,
  },
});
