// Hand-cut OBJ cels for the House of Hours. A body faces right in the atlas.
// The overview cuts are drawn at their final size so feet and eyes stay legible.
import {encode,sheet} from '../mine/press.mjs';

const species = [
  ['BELL_MITE',1,bellMite],
  ['FLINTBACK',2,flintback],
  ['GIANT_FUNGUS',3,giantFungus],
  ['GIANT_OOZE',5,giantOoze]
];

function bellMite(phase) {
  const a=sheet(16,24),{dot:d,rect:b,line:l,oval:o,poly:f}=a;
  const y=phase ? 1 : 0;
  l(1,6,15,2,16,1,21-y);l(2,6,16,3,17,1,21-y);
  l(1,9,15,11,18-y,15,20);l(2,9,16,11,19-y,15,20);
  l(1,5,16,5,19+y,3,22);l(2,6,16,6,19+y,4,22);
  l(1,11,15,10,20-y,12,22);l(2,12,15,11,20-y,13,22);
  f(1,1,15,3,11+y,4,7+y,7,5+y,10,6+y,12,12+y,15,14,15,16,2,17);
  f(2,2,14,5,12+y,6,7+y,9,7+y,10,12+y,13,14,12,15);
  l(3,5,12+y,6,8+y,7,7+y);b(3,2,14,10,14);d(3,13,15);
  o(1,7,5+y,2,1);d(2,7,5+y);d(3,7+y,17);
  l(2,12,13,14,10,15,10+y);d(3,15,10+y);
  return a;
}

function flintback(phase) {
  const a=sheet(16,24),{dot:d,rect:b,line:l,poly:f}=a;
  const t=phase ? 1 : 0;
  f(1,0,16,2,18,5,18,7,20,10,19,12,17,15,18,15,15,14,13,8,12,3,13);
  f(2,1,16,4,17,6,15,11,15,13,16,15,16,13,17,10,17,7,19,4,18);
  l(1,4,17,3,20+t,1,21+t);l(2,5,17,4,21+t,1,22+t);
  l(1,10,17,11,20-t,14,21-t);l(2,9,17,10,21-t,14,22-t);
  for(const [x,y] of [[2,11],[6,7+t],[10,9],[13,13]]){
    f(1,x-2,15,x,y,x+2,y+3,x+2,16);
    f(2,x-1,15,x,y+2,x+1,y+4,x+1,15);
    l(3,x-1,14,x,y+1);
  }
  b(3,13,15,14,15);d(1,14,17);d(3,7,19);
  return a;
}

function giantFungus(phase) {
  const a=sheet(32,32),{dot:d,rect:b,line:l,oval:o,poly:f}=a;
  const lean=phase===2 ? 3 : 0, dip=phase===2 ? 3 : phase;
  const stagger=phase===1 ? 2 : 0;
  // Four root joints, layered behind the striped stalk.
  f(1,10,18,15,18,12,25,9-stagger,28,7-stagger,28,8,25);
  l(2,14,20,10,25,8-stagger,27);d(3,8-stagger,27);
  f(1,17,18,20,20,21,25,25-stagger,28,24-stagger,29,19,27);
  l(2,19,22,20,25,23-stagger,27);
  f(1,11,18,21,17,20,22,23,25,21,27,17,25,15,26,10,25,12,22);
  f(2,13,19,19,18,18,22,20,25,17,24,15,25,12,24,14,22);
  l(3,16,17,15,22,14,24);l(1,17,20,16,22,16,24);
  l(1,13,23,11,27+stagger,8,29,8,30,12,30,15,27,16,24);
  l(2,14,24,13,27+stagger,11,29);d(3,10,29);
  l(1,18,23,20,27-stagger,23,28,24,30,20,30,17,27,16,24);
  l(2,18,24,19,27-stagger,22,29);d(3,22,29);
  // A curled red cap and pale downward gills.
  f(1,1+lean,12+dip,3+lean,8+dip,8+lean,4+dip,13+lean,2+dip,
    21+lean,3+dip,27+lean,7+dip,29+lean,11+dip,27+lean,15+dip,
    21+lean,17+dip,11+lean,18+dip,5+lean,16+dip);
  f(2,2+lean,12+dip,5+lean,7+dip,11+lean,4+dip,20+lean,4+dip,
    26+lean,8+dip,28+lean,11+dip,25+lean,13+dip,18+lean,11+dip,
    11+lean,12+dip,6+lean,14+dip);
  l(3,5+lean,9+dip,10+lean,6+dip,15+lean,5+dip);
  l(3,23+lean,6+dip,26+lean,8+dip);
  for(const [x,y] of [[8,10],[13,8],[19,7],[22,10],[25,11]]){
    d(3,x+lean,y+dip);d(3,x+lean+1,y+dip);
  }
  for(let x=6;x<=24;x+=3)l(2,x+lean,14+dip,x+lean+1,16+dip);
  o(1,20+lean,15+dip,5,3);b(3,18+lean,14+dip,19+lean,15+dip);
  b(3,22+lean,13+dip,23+lean,14+dip);
  if(phase===2)l(3,25,12+dip,29,11+dip,31,9+dip);
  return a;
}

function giantOoze(phase) {
  const a=sheet(32,32),{dot:d,rect:b,line:l,poly:f,oval:o}=a;
  const crest=phase===2 ? -2 : phase, roll=phase===2 ? 3 : phase;
  // The weight sits in a broad skirt and climbs forward into a breaking wave.
  f(1,1,27,3,22,7,21,9,16,10,10,15,6+crest,20+roll,5+crest,
    24+roll,7+crest,27+roll,11,24+roll,14,21+roll,13,23+roll,19,
    27+roll,20,31,24,30,28,25,30,20,29,15,31,10,30,5,30);
  f(2,2,27,4,23,9,22,10,16,12,10,16,7+crest,20+roll,6+crest,
    23+roll,8+crest,26+roll,11,24+roll,12,20+roll,11,19+roll,14,
    21+roll,19,26+roll,21,30,24,29,27,24,29,20,28,15,30,9,28,5,29);
  l(3,10,17,12,12,15,9+crest,19+roll,8+crest,23+roll,9+crest);
  l(3,11,15,13,11,16,9+crest,18,9+crest);
  o(1,16+roll,19,5,4);o(2,16+roll,19,4,3);
  o(3,17+roll,19,3,2);b(1,18+roll,19,19+roll,20);
  l(1,3,27,9,25,12,27,19,25,24,26,29,24);
  l(3,5,26,9,24,12,25);l(3,21,25,25,24,28,25);d(3,15,28);
  d(3,18,12);d(3,14,22);
  if(phase===2){l(3,23,11,26,8,30,8,31,10);d(3,31,13)}
  return a;
}

const overview = {
  BELL_MITE: [
    ['...22...','..2332..','..2312.3','.233322.','1232321.','.22121..','23.2.23.','........'],
    ['........','...23...','..2312.3','..2322..','.233322.','1232321.','.2.231..','2...2.2.']
  ],
  FLINTBACK: [
    ['........','...3....','.3.32.3.','.322232.','12222123','.2112321','23.1.23.','........'],
    ['........','....3...','..3.2.3.','.232322.','12222213','.213231.','2..12...','..2...2.']
  ],
  GIANT_FUNGUS: [
    ['................','.....12221......','..1223332221....','.123332232321...','12322222222321..','122223221312321.','.1212331231321..','..11212121211...','.....23221......','..22.23221.22...','...222323221....','....2121212.....','..22212.22122...','..2212...22212..','.22221....22221.','................'],
    ['................','.....122211.....','..1223322321....','.123322232321...','12322222222321..','122223221312321.','.1212331231321..','..11212121211...','.....23221......','...2.23221......','...2223232222...','...22121122.....','....212.2221....','...2212...2221..','..22221....2221.','................'],
    ['................','................','.......12221....','....1223332221..','..123332232321..','.12322222222321.','.122223221312321','..1212331231321.','...11212121211..','.....232221.....','...222322222....','...221211221....','..22212.22122...','..2212...22212..','.22221....22221.','................']
  ],
  GIANT_OOZE: [
    ['................','.........1221...','.......1233321..','......123232321.','.....1232212132.','.....13221..11..','.....132221.....','....12312112....','...1232123322...','...132212312221.','..12322223222221','.132222122232321','1233233122322221','122222223222221.','.1122112112211..','................'],
    ['................','..........121...','........123321..','.......12323231.','......1232212131','......13221..11.','.....1232221....','....123212112...','...12322123322..','..1232221231221.','.123232223232221','1232222212222321','1323322112222221','.12222223322221.','..112211211221..','................'],
    ['................','..........1221..','........1233331.','.......123232233','.......13221.112','......12321...1.','.....1232221....','....123212112...','...12322123322..','..1232221231221.','.123232223232221','1232222212222321','1323322112222221','.12222223322221.','..112211211221..','................']
  ]
};

function nonemptyPieces(art) {
  const parts=[];
  for(let y=0;y<art.h;y+=8){
    let left=art.w,right=-1;
    for(let row=y;row<y+8;row++)for(let x=0;x<art.w;x++)if(art.ink[row*art.w+x]){
      left=Math.min(left,x);
      right=Math.max(right,x);
    }
    if(right<0)continue;
    const count=Math.ceil((right-left+1)/8);
    // Align an 8px-tall strip to the ink, saving entries shared by
    // claws, spores and the edge of the cap on the same scanlines.
    const start=Math.min(left,art.w-count*8);
    for(let i=0;i<count;i++){
      const x=start+i*8;
      parts.push({x,y,pixels:art.read(x,y)});
    }
  }
  return parts;
}

function narrow(body) {
  const a=sheet(16,32);
  for(let y=0;y<a.h;y++)for(let x=0;x<a.w;x++){
    // Keep lit facial features and the edge of both feet in a head-on cut.
    a.dot(Math.max(body.ink[y*32+x*2],body.ink[y*32+x*2+1]),x,y);
  }
  return a;
}

export const hoursActorStamps=species.flatMap(([name,palette,draw],kind)=>{
  const large=kind>=2;
  return overview[name].flatMap((_,index)=>{
    const body=draw(index);
    const drawings=large ? [['',body],['_NARROW',narrow(body)]] : [['',body]];
    return drawings.map(([form,art])=>({
      name:`${name}_${index}${form}`,palette,width:art.w,height:art.h,
      parts:nonemptyPieces(art)
    }));
  });
});

export function hoursActorHeader(stamps) {
  const rows=[],tiles=[],pieces=[];
  function add(name) {
    const parts=stamps[name];
    if(!parts?.length||parts.length>16)throw Error('Invalid Hours OBJ stamp '+name);
    const first=pieces.length;
    for(const {packed,x,y} of parts)pieces.push(`    {${packed},${x},${y}},`);
    return `{${first},${parts.length}}`;
  }
  for(const [name,palette] of species) {
    const poses=overview[name].map((lines,index)=>{
      const width=lines.length;
      const a=sheet(width,width);
      if(lines.some(line=>line.length!==width))throw Error(name+' has a malformed overview cel');
      a.stamp(0,0,...lines);
      const start=tiles.length, key=`${name}_${index}`;
      for(const {pixels} of a.tiles())tiles.push(encode(pixels));
      const full=add(key), slim=width===16?add(key+'_NARROW'):'{0,0}';
      return `{${start},${full},${slim}}`;
    });
    if(poses.length===2)poses.push(poses[1]);
    rows.push(`    {${palette}, {${poses.join(', ')}}},`);
  }
  if(pieces.length>255)throw Error('Hours OBJ stamp index overflow');
  if(tiles.length>57)throw Error('Overview cels would overlap the settlement sky');
  return `/* Generated by campaign/hours/actors.mjs. */
static const ActorCut hours_actor_cuts[] = {
${rows.join('\n')}
};
static const ZoomObjPiece hours_actor_pieces[] = {
${pieces.join('\n')}
};
static const uint8_t hours_actor_tiles[][16] = {
${tiles.map(row=>'    {'+row.join(',')+'},').join('\n')}
};
`;
}
