// Companion to campaign/player/visiting.js. Each pair keeps a common
// question but has its own saved battery, instructions and destination.
let pairIndex=0,side=0,routeView=false,playingVisit=false;
const pairs=specimen.decisions;
for(const [n,pair] of pairs.entries()){
  const which=pair.visits.findIndex(v=>location.hash==='#'+v.slug);
  if(which>=0){pairIndex=n;side=which;break}
}

function pairLabel(){
  const pair=pairs[pairIndex],visit=pair.visits[side];
  $('files').classList.toggle('present',!!archive);
  $('export').disabled=!archive;
  $('import').hidden=$('rollback').hidden=true;
  $('another').hidden=!playingVisit;
  $('save-status').textContent=archive?
    visit.label+' · Shift '+journal(archive).turn:'Choose a visit to export a copy.';
  $('visit-heading').textContent=pair.title+' · '+visit.label+' · '+visit.seed;
  $('visit-keys').textContent=playingVisit?'Press Z for A or X for B.':
    'Left and Right browse. Up and Down switch sides. Press Z to play or X to see the route.';
  const steps=side && pair.otherGuide ? pair.otherGuide : pair.guide;
  $('visit-route').replaceChildren(...steps.map(line=>{
    const item=document.createElement('li');
    item.textContent=line;
    return item;
  }));
  $('outcome').open=$('another').open=false;
  $('visit-result').textContent=pair.results[side];
  $('swap-copy').textContent='Try '+pair.labels[1-side];
}

async function choosePair(screen){
  const {glyphs,widths}=specimen;
  const ink='#100b1b',plum='#31182d',paper='#ffdead',mint='#75ffcd',gold='#ffb261',rust='#995043';
  const span=words=>[...words].reduce((n,c)=>n+widths[c.charCodeAt(0)-32],-1);
  function fill(x,y,w,h,color){screen.fillStyle=color;screen.fillRect(x,y,w,h)}
  function print(x,y,words,color){
    const w=span(words);
    if(x===null)x=(160-w)>>1;
    if(!Number.isFinite(w)||x<0||x+w>160)throw Error('Visit text does not fit.');
    for(const c of words){
      const i=c.charCodeAt(0)-32;
      glyphs[i].forEach((bits,y0)=>{
        for(let b=0;b<8;++b)if(bits&(128>>b))fill(x+b,y+y0,1,1,color);
      });
      x+=widths[i];
    }
  }
  function rule(y){
    fill(0,y,160,1,rust);
    for(let x=0;x<160;x+=8)fill(x+1,y,2,1,gold);
  }
  const images=new Map();
  await Promise.all(pairs.flatMap(p=>p.visits).map(async v=>{
    const img=new Image();
    img.src='data:image/png;base64,'+v.image;
    await img.decode();
    if(img.naturalWidth!==160 || img.naturalHeight!==144)throw Error('Bad preview.');
    images.set(v.slug,img);
  }));
  const old=canvas.getAttribute('aria-label');
  const live=document.createElement('span');
  live.style.cssText='position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden';
  live.setAttribute('aria-live','polite');
  canvas.after(live);
  $('dialog-title').textContent='Saved shifts';
  $('files').title='Visit route, controls and export';
  $('files').setAttribute('aria-label',$('files').title);
  $('notice').textContent='';
  function restart(which){
    location.hash=pairs[pairIndex].visits[which].slug;
    location.reload();
  }
  $('return-list').onclick=()=>restart(side);
  $('swap-copy').onclick=()=>restart(1-side);
  screen.imageSmoothingEnabled=false;

  function drawPair(){
    const pair=pairs[pairIndex],v=pair.visits[side];
    pairLabel();
    fill(0,0,160,144,ink);
    fill(0,0,160,14,plum);
    print(null,4,pair.title,paper);
    for(let n=-3;n<=3;++n){
      fill(5+Math.abs(n),7+n,2,1,mint);
      fill(153-Math.abs(n),7+n,2,1,mint);
    }
    screen.drawImage(images.get(v.slug),0,pair.top??0,160,40,0,15,160,40);
    rule(14);rule(55);
    for(let n=0;n<2;++n){
      const x=80*n;
      fill(x,56,80,15,n===side?mint:plum);
      const tag=(n?'Down  ':'Up  ')+pair.labels[n];
      if(span(tag)>77)throw Error('Side label too wide: '+tag);
      print(x+((80-span(tag))>>1),60,tag,n===side?ink:paper);
    }
    const cash='House $'+v.cash;
    print(6,76,routeView?'A Enter    A Resume':'Shift '+v.turn,gold);
    if(!routeView)print(154-span(cash),76,cash,gold);
    const lines=routeView?(side && pair.other ? pair.other : pair.short):pair.story;
    lines.forEach((line,i)=>print(6,89+12*i,line,i===2?mint:paper));
    fill(0,129,160,15,plum);rule(128);
    print(6,133,'A Visit',mint);
    print(56,133,routeView?'B Story':'B Route',paper);
    print(134,133,(pairIndex+1)+'/'+pairs.length,gold);
    const caption=[pair.title,v.label,'Shift '+v.turn,cash,lines.join(' '),
      'Left and Right browse. Up and Down switch sides. A to play. B for '+(routeView?'story.':'route.')].join(' ');
    live.textContent=caption;
    canvas.setAttribute('aria-label',caption);
  }
  drawPair();
  await new Promise((resolve,reject)=>{
    let previous=new Set();
    function choose(){
      try{
        if(idle()){previous.clear();requestAnimationFrame(choose);return}
        const down=new Set(held.values());
        gamepad(down);
        for(const [key,s] of states){
          if(s.min)down.add(key);
          s.min=0;
          s.button.classList.toggle('on',down.has(key));
        }
        const edge=key=>down.has(key)&&!previous.has(key);
        if(edge('A')||edge('start')){
          const v=pairs[pairIndex].visits[side];
          const data=unpack(v.data),page=data&&journal(data);
          if(!page||page.version!==6||page.turn!==v.turn||page.seed!==parseInt(v.seed,16))
            throw Error('The selected journal could not be opened.');
          playingVisit=true;
          archive=data;
          stored=v.data;
          localStorage.setItem(storageKey,stored);
          for(const s of states.values())s.button.classList.remove('on');
          pairLabel();
          canvas.setAttribute('aria-label',old);
          live.remove();
          flash('A on Enter, then A on Resume');
          resolve();
          return;
        }
        if(edge('B')||edge('select')){routeView=!routeView;drawPair()}
        else if(edge('up')||edge('down')){side=Number(edge('down'));drawPair()}
        else if(edge('left')||edge('right')){
          pairIndex=(pairIndex+pairs.length+(edge('right')?1:-1))%pairs.length;
          drawPair();
        }
        previous=down;
        requestAnimationFrame(choose);
      }catch(error){reject(error)}
    }
    requestAnimationFrame(choose);
  });
}
