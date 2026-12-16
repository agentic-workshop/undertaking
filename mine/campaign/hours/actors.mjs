// Hand-cut CGB objects for the Reliquary intrusions. The atlas faces right.
// Pens 1–3 describe a material ramp. Each 8px piece has its own ramp.
import {encode,sheet} from '../mine/press.mjs';

const COPPER=1, MINT=2, CORAL=3, BONE=4, ICE=5, SLATE=6;
export const poses=['gather','cross','brace','strike'];

function fungus(p,chasm) {
  const art=sheet(24,24),{dot:d,line:l,poly:f}=art;
  const lean=[0,1,-1,2][p], dip=[0,1,-1,3][p], foot=p&1;
  f(1,8,13,15,12,15,17,17,20,20+foot,22,15,22,12,19,9,22,3,22,7,19);
  l(2,9,15,9,18,7,20,4,21);l(3,8,20,5,22);
  l(2,13,17,13,20,16,22);l(3,15,20,18+foot,22);
  l(2,7,20,6,23);l(2,16,19,17,23);
  const cap=(pen,...xy)=>f(pen,...xy.map((v,i)=>v+(i&1?dip:lean)));
  const rib=(pen,...xy)=>l(pen,...xy.map((v,i)=>v+(i&1?dip:lean)));
  cap(1,1,11,4,8,8,7,12,2,14,5,18,8,21,10,21,12,17,14,14,14,12,17,9,14,5,13,2,13);
  cap(2,2,11,6,8,9,7,12,3,14,6,18,9,20,10,20,11,16,10,13,8,11,8,7,10);
  rib(3,3,10,7,8,10,6,12,3);rib(3,13,5,15,7,19,9);
  rib(2,3,12,7,12,10,14);rib(3,6,11,8,12,10,14);
  rib(3,8,10,10,11,11,15);rib(3,15,10,14,12,13,15);
  rib(2,18,11,15,13,14,14);
  rib(1,12,9,12,14,11,16);d(3,12+lean,15+dip);
  if(chasm){
    cap(1,11,5,12,4,14,6,13,7);d(3,14+lean,7+dip);
    rib(3,11,15,11,17);d(3,10+lean,17+dip);
  }
  if(p===3){l(3,19,12,22,11,23,10);d(2,23,13)}
  return art;
}

function vine(p,chasm) {
  const art=sheet(24,24),{dot:d,line:l,poly:f}=art;
  const bend=[0,1,-2,3][p], crown=p===2?-1:0;
  f(1,2,22,7,19,13,18,15,15,12,12,7,11,5,8,8,5,
    10+bend,3,15+bend,4,17+bend,7,14+bend,7,11,7,9,9,11,10,
    16,12,18,16,16,20,20,23,13,21,7,23);
  f(2,3,22,7,20,11,20,14,18,16,16,15,13,17,15,17,18,15,20,18,22,13,21,8,22);
  l(2,4,22,11,20,15,18,16,15,13,12,8,10,7,8,9,6,12+bend,4,16+bend,5);
  l(3,10,20,13,19,15,17);l(3,8,9,10,7,13+bend,5);
  l(2,10,12,7,14,5,14);l(2,17,14,20,12);l(2,9,19,8,16);l(2,17,19,20,18,22,18);
  const branch=(pen,...xy)=>l(pen,...xy.map((v,i)=>v+(i&1?crown:bend)));
  branch(3,11,5,9,3,9,0);branch(2,9,3,6,2,6,1);
  branch(3,14,5,16,3,16,1);branch(3,16,3,18,3,19,1);branch(2,16,3,14,2,14,1);
  l(2,7,9,4,7,4,4);l(3,4,7,2,5);
  const x=p===3?19:16+bend;
  l(2,15+bend,6,x,9);
  f(3,x-2,9,x,8,x+2,10,x+2,13,x,16,x,13,x-2,12);
  f(1,x-1,11,x,10,x+1,11,x+1,12,x,13);
  d(2,x+1,14);
  if(chasm){
    d(3,x-1,10);d(0,x,11);
    l(2,3,6,3,10);d(3,3,11);
    l(2,17,17,18,18,18,20);d(3,18,20);
  }
  if(p===3){l(2,17,16,21,16,23,13);d(3,23,12)}
  return art;
}

function ooze(p,chasm) {
  const art=sheet(24,24),{dot:d,line:l,poly:f}=art;
  const rise=[0,1,3,-2][p], shift=[0,1,-2,2][p];
  f(1,0,21,2,19,6,18,8,16-rise,15,16-rise,18,18,22,18,23,21,22,22,16,23,7,22,3,23);
  f(2,0,21,6,20,9,18,15,18,18,19,22,19,23,20,20,21,17,21,13,23,10,22,5,22);
  l(3,1,21,6,21,10,20);l(3,13,22,17,20,21,20);
  const plate=(pen,...xy)=>f(pen,...xy.map((v,i)=>v+(i&1?-rise:shift)));
  plate(1,6,18,7,14,9,12,13,12,16,14,17,16,19,17,18,20,10,20);
  plate(3,7,17,8,14,11,12,14,13,15,14,16,16,18,17,17,19,14,18,13,16,11,16,9,18);
  plate(2,8,18,10,16,13,16,14,18,16,19,15,20,10,19);
  d(1,16+shift,16-rise);
  l(2,10+shift,16-rise,10+shift,19,13+shift,20);
  d(3,11+shift,18);
  if(chasm){
    plate(1,11,12,13,12,14,13,13,14,12,14);
    l(3,7+shift,17-rise,9+shift,16-rise);d(3,4,19);
  }
  if(p===3){l(3,18,21,22,19,23,17);d(2,23,15)}
  return art;
}

function bellMite(p,chasm) {
  const art=sheet(16,24),{dot:d,line:l,oval:o,poly:f}=art;
  const tip=[0,1,-1,1][p], drop=[0,1,-2,3][p], step=p&1;
  // Bent forelegs and rear legs cross behind the hanging shell.
  l(1,5,13,1,12+step,0,20-step);l(2,4,13,1,12+step,0,18-step);
  l(1,10,13,14,11-step,15,20+step);l(2,11,13,14,11-step,15,18+step);
  l(2,5,15,3,17+step,2,22);l(3,3,17+step,2,19+step);
  l(2,11,15,13,17-step,14,22);l(3,13,17-step,14,19-step);
  const shell=(pen,...xy)=>f(pen,...xy.map((v,i)=>v+(i&1?drop:tip)));
  const etch=(pen,...xy)=>l(pen,...xy.map((v,i)=>v+(i&1?drop:tip)));
  o(2,7+tip,5+drop,2,2);o(0,7+tip,5+drop,1);d(3,7+tip,3+drop);
  shell(1,2,15,3,12,4,8,6,7,9,7,11,9,12,13,14,15,13,17,3,17);
  shell(2,2,15,4,12,5,9,7,8,9,8,10,10,11,13,13,15,11,16,4,16);
  etch(3,5,9,7,8,9,8);etch(3,4,13,5,11,6,10);
  etch(3,3,15,6,15);etch(3,10,14,12,15);
  shell(1,8,8,9,9,8,11,9,13,8,15,9,17,7,17,7,15,8,12,7,10);
  etch(2,8,16,8,19);d(3,8+tip,19+drop);
  if(chasm){
    o(1,6+tip,12+drop,1);o(1,10+tip,13+drop,1);
    etch(3,5,14,6,14);d(3,11+tip,12+drop);
  }
  if(p===3)d(3,13,9);
  return art;
}

function flintback(p,chasm) {
  const art=sheet(16,24),{dot:d,line:l,poly:f}=art;
  const crouch=[0,1,2,0][p], propel=p===3?1:0, step=p&1;
  f(1,0,15,4,13,10,13,13+propel,15,15,18,14,20,12,18,9,20,4,20,0,18);
  f(2,0,16,4,14,8,14,12,15,11,17,8,18,5,19,1,18);
  f(2,2,18,6,18,5,21+step,2,22,1,22,2,21);
  f(2,7,17,10,17,11+step,20,13+step,22,10+step,22,9+step,20);
  l(2,4,18,3,20+step,1,22);l(3,3,20+step,1,22,0,22);
  l(2,10,17,9+step,20,12+step,22);l(3,11+step,21,13+step,22);
  l(1,6,17,6,20,5,21);l(1,12,17,13,20,15,21);
  l(3,2,17,5,16,7,16);l(3,7,18,9,18,11,17);
  // Break the upper line into three tall shards with angled lit edges.
  for(const [x,y,span] of [[0,9,5],[3,4,6],[8,7,5]]){
    f(1,x,15,x,y+crouch,x+span-2,y+crouch+4,x+span,15);
    f(2,x+1,14,x,y+crouch,x+span-2,y+crouch+4,x+span-2,13);
    l(3,x,y+crouch,x+2,y+crouch+2);
  }
  f(3,10+propel,13+crouch,12+propel,13+crouch,14+propel,15+crouch,15,17+crouch,15,19+crouch,
    13,17+crouch,12,16+crouch,10,16+crouch);
  l(1,12+propel,14+crouch,13+propel,15+crouch);d(2,14,17+crouch);
  if(chasm){
    d(1,5,9+crouch);d(1,6,11+crouch);d(3,4,13);
    l(1,3,17,4,18,4,19);l(1,6,16,7,17,7,18);l(3,5,17,5,18);
  }
  if(p===3)l(3,14,15,15,15);
  return art;
}

function giantFungus(p,chasm) {
  const art=sheet(32,32),{dot:d,line:l,poly:f,oval:o}=art;
  const sway=[0,1,-2,2][p], dip=[0,1,-1,4][p], step=p&1;
  // Crown load travels down the buttresses, leaving a central portal open.
  f(1,12,12,18,10,23,15,23,23,27,27,31,30,25,30,20,26,19,22,
    14,20,11,23,10,27,6,30,0,30,5,27,8,21,9,15);
  l(2,1,30,6,27,9,22,11,17,13+sway,12);
  l(3,3,29,7,27,10,22,12,17,15+sway,12);l(2,4,31,9,29,13,24,13,21);
  l(2,30,30,25,27,23,24,22,18,19+sway,12);
  l(3,27-step,29,23,27,21,23,20,18,17+sway,13);
  l(0,11,26,12,23,14,21,17,21,19,24,20,28);
  l(3,11,25,12,22,15,19,18,20,20,23,21,26);
  l(2,6,30,11,29,12,27);l(2,24,30,20,29,19,27);
  l(2,3,28,5,23,5,16);l(3,5,29,7,25,7,17);
  l(2,26,27,27,21,24,15);l(3,29,29,28,23,27,20);
  function vault(x,y,width,height) {
    f(1,x,y+height,x+2,y+height-3,x+width/2,y,x+width-3,y+2,x+width,y+height-2,
      x+width,y+height,x+width-4,y+height+2,x+width/2,y+height+3,x+2,y+height+2);
    f(2,x,y+height,x+3,y+height-3,x+width/2,y+1,x+width-4,y+3,x+width-1,y+height-1,
      x+width-4,y+height-1,x+width/2,y+height-3,x+3,y+height);
    l(3,x+1,y+height-1,x+3,y+height-3,x+width/2,y+1,x+width-4,y+3);
    for(let s=2;s<width-1;s+=2)
      l(s%4===0?2:3,x+s,y+height,x+width/2+(s<width/2?-1:1),y+height+3);
  }
  vault(0,10+dip,12,5);vault(19,9+dip,12,6);vault(5+sway,2+dip,20,9);
  o(1,17+sway,6+dip,1);d(2,17+sway,5+dip);
  l(3,13+sway,16+dip,15,19);l(3,18+sway,16+dip,17,19);
  if(chasm){
    o(1,12+sway,7+dip,1);o(1,19+sway,9+dip,1);
    l(3,12+sway,5+dip,14+sway,5+dip);l(3,19+sway,7+dip,21+sway,8+dip);
    o(0,15,24,2,3);l(2,13,25,14,27,17,27,18,26);d(3,16,25);
  }
  if(p===3){l(3,25,10,28,8,30,8);d(2,31,6);d(3,31,12)}
  else{d(2,2,7+p);d(3,27,6-p);d(2,29,4+p)}
  return art;
}

function giantOoze(p,chasm) {
  const art=sheet(32,32),{dot:d,line:l,poly:f}=art;
  const lift=[0,1,2,-2][p], reach=[0,1,-1,3][p], roll=p&1;
  // Crest rim, open wave, and three swept levels in the undertow.
  f(1,0,27,3,21,5,13,10,6-lift,16,3-lift,22+reach,3-lift,27+reach,6-lift,30+reach,9-lift,
    30+reach,13-lift,27+reach,15-lift,27+reach,11-lift,24+reach,9-lift,21+reach,9-lift,
    18+reach,12,17,17,20,22,25,24,29,23,31,27,31,30,24,31,15,30,7,31,2,30);
  f(2,3,26,6,15,10,8-lift,16,4-lift,22+reach,4-lift,27+reach,7-lift,30+reach,10-lift,
    28+reach,13-lift,26+reach,9-lift,23+reach,7-lift,18+reach,8-lift,13,12,12,17,14,21,
    19,26,24,27,29,25,30,27,25,29,17,29,10,27,6,27,4,29);
  l(3,5,18,8,12,12,7-lift,17,5-lift,24+reach,5-lift,28+reach,8-lift);
  l(3,9,16,8,21,10,25,15,27);l(3,4,28,7,26,11,27,16,29,21,29,27,27,29,28);
  l(2,15,14,15,18,17,22,22,25,25,25);l(2,3,29,9,30,13,29);
  function mask(x,y,size) {
    f(1,x-1,y+2,x+1,y,x+size-1,y,x+size,y+2,x+size+1,y+size-2,
      x+size,y+size,x+size-2,y+size,x+1,y+size-2);
    f(3,x,y+2,x+1,y+1,x+size-2,y,x+size,y+2,x+size,y+size-1,
      x+size-2,y+size-1,x+1,y+size-3);
    l(1,x+1,y+2,x+2,y+2,x+3,y+3);
    d(2,x+size-1,y+size-2);
    l(2,x+2,y+3,x+2,y+size+1,x+3,y+size+2);
  }
  mask(16+reach,5-lift,7);mask(6,13+roll,5);mask(13,22-roll,5);
  d(3,26+reach,16-lift);d(2,27+reach,18-lift);
  if(chasm){
    f(1,13,8-lift,15,7-lift,16,8-lift,15,10-lift,13,10-lift);
    f(1,9,19,10,18,11,18,11,20,10,21,9,20);d(3,11,20);
    l(3,12,8-lift,13,7-lift,15,7-lift);d(3,24+reach,12-lift);
  }
  if(p===3){l(3,26,7,29,7,31,9);d(3,31,15);d(2,30,18)}
  return art;
}

const ink = {
  FUNGUS: (x,y) => y<9 ? CORAL : y<16 ? BONE : x>=8 && x<16 ? MINT : BONE,
  VINE: (x,y) => y<15 && x>=16 ? BONE : MINT,
  OOZE: (x,y) => y<16 && x>=8 && x<16 ? BONE : ICE,
  BELL_MITE: (x,y) => y>=16 && x===8 ? BONE : COPPER,
  FLINTBACK: (x,y) => y>=8 && x===8 ? BONE : SLATE,
  GIANT_FUNGUS: (x,y) => y<12 || (y<16 && (x<8||x>=24)) ? CORAL : BONE,
  GIANT_OOZE: (x,y) => y<16 && x>=16 && x<24 || y>=24 && x>=8 && x<16 ? BONE : ICE
};

const chasmInk = {
  FUNGUS: (x,y) => y<13 ? CORAL : BONE,
  VINE: (x,y) => y<8 || x>=16 ? BONE : MINT,
  OOZE: (x,y) => y<17 && x>=8 ? BONE : MINT,
  BELL_MITE: (x,y) => y<16 ? BONE : COPPER,
  FLINTBACK: (x,y) => y<16 && x===0 ? CORAL : BONE,
  GIANT_FUNGUS: (x,y) => y<16 ? CORAL : BONE,
  GIANT_OOZE: (x,y) => y<8 || y<16 && x>=16 ? BONE : ICE
};

export const species = [
  ['FUNGUS',CORAL,BONE,fungus], ['VINE',MINT,BONE,vine], ['OOZE',ICE,MINT,ooze],
  ['BELL_MITE',COPPER,BONE,bellMite], ['FLINTBACK',BONE,CORAL,flintback],
  ['GIANT_FUNGUS',CORAL,COPPER,giantFungus], ['GIANT_OOZE',ICE,MINT,giantOoze]
];

const overview = {
  FUNGUS: [
    ['...3....','..323...','.32223..','2321323.','..3.3...','..211...','.21.21..','21...21.'],
    ['....3...','...323..','..32223.','.2321323','...3.3..','..211...','..21.21.','.21...21'],
    ['..3.....','.323....','32223...','321323..','.3.3....','..21....','.2121...','2...212.'],
    ['........','.....3..','...33233','.3322123','23.3.3..','..232...','.22.22..','2....22.']
  ],
  VINE: [
    ['3..3..3.','33.3.33.','.23332..','..2..33.','.22..31.','..22..3.','..221...','.22.122.'],
    ['.3..3..3','.33.333.','..2332..','..2..33.','..22.31.','...22.3.','...221..','..22.122'],
    ['3.3..3..','333.33..','.2332...','.2..33..','22..31..','.22..3..','..22.2..','.22.122.'],
    ['...3..3.','3..33.33','.333332.','..2...33','.22...31','..22...3','..22333.','.22.222.']
  ],
  OOZE: [
    ['........','........','........','...33...','..3313..','..23.32.','.2223222','222.22..'],
    ['........','........','........','....33..','...3313.','..223.32','.2222323','22.222..'],
    ['........','........','..33....','.3313...','.23.32..','..232...','.222222.','22...22.'],
    ['........','........','........','.......3','....333.','...33133','22222332','.2222222']
  ],
  BELL_MITE: [
    ['...3....','..3.3...','..323...','..2312..','.321223.','232..321','2..3..2.','2....2.2'],
    ['....3...','...3.3..','...323..','...2312.','..321223','.232.321','.2..3..2','2..2...2'],
    ['...3....','..323...','..321...','.23212..','321.233.','2..3..2.','2..2..2.','..2....2'],
    ['........','....3...','...323..','2..3212.','.2321233','2.231.23','2...3.2.','..2.2..2']
  ],
  FLINTBACK: [
    ['...3....','...32...','.3.32.3.','.323223.','.2222233','221211.3','.21.21..','2....22.'],
    ['...3....','...32...','...32.3.','.323223.','.2222233','221211.3','..2.21..','.2...22.'],
    ['........','........','...3....','.3.32.3.','.323223.','22222233','.21221.3','22...22.'],
    ['...3....','...32...','.3.32.3.','.323223.','.2222233','22121133','..2..21.','22.....2']
  ]
};

function giantOverview(fungal,p) {
  const a=sheet(16,16),{dot:d,line:l,poly:f}=a;
  if(fungal){
    const n=[0,1,-1,2][p], y=[0,1,0,2][p];
    l(2,0,14,4,12,6,8,6+n,5+y);l(3,1,15,5,12,7,8,7+n,5+y);
    l(3,14,15,11,12,9,8,9+n,5+y);l(2,15,14,12,11,10,8,10+n,5+y);
    l(3,5,14,5,12,7,10,8,10,10,12,10,14);
    l(2,0,14,2,11,2,7);l(2,15,14,13,11,13,7);
    f(2,0,7+y,2,5+y,4,5+y,6,7+y,4,8+y,2,8+y);
    f(2,10,7+y,12,5+y,14,5+y,15,7+y,13,8+y,12,8+y);
    l(3,0,7+y,2,6+y,4,6+y);l(3,12,6+y,14,6+y,15,7+y);
    f(1,2+n,5+y,4+n,3+y,7+n,1+y,10+n,2+y,13+n,5+y,10+n,7+y,7+n,8+y,4+n,7+y);
    f(2,2+n,5+y,4+n,3+y,7+n,1+y,10+n,2+y,13+n,5+y,9+n,4+y,6+n,4+y);
    l(3,3+n,4+y,7+n,1+y,9+n,2+y);
    l(3,5+n,5+y,7+n,7+y);l(3,9+n,5+y,8+n,7+y);
    d(2,1,p===3?2:3);d(3,14,p===3?3:2);
  } else {
    const n=[0,1,-1,2][p], y=p===3?2:0;
    f(2,0,13,2,9,3,5,7,2+y,10+n,1+y,13+n,3+y,14+n,5+y,14+n,7+y,
      12+n,5+y,10+n,4+y,8+n,5+y,7,7,7,10,10,12,14,12,15,14,11,15,7,14,2,15);
    l(3,2,9,4,5,7,3+y,10+n,2+y,13+n,4+y);
    l(1,4,9,4,11,7,13,11,14);l(3,0,14,4,13,8,14,12,14,15,13);
    f(3,8+n,3+y,10+n,3+y,12+n,5+y,11+n,7+y,9+n,6+y,8+n,5+y);
    d(1,9+n,4+y);d(2,9+n,6+y);
    f(3,4,7,5,6,7,7,7,9,6,10,4,9);d(1,5,8);
    f(3,6,11,8,11,10,13,9,14,7,13);d(1,7,12);
    d(3,13+n,8+y);d(2,14+n,9+y);
  }
  return a;
}

export function actorOverview(name,phase) {
  if(name.startsWith('GIANT_'))return giantOverview(name==='GIANT_FUNGUS',phase);
  const a=sheet(8,8);
  a.stamp(0,0,...overview[name][phase]);
  return a;
}

function nonemptyPieces(art,paletteAt) {
  const parts=[];
  for(let y=0;y<art.h;y+=8)for(let x=0;x<art.w;x+=8) {
    const pixels=art.read(x,y);
    if(pixels.some(Boolean))parts.push({x,y,pixels,palette:paletteAt(x,y)});
  }
  return parts;
}

function narrow(body) {
  const art=sheet(16,body.h);
  // Preserve height, the feature in the central column, and the two edges
  // of the silhouette. Read full ink clusters to keep single-pixel ribs.
  for(let y=0;y<art.h;y++)for(let x=0;x<art.w;x++){
    const start=y*body.w+Math.floor(x*body.w/art.w);
    const end=y*body.w+Math.floor((x+1)*body.w/art.w);
    art.dot(Math.max(...body.ink.subarray(start,end)),x,y);
  }
  return art;
}

export const hoursActorStamps=species.flatMap(([name,,,draw])=>poses.flatMap((_,index)=>[false,true].flatMap(chasm=>{
  const body=draw(index,chasm), inks=chasm ? chasmInk : ink;
  const forms=body.w>16 ? [['',body],['_NARROW',narrow(body)]] : [['',body]];
  return forms.map(([form,art])=>({
    name:`${name}_${index}${chasm?'_CHASM':''}${form}`, width:art.w,height:art.h,
    parts:nonemptyPieces(art,(x,y)=>inks[name](form && x ? body.w-8 : x,y))
  }));
})));

export function hoursActorHeader(stamps) {
  const rows=[],tiles=[],pieces=[];
  function add(name) {
    const parts=stamps[name];
    if(!parts?.length||parts.length>16)throw Error('Invalid Hours OBJ stamp '+name);
    const first=pieces.length;
    for(const {packed,x,y} of parts)pieces.push(`    {${packed},${(x>>3)|((y>>3)<<2)}},`);
    return `{${first},${parts.length}}`;
  }
  for(const [name,palette,chasmPalette,draw] of species) {
    const frames=poses.map((_,index)=>{
      const a=actorOverview(name,index), start=tiles.length, key=`${name}_${index}`;
      for(const {pixels} of a.tiles())tiles.push(encode(pixels));
      const full=[add(key),add(key+'_CHASM')];
      const slim=draw(index).w>16 ? [add(key+'_NARROW'),add(key+'_CHASM_NARROW')] : ['{0,0}','{0,0}'];
      return `{${start},{${full.join(',')}},{${slim.join(',')}}}`;
    });
    rows.push(`    {{${palette},${chasmPalette}}, {${frames.join(', ')}}},`);
  }
  if(tiles.length>57)throw Error('Overview cels would overlap the settlement sky');
  return `/* Generated by campaign/hours/actors.mjs. */
static const ActorCut hours_actor_cuts[] = {
${rows.join('\n')}
};
static const ActorPiece hours_actor_pieces[] = {
${pieces.join('\n')}
};
static const uint8_t hours_actor_tiles[][16] = {
${tiles.map(row=>'    {'+row.join(',')+'},').join('\n')}
};
`;
}
