import {fileURLToPath} from 'node:url';
import {westAssets} from './exhibits/west/build-assets.mjs';
import {defineConfig} from 'vite';

// The local dev server remains at /. GitHub Pages serves this repository at a subpath.
export default defineConfig({
  plugins: [westAssets()],
  build: {
    rollupOptions: {
      input: {
        main: fileURLToPath(new URL('./index.html', import.meta.url)),
        west: fileURLToPath(new URL('./exhibits/west/index.html', import.meta.url)),
      },
    },
  },
  define: {
    __WEST_BUILD_SHA__: JSON.stringify(/^[0-9a-f]{40}$/.test(process.env.GITHUB_SHA || '') ? process.env.GITHUB_SHA : ''),
  },
  base: process.env.GITHUB_PAGES === '1' ? '/yamanaka-historical-terrain/' : '/',
});
