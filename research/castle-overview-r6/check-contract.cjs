const assert=require('node:assert/strict');
const fs=require('node:fs');
const load=f=>JSON.parse(fs.readFileSync(__dirname+'/'+f,'utf8'));
const coords=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
const a=load('features-r6.json'),b=load('bridge-r6.json'),w=load('west-comparison.json'),l=load('layers.json');
assert.equal(a.crs,'EPSG:6676');
assert.equal(l.overview.file,a.overview.file);
assert.equal(a.overview.nativeCentreStrideM,4);
assert.equal(a.overview.viewportNotHistoricalBoundary,true);
assert(a.overview.coverageLocalEN[1]<=-632);
assert(a.areas.find(x=>x.id==='daizaki').anchor[2]>=500);
assert.deepEqual(a.areas.map(x=>x.id),['honmaru','ninomaru','kitanomaru','motonishi-yagura','sannomaru','daizaki']);
for(const row of a.areas){assert(row.anchor[1]>0);assert(coords(row.anchor));assert(row.camera.every(coords));assert(/^[\w-]+\.glb$/.test(row.file));assert.equal(row.stats.viewportNotHistoricalBoundary,true);}
for(const o of a.routes){assert(o.points.every(coords));assert.equal(o.proxy,true);}
assert.deepEqual(b.variants.map(x=>x.id),['A','B','C']);assert(coords(b.center));assert(b.center[0]>170);
for(const k of b.variants){assert(k.boxes.length>2);assert(k.boxes.every(x=>coords(x.center)&&coords(x.size)&&x.size.every(p=>p>0)));}
assert(w.scope.includes('unadopted'));
assert(w.BC.eligibility.includes('HOLD'));
const html=fs.readFileSync(__dirname+'/index.html','utf8');
for(const id of ['r6-detail','r6-option','r6-study','r6-routes','r6-places','r6-subview','r6-load-note'])assert(html.includes('id="'+id+'"'));
assert.equal((html.match(/data-view="whole"/g)||[]).length,1);
assert(!Object.values(a).flatMap(x=>typeof x==='string'?[x]:[]).some(x=>x.startsWith('/tmp/')));
console.log('R6 topology/labels/model-option/HTML source contracts PASS (no packaged assets/browser claim)');
