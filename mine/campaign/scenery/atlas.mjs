// Surveyor's plates for the Reach. Everything is drawn on the LCD grid.
// Each 8 by 8 impression has exactly one of the original four-pen inks.
// The plate with the buildings is used only at street scale. The smaller
// railway diagram replaces it when the surveyor folds the map.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {brass} from '../../house/art/ink.mjs';

const palette = [
  brass,
  '111329 212639 274345 608065', // heath
  '170f26 382138 783c47 c0654a', // cinders
  '100f25 29253f 4e516f 999bb1', // granite
  '0b0f24 183346 1e6b79 56b4ad', // water
  '180e25 602a3b b65345 ffb851', // gaslight
  '120f28 2a3046 259e91 8bffd0', // marsh fire
  '110e20 2e273f ffb959 6affdd'  // paid & surveyed rail
];
const signalInk=[
  '000000 1a0f22 ee863c fff3ae',
  '000000 130d20 00ffa2 e6ffbb',
  '000000 180e21 b83357 ffd698'
];
const colors=inks=>inks.flatMap(s=>s.split(' ').map(hex=>{
  const n=parseInt(hex,16);
  return (n>>19)|(((n>>11)&31)<<5)|(((n>>3)&31)<<10);
}));

// Integer-only marks. Integer ellipses and the overlapping strokes are
// resolved before the CGB bit planes are separated.
function plate(w,h,fill=0) {
  const pixels=new Uint8Array(w*h).fill(fill);
  function dot(c,x,y) {
    if(x>=0 && y>=0 && x<w && y<h) pixels[y*w+x]=c;
  }
  function box(c,x,y,u,v) {
    for(let b=y;b<=v;b++) for(let a=x;a<=u;a++) dot(c,a,b);
  }
  function oval(c,x,y,r,k=r) {
    for(let i=-k;i<=k;i++) {
      const t=Math.floor(Math.sqrt(1-i*i/(k*k))*r+.35);
      box(c,x-t,y+i,x+t,y+i);
    }
  }
  function line(c,x,y,...p) {
    dot(c,x,y);
    for(let i=0;i<p.length;i+=2) {
      const x2=p[i],y2=p[i+1],steps=Math.max(Math.abs(x2-x),Math.abs(y2-y));
      for(let n=1;n<=steps;n++)
        dot(c,Math.round(x+(x2-x)*n/steps),Math.round(y+(y2-y)*n/steps));
      x=x2;y=y2;
    }
  }
  function mark(x,y,...rows) {
    rows.forEach((s,j)=>[...s].forEach((ink,i)=>{
      if(ink!=='.' && ink!==' ') dot(Number(ink),x+i,y+j);
    }));
  }
  function grain(seed,n=12,low=1,high=2) {
    for(let i=0;i<n;i++) {
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const x=(seed>>16&255)%w,y=(seed>>>24)%h;
      box(seed&1?low:high,x,y,x+((seed>>8)&1),y);
    }
  }
  function tiles() {
    const out=[];
    for(let y=0;y<h;y+=8) for(let x=0;x<w;x+=8) {
      const t=[];
      for(let j=0;j<8;j++) {
        let a=0,b=0;
        for(let i=0;i<8;i++) {
          const p=pixels[(y+j)*w+x+i];assert(p<4);
          a=a*2+(p&1);b=b*2+(p>>1);
        }
        t.push(a,b);
      }
      out.push(t);
    }
    return out;
  }
  return {dot,line,box,mark,grain,oval,tiles};
}

const details=[], overview=[], objects=[], numbers={};
let bank=details;
function slot(name) {
  assert(!Object.hasOwn(numbers,name),name);
  numbers[name]=bank.length;
}
function append(q) { bank.push(...q.tiles()); }
function single(...rows) {
  const q=plate(8,8);q.mark(0,0,...rows);append(q);
}

// Six-point capitals on the rule at the head of each chart.
slot('FIGURES');
for(const glyph of [
  '0e11131519110e','040c040404040e','0e11010204081f','1e01010e01011e','02060a121f0202',
  '1f10101e01011e','0608101e11110e','1f010204080808','0e11110e11110e','0e11110f01020c',
  '0e1111111f1111','1e11111e11111e','0f10101010100f','1e11111111111e','1f10101e10101f',
  '1f10101e101010','0f10101711110f','1111111f111111','0e04040404040e','0702020212120c',
  '11121418141211','1010101010101f','111b1515111111'
]) {
  const q=plate(8,8);
  for(let y=0;y<7;y++) for(let x=0;x<5;x++)
    if(parseInt(glyph.slice(y*2,y*2+2),16)&(16>>x)) q.dot(y===6?2:3,x+1,y);
  append(q);
}
slot('TOOLS');
single('00033000','00032000','02032020','01333310','00122100','02021020','00010000','00010000');
single('00000000','00000000','00000000','11111111','11222221','00000000','00000000','00000000');
single('00000000','00011000','00131000','11323111','11232111','00121000','00011000','00000000');
single('00000320','00302000','00303000','02333210','02313210','03333330','01210210','00000000');
single('03000300','02303200','00232000','00323000','03202300','32000230','00000000','00000000');
single('00000000','00000000','00020000','00222000','00020000','00000000','00000000','00000000');
single('00000000','00020000','00222000','02232200','00222000','00020000','00000000','00000000');
single('00222000','03000300','20000020','20333020','20000020','03000300','00222020','00000001');
single('00222000','03000300','20030020','20333020','20030020','03000300','00222020','00000001');
single('00000000','00010000','00010000','00121000','00010000','00010000','00000000','00000000');
single('00000000','00000000','00000000','00000000','00000000','00000000','00000000','00000000');
overview.push(...details);

// Each visible hex has a 32 by 16 equator and shares two eight-pixel
// high diagonals with the course above. The eastern half of a diagonal
// is mirrored on the left. Under a track the cut forms one unbroken span.
slot('BRAE');
for(let n=0;n<5;n++) {
  const a=plate(16,8,1);
  const {line:l,dot:d,box:b}=a;
  for(let x=0;x<16;x++) {
    const y=x>>1;
    if(n===0 || n===3) b(2,x,y+1,x,7);
    if(n===0 || n===2) b(2,x,0,x,y-1);
    d(0,x,y);
    if(!(x&1)&& x>1 && x<14) d(n===0?1:2,x,y+1);
    if(n>3 && (x+n)%4===0) d(2,x,7-y);
  }
  if(n===0) {
    l(1,3,4,7,6,8,6);l(1,8,0,11,2);
    d(3,10,1);d(3,5,5);
  } else if(n===1) {
    l(2,1,4,4,5);l(2,12,1,14,2);d(3,6,6);
  } else if(n===2 || n===3) {
    l(1,6,0,10,2);l(1,1,5,4,6);d(2,1,4);d(2,13,2);
  } else {
    l(2,7,0,9,1);l(2,0,5,3,6);d(2,11,3);
  }
  d(1,0,0);d(1,15,7);d(2,0,1);append(a);
}
slot('WEIR');
{
  const q=plate(16,8,1);
  for(let y=0;y<8;y++) {
    const x=10-Math.floor(y*5/7);
    q.box(0,x-4,y,x+4,y);
    q.box(2,x-3,y,x+2,y);
    q.dot(1,x+2,y);
    if(y%3) q.dot(3,x-3+(y&1),y);
    if(y%4===1) q.dot(3,x-1,y);
  }
  q.line(0,0,0,6,3);q.line(0,10,5,15,7);append(q);
}
slot('SLOPE');
// Narrow flanks. Their shadows merge into the water, pines, slate
// screes and coal smoke at the middle of each plate.
for(let n=0;n<16;n++) {
  const q=plate(8,16,n<4?2:1),{line:l,dot:d,box:b,mark:m}=q;
  q.grain(5341+n*77,14,1,n<12?2:0);
  switch(n) {
  case 0: case 1:
    l(1,3,11,5,9,7,9);l(1,6,12,7,11);l(1,4,3,6,4,7,4);
    d(3,6,2+n);b(3,3,7+n,4,7+n);d(3,7,13);break;
  case 2: case 3:
    m(2,n===2?2:7,'..0...','.010..','0100..','.120..','01200.','01210.','00100.','..0...');
    d(3,4,n===2?4:9);l(1,6,5,7,4);break;
  case 4: case 5:
    l(0,2,12,5,6,5,4,7,3);l(2,3,12,5,10,7,5);
    l(3,5,6,6,4,7,4);l(0,5,12,7,7);d(2,5,14);d(2,7,13);
    if(n===5) {l(2,3,6,5,3);l(1,2,10,6,6);} break;
  case 6: case 7:
    l(0,3,3,6,6,7,6);l(0,2,12,4,10,7,9);l(2,3,11,6,9);
    d(2,4,4);d(2,4,6);d(2,6,13);d(2,7,11);break;
  case 8: case 9:
    l(0,3,5,4,5,5,8,7,9);l(2,4,6,5,7,7,8);d(3,6,9);
    l(0,3,11,7,10);l(2,4,12,7,11);d(3,7,11);break;
  case 10: case 11:
    l(2,2,10,6,10);l(2,5,12,7,12);d(2,6,4);d(3,4,10);
    l(0,2,7,3,9,5,9);l(0,6,8,6,5);break;
  case 12: case 13:
    l(0,2,11,4,9,4,8,7,7);l(2,3,12,6,9,7,9);d(2,7,4);
    l(0,3,5,5,4);l(2,3,4,6,3);d(3,5,3);break;
  case 14: case 15:
    l(0,2,9,5,6,7,6);l(2,3,9,6,6,7,6);l(0,3,11,6,13);d(2,7,10);
    d(2,4,2);d(2,6,14);break;
  }
  b(0,0,0,0,15);b(1,1,1,1,14);d(2,1,0);d(2,1,15);append(q);
}
// The paper stops at the outside half-hex. Damask lines under the
// selvage indicate the player has reached the end of the plate.
slot('EDGE');
for(let n=0;n<2;n++) {
  const q=plate(8,8);
  for(let k=-8;k<12;k+=5) q.line(1,k,0,k+7,7);
  if(n!==1) {
    q.box(0,5,0,6,7);q.line(2,6,0,6,7);q.line(1,4,0,4,7);
    q.mark(1,1,'..1..','.121.','12321','.121.','..1..');
  }
  append(q);
}

// Copper sleepers in black ballast. Horizontal movement is split
// across two adjacent 8-pixel rows. In a quote cyan pins trace the
// proposed route. Existing rail on the same ground remains visible.
function steelH(q,state,y,dim=false) {
  if(!state) return;
  for(let i=0;i<8;i++) {
    const slat=(i===1||i===4||i===7);
    q.box(0,i,y-3,i,y+2);
    if(state&1) {
      if(slat)q.box(1,i,y-3,i,y+2);
      q.dot(dim?1:2,i,y-2);q.dot(dim||i%4===0?1:2,i,y+1);
    }
    if((state&2)&&i%4<2) q.box(3,i,y-1,i,y);
  }
}
// Project a half-line from the middle of a cell to the north-east.
// y runs from -12 through 11 in board space.
// Station centre (15.5, 7.5) to (31.5,-16.5).
function steelD(q,state,offset,dim=false) {
  if(!state)return;
  for(let y=0;y<8;y++) {
    const x=5.5-(2*y/3)+offset*16/3;
    const i=Math.floor(x);
    q.box(0,i-3,y,i+3,y);
    if(state&1) {
      if(y%3===1)q.box(1,i-3,y,i+3,y);
      q.dot(dim?1:2,i-2,y);q.dot(dim||y===2?1:2,i+1,y);
    }
    if((state&2) && y%4<2) q.box(3,i-1,y,i,y);
  }
}
slot('RAIL_CAP');
for(let state=1;state<4;state++) {
  const q=plate(16,8,1);q.line(0,0,0,15,7);
  steelD(q,state,1);append(q);
}
slot('RAIL_END');
for(let state=1;state<4;state++) {
  const q=plate(8,16,1);q.grain(127,10,0,1);
  q.box(0,0,0,0,15);steelH(q,state,8);append(q);
}
slot('RAIL_EYE');
for(let d=0;d<4;d++)for(let h=0;h<4;h++) {
  const q=plate(8,8,1);
  q.grain(2974,6,0,1);
  q.oval(0,-1,8,4);
  // If two tracks share a switch but only one is under review, leave
  // the other on the slate ground. Paint the selected arm last.
  if((h&2)&&d===1) {steelD(q,d,0,true);steelH(q,h,8);}
  else {steelH(q,h,8,h===1 && !!(d&2));steelD(q,d,0);}
  // A rivet closes the switch in all valid orientations.
  q.dot(0,0,7);append(q);
}

function fir(q,x,y,t=0) {
  // Cast shadows into the cut before putting in the lit branches.
  q.line(1,x-2,y+1,x+3,y+1);
  q.mark(x-3,y-7,
    '...0...','..010..','..110..','.01200.','..110..','.01210.','0121100','.00100.');
  q.dot(t===1?3:2,x,y-6);q.dot(3,x-1,y-3);
  q.dot(2,x-1,y-2);q.dot(2,x-2,y-1);
}
function ridge(q,x,y,z=0) {
  q.mark(x-5,y-10,
    '.....0.....','....030....','...0320....','..033110...','..022210...',
    '.03221110..','.02101210..','0221101110.','02101100110','01011110110','10111111000');
  q.line(0,x+2,y-4,x+3,y-2,x+5,y);
  if(z) {
    q.mark(x-2,y-9,'..3..','.332.','33221','2231.');
    q.line(1,x-4,y-2,x-2,y-4);q.dot(2,x-3,y-3);
  }
}
function hut(q,x,y,n=0) {
  q.mark(x-3,y-5,'..000..','.02220.','0222120','0011100','.02120.','.00000.');
  if(n) q.dot(3,x+1,y-1);
}
slot('LAND');
// Four alternate centres per terrain. The Orra spends all four
// variations on joining the previous and next bends of the river.
for(let kind=0;kind<8;kind++)for(let v=0;v<4;v++) {
  const q=plate(16,16,kind<2?2:1),{line:l,dot:d,box:b,mark:m,oval:o}=q;
  q.grain(77+kind*213+v*198,20,1,kind<2?3:2);
  switch(kind) {
  case 0: {
    // Bent grass, drystone walls, gorse and chalk bridle paths.
    const y=4+v;
    l(1,-1,y,5,y-2,8,y-2,11,y-3,15,y-3);
    l(3,1,y+1,5,y-1,9,y-1);d(2,6,y-1);
    l(1,0,15,2,12,11,10,15,8);l(3,2,13,7,12);d(3,10,11);
    if(v===1) {
      m(4,4,'..1...','.1311.','132210','123110','0100..','..0...','..0...','.00110');
      m(11,6,'.1.','131','010');
    } else if(v===2) {
      l(0,8,9,8,6);l(1,7,9,9,9);l(0,10,9,10,7,13,7);d(2,11,8);d(3,9,10);
      l(1,0,10,4,8,7,8);d(3,1,9);d(3,11,6);
    } else if(v===3) {
      l(1,1,8,5,6,8,7,11,5);m(4,4,'..0.0..','..000..','.100010','01..00.');
      m(8,10,'.00.','1311','0100');d(3,4,6);
    } else {
      m(2,4,'..1......1.','.131.1..12.','031002.130.','01..120.00.');
      m(9,9,'1.0..','.00.0','11011','001.0');
    }
    break;
  }
  case 1:
    fir(q,3+v,7+(v&1));fir(q,12-(v&1),8-v,1);
    if(v!==3)fir(q,8,11,1);
    if(v===2) {
      m(0,10,'........0..','.....00122.','...012200..','.032000....','..00.......');
      d(3,13,11);d(2,4,10);
    } else fir(q,2+(v&1),13);
    if(v===3) {fir(q,13,15);m(6,11,'..0..','.031.','01310','..0..');}
    else fir(q,13-v,14,1);
    if(!v) fir(q,7,16);
    break;
  case 2:
    l(2,0,5,4,2,10,5,13,2,16,4);
    ridge(q,(v&1)?10:6,10+(v&1),1);
    if(v===0)ridge(q,11,14);
    if(v===1) {
      l(2,0,12,3,9,7,11,12,8,15,12);
      l(0,0,13,3,10,7,12,12,9,15,13);d(3,9,10);
    }
    if(v===2) {
      ridge(q,12,14,1);ridge(q,2,14);
      l(1,7,13,9,9,10,8);d(2,8,10);d(3,10,7);
    }
    if(v===3) {
      m(1,4,'..00..','..03..','.0320.','.0320.','032210','021110','021010',
        '121010','210011','110010','101100');
      d(3,11,9);d(2,12,11);d(2,12,12);
    }
    l(0,0,14,2,13,7,15,12,13,15,14);d(2,5,14);
    break;
  case 3: {
    // Top comes from NE if bit 0, downstream runs SE if bit 1.
    const start=v&1?13:2,end=v&2?13:2;
    for(let j=0;j<16;j++) {
      const i=Math.round(j<8?start+(7.5-start)*j/7.5:7.5+(end-7.5)*(j-7.5)/7.5);
      b(0,i-4,j,i+4,j);b(2,i-3,j,i+2,j);d(1,i+2,j);
      if((j+v)%4!==3)d(3,i-3+(j%3===2),j);
      if(j%4===1)b(3,i-1,j,i,j);
    }
    d(3,6,8);d(1,7,9);d(2,2,9);d(2,13,8);
    break;
  }
  case 4:
    // Burnt ridges and seams of ember. Their silhouettes break up
    // neighbouring plots in the wide banks of charcoal at the mouth.
    l(2,1,4,4,3,7,4,11,2,15,2);
    l(0,0,12,5,10,9,12,15,9);l(2,0,13,4,11,9,13);d(3,6,12);
    if(v===0) {
      o(0,8,7,6,3);o(2,8,6,5,2);o(0,8,6,3,1);
      l(1,3,7,6,8,11,8);l(2,6,9,9,9);d(3,4,6);d(3,9,7);
    } else if(v===1) {
      m(2,2,'....0......','....01.0...','.0..000.0..','..0.00..0..',
        '..000.00...','....00.....','....00...0.','...01.0.0..','..0.0.0.0..','...001000..');
      d(3,9,5);d(2,3,4);d(3,7,8);
    } else if(v===2) {
      m(3,1,'...01......','....11...11','..12.....1.','..01...00..',
        '.020..0120.','.020..0200.','01200.0120.','01000001000','10210021001','01003010100');
      d(3,6,7);d(3,5,3);
    } else {
      for(let j=0;j<3;j++) {
        const x=3+j*5;
        o(0,x,5+2*j,3,2);l(2,x-2,5+2*j,x,4+2*j,x+2,5+2*j);
        d(3,x,4+2*j);
      }
    }
    break;
  case 5:
    o(0,7+v,9,7,3+v%2);o(2,7+v,9,6,2+v%2);l(1,6,8,11,8);
    l(1,2,12,5,11,10,11);b(3,3+v,9,6+v,9);d(3,11,12);
    for(let i=0;i<(v===1?3:6);i++){
      const x=1+(i*6+v)%14,y=3+(i%3)+((i+v)&1);
      l(0,x,y,x,y+3);d(2,x-1,y);d(2,x+1,y+1);
    }
    if(v===1) {
      m(3,7,'.31.....0.','21....0030','...11..01.','.22322..00','...111....');
      b(3,10,10,11,10);
    } else if(v===2) {
      m(1,10,'.0...0..','030.020.','00000100','11111011');
      d(2,3,10);l(3,11,8,13,8);
    } else {
      l(0,9+v,14,9+v,12,8+v,10);l(0,9+v,13,11+v,11);
      if(!v) {l(3,7,11,9,11);d(3,2,6);d(3,11,10);}
    }
    break;
  case 6:
    l(2,0,13,10,7,15,7);l(1,1,12,6,9,14,8);
    hut(q,4+v,8);hut(q,11,9-(v&1),1);
    if(v!==1)hut(q,7+v,14);
    if(v===3) fir(q,2,15);
    d(2,8,3);break;
  case 7:
    l(0,1,11,5,6,15,3,9,9,7,13,1,11);
    o(0,8,8,6,3);l(1,1,10,8,5,14,4);
    l(2,3,11,6,8,10,7,14,4);d(3,7,8);d(3,10,7);
    if(v===1)l(2,8,9,7,12,5,14);
    else if(v===2)l(2,4,8,4,6,2,5);
    else if(!v)l(2,9,6,10,4,8,2);
    d(3,4+v,3);d(2,10+v,12);d(2,6+v,13);
    break;
  }
  append(q);
}


// Twenty silhouettes on a 16-pixel face. The four corners of a
// landmark may be lit in different inks; there is no colour reduction.
// The slash on a chimney or a fallen brick is a deliberate single pixel.
const stationInk=[];
slot('STOP');
for(let i=0;i<20;i++) {
  const q=plate(16,16,1), {line:l,dot:d,box:b,mark:m,oval:o}=q;
  q.grain(i*109,10,1,2);o(0,7,12,9,3);l(2,0,13,3,14,12,14,15,13);
  let ink='5555';
  function chimney(x,y,h) {
    b(0,x-1,y-h,x+1,y);b(2,x,y-h,x,y-1);
    b(0,x-1,y-h-1,x+1,y-h-1);d(3,x,y-h);
  }
  function panes(x,y,n,h=1) {
    for(let k=0;k<n;k++) b(k===1?2:3,x+2*k,y,x+2*k,y+h-1);
  }
  function window(x,y) {
    m(x,y,'00000','03230','01010','03220','00000');
  }
  function clock(x,y) {
    o(0,x,y,4);o(2,x,y,3);o(3,x,y,2);l(0,x,y-2,x,y,x+1,y+1);
  }
  function cross(x,y) {
    b(0,x-1,y,x+1,y+4);l(3,x,y,x,y+4);l(3,x-1,y+1,x+1,y+1);
  }
  function roof(x,y,n) {
    b(0,x,y+3,x+n,y+8);
    for(let k=0;k<=n;k++) {
      const j=Math.min(k,n-k);
      d(0,x+k,y+3-Math.min(3,j));d(2,x+k,y+4-Math.min(3,j));
    }
    b(1,x+2,y+2,x+n-1,y+3);b(2,x+1,y+4,x+n-1,y+4);
    b(1,x+1,y+6,x+n-1,y+7);panes(x+2,y+6,Math.floor((n-2)/2),2);
  }
  if(i<3) {
    ink=['0555','5550','3505'][i];
    // The headframe and its two counterweights sit above wet slag.
    l(0,1,11,5,4,8,5,13,13);l(0,0,11,4,4,6,6,10,12);
    l(2,1,11,4,6);l(2,3,12,6,6,7,12);l(3,6,7,4,12);
    l(2,7,6,12,12);l(0,8,7,11,8,13,12);d(3,11,10);
    m(1,0,'..0000..','.023320.','02011020','03023030','03032030','02011020','.023320.','..0000..');
    chimney(13,10,5);
    m(8,7,'...00...','..0200..','.022110.','03322210','00000000','02331120','01111010','00000000');
    l(0,0,13,7,13);for(let n=0;n<=i;n++)d(3,1+n*2,13);
  } else if(i===3) {
    ink='3055';
    chimney(3,7,4);
    l(0,1,7,4,4,13,4,15,7);l(2,0,8,4,5,13,5,15,7);
    b(1,1,8,14,12);l(3,1,8,14,8);l(2,1,9,14,9);
    m(3,10,'0000000000','0320330320','0320330320','0000000000','2222222222');
    m(6,1,'0000','0230','0300','0000','2112','3333');
  } else if(i===4) {
    ink='3650';
    m(6,1,'...00.','..0330','..0220','..0200','.0210.','.0210.','.0200.','02210.');
    for(const y of [5,8]) {
      l(0,1,y,14,y);l(2,2,y+1,13,y+1);d(3,3,y);d(3,12,y);
    }
    l(0,4,13,7,6,10,13);l(2,5,12,7,8,9,12);
    m(10,10,'.0000.','022220','000000','031230','000000');
    l(2,0,12,6,12);l(2,2,2,1,4);d(3,4,3);d(3,14,1);
  } else if(i===5) {
    ink='0055';
    // Copper spires, a great clock and the lit concourse on the Orra.
    m(0,0,'...0........0...','..020......020..','..030......030..',
      '..121..00..121..','.02220033002220.','.03213033031230.',
      '0101002112001010','0222211111122220','0000222222220000',
      '0330233333320330','0230110110110230','0310300330030130',
      '0310300330030130','0000000000000000','..222222222222..','....00000000....');
    m(5,0,'..00..','.0230.','023320','021320','032230','.0220.');
    d(3,1,5);d(3,14,5);
  } else if(i===6) {
    ink='6336';
    m(1,2,'..00..','.0110.','.0220.','022220','030230','030230','000000','011210','031230','032230','031230','000000');
    m(6,5,'...00.....','..0210....','.023210...','022332110.',
      '0322222210','0000000000','0230203200','0330203200','0330203200','0000000000');
    cross(4,0);d(3,9,12);
  } else if(i===7) {
    ink='3366';
    ridge(q,11,12,1);ridge(q,4,12);
    m(1,0,'.......0......','......030.....','......030.....','.....0320.....',
      '.....0320.....','....032210....','....030201....','...03001010...',
      '...02001010...','..0200000110..','..0200220210..','.010020200210.',
      '.000230010011.','00002320000000','11100022010101','00000001100000');
    d(3,6,12);d(3,8,10);d(3,9,14);
  } else if(i===8) {
    ink='2555';chimney(12,10,7);chimney(8,9,6);
    m(0,5,'....000......0..','...02220....030.','..0233330000200.',
      '.02222111111110.','0000000222222210','.031230000000000','.032230332323330','.000000121212110','.022222222222220','..000000000000..');
    d(3,2,3);d(2,4,2);d(3,14,1);
  } else if(i===9) {
    ink='3335';
    for(let k=0;k<3;k++) {
      const x=1+4*k,y=k===1?2:4;
      m(x,y,'..0..','.030.','03320','02210','03210','03210','03210','03210','00100');
      b(0,x+1,y+8,x+3,13);
    }
    l(2,2,12,10,12);m(9,10,'..0000.','.022120.','0222120','0333220','0000000');
    d(3,5,4);d(3,12,6);
  } else if(i===10) {
    ink='2556';chimney(12,10,8);
    m(0,3,'....000........','..0122210......','.023322210.....','02222222110....','0000000000000..',
      '02312221220220.','02312221220120.','022122212203210','022111111203310','012222222200010','000000000000000');
    d(3,6,1);d(2,8,2);
  } else if(i===11) {
    ink='3355';
    m(4,0,'...00...','..0330..','...00...','..0220..','.033220.','03222210','02222110','00000000');
    roof(0,6,15);b(3,3,10,12,10);b(0,7,11,9,13);b(2,0,14,15,14);
  } else if(i===12) {
    ink='5550';
    for(let x of [1,10])m(x,2,'..0..','.020.','.030.','02220','00000','01310','01310','02220','01310','01310','00000');
    roof(4,4,7);l(0,0,13,15,13);l(2,4,14,12,14);d(3,7,2);d(3,8,3);
  } else if(i===13) {
    ink='6536';
    m(2,2,'.....00.....','....0220....','...033310...','..0321210...',
      '.032211210..','03322222210.','000000000000','031220122230','021120112220','023230232220','032230232230','000000000000');
    b(2,1,13,14,13);l(2,2,15,11,15);d(3,12,15);d(3,5,0);
  } else if(i===14) {
    ink='1155';fir(q,3,9,1);fir(q,12,9);fir(q,7,8);
    for(let j=0;j<3;j++) {
      const x=2+j*4,y=j===1?8:10;
      b(0,x,y,x+6,y+3);b(2,x+1,y+1,x+5,y+2);d(3,x+1,y+1);d(1,x+2,y+1);
    }
    l(2,0,14,14,14);
  } else if(i===15) {
    ink='1550';fir(q,3,10);fir(q,5,8,1);chimney(12,10,6);roof(5,5,9);
    m(1,8,'..00..','.0230.','032230','023320','.0220.','..00..');d(3,12,3);
  } else if(i===16) {
    ink='1535';fir(q,4,9,1);roof(5,4,10);clock(5,10);d(3,5,8);d(3,4,9);d(3,6,9);
    l(2,0,14,11,14);d(3,6,14);
  } else if(i===17) {
    ink='3655';
    m(2,1,'..........030','.........0320','........03210','.......03210.','......03210..','.....03210...','....03210....','...02210.....','...0110......','...03020.....','..030.020....','.030...020...','030..0..020..');
    d(3,4,2);l(2,1,13,11,13);d(2,14,5);
  } else if(i===18) {
    ink='6350';
    o(0,8,8,6);o(2,8,8,5);l(3,4,7,5,5,8,4);l(0,9,2,12,8);
    b(0,1,8,14,13);b(2,2,9,13,9);b(1,3,10,12,12);panes(4,10,4,2);
    l(2,1,13,14,13);d(3,2,3);d(3,8,1);
  } else {
    ink='6655';o(0,7,7,7);o(2,7,7,6);o(0,7,7,5);o(1,7,7,4);
    m(2,4,'.....2.....','...22222...','.223303322.','23330303332','.223303322.','...22222...','.....2.....');
    l(2,1,13,13,13);l(3,4,14,10,14);d(3,13,2);d(3,2,3);
  }
  append(q);stationInk.push(...ink.split('').map(Number));
}
assert.equal(stationInk.length,80);

// A few more engravings break up long runs of the same landscape.
// These small finds use the colours of the land, never a station ink.
slot('CAMEO');
for(const kind of [0,1,2,4,5,7]) {
  const q=plate(16,16,kind<2?2:1),{line:l,dot:d,box:b,mark:m,oval:o}=q;
  q.grain(929+kind*17,22,1,kind<2?3:2);
  switch(kind) {
  case 0: // A ruined mill. The lower sail is missing.
    l(1,0,12,6,10,13,10,15,11);l(3,3,13,7,12,14,12);
    m(3,1,'..0......0..','..00....021.','...10..021..','....1000....',
      '....0130....','...011010...','..01.02110..','.021.020010.',
      '012.0120101.','....011010..','....000000..');
    d(3,8,7);d(3,10,8);break;
  case 1: // A stag at the edge of the forest
    fir(q,3,9);fir(q,13,9,1);
    m(3,2,'.0..0......','0.00.0.....','.0..0......','..00.......',
      '..020......','.00000.....','...0121110.','...00001001','...0...00..',
      '..0....0.0.','..0....0.0.');
    l(1,2,14,11,14);d(3,5,6);d(3,10,8);break;
  case 2: // Cut stone aqueduct under the peaks
    ridge(q,10,10,1);ridge(q,4,11);
    m(0,7,'1222322223222122','0000000000000000','2100122100122100',
      '1000011000011000','2000012000012000','2000012000012000','2100012100012100');
    l(2,1,15,4,14,12,15);d(3,6,10);break;
  case 4: // The ribbed remains of the burn
    o(0,8,10,7,4);l(2,1,13,5,11,11,11,14,12);
    m(1,2,'.............','....2..2.....','...2...2..2..','..21..21..2.2',
      '..21..2..2..2','..12.2..2..2.','.00212121120.','132223222200.',
      '0002010010...','..0.....0....');
    d(3,9,8);d(3,5,3);d(3,11,4);break;
  case 5: // A half-sunk skiff
    o(0,7,10,7,4);o(2,7,10,7,3);
    l(0,2,8,2,3);l(0,4,7,5,4);d(2,2,2);
    m(3,3,'........0..','.......0...','......0....','.....0.....',
      '.11.011111.','02202222220','.000000000.','..0111100..');
    l(0,9,7,3,12);d(3,6,9);b(3,7,12,10,12);d(2,13,5);break;
  case 7: // A corona, visible only from the road
    o(0,7,8,6);o(2,7,8,5);o(1,7,8,4);o(0,7,8,3);
    l(0,14,4,11,7,7,10,2,10,1,12);
    l(3,13,4,10,7,6,9,4,9,2,11);
    d(3,5,4);d(3,8,13);d(3,11,11);d(2,7,1);break;
  }
  append(q);
}

// A permutation in ROM lets a seed vary the local details without
// either consuming campaign randomness or hashing each pan on the CPU.
const local=Array.from({length:256},(_,n)=>n);
let shuffle=0x51a7;
for(let i=255;i>0;i--) {
  shuffle=(Math.imul(shuffle,1664525)+1013904223)>>>0;
  const j=(shuffle>>>8)%(i+1);
  [local[i],local[j]]=[local[j],local[i]];
}

// The fold-out timetable uses one cell per 8 by 8 tile. Odd rows
// start one tile later. Mirroring on even rows places the two centres
// exactly four pixels apart without changing the Game Boy window.
bank=overview;
slot('MARGIN');
single('00000120','01000120','00100100','00011320','00012320','00100100','01000120','00000120');
single('00000110','00000110','00000110','00000110','00000110','00000110','00000110','00000110');
single('00000110','00000110','00000110','00000110','00000110','00000110','00000110','00000110');
single('11001100','01100110','00110011','10011001','11001100','01100110','00110011','10011001');
slot('LOWLAND');
single('11221111','12222211','22222221','22322222','22221222','12222221','11222111','11121111');
single('11011111','12112111','21012101','21001211','22120100','22102211','10010200','11110111');
single('11011111','12201111','23001011','22011201','20101000','01000101','01110010','11111011');
single('12111111','11211111','11111111','11112111','22111111','11221111','11111111','11111111');
single('11111111','12110111','11101111','22101201','12011100','00000211','12000111','11111111');
single('11111111','10110111','11011011','11100111','12222211','11112211','11221111','11111111');
single('11111111','11011111','10201111','02220111','01010110','00001000','11111111','11111111');
single('11111111','11111111','11001101','10000201','00221011','12001111','00011111','11111111');
for(let v=0;v<4;v++) {
  const q=plate(8,8,1);
  for(let i=0;i<8;i++) {
    const x=i<4?(v&1?3:0):(v&2?3:0);
    const dx=Math.round((x-1.5)*Math.abs(i-3.5)/3.5+1.5);
    q.box(0,dx-2,i,dx+2,i);q.box(2,dx-1,i,dx+1,i);q.dot(3,dx,i);
  }
  append(q);
}
slot('STATION');
single('11011111','02301111','02021111','03200111','02120111','02330111','00000111','11111111');
single('11111111','00001111','23220111','00000111','03230111','02220111','00000111','11111111');
single('11111111','02301111','00001111','03201111','02001111','23200111','00000111','11111111');
single('03011111','23230111','02200111','33330111','03300111','23230111','00000111','11111111');
single('03001111','23201111','03001111','02200111','22230111','03030111','00000111','11111111');
single('10301111','00300111','02220111','23030111','30030111','02220111','20000111','00011111');
single('11111111','30201111','32300111','22220111','00000111','23330111','00000111','11111111');
single('11111111','02301111','23220111','22220111','00000111','23330111','00000111','11111111');
single('11011111','22001111','32020111','03120111','23001111','02330111','00000111','11111111');
single('11111111','03001111','23201111','30320111','23201111','02001111','00000111','11111111');
single('11111111','11111111','11111111','11111111','11111111','11100110','11103201','11100011');

// Edge masks, one bit per compass ray. A lit ring denotes an actual
// stop. Open squares indicate a station where the train passes by.
slot('GRID');
for(let state=0;state<3;state++) for(let n=0;n<64;n++) {
  const q=plate(8,8,1);
  if(n&1) q.line(0,2,3,1,0);
  if(n&2) q.line(0,3,3,4,0);
  if(n&4) q.line(0,1,4,0,4);
  if(n&8) q.line(0,2,4,7,4);
  if(n&16) q.line(0,2,4,1,7);
  if(n&32) q.line(0,3,4,4,7);
  if(n&1) q.line(2,1,3,0,0);
  if(n&2) q.line(2,2,3,3,0);
  if(n&4) q.line(2,1,3,0,3);
  if(n&8) q.line(2,2,3,7,3);
  if(n&16) q.line(2,1,4,0,7);
  if(n&32) q.line(2,2,4,3,7);
  if(n) q.box(2,1,3,2,3);
  if(n&48) q.box(2,1,4,2,4);
  if(state===1)q.mark(0,1,'.00..','03300','30030','30030','03300','.00..');
  if(state===2)q.mark(0,1,'0000','2222','0..0','0..0','2222','0000');
  append(q);
}
assert(overview.length<=256);
assert(details.length<=343);

// The cursor, the surveyor's pin, the point of departure and the
// engine travel above the chart. No row needs more than 10 objects.
bank=objects;
single('03300330','31000013','30000003','00000000','00000000','30000003','31000013','03300330');
single('32200223','20000002','20000002','00000000','00000000','20000002','20000002','32200223');
single('00111100','01233210','01222210','00122100','00011000','00111100','01233210','00111100'); // anchor
single('01111110','01233210','01222210','01211110','01210000','01110000','01000000','00000000'); // owned
single('01111100','01233210','01232210','01232210','01222210','01232210','01111110','00000000'); // alarm
single('00000000','00001110','00013310','00123100','11221000','12310000','01100000','00000000'); // surveyed
single('00011000','00133100','01233210','12211221','01122110','00133100','00011000','00000000'); // here
single('01100100','13211110','12212210','11111231','13222331','11222110','01313100','00101000'); // locomotive
single('00000110','01100130','13211110','12212210','11111231','13222331','11122110','01313100');
single('00000000','00011000','00133100','01122110','00133100','00011000','00000000','00000000');
single('00000000','00000000','00010000','00131000','00010000','00000000','00000000','00000000');
// The two sleepers under the flag distinguish a rail stop in the field.
single('00000000','00111100','01233210','01211210','01233210','11111111','12222221','01111110');
single('01111110','01233210','01222210','01211110','01210000','11111111','12222221','01111110');
single('01111100','01233210','01232210','01222210','01233210','11111111','12222221','01111110');

function bytes(name,data,kind='uint8_t',width=16) {
  const list=[];
  for(let k=0;k<data.length;k+=width)list.push('    '+data.slice(k,k+width).join(',')+',');
  return 'static const '+kind+' '+name+'[]={\n'+list.join('\n')+'\n};\n';
}
let out='/* Generated by campaign/scenery/atlas.mjs. */\n';
for(const [name,n] of Object.entries(numbers))out+='#define AT_'+name+' '+n+'u\n';
out+='#ifdef ATLAS_PLATES\n';
out+=bytes('survey_inks',colors(palette),'uint16_t',4);
out+=bytes('survey_lamps',colors(signalInk),'uint16_t',4);
out+=bytes('survey_face',details.flat());
out+=bytes('survey_fold',overview.flat());
out+=bytes('survey_objects',objects.flat());
out+='#else\n';
out+=bytes('station_inks',stationInk,'uint8_t',4);
out+=bytes('terrain_details',local);
out+='#endif\n';
writeFileSync(process.argv[2],out);
console.log('Atlas plates: '+details.length+' detail, '+overview.length+' folded, '+objects.length+' objects');
