from press import *
def norm(t):
 t=clean(t)
 return re.sub(r'[^a-z0-9]', '',unicodedata.normalize('NFKD',t).lower())
def pagekey(i):return 'index' if i==0 else 'index-'+str(i+1)
def pages(items):
 subjects={};seen={}
 allids={v['id']:i for i,v in enumerate(items,1)}
 def add(label,*links):
  label=clean(label)
  k=norm(label)
  key=seen.setdefault(k,label)
  l=subjects.setdefault(key,[])
  for link in links:
   assert link in allids,(link,label)
   if link not in l:l.append(link)
 for label,links in data('subjects').items():add(label,*links)
 for p in items:
  for name in p.get('officers',[]):
   fore,surname=name.split(' ',1)
   add(surname+', '+fore,p['id'])
  for f in p.get('labels',[]):add(f['title'],p['id'])
  if p['id'] in ('craft-engineering','craft-workings','craft-industry','craft-capital','craft-service','craft-state','craft-orders','craft-drills','craft-sockets','house-quirks','house-articles'):
   for x in p['table']['rows']:add(x[0].split('\n')[-1],p['id'])
  if p['id'].startswith('roster-')or p['id'].startswith('finder-'):continue
  if p.get('kind')=='chapter':add(p['title'],p['id'])
 for d in data('docket')['cases']:
  add(d['title'],d['id']);add(d['relic'],d['id'],'cases-heirloom-use')
 for d in data('docket')['appeals']:add(d['title'],d['id'])
 for d in data('atlas-data')['locations']:
  add(d['name'],'region-reach-map','region-station-directory' if d['id']<8 else 'trade-charters')
 for d in data('atlas-data')['city']['doors']:
  add(d['name'],'region-city-map','region-city-directory')
 for d in data('inquiry-map')['files']:add(d['name']+', inquiry','region-inquiry-map','region-inquiry-register')
 for k,ids in {'Quill':['basics-deed','opening-call'],'Vale, Lady':['opening-loan','trade-city-credit'],'The Beneficiary':['opening-people','trade-founding-note'],'Bell, Mr':['opening-people','trade-city-credit'],'Kessel, Herr':['opening-people'],'51A7, new deed':['basics-deed','opening-call','route-first-steam'],'A+B':['basics-controls','mine-lenses','journal-controls'],'Shaw’s brief':['mine-stock-example','journal-mines'],'Ichor held':['mine-stock-example','trade-marks'],'Full gallery':['mine-stations','mine-working-gallery'],'Camera, changing views':['mine-lenses'],'One shift or three':['mine-stock-example','mine-stock-cash'],'Coal, buying':['trade-bunker','trade-standing-coal'],'Coal, hewing':['mine-coal'],'Map of the Reach':['region-reach-map'],'Changing the lens':['mine-lenses'],'Warden':['summit-warden'],'Usurper':['summit-usurper'],'Ascendant':['summit-ascendant'],'Empty Chair':['summit-empty'],'Moth Queen':['summit-moth-portrait','summit-ascendant'],'Hollow Stag':['summit-stag-portrait','summit-usurper'],'Bell Below':['summit-bell-portrait','summit-warden'],'Cinder':['trade-marks'],'Salt':['trade-marks'],'Ichor':['mine-stock-example','trade-marks'],'Glass':['trade-make-seal','trade-white-stair'],'Tonic':['trade-make-seal','summit-chapel'],'Coil':['trade-recipes','trade-make-seal'],'Seal':['trade-make-seal','region-election'],'Button guide':['basics-controls'],'Old saves':['basics-return','journal-transfer'],'The station quarter':['opening-people'],'Tools of the House':['craft-gear','craft-sockets'],'Batteries and .sav files':['basics-return','journal-transfer'],'Saved visits':['journal-visit','journal-mines'],'Danger forecast':['house-odds','house-guard'],'Hiring Hall':['roster-mine-first','house-hire'],'Two quiet watches':['house-quiet-watches','house-odds'],'Case solutions':['chap-cases','cases-bell-register','cases-appeals-opening'],'Trade marks':['trade-marks'],'Growth Note':['opening-loan','route-first-steam'],'Repair Note':['opening-loan','trade-founding-note']}.items():add(k,*ids)
 for term,ids in {
  'Build a second drill': ('mine-orders','mine-fittings','mine-working-gallery'),
  'Build a second gallery': ('mine-cut-and-light','mine-working-gallery'),
  'Clock that adds time': ('summit-chapel','summit-awakening'),
  'Draw surplus': ('opening-draw','trade-purses'),
  'Founding seam, 48 and 69 ore': ('mine-stock-example','mine-minerals','journal-mines'),
  'Company register': ('house-appointments','house-sheets'),
  'Freight receipt, $34': ('trade-tenders','finder-05-4'),
  'House cash versus the pit till': ('trade-purses','opening-draw'),
  'Machine sockets': ('craft-sockets',),
  'Repair bill': ('opening-fit','mine-breakage','house-repairs'),
  'Seal, manufactured good': ('trade-make-seal','region-election'),
  'Shipping stamp': ('trade-levies','trade-tenders','trade-consignment'),
  'Wait at Pit Station': ('opening-call',),
  'Wait or advance a shift': ('basics-clock','mine-away-work'),
  'Ward votes, filed and live': ('region-guard','route-three-ward-leases'),
 }.items():add(term,*ids)
 for ch,pid in zip(['Mines','House','City','Old Gods'],['journal-mines','journal-house','journal-city','journal-old-gods']):add(ch+', visits',pid)
 for term,ids in subjects.items():
  ids.sort(key=allids.get)
  if len(ids)>4:print('index long',term,ids)
 keys=sorted(subjects,key=norm)
 # Column breaks respect the alphabetical dividers. A continuing letter is repeated.
 def letter(k):return norm(k)[0].upper()if norm(k)[0].isalpha()else'0–9'
 def fit(budget):
  cols=[];col=[];ht=0;last=None
  for k in keys:
   lt=letter(k);delta=1+(1.33 if last!=lt else 0)
   if ht+delta>budget or (lt!=last and ht+delta+1>budget):
    cols.append(col);col=[];ht=0;last=None;delta=2.33
   col.append((k,subjects[k],lt if lt!=last else None));ht+=delta;last=lt
  if col:cols.append(col)
  return cols
 cap=36.9;num=math.ceil(len(fit(cap))/2)
 best=None
 for cap0 in seq(36.9,30,.05):
  cols=fit(cap0)
  if len(cols)>num*2:break
  ht=[len(c)+sum(1.33 for _,v,g in c if g)for c in cols]
  score=min(ht)
  if best is None or score>best[0]:best=(score,cols,cap0)
 _,cols,cap=best
 print('Subjects',len(keys),len(cols), 'column capacity',cap)
 pgs=[]
 for j in range(0,len(cols),2):
  pair=cols[j:j+2];letters=[g for arr in pair for _,_,g in arr if g]
  aa=letters[0];zz=letters[-1];key=aa if aa==zz else aa+' to '+zz
  pgs.append(dict(id=pagekey(j//2),kind='subjectindex',title='Subject index   •   '+key,booktitle='Subject index   •   '+key if j else 'Subject index',level=1 if j else 0,section='Subject index',chap='index',sub='People, places and rules',colour=PINE,columns=pair,letters=letters,spread=key,spacing=min(19.8,659/cap)))
 return pgs
def draw(b,p):
 b.header();b.text('Subject index',L,89,'Black',32.4,INK)
 b.text(p['spread'],R,89,'Ser',21.5,b.acc,'r')
 if p['id']=='index':b.cap('Includes ending names',M+56,88,8.3,MUTED,'c',175,1)
 dest={}
 for q in b.pages:
  for lt in q.get('letters',[]):dest.setdefault(lt,q['id'])
 for j,(k,dst)in enumerate(dest.items()):
  ww=U/len(dest);xx=L+ww*(j+.5);cc=b.acc if k in p['letters']else MUTED
  if k in p['letters']:b.rect(xx-ww*.46,102,ww*.92,21.3,cc)
  b.text('#' if k[0]=='0'else k,xx,116.5,'Bold',10.9,CHALK if k in p['letters'] else cc,'c')
  b.link(xx-ww*.5,101,ww,23,dst)
 gap=25
 b.line(M,145,M,792,FAINT,.44)
 for i,rows in enumerate(p['columns']):
  x=L+i*(COL+24);y=139;h=p['spacing']
  for name,ids,let in rows:
   if let:
    b.text(let,x,y+15,'Ser',16.4,b.acc)
    b.line(x+(39 if len(let)>1 else 20),y+10,x+COL,y+10,BRASS,.5)
    y+=h*1.33
   r=x+COL;numcol=27
   left=COL-len(ids)*numcol-7
   wid=b.text(name,x,y+12.2,'Text',12.95,INK,'l',left,fit=True)
   if left-wid>11:b.line(x+wid+5,y+9,x+left+2,y+9,FAINT,.41,[1.1,2.25])
   b.link(x,y-1,left+6,h,ids[0])
   for n,dst in enumerate(reversed(ids)):
    xx=r-n*numcol
    b.text('%03d'%b.num(dst),xx,y+12.1,'Demi',10.8,b.acc,'r')
    b.link(xx-numcol+1,y-1,numcol,h,dst)
   y+=h
  if y>808:b.fail('index overflow',i,y)
 b.footer(own=('chap-finder','Picture index'))
