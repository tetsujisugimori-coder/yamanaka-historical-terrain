'use strict';
const root='https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/';
const chapters={
 view:['3D城郭体験','全景・曲輪・低視点を切り替えます。比較ボタンはカメラを動かしません。',[['西側一望の制作記録',root+'issues/94']]],
 architecture:['城郭建築','門、櫓、木柵の参考配置です。歴史的な構法と模型上の接続は別々に評価します。',[['公開候補 #92',root+'pull/92'],['西櫓の部品台帳','https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/93']]],
 earthwork:['城郭土木','現況Aは比較基準です。参考Cおよび局所造成と区別します。堀・土塁・切岸は一律に平滑化しません。',[['切土・盛土・排水の研究 #89',root+'issues/89']]],
 sources:['歴史・史料','史料の記述、現況の観測、模型の推定を分けています。史料だけで配置・寸法を確定しません。',[['山中城に関する史料と注意事項',root+'issues/94#issuecomment-7500530857'],['三島市：発掘・整備の経過','https://www.city.mishima.shizuoka.jp/page/1301.html'],['三島市：現地案内図（PDF）','https://www.city.mishima.shizuoka.jp/uploaded/attachment/1069.pdf'],['三島市：現代の再整備','https://www.city.mishima.shizuoka.jp/page/2118.html'],['浅野文庫：後世の山中城絵図','https://www.library.city.hiroshima.jp/hiroshima/webgallery/kojo.html'],['山中城合戦・特別研究（Atlas）','https://github.com/tetsujisugimori-coder/historical-source-atlas/issues/82'],['Historical Source Atlas：北条五代記','https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/']]],
 research:['制作・研究ノート','検証版は本番公開物ではありません。接合・支持・排水の未確定箇所を残し、比較できるようにしています。',[['城域R6・観察点と地点関係（JSON）','./features-r6.json'],['小物需要（JSON）','../notes/prop-demand.json'],['R3の固定版と測定',root+'issues/94#issuecomment-7518917277']]],
 history:['山中城合戦','この試作は地形を観察するものです。合戦の時間表示は構想であり、本版では動かしません。',[['史料と根拠の案内',root+'issues/94#issuecomment-7500530857']]]
};
const locations={
 all:'門・櫓・西ノ丸の位置を見渡せます。R3由来の矩形接合は未受入です。',
 gate:'門・木柵・B1/R5階段・部分石張り排水を比べます。',
 stairs:'踏面が見える局所切土は比較用です。下面支持や排水出口は確定していません。',
 tower:'屋根と下階入口の参考模型です。未供給の外壁・内部梯子等を正式採用品として扱いません。',
 west:'西ノ丸の位置を確認します。49段案は採用していません。',
 moat:'障子堀と土塁を観察できます。接合試験を防御地形全体へ適用していません。',
 whole:'現況地表を共通座標で眺めます。ラベル・関係線は案内の目安で、史跡の境界や戦国期の道筋ではありません。',
 honmaru:'周辺斜面・曲輪を観察する第1次試作です。根拠のない天守や御殿は配置しません。',
 ninomaru:'二ノ丸（北条丸）周辺の地表と斜面。第12期・第13次調査の対応点、虎口の輪郭、橋位置は座標化前のため表示していません。',
 'nino-low':'斜面を近くから観察する視点です。観察点は歴史的な移動経路ではありません。',
 'bridge-study':'市教委資料に土橋と犬走り。簡単な架橋は推定、現代の本丸西橋は保存整備。A/B/Cの橋台・寸法・通行性は未確認。',
 'stair-study':'踏面の貫入、下面支持、側溝への流入と放流を別判定。数値と平面・断面は付属造成資料。',
 'grade-study':'接合の段差と造成で意図的に残す段差を区別。石材は局部の考え方の試験で、石垣の復元ではありません。',
 seam:'広域接合ではなく、局所を取り出した比較です。試験後に見える連続性を全城へ外挿しません。'
};
const panel=document.querySelector('#notes-panel'),open=document.querySelector('#notes-toggle'),close=document.querySelector('#notes-close'),select=document.querySelector('#region');
function render(){
 const [title,body,links]=chapters[select.value];
 document.querySelector('#region-title').textContent=title;
 document.querySelector('#region-summary').textContent=body;
 document.querySelector('#site-context').textContent=locations[document.querySelector('button[data-view][aria-pressed=true]')?.dataset.view]??(document.querySelector('button[data-view][aria-pressed=true]')?.textContent+'の現況観察。範囲・建物・虎口の歴史復元は未確定。');
 document.querySelector('#references').replaceChildren(...links.map(([label,href])=>{const l=document.createElement('li'),a=document.createElement('a');a.textContent=label;a.href=href;a.target='_blank';a.rel='noopener noreferrer';l.append(a);return l;}));
}
function toggle(show){panel.hidden=!show;open.setAttribute('aria-expanded',String(show));render();(show?select:open).focus({preventScroll:true});}
open.onclick=()=>toggle(panel.hidden);close.onclick=()=>toggle(false);
panel.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();toggle(false);}});
select.onchange=render;document.addEventListener('yama-view',render);render();
