import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
const rel = f => new URL(f, import.meta.url);
const digest = b => createHash('sha256').update(b).digest('hex');
const routes=['gate','tower'];
export function checkedAssets() {
  const manifest=JSON.parse(readFileSync(rel('./assets.json'),'utf8'));
  return Object.fromEntries(routes.map(name=>{
    const expect=manifest[name];
    const gz=readFileSync(rel('./'+name+'.glb.gz'));
    if(gz.byteLength!==expect.gzip_bytes||digest(gz)!==expect.gzip_sha256)throw Error(name+': gzip mismatch');
    const bin=gunzipSync(gz,{maxOutputLength:expect.bytes});
    if(bin.byteLength!==expect.bytes||digest(bin)!==expect.sha256)throw Error(name+': GLB mismatch');
    return [name,bin];
  }));
}
export function westAssets() {
  let assets;
  return {
    name:'yamanaka-west-fixed-assets',
    buildStart(){assets=checkedAssets();},
    generateBundle(){for(const [name,source] of Object.entries(assets))this.emitFile({type:'asset',fileName:'exhibits/west/'+name+'.glb',source});},
    configureServer(server){
      server.middlewares.use((req,res,next)=>{
        const m=/(?:^|\/)exhibits\/west\/(gate|tower)\.glb(?:\?|$)/.exec(req.url||'');
        if(!m)return next();
        assets??=checkedAssets();res.setHeader('Content-Type','model/gltf-binary');res.end(assets[m[1]]);
      });
    },
  };
}
