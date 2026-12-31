import {fileURLToPath} from 'node:url';
import {defineConfig} from 'vite';

// The local dev server remains at /. GitHub Pages serves this repository at a subpath.
export default defineConfig({
  build: {rollupOptions: {input: {
    index: fileURLToPath(new URL('./index.html', import.meta.url)),
    guide: fileURLToPath(new URL('./visit-guide.html', import.meta.url)),
  }}},
  base: process.env.GITHUB_PAGES === '1' ? '/yamanaka-historical-terrain/' : '/',
});
