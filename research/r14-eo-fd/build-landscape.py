from pathlib import Path
import json,subprocess,sys
here=Path(__file__).resolve().parent
r12=Path(sys.argv[1]).resolve(); dem=Path(sys.argv[2]).resolve();out=Path(sys.argv[3]).resolve();out.mkdir(parents=True,exist_ok=True)
layout=json.loads((r12/'landscape/layout.json').read_text())
placements=[]
def add(id,facility,label,points,width=None):
 views={'honmaru':'本丸','ninomaru':'二ノ丸','kitanomaru':'北ノ丸','motonishi-yagura':'元西櫓','sannomaru':'三ノ丸','daizaki':'岱崎出丸'}
 kind='fence' if width is None else 'ribbon'
 props=dict(postIntervalM=2,postWidthM=.14,intentionalEmbedM=.45,heightM=1.15,railCrossSectionM=.10,railOffsetsM=[.51,.90]) if width is None else dict(widthM=width,displayOffsetM=.025)
 placements.append(dict(id='R14-C-'+id,facility='y7-'+facility,view='r6-'+facility,label=views[facility]+'｜'+label,kind=kind,points=points,**{'class':'C'},**props,purpose='R14の比較配置。現況TINを参照。史料で位置・形状を確定していない。既存施設や曲輪間を結ぶ設計・施工図ではない。'))
add('HON-MAIN','honmaru','主動線の土面断片',[[196,-50],[206.39,-56]],1.65)
add('NINO-MAIN','ninomaru','曲輪内の主動線断片',[[135,-12],[147,-12]],1.45)
add('MOTO-AUX','motonishi-yagura','補助の短い土面',[[68,6],[78.39,0]],.80)
add('SANNO-EDGE','sannomaru','縁の柵断片',[[173,217],[181,217]])
add('DAIZAKI-EDGE','daizaki','低い木柵の配置例',[[53,563],[61,563]])
layout['placements']=placements
layout['regression']='元のR12とR13を変更しない。既存15施設、8参考線、R12追加3景観は別層。'
(out/'layout.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n')
# Reuse the exact R12 terrain-clipping/GLB pipeline, adapting only extraction folder paths and new output names.
s=(r12/'landscape/build-landscape.py').read_text().replace("args.r11/'design'","args.r11/'r11/design'").replace('R12-landscape','R14-landscape').replace('R12 additive landscape','R14 additive landscape').replace('R12 editable geometry','R14 editable geometry')
s=s.replace("if 'SANNO' in p['id']","if 'MAIN' in p['id']")
s=s.replace("[[x+E,S-s] for x,_,s in rows]", "[[x+ORIGIN[0],ORIGIN[1]-s] for x,_,s in rows]")
(out/'generate.py').write_text(s)
subprocess.run([sys.executable,str(out/'generate.py'),'--r11',str(r12),'--dem',str(dem),'--out',str(out)],check=True)
v=(r12/'previous/viewer/r12.html').read_text().replace('<title>','<base href="../R12/previous/viewer/"><title>',1).replace('城域一望 R10／ R12追加比較','城域一望 R14｜参考景観').replace('R10 ・隔離試作','R14 ・隔離試作')
new='''<section id="r12-controls"><h2>R14｜全城域の参考景観</h2><p>固定した現況地形をそのまま使用。橙＝主動線、黄＝補助、木色＝柵。丸印は観察地点の目印で、建築物ではありません。全体の長距離移動はR12の関係線として表示し、歴史的道筋・歩行可否は未確認です。</p><div><button type="button" id="r14-show" aria-pressed="true">R14参考景観を隠す</button><button type="button" id="r14-fit">全景へ</button><label>R14を近くで見る <select id="r14-places"><option value="">曲輪を選択</option></select></label><button type="button" id="r14-low" disabled>低い視点</button></div><p id="r14-state" role="status">初期化前。WindowsはSTART-R14.cmdから起動してください。</p><p><a href="../../../Landscape/landscape-register.json">図面・台帳のID一覧</a>　<a href="../../../Landscape/landscape-civil.csv">土木台帳CSV</a></p></section>'''
v=v.replace('<main>','<main>'+new,1).replace('<script src="viewer-r12.js"', '<script src="../../../Landscape/overlay-r14.js" defer></script><script src="viewer-r12.js"')
(out/'index.html').write_text(v)
