from press import *
from writing import special
REFS='''
basics-deed basics-save basics-deed opening-call opening-call opening-call opening-loan opening-loan opening-fit opening-sale
basics-save basics-controls basics-deed basics-books basics-books house-appointments basics-save basics-save basics-return basics-aim
house-cabinet house-cabinet house-sheets house-sheets house-leases house-sheets trade-quarter opening-cold trade-quarter mine-away-work
house-hire house-hire house-appointments house-service house-appointments house-appointments house-offices house-training craft-kit house-checks house-works house-repairs
mine-stock-example trade-purses mine-command mine-payroll mine-coal mine-plan-choice mine-plan-operation craft-tree craft-book craft-workings craft-sockets trade-make-seal
trade-warehouse trade-purses trade-exchange-lot trade-exchange-lot trade-forecast trade-city-credit trade-city-credit trade-city-credit trade-city-credit trade-family-notes trade-founding-note trade-family-notes trade-levies trade-recipes trade-tenders trade-consignment trade-tenders trade-tenders
region-reach-map region-journey trade-leases region-charters region-charters trade-charters trade-network trade-rail-petition region-railway region-city-map region-city-directory region-frontage region-frontage region-guard region-services region-privileges region-inquiry-map
region-election region-guard region-factions region-factions cases-opening cases-travel cases-heirloom-use
cases-appeals-opening cases-heirloom-use summit-chapel summit-usurper summit-awakening summit-road summit-resolve summit-resolve summit-ledger summit-ledger
'''.split()
HEADS=['At the title','The first reports','Quill and the journals','Cabinet and reports','The company','Stewards and the watch','Work underground','Orders and studies','The counting room','Credit and contracts','Market and consignment','Roads and railways','City and country','Politics and petitions','Hearings and rites','The final climb']
GROUPS=['Deed and reference','House and orders','People and protection','Mine and engineering','Trade and credit','Maps and leases','Council and case files','Testimony and the reckoning']

# Secondary links answer a second common question raised by the same view.
RELATED = {
 'TITLE': ('Controller buttons', 'basics-controls'),
 'INTRO': ('Draw cash from the mine', 'opening-draw'),
 'OFFICERS': ('Interview and retain someone', 'house-hire'),
 'POST': ('Shaw’s first appointment', 'opening-post'),
 'RISK': ('How defences change the odds', 'house-odds'),
 'MINE': ('Enter live command', 'mine-command'),
 'SUPPLY': ('Buy coal for a working pit', 'trade-bunker'),
 'ORDERS': ('Plans and spending limits', 'mine-plan-choice'),
 'TECHNIQUE': ('See every prerequisite', 'craft-tree'),
 'FINANCE': ('Debts and family advances', 'trade-family-notes'),
 'CLUB': ('Warehouse commission terms', 'trade-levies'),
 'LOANS': ('Borrowing and repayment', 'trade-city-credit'),
 'DEMAND': ('Compare sales and freight', 'strategy-industrialist'),
 'FREIGHT': ('Two panes on the Express', 'trade-white-stair'),
 'WARD': ('Find the Glass recipe', 'trade-recipes'),
 'WILD': ('Public files and private deals', 'region-field-bargains'),
 'FACTION': ('Improve standing', 'region-audiences'),
 'OATH': ('Check the terms of the pledge', 'summit-chapel'),
 'PATHS': ('Pack the right provisions', 'summit-goods'),
 'MOUNT': ('Check remaining travel time', 'summit-road'),
 'WOKE': ('Check the time to the summit', 'summit-road'),
 'CLASH': ('Full trial costs by rite', 'summit-harm-table'),
}
COPY = {
 'opening-2': ('Inez Shaw at the pit', 'Pell is on the lift. Shaw asks you to find a buyer in Saint Orra.'),
 'SOCKET': ('Machine sockets', 'I and II name the left and right slots. Open a part to read its study requirement.'),
 'opening-1': ('Saint Orra on the first day', 'Read Wait here for post at Pit Station. Leave the map open until Shaw’s dispatch arrives.'),
 'opening-3': ('News of the accident', 'Read the $64 repair bill. Press A on Find a lender in town to look for Lady Vale.'),
 'RISK': ('Danger forecast', 'Check the next draw. Defences shows which risks a patrol or fitting can reduce.'),
 'UPKEEP': ('Service and patrols', 'Read the repair bill, the threat and the steward’s authority before paying.'),
 'FIELD': ('Mine Command', 'Open Mine Status, Patent Book, Crew or Bunker while you stay underground.'),
 'DEMAND': ('By commission', 'Sign for one full shift and use a family shipping stamp. Check the goods and payment first.'),
 'FREIGHT': ('Freight receipt', 'One Glass sold for $34 on this signed waybill. Check the named destination and lot.'),
 'RIDE': ('Journey quote', 'Check the arrival time. A cash figure may be the offered lease, separate from the trip.'),
 'ROLL': ('Charter register', 'Compare the twelve businesses and see which charters are in service.'),
 'PATHS': ('The road to Mount Orra', 'Count road shifts and trial shifts before you leave Ash Chapel.'),
 'MOUNT': ('The summit', 'Review the three possible acts and the starting resolve for each.'),
}

def pages():
 items=data('screen-finder');assert len(REFS)==len(items),(len(REFS),len(items))
 out=[];n=0
 for i,item in enumerate(items):
  item['refpage']=REFS[i];item['ordinal']=i+1
  code=item['code']
  item['also']=RELATED.get(code)
  if code in COPY:item['title'],item['hint']=COPY[code]
  if item['code']=='MANUAL':item['title']='The [i] reference'
 for idx,(group,g)in enumerate(itertools.groupby(items,key=lambda z:z['group'])):
  subs=list(g);assert group==GROUPS[idx]
  n=len(subs);count=math.ceil(n/4)
  lengths=[n//count+int(j<n%count)for j in range(count)]
  assert min(lengths)>=3
  start=0
  for j,length in enumerate(lengths):
   sub=subs[start:start+length];start+=length
   s=group
   a=sub[0]['ordinal'];end=sub[-1]['ordinal']
   pid='finder-%02d-%d'%(idx+1,j+1)
   title=s+'  ·  '+str(j+1)+' of '+str(count)
   out.append(special(pid,title,'finder',group_index=idx,labels=sub,group=group,sub='Screens %03d to %03d'%(a,end),serial=(j+1,count),booktitle=s+'   '+str(j+1)+' / '+str(count)))
 return out
def second_link(b,q,x,t,w):
 label,target=q['also']
 b.jump(label,target,x,t,w,'Demi',10.5)

def draw(b,p):
 b.header()
 b.text(p['group'],L,91,'Black',32.7,INK,maxw=U-73,fit=True)
 j,c=p['serial']
 b.text(str(j)+' / '+str(c),R,89,'Ser',16,b.acc,'r')
 msg='Select a screen to open its rules or worked example.' if p['group_index']!=7 else 'Spoilers for hearings, rites and the end of the campaign.'
 b.text(msg,L,117,'It',14.35,MUTED)
 rows=p['labels']
 if len(rows)==4:
  for i,q in enumerate(rows):
   x=L+(COL+24)*(i%2);t=143+334*(i//2)
   pic=q['ref']
   b.frame(pic,x+17,t,234,4.3)
   yy=t+233
   b.text(q['title'],x,yy,'Ser',14.7,INK,maxw=226,fit=True)
   b.text('%03d'%b.num(q['refpage']),x+COL,yy,'Ser',12.7,b.acc,'r')
   b.text(shape(q['where']),x,yy+18,'Demi',10.5,b.acc,maxw=COL,fit=True)
   end=b.para(q['hint'],x,yy+27,COL,'Text',12.1,14.2,TYPE)
   if end>t+(305 if q['also'] else 321):b.fail('finder caption',q['title'],end-t)
   b.link(x,t-5,COL,309 if q['also'] else 322,q['refpage'])
   if q['also']:second_link(b,q,x,t+305,COL)
  b.line(L,455,R,455,FAINT,.55)
 else:
  for i,q in enumerate(rows):
   x=L+4;t=151+219*i
   if i:b.line(L,t-17,R,t-17,FAINT,.55)
   b.frame(q['ref'],x,t,205,4)
   x=L+236
   b.cap('Screen '+str(q['ordinal']).zfill(3),x,t+22,9,b.acc)
   b.text(q['title'],x,t+52,'Ser',20.6,INK,maxw=R-x,fit=True)
   end=b.para(shape(q['where']),x,t+65,R-x,'Demi',11.8,14.6,b.acc)
   end=b.para(q['hint'],x,end+12,R-x,'Text',14.35,17.2)
   if end>t+159:b.fail('finder margin',end-t,q['title'])
   b.text('Read the reference',x,t+178,'It',12,MUTED)
   b.line(x+105,t+174,R-36,t+174,FAINT,.55,[1,2])
   b.text('%03d'%b.num(q['refpage']),R,t+178,'Ser',13.9,b.acc,'r')
   b.link(L,t-6,U,191 if q['also'] else 203,q['refpage'])
   if q['also']:second_link(b,q,x,t+186,R-x)
 if p['group_index']==3:
  b.footer(own=('mine-lenses','Live mine lenses and gauges'))
 else:b.footer(own=('chap-finder','Screen finder contents'))
