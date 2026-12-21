import {overviewDestination,overviewPresentation} from './overview-destinations.js';
import './style.css';
import {createCadPanel} from './cad-panel.js';
import {placeCadPart} from './cad-parts.js';
import {createCadSupportCache} from './cad-support.js';
import {createCastleOverview} from './castle-overview.js';
import {covered,localPoint} from './castle-overview-contract.js';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {sampleHeight} from './coordinates.js';
import {groundScale} from './scale.js';
import {createReading} from './reading.js';
import {createIntentController} from './intent.js';
import {refineObservationMetadata} from './refined-observation.js';
import {sampleSurfaceHeight} from './surface.js';
import {createSectionExhibit} from './section-exhibit.js';
import {landscapeModel,landscapeColor} from './landscape.js';
import {westGateLandscapeModel} from './west-gate-landscape.js';
import {createWestGateD0Trial} from './west-gate-d0-trial.js';
import westGateD0Asset from './assets/west-gate-left-leaf-d0.glb?url&no-inline';
import {WEST_GATE_FINISH} from './west-gate-finish.js';
import {createWestGateDoorInspector,leftDoorDetailWorldTarget,doorPartNodeNames,westGateComparison} from './west-gate-door-inspection.js';
import {contextOutsidePatch,createSurfaceFinish} from './phase3b.js';
import {supportedPose,validateInnerMetadata,createInnerPanel} from './phase3c.js';
import {DEFENCE_PAIRS,validateConnectedMetadata,createConnectedPanel} from './phase3d.js';
import {createCloseDetail} from './close-detail.js';
import {createNatureFinish,shrubSupports,makeShrubs,NATURE} from './nature-finish.js';
import {createPartsPanel,loadPart,supportPlan,triangleSampler,buildPalisade,disposePart} from './library-parts.js';
import {createExplorationPanel,createWalkInput,createWalkWorld,GUIDE_IDS,WALK} from './exploration.js';
createInnerPanel();createConnectedPanel();createExplorationPanel();createPartsPanel();
const refinementNote=document.createElement('p');refinementNote.id='terrain-revision';refinementNote.textContent='第3期I：西側接続区域の小区間を改良したC推定です。自然景観はDの演出です。現況Aは変更していません。固定断面と歩行は新版の実三角形を参照します。材質Dの演出とは別で、史実の形状・通行路を確定するものではありません。';document.querySelector('#landscape-toolbar').prepend(refinementNote);const natureNote=document.createElement('p');natureNote.id='nature-provenance';natureNote.textContent='I景観D：赤土・草地の色と粗さ、低木は独自の手続き生成。樹種・分布・通路材質は史実未確認。西木戸口では土と草の境界、木材の明暗と遠景色をD演出でつなぎます。地表・施設の形と位置は変更していません。軽量品質は追加低木を省略します。';document.querySelector('#landscape-toolbar').append(natureNote);

const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const assetPath=path=>`${import.meta.env.BASE_URL}${path}`;
const cadPanel=createCadPanel(import.meta.env.BASE_URL);
const state={view:'regional',mode:'terrain',selected:'castle',exaggeration:1,route:false,features:true,ready:false,landscape:false,drama:true,station:null};
let landscapeMeta,westernMeta,innerReadingMeta,refinementMeta,walk=null;
const sourceDialog=$('#sources'); $('#sources-open').onclick=()=>sourceDialog.showModal();$('#sources-close').onclick=()=>sourceDialog.close();
sourceDialog.addEventListener('close',()=>$('#sources-open').focus());
const viewport=$('#viewport'),viewportLabel=viewport.getAttribute('aria-label');
const mapHelp=$('.map-help'),mapHelpDefault=mapHelp.innerHTML;
const fixedViewHelp='定点観察：1本指・ドラッグ・矢印キーで見回す。<br>足場は固定。移動・ズームはできません。「俯瞰へ」で通常操作に戻ります。';
let renderer,reading,sectionExhibit,renderFailed=false,teardownTerrain=()=>{};
function syncNavigationControls(enabled=state.ready&&!renderFailed){
 const fixed=Boolean(state.station)||Boolean(walk?.active);for(const b of $$('#zoom-in, #zoom-out'))b.disabled=!enabled||fixed;
 mapHelp.innerHTML=fixed?fixedViewHelp:mapHelpDefault;
 viewport.setAttribute('aria-label',!enabled?'3D地形の状態':fixed?'山中城3D定点観察。1本指・ドラッグ・矢印キーで見回す。移動・ズームはできません。通常操作は俯瞰へ。':viewportLabel);
}
function setRenderControls(enabled){
 $$('.controls fieldset, #reconstruction-controls fieldset').forEach(el=>{el.disabled=!enabled;});$$('.map-tools button, #focus-feature, #landscape-enter, #landscape-toolbar button').forEach(el=>{el.disabled=!enabled;});
 $('#parts-select').disabled=!enabled;viewport.tabIndex=enabled?0:-1;viewport.setAttribute('role',enabled?'application':'region');syncNavigationControls(enabled);
}
function showError(message,error,kind='error'){
 renderFailed=true;state.ready=false;sectionExhibit?.fail();setRenderControls(false);reading?.setSelectionHandler(null);teardownTerrain();document.body.dataset.renderState=kind;
 $('#loading')?.remove();$('#app-status').textContent=message;viewport.querySelector('.error')?.remove();const block=document.createElement('div');block.className='error';block.setAttribute('role','status');const p=document.createElement('p');p.textContent=message;block.append(p);viewport.append(block);console.error(error);
}
async function json(url){const r=await fetch(url);if(!r.ok)throw new Error(`${r.status} ${url}`);return r.json();}
const castleOverview=createCastleOverview({load:()=>json(assetPath('data/castle-overview.json')),loadInferred:()=>json(assetPath('data/inferred-regions.json'))});
setRenderControls(false);
async function bootstrap(){
 let features,sources;
 try{const [original,sourceData,reconstruction,landscape,western,refinement]=await Promise.all(['data/features.json','data/sources.json','data/nishinomaru.json','data/landscape.json','data/phase3b.json','data/phase3i.json'].map(path=>json(assetPath(path))));landscapeMeta=landscape;westernMeta=western;refinementMeta=refinement;features=[...original,...reconstruction.facilities.map(f=>({...f,...landscape.surfaceCaptions[f.id]})),...landscape.elements,...western.elements];sources=sourceData;reading=createReading({features,sources});
 json(assetPath('data/phase3c.json')).then(refinedInnerMetadata).then(meta=>{innerReadingMeta=meta;reading.addFeatures(meta.elements);}).catch(()=>{document.body.dataset.innerReadingState='unavailable';});
 $('#western-stations').replaceChildren(...western.stations.map(s=>{const b=document.createElement('button');b.dataset.station=s.id;b.textContent=s.name;return b;}));}
 catch(e){document.body.dataset.readingState='error';$('#reading-status').textContent='施設解説・出典データを読み込めませんでした。';$('#source-list').textContent='出典データを読み込めませんでした。接続と配布ファイルを確認してください。';showError('解説・出典データの読込みに失敗したため、3Dの初期化を開始できませんでした。',e);return;}
 try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}
 catch(e){showError('この環境ではWebGLを開始できません。施設一覧から解説と出典は利用できます。',e,'unavailable');return;}
 try{await initialize(features);}
 catch(e){showError('3D地形データの読込みに失敗しました。施設一覧から解説と出典は利用できます。',e);}
}
bootstrap();
function refinedInnerMetadata(meta){return refineObservationMetadata(validateInnerMetadata(meta),refinementMeta?.stationSupport);}
async function initialize(features){
 const [regional,castle,studyMeta]=await Promise.all(['data/regional.json','data/castle.json','data/study.json'].map(path=>json(assetPath(path))));
 const scene=new THREE.Scene();scene.background=new THREE.Color('#e2e9de');
 const camera=new THREE.PerspectiveCamera(38,1,.15,30000);
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor('#e2e9de');renderer.outputColorSpace=THREE.SRGBColorSpace;viewport.append(renderer.domElement);
 const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;controls.minDistance=12;controls.maxDistance=20000;controls.maxPolarAngle=Math.PI*.48;controls.screenSpacePanning=false;
 const light=new THREE.DirectionalLight('#fff5d9',2.0);light.position.set(-1500,3000,-1500);const ambient=new THREE.HemisphereLight('#edf3df','#47644a',2.1);scene.add(light,ambient,light.target);
 renderer.shadowMap.type=THREE.PCFSoftShadowMap;light.shadow.mapSize.set(1024,1024);Object.assign(light.shadow.camera,{left:-130,right:130,top:100,bottom:-100,near:1,far:650});light.shadow.camera.updateProjectionMatrix();light.shadow.normalBias=.12;light.shadow.bias=-.00015;
 const terrainGroup=new THREE.Group();scene.add(terrainGroup);const sceneryGroup=new THREE.Group();scene.add(sceneryGroup);let sceneryUnavailable=false;const markerGroup=new THREE.Group();scene.add(markerGroup);const routeGroup=new THREE.Group();scene.add(routeGroup);
 const innerGroup=new THREE.Group();scene.add(innerGroup);let innerMeta=null,innerPending=null,innerUnavailable=false,innerRequested=false,innerPose=null,innerAcquisition={sequence:0,status:'idle',terminal:false},innerLoadSequence=0;const innerLoadOperations=[];
 const connectedGroup=new THREE.Group(),sightlineGroup=new THREE.Group();scene.add(connectedGroup,sightlineGroup);let connectedMeta=null,connectedPending=null,connectedError=null,connectedPair=null,connectedRay=null;
 const innerCuts=new WeakMap();const comparisonNotice=document.createElement('p');comparisonNotice.className='inner-unavailable';comparisonNotice.hidden=true;comparisonNotice.setAttribute('role','status');viewport.append(comparisonNotice);
 const westernGroup=new THREE.Group();scene.add(westernGroup);let westernUnavailable=false;const finish=createSurfaceFinish(),closeDetail=createCloseDetail(),nature=createNatureFinish(westernMeta.bounds),contextGeometry=new WeakMap();
 const natureGroup=new THREE.Group();scene.add(natureGroup);let natureSupports=[],westGateApplied=false;
 const hasWesternSurface=()=>westernGroup.visible&&westernGroup.children.some(group=>group.children.some(mesh=>mesh.isMesh&&mesh.visible&&mesh.userData.surface));
 function clearNature(){for(const mesh of [...natureGroup.children]){natureGroup.remove(mesh);mesh.geometry.dispose();mesh.material.dispose();}natureGroup.visible=false;natureSupports=[];}
 function syncNature(active){nature.restore();clearNature();westGateApplied=false;if(!active||comparison!=='restored'||!state.drama||!$('#category-c').checked||!$('#surface-finish').checked)return;westGateApplied=hasWesternSurface();for(const group of [terrainGroup,westernGroup,innerGroup])group.traverseVisible(o=>nature.apply(o,westGateApplied));if($('#quality').value!=='light'){natureSupports=shrubSupports(triangleSampler(stationSurfaces()),state.exaggeration);if(natureSupports.length){natureGroup.add(makeShrubs(natureSupports));natureGroup.visible=true;}}}

 function syncWestern(active){
  nature.restore();
  const visible=active&&!westernUnavailable&&comparison==='restored'&&$('#category-c').checked;
  westernGroup.visible=visible;westernGroup.scale.y=state.exaggeration;
  westernGroup.traverse(o=>{if(o.isMesh)o.visible=o.userData.elementId!=='wb-building'||$('#western-building').checked;});
  const warning=$('#western-asset-status');warning.hidden=!active||!westernUnavailable;warning.textContent=warning.hidden?'':'西方3区域の追加GLBを読み込めませんでした。既存地形・西ノ丸景観と解説を利用できます。表示切替で再取得します。';
  if(currentModel)currentModel.traverse(o=>{if(!o.isMesh||o.userData.facilityId!=='nm-context')return;if(!contextGeometry.has(o)){const cut=contextOutsidePatch(o.geometry,westernMeta.bounds);contextGeometry.set(o,{base:o.geometry.index,cut:cut.index});}const pair=contextGeometry.get(o);o.geometry.setIndex(visible?pair.cut:pair.base);});
  const allowed=active&&comparison==='restored'&&state.drama;
  const enabled=allowed&&$('#surface-finish').checked,quality=$('#quality').value,shadows=enabled&&quality!=='light'&&(quality==='high'||viewport.clientWidth>=700);
  $('#surface-finish').disabled=!allowed;$('#quality').disabled=!allowed;
  renderer.shadowMap.enabled=shadows;light.castShadow=shadows;
  light.position.set(...(enabled?[-250,850,150]:[-1500,3000,-1500]));light.target.position.set(...(enabled?[-120,550,0]:[0,0,0]));light.intensity=enabled?2.6:2;ambient.intensity=enabled?1.35:2.1;
  for(const group of [terrainGroup,sceneryGroup,westernGroup,innerGroup,connectedGroup])group.traverse(o=>{finish.apply(o,enabled);closeDetail.apply(o,enabled&&quality!=='light');});
  const horizon=hasWesternSurface()?'#cdd9d1':'#cfdee1';
  scene.background=new THREE.Color(enabled?horizon:'#e2e9de');scene.fog=enabled?new THREE.Fog(horizon,220,1300):null;
 }
 const loader=new GLTFLoader(),models=new Map(),grids={regional,castle};let currentModel,routeLine;const intents=createIntentController();
 let comparison='restored';const hiddenFacilities=new Set();
 const gateFocusGroup=new THREE.Group();scene.add(gateFocusGroup);
 function gateParts(side,part){
  const western=westernGroup.children[0];
  const parts=western?.userData.westGateParts;
  const result=doorPartNodeNames(side,part).map(name=>parts?.get(name));
  if(result.some(value=>!value||value.bounds.isEmpty()))throw Error('C模型の対象部材が見つかりません');
  western.updateWorldMatrix(true,false);
  return result.map(value=>({...value,bounds:value.bounds.clone().applyMatrix4(western.matrixWorld)}));
 }
 function clearGateFocus(){
  for(const helper of [...gateFocusGroup.children]){
   helper.removeFromParent();helper.geometry.dispose();helper.material.dispose();
  }
 }
 const gateInspector=createWestGateDoorInspector({
  camera,controls,render:()=>{gateTrial.sync();render();},
  canInspect:()=>{
   if(!state.ready||renderFailed||state.station!=='ic-station-westgate'||state.view!=='reconstruction'||comparison!=='restored'||!westernGroup.visible||!innerGroup.visible)return false;
   let gateVisible=false;westernGroup.traverseVisible(o=>{if(o.isMesh&&o.userData.elementId==='wb-gate')gateVisible=true;});
   return gateVisible;
  },
  highlight:(side,part)=>{
   const parts=side===null?[]:gateParts(side,part);
   clearGateFocus();
   for(const {name,bounds} of parts){
    const helper=new THREE.Box3Helper(bounds,0xffd56c);
    helper.material.depthTest=false;helper.material.transparent=true;helper.material.opacity=.82;
    helper.renderOrder=20;helper.userData.gateNode=name;
    gateFocusGroup.add(helper);
   }
  },
  compare:()=>{
   const parts=['left','right'].flatMap(side=>[...gateParts(side,'leaf'),...gateParts(side,'postSide')]);
   const ground=parts[0].groundHeight;
   if(!Number.isFinite(ground)||!parts.every(o=>o.groundHeight===ground))throw Error('C模型に共通の支持基準高を確認できません');
   const comparison=westGateComparison(ground);
   for(const side of ['left','right']){
    const bounds=new THREE.Box3();
    for(const part of gateParts(side,'leaf'))bounds.union(part.bounds);
    const extent=bounds.getSize(new THREE.Vector3());
    comparison[side].extent=[extent.x,extent.z,extent.y/state.exaggeration];
    const [post]=gateParts(side,'postSide');
    const bottom=post.bounds.min.y/state.exaggeration;
    try{
     const localGround=sampleSurfaceHeight(stationSurfaces(),...comparison[side].postCenter,state.exaggeration);
     comparison[side].postGround={bottom,localGround,gap:bottom-localGround};
    }catch{comparison[side].postGround=null;}
   }
   return comparison;
  },
  target:(part,side)=>{
   const station=innerMeta?.stations.find(s=>s.id==='ic-station-westgate');
   if(!station)throw Error('西木戸口の観察地点が未読込です');
   if(Math.abs(camera.position.x-station.eye[0])>1e-3||Math.abs(camera.position.z+station.eye[1])>1e-3)throw Error('既存の西木戸口地点を選び直してください');
   supportedPose(station,stationSurfaces(),state.exaggeration,camera.position.y);
   const ground=sampleSurfaceHeight(stationSurfaces(),-191,-35,state.exaggeration);
   // Keep the established north/left sightlines unchanged.
   if(side==='left')return leftDoorDetailWorldTarget(ground,state.exaggeration,part);
   const parts=gateParts(side,part);
   const combined=new THREE.Box3();
   for(const piece of part==='board'?[parts[2]]:parts)combined.union(piece.bounds);
   return combined.getCenter(new THREE.Vector3()).toArray();
  }
 });
 const gateTrial=createWestGateD0Trial({scene,loader,render,url:westGateD0Asset,mount:$('#west-gate-door-inspection'),
  context:()=>{
   if(!state.ready||renderFailed||state.station!=='ic-station-westgate'||state.view!=='reconstruction'||comparison!=='restored'||!state.drama||walk?.active||!westernGroup.visible||!innerGroup.visible||!gateInspector.diagnostics().available||gateInspector.diagnostics().side!=='left')return null;
   const pieces=gateParts('left','leaf'),ground=pieces[0].groundHeight;
   if(!Number.isFinite(ground)||!pieces.every(p=>p.groundHeight===ground))return null;
   const left=westGateComparison(ground).left;
   return {east:left.boardCenter[0],north:left.boardCenter[1],angle:left.yawRadians,ground,scale:state.exaggeration};
  }
 });
 const modelFeatures=features.filter(f=>f.reconstruction&&!f.landscape);
 function setBaseExtent(){const view=state.view;$('#extent').textContent=view==='regional'?'広域 · 4 × 4 km':view==='study'?'断面教材 · 仮定配置 C':view==='reconstruction'?`西ノ丸候補 · ${comparison==='current'?'現況 A':'復元 C'} / 位置UNKNOWN`:'城域 · 1 × 1.1 km';}
 const cadSupportCache=createCadSupportCache();const partsGroup=new THREE.Group();scene.add(partsGroup);let partAsset=null,partError=null,partPosts=[],partPlacement=null;
 function clearPlacedParts(){$('#parts-detail').textContent='配置情報なし。現在の版の支持地表が確認されるまで寸法・接地値を表示しません。';for(const child of [...partsGroup.children]){partsGroup.remove(child);if(child!==cadPanel.asset?.group&&child.userData.stage3aMode!=='cad')disposePart(child);}partsGroup.visible=false;partPosts=[];partPlacement=null;}
 // Direct selections redraw; placement batches highlights into its caller's scene draw.
 function highlightPart(id,redraw=true){const asset=cadPanel.asset;if(asset)for(const p of asset.parts){const mesh=asset.group.getObjectByName(p.glb_node);if(!mesh)continue;for(const mat of (Array.isArray(mesh.material)?mesh.material:[mesh.material])){mat.emissive?.set(p.id===id?0xa83300:0x000000);mat.emissiveIntensity=p.id===id?.55:0;}}if(redraw)render();}
 function syncParts(){
  stopWalk();clearPlacedParts();partError=cadPanel.error;
  if(!currentModel||!state.landscape||state.view!=='reconstruction'||comparison!=='restored'||!$('#category-c').checked||!$('#parts-visible').checked){$('#parts-status').textContent='配置は「城内景観へ入る」の復元C表示で確認できます。部品・図面・根拠は下から閲覧できます。';return;}
  try{
   if(cadPanel.mode==='cad'){
    if(!cadPanel.asset)return;
    const placement={east:-20,north:0,yawDegrees:Number($('#parts-yaw').value),scale:1,embedDepth:0,groundOffset:0,placementId:'yamanaka-stage3a-palisade-01',castle:'yamanaka',area:'nishinomaru-comparison',category:'C'};
    scene.updateMatrixWorld(true);const result=placeCadPart(cadPanel.asset,placement,cadSupportCache.get(stationSurfaces()));result.group.userData.stage3aMode='cad';partsGroup.add(result.group);partPosts=result.posts;partPlacement=result.placement;partsGroup.visible=state.drama;
    $('#parts-status').textContent=state.drama?`CAD ${cadPanel.revision} · 配置C / 部品D · E=-20m N=0m · 実寸1倍固定。剛体のまま接地し柱の浮き・埋没を記録。`:'部品形状は試作DのためCのみ表示では非表示。C+Dで確認できます。';
    $('#parts-detail').textContent=JSON.stringify({revision:cadPanel.revision,placement:partPlacement,source:cadPanel.asset.source,posts:partPosts,historicalCertainty:'UNKNOWN',deformation:false},null,2);highlightPart(cadPanel.selected,false);
   }else{
    if(!partAsset)return;const placement={...partAsset.manifest.placement,yawDegrees:Number($('#parts-yaw').value),scale:Number($('#parts-size').value)};partPosts=supportPlan(partAsset.definition,placement,state.exaggeration,triangleSampler(stationSurfaces()));const legacy=buildPalisade(partAsset.definition,partPosts,placement);legacy.userData.stage3aMode='legacy';partsGroup.add(legacy);partsGroup.visible=true;partPlacement=placement;$('#parts-status').textContent=`旧v0比較のみ · ${partPosts.length}柱 · 高さ${2*placement.scale}m。CADではありません。`;$('#parts-detail').textContent=JSON.stringify({id:partAsset.manifest.id,commit:partAsset.manifest.commit,source:partAsset.manifest.sourceRefs,uncertainty:partAsset.manifest.uncertainty,posts:partPosts},null,2);
   }
   partError=null;
  }catch(e){clearPlacedParts();partError=e.message;$('#parts-status').textContent='部品配置停止：'+partError;}
 }
 for(const id of ['parts-visible','parts-yaw','parts-size'])$('#'+id).addEventListener('change',()=>{stopWalk();syncParts();render();});
 $('#parts-select').onclick=()=>{beginCameraIntent();leaveStation();$('#parts-detail').hidden=false;if(partsGroup.visible&&partPosts.length){const box=new THREE.Box3().setFromObject(partsGroup),p=box.getCenter(new THREE.Vector3());controls.target.copy(p);camera.position.set(p.x+8,p.y+4,p.z+10);controls.update();render();}};
 loadPart(import.meta.env.BASE_URL).then(a=>{if(renderFailed)return;partAsset=a;if(cadPanel.mode==='legacy'){syncParts();render();}}).catch(e=>{if(cadPanel.mode==='legacy'){partError=e.message;$('#parts-status').textContent='旧部品を利用できません：'+partError;}});
 function selectedModelVisibilityReason(id){
  const meshes=modelMeshDiagnostics().filter(m=>m.featureId===id);if(meshes.some(m=>m.effectiveVisible)&&meshes.every(m=>m.effectiveVisible||(m.featureId==='sc-vegetation'&&m.visibilityExclusion?.reason==='western-terrain-overlap'&&m.ancestors.every(a=>a.visible))))return '';
  const actions=[];if(!$('#category-c').checked)actions.push('「C 推定施設を表示」をオン');if(hiddenFacilities.has(id))actions.push('推定施設の表示欄で選択模型をオン');if(id==='wb-building'&&!$('#western-building').checked)actions.push('「C 西櫓の建物候補を表示」をオン');if(overviewDestination(id)==='connected'&&!$('#connected-visible').checked)actions.push('接続模型の表示をオン');
  return '選択模型は非表示です。詳細表示は未完了です。'+(actions.length?actions.join('、')+'にして、詳細ボタンから再試行してください。':'模型データと表示設定を確認してください。既存地形は利用できます。');
 }
 function syncLandscape(){
  const active=state.landscape&&state.view==='reconstruction';sceneryGroup.visible=active&&!sceneryUnavailable&&comparison==='restored'&&$('#category-c').checked;
  const assetWarning=$('#landscape-asset-status');assetWarning.hidden=!active||!sceneryUnavailable;assetWarning.textContent=assetWarning.hidden?'':'追加景観GLBを読み込めませんでした。現況A・既存C地形と解説は引き続き利用できます。木柵・門・植生・旗・人物の追加モデルは表示されません。表示切替で再取得を試みます。';
  sceneryGroup.scale.y=state.exaggeration;sceneryGroup.traverse(o=>{if(o.isMesh)o.visible=o.userData.evidenceCategory!=='D'||state.drama;});
  $('#landscape-toolbar').hidden=!active;document.body.dataset.landscape=String(active);
  if(active)$('#extent').textContent=comparison==='current'?'現況 A（1590年地表ではない）':sceneryUnavailable?'1590 C地形のみ（追加景観の読込失敗）':state.drama?'1590 C推定＋D創作（史実未確定）':'1590 C推定（史実未確定）';
  else setBaseExtent();
  // Update western visibility/scale and private geometry ownership before support queries.
  syncWestern(active);syncInner(active);gateInspector.sync();gateTrial.sync();syncConnected();syncParts();syncNature(active);sceneryGroup.traverse(o=>{if(o.isMesh&&o.userData.westernOverlap)o.visible=o.visible&&!westernGroup.visible;});
  $$('[data-landscape-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.landscapeMode===(comparison==='current'?'a':state.drama?'cd':'c'))));
  const f=features.find(f=>f.id===state.selected);$('#landscape-selection-status').textContent=f?.landscape?(comparison==='current'?'選択中の景観要素に現況Aの対応物はありません。解説を保持しています。':f.category==='D'&&!state.drama?'選択中のD要素は非表示です。創作の解説を保持しています。':f.id==='wb-building'&&!$('#western-building').checked?'選択中の建物候補は非表示です。推定の解説を保持しています。':'選択中：'+f.category+' '+f.name):'';if(active&&comparison==='restored'&&overviewDestination(state.selected)){const reason=selectedModelVisibilityReason(state.selected);if(reason)$('#landscape-selection-status').textContent=reason;else if(state.selected==='sc-vegetation'){const meshes=modelMeshDiagnostics().filter(m=>m.featureId===state.selected),excluded=meshes.filter(m=>m.visibilityExclusion);if(excluded.length)$('#landscape-selection-status').textContent+='。表示中の植生部品 '+meshes.filter(m=>m.effectiveVisible).length+' 群／重複除外 '+excluded.length+' 群。保存済み範囲に含まれる一部の旧植生は、新版西方地形と重なるため非表示です。樹木が新版地形に置き換わったという意味ではありません。';}}
 }
 function leaveStation(){gateInspector.cancel();stopWalk();state.station=null;connectedPair=null;syncConnected();innerPose=null;comparisonNotice.hidden=true;renderer.domElement.style.visibility='';$('#inner-location').textContent='現在地：未選択';$('#inner-comparison').textContent='';controls.enabled=true;camera.fov=38;camera.updateProjectionMatrix();syncNavigationControls();$('#station-status').textContent='低視点は定点観察。左右ドラッグ・矢印キーで周囲を見る。観察地点は史実の通行経路ではありません。';gateInspector.sync();gateTrial.sync();}
 function applyLayers(){stopWalk();if(state.view!=='reconstruction'){syncLandscape();return;}currentModel.children.forEach(ob=>{ob.visible=!(comparison==='restored'&&ob.userData.facilityId&&ob.userData.facilityId!=='nm-context'&&(!$('#category-c').checked||hiddenFacilities.has(ob.userData.facilityId)));});syncLandscape();}
 $('#facility-layers').replaceChildren(...modelFeatures.map(f=>{const label=document.createElement('label');label.className='check';const input=document.createElement('input');input.type='checkbox';input.checked=true;input.dataset.facility=f.id;input.onchange=()=>{if(input.checked)hiddenFacilities.delete(f.id);else hiddenFacilities.add(f.id);applyLayers();sectionExhibit?.sync();render();};label.append(input,document.createTextNode(`C ${f.shortLabel}`));return label;}));
 $('#category-c').onchange=()=>{applyLayers();sectionExhibit?.sync();render();};
 function restoreCurrentPresentation(){
  if(!currentModel||renderFailed)return;
  state.ready=true;$('#reconstruction-controls').hidden=state.view!=='reconstruction';syncLandscape();reportReady();sectionExhibit?.sync();
 }
 function beginIntent(){stopWalk();const intent=intents.begin();restoreCurrentPresentation();return intent;}
 function beginCameraIntent(){if(currentModel){const intent=intents.begin();if(!state.ready)restoreCurrentPresentation();return intent;}intents.adjustCamera();}
 async function runAction(action,message='表示操作に失敗しました。施設一覧から解説と出典は利用できます。'){
  const intent=beginIntent();try{return await action(intent);}catch(error){if(intent.isCurrent()&&!renderFailed)showError(message,error);return false;}
 }
 function displayedHeight(f){
  if(f.id.startsWith('ic-')&&innerGroup.children.length&&innerGroup.visible)return sampleSurfaceHeight(innerGroup.children.flatMap(g=>g.children).filter(o=>o.userData.surface),...f.local,state.exaggeration);
  if(f.id.startsWith('wb-')&&westernGroup.children.length&&westernGroup.visible)return sampleSurfaceHeight(westernGroup.children.flatMap(g=>g.children).filter(o=>o.userData.surface),...f.local,state.exaggeration);
  const meshes=state.view==='reconstruction'&&comparison==='restored'&&f.reconstruction&&!f.landscape?currentModel.children.filter(o=>o.userData.facilityId===f.id):currentModel.children;
  return sampleSurfaceHeight(meshes,...f.local,state.exaggeration);
 }
 $$('[data-compare]').forEach(b=>b.onclick=()=>runAction(intent=>setView('reconstruction',{reset:false,variant:b.dataset.compare,intent})));
 $$('[data-eye]').forEach(b=>b.onclick=()=>runAction(async intent=>{leaveStation();const f=features.find(x=>x.id===b.dataset.eye);if(!await setView('reconstruction',{reset:false,intent,selected:f.id})||!intent.canMoveCamera())return;const [e,n]=f.local,h=displayedHeight(f)*state.exaggeration;controls.target.set(e,h+1.6,-n);camera.position.set(e-12,h+7,-n+22);controls.update();render();}));
 const labels=new Map(),markers=[];
 const palette=[new THREE.Color('#466449'),new THREE.Color('#899d67'),new THREE.Color('#b3b580'),new THREE.Color('#d9d2a5')];
 function altitudeColor(h){const t=THREE.MathUtils.clamp((h-200)/620,0,1)*(palette.length-1),i=Math.min(Math.floor(t),palette.length-2);return palette[i].clone().lerp(palette[i+1],t-i);}
 function paint(){if(!currentModel)return;const paintKey=[state.view,state.mode,state.landscape,comparison].join(':');currentModel.traverse(ob=>{if(!ob.isMesh||ob.userData.paintKey===paintKey)return;const pos=ob.geometry.attributes.position,norm=ob.geometry.attributes.normal;const colors=new Float32Array(pos.count*3);for(let i=0;i<pos.count;i++){
   const h=pos.getY(i),slope=Math.acos(Math.min(1,Math.abs(norm.getY(i))))*180/Math.PI;
   let color=state.mode==='slope'?new THREE.Color('#c4cba0').lerp(new THREE.Color('#9b3b23'),Math.min(1,slope/60)):altitudeColor(h);
   if(ob.userData.evidenceCategory==='C'&&ob.name.includes('moat_study'))color=new THREE.Color('#af7652');
   if(state.view==='reconstruction'&&ob.userData.facilityId&&ob.userData.facilityId!=='nm-context')color=new THREE.Color({'nm-bailey':'#9ca46f','nm-moat':'#aa6b46','nm-rampart':'#b69a64','nm-passage':'#c7b289','nm-transition':'#78906c'}[ob.userData.facilityId]);
   if(state.landscape&&state.view==='reconstruction'&&comparison==='restored')color=landscapeColor(ob.userData.facilityId,pos.getX(i),h,pos.getZ(i),slope);
   if(state.mode==='contour'&&((h%50+50)%50)<2&&!(state.view==='reconstruction'&&ob.userData.facilityId))color.multiplyScalar(.45);
   colors.set([color.r,color.g,color.b],i*3);
  }ob.geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));ob.material.vertexColors=true;ob.material.needsUpdate=true;ob.userData.paintKey=paintKey;});
  const g=state.view==='regional'?regional:castle;
  $('#legend').innerHTML=state.mode==='slope'?'<span class="ramp" style="background:linear-gradient(90deg,#c4cba0,#9b3b23)"></span><span>0°</span><span>実地形の傾斜</span><span>60°以上</span>':`<span class="ramp"></span><span>低い</span><span>${Math.round(g.min)}–${Math.round(g.max)} m</span><span>高い${state.mode==='contour'?' / 50m帯':''}</span>`;
  if(['study','reconstruction'].includes(state.view)){const note=document.createElement('span');note.className='legend-exclusion';note.textContent=state.landscape?'C 地表・門・木柵・植生は推定。D 旗・人物は創作。標高色ではありません / B形状0':state.view==='study'?'茶色のC教材は標高・傾斜・等高帯の凡例対象外（固定色）':'復元Cは施設別固定色。標高・傾斜・等高帯の凡例対象外 / B形状0';$('#legend').append(note);}

 }
 async function getModel(view,variant){
  const file=view==='reconstruction'?(variant==='current'?'castle':'phase3i'):view==='study'?'moat-study':view==='phase3c'?'phase3i-inner':view;
  if(models.has(file))return models.get(file);
  const pending=loader.loadAsync(assetPath(`data/${file}.glb`)).then(gltf=>{if(file==='phase3b')return westGateLandscapeModel(gltf,westernMeta.bounds);if(['landscape','phase3c','phase3f-inner','phase3h-inner','phase3i-inner','phase3d'].includes(file))return landscapeModel(gltf,westernMeta.bounds);gltf.scene.updateMatrixWorld(true);const group=new THREE.Group();gltf.scene.traverse(ob=>{if(!ob.isMesh)return;const geo=ob.geometry.clone();geo.applyMatrix4(ob.matrixWorld);geo.computeVertexNormals();const mat=new THREE.MeshStandardMaterial({color:0xffffff,roughness:1,metalness:0,side:THREE.DoubleSide});const mesh=new THREE.Mesh(geo,mat);mesh.name=ob.name;mesh.userData={...ob.userData};group.add(mesh);});return group;});
  models.set(file,pending);try{return await pending;}catch(error){if(models.get(file)===pending)models.delete(file);throw error;}
 }
 sectionExhibit=createSectionExhibit({getModel,scene,render,context:()=>({ready:state.ready,view:state.view,comparison,exaggeration:state.exaggeration,failed:renderFailed,visible:currentModel?.children.filter(o=>o.visible).map(o=>o.userData.facilityId??o.name)??[]}),open:s=>runAction(async intent=>{leaveStation();if(!await setView('reconstruction',{reset:false,intent}))return;if(!intent.canMoveCamera())return;const e=(s.start[0]+s.end[0])/2,n=(s.start[1]+s.end[1])/2,h=sampleSurfaceHeight(currentModel.children,e,n,state.exaggeration)*state.exaggeration;controls.target.set(e,h,-n);camera.position.set(e-28,h+42,-n+45);controls.update();render();})});
 function render(){if(renderFailed||document.hidden)return;const r=viewport.getBoundingClientRect();if(r.width===0||r.height===0)return;syncConnected();renderer.render(scene,camera);updateLabels();updateScale();}
 function resize(){const r=viewport.getBoundingClientRect(),ratio=renderer.getPixelRatio(),width=Math.max(1,Math.floor(r.width*ratio))/ratio,height=Math.max(1,Math.floor(r.height*ratio))/ratio;renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();const active=state.landscape&&state.view==='reconstruction';syncWestern(active);if(active)syncNature(active);render();}
 const ro=new ResizeObserver(resize);ro.observe(viewport);controls.addEventListener('change',render);controls.addEventListener('start',()=>beginCameraIntent());const onVisibility=()=>{if(!document.hidden)render();};document.addEventListener('visibilitychange',onVisibility);teardownTerrain=()=>{gateTrial.dispose();gateInspector.cancel();castleOverview.dispose();walk?.dispose();cadSupportCache.clear();disposePart(partsGroup);nature.dispose();clearNature();closeDetail.dispose();sectionExhibit?.dispose();controls.dispose();ro.disconnect();document.removeEventListener('visibilitychange',onVisibility);renderer.dispose();};
 function fitTerrain(g){
  const direction=camera.position.clone().sub(controls.target).normalize();let distance=camera.position.distanceTo(controls.target);
  for(let i=0;i<15;i++){camera.position.copy(controls.target).addScaledVector(direction,distance);camera.lookAt(controls.target);camera.updateMatrixWorld();let fits=true;for(const x of [g.bounds[0],g.bounds[2]])for(const n of [g.bounds[1],g.bounds[3]])for(const h of [g.min,g.max]){const p=new THREE.Vector3(x,h*state.exaggeration,-n).project(camera);if(Math.abs(p.x)>.86||Math.abs(p.y)>.76||p.z>1)fits=false;}if(fits)break;distance*=1.12;}
 }
 function focusPreset(view=state.view){
  leaveStation();
  const v=state.exaggeration;
  if(view==='regional'){controls.target.set(0,480*v,0);camera.position.set(-2750,2500+480*v,2900);fitTerrain(regional);}
  else if(view==='reconstruction'){const f=features.find(f=>f.id==='nm-bailey'),h=(currentModel?displayedHeight(f):f.height)*v;controls.target.set(-20,h,0);camera.position.set(-115,h+95,115);}
  else if(view==='study'){const [e,n]=studyMeta.center,h=sampleHeight(castle,e,n)*v;controls.target.set(e,h,-n);camera.position.set(e-26,h+23,-n+30);}
  else{controls.target.set(150,500*v,100);camera.position.set(-760,1300+500*v,1100);fitTerrain(castle);}
  controls.update();render();
 }
 function select(id){state.selected=id;const f=features.find(f=>f.id===id);const h=f.reconstruction?f.height:sampleHeight(state.view==='regional'?regional:castle,...f.local);reading.select(id,h);syncLandscape();for(const [key,label]of labels)label.classList.toggle('active',key===id);$('#elevation').textContent=`${f.name} · 約${Math.round(h)} m`;render();}
 function chooseFeature(id){return runAction(async intent=>{const f=features.find(f=>f.id===id);select(id);if(f.id.startsWith('ic-')){await loadInner(intent);if(!intent.isCurrent())return;}if(f.landscape){await setView('reconstruction',{intent,reset:!state.landscape,selected:id,landscape:true});return;}if(f.reconstruction&&state.view!=='reconstruction')await setView('reconstruction',{intent,selected:id});else if(!currentModel)await setView('regional',{intent,selected:id});});}
 reading.setSelectionHandler(chooseFeature);
 features.filter(f=>!f.reconstruction).forEach((f,index)=>{
  const marker=new THREE.Mesh(new THREE.SphereGeometry(1,12,8),new THREE.MeshBasicMaterial({color:f.category==='D'?'#a56335':'#2e5741',depthTest:false}));marker.userData.featureId=f.id;marker.renderOrder=10;markerGroup.add(marker);markers.push(marker);
  const label=document.createElement('span');label.className='point-label';label.textContent=f.name;$('#point-labels').append(label);labels.set(f.id,label);
 });
 function placeMarkers(){const g=state.view==='regional'?regional:castle;for(const m of markers){const f=features.find(f=>f.id===m.userData.featureId);m.position.set(f.local[0],sampleHeight(g,...f.local)*state.exaggeration+(state.view==='regional'?25:state.view==='study'?2:12),-f.local[1]);}markerGroup.visible=state.features&&!['study','reconstruction'].includes(state.view);$('#point-labels').classList.toggle('hidden',!markerGroup.visible);}
 function updateLabels(){if(!markerGroup.visible)return;const r=viewport.getBoundingClientRect();const placed=[];const ordered=[...markers].sort((a,b)=>Number(b.userData.featureId===state.selected)-Number(a.userData.featureId===state.selected));for(const m of ordered){const index=features.findIndex(f=>f.id===m.userData.featureId),f=features[index],label=labels.get(f.id),selected=f.id===state.selected;label.textContent=selected?f.name:`0${index+1}`;const v=m.position.clone().project(camera);let visible=v.z>=-1&&v.z<=1&&Math.abs(v.x)<.86&&Math.abs(v.y)<.7;const x=(v.x*.5+.5)*r.width,y=(-v.y*.5+.5)*r.height-12;const w=selected?Math.min(180,f.name.length*11+16):26;const box={x:x-w/2,y:y-22,w,h:22};if(placed.some(p=>box.x<p.x+p.w+3&&box.x+box.w+3>p.x&&box.y<p.y+p.h+3&&box.y+box.h+3>p.y))visible=false;label.hidden=!visible;if(visible){label.style.left=`${x}px`;label.style.top=`${y+viewport.offsetTop}px`;placed.push(box);}const size=THREE.MathUtils.clamp(m.position.distanceTo(camera.position)*.006,1,35);m.scale.setScalar(size);}}
 let currentScale;
 function updateScale(){const r=viewport.getBoundingClientRect();currentScale=groundScale(camera,controls.target,r.width,r.height,Math.min(160,r.width*.4));$('#scale').textContent=`中心水平 ${currentScale.metres} m`;$('#scale').style.borderTop='1px solid #597456';$('#scale').style.width=`${currentScale.pixels}px`;$('#scale').style.whiteSpace='nowrap';}
 function makeRoute(){if(routeLine){routeGroup.remove(routeLine);routeLine.geometry.dispose();routeLine.material.dispose();}const pts=[];for(let i=0;i<=60;i++){const t=i/60,e=-1400+2800*t,n=-1400+2700*t;pts.push(new THREE.Vector3(e,sampleHeight(regional,e,n)*state.exaggeration+10,-n));}const geo=new THREE.BufferGeometry().setFromPoints(pts);routeLine=new THREE.Line(geo,new THREE.LineDashedMaterial({color:'#9c572d',dashSize:28,gapSize:20,depthTest:false}));routeLine.computeLineDistances();routeLine.renderOrder=9;routeGroup.add(routeLine);routeGroup.visible=state.route&&state.view==='regional';}
 function reportReady(){document.body.dataset.renderState='ready';$('#app-status').textContent=`表示準備完了 · ${state.view==='regional'?'国土地理院 DEM5A + 欠測部DEM10B / Web20m':state.view==='castle'?'国土地理院 DEM1A / Web5m':state.view==='reconstruction'?`西ノ丸候補 ${comparison==='current'?'現況A':'推定C'} / B形状0・位置UNKNOWN`:'資料を参考にした推定教材 / 平面位置UNKNOWN'} · 連続アニメーションなし`;}
 async function setView(view,{reset=true,variant=comparison,intent=beginIntent(),selected,landscape=state.landscape,drama=state.drama,overview=false}={}){
  if(!overview)castleOverview.deactivate(false);
  state.ready=false;gateTrial.sync();$('#reconstruction-controls').hidden=view!=='reconstruction';sectionExhibit?.sync();$('#app-status').textContent='地形を切り替えています…';let model,scenery;
  // Seed a usable pose before initial input; late data may attach without refocusing.
  if(!currentModel&&reset){resize();focusPreset(view);}
  let sceneryFailure=false,western=null,westernFailure=false;
  try{
   const sceneryRequest=landscape&&view==='reconstruction'
    ?getModel('landscape').then(group=>({group,failed:false}),()=>({group:null,failed:true}))
    :Promise.resolve({group:null,failed:false});
   const westernRequest=landscape&&view==='reconstruction'?getModel('phase3b').then(group=>({group,failed:false}),()=>({group:null,failed:true})):Promise.resolve({group:null,failed:false});
   const [base,optionalScenery,optionalWestern]=await Promise.all([getModel(view,variant),sceneryRequest,westernRequest]);
   model=base;scenery=optionalScenery.group;sceneryFailure=optionalScenery.failed;western=optionalWestern.group;westernFailure=optionalWestern.failed;
  }catch(error){if(!intent.isCurrent()||renderFailed)return false;throw error;}
  if(!intent.isCurrent()||renderFailed)return false;
  terrainGroup.clear();currentModel=model;terrainGroup.add(model);state.view=view;comparison=variant;state.landscape=landscape&&view==='reconstruction';state.drama=drama;sceneryUnavailable=sceneryFailure;sceneryGroup.clear();if(scenery)sceneryGroup.add(scenery);westernUnavailable=westernFailure;westernGroup.clear();if(western)westernGroup.add(western);if(reset)leaveStation();
  if(selected!==undefined)state.selected=selected;else if(view==='study')state.selected='west';else if(view==='reconstruction'&&!state.selected.startsWith('nm-')&&!features.find(f=>f.id===state.selected)?.landscape)state.selected='nm-bailey';
  terrainGroup.scale.y=state.exaggeration;paint();applyLayers();placeMarkers();makeRoute();$$('[data-compare]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.compare===comparison)));$('#reconstruction-controls').hidden=view!=='reconstruction';$$('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===view)));$('#study-note').hidden=view!=='study';$('#extent').textContent=view==='regional'?'広域 · 4 × 4 km':view==='study'?'断面教材 · 推定配置 C':view==='reconstruction'?`西ノ丸候補 · ${comparison==='current'?'現況 A':'復元 C'} / 位置UNKNOWN`:'城域 · 1 × 1.1 km';
  select(state.selected);if(reset&&intent.canMoveCamera())focusPreset(view);$('#loading')?.remove();state.ready=true;setRenderControls(true);$('#route-toggle').disabled=view!=='regional';reportReady();sectionExhibit?.sync();syncInnerNavigation();gateInspector.sync();gateTrial.sync();render();return true;
 }
 $$('[data-view]').forEach(b=>b.onclick=()=>runAction(intent=>setView(b.dataset.view,{intent})));
 $$('[data-mode]').forEach(b=>b.onclick=()=>{state.mode=b.dataset.mode;$$('[data-mode]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));nature.restore();paint();syncNature(state.landscape&&state.view==='reconstruction');render();});
 $('#exaggeration').onchange=()=>{stopWalk();intents.adjustCamera();state.exaggeration=$('#exaggeration').checked?2:1;terrainGroup.scale.y=state.exaggeration;syncLandscape();sectionExhibit?.sync();$('#height-mode').textContent=`標高倍率 ${state.exaggeration}×${state.exaggeration===2?'（誇張）':''}`;placeMarkers();makeRoute();focusPreset();};
 $('#features-toggle').onchange=()=>{state.features=$('#features-toggle').checked;placeMarkers();render();};$('#route-toggle').onchange=()=>{state.route=$('#route-toggle').checked;makeRoute();render();};
 $('#focus-feature').onclick=()=>runAction(async intent=>{leaveStation();const f=features.find(f=>f.id===state.selected);if(f.id==='route'){if(!await setView('regional',{intent}))return;state.route=true;$('#route-toggle').checked=true;makeRoute();render();return;}if(!await setView(f.reconstruction?'reconstruction':'castle',{reset:false,intent})||!intent.canMoveCamera())return;const [e,n]=f.local,h=displayedHeight(f)*state.exaggeration;controls.target.set(e,h,-n);camera.position.set(e-(f.reconstruction?35:230),h+(f.reconstruction?30:230),-n+(f.reconstruction?45:280));controls.update();render();});
 function zoom(f){if(state.station)return;beginCameraIntent();camera.position.sub(controls.target).multiplyScalar(f).add(controls.target);controls.update();render();}
 $('#zoom-in').onclick=()=>zoom(.8);$('#zoom-out').onclick=()=>zoom(1.25);$('#north').onclick=()=>{beginCameraIntent();leaveStation();const t=controls.target,d=camera.position.distanceTo(t);camera.position.set(t.x,t.y+d*.99,t.z+d*.1);controls.update();render();};
 $('#reset').onclick=()=>runAction(async intent=>{sectionExhibit?.reset();leaveStation();state.landscape=false;state.drama=true;$('#western-building').checked=true;$('#surface-finish').checked=true;$('#quality').value='balanced';state.exaggeration=1;state.mode='terrain';state.route=false;state.features=true;$('#exaggeration').checked=false;$('#route-toggle').checked=false;$('#features-toggle').checked=true;$('#height-mode').textContent='標高倍率 1×';$$('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode==='terrain')));state.selected='castle';hiddenFacilities.clear();$('#category-c').checked=true;$$('[data-facility]').forEach(el=>el.checked=true);if(currentModel){terrainGroup.scale.y=1;paint();applyLayers();placeMarkers();makeRoute();select('castle');focusPreset();}await setView('regional',{intent,variant:'restored'});});
 viewport.addEventListener('keydown',e=>{if(walk?.active)return;if(['+','=','-'].includes(e.key)){e.preventDefault();zoom(e.key==='-'?1.2:.83);}if(e.key.startsWith('Arrow')){e.preventDefault();beginCameraIntent();if(state.station){lookAround(e.key==='ArrowLeft'?-.12:e.key==='ArrowRight'?.12:0,e.key==='ArrowUp'?.08:e.key==='ArrowDown'?-.08:0);return;}const offset=camera.position.clone().sub(controls.target),s=new THREE.Spherical().setFromVector3(offset);if(e.key==='ArrowLeft')s.theta-=.12;if(e.key==='ArrowRight')s.theta+=.12;if(e.key==='ArrowUp')s.phi=Math.max(.06,s.phi-.12);if(e.key==='ArrowDown')s.phi=Math.min(Math.PI*.48,s.phi+.12);camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(s));controls.update();}});
 let pointerStart;
 renderer.domElement.addEventListener('pointerdown',e=>{pointerStart=[e.clientX,e.clientY];});
 renderer.domElement.addEventListener('pointerup',e=>{if(walk?.active)return;if(!pointerStart||Math.hypot(e.clientX-pointerStart[0],e.clientY-pointerStart[1])>8)return;pointerStart=null;if(!currentModel)return;const rect=renderer.domElement.getBoundingClientRect(),p=new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),ray=new THREE.Raycaster();ray.setFromCamera(p,camera);if(markerGroup.visible){const hits=ray.intersectObjects(markers);if(hits[0]){chooseFeature(hits[0].object.userData.featureId);return;}}const partHits=partsGroup.visible?ray.intersectObject(partsGroup,true):[];const groundHits=ray.intersectObjects(currentModel.children.filter(o=>o.visible),true);if(partHits[0]&&(!groundHits[0]||partHits[0].distance<groundHits[0].distance)){const p=cadPanel.asset?.parts.find(p=>p.glb_node===partHits[0].object.name);if(p)cadPanel.selectPart(p.id,'3d');$('#parts-detail').hidden=false;return;}const sceneryHits=ray.intersectObjects([sceneryGroup,westernGroup,innerGroup].filter(g=>g.visible).flatMap(g=>g.children.flatMap(c=>c.children)).filter(o=>o.visible),true);const hits=ray.intersectObjects(currentModel.children.filter(o=>o.visible),true);if(sceneryHits[0]&&(!hits[0]||sceneryHits[0].distance<hits[0].distance)){chooseFeature(sceneryHits[0].object.userData.elementId);return;}if(hits[0]?.object.userData.facilityId&&hits[0].object.userData.facilityId!=='nm-context'){chooseFeature(hits[0].object.userData.facilityId);return;}if(hits[0]){$('#elevation').textContent=`地表標高 約${Math.round(hits[0].point.y/state.exaggeration)} m${state.view==='study'?'（教材含む）':''}`;}});
 renderer.domElement.addEventListener('pointercancel',()=>{pointerStart=null;});
 renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();showError('3Dの描画接続が失われました。施設一覧から解説と出典は利用できます。3Dを再開する場合はページを再読込してください。',new Error('WebGL context lost'));});
 // Read-only diagnostics for reproducible QA. Tests exercise UI, not these setters.
 function modelMeshDiagnostics(){
  scene.updateMatrixWorld(true);const meshes=[];let replacementMeshCount=0;if(westernGroup.visible&&scene.visible)westernGroup.traverseVisible(o=>{if(o.isMesh&&o.geometry?.attributes.position?.count>0)replacementMeshCount++;});
  scene.traverse(o=>{if(!o.isMesh)return;const featureId=o.userData.elementId??o.userData.facilityId;if(!featureId||!overviewDestination(featureId))return;
   const ancestors=[];for(let p=o.parent;p;p=p.parent)ancestors.push({name:p.name,type:p.type,visible:p.visible});
   const b=new THREE.Box3().setFromObject(o);const visibilityExclusion=featureId==='sc-vegetation'&&o.userData.westernOverlap===true&&westernGroup.visible&&replacementMeshCount>0&&!o.visible?{reason:'western-terrain-overlap',sourceFlag:true,replacementGroupVisible:true,replacementMeshCount}:null;meshes.push({featureId,name:o.name,visible:o.visible,ancestors,visibilityExclusion,effectiveVisible:o.visible&&ancestors.every(p=>p.visible),category:o.userData.evidenceCategory??'C',positionCount:o.geometry?.attributes.position?.count??0,worldBounds:b.isEmpty()?null:[...b.min.toArray(),...b.max.toArray()]});});
  return meshes;
 }
 window.__terrainDiagnostics=()=>({westGateD0:gateTrial.diagnostics(),westGateDoor:{...gateInspector.diagnostics(),highlightNodes:gateFocusGroup.children.map(o=>o.userData.gateNode)},modelMeshes:modelMeshDiagnostics(),castleOverview:castleOverview.diagnostics(),phase3iModel:{version:"phase3i-v1",terrain:"data/phase3i.glb",inner:"data/phase3i-inner.glb"},nature:{westGateFinish:westGateApplied?WEST_GATE_FINISH:null,version:NATURE.version,category:'D',visible:natureGroup.visible,supports:natureSupports},parts:{...cadPanel.diagnostics(),supportCache:cadSupportCache.diagnostics(),visible:partsGroup.visible,error:partError,manifest:cadPanel.mode==='cad'?cadPanel.asset?.manifest:partAsset?.manifest,posts:partPosts,placement:partPlacement},phase3h:{baseline:'phase3h-v1',active:false},phase3f:{baseline:'phase3f-v1',active:false},phase3e:walk?.diagnostics(),phase3d:{loaded:Boolean(connectedMeta),error:connectedError,visible:connectedGroup.visible,ray:connectedRay,objects:connectedGroup.children.flatMap(g=>g.children).filter(o=>connectedGroup.visible&&o.visible).map(o=>({name:o.name,id:o.userData.elementId,category:o.userData.evidenceCategory}))},state:{...state},landscape:{visible:sceneryGroup.visible,scale:sceneryGroup.scale.y,objects:sceneryGroup.children.flatMap(g=>g.children).filter(o=>sceneryGroup.visible&&o.visible).map(o=>({id:o.userData.elementId,category:o.userData.evidenceCategory})),stations:landscapeMeta.stations},phase3c:{acquisition:{...innerAcquisition},operations:innerLoadOperations.map(o=>({...o})),dependencyUnavailable:westernUnavailable||westernGroup.children.length===0,visible:innerGroup.visible,unavailable:innerUnavailable,loaded:Boolean(innerMeta),pose:innerPose,stations:innerMeta?.stations??[],objects:innerGroup.children.flatMap(g=>g.children).filter(o=>innerGroup.visible&&o.visible).map(o=>({id:o.userData.elementId,category:o.userData.evidenceCategory,surface:Boolean(o.userData.surface)}))},phase3b:{visible:westernGroup.visible,unavailable:westernUnavailable,objects:westernGroup.children.flatMap(g=>g.children).filter(o=>westernGroup.visible&&o.visible).map(o=>({id:o.userData.elementId,category:o.userData.evidenceCategory,surface:Boolean(o.userData.surface)})),quality:$('#quality').value,finish:$('#surface-finish').checked,building:$('#western-building').checked,bounds:westernMeta.bounds,shadows:renderer.shadowMap.enabled},section:sectionExhibit?.diagnostics(),cameraFov:camera.fov,camera:camera.position.toArray(),target:controls.target.toArray(),scale:currentScale,triangles:renderer.info.render.triangles,drawCalls:renderer.info.render.calls,geometries:renderer.info.memory.geometries,modelBounds:currentModel?new THREE.Box3().setFromObject(currentModel).min.toArray().concat(new THREE.Box3().setFromObject(currentModel).max.toArray()):null,canvas:renderer.getSize(new THREE.Vector2()).toArray(),studyBounds:studyMeta.bounds,facilityScreen:modelFeatures.map(f=>({id:f.id,ndc:new THREE.Vector3(f.local[0],f.height*state.exaggeration,-f.local[1]).project(camera).toArray()})),reconstruction:{comparison,visible:currentModel?.children.filter(o=>o.visible).map(o=>o.userData.facilityId??o.name),hidden:[...hiddenFacilities]},markerScreen:markers.map(m=>({id:m.userData.featureId,ndc:m.position.clone().project(camera).toArray()}))});


 function syncInnerNavigation(){const stationIndex=innerMeta?.stations.findIndex(p=>p.id===state.station)??-1;$('#inner-previous').disabled=stationIndex<=0;$('#inner-next').disabled=stationIndex<0||stationIndex===innerMeta.stations.length-1;}
 function syncInner(active){
  innerGroup.visible=active&&comparison==='restored'&&$('#category-c').checked&&!innerUnavailable&&!westernUnavailable&&westernGroup.children.length>0&&Boolean(innerMeta)&&innerGroup.children.length>0;
  innerGroup.scale.y=state.exaggeration;
  if(innerMeta&&innerGroup.children.length&&!innerUnavailable)$('#inner-asset-status').textContent=westernUnavailable||!westernGroup.children.length?'城内の追加地形は接続先の西方地形が読み込めないため非表示です。現況・既存景観・解説は利用できます。景観の表示区分を切り替えて再取得してください。':'C 推定配置・形状。櫓建物・木柵は今回追加していません。地点間の歩行・史実の通行可否は未再現。見張台・土塁の現地立入案内ではありません。';
  for(const group of [terrainGroup,westernGroup])group.traverse(o=>{if(!o.isMesh||!innerMeta||!(o.userData.surface||o.userData.facilityId==='nm-transition'))return;if(!innerCuts.has(o)){const cut=contextOutsidePatch(o.geometry,innerMeta.bounds);innerCuts.set(o,{base:o.geometry.index,cut:cut.index});}const pair=innerCuts.get(o);o.geometry.setIndex(innerGroup.visible?pair.cut:pair.base);});
  innerGroup.traverse(o=>{if(o.isMesh)o.visible=(o.userData.elementId!=='ic-building'||$('#inner-building').checked)&&(o.userData.elementId!=='ic-fence'||$('#inner-fence').checked);});
  comparisonNotice.hidden=true;renderer.domElement.style.visibility='';
  syncInnerNavigation();
  if(innerPose&&state.station?.startsWith('ic-')){
   const p=innerMeta.stations.find(p=>p.id===state.station);
   try{supportedPose(p,stationSurfaces(),state.exaggeration,camera.position.y);$('#inner-comparison').textContent='同一視点で比較中。足場は表示中の実三角形面で確認。';}
   catch(e){const message=(comparison==='current'?'A現況':'C推定')+'：'+e.message;$('#inner-comparison').textContent=message;comparisonNotice.textContent='同一視点の比較は表示できません。地中潜り・浮いた足場を避けるため描画を止めています。地点を選び直すか、元の表示区分へ戻してください。';comparisonNotice.hidden=false;renderer.domElement.style.visibility='hidden';}
   $('#inner-location').textContent=`現在地：${p.name} / 観察対象：${features.find(f=>f.id===p.elementId)?.name??p.elementId} / 表示 ${comparison==='current'?'A 現況':state.drama?'C 推定＋D 外観演出':'C 推定'}`;
  }
 }
 function stationSurfaces(){
  const meshes=currentModel.children.filter(o=>o.visible);
  if(comparison==='restored')for(const group of [westernGroup,innerGroup])if(group.visible)group.traverse(o=>{if(o.isMesh&&o.visible&&o.userData.surface)meshes.push(o);});
  return meshes;
 }
 async function loadInner(intent){
  if(innerMeta&&innerGroup.children.length&&!innerUnavailable)return true;
  const operation={id:++innerLoadSequence,status:'pending',terminal:false};innerLoadOperations.push(operation);if(innerLoadOperations.length>32)innerLoadOperations.shift();
  innerRequested=true;$('#inner-asset-status').textContent='城内観察の追加データを読み込んでいます。既存の表示は操作できます。';
  if(!innerPending){const acquisition=innerAcquisition={sequence:innerAcquisition.sequence+1,status:'pending',terminal:false};innerPending=Promise.all([innerReadingMeta??json(assetPath('data/phase3c.json')).then(refinedInnerMetadata),getModel('phase3c')]).then(value=>{acquisition.status='acquired';acquisition.terminal=true;return value;},error=>{acquisition.status='failed';acquisition.terminal=true;throw error;});}
  const pending=innerPending;
  try{
   const [meta,model]=await pending;
   if(renderFailed||!intent.isCurrent()){operation.status=renderFailed?'disposed':'stale-discarded';return false;}
   innerMeta=meta;innerUnavailable=false;for(const [id,selector]of [['ic-building','#inner-building'],['ic-fence','#inner-fence']])$(selector).closest('label').hidden=!meta.elements.some(f=>f.id===id);innerGroup.clear();innerGroup.add(model);reading.addFeatures(meta.elements);
   $('#inner-stations').replaceChildren(...meta.stations.map((p,i)=>{const b=document.createElement('button');b.dataset.innerStation=p.id;b.textContent=`${i+1}. ${p.name}`;b.onclick=()=>enterInnerStation(p.id);return b;}));
   $('#inner-asset-status').textContent='C 推定配置・形状。櫓建物・木柵は今回追加していません。地点間の歩行・史実の通行可否は未再現。見張台・土塁の現地立入案内ではありません。';$('#inner-load').textContent='城内観察を再表示';
   // Only the owning operation may attach cached geometry or change the live scene.
   syncLandscape();render();operation.status='attached';return true;
  }catch(e){operation.status=renderFailed?'disposed':intent.isCurrent()?'failed':'stale-discarded';if(!renderFailed&&intent.isCurrent()){innerUnavailable=true;$('#inner-asset-status').textContent='城内観察の追加データを読み込めませんでした。既存の地形・景観・説明は利用できます。「城内観察を読み込む」で再試行できます。';$('#inner-load').textContent='城内観察を読み込む';syncLandscape();render();}return false;}
  finally{operation.terminal=true;if(innerPending===pending)innerPending=null;}
 }
 async function enterInnerStation(id){return runAction(async intent=>{
  if(!await loadInner(intent)||!intent.isCurrent())return;
  if(!await setView('reconstruction',{intent,reset:false,landscape:true})||!intent.canMoveCamera())return;
  const p=innerMeta.stations.find(s=>s.id===id);if(!p)return;
  if(comparison==='restored'&&!innerGroup.visible){$('#inner-comparison').textContent='観察不可：接続先の西方地形を読み込めないため、城内の追加地形は非表示です。既存の観察地点は利用できます。';return;}
  let pose;try{pose=supportedPose(p,stationSurfaces(),state.exaggeration);}catch(e){$('#inner-comparison').textContent='観察不可：支持する地表データがありません。補間せず停止しました。';return;}
  gateInspector.cancel();state.station=p.id;connectedPair=DEFENCE_PAIRS.find(pair=>pair.attacker===p.id||pair.defender===p.id)??null;innerPose={...pose,id:p.id,category:comparison==='current'?'A':'C'};controls.enabled=false;camera.fov=p.fov??60;camera.updateProjectionMatrix();camera.position.fromArray(pose.eye);controls.target.fromArray(pose.target);camera.lookAt(controls.target);syncNavigationControls();select(p.elementId);
  $('#inner-direction').textContent=p.direction??p.description??'地表の高低差と、土塁によって隠れる方向を見比べてください。';
  $('#station-status').textContent=p.name+'：表示中の実三角形面＋1.7mの静止観察。ドラッグ・矢印キーで見回す。自由歩行なし。';
  $$('[data-inner-station]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.innerStation===id)));const i=innerMeta.stations.indexOf(p);$('#inner-previous').disabled=i===0;$('#inner-next').disabled=i===innerMeta.stations.length-1;gateInspector.sync();render();
 });}

 function syncConnected(){
  castleOverview.sync();
  if(connectedPair&&![connectedPair.attacker,connectedPair.defender].includes(state.station))connectedPair=null;
  connectedGroup.visible=Boolean(connectedMeta)&&innerGroup.visible&&$('#connected-visible').checked;
  connectedGroup.scale.y=state.exaggeration;
  for(const line of [...sightlineGroup.children]){sightlineGroup.remove(line);line.geometry.dispose();line.material.dispose();}
  connectedRay=null;
  if(!connectedGroup.visible||!connectedPair||!state.station||!$('#connected-rays').checked){
   $('#connected-ray-result').textContent='視線表示は停止中。模型上の一点との交差であり、射程・戦闘力を示しません。';return;
  }
  try{
   scene.updateMatrixWorld(true);
   const [e,n]=connectedPair.target,height=sampleSurfaceHeight(stationSurfaces(),e,n,state.exaggeration)*state.exaggeration;
   if(!Number.isFinite(height))throw Error('target surface unavailable');
   const start=camera.position.clone(),end=new THREE.Vector3(e,height+.2,-n),distance=start.distanceTo(end);
   const ray=new THREE.Raycaster(start,end.clone().sub(start).normalize(),.03,Math.max(.03,distance-.03));
   const meshes=[];for(const group of [terrainGroup,sceneryGroup,westernGroup,innerGroup,connectedGroup])if(group.visible)group.traverseVisible(o=>{if(o.isMesh)meshes.push(o);});
   const hit=ray.intersectObjects(meshes,false)[0];
   connectedRay={pair:connectedPair.id,station:state.station,start:start.toArray(),end:end.toArray(),distance,blocked:Boolean(hit),hit:hit?{name:hit.object.name,id:hit.object.userData.elementId??hit.object.userData.facilityId,distance:hit.distance,point:hit.point.toArray()}:null};
   sightlineGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([start,end]),new THREE.LineBasicMaterial({color:hit?0xd85b40:0x24844d,depthTest:true})));
   $('#connected-ray-result').textContent=hit?'この模型では対象点の手前に地形・構造物が交差します。史実の射程・勝敗の証明ではありません。':'この模型では対象点まで遮蔽物を検出しません。史実の見通しを保証しません。';
  }catch(error){connectedRay={status:'UNKNOWN',reason:String(error)};$('#connected-ray-result').textContent='視線の交差を確認できませんでした。UNKNOWNとして扱います。';}
 }
 async function loadConnected(intent){
  if(connectedMeta)return true;
  $('#connected-status').textContent='接続候補を読込み中。現在の視点・表示区分は維持します。';connectedError=null;
  let pending;try{
   if(!await loadInner(intent)){if(!intent.isCurrent())return false;throw Error('城内地形が利用できません');}
   pending=connectedPending??=Promise.all([json(assetPath('data/phase3d.json')).then(validateConnectedMetadata),getModel('phase3d')]);
   const [meta,model]=await pending;
   if(renderFailed||!intent.isCurrent())return false;
   connectedMeta=meta;connectedGroup.clear();connectedGroup.add(model);reading.addFeatures(meta.elements);
   $('#connected-status').textContent='C 推定門・柵候補。位置・構法・寸法は未確定。既存地形を変えずに接続関係を観察します。';
   syncLandscape();render();return true;
  }catch(error){if(renderFailed||!intent.isCurrent())return false;connectedError=String(error);$('#connected-status').textContent='接続候補を読込めません。既存展示は利用可能です。同じボタンで再試行できます。';syncConnected();return false;}
  finally{if(pending&&connectedPending===pending)connectedPending=null;}
 }
 $('#connected-load').onclick=()=>runAction(intent=>loadConnected(intent));
 for(const selector of ['#connected-visible','#connected-rays'])$(selector).onchange=()=>{syncConnected();render();};
 $$('[data-defence-pair]').forEach(b=>b.onclick=async()=>{const pair=DEFENCE_PAIRS.find(p=>p.id===b.dataset.defencePair);await enterInnerStation(pair[b.dataset.side]);syncConnected();render();});

 $('#inner-load').onclick=()=>runAction(intent=>loadInner(intent));
 for(const selector of ['#inner-building','#inner-fence'])$(selector).onchange=()=>{syncLandscape();render();};
 for(const [selector,step]of [['#inner-previous',-1],['#inner-next',1]])$(selector).onclick=()=>{const i=innerMeta?.stations.findIndex(p=>p.id===state.station)??-1,p=innerMeta?.stations[i+step];if(p)enterInnerStation(p.id);};
 async function enterLandscape({variant='restored',drama=state.drama,reset=false}={}){return runAction(intent=>setView('reconstruction',{intent,reset,variant,landscape:true,drama}));}
 $('#landscape-enter').onclick=async()=>{if(await enterLandscape({reset:true,drama:true}))viewport.scrollIntoView({block:'center',behavior:'instant'});};
 $$('[data-landscape-mode]').forEach(b=>b.onclick=()=>enterLandscape({variant:b.dataset.landscapeMode==='a'?'current':'restored',drama:b.dataset.landscapeMode==='c'?false:b.dataset.landscapeMode==='cd'?true:state.drama}));
 $('#landscape-overview').onclick=()=>{beginCameraIntent();focusPreset('reconstruction');};
 for(const selector of ['#western-building','#surface-finish','#quality'])$(selector).onchange=()=>{syncLandscape();render();};
 $$('[data-western-overview]').forEach(b=>b.onclick=()=>runAction(async intent=>{
  if(!await setView('reconstruction',{intent,reset:false,landscape:true})||!intent.canMoveCamera())return;
  leaveStation();const f=features.find(f=>f.id===b.dataset.westernOverview),[e,n]=f.local,h=f.height*state.exaggeration;
  select(f.id);controls.target.set(e,h-1,-n);camera.position.set(e-38,h+38,-n+48);controls.update();render();
 }));
 function lookAround(yaw,pitch){const v=controls.target.clone().sub(camera.position),sp=new THREE.Spherical().setFromVector3(v);sp.theta+=yaw;sp.phi=THREE.MathUtils.clamp(sp.phi+pitch,.25,Math.PI-.25);controls.target.copy(camera.position).add(new THREE.Vector3().setFromSpherical(sp));camera.lookAt(controls.target);render();}
 $$('[data-station]').forEach(b=>b.onclick=()=>runAction(async intent=>{
  if(!await setView('reconstruction',{intent,reset:false,landscape:true}))return;
  const [a,c]=await Promise.all([getModel('reconstruction','current'),getModel('reconstruction','restored')]);if(!intent.canMoveCamera())return;
  const p=[...landscapeMeta.stations,...westernMeta.stations].find(x=>x.id===b.dataset.station),[e,n]=p.eye;
  const heights=[a,c].flatMap(m=>{try{return [sampleSurfaceHeight(m.children,e,n,m===currentModel?state.exaggeration:1)];}catch{return [];}});
  if(westernMeta.stations.includes(p)&&westernGroup.children.length&&!westernUnavailable)heights.push(sampleSurfaceHeight(westernGroup.children.flatMap(g=>g.children).filter(o=>o.userData.surface),e,n,state.exaggeration));
  const y=Math.max(...heights)*state.exaggeration+1.7;state.station=p.id;controls.enabled=false;camera.fov=p.fov??38;camera.updateProjectionMatrix();syncNavigationControls();if(p.elementId)select(p.elementId);
  camera.position.set(e,y,-n);controls.target.set(p.look[0],y-p.lookDown,-p.look[1]);camera.lookAt(controls.target);
  // Committing any fixed station changes D0 eligibility, even without an element selection.
  gateTrial.sync();
  $('#station-status').textContent=p.name+'：固定観察、足場はA/Cの高い方＋1.7m。左右ドラッグ・矢印で周囲を見る。自由歩行なし。史実の経路ではありません。';render();
 }));
 let lookPointer;
 renderer.domElement.addEventListener('pointerdown',e=>{if(state.station)lookPointer=[e.clientX,e.clientY];});
 renderer.domElement.addEventListener('pointermove',e=>{if(!state.station||!lookPointer)return;const [x,y]=lookPointer;lookPointer=[e.clientX,e.clientY];lookAround(-(e.clientX-x)*.005,-(e.clientY-y)*.005);});
 for(const event of ['pointerup','pointercancel','pointerleave'])renderer.domElement.addEventListener(event,()=>lookPointer=null);

 function stopWalk(){if(!walk?.active)return;walk.stop();camera.fov=38;camera.updateProjectionMatrix();controls.enabled=true;$('#walk-exit').disabled=true;$('#walk-status').textContent='歩行を停止。この位置で通常観察に戻りました。';if(!renderFailed)reportReady();syncNavigationControls();}
 function walkObstacles(){const out=[];for(const g of [sceneryGroup,westernGroup,innerGroup,connectedGroup,partsGroup])if(g.visible)g.traverseVisible(o=>{if(o.isMesh&&!o.userData.surface&&(o.userData.evidenceCategory==='C'||g===partsGroup)&&!['leaf','cloth','skin'].includes(o.userData.materialRole))out.push(o);});return out;}
 walk=createWalkInput({viewport,canvas:renderer.domElement,camera,target:controls.target,render,onExit:()=>{stopWalk();focusPreset('reconstruction');},status:$('#walk-status')});
 async function startWalk(){return runAction(async intent=>{
  if(!await loadInner(intent)||!await loadConnected(intent)||!intent.isCurrent()){ $('#walk-status').textContent='歩行を開始できません。地形と障害物を読み込んで再試行してください。';return;}
  if(!await setView('reconstruction',{intent,reset:false,landscape:true,variant:'restored'})||!intent.canMoveCamera())return;
  const p=innerMeta.stations.find(p=>p.id===state.station)??innerMeta.stations[0];
  leaveStation();scene.updateMatrixWorld(true);const world=createWalkWorld(stationSurfaces(),walkObstacles()),hit=world.check(p.eye[0],-p.eye[1]);
  if(!hit.ok){$('#walk-status').textContent='この観察地点は歩行開始不可：'+hit.reason+'。案内の西ノ丸を選んでください。';return;}
  camera.fov=65;camera.updateProjectionMatrix();camera.position.set(p.eye[0],hit.hit.height+WALK.eyeHeight,-p.eye[1]);controls.target.set(p.look[0],camera.position.y,-p.look[1]);camera.lookAt(controls.target);controls.enabled=false;
  walk.start(world,[p.eye[0],hit.hit.height,-p.eye[1]]);$('#app-status').textContent='自由歩行中 · C推定模型 · 入力中だけ描画更新 · 実際の史跡の安全案内ではありません';$('#walk-exit').disabled=false;syncNavigationControls();mapHelp.textContent='自由歩行：WASD/方向キーで移動、ドラッグで見回す。Q/Eで左右を見る。Escapeで終了。';viewport.setAttribute('aria-label','城内自由歩行。WASDと方向キーで移動、QとEで見回す。Escapeで終了。');viewport.scrollIntoView({block:'center',behavior:'instant'});render();
 });}
 $('#walk-start').onclick=startWalk;$('#walk-exit').onclick=()=>{stopWalk();focusPreset('reconstruction');};$('#walk-stop-overlay').onclick=$('#walk-exit').onclick;
 $('#walk-input').onchange=()=>{viewport.focus({preventScroll:true});$('#walk-status').textContent=walk.active?($('#walk-input').value==='touch'?'画面ボタンを押して移動、画面をスワイプして見回す。':'WASD/方向キーで移動、ドラッグ/Q/Eで見回す。'):'歩行を開始して操作してください。';};
 const guideNames=['西ノ丸','見張台','土橋','虎口外側','虎口内側','西櫓','西木戸口','西櫓堀'];
 GUIDE_IDS.forEach((id,i)=>{const b=document.createElement('button');b.dataset.explorationStation=id;b.textContent=`${i+1}. ${guideNames[i]}`;b.onclick=async()=>{await enterInnerStation(id);if(state.station!==id)return;const p=innerMeta.stations.find(s=>s.id===id);$('#exploration-description').textContent=`${i+1}/8 ${guideNames[i]}：${p.direction} 地点移動（連続歩行ではありません）。地形C・位置/構法UNKNOWN。出典と仮定は施設解説へ。`;};$('#exploration-guide').append(b);});
 // Changes in collision geometry end walking before any old frame can run.
 for(const selector of ['#western-building','#inner-building','#inner-fence','#connected-visible','#surface-finish','#quality'])$(selector).addEventListener('change',stopWalk,{capture:true});
 cadPanel.bind(()=>{if(renderFailed)return;stopWalk();syncParts();render();},highlightPart);
 castleOverview.attach({cancel:()=>beginIntent(),destination:item=>{const feature=features.find(f=>f.id===item.featureId);return {available:Boolean(overviewDestination(item.featureId)&&item.center&&covered(item.center,castle)),name:feature?.name??item.name,reason:overviewDestination(item.featureId)?'既存の詳細画面の地形範囲外です。':'対応する詳細画面がありません。'};},capture:()=>({view:state.view,landscape:state.landscape,drama:state.drama,selected:state.selected,variant:comparison,camera:camera.position.toArray(),target:controls.target.toArray(),fov:camera.fov}),restore:saved=>runAction(async intent=>{leaveStation();if(!await setView(saved.view,{intent,reset:false,landscape:saved.landscape,drama:saved.drama,selected:saved.selected,variant:saved.variant})||!intent.canMoveCamera())return;camera.position.fromArray(saved.camera);controls.target.fromArray(saved.target);camera.fov=saved.fov;camera.updateProjectionMatrix();controls.update();render();}),walk:startWalk,scene,camera,viewport,originalLabels:$('#point-labels'),terrain:terrainGroup,grid:regional,context:()=>state,render,open:()=>runAction(intent=>setView('regional',{intent,landscape:false,overview:true})),detail:item=>runAction(async intent=>{const id=item.featureId,route=overviewDestination(id);if(!route||!covered(item.center,castle))return false;if(route==='inner'&&!await loadInner(intent))return false;if(route==='connected'&&!await loadConnected(intent))return false;if(!intent.isCurrent()||!features.some(f=>f.id===id))return false;const presentation=overviewPresentation(features.find(f=>f.id===id));if(!presentation)return false;if(!await setView('reconstruction',{intent,landscape:true,selected:id,...presentation}))return false;if(!intent.isCurrent()||!intent.canMoveCamera())return false;if(modelMeshDiagnostics().some(m=>m.featureId===id&&m.category==='D')&&!state.drama){state.drama=true;syncLandscape();}const[e,n]=localPoint(item.center),h=sampleHeight(castle,e,n)*state.exaggeration;controls.target.set(e,h,-n);camera.position.set(e-60,h+65,-n+80);controls.update();render();const reason=selectedModelVisibilityReason(id);if(reason){$('#landscape-selection-status').textContent=reason;return false;}return true;}),focus:p=>{if(!covered(p,regional))return;beginCameraIntent();const [e,n]=localPoint(p);const h=sampleHeight(regional,e,n)*state.exaggeration;controls.target.set(e,h,-n);camera.position.set(e-230,h+300,-n+300);controls.update();render();}});
 await setView('regional');resize();
}
