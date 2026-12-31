// Editable source of the R8 reference masses; x east, y up, z south, metres.
// Roof ridge/eaves are elevations above model base; floorTop is the usable upper face.
export const phase = 'R8-study-1';
const building = (id, parent, type, offset, width, depth, baseHeight, floorTop, eaves, ridge) =>
 ({id,parent,type,offset,width,depth,baseHeight,floorTop,eaves,ridge});
export const architecture = [
 building('r8-hall','y7-honmaru','hall',[0,0,0],11,8,.28,.59,3.24,4.42),
 building('r8-cook','y7-honmaru','cook',[0,-.03,11.4],5.4,4.3,.16,.28,2.57,3.26),
 building('r8-store','y7-ninomaru','store',[0,0,0],7.5,4.7,.28,.59,2.88,3.85),
 building('r8-work','y7-ninomaru','work',[-10,0,.4],4.9,4.1,.15,.30,2.57,3.17),
 building('r8-lookout','y7-motonishi-yagura','lookout',[0,0,0],5,4.5,.28,.55,2.73,4.03)
];
export const labels={hall:'詰所・居住施設',cook:'開放型の炊事・作業小屋',store:'高床の物資保管施設',work:'作業・仕分け小屋',lookout:'見張り小屋'};
const rgb={stone:'#969184',wood:'#76533b',floor:'#c6a779',board:'#b08b60',dark:'#55392a',plaster:'#bcab88',roof:'#655346',roofAlt:'#756456',thatch:'#887353',walk:'#c2aa78'};
const box=(id,x,y,z,w,h,d,material)=>({id,kind:'box',min:[x-w/2,y-h/2,z-d/2],max:[x+w/2,y+h/2,z+d/2],color:rgb[material],material});
const roof=(id,pts,material)=>({id,kind:'roof',vertices:pts,color:rgb[material],material});
function addWall(p, b, side) {
 const {width:w,depth:d,floorTop:f,eaves:e,type}=b, yy=(f+e-.21)/2, h=e-.21-f;
 if(side==='rear'){
  p.push(box('rear',0,yy,d/2-.19,w-.45,h,.14,type==='hall'?'plaster':'board'));
 } else if(side==='front'){
  for(let s of [-1,1])p.push(box('front-'+s,s*(w*.31),yy,-d/2+.19,w*.34,h,.14,'board'));
 } else {
  let s=side==='left'?-1:1;
  p.push(box('side-base-'+side,s*(w/2-.18),f+.43,0,.15,.86,d-.44,'board'));
  const wy=f+.88,top=e-.23;
  for(let v of [-1,1])p.push(box('wing-'+side+'-'+v,s*(w/2-.18),(wy+top)/2,v*d*.325,.15,top-wy,d*.29,'board'));
 }
}
export function parts(b, detail=true){
 const p=[],{width:w,depth:d,floorTop:f,eaves:e,ridge:r,baseHeight:u,type}=b;
 const open=type==='work'||type==='cook';
 let i=0;for(const x of [-w/2+.33,0,w/2-.33])for(const z of [-d/2+.28,d/2-.28]){
  p.push(box('foot-'+i,x,u/2,z,.54,u,.52,'stone'),box('post-'+i,x,(u+e-.14)/2,z,.23,e-.14-u,.23,'wood'));i++;
 }
 const plank=.19;
 if(detail){const n=Math.ceil(d/.37);for(let i=0;i<n;i++)p.push(box('deck-'+i,0,f-plank/2,(i+.5)*d/n-d/2,w,plank,d/n-.009,'floor'));}
 else p.push(box('deck',0,f-plank/2,0,w,plank,d,'floor'));
 for(const s of [-1,1])p.push(box('eave-beam-'+s,0,e-.17,s*(d/2-.28),w+.32,.22,.24,'wood'));
 for(const side of open?['rear']:['rear','front','left','right'])addWall(p,b,side);
 const ex=w/2+.72,ez=d/2+.77;
 for(const s of [-1,1]){
  p.push(box('eave-edge-'+s,0,e-.075,s*(ez-.075),w+1.44,.145,.13,'dark'));
  p.push(roof('roof-'+s,[[-ex,r,0],[ex,r,0],[ex,e,s*ez],[-ex,e,s*ez]],open?'thatch':'roof'));
  if(detail){
   // Visible bands are finish cues only, not measured roof laths or historical construction.
   for(let k=1;k<5;k++){
    const t=k/5,z=s*ez*t,yy=r+(e-r)*t;
    p.push(roof('roof-course-'+s+'-'+k,[[-ex,yy+.004,z],[ex,yy+.004,z],[ex,yy+.023,z-s*.055],[-ex,yy+.023,z-s*.055]],open?'thatch':'roofAlt'));
   }
  }
 }
 // Keep ridge and eaves from a single independent dimensional source.
 return p;
}
export const materialColor=rgb;
export function bounds(rows){
 const a=[Infinity,Infinity,Infinity],b=[-Infinity,-Infinity,-Infinity];
 for(const row of rows){for(const pt of row.kind==='box'?[row.min,row.max]:row.vertices){
  for(let j=0;j<3;j++){a[j]=Math.min(a[j],pt[j]);b[j]=Math.max(b[j],pt[j]);}
 }}
 return {min:a,max:b,width:b[0]-a[0],height:b[1]-a[1],depth:b[2]-a[2]};
}
// Explicit masks: raised rectangular pieces are graphic cues, never assertions of route continuity.
export function publicSpace(id, type, width){
 const p=[], B=(...row)=>p.push(box(...row));
 if(type==='route'){
  B('surface',0,.05,0,width,.10,2,'walk');
  for(const s of [-1,1])B('edge-'+s,0,.14,s*.92,width,.13,.11,'wood');
 } else {
  const gate=type==='wall',n=gate?16:Math.max(4,Math.ceil(width/1.6)+1);
  const h=gate?1.90:1.55;
  for(let i=0;i<n;i++){const x=(i/(n-1)-.5)*width;
   if(!gate||Math.abs(x)>1.45)B('post-'+i,x,h/2,0,.19,h,.19,'wood');}
  for(const y of [.55,1.16]){
   if(gate)for(const s of [-1,1])B('rail-'+s+'-'+y,s*(width/4+.72),y,0,width/2-1.38,.18,.15,'board');
   else B('rail-'+y,0,y,0,width,.18,.15,'board');
  }
  if(gate){
   for(const s of [-1,1])B('opening-post-'+s,s*1.51,1.08,0,.24,2.16,.24,'dark');
   B('opening-head',0,2.08,0,3.45,.16,.20,'dark');
  }
 }
 return {id,parts:p};
}
// The 1.50 m entry-to-center aisle is a display-layout constraint, not a historical or code dimension.
export function placementEvidence(b, props){
 const aisle={min:[-.75,b.floorTop,-b.depth/2],max:[.75,b.eaves,.25]};
 const colliders=parts(b,true).filter(p=>p.kind==='box' && !['deck','foot','eave-edge'].some(s=>p.id===s||p.id.startsWith(s+'-')));
 const overlap=(a,b)=>a.min.every((v,i)=>Math.min(a.max[i],b.max[i])-Math.max(v,b.min[i])>1e-6);
 return props.map((p,i)=>({...p, gapM:p.min[1]-b.floorTop,
  aisleOverlap:overlap(p,aisle),
  colliders:colliders.filter(w=>overlap(p,w)).map(w=>w.id),
  overlaps:props.filter((other,j)=>i!==j&&overlap(p,other)).map(v=>v.id),
  withinFloor:p.min[0]>=-b.width/2&&p.max[0]<=b.width/2&&p.min[2]>=-b.depth/2&&p.max[2]<=b.depth/2
 }));
}
