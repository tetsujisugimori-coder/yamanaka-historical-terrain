import {test} from 'node:test';
import assert from 'node:assert/strict';
import {planHiddenControl,verifyHiddenDelivery,verifyHiddenScene} from '../scripts/stage3b-hidden-control-contract.mjs';
import {digest} from '../scripts/stage3b-delivery-evidence.mjs';

const base='http://localhost:4396/demo/', render='function draw(){a.render(s,c),f(),g()}';
function fixture(v={}){
 const entry=v.entry??'assets/a8-candidate.js', shared=v.shared??'assets/renamed-00.js';
 const manifest={'index.html':{isEntry:true,src:'index.html',file:entry,imports:v.single?[]:['shared']},
   'other.html':{isEntry:true,src:'other.html',file:'assets/not-requested.js'},
   shared:{file:shared}};
 const files=new Map([[entry,v.onShared?'const entry=1':render],[shared,v.onShared?render:'const loader=1'],['assets/not-requested.js',render]]);
 const html=`<script type="module" src="${entry}"></script>${v.single?'':`<link rel="modulepreload" href="${shared}">`}`;
 return {manifest,html,base,files,readBuilt:async file=>{if(!files.has(file))throw Error('Missing built asset');return Buffer.from(files.get(file));},target:'ic-lookout',entry,shared};
}
for(const [name,variant] of [['single', {single:true}],['multiple entrances with shared JS',{}],['renamed outputs',{entry:'production-123/very-new.js',shared:'chunks/unknown.js'}],['renderer moved into dependency',{onShared:true}]]){
 test(name,async()=>{const f=fixture(variant),p=await planHiddenControl(f);assert.equal(p.mutation.url,new URL(variant.onShared?f.shared:f.entry,base).href);assert.equal(p.entries.size,variant.single?1:2);assert.notEqual(p.mutation.originalSha256,p.mutation.mutatedSha256);});
}
for(const [name,modify,reason] of [
 ['missing entry source',f=>delete f.manifest['index.html'],/Missing Vite index entry/],
 ['wrong entry from another page',f=>f.html=f.html.replace(f.entry,'assets/not-requested.js'),/disagree/],
 ['duplicate HTML scripts',f=>f.html+=f.html,/disagree/],
 ['duplicate manifest URL',f=>f.manifest.shared.file=f.entry,/Duplicate build script URL/],
 ['missing dependency',f=>delete f.manifest.shared,/Missing or invalid build script/],
 ['missing build file',f=>f.files.delete(f.shared),/Missing built asset/],
 ['missing renderer call',f=>f.files.set(f.entry,'const a=1'),/found 0/],
 ['duplicate renderer call',f=>f.files.set(f.entry,render+render),/found 2/],
 ['ambiguous renderer across JS',f=>f.files.set(f.shared,render),/found 2/],
 ['unknown HTML preload',f=>f.html+=`<link rel="modulepreload" href="${f.entry}?x">`,/Unexpected script URL/],
 ['duplicate HTML preload',f=>f.html+=`<link rel="modulepreload" href="${f.shared}">`,/Unexpected or duplicate/],
]){
 test(name,async()=>{const f=fixture();modify(f);await assert.rejects(planHiddenControl(f),reason);});
}
async function evidenceFixture(){
 const plan=await planHiddenControl(fixture());
 const raw=new Map(), readEvidence=async file=>raw.get(file);
 const row=(url,bytes,status=200)=>{const sha256=digest(bytes);raw.set(sha256,bytes);return {url,status,sha256,rawFile:sha256,bytes:bytes.length};};
 const normal=[...plan.entries].map(([url,data])=>row(url,data.bytes));
 const observations=[...plan.entries].map(([url,data])=>row(url,url===plan.mutation.url?plan.changed:data.bytes));
 return {plan,normal,observations,readEvidence,row,fault:true};
}
test('decoded entity byte bijection (normal and fault)',async()=>{
 const e=await evidenceFixture();
 assert.equal((await verifyHiddenDelivery({...e,fault:false,observations:e.normal})).unchangedCount,2);
 assert.equal((await verifyHiddenDelivery(e)).unchangedCount,1);
});
for(const [name,modify,reason] of [
 ['shared JS altered',e=>e.observations[1]=e.row(e.observations[1].url,Buffer.from('shared bytes altered')),/Unexpected served JS bytes/],
 ['wrong JS changed instead of renderer',e=>e.observations.reverse().forEach((r,i)=>e.observations[i]=e.row(r.url,i===0?e.plan.changed:e.plan.entries.get(r.url).bytes)),/Unexpected served JS bytes/],
 ['renderer missing in observations',e=>e.observations.shift(),/missing from delivery/],
 ['shared JS missing in observations',e=>e.observations.pop(),/missing from delivery/],
 ['extra JS delivered',e=>e.observations.push(e.row('http://localhost:4396/extra.js',Buffer.from('extra'))),/Unexpected, duplicate or failed/],
 ['duplicate JS delivered',e=>e.observations.push(e.observations[0]),/Unexpected, duplicate or failed/],
 ['normal control already corrupted',e=>e.normal[0]=e.observations[0],/Normal\/fault byte relationship/],
 ['untampered renderer in fault',e=>e.observations[0]=e.normal[0],/Unexpected served JS bytes/],
 ['failed HTTP response',e=>e.observations[0].status=404,/Unexpected, duplicate or failed/],
]){
 test(name,async()=>{const e=await evidenceFixture();modify(e);await assert.rejects(verifyHiddenDelivery(e),reason);});
}
const target='ic-lookout';
function scene(hidden){
 return {modelMeshes:[{featureId:target,name:'target mesh',visible:!hidden,effectiveVisible:!hidden,positionCount:3},
    {featureId:'adjacent',visible:true,effectiveVisible:true}]};
}
test('only target visibility may change',()=>{
 verifyHiddenScene(scene(false),scene(true),target);
 assert.throws(()=>verifyHiddenScene(scene(false),scene(false),target),/not exclusively hidden/);
 const wrong=scene(true);wrong.modelMeshes[1].visible=false;
 assert.throws(()=>verifyHiddenScene(scene(false),wrong,target),/Non-target/);
 wrong.modelMeshes[0].positionCount=2;
 assert.throws(()=>verifyHiddenScene(scene(false),wrong,target),/Target geometry changed/);
 assert.throws(()=>verifyHiddenScene(scene(true),scene(true),target),/not exclusively hidden/);
});
