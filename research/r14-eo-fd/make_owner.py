from pathlib import Path
from html import escape as e
import json, base64, io, sys
from PIL import Image
root=Path(sys.argv[1]); land=root/'land/out'; grade=root/'grade'; out=root/'owner'; out.mkdir(exist_ok=True)
def datafile(p):
 im=Image.open(p).convert('RGB')
 im.thumbnail((1250,850))
 b=io.BytesIO(); im.save(b,format='JPEG',quality=85,optimize=True)
 return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
style="""*{box-sizing:border-box}html{scroll-behavior:auto}body{margin:0;background:#eef0e7;color:#182a25;font:1rem/1.65 system-ui,sans-serif}header,main,footer{max-width:76rem;margin:auto;padding:1.15rem}header{padding-top:1.5rem}h1,h2,h3{line-height:1.25}h1{font-size:clamp(2rem,6vw,4rem);margin:.2em 0}h2{font-size:clamp(1.4rem,4vw,2rem)}a{color:#0b5f50;overflow-wrap:anywhere}nav{display:flex;flex-wrap:wrap;gap:.65rem}nav a,.chip,button{background:#fff;border:1px solid #bdc9c1;padding:.4em .65em;border-radius:.5em}section{margin-bottom:1rem;background:#fff;border:1px solid #d1d8cc;border-radius:1rem;padding:clamp(.75rem,2vw,1.5rem)}figure{margin:.8rem 0}img{width:100%;height:auto;display:block;border-radius:.65rem}details{padding:.6rem 0;border-top:1px solid #d1d8cc}summary{font-weight:650;cursor:pointer}small,.muted{color:#455d54}.table{overflow:auto}table{border-collapse:collapse;width:100%}th,td{text-align:start;border-bottom:1px solid #bbc9bf;padding:.45em .5em}.panel{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:.65rem}.notice{border-left:4px solid #bd7b30;padding:.65rem;background:#fff2dd}.figuretitle{font-weight:700}iframe{width:100%;border:1px solid #bcc;border-radius:.5rem;height: min(82vh, 760px)}svg{max-width:100%;height:auto}button{font:inherit;cursor:pointer}button:disabled{cursor:default}code{overflow-wrap:anywhere}"""
def fileimg(p,alt):
 return '<img alt="'+e(alt,quote=True)+'" src="'+datafile(p)+'">'
names={
 'overview':'山中城全域の俯瞰', 'north':'北ノ丸周辺','west':'西ノ丸周辺','south':'三ノ丸・岱崎出丸周辺',
 'honmaru':'本丸', 'north-terrace':'北ノ丸','sannomaru':'三ノ丸','daisaki':'岱崎出丸','hon-main':'本丸の主動線','nino-main':'二ノ丸の主動線','moto-aux':'元西櫓の補助通路','sanno-edge':'三ノ丸の柵','daizaki-edge':'岱崎出丸の柵',
}
def pic(p):
 k=p.stem.removeprefix('site-'); label=names.get(k,k)
 return '<figure>'+fileimg(p,label)+'<figcaption>'+e(label)+'｜固定地形の実3D形状。追加物は参考景観。</figcaption></figure>'
overview=land/'overview.png'
images=''.join(pic(p) for p in sorted(land.glob('site-*.png')))
intro='<div class="notice"><strong>研究確認版。</strong> 現地の構造安全性・史実・公開を認定しません。追加景観は位置・寸法・意匠のいずれも展示用の推定を含みます。</div>'
scene=pic(overview) if overview.exists() else '<p>俯瞰画像は未収録。</p>'
from pathlib import Path
def txt(name, fallback=''):
 p=root/'root'/name
 return p.read_text() if p.exists() else fallback
meta=txt('meta.html','<p>固定ソース識別情報は配布台帳を参照。</p>')
comparison=txt('compare.html','<p>比較資料は別添。</p>')
landnotes=txt('landnotes.html','<p>景観台帳はWindows版のLandscapeフォルダー。</p>')
extra=txt('integration.html')
work=next(iter(sorted(grade.glob('*Workshop*.html'))),None)
def section(id,title,content):return f'<section id="{id}"><h2>{title}</h2>{content}</section>'
for static in (False,True):
 nav='<nav aria-label="この資料の目次"><a href="#scene">全城域</a><a href="#places">各地点</a><a href="#east">東岸通路</a><a href="#records">図面と判定</a></nav>'
 engine=''
 if not static:
  notice='<p class="notice" id="engine">JavaScriptの初期化通知はまだありません。操作が反応しない場合は添付の <strong>R14-Yamanaka-Static.html</strong> を開いてください。</p>'
  if work:
   engine='<button id="launch" type="button" disabled>仮設計工房を開く</button><p id="work-status" aria-live="polite"></p><div id="frame-holder"></div><template id="work-src">'+e(work.read_text())+'</template>'
  notice+='<noscript><p>JavaScriptはこの表示で無効です。静的版をご利用ください。</p></noscript>'
  notice+='''<script>document.addEventListener('DOMContentLoaded',()=>{const b=document.querySelector('#launch');if(b){b.disabled=false;b.addEventListener('click',()=>{const h=document.querySelector('#frame-holder');if(h.firstChild){h.replaceChildren();b.textContent='仮設計工房を開く';document.querySelector('#work-status').textContent='工房を閉じました';return}const f=document.createElement('iframe');f.title='パラメトリック土木設計工房';f.setAttribute('sandbox','allow-scripts allow-downloads');f.srcdoc=document.querySelector('#work-src').content.textContent;h.append(f);b.textContent='仮設計工房を閉じる';document.querySelector('#work-status').textContent='工房を展開しました。工房内の表示をご確認ください。'})}document.querySelector('#engine').textContent='JavaScript：外側の画面は初期化済み。工房の初期化と全景WebGLの動作は別です。'});</script>'''
 else:notice='<p class="chip">静的版 · JavaScript不要</p>'
 content='<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山中城 R14'+(' 静的版' if static else ' 操作版')+'</title><style>'+style+'</style><body><header><p>山中城 ｜ 全城域参考景観</p><h1>尾根をたどって、城を見る。</h1><p>R14 ｜ 本体の景観制作と東岸の土木研究を分離。調整中の道は本体地形を上書きしません。</p>'+notice+nav+'</header><main>'+section('scene','01 全城域',intro+scene+'<p>回転・低い視点・施設切替はWindows ZIPの <code>START-R14.cmd</code> から「全城域3D」を開きます。</p>')+section('places','02 各地点の観察',landnotes+'<div class="panel">'+images+'</div>')+section('east','03 東岸通路：E1〜E5',comparison+engine)+section('records','04 図面・判定・来歴',extra+meta)+'</main><footer><a href="#">先頭へ戻る</a><p>添付を閉じると元の会話へ戻ります。</p></footer></body></html>'
 (out/('R14-Yamanaka-Static.html' if static else 'R14-Yamanaka.html')).write_text(content)
