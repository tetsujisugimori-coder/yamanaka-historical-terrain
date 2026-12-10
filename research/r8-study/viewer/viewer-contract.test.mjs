import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {architecture,parts,bounds,publicSpace,placementEvidence} from './architecture.mjs';
import {checkedLedger,facilityForView} from './facility.mjs';

const packaged=new URL('./facilities-r7.json',import.meta.url);
const ledger=JSON.parse(readFileSync(existsSync(packaged)?packaged:new URL('../../r7-study/viewer/facilities-r7.json',import.meta.url)));
const facilities=checkedLedger(ledger).facilities;
// Test expectations are fixed constants; do not derive them from the reported geometry.
const expectedRidge={ 'r8-hall':4.42,'r8-cook':3.26,'r8-store':3.85,'r8-work':3.17,'r8-lookout':4.03 };
test('all five editable models render with no gap between declared floor top and top of floor components',()=>{
 for(const b of architecture){
  for(const detail of [true,false]){
   const p=parts(b,detail), geom=bounds(p), floors=p.filter(v=>v.id==='deck'||v.id.startsWith('deck-'));
   assert.equal(geom.min[1],0);assert.equal(geom.max[1],expectedRidge[b.id]);
   assert.ok(floors.length>0);assert.ok(floors.every(v=>Math.abs(v.max[1]-b.floorTop)<1e-12));
   assert.ok(geom.width>b.width);assert.ok(geom.depth>b.depth);
  }
 }
});
test('typical station and comparison deep links map to the right retained facility IDs',()=>{
 for(const [view,expected] of Object.entries({whole:'',west:'y7-west','r6-honmaru':'y7-honmaru','r6-ninomaru':'y7-ninomaru','r6-ninomaru-low':'y7-ninomaru','grade-study':'y7-tower','stair-study':'y7-b1','bridge-study':'y7-bridge'})){
  assert.equal(facilityForView(view,facilities,'y7-honmaru'),expected);
 }
 assert.equal(facilityForView('stair-study',facilities,'y7-drain'),'y7-drain');
 assert.equal(facilityForView('not-a-known-view',facilities,''),'');
});
test('geometry-defined heights for fence (1.55m), gate (2.16m) and path graphic (0.205m)',()=>{
 for(const [type,span,h] of [['fence',18,1.55],['wall',19,2.16],['route',19,.205]]){
  const v=bounds(publicSpace('mock',type,span).parts);
  assert.ok(Math.abs(v.height-h)<1e-12,type);
 }
});
test('malformed rows, duplicate IDs, invalid geometric units and incorrect asset paths refuse state',()=>{
 const faults=[d=>d.unit='mm',d=>d.crs='EPSG:4326',d=>d.facilities[1].id=d.facilities[0].id,d=>d.facilities[1].positionLocal=[1,2,null],d=>d.props[0].file='../secret.glb'];
 for(const fault of faults){const d=structuredClone(ledger);fault(d);assert.throws(()=>checkedLedger(d));}
});

test('layout evidence rejects injected hall wall and aisle intrusion, while preserving foot-gap evidence',()=>{
 const b=architecture[0], floor=b.floorTop;
 const box=(id,min,max)=>({id,min,max});
 const [open,aisle,wall]=placementEvidence(b,[
  box('clear',[-3,floor,1],[-2.6,floor+.2,1.3]),
  box('aisle',[-.2,floor,0],[.2,floor+.3,.2]),
  box('wall',[-3,floor+.06,3.77],[-2.6,floor+.5,4])
 ]);
 assert.deepEqual([open.gapM,open.aisleOverlap,open.colliders,open.withinFloor],[0,false,[],true]);
 assert.equal(aisle.aisleOverlap,true);
 assert.ok(wall.colliders.includes('rear'));
 assert.ok(Math.abs(wall.gapM-.06)<1e-12);
});
