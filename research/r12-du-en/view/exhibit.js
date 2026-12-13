'use strict';
const $=x=>document.getElementById(x), data=JSON.parse($('data').textContent);
const n=x=>typeof x==='number'&&Number.isFinite(x), mm=x=>n(x)?(x*1000).toFixed(1)+' mm':'未確認', perc=x=>n(x)?x.toFixed(2)+'%':'未確認';
const by=(o,k)=>o?.[k]??null, colors={wood:'#9a6139',stone:'#7f8b8e',earth:'#adb27e',metal:'#456d7b',default:'#b8844e'};
function el(tag,txt){const e=document.createElement(tag);if(txt!=null)e.textContent=txt;return e}
function sv(tag,a){const x=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(a))x.setAttribute(k,v);return x}
function caption(svg,x,y,t){const s=sv('text',{x,y,fill:'#273a2c','font-size':20});s.textContent=t;svg.append(s)}
let selected=data.candidates.find(c=>c.id==='BR-B')?.id??data.candidates[0].id, angle=.4, support=false;
const whole=data.candidates.flatMap(c=>c.parts.flatMap(p=>p.vertices));
const limits=[0,1,2].map(i=>[Math.min(...whole.map(v=>v[i])),Math.max(...whole.map(v=>v[i]))]);
const centers=limits.map(([l,h])=>(l+h)/2);
const scale=293/Math.max(...limits.map(([l,h])=>h-l),1);
function paint(c){
 const el=$('model');el.replaceChildren();
 const points=p=>{const [x,y,z]=p.map((v,i)=>v-centers[i]);const a=x*Math.cos(angle)-z*Math.sin(angle),b=x*Math.sin(angle)+z*Math.cos(angle);return [340+scale*a,199+scale*(.68*b-.8*y),b+.62*y]};
 const faces=c.parts.flatMap(p=>p.faces.map(f=>{const xy=f.map(i=>points(p.vertices[i]));return {id:p.id,m:p.material,xy,d:xy.reduce((a,v)=>a+v[2],0)/xy.length}}));
 for(const f of faces.sort((a,b)=>a.d-b.d)){const mark=/seat|pad|bearing|support|stone/i.test(f.id)||f.m==='stone';
 el.append(sv('polygon',{points:f.xy.map(v=>v.slice(0,2).map(a=>a.toFixed(2)).join(',')).join(' '),fill:support&&mark?'#c94024':colors[f.m]??colors.default,opacity:support&&!mark?.26:1,stroke:'#4c4030','stroke-width':.55}));}
 caption(el,16,32,c.id+' ｜ 固定縮尺');
}
for(const c of data.candidates){const b=el('button',c.id.split('-').at(-1)+'案');b.dataset.candidate=c.id;b.onclick=()=>{selected=c.id;render()};$('variants').append(b)}
for(const s of data.commonSections??[]){const e=new Option(s.id==='WEST-COMMON'?'西岸側':'東岸側',s.id);$('bank').add(e)}
function plot(c){
 const box=$('section-plot');box.replaceChildren();
 const s=data.commonSections?.find(v=>v.id===$('bank').value), cs=c.sections?.find(v=>v.id===s?.id);
 if(!s||!s.ground.length){caption(box,14,35,'固定断面データなし');$('section-note').textContent='未確認';return}
 const terrain=s.ground.map(r=>[r[0],r[3]]).filter(r=>r.every(n));
 const series=data.candidates.flatMap(v=>v.sections?.find(k=>k.id===s.id)?.surface??[]).filter(r=>r.slice(0,2).every(n));
 const [lo,hi]=[Math.min(...terrain.map(x=>x[0])),Math.max(...terrain.map(x=>x[0]))];
 const z0=Math.min(...terrain.concat(series).map(x=>x[1]))-.02,z1=Math.max(...terrain.concat(series).map(x=>x[1]))+.02;
 const x=q=>65+q*555/(hi-lo)-lo*555/(hi-lo), y=z=>207-(z-z0)*162/(z1-z0);
 for(let i=0;i<=3;i++){const h=z0+(z1-z0)*i/3;box.append(sv('line',{x1:62,x2:624,y1:y(h),y2:y(h),stroke:'#c6ba9d'}));caption(box,4,y(h)+4,h.toFixed(2));}
 const line=(a,stroke)=>{const valid=a.filter(r=>r.slice(0,2).every(n));box.append(sv('polyline',{points:valid.map(r=>x(r[0])+','+y(r[1])).join(' '),fill:'none',stroke,'stroke-width':3}));};
 line(terrain,'#2c6247');if(cs?.surface?.length)line(cs.surface,'#a2492b');
 caption(box,62,240,lo.toFixed(2)+' m');caption(box,530,240,hi.toFixed(2)+' m');
 $('section-note').textContent=s.id+' ／ 共通断面・同縮尺 ／ この案の標本最大差 '+mm(cs?.worstStepM)+'。未計測は0ではありません。';
}
function render(){
 const c=data.candidates.find(x=>x.id===selected), m=c.metrics??{};
 $('selected').textContent=c.id+' ｜ '+(c.title??'研究候補');
 for(const b of $('variants').children)b.setAttribute('aria-pressed',String(b.dataset.candidate===c.id));
 $('metrics').replaceChildren();
 for(const [k,v] of [['架構長',n(m.spanM)?m.spanM.toFixed(2)+' m':'未確認'],['橋面勾配',perc(m.spanGradePct)],['案固有の取付端 最大差',mm(m.nativeWorstStepM??m.portalsWorstOffsetM)],['共通断面 最大差',mm(m.commonWorstStepM)+'／'+(m.commonValidEndCount??0)+'/2岸'],['木部最小離隔（負は食込み）',mm(m.minWoodM)],['木部離隔の比較判定',m.woodClearanceStudy??'UNKNOWN'],['取付勾配（西／東）',(m.approachGradePct??[]).map(perc).join('／')+'　'+(m.approachGradeStudy??'UNKNOWN')],['支持座頂部・木部 最大干渉',mm(m.maxCrownInterferenceM)+'／'+(m.crownInterferenceCount??'不明')+'点'],['束頭部 最大干渉',mm(m.maxPostCapInterferenceM)+'／'+(m.postCapInterferenceCount??'不明')+'点'],['D：意図した支持座・木部接触',c.id==='BR-D'&&n(m.directBearingM2)?m.directBearingM2.toFixed(4)+' m²（模型）':'面積未確定'],['構造安全性／実通行','UNKNOWN／HOLD']]){
 const row=el('div');row.className='metric';row.append(el('dt',k),el('dd',v));$('metrics').append(row);
 }paint(c);plot(c);
}
$('bank').onchange=render;$('left').onclick=()=>{angle-=.26;render()};$('right').onclick=()=>{angle+=.26;render()};$('reset').onclick=()=>{angle=.4;render()};
$('supports').onclick=()=>{support=!support;$('supports').setAttribute('aria-pressed',String(support));render()};
for(const p of data.places??[]){const c=el('article');c.append(el('h3',p.name),el('p',p.note));$('places').append(c)}
if(location.protocol==='http:'||location.protocol==='https:'){document.querySelectorAll('.kitOnly').forEach(x=>x.hidden=false);$('offline').hidden=true}
render();
