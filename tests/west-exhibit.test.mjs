import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {checkedAssets} from '../exhibits/west/build-assets.mjs';
const read=(p)=>readFileSync(new URL(p,import.meta.url),'utf8');
const manifest=JSON.parse(read('../exhibits/west/assets.json'));
function nodes(bin){
  assert.equal(bin.subarray(0,4).toString(),'glTF');
  assert.equal(bin.readUInt32LE(8),bin.length);
  return JSON.parse(bin.subarray(20,20+bin.readUInt32LE(12))).nodes.filter(n=>n.mesh!==undefined).map(n=>n.name||'');
}
test('West exhibit: fixed adopted geometry, distinct paths, no comparator meshes',()=>{
 const {gate,tower}=checkedAssets(), g=nodes(gate), t=nodes(tower);
 assert.equal(manifest.gate.meshes,59);
 assert.equal(g.length,manifest.gate.meshes);
 assert.equal(t.length,manifest.tower.meshes);
 assert.equal(new Set(g.filter(n=>/^B-stone-\d\d$/.test(n))).size,10);
 assert.equal(g.filter(n=>n.startsWith('C3_')).length,14);
 assert.equal(g.filter(n=>/小段風|C-raised|仮石|参考線|cut_comparison_display_only/.test(n)).length,0);
 assert.equal(g.filter(n=>/B1/.test(n)).length,1);
 assert.equal(t.filter(n=>n==='LowerEntryLanding').length,1);
 for(const asset of Object.values(manifest))for(const camera of Object.values(asset.views))assert.ok(camera.flat().every(Number.isFinite));
});
test('West exhibit: main navigation is additive, Vite registers the production route',()=>{
 assert.match(read('../index.html'),/id="west-reference-entry" href=".\/exhibits\/west\/index\.html"/);
 assert.match(read('../vite.config.js'),/exhibits\/west\/index\.html/);
 assert.match(read('../exhibits/west/index.html'),/data-scene="gate"[\s\S]*data-scene="tower"/);
 assert.match(read('../exhibits/west/viewer.js'),/軸受は未供給[\s\S]*外壁、内部梯子、床開口は未配置/);
});
