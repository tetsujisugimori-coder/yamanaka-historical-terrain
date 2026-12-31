// One facility/current-view mapping shared by the UI and link validation.
const stations={
 all:'y7-west',gate:'y7-westgate',stairs:'y7-b1',tower:'y7-tower',west:'y7-west',moat:'y7-west',seam:'y7-westgate',
 honmaru:'y7-honmaru',ninomaru:'y7-ninomaru','nino-low':'y7-ninomaru',
 'grade-study':'y7-tower','bridge-study':'y7-bridge','stair-study':'y7-b1'
};
export function facilityForView(view,rows,selected){
 if(view==='whole')return '';
 const byId=id=>rows.find(r=>r.id===id);
 const active=byId(selected);
 if(view==='stair-study' && active?.id==='y7-drain')return active.id;
 if(stations[view])return byId(stations[view])?.id??'';
 return rows.find(r=>r.view && (r.view===view||r.view+'-low'===view))?.id??'';
}
export function checkedLedger(d){
 if(d?.crs!=='EPSG:6676'||d?.unit!=='m'||!Array.isArray(d.facilities)||!Array.isArray(d.props)||d.facilities.length!==15)throw Error('施設台帳の形式が違います');
 const ids=new Set();
 for(const r of d.facilities){
  if(typeof r.id!=='string'||!/^y7-[a-z0-9-]+$/.test(r.id)||ids.has(r.id)||typeof r.name!=='string'||typeof r.view!=='string')throw Error('施設IDが不正です');
  if(r.positionLocal&&(!Array.isArray(r.positionLocal)||r.positionLocal.length!==3||r.positionLocal.some(v=>!Number.isFinite(v))))throw Error('施設座標が不正です');
  ids.add(r.id);
 }
 for(const p of d.props){
  if(!ids.has(p.facility)||!/^[-a-zA-Z0-9_.]+[.]glb$/.test(p.file)||!Array.isArray(p.position)||p.position.length!==3||p.position.some(v=>!Number.isFinite(v)))throw Error('小物の参照・座標が不正です');
 }
 return d;
}
