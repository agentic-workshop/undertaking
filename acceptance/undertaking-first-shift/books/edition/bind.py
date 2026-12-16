from press import *
import lessons,plates,front,cartography,mineral,testimony,portraits,visitbook,finder
from writing import special
import subjectindex
DESIGN=[
('basics','Getting your bearings',WINE,'@orra','Buttons, time, help and saving','A mine in the hills, a city under the wheel and one name in both ledgers. Learn what each button can change.',[
('basics-loop','What a House can do'),('basics-controls','Controls on a cartridge or keyboard'),('basics-sheet','Tabs, scroll bars and the Codex'),('basics-clock','The shift bell, the score and the save file'),('basics-aim','Find an answer by the problem')]),
('opening','The broken lift','88402a','@rider','The first day with a Repair Note','Inez Shaw has ridden through the night. You have $42 in the pit and a repair bill for $64. First, call on Lady Vale.',[
('opening-call','The station quarter and the first loan'),('opening-fit','The fitter and the first $30'),('opening-cold','A cold bunker and no House cash'),('opening-rig','A damaged rig with ore still below'),('opening-draw','Shaw’s retainer and first post')]),
('mine','Below the yard',PINE,'@cave','Geology, freight, labour and the watch','A mine is a route from a buried seam to a paying customer. Follow it in both directions before you add another machine.',[
('mine-lenses','The two lenses and eight gauges'),('mine-stock-example','Ore remaining, Ichor held and cash received'),('mine-geology','Rock, water and a gallery worth cutting'),('mine-freight','Carts, cage, coal and steam'),('mine-payroll','Hands, wages and unattended work'),('mine-watch','Waves, sentries and giants'),('mine-plan-choice','Steward plans and two working galleries')]),
('house','The House','69374d','@face2','Offices, service, risk and security','A title brings a stream of work. The person you post, the orders you sign and the protections you build determine how much survives.',[
('house-cabinet','The Cabinet and the register'),('house-hire','Retainers, working posts and new leases'),('house-service','Rank, quirks, loyalty and corruption'),('house-offices','Offices and the articles of the House'),('house-checks','Four dangers and a quiet watch')]),
('roster','The hiring hall','69442d','@face0','All 48 candidates on deed 51A7','In the next twelve leaves the clerk has set down every interview on the first deed. Choose a steward for the danger you expect.',[
('house-hire','How to read an interview'),('roster-mine-first','Mine candidates'),('roster-rail-first','Rail candidates'),('roster-ward-first','Ward candidates')]),
('craft','Patents & fittings','27525c','@lab','Six branches, 120 ranks and tactical skills','Study once for the whole House. Then decide which machine, holding or officer is worth the cost of putting the study to work.',[
('craft-book','One Patent Book for the estate'),('craft-tree','Every prerequisite at a glance'),('craft-engineering','The six branches, rank by rank'),('craft-field-equipment','Field orders and the price of a route'),('craft-kit','Twelve specialist Orders and Drills'),('craft-gear','Holding gear and eight workshop sockets'),('craft-combinations','Working combinations')]),
('trade','The counting room','803441','@director','Credit, goods, markets and rail','The truck pays the pit. The Exchange pays the House. Where you need the next dollar may decide which order to sign.',[
('trade-purses','Accounts, the bell and the first note'),('trade-city-credit','City credit and family obligations'),('trade-marks','The warehouse and workshop recipes'),('trade-bunker','Coal, market lots and forecasts'),('trade-rail-petition','The railway, charters and freight')]),
('region','The Reach','19545b','@master','Twenty stations, nine inquiries and Saint Orra','At each stop there is a price in shifts. Bring the goods, hear the witnesses and learn which families can deliver a vote.',[
('region-reach-map','Map of the Reach and its charters'),('region-inquiry-map','Twenty-seven inquiry witnesses'),('region-city-map','Saint Orra, its streets and workshops'),('region-factions','Factions, patrons and the cost of amends'),('region-election','Three votes and a surety')]),
('strategy','Ways to play','70403e','@face1','Four careers and decisions under pressure','Choose the result you want from the next circuit. Change direction when the accounts, the votes or the mountain demand it.',[
('strategy-miner','The miner’s circuit'),('strategy-industrialist','The industrialist’s first buyer'),('strategy-official','A durable majority'),('strategy-investigator','Investigations with a purpose'),('strategy-triage','Bills, delays and the last detour')]),
('journal','The playable journal','604362','@paper','The offline kit and 16 starting saves','Open the campaign or borrow a moment from another playthrough. Take the controls, make a different choice and keep its own save.',[
('journal-start','Open the kit and choose a visit'),('journal-transfer','Export or import a save'),('journal-screen','Play from a recorded screen'),('journal-glass','A different sale at the Exchange'),('journal-mines','Sixteen moments to try'),('journal-decisions','Eleven paired decisions')]),
('cases','The case files',WINE,'@veil','Evidence, verdicts, heirlooms and appeals','Each settlement leaves an object and a version of the truth. Follow the witnesses into a second file before you decide who gets heard.',[
('cases-opening','How to investigate'),('cases-bell-register','The four registers of six cases'),('cases-six-coats','Twenty-four complete case solutions'),('cases-heirloom-use','Invoke the heirlooms'),('cases-appeals-opening','The eight appeals')]),
('route','The road to Council','824228','@crown','A worked Growth Note campaign','One deed, two verdicts and a ballot. Begin with Growth, recruit Shaw, open a second pit and lead three wards to the Council.',[
('route-first-steam','Sign a Growth Note or open First steam'),('route-red-abbey','From Red Abbey to the bakehouse'),('route-wages-and-credit','Two verdicts and a loan'),('route-make-the-seal','The four products and their ingredients'),('route-three-ward-leases','Ward leases and live support'),('route-provost-at-awakening','The signature that makes a Lord Provost')]),
('summit','The mountain','593c68','@peak','The three powers and all four endings','The old thing under the hill has a name. Read what it wants and what you can afford to give it. Count every shift on the road.',[
('summit-old-gods','Meet the Bell, the Stag and the Queen'),('summit-awakening','The clock, the routes and Ash Chapel'),('summit-resolve','Resolve and the full harm tables'),('summit-warden','The Warden, Usurper and Ascendant'),('summit-empty','The two failures of the Empty Chair'),('summit-ledger','The closing account')]),
('finder','Screen finder','23535a','@desk','106 screens with routes and page links','Find the view in front of you. Select its picture or the number beside it to turn to the matching rules or example.', [('finder-%02d-1'%i,x) for i,x in enumerate(finder.GROUPS,1)])]
AFTER={'mine-lenses':'mine-command','mine-gauges':'mine-readings','mine-strata':'mine-geology','mine-glints':'mine-minerals','mine-transit':'mine-freight','mine-machines':'mine-fittings','mine-stations':'mine-payroll','mine-bestiary':'mine-creatures','mine-braces':'mine-giants','region-reach-map':'region-atlas','region-inquiry-map':'region-inquiry','region-city-map':'region-streets'}
# Related readings at the foot of a lesson cross the boundaries of the books.
PAIRS=[
 ('basics-loop','strategy-purpose'),('basics-controls','mine-lenses'),('basics-sheet','house-sheets'),('basics-books','basics-keys'),('basics-deed','opening-call'),('basics-clock','trade-quarter'),('basics-music','mine-watch'),('basics-save','journal-transfer'),('basics-return','mine-plan-choice'),
 ('opening-people','trade-founding-note'),('opening-loan','route-first-steam'),('opening-fit','mine-command'),('opening-sale','mine-transit'),('opening-crew','mine-payroll'),('opening-cold','trade-purses'),('opening-refill','trade-bunker'),('opening-rig','mine-stock-example'),('opening-restart','mine-breakage'),('opening-draw','house-hire'),('opening-post','house-odds'),('opening-again','strategy-commitments'),
 ('mine-gauges','mine-readings'),('mine-stock-cash','mine-away-work'),('mine-strata','mine-geology'),('mine-glints','mine-minerals'),('mine-fittings','mine-machines'),('mine-cut-and-light','mine-orders'),('mine-freight','mine-throughput'),('mine-throughput','craft-engineering'),('mine-coal','trade-standing-coal'),('mine-steam','mine-stations'),('mine-creatures','mine-bestiary'),('mine-giants','mine-braces'),('mine-plan-operation','craft-wet-plan'),('mine-working-gallery','journal-mines'),('mine-deep-works','craft-workings'),
 ('house-cabinet','basics-aim'),('house-appointments','roster-mine-first'),('house-leases','trade-leases'),('house-lease-to-work','trade-holding-returns'),('house-service','house-training'),('house-quirks','house-veterans'),('house-conduct','house-training'),('house-offices','house-sponsorship'),('house-articles','region-factions'),('house-specialists','craft-orders'),('house-checks','house-odds'),('house-pressure','house-guard'),('house-gear','craft-gear'),('house-quiet-watches','journal-house'),('house-repairs','trade-fittings'),
 ('craft-tree','craft-book'),('craft-industry','trade-make-seal'),('craft-state','region-patronage'),('craft-service','house-hire'),('craft-capital','trade-city-credit'),('craft-field-equipment','mine-throughput'),('craft-kit','craft-training-for-jobs'),('craft-drills','house-gear'),('craft-combinations','strategy-purpose'),('craft-sockets','trade-standing-batches'),
 ('trade-marks','trade-warehouse'),('trade-recipes','trade-make-seal'),('trade-family-notes','region-guard'),('trade-levies','strategy-triage'),('trade-rail-petition','region-railway'),('trade-network','region-reach-map'),('trade-exchange-lot','journal-glass'),('trade-forecast','strategy-industrialist'),('trade-charters','region-charters'),('trade-consignment','trade-white-stair'),
 ('region-station-directory','region-reach-map'),('region-atlas','region-reach-map'),('region-journey','region-atlas'),('region-inquiry','region-inquiry-map'),('region-inquiry-register','region-field-bargains'),('region-streets','region-city-map'),('region-city-directory','region-city-map'),('region-frontage','region-services'),('region-privileges','region-election'),('region-audiences','region-patronage'),('region-guard','strategy-official'),
 ('route-provost-at-awakening','summit-goods'),('summit-resolve','summit-harm-table'),('summit-warden','summit-bell-portrait'),('summit-usurper','summit-stag-portrait'),('summit-ascendant','summit-moth-portrait'),('summit-chapel','summit-road'),('summit-empty','summit-ledger')]
def compose(with_subjects=True):
 attach=defaultdict(list)
 for key,rows in plates.CUSTOM.items():attach[key].extend(rows)
 for mod in (cartography,mineral,testimony):
  for p in mod.pages():
   tag=p['id'];par=AFTER.get(tag)
   if not par:par='summit-old-gods' if tag.startswith('summit-') else 'cases-appeals-opening' if tag.startswith(('cases-gaols-','cases-heights-')) else 'cases-travel'
   attach[par].append(p)
 out=[special('cover','Undertaking • The Player’s Guide','cover'),special('welcome','Before the first bell','foreword'),special('contents','Contents','contents'),special('evening','Choose your first evening','starter')]
 for q in out:q['level']=0;q['section']='Undertaking';q['colour']=WINE
 allcases={r['id']:(j+1,r['cycle'])for j,r in enumerate(data('docket')['cases'])}
 appeals={r['id']:j+1 for j,r in enumerate(data('docket')['appeals'])}
 for n,(part,title,colour,art,caption,intro,leads)in enumerate(DESIGN,1):
  entry='chap-'+part
  base=dict(sec=part,rn=roman(n),section=title,colour=colour,chap=entry)
  out.append(dict(id=entry,title=title,booktitle=roman(n)+'   '+title,level=0,kind='chapter',blurb=caption,deck=intro,art=art,lead=leads,warn=part in ('cases','route','summit'),**base))
  rows={'roster':portraits.pages,'journal':visitbook.pages,'finder':finder.pages}.get(part,lambda:data(part))()
  for j,q in enumerate(rows):
   q.update(base)
   if part=='cases' and q['id'] in allcases:
    seqno,tab=allcases[q['id']];q['serial']=seqno
    q['colour']={'Bell':'823947','Stag':'195450','Moth':'633d6d','Petitions':'814627'}[tab]
    q['sub']='Spoilers  ·  '+tab+'  /  File '+str(seqno).zfill(2)
    q['side']=(seqno%3==2)
    q['label']='Case note'
   elif q['id']in appeals:
    q['sub']='Spoilers  ·  Appeal '+str(appeals[q['id']]).zfill(2)
    q['label']='Court note';q['side']=j%3==1
   elif part in ('route','opening'):
    q['sub']=('Growth'if part=='route' else'Repair')+' Note  ·  51A7  /  '+str(j+1).zfill(2)
   elif part=='summit':q['sub']='Spoilers  ·  Mount Orra'
   elif part=='cases':q['sub']='Spoilers  ·  Testimony'
   else:q.setdefault('sub','House of Hours')
   if not q.get('kind') and not q.get('table'):q.setdefault('side',j%3==1)
   out.append(q)
   for page in attach.pop(q['id'],[]):
    page.update(base);out.append(page)
 assert not attach,sorted(attach)
 by={p['id']:p for p in out}
 for a,z in PAIRS:
  assert a in by and z in by,(a,z)
  for key,dst in ((a,z),(z,a)):by[key].setdefault('next',(dst,'See   '+by[dst]['title']))
 for p in out:
  if p.get('serial') and p['id'] in allcases:
   d=allcases[p['id']][1];p['next']=('cases-'+d.lower()+'-register',d+'   /   File register')
  if p['id'] in appeals:p['next']=('cases-appeals-opening','Appeal rules')
  if not p.get('next') and p.get('sec') in ('route','opening','house','trade','craft','region','mine','strategy','journal','roster','summit'):
   p['next']=('chap-'+p['sec'],p['section']+'   /   Contents')
 if with_subjects:out+=subjectindex.pages(out)
 out+=[special('colophon','About this edition','colophon',level=0),special('back','Before you leave the pit','back',level=0)]
 return out
def draw(b,p):
 kind=p.get('kind')
 if kind in ('cover','foreword','contents','starter','chapter','colophon','back'):getattr(front,kind)(b,p)
 elif kind in ('mineral','testimony','cartography','visitbook','portraits','finder','subjectindex'):globals()[kind].draw(b,p)
 elif kind:getattr(plates,kind)(b,p)
 else:lessons.common(b,p)
def run():
 pages=compose();draft='--draft'in sys.argv;name='guide-draft' if draft else 'guide'
 if '--sample' in sys.argv:
  pages=[p for p in pages if p.get('kind') and p['kind']not in ('portraits','mineral','cartography','testimony','visitbook') and (p.get('kind')!='finder' or p['serial'][0]==1)];name='custom'
 b=Printer(pages,OUT/(name+'.pdf'),draft=draft)
 for i,p in enumerate(pages,1):
  b.start(p,i,level=p.get('level',1))
  try:draw(b,p)
  except Exception:print('Page failure:',i,p['id']);raise
  b.finish()
 b.save()
 print('Missing destinations:',b.missing)
 print('Chapter starts',[(p['sec'],i)for i,p in enumerate(pages,1)if p.get('kind')=='chapter'])
if __name__=='__main__':run()
