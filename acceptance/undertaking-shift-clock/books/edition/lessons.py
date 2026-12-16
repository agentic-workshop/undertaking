from press import *
PANELS={'house-leases':'@pit','house-quirks':'@officer48','house-pressure':'@cave','house-conduct':'@mail','house-guard':'@mill',
 'craft-orders':'@lab','craft-drills':'@rail','craft-sockets':'@mill','craft-combinations':'@desk',
 'trade-warehouse':'@dock','trade-leases':'@exchange','region-station-directory':'@road','region-inquiry-register':'@shore',
 'region-field-bargains':'@dock','region-city-directory':'@exchange','region-services':'@mill','region-audiences':'@paper','summit-harm-table':'@peak'}
BADGES={'basics':'Field note','opening':'On this run','house':'At the desk','mine':'Pit note','craft':'In practice','trade':'Ledger note','region':'Local advice','cases':'Case note','summit':'Last orders','strategy':'Your test','route':'On this run','journal':'Try it'}
def caph(caption,w,z=10.7):
 return ph(caption,'Sans',z,w-22,z*1.26)
def caption(b,caption,n,x,t,w,z=10.7):
 h=caph(caption,w,z)
 b.text('%02d'%n,x,t+z*.82,'Bold',z*.9,b.acc)
 b.para(caption,x+22,t,w-22,'Sans',z,z*1.26,MUTED)
 return t+h
def smallArt(b,art,x,t,w,h):
 iw,ih=dims(art);aw=min(w,h*iw/ih)
 b.frame(art,x+(w-aw)/2,t+(h-aw*ih/iw)/2,aw,3)
def block_measure(block,w,sz,f='Text',lead=None):
 lead=lead or sz*1.17
 return sz*1.6+ph(block[1],f,sz,w,lead)
def block(b,block,x,t,w,sz=13.8,f='Text',lead=None,num=None,ink=None):
 lead=lead or sz*1.17
 col=ink or b.acc
 pad=0
 if num:
  pad=sz*1.72;b.dot(x+sz*.62,t+.58*sz,sz*.61,col)
  b.text(str(num),x+sz*.62,t+sz*.84,'Bold',sz*.73,CHALK,'c')
 b.text(block[0],x+pad,t+sz*.96,'Ser',sz*1.15,col,maxw=w-pad,fit=True)
 return b.para(block[1],x,t+sz*1.60,w,f,sz,lead,TYPE)
def blocks_four(b,blocks,top,bt,numbered=False,maxsize=14.35):
 avail=bt-top;best=None
 for z in seq(maxsize,10.45,.12):
  lead=z*1.17;bh=[block_measure(v,COL,z,lead=lead) for v in blocks]
  if len(bh)==4:rh=[max(bh[:2]),max(bh[2:])]
  elif len(bh)==3:rh=[max(bh[:2]),block_measure(blocks[2],U,z,lead=lead)]
  elif len(bh)==2:rh=[max(bh)]
  else:rh=[block_measure(blocks[0],U,z,lead=lead)]
  free=avail-sum(rh)
  if free>=max(0,len(rh)-1)*11:break
 if free<0:b.fail('four blocks',free)
 b.stats.append((b.pid,'blocks',round(z,2),round(free,1)))
 gap=min(25,max(0,free))if len(rh)>1 else 0
 shift=(free-gap)*.4
 t=top+max(0,shift)
 for j,g in enumerate(blocks):
  col=j%2;row=j//2
  w=U if len(blocks)%2 and j==len(blocks)-1 else COL
  x=L+col*(COL+24);tt=t+(rh[0]+gap)*row
  ink=b.acc
  if b.pid.startswith('cases-')and j==3 and b.p.get('serial'):ink=PINE if b.acc!=PINE else WINE
  end=block(b,g,x,tt,w,z,lead=lead,num=j+1 if numbered else None,ink=ink)
  if end>bt+.01:b.fail('endblock',end-bt)
  if len(rh)==2 and j==2 and gap>=17:b.line(L,tt-gap*.5-1,R,tt-gap*.5-1,FAINT,.4)
def pair(b,pics,t,w=246,cz=10.7,link=True):
 bot=t
 for i,(k,cap) in enumerate(pics):
  x=L+i*(COL+24);left=x+(COL-w)*.5
  edge=b.frame(k,left,t,w,4.6,link=b.uses.get('pic-links',{}).get(k) if link else None)
  yy=caption(b,cap,i+1,x,edge+13,COL,cz)
  bot=max(bot,yy)
 return bot
def sidelesson(b,p,top,bt):
 pics=p['pictures'];blocks=p['blocks'];av=bt-top
 lw=246;tw=U-lw-27
 sizes=[(n,tw,block_measure(g,tw,13.8))for n,g in enumerate(blocks)]
 for z in seq(14.3,10.6,.12):
  hh=[block_measure(g,tw,z)for g in blocks]
  free=av-sum(hh)
  if free>=12*(len(hh)-1):break
 if free<0:b.fail('sidebar overflow',free)
 b.stats.append((b.pid,'side',z,round(free)))
 t=top+max(0,free-72)*.4;gap=min(24,free/(len(hh)-1))
 for i,g in enumerate(blocks):
  end=block(b,g,L+lw+27,t,tw,z,num=i+1 if p.get('sec') in ('opening','route') else None)
  t=end+gap
 avail=av;sz=10.8
 chs=[caph(c,lw,sz) for k,c in pics];phs=[dims(k)[1]/dims(k)[0]for k,c in pics]
 w=min(lw-8,(avail-sum(chs)-len(pics)*13-(len(pics)-1)*21)/sum(phs))
 rem=avail-w*sum(phs)-sum(chs)-13*len(pics)
 t=top+min(9,rem/4)
 if len(pics)==1:
  c=b.p.get('art','@paper');h=w*dims(c)[1]/dims(c)[0]
  if h+50<rem:
   t=top+(rem-h-34)/2
   b.frame(c,L+(lw-w)/2,t,w,4);t+=h+36
  else:t=top+rem/2
 for i,(k,c)in enumerate(pics):
  edge=b.frame(k,L+(lw-w)/2,t,w,4)
  t=caption(b,c,i+1,L,edge+13,lw,sz)+max(14,rem-2*min(9,rem/4))
 if len(pics)==2 and t-max(14,rem-2*min(9,rem/4))>bt+.01:b.fail('side caption',t,bt)
 b.line(L+lw+13,top,L+lw+13,bt,FAINT,.5)
def lesson(b,p):
 pics=p.get('pictures',[]);blocks=p['blocks']
 intro=b.heading()
 top=intro+16;bot=735
 section=p.get('sec')
 if len(pics)==1 or p.get('side',False):
  sidelesson(b,p,top,bot)
 else:
  assert len(pics)==2
  cz=10.65;caphh=max(caph(cp,COL,cz)for _,cp in pics)
  w=250
  for cand in (254,248,240,232,222,214,206):
   start=top+.9*cand+13+caphh+16
   z=13.2
   h=[block_measure(g,COL,z) for g in blocks]
   w=cand
   if sum(max(h[k:k+2]) for k in range(0,len(h),2))+12<=bot-start:break
  y=pair(b,pics,top,w,cz)
  b.line(L,y+7,R,y+7,BRASS,.55)
  blocks_four(b,blocks,y+18,bot,p.get('sec')in ('opening','route'))
 b.note(p['tip'],label=p.get('label',BADGES.get(section,'Field note')))
 b.footer()
def tablestyle(t,z,w=U,icons=None):
 widths=[q*w for q in t['widths']];hx=8.25;hl=z*1.12;cl=z*1.18
 if abs(sum(widths)-w)>1:raise ValueError(widths)
 heads=[ph(str(s),'Bold',z*.89,widths[j]-hx*2,hl) for j,s in enumerate(t['head'])]
 rows=[]
 for row in t['rows']:
  assert len(row)==len(widths)
  hh=[ph(str(s),'Text' if j else 'TextB',z if j else z*1.01,widths[j]-hx*2-(22 if icons and j==0 else 0),cl)for j,s in enumerate(row)]
  rows.append(max(hh))
 return [max(heads)]+rows
def grid(b,tab,t,bt,zmax=13.4,zmin=10.4,x=L,w=U,icons=None):
 for z in seq(zmax,zmin,.12):
  hh=tablestyle(tab,z,w,icons)
  margin=(bt-t-sum(hh))/(len(hh))
  if margin>=9:break
 if margin<4:b.fail('dense table',margin,z)
 widths=[n*w for n in tab['widths']];hl=z*1.12;cl=z*1.18;hx=8.25
 y=t;col=b.acc
 # A pale wash for every other line. Baselines are aligned for cells of equal depth.
 for i,row in enumerate([tab['head']]+tab['rows']):
  h=hh[i]+margin
  if i==0:b.rect(x,y,w,h,col)
  elif i%2:b.rect(x,y,w,h,mix(PAPER,col,.055))
  if i>0:b.line(x,y+h,x+w,y+h,FAINT,.38)
  xx=x
  for j,s in enumerate(row):
   fw=widths[j];fg='Bold' if not i else 'Text' if j else 'TextB'
   fs=z*.89 if not i else z if j else z*1.01
   fc=CHALK if not i else TYPE if j else INK
   ld=hl if not i else cl
   extra=0
   if icons and not j and i:
    extra=22;b.mark(i-1,xx+hx,y+(h-14)*.5,16,col)
   h0=ph(str(s),fg,fs,fw-2*hx-extra,ld)
   if j:b.line(xx,y+4 if not i else y,xx,y+h-4 if not i else y+h,mix(col,PAPER,.3)if not i else FAINT,.33)
   b.para(str(s),xx+hx+extra,y+(h-h0)*.5+.85,fw-2*hx-extra,fg,fs,ld,fc)
   xx+=fw
  y+=h
 b.line(x,y,x+w,y,col,.65)
 b.tables[b.pid]=dict(z=z,pad=round(margin,2),top=round(t,2),height=round(bt-t,2))
 return y
def tablepage(b,p):
 tab=p['table'];pics=p.get('pictures',[]);blocks=p.get('blocks',[])
 intro=b.heading();top=intro+17;bot=731
 section=p.get('sec')
 col=b.acc
 if len(pics)==2:
  z=12.85;lead=z*1.17;bh=block_measure(blocks[0],U,z)
  cz=10.45;cc=max(caph(cp,COL,cz)for _,cp in pics)
  minrow=sum(tablestyle(tab,11.95))+8.8*(len(tab['rows'])+1)
  w=min(250,max(177,round((bot-top-cc-13-13-bh-15-minrow)/.9)))
  pair_end=pair(b,pics,top,w,cz)
  end=grid(b,tab,pair_end+13,bot-bh-15,zmax=12.8,zmin=9.8)
  block(b,blocks[0],L,end+15,U,z)
 elif len(pics)==1:
  k,cp=pics[0];imgw=248;txtw=U-imgw-34
  ht=sum(tablestyle(tab,12.65))+10*(len(tab['rows'])+1)
  imgw=min(260,max(198,(bot-top-31-ht)/.9))
  txtw=U-imgw-34;cz=10.95
  for z in seq(14.6,10.8,.15):
   h=block_measure(blocks[0],txtw,z);cc=caph(cp,txtw,cz)
   if h+cc+22<=imgw*.90:break
  y=b.frame(k,L+4,top,imgw,4.5)
  gap=imgw*.9-h-cc
  x=L+imgw+34
  start=top+max(0,gap-22)*.4
  yy=block(b,blocks[0],x,start,txtw,z)
  b.line(x,yy+9,R,yy+9,FAINT,.5)
  cy=caption(b,cp,1,x,yy+19,txtw,cz)
  if cy>y+4:b.fail('caption',cy,y)
  grid(b,tab,y+24,bot,zmax=13.85,zmin=10.15)
 else:
  icon=p['id']=='trade-warehouse';art=p.get('art',PANELS.get(p['id'],'@paper'))
  z=13.6;w=COL if len(blocks)>1 else U
  bh=max(block_measure(q,w,z)for q in blocks)
  ht=sum(tablestyle(tab,12.7,U,icon))+10*(len(tab['rows'])+1)
  room=bot-top-bh-22-ht
  if room>77 and art and dims(art)[0]/dims(art)[1]>2.5:
   artw=min(U-8,(room-22)*4)
   if artw>=330:
    y=b.frame(art,M-artw/2,top,artw,4);top=y+20
  elif room>25 and len(blocks)==1 and art:
   w=U*.59
   bh=block_measure(blocks[0],w,z)
   if bot-top-bh-20>=ht-32:
    smallArt(b,art,L+w+21,bot-bh,U-w-26,bh)
   else:w=U;bh=block_measure(blocks[0],w,z)
  end=grid(b,tab,top,bot-bh-19,zmax=14.25,zmin=10.3,icons=icon)
  for i,bl in enumerate(blocks):block(b,bl,L+i*(COL+24),end+19,w,z)
 b.note(p['tip'],label=p.get('label',BADGES.get(section,'Field note')))
 b.footer()
def common(b,p):
 (tablepage if p.get('table')else lesson)(b,p)
