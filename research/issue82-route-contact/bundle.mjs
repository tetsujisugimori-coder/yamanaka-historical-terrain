import fs from 'node:fs';import {execFileSync} from 'node:child_process';import {join,resolve} from 'node:path';import {fileURLToPath} from 'node:url';
const [dir,tmp,esb]=process.argv.slice(2).map(x=>resolve(x));
const src=fileURLToPath(new URL('./',import.meta.url));const code=join(tmp,'tower-viewer-bundled.js');
execFileSync(esb,[join(src,'viewer.mjs'),'--bundle','--format=esm','--minify','--legal-comments=inline','--outfile='+code]);
const file=(name,mime)=>`data:${mime};base64,${fs.readFileSync(join(dir,name)).toString('base64')}`;
const model=file('tower-route-contact.glb','model/gltf-binary'),image=file('after-thumb.jpg','image/jpeg'),before=file('before-thumb.jpg','image/jpeg');
const html=fs.readFileSync(join(src,'index.html'),'utf8').replace(/<script type="importmap">[^<]+<\/script>/,'').replaceAll('src="./stair-side-after.png"',`src="${image}"`).replace('src="./stair-side-before.png"',`src="${before}"`).replace('<script type="module" src="./viewer.mjs"></script>',()=>`<script>globalThis.towerAssets=${JSON.stringify({model})};</script><script type="module">${fs.readFileSync(code,'utf8').replace(/<\/script/gi,'<\\/script')}</script>`);
fs.writeFileSync(join(dir,'Yamanaka-West-Tower-3D.html'),html);
