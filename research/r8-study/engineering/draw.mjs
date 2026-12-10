import { architecture, labels, parts, bounds, phase } from '../viewer/architecture.mjs';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const e = t => String(t).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
const rounded = n => +n.toFixed(6);
const mm = n => Math.round(n * 1000);
const fmt = n => mm(n).toLocaleString('ja-JP');
const ASSET = '../viewer/architecture.mjs';
const sha = createHash('sha256').update(readFileSync(new URL(ASSET,import.meta.url))).digest('hex');
const units = 'm';
const date = '2026-12-10';
const out = process.argv[2] ? resolve(process.argv[2]) : fileURLToPath(new URL('./sheets/',import.meta.url));
const axes = {plan:[0,2], north:[0,1], south:[0,1], ew:[0,1], ns:[2,1], floor:[0,2], roof:[0,2], frame:[0,1]};
const names = {plan:'平面図',north:'北立面図（北から南を見る）',south:'南立面図（南から北を見る）',ew:'東西断面図（Z=0）',ns:'南北断面図（X=0）',floor:'床伏図（模型の床板）',roof:'屋根伏図（模型の投影）',frame:'軸組投影図（部材正投影）'};
const material = {
 stone:['石の台座（模型）','石材候補','材種・加工・埋込みはUNKNOWN'],
 wood:['柱・梁（模型）','木材候補','樹種、乾燥・継手はUNKNOWN'],
 dark:['軒先の縁材（模型）','木材候補','意匠上の面／構法はUNKNOWN'],
 floor:['床板（模型）','木板候補','厚さは模型寸法、工法はUNKNOWN'],
 board:['板壁（模型）','木板候補','材種・留付けはUNKNOWN'],
 plaster:['土壁風の面（模型）','表現上の土壁候補','下地・層構成はUNKNOWN'],
 roof:['板葺き風の面（模型）','仕上候補はUNKNOWN','面のみ。厚み・樹種・固定方法はUNKNOWN'],
 roofAlt:['屋根上の装飾線（模型）','材料として集計しない','意匠表現のみ'],
 thatch:['草葺き風の面（模型）','葺材候補はUNKNOWN','表現のみ。厚み・固定方法はUNKNOWN']
};
const knownIds = new Set(['y7-honmaru','y7-ninomaru','y7-motonishi-yagura']);
const valid = b => {
 if (!/^r8-[a-z]+$/.test(b.id) || !knownIds.has(b.parent) || !labels[b.type] || ![...b.offset,b.width,b.depth,b.baseHeight,b.floorTop,b.eaves,b.ridge].every(Number.isFinite)
   || !(b.width>1 && b.depth>1 && 0<b.baseHeight && b.baseHeight<b.floorTop && b.floorTop<b.eaves-.23 && b.eaves<b.ridge)) throw Error('Invalid model identity or elevations: '+ b.id);
 const p=parts(b);
 if (new Set(p.map(x=>x.id)).size!==p.length || p.some(q=>!material[q.material] || q.kind==='box' && q.min.some((n,i)=>!(Number.isFinite(n)&&Number.isFinite(q.max[i])&&n<q.max[i])) || q.kind==='roof' && q.vertices.some(v=>v.length!==3||v.some(n=>!Number.isFinite(n))))) throw Error('Invalid parts: '+b.id);
 const max=bounds(p),eps=1e-9;
 if(Math.abs(max.min[1])>eps||Math.abs(max.max[1]-b.ridge)>eps||p.filter(q=>q.id.startsWith('deck-')).some(q=>Math.abs(q.max[1]-b.floorTop)>eps)) throw Error('Declared elevations do not match geometry: '+b.id);
 return p;
};
function rect3(p,i,j) {
 return [[p.min[i],p.min[j]],[p.max[i],p.min[j]],[p.max[i],p.max[j]],[p.min[i],p.max[j]]];
}
function clipped(q, axis, plane, i, j) {
 if(q.kind==='box')return q.min[axis]<=plane && q.max[axis]>=plane ? rect3(q,i,j) : [];
 const points=[];
 const add=p=>{if(!points.some(r=>Math.hypot(p[i]-r[i],p[j]-r[j])<1e-9))points.push(p);};
 for(let k=0;k<q.vertices.length;k++){const a=q.vertices[k], b=q.vertices[(k+1)%q.vertices.length], da=a[axis]-plane, db=b[axis]-plane;
  if(Math.abs(da)<1e-9)add(a);
  if(da*db< -1e-18){const t=da/(da-db);add(a.map((n,v)=>n+t*(b[v]-n)));}
 }
 return points.map(p=>[p[i],p[j]]);
}
export function project(b, mode) {
 const p=valid(b),[i,j]=axes[mode];
 const section=mode==='plan'?[1,b.floorTop+1]:mode==='ew'?[2,0]:mode==='ns'?[0,0]:null;
 const out=[];
 const ordered=[...p].sort((a,b)=> {
  if(mode!=='north'&&mode!=='south')return 0;
  const z=q=>q.kind==='box'?(q.min[2]+q.max[2])/2:q.vertices.reduce((r,v)=>r+v[2],0)/q.vertices.length;
  return (mode==='north'?-1:1)*(z(a)-z(b));
 });
 for(const q of ordered) {
  const decorative=q.id.startsWith('roof-course');
  if(decorative && mode!=='roof') continue;
  if(mode==='floor' && !/^(deck-|post-|foot-)/.test(q.id) || mode==='roof' && q.kind!=='roof' ||
    mode==='frame' && !/^(post-|eave-beam-|foot-)/.test(q.id))continue;
  const ghost = mode==='plan' && (q.kind==='roof'||q.id.startsWith('deck-'));
  const points = section && !ghost ? clipped(q,...section,i,j) : q.kind==='box'?rect3(q,i,j):q.vertices.map(v=>[v[i],v[j]]);
  if(points.length>=2)out.push({points,q,ghost,cut:!!section&&!ghost});
 }
 return {out,section};
}
function svg(b, mode, p, k) {
 const {out,section}=project(b,mode), plan=axes[mode][1]===2, sign=mode==='south'?-1:1;
 const x=n=>135+sign*n*10, y=n=>plan?94+n*10:116-n*10;
 const bb=bounds(p), rule='#334842';
 const ln=(a,b,c,d, attrs='')=>`<line x1="${rounded(a)}" y1="${rounded(b)}" x2="${rounded(c)}" y2="${rounded(d)}" ${attrs}/>`;
 const tx=(a,b,msg,s=4,attrs='')=>`<text x="${a}" y="${b}" font-size="${s}" ${attrs}>${e(msg)}</text>`;
 const number=b.id.toUpperCase()+'-'+String(k+1).padStart(2,'0');
 const stroke=`stroke="${rule}" stroke-width=".29"`;
 let graph='';
 for(const {points,q,ghost,cut} of out){
  const d=points.map(([a,b])=>[rounded(x(a)),rounded(y(b))].join(',')).join(' ');
  const attrs=`data-part="${q.id}" fill="${ghost||points.length===2?'none':cut?q.color:(q.kind==='roof'?'#d2c9b7':'#eee8db')}" stroke="${rule}" stroke-width="${ghost?.25:cut?.54:.30}" ${ghost?'stroke-dasharray="2 1"':''}`;
  graph+=points.length===2?`<polyline points="${d}" ${attrs}/>`:`<polygon points="${d}" ${attrs}/>`;
 }
 if(plan){graph+=ln(237,83,237,74,stroke)+ln(237,74,235,77,stroke)+ln(237,74,239,77,stroke)+tx(236,71,'N',4);}
 else {graph+=ln(52,y(0),222,y(0),stroke+' stroke-dasharray="2 1"')+tx(224,y(0)+1,'模型基準 ±0',3.4);}
 if(mode==='plan'){const yy=151;const a=x(-b.width/2),z=x(b.width/2);
   graph+=ln(a,yy,z,yy,stroke)+ln(a,yy-2,a,yy+2,stroke)+ln(z,yy-2,z,yy+2,stroke)+tx(135,yy-2.2,'床幅 '+fmt(b.width),3.6,'text-anchor="middle"');
 }
 const p1=tx(14,26,labels[b.type]+'  |  '+names[mode],7);
 const p2=tx(14,35,b.parent+' / '+b.id+'　図面 '+number+'　改訂 '+phase,3.8);
 const p3=tx(14,44,section?mode==='plan'?'床上 1,000 mm で切断／破線は投影屋根等':('中心線の幾何断面／模型基準は現地標高ではありません'):'見下ろし・立面は正投影／線は模型表現',3.6);
 const p4=tx(14,163,'床 幅 '+fmt(b.width)+' × 奥行 '+fmt(b.depth)+'　屋根外形 '+fmt(bb.width)+' × '+fmt(bb.depth),4);
 const p5=tx(14,170,'基壇上端 '+fmt(b.baseHeight)+'　床上面 '+fmt(b.floorTop)+'　軒 '+fmt(b.eaves)+'　棟高／全高 '+fmt(b.ridge),4);
 const p6=tx(14,181,'基準：X東・Y上・Z南／寸法 mm（元データ m）／1:100（原寸印刷時）',3.5);
 const p7=tx(14,188,'参照：viewer/architecture.mjs SHA-256 '+sha.slice(0,16)+'…　作成 '+date,3.3);
 const p8=tx(14,196,'展示仮説／施工用・発掘実測・歴史確定・地盤支持判定ではありません。',3.5);
 return `<svg xmlns="http://www.w3.org/2000/svg" lang="ja" width="297mm" height="210mm" viewBox="0 0 297 210"><title>${e(number+' '+names[mode])}</title><rect width="297" height="210" fill="#fcfbf5"/><rect x="9" y="9" width="279" height="192" fill="none" stroke="#516662" stroke-width=".45"/><g font-family="Noto Sans CJK JP,sans-serif" fill="#182c28">${p1+p2+p3+graph+p4+p5+p6+p7+p8}${ln(245,181,265,181,stroke)}${ln(245,179,245,183,stroke)}${ln(255,179,255,183,stroke)}${ln(265,179,265,183,stroke)}${tx(244,187,'0',3)}${tx(263,187,'2 m',3)}</g></svg>\n`;
}
function csv(rows) {
 return '\uFEFF'+rows.map(r=>r.map(n=>'"'+String(n??'UNKNOWN').replaceAll('"','""')+'"').join(',')).join('\n')+'\n';
}
export function generate(input, folder) {
 if(new Set(input.map(b=>b.id)).size!==input.length)throw Error('Duplicate IDs');
 const vis=input.map(b=>({b,p:valid(b)})); // validate all before touching outputs
 const buildingRows=[['施設ID','模型ID','用途（仮説）','幅mm','奥行mm','屋根外形幅mm','屋根外形奥行mm','基壇高mm','床高mm','軒高mm','棟高mm','棟含む全高mm','面積m²（床外形）','分類','改訂','参照SHA256']];
 const quantities=[['模型ID','部材ID','材種区分','形状','幅mm','高さmm','奥行mm','箱形外接体積m³（実材積ではない）','面積m²（3D面）','数量','凡例']];
 const fills=[['模型ID','部位','模型表示','材料・仕上げの候補','未確定事項','分類','配置']];
 const openings=[['模型ID','部位','幅mm','高さmm','表現','材料・加工']];
 const totals=[['模型ID','材種区分','ボックス数量','箱形外接体積m³（合計・実材積でない）','表面ポリゴン数（屋根装飾含む）','屋根主要面積m²','注意']];
 const registry=[];
 mkdirSync(folder,{recursive:true});
 for(const {b,p} of vis) {
   const bb=bounds(p), summaries={}, sheets=[];
   for(const [idx,mode] of Object.keys(axes).entries()){
    const file=b.id+'-'+mode+'.svg';
    writeFileSync(resolve(folder,file),svg(b,mode,p,idx));
    sheets.push({id:b.id.toUpperCase()+'-'+String(idx+1).padStart(2,'0'),name:names[mode],file,mode,scale:'1:100 (297 mm × 210 mm)'});
   }
   buildingRows.push([b.parent,b.id,labels[b.type],mm(b.width),mm(b.depth),mm(bb.width),mm(bb.depth),mm(b.baseHeight),mm(b.floorTop),mm(b.eaves),mm(b.ridge),mm(bb.height),rounded(b.width*b.depth),'展示仮説',phase,sha]);
   for(const q of p){
    const mats=material[q.material];const t=summaries[q.material]??=[0,0,0,0];
    if(q.kind==='box'){
     const [w,h,d]=q.min.map((x,i)=>q.max[i]-x),v=w*h*d;
     t[0]++;t[1]+=v;
     quantities.push([b.id,q.id,mats[0],q.kind,mm(w),mm(h),mm(d),rounded(v),'NOT_APPLICABLE',1,'箱形の幾何量／接触・重複・仕口を控除していない']);
    }else{
     const [a,b1,d,c]=q.vertices,u=b1.map((n,i)=>n-a[i]),v=c.map((n,i)=>n-a[i]);
     const area=Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);
     t[2]++;if(/^roof-[-]?1$/.test(q.id))t[3]+=area;
     quantities.push([b.id,q.id,mats[0],q.kind,'NOT_APPLICABLE','NOT_APPLICABLE','NOT_APPLICABLE','UNKNOWN',rounded(area),1,'厚さ・重なり未設定。装飾帯は材料量に足さない']);
    }
   }
   const loc={stone:'外部・基礎',wood:'内外・架構',dark:'外部・軒先',floor:'内部・床',board:'内外・壁',plaster:'内外・壁',roof:'外部・屋根',roofAlt:'外部・屋根',thatch:'外部・屋根'};
   for(const [m,[count,v,polygons,area]] of Object.entries(summaries)){
    const mats=material[m];
    fills.push([b.id,mats[0],m,mats[1],mats[2],'展示仮説',loc[m]]);
    totals.push([b.id,mats[0],count,rounded(v),polygons,rounded(area),'模型形状の数量。接合詳細・荷重・材料数量ではない']);
   }
   fills.push([b.id,'天井・建築金物','モデルなし','UNKNOWN','歴史的に存在しなかったという意味ではない','UNKNOWN','内外']);
   const front=p.filter(q=>q.id.startsWith('front-')).sort((a,b)=>a.min[0]-b.min[0]);
   openings.push([b.id,'北側開口（模型）',front.length===2?mm(front[1].min[0]-front[0].max[0]):'NOT_APPLICABLE',front.length===2?mm(front[0].max[1]-b.floorTop):'NOT_APPLICABLE',front.length===2?'壁面間の空隙／建具未制作':'開放型／独立の建具なし','UNKNOWN']);
   registry.push({id:b.id,parent:b.parent,label:labels[b.type],offset:b.offset,coordinateConvention:'x east, y up, z south; relative to model base',model:{...b,bbox:bb},sheets,materialEvidence:'展示仮説、史料確定・施工用ではない'});
 }
 for(const [file,rows] of Object.entries({'buildings.csv':buildingRows,'components.csv':quantities,'finishes.csv':fills,'joinery.csv':openings,'quantities.csv':totals}))writeFileSync(resolve(folder,file),csv(rows));
 const obj={schema:1,phase,date,asset:ASSET,sha256:sha,unit:units,registry};
 writeFileSync(resolve(folder,'drawings.json'),JSON.stringify(obj,null,2)+'\n');
 return obj;
}
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) console.log('Generated buildings:',generate(architecture,out).registry.length);
