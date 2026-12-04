import * as THREE from 'three';
const labels = {
 BASE:'D3基準：追加なし',
 C1:'C1：門の両側を中心に確認',
 C2:'C2：斜面側まで連ねる比較',
 C3:'C3：短い区画だけの比較',
 D1:'木戸D1：城外の進入路側',
 D2:'木戸D2：門前平場付近',
 D3:'木戸D3：城内側',
 D4:'木戸D4：木柵の連続部'
};
const el=id=>document.getElementById(id);
export async function createExhibit({loader,bytes,decode,diagnostics,onChange}){
 const manifest=decode(await bytes('defense/assets.json'));
 if(manifest.sourceD3.sha256!=='891c238cce865b25c3ed08452099c57d3ec1fbf12b813a185f73c74222200634')throw Error('展示用D3版不一致');
 const variants=new Map(), bounds=new Map();
 for(const [key, row] of Object.entries(manifest.models)){
   if(!/^[CD][1-4]$/.test(key)) throw Error('未定義の配置 '+key);
   const glm=await loader.parseAsync(await bytes('defense/'+key+'.glb',row),'');
   glm.scene.name='heritage-'+key;
   let meshes=[];
   glm.scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
   if(!meshes.length)throw Error('配置 '+key+' にメッシュがない');
   if(key.startsWith('D')&&!meshes.some(o=>/door|_GATE_|wooden-gate|mokudo|木戸/i.test(o.name))) {
     if(row.doorOnly!==true)throw Error('柵と木戸の属性を識別できない');
   }
   bounds.set(key,new THREE.Box3().setFromObject(glm.scene));
   variants.set(key,glm.scene);
 }
 const choice=el('defense-option'), fence=el('defense-fence-visible'), door=el('defense-door-visible'), caption=el('defense-caption');
 choice.replaceChildren(new Option(labels.BASE,'BASE'),...[...variants.keys()].map(k=>new Option((k===manifest.adopted?'採用案 · ':'')+labels[k],k)));
 choice.value=variants.has(manifest.adopted)?manifest.adopted:'BASE';
 for(const e of [choice,fence,door])e.addEventListener('change',onChange);
 function enabled(k,t){return ['D4200','D2'].includes(k)&&t==='D3'}
 function apply(shapes,k,t,oldFence){
   const active=enabled(k,t)&&oldFence==='none';
   for(const x of [choice,fence,door])x.disabled=!active;
   const code=choice.value;
   const scene=variants.get(code);
   let meshes=0, doors=0;
   if(active&&scene){
     scene.traverse(o=>{
       if(!o.isMesh)return;
       const isDoor=code.startsWith('D')&&(manifest.models[code].doorOnly||/door|_GATE_|wooden-gate|mokudo|木戸/i.test(o.name));
       o.visible=isDoor?door.checked:fence.checked;
       if(o.visible){meshes++;if(isDoor)doors++}
     });
     shapes.add(scene);
   }
   caption.textContent=!active?'固定D3とD4200／D2をご使用ください。旧「柵の試し置き」は「なし」にします。':
     (manifest.notes[code]??(code==='BASE'?'旧D3との比較。追加の展示部材を表示しません。':'原寸で試し置いた参考配置。'))+' 地形の改変なし。簡易木戸は固定姿勢、史実・構造安全性は未確定。';
   diagnostics.defense={active,option:code,fence:fence.checked,door:door.checked,meshes,doors};
 }
 function camera(mode){
    const b=bounds.get(choice.value)||bounds.get(manifest.adopted);
    if(mode==='fence-near')return [[-5.2,2.3,4.2],[-.5,.95,1.6]];
    const q=b?.getCenter(new THREE.Vector3())??new THREE.Vector3(-.2,.6,3.2);
    // Fixed comparison framing; show a nearby terrain edge, not the entire road.
    const corner=b?.max??q;
    const target=[corner.x-.6,q.y-.1,corner.z-.65];
    return [[target[0]-4,target[1]+2.8,target[2]+4],target];
 }
 return {apply,enabled,camera};
}
