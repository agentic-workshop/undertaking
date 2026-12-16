from press import *
import front
from writing import special
shas=set()
ENTRY_ID=lambda s:'walk-'+s
LETTER=lambda n:'%03d'%n
groupspec=[
 ('The first deed','@rider','Borrow for the winding drum, hire Shaw and put a second pit on the books.'),
 ('Below the lift','@cave','Reach the coal, post a watch and see how the line holds when the fourth wave arrives.'),
 ('Protecting Red Abbey','@face4','Follow Miss Cato’s appointment, two quiet checks and the work that lasts.'),
 ('Glass for White Stair','@express','Start both sales with the same three panes. Compare the time, buyer and next price.'),
 ('Bread and the Baker’s Warrant','@paper','Pay in coin or guarantee the baker. Follow both sets of slips to the gaol.'),
 ('The ballot and first endings','@crown','Compare two paths through credit, industry and the ballot. Then follow the three rites and both failures.'),
 ('Offices, patents and careers','@face0','Test what happens to a House article without a sponsor, follow a missing patent or change a veteran’s post.'),
 ('The civic petitions','@exchange','A street commission becomes a question of authority. See whom the House can protect with the last word.'),
 ('The Bell Below','@bell','Follow a ferry roll to the still clock, then try the last journey with and without those borrowed hours.'),
 ('The Hollow Stag','@stag','Keep a promise, carry the Passing Ring and test a claim to the crown under three different conditions.'),
 ('The Moth Queen','@moth','Trace a second face through the works and tenancy books. Find the value of Ada’s likeness on the mountain.'),
 ('The Court above the lock','@peak','Follow the witnesses at the gaols and the Upper Survey House. Reopen the record to see what stayed decided.')]
colours=[WINE,PINE,'76492c','773749','724025','463057','174f56','733849','7c3a25','1e514c','62395f','6b3c34']
symbols=dict(a='A',b='B',up='↑',down='↓',left='←',right='→',select='Select',start='Start')

# Tap counts come from the signed actions in the recording interval.
CHECKPOINTS = {
    'gallery/posted-hands': (
        'After tap 24, check House $48 after the second Send to pit.',
        'After tap 77, check the new drill at 12,8 and the tower at 9,12.',
        'After tap 92, check Hands 4 in Crew.',
    ),
    'depths/posted-hands': (
        'After tap 46, check House $5 after the sixth Send to pit.',
        'After tap 145, check the heavy drill at 14,24 and the tower at 9,24.',
        'At the final view, check both posts read Posted.',
    ),
    'market-exchange/local-forecast': (
        'Tap 13 selects Run one shift. Check shift 21 and House $61.',
    ),
    'moth-five-files/case-16-1-terms': (
        'After tap 95, check the Coil receipt and House $25.',
        'After tap 126, check that you have arrived at Iron Depot.',
    ),
    'market-express-check/freight-demand-fades': (
        'Tap 11 selects Run one shift. Check shift 22 on the receipt.',
    ),
    'market-express-check/freight-demand-clears': (
        'Tap 11 selects Run one shift. Check shift 23 on the receipt.',
    ),
}
def strokes(pad):
 seq=[]
 for key,group in itertools.groupby(pad):
  count=len(list(group));seq.append(symbols[key]+('×'+str(count)if count>1 else ''))
 return ' '.join(seq)
def parse(text):
 result=[];rev={v:k for k,v in symbols.items()}
 for token in text.split():
  v,_,n=token.partition('×');result.extend([rev[v]]*int(n or 1))
 return result
def longpage(n):return 'long-%02d'%n
def listpage(n,prefix='index'):return prefix if n==0 else prefix+'-'+str(n+1)
def part(n):return 'part-%02d'%n
def getbook(journal_index='index',label_path=None):
 labels=json.loads((label_path or H/'companion/journal/chronicle-route-labels.json').read_text())
 db=data('album-final');ids={q['id']:q for q in db};assert len(ids)==100 and set(ids)==set(labels)
 entries=[];groups=[];inp=[];n=0;presses=0;left=0
 for i,(group,itr)in enumerate(itertools.groupby(db,key=lambda q:q['group'])):
  title,image,deck=groupspec[i];assert norm(group)==norm(title)
  rw=list(itr)
  groups.append(dict(id=part(i),kind='gallery',title=title,rn=roman(i+1),level=0,rows=rw,art=image,deck=deck,idx=i,colour=colours[i]))
  for item in rw:
   ident=item['id'];r=data('scenes/'+ident+'/trace')
   assert r['parent']==item['parent'] and r['rom_sha256']==ROM and r['hold_frames']==4
   n+=1;item.update(pos=n,catalog=labels[ident]['title'],groupid=i,source=r)
   shots=item['frames'];np=math.ceil(len(shots)/4)
   lens=[len(shots)//np+int(j<len(shots)%np)for j in range(np)];assert min(lens)>=2
   prev=0;start=0;total=[]
   for j,sz in enumerate(lens):
    batch=shots[start:start+sz]
    ep=ENTRY_ID(ident)+('-'+str(j+1)if j else '')
    for k,f in enumerate(batch):
     key=f['ref'].split('/',1)[1];obs=r['captures'][key];pos=obs['frame'];assert pos>=prev
     assert obs['sha256']==hashlib.sha256(picpath(f['ref']).read_bytes()).hexdigest(),f['ref']
     inputs = [(tm, btn) for tm, btn in r['pad'] if prev <= tm < pos]
     taps = [btn for tm, btn in inputs]
     timing = [prev, *(tm for tm, _ in inputs), pos]
     long_pause = prev > 0 and any(b - a >= 120 for a, b in itertools.pairwise(timing))
     f['timed'] = long_pause
     total += taps
     text=strokes(taps);assert parse(text)==taps
     presses+=len(taps)
     jump=len(wrap(text,'Mono',10.45,240,False))>1
     f.update(num=start+k+1,timeline=(prev,pos),clock=obs.get('turn'),cash=obs.get('cash'),code=obs.get('page'),elapsed=pos-prev,keys=text,count=len(taps),prev=prev,here=ep,ent=n,long=jump)
     if jump:inp.append(f)
     prev=pos
    p=dict(id=ep,title=item['title'],booktitle=LETTER(n)+'    '+item['title']if not j else 'Views '+str(start+1)+' to '+str(start+sz),kind='spreads',item=item,idx=i,idx_prefix=journal_index,batch=batch,pg=j+1,last=np,level=1 if j==0 else 2,sec=ident,rn=roman(i+1),chap=part(i),sub='Journey '+LETTER(n)+'   /   '+str(j+1)+' of '+str(np),section=title,colour=colours[i])
    entries.append(p);start+=sz
   post=[btn for tm,btn in r['pad']if tm>=prev];left+=len(post);assert total+post==[k for tt,k in r['pad']]
   item['tail']=strokes(post)
 for item in db:
  item['children']=[q['id']for q in db if q['parent']==item['id']]
 assert n==100 and sum(len(q['frames'])for q in db)==1017
 assert presses+left==sum(len(item['source']['pad']) for item in db)
 print('Verified buttons',presses,'up to the last images,',left,'afterwards. Long sequences:',len(inp))
 # All the long button sequences get their own linked type pages. Preserve individual arrow groups.
 gpages=[];cap=631;rows=[];ht=0;tally=1
 def push(seq):
  n=len(gpages)+1
  key='%03d.%02d'%(seq[0]['ent'],seq[0]['num'])+' to '+'%03d.%02d'%(seq[-1]['ent'],seq[-1]['num'])
  gpages.append(dict(id=longpage(n),title='Long sequences',booktitle='Button record   '+key,level=0 if n==1 else 1,kind='record',rn='',section='Button record',sub=key,chap=longpage(1),rows=seq,total=sum(v['depth']for v in seq),colour=PINE))
  for v in seq:v['walk']=longpage(n)
 for j,f in enumerate(inp):
  lines=wrap(f['keys'],'Mono',10.35,460,False);f['full']=lines;f['depth']=len(lines)*13.15+13.5
  assert parse(' '.join(lines))==parse(f['keys'])
  if rows and ht+f['depth']>cap:push(rows);rows=[];ht=0
  rows.append(f);ht+=f['depth']
 if rows:push(rows)
 for q in gpages:q['qcount']=len(gpages)
 top=[dict(id='cover',kind='cover',level=0,title='Undertaking • Playthrough Atlas'),dict(id='atlas-how',kind='how',level=0,title='How to follow a journey'),dict(id='contents',kind='overview',level=0,title='Contents',groups=groups),dict(id='atlas-chains',kind='chain',level=0,title='Follow one House to the summit')]
 for a in top:a.update(idx_prefix=journal_index,section='Undertaking',sub='The playthrough atlas',colour=WINE)
 for g in groups:top.append(g);top.extend(q for q in entries if q['idx']==g['idx'])
 for g in groups:g['idx_prefix']=journal_index
 top+=gpages
 zorder=sorted(db,key=lambda q:norm(q['catalog']))
 for i in range(4):
  rows=zorder[i*25:(i+1)*25]
  top.append(dict(id=listpage(i,journal_index),idx_prefix=journal_index,title='Journal index',booktitle='Journal index   '+rows[0]['catalog'][0:3]+' to '+rows[-1]['catalog'][0:3],level=0 if not i else 1,kind='terms',section='Journal index',chap=journal_index,sub='Names in the playable journal',rows=rows,idx=i,colour=PINE))
 top.append(dict(id='album-back',title='A last train',level=0,kind='last'))
 return top,ids
def norm(s):return re.sub(r'[^a-z0-9]','',s.casefold())
def covers(b,p):
 b.rect(0,0,W,T,DEEP);b.border(18,BRASS);front.corner4(b,29,29,W-58,T-58,77,GOLD)
 front.stars(b,65,42,W-130,75,98,471,'ab7650')
 front.rose(b,M,88,49);front.stamp_edges(b,88,201,56,GOLD,True)
 for offset,col in [(2.45,'732e3d'),(0,'ffe3a0')]:
  b.text('UNDERTAKING',M,189+offset,'Mast',78,col,'c',W-99,1.15,True,track=not offset)
 b.cap('House of Hours',M,228,15.6,GOLD,'c',475,6.5,'Demi')
 for s in (-1,1):
  b.diamond(M+s*157,222,3.6,BRASS);b.line(M+s*165,222,M+s*222,222,BRASS,.54)
 # A matching companion cover uses the original station quarter.
 front.panel_art(b,'@orra',65,260,W-130,17)
 b.cap('One deed    •    A hundred journeys',M,663,10.5,GOLD,'c',426,1.85,'Demi')
 b.text('Playthrough Atlas',M,729,'FaceI',59,CHALK,'c',505,.35,True)
 b.cap('All 1,017 screens    •    Full spoilers',M,762,10.15,CREAM,'c',484,2.1,'Demi')
 front.stamp_edges(b,796,160,20,BRASS);b.seal(M,796,17,DEEP,GOLD)
 b.link(24,25,W-48,T-50,'contents')
def how(b,p):
 b.heading(dict(title=p['title'],deck='Read the views here or play them in the offline journal. Deed 51A7 starts these journeys with Tutorial Off and a Growth Note.'))
 b.frame('commission/shaw',L+4,166,201,4)
 x=L+234
 b.cap('Start from the right save',x,177,10.0,b.acc)
 b.para('Check which save the journey uses. To locate a journey, use its number. Search for its exact title in JOURNAL.html. The Journal index lists those titles. Some journeys start from a common save so you can compare two decisions.',x,193,U-234,'Text',14.1,17.1)
 b.jump('Find the journal title',p['idx_prefix'],x,301,U-234)
 b.jump('Trace the ballot and endings','atlas-chains',x,327,U-234)
 y=382
 rows=[
 ('Read one spread','Start at the top left. Follow the views in number order. The footer links to the journey that supplied the starting save.'),
 ('Match the previous view','Read each input line from the previous picture to this one. Check the menu title and selected line. Stop if your screen differs. F or Frame gives the position in the recording.'),
 ('Read the buttons','Read from left to right. Each number counts separate taps. Select Record to open its row. Timed marks a long pause. Use JOURNAL.html for the exact holds and waits.'),
 ('Recover your place','Open the exact title in JOURNAL.html. Select the view. Choose Play this screen. Wait for Take over. Choose Play from shift to replay from the starting save.')]
 for j,(title,txt)in enumerate(rows):
  b.line(L,y,R,y,FAINT,.48)
  b.text(title,L,y+21,'Ser',15.1,b.acc)
  yy=b.para(txt,L,y+29,U,'Text',13.15,15.15)
  if yy>y+88:b.fail('reading tip',j,yy-y)
  y+=89
 b.note('Press A, tap Down three times, then press B. A number after a button counts separate presses. Follow the arrows on the D-pad or keyboard.',751,803,label='Example')
 b.text('A  ↓×3  B',L+19,795,'Mono',10.6,b.acc)
 b.footer(own=(longpage(1),'Button record'))
def overview(b,p):
 b.header('The Playthrough Atlas')
 b.text('Contents',L,92,'Black',35,INK)
 b.para('Choose a chapter for the journeys inside it. This volume shows every ending, including the last ledger.',L,108,U,'It',14.35,17.5,MUTED)
 y=153
 for i,g in enumerate(p['groups']):
  b.line(L,y,R,y,FAINT,.56)
  b.text(roman(i+1),L,y+27,'Ser',13.5,g['colour'])
  b.text(g['title'],L+43,y+27,'Ser',16.3,INK,maxw=306,fit=True)
  b.text('Journeys '+LETTER(g['rows'][0]['pos'])+' to '+LETTER(g['rows'][-1]['pos']),R-55,y+26,'Demi',10.7,MUTED,'r')
  b.text(LETTER(b.num(g['id'])),R,y+27,'Ser',15,g['colour'],'r');b.link(L,y,U,41,g['id'])
  y+=42
 b.line(L,y,R,y,BRASS,.65)
 for i,(name,pid)in enumerate([('How to follow a journey','atlas-how'),('A route to each ending','atlas-chains'),('Long button sequences',longpage(1)),('Alphabetical journal index',p['idx_prefix'])]):
  b.jump(name,pid,L+44,y+16+31*i,U-44,'Demi',13)
 b.footer(own=('atlas-how','Read this first'))
def gallery(b,p):
 c=mix(p['colour'],DEEP,.79);b.rect(0,0,W,T,c);b.border(19,BRASS);front.corner4(b,30,30,W-60,T-60,47,GOLD)
 b.cap('Chapter  '+p['rn'],M,69,10.4,GOLD,'c',416,2.35)
 b.text(p['title'],M,117,'Mast',36,CHALK,'c',W-105,.04,True)
 b.para(p['deck'],66,138,W-132,'It',14.9,18.5,'f4d8b5','c')
 n=len(p['rows']);iw,ih=dims(p['art'])
 w=min(506,(465 if n<10 else 337) if ih>=80 else 515)
 t=200
 if ih>=80 and n>8:w=342
 end=front.panel_art(b,p['art'],M-w/2,t,w)
 top=end+23
 step=min(55,(760-top)/n)
 if step<21:b.fail('gallery dense',step)
 top+=(758-top-step*n)*.4
 for j,item in enumerate(p['rows']):
  y=top+step*j;xx=69;right=W-xx;size=min(step*.59,16.35)
  b.line(xx,y,right,y,'704d51',.47)
  b.text(LETTER(item['pos']),xx,y+step*.5+size*.31,'Demi',size*.76,GOLD)
  b.text(item['title'],xx+43,y+step*.5+size*.31,'Text',size,CHALK,'l',315,fit=True)
  b.text(str(len(item['frames']))+' views',right-51,y+step*.5+size*.30,'Sans',size*.7,FADE,'r')
  b.text(LETTER(b.num(ENTRY_ID(item['id']))),right,y+step*.5+size*.31,'Ser',size*.92,GOLD,'r')
  b.link(xx,y,right-xx,step,ENTRY_ID(item['id']))
 b.line(69,top+n*step,W-69,top+n*step,'704d51',.45)
 if p.get('ref_topic'):
  ref=p['ref_topic'];y=max(769,top+n*step+16)
  b.text(p['ref_title'],69,y,'TextI',12.05,CHALK,maxw=W-195,fit=True)
  b.text(LETTER(b.num(ref)),W-69,y,'Demi',10.55,GOLD,'r')
  b.link(67,y-13,W-134,19,ref)
 b.cap('Contents',64,802,9,FADE);b.link(50,789,120,33,'contents')
 b.cap('Journal index',W-64,802,9,FADE,'r');b.link(W-192,789,140,33,p['idx_prefix'])
 b.text(LETTER(b.n),M,803,'Ser',14.5,GOLD,'c')

def chains(b,p):
 b.heading(dict(title=p['title'],deck='Start at Journey 001 with Tutorial Off and Growth. The first four links use Atlas titles. The two columns use exact Journal titles.'))
 top=160
 for j,key in enumerate(['deed','commission','leases','petition']):
  f=b.ID[key]
  x=L+(j%2)*(COL+24);y=top+33*(j//2)
  b.jump(LETTER(f['pos'])+'    '+f['title'],ENTRY_ID(key),x,y,COL,'Demi',11.75)
 b.line(L,232,R,232,BRASS,.72)
 b.text('The decision on wages',M,258,'Ser',18.75,WINE,'c')
 b.text('Both Houses can choose any rite they qualify for.',M,281,'Text',12.65,MUTED,'c')
 for i,chain in enumerate([['public','public-credit','public-office','public-stocks','public-council','public-election'],['private','private-credit','private-office','private-stocks','private-council','private-election']]):
  x=L+(COL+24)*i;col=WINE if not i else PINE
  b.rect(x,304,COL,32,col)
  b.cap(['Wages in coin','Flour guarantee'][i],x+COL/2,324,10.35,CHALK,'c',COL-30,1.4)
  for j,key in enumerate(chain):
   f=b.ID[key];t=355+j*32
   b.jump(LETTER(f['pos'])+'    '+f['catalog'],ENTRY_ID(key),x,t,COL,'TextB',13.35,col)
  b.line(x,549,x+COL,549,col,.7)
  b.cap('Recorded outcomes',x,569,9.2,col,sp=.75)
  b.text(['$84 · 28 shifts left','$89 · 28 shifts left'][i],x+COL,569,'Demi',11.05,col,'r')
  for j,key in enumerate([['warden','empty-chair','out-of-time'],['usurper','ascendant']][i]):
   f=b.ID[key];t=594+j*32;b.jump(LETTER(f['pos'])+'    '+f['catalog'],ENTRY_ID(key),x,t,COL,'Text',12.7,col)
 b.line(M,305,M,682,FAINT,.54)
 b.para('The bakehouse verdict changes the House budget. Use the provisions planner to check what you need for each rite.',L,699,U,'It',13.15,16.7,MUTED)
 b.note('Open journey 038 or 039 to compare the ballots. Journeys 041 to 045 show three victories and both routes to the Empty Chair.',753,803,'Endings')
 b.footer(own=(ENTRY_ID('deed'),'Begin at the title'))
def frame_key(f):
 return f"{f['ent']:03d}.{f['num']:02d}"

def frame_link(b, x, t, w, h, page, key):
 if not b.num(page):
  return
 if not 0 <= x <= W - w + .1 or not 0 <= t <= T - h + .1:
  b.fail('unbounded link', x, t, w, h)
 b.c.linkRect(b.pages[b.num(page)-1]['title'], key,
              Rect=(x, T-t-h, x+w, T-t), relative=0, thickness=0)
 b.links.append((b.pid,page,round(x,1),round(t,1),round(w,1),round(h,1)))

def runline(b,f,x,t,w):
 if f['long']:
  timing = '   ·   Timed' if f['timed'] else ''
  label=f"Record {frame_key(f)}   ·   {f['count']} taps{timing}";target=f['walk']
  b.cap(label,x,t+10,8.4,b.acc,maxw=w-43,sp=.66)
  b.text('p. '+LETTER(b.num(target)),x+w,t+10,'Demi',10.3,b.acc,'r')
  frame_link(b,x-2,t-2,w+4,17,target,'button-'+frame_key(f))
 elif not f['keys']:
  s='Wait. Replay in JOURNAL.html for timing.' if f['timed'] else (
      'Wait for the pictured state' if f['elapsed'] else 'The same instant, shown again')
  if f['ref'] == 'deed/accident':s='Wait at Pit Station for Shaw’s dispatch.'
  if f['prev']==0:s='Opening screen'
  if f.get('same_instant'):s=f['same_instant']
  b.text(s,x,t+10,'TextI',12.4,MUTED,maxw=w,fit=True)
 else:
  b.text(f['keys'],x,t+10,'Mono',10.65,b.acc,maxw=w-(56 if f['timed'] else 0),fit=True)
  if f['timed']:
   b.cap('Timed',x+w,t+10,8.35,b.acc,'r',48,.55)
def directions(b,q,final):
 item=q['item'];f=item['source']['final']
 if final:return item['result']
 name=q['batch'][-1]['num'];nextview=item['frames'][name]
 return 'Next, '+nextview['name'][0].lower()+nextview['name'][1:]+'.'
def picturetitle(b,f,x,t,w,z):
 b.text(str(f['num']).zfill(2),x,t,'Demi',10.65,b.acc)
 b.text(f['name'],x+22,t,'Ser',z,INK,maxw=w-72,fit=True)
 b.text(f"F {f['timeline'][1]:,}",x+w,t,'Demi',8.6,MUTED,'r')
def bookmark_view(b, f, x, t):
 if f['long']:
  b.c.bookmarkHorizontalAbsolute('view-'+frame_key(f),T-t+12)
 if f.get('decision'):
  b.c.bookmarkPage('decision-'+frame_key(f),fit='XYZ',left=x-12,top=T-t+12,zoom=0)

def fullcard(b,f,x,t):
 bookmark_view(b,f,x,t)
 w=225
 b.frame(f['ref'],x+(COL-w)/2,t+2,w,4)
 picturetitle(b,f,x,t+227.5,COL,14.8)
 y=b.para(f['cue'],x,t+236,COL,'Text',12.15,14.15)
 if y>t+268:b.fail('4 figure caption',f['ref'],y-t)
 runline(b,f,x,t+270,COL)
def endcard(b,f,t,n):
 bookmark_view(b,f,L+5,t)
 w=196 if n==3 else 258;gap=25 if n==3 else 28
 x=L+5;b.frame(f['ref'],x,t,w,4)
 right=x+w+gap;col=R-right
 yy=t+(15 if n==3 else 24)
 b.cap('View '+str(f['num']).zfill(2),right,yy+10,9.25,b.acc,maxw=col)
 b.text(f"Frame {f['timeline'][1]:,}",R,yy+10,'Demi',9.35,MUTED,'r')
 yy+=24
 title=f['name'];fs=18.25 if n==3 else 20.1
 if ph(title,'Ser',fs,col,fs*1.11)>fs*2.3:fs-=1.8
 yy=b.para(title,right,yy,col,'Ser',fs,fs*1.11,INK)
 yy=b.para(f['cue'],right,yy+10,col,'Text',13.65 if n==3 else 14.35,16.3 if n==3 else 17.6)
 edge=t+.90*w-(29 if n==3 else 42)
 if yy>edge+1:b.fail('name width',f['ref'],yy-edge)
 b.line(right,edge,R,edge,FAINT,.52)
 runline(b,f,right,edge+8,col)
def journey(b,p):
 q=p['item'];series=p['batch'];n=len(series)
 b.header()
 b.text(p['title'],L,84,'Black',30.3,INK,maxw=U,fit=True)
 if p['pg']==1:deck=q['setup']
 else:deck='In the journal, find “'+q['catalog']+'”.  Views '+str(series[0]['num'])+' to '+str(series[-1]['num'])+' of '+str(len(q['frames']))+'.'
 y=b.para(deck,L,96,U,'It',13.2,16.3,MUTED)
 if y>136:b.fail('setup',q['id'],y)
 if n==4:
  for k,f in enumerate(series):
   fullcard(b,f,L+(k%2)*(COL+24),148+(k//2)*298)
  b.line(L,435,R,435,FAINT,.5)
 elif n in (2,3):
  for k,f in enumerate(series):
   t=(153+202*k)if n==3 else (166+286*k)
   endcard(b,f,t,n)
   if k:b.line(L,t-13 if n==3 else t-25,R,t-13 if n==3 else t-25,FAINT,.57)
 else:raise ValueError(n)
 # The matching journal title and outcome are visible at the bottom of each entry.
 seen=p['last']==p['pg']
 if seen:
  b.note(q['result'],top=738,bottom=785,label='Outcome')
  x=L;children=q['children']
  if children:
   b.cap('Continues in',x,804,8.55,b.acc,sp=.85);x+=88
   for child in children:
    b.text(LETTER(b.ID[child]['pos']),x,804,'Bold',10.1,b.acc)
    b.link(x-5,790,31,20,ENTRY_ID(child));x+=38
   if q['tail']:b.text('After the last view   '+q['tail'],R,804,'Mono',9.65,MUTED,'r')
  else:
   b.cap('End of this journey',L,804,8.35,MUTED,sp=1.25)
   if q['tail']:b.text('After the last view   '+q['tail'],R,804,'Mono',9.65,MUTED,'r')
 else:
  b.line(L,745,R,745,BRASS,.61)
  b.cap('Journal title',L,766,8.65,b.acc,sp=.8)
  b.text(q['catalog'],L+100,766,'Demi',11.5,INK,maxw=316,fit=True)
  b.text('Continue   '+LETTER(b.n+1),R,766,'Demi',11.15,b.acc,'r')
  b.link(R-122,748,122,26,b.pages[b.n]['id'])
  b.link(L,748,390,26,listpage(q['abc'],p['idx_prefix']))
  nxt=q['frames'][series[-1]['num']]
  b.cap('Next view',L,797,8.65,b.acc,sp=.8)
  b.text(nxt['name'],L+100,797,'Text',13.85,MUTED,maxw=432,fit=True)
  b.link(L,776,U,34,b.pages[b.n]['id'])
 if q['parent']:
  par=b.ID[q['parent']];g=(ENTRY_ID(par['id']),'From  '+LETTER(par['pos'])+'    '+par['catalog'])
 else:g=('atlas-how','How to follow a journey')
 b.footer(own=g)
def record(b,p):
 b.header()
 b.text('Button record',L,88,'Black',30,INK)
 b.text(str(int(p['id'].split('-')[1]))+' / '+str(p['qcount']),R,87,'Ser',16,b.acc,'r')
 b.para('Read from left to right. Select a row number to return to its view. For Timed rows, replay holds and waits in JOURNAL.html.',L,101,U,'Text',13.6,16.2,MUTED)
 mine_steps = p['id'] == longpage(1)
 if mine_steps:
  b.jump('Depth 8 and 12 orders','mine-working-gallery',L,130,COL,'Demi',10.9)
  b.jump('Depth 24 orders','mine-deep-works',M+12,130,COL,'Demi',10.9)
 y = 159 if mine_steps else 155
 notes = [CHECKPOINTS.get(f['ref'], ()) for f in p['rows']]
 note_spaces = [11.7 * len(lines) + 4 if lines else 0 for lines in notes]
 extra = min(7.5, (789 - y - p['total'] - sum(note_spaces)) / len(p['rows']))
 for i, (f, lines, note_space) in enumerate(zip(p['rows'], notes, note_spaces)):
  taps_height = f['depth'] + extra
  hh = taps_height + note_space
  key = frame_key(f)
  b.c.bookmarkHorizontalAbsolute('button-'+key,T-y+8)
  if i%2==0:b.rect(L,y,U,hh,'efe6d2')
  mark_y = y + taps_height * .5 + (1.1 if f['timed'] else 4.1)
  b.text(key,L+7,mark_y,'Demi',11.35,b.acc)
  b.text(LETTER(b.num(f['here'])),L+79,mark_y-.5,'Demi',9.5,MUTED,'r')
  if f['timed']:
   b.cap('Timed',L+8,mark_y+9.1,7.35,MUTED,sp=.45)
  frame_link(b,L,y,85,hh,f['here'],'view-'+key)
  b.line(L+87,y,L+87,y+hh,FAINT,.45)
  for j,line in enumerate(f['full']):
   b.text(line,L+96,y+(taps_height-len(f['full'])*13.15)*.5+10.3+j*13.15,'Mono',10.35,INK,maxw=460)
  for j,line in enumerate(lines):
   b.text(line,L+96,y+taps_height+8.9+j*11.7,'Text',11.4,b.acc,maxw=460)
  y+=hh
 b.line(L,y,R,y,BRASS,.75)
 b.footer(own=('atlas-how','How to read the buttons'))
def terms(b,p):
 b.header()
 b.text('Journal index',L,88,'Black',30,INK)
 b.text(str(p['idx']+1)+' / 4',R,87,'Ser',16,b.acc,'r')
 b.para('Search the left title in JOURNAL.html. Titles here can reveal endings.',L,101,U,'It',13.5,17.0,MUTED)
 for j in range(4):
  rr=b.pages[b.num(listpage(j,p['idx_prefix']))-1]['rows']
  label=rr[0]['catalog'][:3].strip()+'  to  '+rr[-1]['catalog'][:3].strip()
  x=L+j*U/4
  b.rect(x,132,U/4-2,24,b.acc if p['idx']==j else PARCH)
  b.text(label,x+U/8,148,'Demi',10.65,CHALK if p['idx']==j else b.acc,'c')
  b.link(x,132,U/4-2,24,listpage(j,p['idx_prefix']))
 for name,offset in [('Journal title',0),('Atlas entry',195),('No.',475),('Page',524)]:b.cap(name,L+offset,178,8.7,MUTED,sp=.82)
 for i,item in enumerate(p['rows']):
  t=187+24.45*i;right=ENTRY_ID(item['id']);b.line(L,t,R,t,FAINT,.43)
  b.text(item['catalog'],L,t+16.2,'TextB',12.35,INK,maxw=186,fit=True)
  b.text(item['title'],L+195,t+16.3,'Text',12.65,INK,maxw=268,fit=True)
  b.text(LETTER(item['pos']),L+475,t+16,'Demi',10.8,MUTED)
  b.text(LETTER(b.num(right)),R,t+16,'Demi',11.2,b.acc,'r')
  b.link(L,t,U,24.4,right)
 b.footer(own=(p.get('journey_contents','contents'),'All twelve journey chapters'))
def back(b,p):
 ground='131e26' if p.get('unified') else DEEP
 b.rect(0,0,W,T,ground)
 for inset,width in ((19,.85),(23,.43)):
  b.rect(inset,inset,W-2*inset,T-2*inset,stroke=BRASS,lw=width)
 front.corner4(b,30,30,W-60,T-60,68)
 front.rose(b,M,115,56,dark=ground);front.stamp_edges(b,115,202,70)
 b.text('A last train',M,225,'FaceI',60,CHALK,'c')
 b.para('For another answer, return to the quote before signing. The same ledger leaves the station again with you in charge.',96,259,W-192,'It',17,22.6,CREAM,'c')
 front.panel_art(b,'@express',60,371,W-120)
 b.cap('Deed 51A7    •    House of Hours',M,567,10.5,GOLD,'c',420,1.85)
 if p.get('unified'):
  copy='Open the quote before signing, choose Play this screen, and wait for Take over. Sign a different order and see how the same House fares.'
 else:
  copy=f'This atlas follows all 100 journeys in the offline journal for cartridge {ROM[:8]}. Each picture was recorded on the 160 × 144 game display. The guide explains the rules behind the decisions, with a separate first-day route for the Repair Note.'
 b.para(copy,94,599,W-188,'Text',15.8,20.4,CHALK,'c')
 b.divider(M,726,154,BRASS)
 b.cap('Return to the contents',M,780,10.4,GOLD,'c',400,1.6)
 if p.get('unified'):
  for x,label,pid in ((M-120,'Take over a screen','journal-screen'),(M+120,'Keep your branch','journal-transfer')):
   b.cap(label+'   ·   '+LETTER(b.num(pid)),x,753,8.6,GOLD,'c',208,.82)
   b.link(x-104,738,208,24,pid)
 b.link(65,766,W-130,41,'contents')
 b.text(LETTER(b.n),M,822,'Ser',13.4,GOLD,'c')
def run():
 pages,ids=getbook()
 for p in pages:
  if p.get('kind')=='terms':
   for row in p['rows']:row['abc']=p['idx']
 b=Printer(pages,OUT/'atlas.pdf','Undertaking • The House of Hours | Playthrough Atlas',draft='--draft'in sys.argv)
 b.ID=ids
 for i,p in enumerate(pages,1):
  b.start(p,i,level=p.get('level',0))
  try:{'cover':covers,'how':how,'overview':overview,'chain':chains,'gallery':gallery,'spreads':journey,'record':record,'terms':terms,'last':back}[p['kind']](b,p)
  except Exception:print(i,p['id']);raise
  b.finish()
 b.save();print('Missing destinations:',b.missing)
if __name__=='__main__':run()
