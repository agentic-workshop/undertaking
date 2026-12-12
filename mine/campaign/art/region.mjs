import {page,road,random} from './pens.mjs';

// The royal survey, drawn as if hand tinted after the railway went in.
// Ochre sleepers run from the three pits down to the sprawling basilica.
// Low ground lies in pine shadow, the watershed in wine and amethyst.
export function region(plan){
  const a=page(14,[
    '101227 28354e 526384 9a92ab', // scree
    '111328 1c3441 396055 82915f', // heath
    '110f23 3e2742 824457 c77a61', // sandstone
    '0f1428 163655 1e7784 68cbbe', // water
    '170f24 572238 bc4649 ff9c55', // tile and rail
    '140e20 543145 b66850 ffce77', // lamp
    '110b23 39254d 08bc97 baffb7'  // anomaly
  ]);
  const {dot:d,box:b,line:l,plane:f,oval:o,stamp:s,hatch:h,lock,cel}=a;
  const rng=random(3328+plan*512);
  const K=8,B=5,S=6,L=7,N=9,P=10,T=11,R=13,M=14,D=15,E=18,A=2,W=3;
  const positions=Array.from({length:35},(_,i)=>[15+(i%7)*20+((i/7|0)&1)*10,15+(i/7|0)*20]);
  const plots=road[plan].map(i=>positions[i]);
  b(B,0,0,159,111);
  b(N,0,12,159,111);
  for(let i=0;i<180;i++){
    let x=rng(170)-5,y=10+rng(104);
    o([P,N,P,R,B][rng(5)],x,y,3+rng(12),1+rng(5));
  }
  for(let i=0;i<900;i++){
    const x=rng(160),y=rng(104)+8;
    if(rng(3)) b(rng(3)?N:P,x,y,x+rng(3),y);
    else d(rng(4)?B:T,x,y);
  }
  function crag(x,y,w,h,snow=true){
    const side=snow?S:M,light=snow?L:D;
    f(K,x-w,y,x-4,y-h+5,x,y-h,x+5,y-h+7,x+w,y+1);
    f(B,x,y-h+1,x+2,y-h+6,x+4,y-h+7,x+w-2,y-1,x+3,y-2);
    f(side,x-w+2,y-1,x-4,y-h+7,x,y-h+1,x-1,y-h+6,x-4,y-3);
    l(B,x-1,y-h+5,x-2,y-h+10,x-4,y-2);
    l(K,x+2,y-h+6,x+3,y-h+9,x+5,y-h+10,x+w-2,y);
    l(light,x-4,y-h+6,x-2,y-h+4,x,y-h+1,x+2,y-h+4);
    d(side,x-6,y-2);d(side,x+2,y-4);
    l(B,x-w+2,y+1,x-2,y+1,x+2,y);
  }
  for(let i=-1;i<19;i++){
    const x=9*i+rng(5),y=9+rng(12);
    crag(x,y,9+rng(6),12+rng(13),(plan%4)!==1 && i%6!==0);
  }
  for(const [x,y] of [[2,42],[13,54],[145,32],[156,54],[147,99],[157,96],[16,98],[2,105],[67,81]]){
    crag(x,y,9,14,(plan+x)%2);
  }
  function pine(x,y,lit){
    b(K,x-2,y,x+2,y);
    l(K,x-3,y-1,x-1,y-4,x,y-7,x+1,y-4,x+2,y-3,x+1,y-3,x+3,y-1,x-3,y-1);
    b(N,x-1,y-4,x+1,y-1);
    l(lit?T:P,x,y-6,x-1,y-4); d(P,x,y-5);
    b(P,x-2,y-2,x-1,y-2);d(P,x,y-3);
    d(K,x,y+1);
  }
  for(const [x,y] of positions){
    if(rng(3)) for(let i=0;i<6;++i) pine(x-7+rng(15),y-3+rng(12),i===0);
    else for(let i=0;i<15;i++){
      const u=x-7+rng(15),v=y-5+rng(11);
      l(i%3?P:N,u,v,u+1,v+1,u+3,v+1);d(i%4?P:T,u+1,v);
    }
  }
  // Distinct courses of the river and the reservoir on its lower reach.
  const bends=[
    [[-2,75],[18,71],[35,59],[54,56],[87,62],[98,78],[121,89],[127,115]],
    [[-4,42],[23,46],[38,59],[69,65],[88,50],[113,47],[146,60],[164,59]],
    [[13,-2],[30,20],[26,45],[44,63],[56,78],[53,95],[62,116]],
    [[124,-2],[118,23],[128,37],[105,54],[91,67],[94,85],[76,116]]
  ][plan%4].map(([x,y],i)=>[
    x+(i===0 ? 0 : (plan>>2)*(i%2 ? 3 : -2)),
    y+(i===0 ? 0 : (plan>>2)*(i%3 ? 2 : -4))
  ]);
  const stream=(width,c,offset=0)=>{
    for(let j=0;j<bends.length-1;j++){
      const [x,y]=bends[j], [u,v]=bends[j+1],length=Math.max(Math.abs(u-x),Math.abs(v-y));
      for(let n=0;n<length;n++){
        const cx=Math.round(x+(u-x)*n/length),cy=Math.round(y+(v-y)*n/length);
        o(c,cx,cy+offset,width,width);
        if(width===2 && n%5===0) b(rng(2)?19:17,cx-1,cy,cx+rng(3),cy);
      }
    }
  };
  stream(5,K); stream(4,P,-1); stream(4,17); stream(2,18,-1);
  const [lakeX,lakeY]=bends[bends.length-1];
  for(let i=0;i<5;i++) {
    o(17,lakeX-i*2,lakeY-i,22-i*2,17-i*2);
    o(18,lakeX-i*2,lakeY-i,20-i*2,16-i*2);
  }
  for(let i=0;i<42;i++){
    const x=lakeX-15+rng(30),y=lakeY-12+rng(22);
    b(i%4?17:19,x,y,x+rng(5),y);
  }
  // Pointy hexes. Hairlines break at the compass points to keep the grid
  // legible without boxing in the landmarks.
  for(const [x,y] of positions){
    l(K,x-10,y-6,x-10,y+6,x,y+13,x+10,y+6,x+10,y-6,x,y-13,x-10,y-6);
    l(B,x-9,y-6,x-1,y-12);l(B,x+1,y-12,x+8,y-7);
    d(L,x,y-13); d(S,x-10,y-6);d(S,x+10,y-6);
    l(N,x+9,y-3,x+9,y+3);
  }
  function track(j,k){
    const [x,y]=plots[j],[u,v]=plots[k],length=Math.max(Math.abs(u-x),Math.abs(v-y));
    const dx=+(Math.abs(v-y)>Math.abs(u-x)),dy=1-dx;
    for(let r=-2;r<=2;r++) l(K,x+r*dx,y+r*dy,u+r*dx,v+r*dy);
    for(let i=0;i<=length;i+=3){
      let p=Math.round(x+(u-x)*i/length),q=Math.round(y+(v-y)*i/length);
      l(M,p-dx*2,q-dy*2,p+dx*2,q+dy*2);
    }
    l(D,x-dx,y-dy,u-dx,v-dy);
    l(13,x+dx,y+dy,u+dx,v+dy);
    for(let i=0;i<=length;i+=4)d(0,Math.round(x+(u-x)*i/length),Math.round(y+(v-y)*i/length));
  }
  for(const [u,v] of [[0,5],[1,4],[4,5],[2,3],[3,5]]) track(u,v);
  const [tx,ty]=plots[5];
  // The sleeping caldera. A mint pinprick illuminates the split in the rock.
  const [mx,my]=plots[7];
  crag(mx-5,my+7,9,17,true);
  crag(mx+7,my+8,11,16,true);
  f(K,mx-10,my+8,mx-5,my-1,mx-3,my-10,mx,my-13,mx+4,my-6,mx+6,my+1,mx+10,my+7);
  l(S,mx-8,my+5,mx-5,my,mx-4,my-5,mx,my-12,mx+2,my-9);
  l(29,mx-4,my+5,mx-1,my-2,mx-2,my-6,mx,my-10,mx+2,my-2,mx+6,my+4);
  l(30,mx-2,my+4,mx+1,my-1,mx-1,my-4,mx,my-8);
  o(29,mx,my,5,2);o(30,mx,my,3,1);b(28,mx,my-2,mx,my+2);d(31,mx-2,my);
  l(30,mx-4,my+7,mx-1,my+4,mx-1,my+2);l(30,mx+1,my+3,mx+4,my+5,mx+4,my+7);
  l(30,mx-2,my-2,mx-4,my-4,mx-3,my-7);d(31,mx+1,my-9);
  lock(7,mx-3,my-5,mx+3,my+6);
  for (let i=0;i<7;i++){
    const [x,y]=plots[i];
    o(K,x,y+5,i===5?12:8,3);b(R,x-5,y+6,x+3,y+6);
    if(i<3) {
      // Three iron winding towers on stepped slag heaps.
      l(K,x-8,y+5,x-5,y-6,x+1,y-6,x+6,y+4);
      l(K,x-6,y+4,x-3,y-6,x,y-6,x+5,y+4);
      b(K,x-5,y-5,x+3,y+4);l(D,x-7,y+3,x-4,y-4,x+2,y+3);
      l(M,x-3,y-4,x-2,y+3);l(S,x+2,y-4,x+5,y+3);
      o(K,x-2,y-6,4);o(A,x-2,y-6,3);o(K,x-2,y-6,2);
      d(D,x-2,y-6); b(R,x-6,y-3,x+2,y-3); d(W,x-3,y-8);
      b(K,x+3,y-4,x+5,y);b(M,x+4,y-4,x+4,y);
      s(x-1,y-1,[0,13,14,2,3],'.000000.','02222220','03111310','04000310','01000110','03333330','00000000');
      l(26,x-7,y+4,x-4,y-3,x-1,y+3);
      l(26,x-6,y+2,x-2,y+1,x-5,y-1,x-2,y-3);
      o(26,x-2,y-6,3);o(K,x-2,y-6,2);
      l(27,x-5,y-6,x-4,y-8,x-2,y-9,x,y-8);
      l(26,x-3,y-7,x-1,y-5);l(26,x-1,y-7,x-3,y-5);d(W,x-2,y-6);
      for(let j=0;j<3;j++)d(j<=i?W:25,x-6+2*j,y+5);
      lock(6,x-4,y-7,x+4,y+4);
    }else if(i===5){
      for(let j=-3;j<=3;j++){
        const xx=x+j*3,k=j===0?12:Math.abs(j)===2?8:5;
        b(K,xx-2,y-k+2,xx+2,y+5);
        f(21,xx-2,y-k+2,xx,y-k-1,xx+2,y-k+2);d(23,xx,y-k-1);
        b(M,xx-1,y-k+3,xx-1,y+4);
        for(let q=y-k+4;q<y+4;q+=3)d(W,xx,q);
      }
      b(13,x-7,y,x+7,y+5);b(0,x-5,y+1,x+5,y+5);
      for(let j=-4;j<=4;j+=2)b(W,x+j,y+1,x+j,y+3);
      b(R,x-8,y+5,x+8,y+5);b(A,x-5,y+6,x+5,y+6);
      o(K,x,y-4,4);o(A,x,y-4,3);l(K,x,y-6,x,y-4,x+1,y-3);
      l(A,x-8,y-3,x-8,y+1);l(A,x+8,y-3,x+8,y+1);
      for (let u=-1;u<=1;u+=2) {
        const xx=x+u*6;
        l(15,xx-2,y-5,xx,y-9,xx+2,y-5);
        b(14,xx-1,y-5,xx+1,y-1);b(W,xx,y-5,xx,y-4);
      }
      d(W,x,y-12);d(W,x,y-13);
      lock(0,x-3,y-7,x+3,y+5);
    }else if(i===3){
      s(x-8,y-6,[0,13,14,15,3],
        '...000000000000..','..02222222222200.','.0311111111111200','03333333333333330',
        '01000000000000010','01044400444004410','01022200222002210','01000000000000010',
        '01033100000033110','01022100000022110','03333333333333330','00000000000000000');
      b(26,x-7,y-1,x+7,y-1);
      for(let t=-6;t<8;t+=4)b(27,x+t,y+1,x+t+1,y+3);
      lock(6,x-6,y-4,x+5,y+5);
    }else if(i===4){
      b(K,x-2,y-9,x+2,y+4);b(S,x,y-9,x,y+5);
      for(let j=-1;j<=1;j++){
        const yy=y+j*4-2;
        b(K,x-6,yy-1,x+6,yy+1);b(D,x-5,yy,x+5,yy);
        b(A,x-5,yy-1,x-4,yy);b(A,x+4,yy-1,x+5,yy);
      }
      l(K,x-6,y+5,x,y-1,x+6,y+5);l(S,x-4,y+4,x,y,x+4,y+4);
      b(6,x,y-8,x,y+3);
      l(7,x-5,y+4,x,y-4,x+5,y+4);b(6,x-4,y+2,x+4,y+2);
      for(let t=-6;t<=-2;t+=4){b(6,x-6,y+t,x+6,y+t);d(7,x-5,y+t-1);d(7,x+5,y+t-1);}
      d(7,x,y-9);
      lock(1,x-4,y-6,x+4,y+3);
    }else{
      s(x-7,y-10,[0,5,6,7,2,3],
       '....0..........','...040.........','....0..........','...010.........','...021.........',
       '..03210........','..03210.00.....','.033211022000..','.0111102301200.','.03431032212210',
       '.03231033333330','.01111010010010','.03231014014010','.03131010010010','.03131111111110','000000000000000');
      b(31,x-3,y-10,x-3,y-6);b(31,x-4,y-9,x-2,y-9);
      d(31,x-3,y);b(30,x+2,y+2,x+2,y+3);b(30,x+5,y+2,x+5,y+3);
      lock(7,x-4,y-9,x-2,y-6);
    }
  }
  // Brass cartographic border with four incised corner screws.
  for(let y of [0,111]) b(K,0,y,159,y);
  for(let x of [0,159]) b(K,x,0,x,111);
  for(let x of [3,156])for(let y of [3,108]){
    o(K,x,y,3);o(M,x,y,2);o(K,x,y,1);d(A,x,y);
  }
  // Keep animated cels in low VRAM. The lights on the town clock never
  // share a tile with the moving water or the pupil.
  cel(1,()=>{b(3,tx-4,ty+1,tx+4,ty+1);d(0,tx+4,ty+2);d(A,tx-2,ty-4)});
  if(my<82)cel(2,()=>{b(28,mx-3,my,mx+3,my+1);l(30,mx-3,my-1,mx,my,mx+3,my-1)});
  const [rx,ry]=bends[1];
  if(Math.abs(rx-tx)>16 && Math.abs(rx-mx)>14)cel(4,()=>{b(19,rx-2,ry,rx+2,ry);d(17,rx+3,ry+1)});
  return a.finish();
}
