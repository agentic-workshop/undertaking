// This prelude lives in the optional saved-shifts edition only. Each choice
// loads an ordinary journal at power-on. No patching or fast-forwarding.
let shiftIndex=0, visiting=null;

function routeWords(commands){
  const names={a:'A',b:'B','a+b':'A+B',start:'Start',select:'Select',
    left:'Left',right:'Right',up:'Up',down:'Down'};
  const words=[];
  for(let i=0;i<commands.length;){
    let j=i+1;
    while(commands[j]===commands[i])++j;
    words.push(names[commands[i]]+(j-i>1?' x'+(j-i):''));
    i=j;
  }
  return words;
}
function visitLabel(){
  const item=visiting||visitor.entries[shiftIndex];
  $('files').classList.toggle('present',!!archive);
  $('export').disabled=!archive;
  $('import').hidden=true;
  $('rollback').hidden=true;
  $('save-status').textContent=archive?
    item.title+' · Shift '+journal(archive).turn:'Choose a signed shift first.';
  $('storage').textContent='Progress stays in this tab. Save in the game, then export a copy before reloading or closing. Your regular House stays separate.';
  $('storage').nextElementSibling.hidden=true;
  return true;
}

async function pickShift(screen){
  const entries=visitor.entries;
  const art=await Promise.all(entries.map(async item=>{
    const img=new Image();
    img.src='data:image/png;base64,'+item.image;
    await img.decode();
    if(img.naturalWidth!==160||img.naturalHeight!==144)throw Error('Damaged preview.');
    return img;
  }));
  const headings=dialog.querySelectorAll('h3');
  const intro=headings[0], load=intro.nextElementSibling;
  const route=load.nextElementSibling, act=route.nextElementSibling;
  const oldLabel=canvas.getAttribute('aria-label');
  const live=document.createElement('span');
  live.style.cssText='position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)';
  live.setAttribute('aria-live','polite');
  canvas.after(live);
  $('dialog-title').textContent='Saved shifts';
  $('files').title='Visit route, controls and export';
  $('files').setAttribute('aria-label',$('files').title);
  $('notice').textContent='';
  screen.imageSmoothingEnabled=false;
  function guide(item){
    intro.textContent=item.title+' · '+item.seed;
    load.textContent=visiting?'Press A on Enter and A on Resume. Reload this file to choose another visit.':
      'Use Left or Right to browse. A opens a copy. B shows the steps. Press Z for A and X for B.';
    route.textContent='From the title · '+routeWords(item.preview).join(' → ')+'.';
    act.textContent=item.goal+' '+routeWords(item.action).join(' → ')+'.';
    visitLabel();
  }
  // Pixel face and spacing are from the cartridge's own typesetter.
  const paper='#ffdead',gold='#ffb261',mint='#75ffcd',ink='#100b1b',rust='#995043';
  const fill=(x,y,w,h,color)=>{screen.fillStyle=color;screen.fillRect(x,y,w,h)};
  function measure(words){
    return [...words].reduce((x,c)=>x+visitor.width[c.charCodeAt(0)-32],-1);
  }
  function label(x,y,words,color){
    const size=measure(words);
    if(x===null)x=(160-size)>>1;
    if(!Number.isFinite(size)||x<0||x+size>160)throw Error('Visit label outside the display.');
    for(const char of words){
      const n=char.charCodeAt(0)-32;
      visitor.glyph[n].forEach((row,dy)=>{
        for(let dx=0;dx<8;dx++)if(row&(128>>dx))fill(x+dx,y+dy,1,1,color);
      });
      x+=visitor.width[n];
    }
  }
  function rule(y){
    fill(0,y,160,1,rust);
    for(let x=0;x<160;x+=8)fill(x+1,y,2,1,gold);
    for(const x of [2,157]){
      fill(x-1,y-1,3,3,'#612d3c');
      fill(x,y-1,1,3,gold);fill(x-1,y,3,1,gold);
    }
  }
  let steps=false;
  function draw(){
    const item=entries[shiftIndex];
    guide(item);
    fill(0,0,160,144,ink);
    fill(0,0,160,14,'#30172b');
    fill(0,0,160,1,rust);
    label(null,4,item.title,paper);
    for(let n=-3;n<=3;n++){
      fill(5+Math.abs(n),7+n,2,1,mint);
      fill(153-Math.abs(n),7+n,2,1,mint);
    }
    const top={lamps:12,junction:23,rents:26,pit:21};
    const bottom=steps?50:72,depth=bottom-15;
    if(item.slug in top){
      // Keep the cursor in view when the route takes up more of the screen.
      const y=top[item.slug]+(steps?17:0);
      screen.drawImage(art[shiftIndex],0,y,160,depth,0,15,160,depth);
    }else{
      // These two captures are ledger pages. Frame the engraved header
      // without showing a broken line of numbers or a duplicate balance.
      const h=steps?35:48, inset=(depth-h)>>1;
      fill(0,15,160,depth,'#24132b');
      screen.drawImage(art[shiftIndex],0,0,160,h,0,15+inset,160,h);
    }
    rule(14);rule(bottom);
    if(!steps){
      label(6,78,'Shift '+item.turn,gold);
      const cash='House $'+item.cash;
      label(154-measure(cash),78,cash,gold);
      item.lines.forEach((line,n)=>label(6,91+10*n,line,n===2?mint:paper));
    }else{
      label(6,55,'A Enter     A Resume',gold);
      const lines=[''];
      for(const word of routeWords(item.preview.slice(2))){
        const current=lines[lines.length-1],next=current?current+'  '+word:word;
        if(measure(next)>148)lines.push(word);
        else lines[lines.length-1]=next;
      }
      if(lines.length>2)throw Error('Too many directions.');
      lines.forEach((line,n)=>label(6,68+10*n,line,paper));
      label(6,92,item.task,mint);
      label(6,105,routeWords(item.action).join('  '),paper);
      label(6,116,'Open book for this route.',gold);
    }
    fill(0,129,160,15,'#281729');rule(128);
    label(5,133,'A Visit',mint);
    label(55,133,steps?'B Story':'B Route',paper);
    label(134,133,(shiftIndex+1)+'/'+entries.length,gold);
    const caption=[item.title,'Shift '+item.turn,'House $'+item.cash,
      steps?route.textContent:item.lines.join(' '),steps?act.textContent:'',
      'Left or Right to browse. A to visit. B for '+(steps?'story.':'route.')].join(' ');
    live.textContent=caption;
    canvas.setAttribute('aria-label',caption);
  }
  draw();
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
          const item=entries[shiftIndex], bytes=unpack(item.data);
          const page=bytes&&journal(bytes);
          if(!page||page.turn!==item.turn||page.seed!==parseInt(item.seed,16))
            throw Error('The selected journal could not be opened.');
          visiting=item;
          archive=bytes;
          stored=item.data;
          localStorage.setItem(storageKey,stored);
          for(const s of states.values())s.button.classList.remove('on');
          guide(item);
          canvas.setAttribute('aria-label',oldLabel);
          live.remove();
          flash('A on Enter, then A on Resume');
          resolve();
          return;
        }
        if(edge('B')||edge('select')){steps=!steps;draw()}
        else{
          const step=Number(edge('right')||edge('down'))-Number(edge('left')||edge('up'));
          if(step){
            shiftIndex=(shiftIndex+entries.length+step)%entries.length;
            draw();
          }
        }
        previous=down;
        requestAnimationFrame(choose);
      }catch(error){reject(error)}
    }
    requestAnimationFrame(choose);
  });
}
