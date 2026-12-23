import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const here=dirname(fileURLToPath(import.meta.url));
const yRef='b1891f33553f4c38815b3adb31984a8432831481', yTree='ece27faf32f981d481882b81b6c861b54a19c515';
const cRef='0779dbe3e3658d9c6899c43957f01ef4f8a538f8', cTree='45d00cf2e1d1e4bc2455baa90b2775b672bd9092';
const dRef='c2f2ed8f5170d372208d739276eb0bca4d5c110a', dTree='a1a81970fda151a06a2748c540d9a1339b826bfb';
const [y,c,out,measure]=process.argv.slice(2).map(x=>resolve(x));
if(!y||!c||!out||out===here)throw Error('node prepare.mjs YAMANAKA_CHECKOUT CASTLE_CHECKOUT NEW_OFFLINE_DIR [analysis.json]');
const git=(repo,...args)=>execFileSync('git',['-C',repo,...args],{maxBuffer:32*1024*1024});
if(git(y,'rev-parse',yRef+'^{tree}').toString().trim()!==yTree||git(c,'rev-parse',cRef+'^{tree}').toString().trim()!==cTree||git(c,'rev-parse',dRef+'^{tree}').toString().trim()!==dTree)throw Error('固定tree不一致');
const raw=(r,ref,p)=>git(r,'show',ref+':'+p);
const cj=p=>JSON.parse(raw(c,cRef,p));
const hash=b=>createHash('sha256').update(b).digest('hex');
const assets={}, moduleRoot=join(out,'castle');
const put=async(p,b)=>{
  const path=join(out,p);await mkdir(dirname(path),{recursive:true});
  try{await writeFile(path,b,{flag:'wx'});}catch(e){
    if(e.code!=='EEXIST'||!(await readFile(path)).equals(b))throw e;
  }
};
const lock=async(p,b,ref,source=p)=>{
  await put(p,b); assets[p]={source,ref,sizeBytes:b.length,sha256:hash(b)};
};
for(const p of ['index.html','viewer.mjs','style.css','README.md'])await put(p,await readFile(join(here,p)));
const three=join(y,'node_modules/three');
if(JSON.parse(await readFile(join(three,'package.json'))).version!=='0.180.0')throw Error('固定Three.js 0.180.0が必要です。山中城で npm ci を事前実施してください。');
for(const p of ['LICENSE','build/three.module.js','build/three.core.js','examples/jsm/loaders/GLTFLoader.js','examples/jsm/controls/OrbitControls.js','examples/jsm/utils/BufferGeometryUtils.js','examples/jsm/utils/SkeletonUtils.js'])
 await lock('three/'+p,await readFile(join(three,p)),'three@0.180.0');
for(const p of [
 'assembly/stage4a/contract.mjs','assembly/stage4a/json-data.mjs','assembly/stage4a/workshop.mjs','assembly/stage4a/glb-scene.mjs',
 'assembly/stage4b-wave2/poses.mjs','assembly/stage4b-wave3/poses.mjs','assembly/stage4b-wave7/layout.mjs',
 'assembly/stage4b-wave7/poses.mjs','assembly/stage4b-wave5/poses.mjs','scripts/stage4b/wave5/derive.mjs'])
 await lock('castle/'+p,raw(c,cRef,p),cRef,p);
const mod=p=>import(pathToFileURL(join(moduleRoot,p)));
const {saveAssembly}=await mod('assembly/stage4a/contract.mjs');
const {modelPose:d2}=await mod('assembly/stage4b-wave3/poses.mjs');
const {modelPose:d4200}=await mod('assembly/stage4b-wave7/poses.mjs');
const {deriveModels}=await mod('scripts/stage4b/wave5/derive.mjs');
const {poseDocument:lockPose}=await mod('assembly/stage4b-wave5/poses.mjs');
const packs=Object.fromEntries(['D2','D4200','fence','lock','bay'].map(k=>[k,{poses:{}}]));
for(const [k,w] of [['D2',3],['D4200',7],['fence',4],['bay',6]])
 packs[k].catalog=cj(`assembly/stage4b-wave${w}/catalog.json`);
const d2SourcePaths=['assembly/stage4b-wave3/catalog.json','assembly/stage4b-wave3/design.json','assembly/stage4b-wave3/poses.mjs',
 'assembly/stage4b-wave2/design.json','assembly/stage4b-wave2/poses.mjs','assembly/stage4b/example.json',
 ...packs.D2.catalog.definitions.flatMap(d=>[d.glb,d.manifest])];
for(const p of d2SourcePaths)if(!raw(c,cRef,p).equals(raw(c,dRef,p)))throw Error('D2旧供給版とのバイト不一致: '+p);
const [v2design,d2design,left]=['assembly/stage4b-wave2/design.json','assembly/stage4b-wave3/design.json','assembly/stage4b/example.json'].map(cj);
for(const k of ['D2','D4200'])for(const p of ['closed','left','right','both']){
 const cat=packs[k].catalog;
 const raw=k==='D2'?d2(cat,d2design,{d1:v2design,left},p):d4200(cat,p);
 const doc=JSON.parse(await saveAssembly(cat,raw));
 if(doc.instances.length!==31||doc.connections.length!==14)throw Error(k+' instance/connection drift');
 packs[k].poses[p]=doc;
}
for(const [k,w] of [['fence',4],['bay',6]]) {
 const example=cj(`assembly/stage4b-wave${w}/example.json`);
 // Canonical fixed contract checks catalogue digest, anchors and layout.
 const {loadAssembly}=await mod('assembly/stage4a/contract.mjs');
 packs[k].poses.closed=await loadAssembly(packs[k].catalog,JSON.stringify(example));
}
const wave5layout=cj('assembly/stage4b-wave5/layout.json');
const lockOriginal=raw(c,cRef,'cad/stage3c/generated/assembly.glb');
const wave5Sums=raw(c,cRef,'docs/stage4b/wave5-SHA256SUMS').toString();
if(!wave5Sums.includes(hash(lockOriginal)+'  cad/stage3c/generated/assembly.glb'))throw Error('第5便の原GLBハッシュ不一致');
const derived=deriveModels(lockOriginal,cj('cad/stage3c/spec.json'),packs.fence.catalog,wave5layout.catalog_commit);
packs.lock.catalog=derived.catalog;
for(const key of ['unlocked','partial','locked','open']) {
 packs.lock.poses[key]=JSON.parse(await lockPose(derived.catalog,wave5layout,key));
 const model=derived.models.find(x=>x.key===key);
 // 派生GLBは固定の上流生成器が算出する。供給台帳の固定原本GLBとは別ハッシュ。
 if(hash(model.bytes)!==model.definition.glb_sha256)throw Error('第5便派生GLB不一致: '+key);
 for(const [path,bytes] of [[model.definition.glb,model.bytes],[model.definition.manifest,Buffer.from(JSON.stringify(model.manifest,null,2)+'\n')]])
   await lock('castle/'+path,bytes,cRef,'cad/stage3c/generated/assembly.glb; scripts/stage4b/wave5/derive.mjs');
}
for(const pack of Object.values(packs)){
 const used=new Set(Object.values(pack.poses).flatMap(p=>p.instances.map(i=>i.definition_id)));
 for(const d of pack.catalog.definitions.filter(x=>used.has(x.id))){
  if(assets['castle/'+d.glb])continue;
  const b=raw(c,cRef,d.glb);
  if(hash(b)!==d.glb_sha256)throw Error('上流GLBと供給カタログSHA不一致: '+d.id);
  await lock('castle/'+d.glb,b,cRef,d.glb);
  await lock('castle/'+d.manifest,raw(c,cRef,d.manifest),cRef,d.manifest);
 }
}
await lock('terrain/LICENSE',raw(y,yRef,'LICENSE'),yRef,'LICENSE');
for(const file of ['castle.glb','castle.json','phase3b.glb','phase3b.json','phase3c.json','phase3i.glb','phase3i-inner.glb'])
 await lock('terrain/'+file,raw(y,yRef,'public/data/'+file),yRef,'public/data/'+file);
if(measure){const b=await readFile(measure),m=JSON.parse(b);if(m.source?.yamanaka?.head!==yRef||m.source?.yamanaka?.tree!==yTree||m.source?.D4200?.head!==cRef||m.source?.D4200?.tree!==cTree)throw Error('計測版と固定資産不一致');await lock('analysis.json',b,'local-analysis');}
for(const [key,offset] of Object.entries({abutment:4.775,separated:5.025})){
 const fenceTrial={...packs.fence.poses.closed,instances:packs.fence.poses.closed.instances
  .filter(i=>i.definition_id==='PAL-U01')
  .map(i=>({...i,translation_m:[Math.sign(i.translation_m[0])*offset,.2,0]})),connections:[]};
 delete fenceTrial.catalog_sha256;
 packs.fence.poses[key]=JSON.parse(await saveAssembly(packs.fence.catalog,fenceTrial));
}
const config={schema:1,origin:[-191,548.66,35],castle:{commit:cRef,tree:cTree},d2:{commit:dRef,tree:dTree,byteMatchedFiles:d2SourcePaths.length},yamanaka:{commit:yRef,tree:yTree},packs,hasAnalysis:!!measure,assets};
await put('config.json',JSON.stringify(config)+'\n');
console.log(JSON.stringify({assets:Object.keys(assets).length,totalBytes:Object.values(assets).reduce((a,v)=>a+v.sizeBytes,0),out}));
