/* Generate civil/architecture source registry from the fixed facility manifest and model geometry. */
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {architecture,parts,bounds} from './viewer/architecture.mjs';
const arg=process.argv.slice(2);
if(arg.length!==2) throw Error('usage: node facility-register.mjs <R7 facilities-r7.json> <output.json>');
const original=JSON.parse(readFileSync(arg[0],'utf8'));
const sheets=JSON.parse(readFileSync(new URL('./engineering/sheets/drawings.json',import.meta.url),'utf8'));
const data=readFileSync(new URL('./viewer/architecture.mjs',import.meta.url));
const modelSHA256=createHash('sha256').update(data).digest('hex');
const lookupCivil=['y7-b1','y7-bridge','y7-drain','y7-honmaru','y7-ninomaru','y7-kitanomaru','y7-motonishi-yagura','y7-sannomaru','y7-daizaki','y7-west'];
const available=new Set(original.facilities.map(x=>x.id));
if(available.size!==15||original.facilities.length!==15||architecture.some(x=>!available.has(x.parent)))throw Error('invalid facility identity');
const sourceHead='b50737c8a8a70f2fab6b11cd330569261970174b',sourceTree='2567231f304c36270131d3cb40903971abff245d';
const r={
 version:'R8-study-1',r7:{head:sourceHead,tree:sourceTree},crs:original.crs,unit:'m',
 localOriginEN:original.localOriginEN,assemblyIdentity:'FIXED-VERSION.json',
 notes:'位置・観察窓はR7台帳を継承。historyBoundary=nullは歴史境界未確定。参考建物の寸法は施工指示でない。',
 facilities:original.facilities.map(row=>({
  id:row.id,name:row.name,alternateNames:row.id==='y7-ninomaru'?['北条丸（同区域の可能性、別の模型は作らない）']:[],
  crs:row.crs,sourceAnchorLocal:row.sourceAnchorLocal??null,referencePositionLocal:row.positionLocal??null,referencePositionEN:row.positionEN??null,
  observationalWindow:row.observationalWindow??null,demGroundRangeM:row.demGroundRangeM??null,historicBoundary:row.historicalBoundary??null,
  view:row.view||null,source:row.source??'PROVENANCE.md',useHypothesis:row.reason,evidenceClass:row.provenance,
  studies:{technical:'comparison only',historicalAdoption:'not adopted',publication:'not approved'},
  legacyRecord:'viewer/records/index.html#'+row.id,civilRecord:lookupCivil.includes(row.id)?'civil/index.html#'+row.id:null,
  architectureRecord:architecture.some(b=>b.parent===row.id)?'engineering/index.html#'+row.id:null,
  models:architecture.filter(b=>b.parent===row.id).map(b=>{
   const ext=bounds(parts(b));return {modelId:b.id,source:'viewer/architecture.mjs',sha256:modelSHA256,
    editVersion:'R8-study-1',offset:b.offset,span:{width:b.width,depth:b.depth,floorTopOverBase:b.floorTop,eavesOverBase:b.eaves,ridgeOverBase:b.ridge,baseHeight:b.baseHeight,fullHeight:ext.height,fullWidth:ext.width,fullDepth:ext.depth},orthographicIndex:'engineering/sheets/drawings.json'};
  })
 }))
};
if(JSON.stringify(sheets).includes(modelSHA256)===false)throw Error('architecture drawings not pinned to source');
writeFileSync(arg[1],JSON.stringify(r,null,2)+'\n');
