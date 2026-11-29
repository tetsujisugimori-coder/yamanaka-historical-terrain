// Run only against the separately obtained, fixed Castle checkout.
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {basename,dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {assemblyToLocal,assetOrigin,castle,castleTree,yamanaka,manifestLock} from './geometry.mjs';
const here=dirname(fileURLToPath(import.meta.url));
const repo=resolve(here,'../..');
if(process.argv.length!==3) throw Error('usage: node research/west-gate-d2-offline/prepare.mjs /path/to/fixed/castle-3d-parts');
const upstream=resolve(process.argv[2]);
const ensure=(ok,msg)=>{if(!ok)throw Error(msg);};
const git=(root,...args)=>execFileSync('git',['-C',root,...args],{maxBuffer:32*1024*1024});
const hash=b=>createHash('sha256').update(b).digest('hex');
ensure(git(upstream,'rev-parse','HEAD').toString().trim()===castle,'castle HEAD does not match');
ensure(git(upstream,'rev-parse','HEAD^{tree}').toString().trim()===castleTree,'castle tree does not match');
const sameAsGit=async(root,ref,p)=>{
  const bytes=await readFile(resolve(root,p));
  ensure(hash(bytes)===hash(git(root,'show',ref+':'+p)),'fixed source bytes mismatch: '+p);
  return bytes;
};
const dir='assembly/stage4b-wave3/', wave2='assembly/stage4b-wave2/', wave1='assembly/stage4b/';
const sums=new Map(), sources=[], verified=new Map();
for(const ledger of ['SHA256SUMS','wave2-SHA256SUMS','wave3-SHA256SUMS']){
  const pathname='docs/stage4b/'+ledger;
  const bytes=await sameAsGit(upstream,castle,pathname);
  sources.push({role:'upstream-sha256-ledger',path:pathname,sha256:hash(bytes),sizeBytes:bytes.length});
  for(const line of bytes.toString().trim().split('\n')){
    const m=/^([0-9a-f]{64})  (\S+)$/.exec(line);
    ensure(m,'invalid hash ledger line: '+line);
    ensure(!sums.has(m[2])||sums.get(m[2])===m[1],'conflicting SHA-256 ledger: '+m[2]);
    sums.set(m[2],m[1]);
  }
}
for(const [pathname,expected] of sums){
  // Validate every CAD/STEP/GLB/Blend/manifest, and both inherited pose recipes.
  const bytes=await sameAsGit(upstream,castle,pathname);
  ensure(hash(bytes)===expected,'ledger digest mismatch: '+pathname);
  verified.set(pathname,bytes);
  sources.push({role:'upstream-fixed-source',path:pathname,sha256:expected,sizeBytes:bytes.length});
}
for(const pathname of ['assembly/stage4a/contract.mjs','assembly/stage4a/json-data.mjs','docs/stage4b/west-gate-wave3.md','docs/stage4b/west-gate-wave2.md','docs/stage4b/west-gate-left.md']){
  const bytes=await sameAsGit(upstream,castle,pathname);
  sources.push({role:'upstream-verified-git',path:pathname,sha256:hash(bytes),sizeBytes:bytes.length});
}
const parse=p=>JSON.parse(verified.get(p));
const catalog=parse(dir+'catalog.json'), design=parse(dir+'design.json'), example=parse(dir+'example.json');
const predecessors={d1:parse(wave2+'design.json'),left:parse(wave1+'example.json')};
const official=await import(pathToFileURL(resolve(upstream,dir+'poses.mjs')).href);
const {validateAssembly}=await import(pathToFileURL(resolve(upstream,'assembly/stage4a/contract.mjs')).href);
await validateAssembly(catalog,example);
const variants={};
for(const key of ['closed','left','right','both']){
  const a=JSON.parse(await official.poseDocument(catalog,design,predecessors,key));
  const v=await validateAssembly(catalog,a);
  ensure(v.instances===31&&v.connections===14,'assembly contract rejected '+key);
  variants[key]=a;
}
ensure(JSON.stringify(example.instances)===JSON.stringify(variants.closed.instances),'closed example instance mismatch');
ensure(JSON.stringify(example.connections)===JSON.stringify(variants.closed.connections),'closed example topology mismatch');
const assets=catalog.definitions.map(d=>{
  const bytes=verified.get(d.glb);
  ensure(bytes,'GLB not covered by upstream stage 4-B SHA-256 ledgers: '+d.glb);
  return {id:d.id,revision:d.revision,file:basename(d.glb),path:d.glb,sha256:hash(bytes),sizeBytes:bytes.length};
});
ensure(assets.length===8&&new Set(assets.map(a=>a.file)).size===8,'unexpected inventory');
const terrain=[];
for(const file of ['phase3b.glb','phase3i.glb','phase3i-inner.glb','phase3b.json','phase3c.json','phase3i.json']){
  const path='public/data/'+file,bytes=await sameAsGit(repo,yamanaka,path);
  terrain.push({file,path,sha256:hash(bytes),sizeBytes:bytes.length});
}
const result={schema:1,assembly:'YAM-WEST-GATE-SUPPORT-D2',castle,castleTree,yamanaka,assetOrigin,anchor:assemblyToLocal([0,.2,0]),variants,assets,terrain,sources};
const body=Buffer.from(JSON.stringify(result,null,2)+'\n');
ensure(body.length===manifestLock.sizeBytes&&hash(body)===manifestLock.sha256,'generated manifest differs from reviewed lock');
const target=join(here,'.local-assets');
await mkdir(target,{recursive:true});
async function stage(file,bytes){
  const path=join(target,file);
  try {await writeFile(path,bytes,{flag:'wx'});}
  catch(error){
    if(error.code!=='EEXIST')throw error;
    ensure((await readFile(path)).equals(bytes),'existing local file differs; use a fresh checkout: '+file);
  }
}
for(const d of assets)await stage(d.file,verified.get(d.path));
await stage('assembly.json',body);
console.log(JSON.stringify({assembly:result.assembly,castle,castleTree,yamanaka,verifiedCastleFiles:sources.length,terrain,assets}));
