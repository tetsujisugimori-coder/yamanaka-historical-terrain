import {test} from 'node:test';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {readFileSync,readdirSync,mkdtempSync,rmSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {architecture,parts} from '../viewer/architecture.mjs';
import {project,generate} from './draw.mjs';

test('independent physical SVG scale: 11m floor width is exactly 110mm',()=>{
 const svg=readFileSync(new URL('./sheets/r8-hall-floor.svg',import.meta.url),'utf8');
 const shape=svg.match(/<polygon points="([^"]+)" data-part="deck-0"/);
 const x=shape[1].split(' ').map(s=>Number(s.split(',')[0]));
 assert.equal(Math.max(...x)-Math.min(...x),110);
 assert.match(svg,/width="297mm" height="210mm" viewBox="0 0 297 210"/);
});
test('centre sections cut the ridge/roof geometry rather than drawing a full facade',()=>{
 const hall=architecture.find(x=>x.id==='r8-hall');
 const ns=project(hall,'ns').out;
 const roof=ns.filter(x=>x.q.id==='roof-1')[0];
 assert.deepEqual(roof.points,[[0,4.42],[4.77,3.24]]);
 assert.equal(ns.some(x=>x.q.id==='post-0'),false);
 assert.equal(ns.some(x=>x.q.id==='post-2'),true);
 const ew=project(hall,'ew').out;
 assert.equal(ew.some(x=>x.q.id.startsWith('post-')),false);
});
test('reported floor/eaves/ridge are not conflated with wall or foundation bounds',()=>{
 const registry=JSON.parse(readFileSync(new URL('./sheets/drawings.json',import.meta.url),'utf8')).registry;
 const store=registry.find(x=>x.id==='r8-store').model;
 assert.equal(store.baseHeight,.28);
 assert.equal(store.floorTop,.59);
 assert.equal(store.eaves,2.88);
 assert.equal(store.ridge,3.85);
 assert.equal(store.bbox.height,3.85);
});
test('CSV component counts align with the actually generated model, and roof volume is UNKNOWN',()=>{
 const table=readFileSync(new URL('./sheets/components.csv',import.meta.url),'utf8');
 for(const b of architecture){
   assert.equal(table.split(/\r?\n/).filter(x=>x.startsWith('"'+b.id+'",')).length,parts(b).length);
   assert.match(table,new RegExp('"'+b.id+'","roof-1",[^`\n]*"UNKNOWN"'));
 }
});
test('invalid identity, duplicate ID, inverted floors and nonfinite input rejected before writing',()=>{
 const root=mkdtempSync(join(tmpdir(),'r8-fault-'));
 const b=architecture[0];
 try{
  for(const [n,input] of [{parent:'y7-does-not-exist'},{width:0},{eaves:0},{ridge:NaN},{floorTop:-2}].entries()){
   const dest=join(root,'broken-'+n);
   assert.throws(()=>generate([{...b,...input}],dest));
   assert.equal(existsSync(dest),false);
  }
  assert.throws(()=>generate([b,b],join(root,'duplicate')));
 }finally{rmSync(root,{recursive:true,force:true});}
});
test('all document names and bytes regenerate exactly in a fresh destination',()=>{
 const root=mkdtempSync(join(tmpdir(),'r8-sheets-')), orig=fileURLToPath(new URL('./sheets/',import.meta.url));
 try{
  generate(architecture,root);assert.deepEqual(readdirSync(root),readdirSync(orig));
  for(const n of readdirSync(root))assert.deepEqual(readFileSync(join(root,n)),readFileSync(join(orig,n)),n);
 }finally{rmSync(root,{recursive:true,force:true});}
});
