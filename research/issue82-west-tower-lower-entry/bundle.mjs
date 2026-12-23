import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join,resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const d=dirname(fileURLToPath(import.meta.url));
const [dir, esb, vendor]=process.argv.slice(2).map(x=>resolve(x));
const cx=join(dir,'viewer-bundle.js');
execFileSync(esb,[join(d,'viewer.mjs'),'--bundle','--format=esm','--legal-comments=inline','--minify','--outfile='+cx,
 '--alias:three='+join(vendor,'build/three.module.js'),'--alias:three/addons='+join(vendor,'addons')]);
const asset=(n,m)=>'data:'+m+';base64,'+fs.readFileSync(join(dir,n)).toString('base64');
const models=Object.fromEntries(['A','B'].map(k=>[k,asset('tower-mode-'+k+'.glb','model/gltf-binary')]));
const s=fs.readFileSync(join(d,'index.html'),'utf8').replace('IMG_A',asset('compare-A.jpg','image/jpeg')).replace('IMG_B',asset('compare-B.jpg','image/jpeg')).replace('IMG_SECTION',asset('section.svg','image/svg+xml')).replace('<script type="module" src="./viewer.mjs"></script>',()=>'<script>globalThis.lowerAssets='+JSON.stringify(models)+'</script><script type="module">'+fs.readFileSync(cx,'utf8').replace(/<\/script/gi,'<\\/script')+'</script>');
fs.writeFileSync(join(dir,'Yamanaka-West-Tower-Lower-Entrance.html'),s);
