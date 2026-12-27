import { defineConfig } from 'vite';
export default defineConfig({ server: { watch: { ignored: ['**/assets-src/**', '**/tools/**/*.py', '**/tools/**/out/**'] } }, build: { target: 'es2022', chunkSizeWarningLimit: 6000 } });
