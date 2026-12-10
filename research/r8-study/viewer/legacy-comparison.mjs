// Isolated R7 fallback geometry, unselected until explicitly requested.
 export function legacyComparison(T, box, beam, kind){
 const wood='#90603c',stone='#7d7867';
  const g=new T.Group();const [x,y,z]=kind==='bridge2'?[179.7,580.1,-35.93]:[-194.2,548,35];
  if(kind==='bridge2'){
   // Visualization of a variable deck slope, not a fit to original foundation points.
   for(let i=0;i<10;i++)box(g,x+(i-4.5)*.76,y+(i-4.5)*.055,z,.74,.15,1.72,wood);
   for(const q of [-.5,.5])beam(g,[x-3.91,y-.49,z+q],[x+3.91,y+.06,z+q],.21,.22,wood);
   for(const q of [-1,1])box(g,x+q*3.4,y-.65+q*.22,z,.72,.51,2.1,stone);
  }else if(kind==='stair-wood'||kind==='stair-hybrid'){
   for(let i=0;i<9;i++)box(g,x+(i-4)*.38889,y+i*.17395,z,.393,.17,1.50,wood);
   for(const q of [-.49,.49]){beam(g,[x-1.94,y-.13,z+q],[x+1.94,y+1.42,z+q],.19,.21,wood);
    for(const a of [-1.55,0,1.55]){const top=y+.62+a*.4;box(g,x+a,top-.28,z+q,.21,.56,.21,wood);if(kind==='stair-hybrid')box(g,x+a,top-.665,z+q,.39,.21,.39,stone);}}
  } else if(kind.startsWith('drain-')){
    const stepped=kind==='drain-step'; for(let i=0;i<7;i++){const xx=x-1.2+i*.45, yy=y+.6-i*.22;box(g,xx,yy,z+1.4,.44,stepped?.14:.055,.42,i>3||kind==='drain-lined'?stone:'#957653');}
    if(stepped)box(g,x+2.0,y-.95,z+1.4,.73,.14,.75,'#716b61');
  }return g;
 }
