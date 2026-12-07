/** Identify the served index's Vite entry graph, then require a unique renderer
 * anchor within that graph. A missing/ambiguous anchor is never a pass. */
import {digest} from './stage3b-delivery-evidence.mjs';

const scriptPath = /^(?:[\w.-]+\/)*[\w.-]+\.js$/;
const anchor = () => /([\w$]+)\.render\(([\w$]+),([\w$]+)\),([\w$]+)\(\),([\w$]+)\(\)/g;
const requireThat = (ok, reason) => { if (!ok) throw Error(reason); };
function canonical(url, base) {
 const parsed = new URL(url, base);
 requireThat(parsed.origin === new URL(base).origin && !parsed.search && !parsed.hash, 'Unexpected script URL');
 return parsed.href;
}
function attr(tag, name) {
 const found = [...tag.matchAll(new RegExp('\\s'+name+'\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')', 'gi'))];
 requireThat(found.length <= 1, 'Duplicate HTML attribute: '+name);
 return found[0]?.[1] ?? found[0]?.[2];
}

export async function planHiddenControl({manifest,html,base,readBuilt,target}) {
 const entries = new Map(), active = new Set(), done = new Set();
 const root = 'index.html';
 requireThat(manifest[root]?.isEntry === true && manifest[root]?.src === root, 'Missing Vite index entry');
 async function visit(id) {
  requireThat(!active.has(id), 'Cyclic Vite import graph');
  if (done.has(id)) return;
  const item = Object.hasOwn(manifest,id) && manifest[id];
  requireThat(item && typeof item.file === 'string' && scriptPath.test(item.file) && !item.file.split('/').some(x=>x==='..'||x==='.'), 'Missing or invalid build script: '+id);
  const url = canonical(item.file,base);
  requireThat(!entries.has(url), 'Duplicate build script URL: '+url);
  const bytes = await readBuilt(item.file);
  entries.set(url,{file:item.file,bytes,sha256:digest(bytes)});
  active.add(id);
  for (const group of ['imports','dynamicImports']) {
   const imports = item[group] ?? [];
   requireThat(Array.isArray(imports) && imports.every(x=>typeof x==='string') && new Set(imports).size===imports.length, 'Invalid build imports');
   for (const child of imports) await visit(child);
  }
  active.delete(id);done.add(id);
 }
 await visit(root);
 const scripts = [...html.matchAll(/<script\b[^>]*>/gi)].map(m=>m[0]);
 const htmlSrc = scripts.length === 1 && attr(scripts[0],'type') === 'module' && attr(scripts[0],'src');
 requireThat(htmlSrc && canonical(htmlSrc,base) === canonical(manifest[root].file,base), 'HTML and Vite index entry disagree');
 const preload = [...html.matchAll(/<link\b[^>]*>/gi)].map(m=>m[0]).filter(tag=>attr(tag,'rel')==='modulepreload').map(tag=>attr(tag,'href'));
 const uniquePreload = new Set();
 for(const href of preload) {
  requireThat(href, 'Missing module preload URL');
  const url = canonical(href,base);
  requireThat(entries.has(url) && url!==canonical(htmlSrc,base) && !uniquePreload.has(url), 'Unexpected or duplicate HTML preload URL: '+url);
  uniquePreload.add(url);
 }
 const matches = [...entries].flatMap(([url,{bytes}]) => [...bytes.toString('utf8').matchAll(anchor())].map(m=>({url,m})));
 requireThat(matches.length === 1, 'Expected exactly one renderer anchor in index entry graph, found '+matches.length);
 const {url,m} = matches[0], original=entries.get(url), source=original.bytes.toString('utf8');
 requireThat(Buffer.from(source).equals(original.bytes), 'Renderer is not valid UTF-8');
 const insert = `${m[2]}.traverse(o=>{if(o.isMesh&&(o.userData.elementId??o.userData.facilityId)===${JSON.stringify(target)})o.visible=false}),`;
 const changed = Buffer.from(source.slice(0,m.index)+insert+source.slice(m.index));
 requireThat(!original.bytes.equals(changed), 'Fault bytes did not change');
 return {entries,changed,mutation:{url,target,position:m.index,originalCall:m[0],insert,originalSha256:original.sha256,mutatedSha256:digest(changed),count:1,kind:'Hide target geometry immediately before actual render (test copy only)'}};
}

/** Exact URL bijection and decoded entity bytes, checked against both the fixed
 * build and the normal observation; a matching hash alone cannot pass. */
export async function verifyHiddenDelivery({plan,observations,normal,readEvidence,fault=false}) {
 const observed = new Set(), normalByUrl = new Map((normal??[]).map(row=>[row.url,row]));
 requireThat(!fault || (normal?.length===plan.entries.size && normalByUrl.size===plan.entries.size), 'Missing or duplicate normal counterpart');
 for(const row of observations) {
  const built=plan.entries.get(row.url);
  requireThat(built && !observed.has(row.url) && row.status===200, 'Unexpected, duplicate or failed delivery: '+row.url);
  observed.add(row.url);
  const changed=fault && row.url===plan.mutation.url;
  const expected=changed?plan.changed:built.bytes;
  const raw=await readEvidence(row.rawFile);
  requireThat(digest(raw)===row.sha256 && row.bytes===raw.length && raw.equals(expected), 'Unexpected served JS bytes: '+row.url);
  if(fault) {
   const counterpart=normalByUrl.get(row.url);
   requireThat(counterpart && counterpart.status===200, 'Missing normal URL: '+row.url);
   const normalBytes=await readEvidence(counterpart.rawFile);
   requireThat(normalBytes.equals(built.bytes) && (changed?!normalBytes.equals(raw):normalBytes.equals(raw)), 'Normal/fault byte relationship failed: '+row.url);
  }
 }
 requireThat(observed.size===plan.entries.size, 'Expected build JS asset missing from delivery');
 return {matched:true,rendererUrl:plan.mutation.url,expectedUrls:[...plan.entries.keys()].sort(),unchangedCount:plan.entries.size-(fault?1:0)};
}

export function verifyHiddenScene(normal,fault,target) {
 requireThat(Array.isArray(normal.modelMeshes)&&Array.isArray(fault.modelMeshes), 'Missing normal/fault mesh diagnostics');
 const a=normal.modelMeshes.filter(m=>m.featureId===target), b=fault.modelMeshes.filter(m=>m.featureId===target);
 requireThat(a.length && a.length===b.length && a.every(m=>m.visible===true&&m.effectiveVisible===true) && b.every(m=>m.visible===false&&m.effectiveVisible===false), 'Target meshes not exclusively hidden');
 const resetVisibility=({visible,effectiveVisible,...mesh})=>mesh;
 const canonicalMeshes=meshes=>meshes.map(m=>JSON.stringify(m)).sort();
 requireThat(JSON.stringify(canonicalMeshes(a.map(resetVisibility)))===JSON.stringify(canonicalMeshes(b.map(resetVisibility))), 'Target geometry changed in place of visibility');
 const nonTarget=state=>canonicalMeshes(state.modelMeshes.filter(m=>m.featureId!==target));
 requireThat(JSON.stringify(nonTarget(normal))===JSON.stringify(nonTarget(fault)), 'Non-target mesh geometry or visibility changed');
}
