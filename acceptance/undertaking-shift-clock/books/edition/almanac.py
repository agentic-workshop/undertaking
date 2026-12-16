from first_shift import *

SUPPORT=dict(section='Buttons and saving',sec='Buttons and saving',rn='',chap='buttons',sub='Quick reference',colour=PINE)

def gridtable(b,t,rows,widths,heads,rowh=58,sz=13.5):
 b.rect(L,t,U,31,DEEP)
 x=L
 for lab,w in zip(heads,widths):
  b.cap(lab,x+9,t+19.4,9.2,CREAM,maxw=w-15,sp=1)
  x+=w
 t+=31
 for i,row in enumerate(rows):
  if i%2==0:b.rect(L,t,U,rowh,mix(PAPER,b.acc,.043))
  x=L
  for j,(s,w) in enumerate(zip(row,widths)):
   font='TextB' if j==0 else 'Text'
   z=sz if j else sz+.3
   hh=ph(s,font,z,w-17,sz*1.23)
   if hh>rowh-4:b.fail('table',s,hh)
   b.para(s,x+9,t+(rowh-hh)*.5,w-17,font,z,sz*1.23,b.acc if j==0 else TYPE)
   x+=w
  b.line(L,t+rowh,R,t+rowh,FAINT,.5)
  t+=rowh
 return t

def keys(b,p):
 t=mast(b,p)
 end=gridtable(b,t,[
 ('D-pad','Arrows','Left or Right changes tabs. Up or Down scrolls. On maps, move the pointer.','Move the white corners to the square you want.'),
 ('A','Z','Choose the highlighted line. On a map, inspect a place.','Open the orders for the selected square.'),
 ('B','X','Go back or cancel an offer before you sign.','Close the order. With all panels closed, open the House books.'),
 ('A + B','Z + X','Switch the regional map or city street view. Press both buttons together.','Switch between 1× and 3×. Release both buttons.'),
 ('Select','Shift','Open the Cabinet. Press it again to return.','Open Mine Command. Press it again to return.'),
 ('Start','Enter','Open the Guide to save, check controls or change options.','Pause the live mine. Press B to resume.')],
 [82,82,191,205],['Device','Keyboard','Books and map','Live mine'],63,13.8)
 stop=tipline(b,p)
 bodyfit(b,['!If the wrong panel opens|Press *B* to close it. Release both buttons before you try again. To zoom with a menu, press *Select* in the mine. Choose *Zoom to 3x*.',
  'If the keys move the page, click the game. Press *Escape* to pause or resume the browser player. At *SHIFT PAUSED*, press *B (X)* to resume the mine. Click the size button, such as *3×*, to switch between original size and fit to window. Game speed stays the same.'],L,end+17,U,stop,15.5)
 foot(b)

def glyphs(b,p):
 t=mast(b,p)+2
 for i,(label,action,link) in enumerate([
 ('Cinder','Heat the tally box or make Glass. Red Abbey supplies Cinder. The boiler burns coal.','cinder-report'),
 ('Salt','Buy Salt at the Exchange. Take it to Glassworks for Glass or to Physic Row for Tonic.','glass-batch'),
 ('Ichor','Collect samples from Nine Bells. Keep some for Tonic. Check the drop beside Ichor held.','stock'),
 ('Glass','Use one Cinder and one Salt. Sell Glass locally, ship it by rail or keep it for Coil.','glass'),
 ('Tonic','Use Salt and Ichor at Physic Row. Keep one Tonic for a Seal. An oath also costs one Tonic.','glass-recipes'),
 ('Coil','Use Glass and Cinder at Engine Hall. Study Metallurgy I first.','seal'),
 ('Seal','Use Coil and Tonic at Seal Court. Study Binding I first. The Council checks your Seal.','seal'),
 ('Information','Choose a line with this mark to open its Codex entry. Press B to return to the same line.','lookup')]):
  row=i//2;col=i%2
  x=L+292*col;y=t+141*row
  b.line(x,y,x+267,y,FAINT,.5)
  b.rect(x,y+12,37,37,DEEP)
  b.mark(i,x+5.5,y+19,26,GOLD)
  b.text(label,x+51,y+38,'Ser',18.5,b.acc)
  b.text(str(b.num(link)),x+266,y+36,'Demi',11,MUTED,'r')
  en=b.para(action,x,y+60,267,'Text',14.5,18.0,TYPE)
  if en>y+137:b.fail('icon',label,en-y)
  b.link(x,y+1,268,138,link)
 tipline(b,p);foot(b)

def lessonlist(b,p):
 t=mast(b,p)
 for j,(title,when,what,dest) in enumerate([
  ('A spare hand','2','Build another drill or look for fuel.','new-shift'),
  ('Four ore sold','4','Visit Saint Orra for the first clue.','loaf'),
  ('Back from town','7  1/4','Fit a fast cart. Set a coal bid.','works'),
  ('A second mine','9','Test a bid or lease Red Abbey.','away'),
  ('The widow’s claim','13  3/4','Choose a verdict. Collect an heirloom.','verdict-trip'),
  ('The cavern watch','66  3/4','Compare two turrets in the same fight.','visits'),
  ('Glass for White Stair','20','Compare a local sale with Express.','glass'),
  ('Two quiet watches','16  2/4','Check what the patrol prevents.','abbey-first-check'),
  ('A House patent','16  1/4','Give Inez a new skill.','officer-careers'),
  ('One more vote','49','Win an election. Contains late events.','standing')]):
  y=t+31+j*46.6
  if j%2==0:b.rect(L,y,U,46.6,mix(PAPER,b.acc,.047))
  b.line(L,y,R,y,FAINT,.44)
  b.text(title,L+7,y+28,'Ser',13.6,b.acc,maxw=162,fit=True)
  b.text(when,L+188,y+27,'Demi',12.3,TYPE)
  b.text(what,L+250,y+27,'Text',13.6,TYPE,maxw=262,fit=True)
  b.text(str(b.num(dest)),R-8,y+27,'Demi',12,b.acc,'r')
  b.link(L,y,U,46.1,dest)
 for x,label in ((L+7,'Lesson'),(L+187,'Shift'),(L+249,'What to try'),(R-38,'Page')):
  b.cap(label,x,t+18,9,b.acc,sp=1.1)
 b.line(L,y+46.6,R,y+46.6,BRASS,.67)
 stop=tipline(b,p)
 bodyfit(b,['The first five lessons start at different dates in one House. Changes stay in the open copy. Export before Reset or Close. Fractions show quarters used.'],L,y+56,U,stop,15)
 foot(b)

def problems(b,p):
 t=mast(b,p)
 tasks=[
 ('Inez has not arrived.','Wait on the Pit Station map.','wait'),
 ('The lift still will not move.','Check the repair order.','fit'),
 ('The truck has not paid.','Check the crew, coal and ore.','rescue'),
 ('I sold ore but cannot hire anyone.','Move pit cash to the House.','draw'),
 ('An order used the last quarter.','Check the new shift and bills.','bell'),
 ('The new drill does nothing.','Assign a worker at Stations.','new-rig'),
 ('Ore dropped. Where is my Ichor?','Compare the two counts.','stock'),
 ('I see a flash in the rock.','Inspect the square with INFO.','rock'),
 ('The boiler has stopped.','Check fuel and restart it.','cold'),
 ('The pit ran out of coal while I was away.','Check the bid and the reserve.','bid'),
 ('My loan still shows an old balance.','Compare the report dates.','note-date'),
 ('The patrol ended without a fight.','Count the scheduled checks.','abbey-second-check'),
 ('The Council will not elect me.','Check votes, leases, cash and Seal.','election-list'),
 ('A vote disappeared.','Check for a raid or lost support.','lost-votes'),
 ('The Sleeper woke. How long do I have?','Read the crisis countdown.','tremors'),
 ('I need to save a lesson or visit.','Save first. Then export the file.','portable'),
 ('I cannot find my saved House.','Check the last saved shift.','wrong-deed'),
 ('My keys move the page.','Click the game. Check pause.','buttons'),
 ('I need another rule or button.','Open the right Codex entry.','lookup')]
 h=30.0
 for j,(issue,action,pid) in enumerate(tasks):
  y=t+j*h
  if j%2==0:b.rect(L,y,U,h,mix(PAPER,b.acc,.045))
  b.line(L,y,R,y,FAINT,.5)
  b.text(issue,L+6,y+24.5,'TextB',14.0,TYPE,maxw=274,fit=True)
  b.text(action,L+291,y+24.5,'Text',14.2,b.acc,maxw=226,fit=True)
  b.text(str(b.num(pid)),R-6,y+24,'Demi',12,INK,'r')
  b.link(L,y,U,h-.4,pid)
 b.line(L,t+h*len(tasks),R,t+h*len(tasks),BRASS,.6)
 b.para('If you need a specific screen, use the screen finder on page 586 of the separate Playthrough Atlas PDF. Later entries contain spoilers.',L,t+h*len(tasks)+19,U,'Text',15.05,19.5)
 foot(b)

def lastpage(b,p):
 b.rect(0,0,W,T,DEEP)
 b.border(21,BRASS)
 front.corner4(b,31,31,W-62,T-62,49)
 b.cap('Undertaking   •   House of Hours',M,79,11.5,GOLD,'c',480,2.75)
 b.text('Your next shift',M,143,'Mast',47,CHALK,'c')
 front.panel_art(b,'@express',88,182,W-176)
 start=182+(W-176)*dims('@express')[1]/dims('@express')[0]+31
 for txt in ['The first truck paid $30. By now you know how much went to the Bank, who earned wages and what you can afford to build next.',
   'On a computer, export your campaign before trying a new deed. Try coal first. Compare your cash and fuel at the same shift in both games.',
   '“About those boots,” writes Quill. “They arrived this morning. The owner would like to collect them in person.”']:
  start=b.para(txt,79,start,W-158,'Text',16.8,21.9,CHALK)+17
 if start>622:b.fail('last page',start)
 b.line(80,628,R-36,628,BRASS,.67)
 b.cap('About this edition',80,657,10.1,GOLD,sp=1.1)
 b.para('The pictures in this manual show the game in play. The opening uses deed 51A7 with the tutorial on and the Repair note. Your prices, dates and reports can differ. The cover is an illustration.',80,676,W-160,'Text',14.7,18.4,CHALK)
 b.cap('Clock edition     •     '+ROM[:8],80,769,9.5,FADE,sp=1.5)
 b.link(71,749,W-142,33,'contents')
 b.line(80,787,W-80,787,BRASS,.67)
 b.cap('Contents',80,811,9.45,FADE);b.link(77,791,117,34,'contents')
 b.text('%03d'%b.n,M,813,'Ser',15.5,CHALK,'c')
 b.cap('Help',W-80,811,9.45,FADE,'r');b.link(W-175,791,100,34,'index')
types.update(keytable=keys,marks=glyphs,lessonlist=lessonlist,problems=problems,envoi=lastpage)

def quickpractice(b,p):
 t=mast(b,p)
 b.frame('training/browser/lesson-card-05',L+4,t+2,U-8,3)
 y=t+(U-8)*dims('training/browser/lesson-card-05')[1]/dims('training/browser/lesson-card-05')[0]+27
 bodyfit(b,['1|Open *LESSONS.html*. Choose *Find a named lesson*. Choose the name from the list on the next page. Click *Play lesson*. If the keys move the page, click inside the game.',
  '2|Press *A* on the title screen. Choose *Resume the House*. On a keyboard, use *Z* for both actions. Check the shift and place before you begin.'],L,y,U,y+147,15.7,14.4,method='top')
 t2=y+149
 t3=b.frame('training/browser/lesson-session-controls-05-print',L+4,t2,U-8,3)
 end=tipline(b,p)
 bodyfit(b,['3|To keep changes, use *Save to cartridge* in the game. Click the book button. Choose *Export lesson .sav*. *Reset lesson* and *Close lesson* discard the copy, even after an in-game save.'],L,t3+12,U,end,15.4)
 foot(b)
types['quickpractice']=quickpractice

def finish():
 leaf('buttons','Buttons and keys',
  'To choose a line, highlight it and press A. Some orders spend cash or time immediately. If a step says “highlight and stop”, leave the line selected.',kind='keytable',
  tip=('Enter on the title screen','Use A on the handheld or Z on the keyboard to choose Enter. The Enter key on the keyboard acts as Start.','deed'),**SUPPORT)
 pair('lookup','Look up a rule without leaving play',
  'Look for the small [i] beside a number or name. You can read its definition and return to the same line.',
  ('supplemental/contextual-codex-index','Codex of terms gives short explanations in alphabetical order. Press Down to see the next entries.'),
  ('supplemental/codex-ore-route','Read Codex includes illustrated articles. This page shows how ore travels from the drill to the truck.'),
  ['1|For a single value, highlight the *[i]* line. Press *A*. Press *B* to return. If the line has no mark, try *Codex of terms* in step 2.',
   '2|For a word, press *Start* in the House books. On *Guide*, choose *Codex of terms*. Scroll to the term. Press *A* to read it.',
   '3|For an illustrated lesson, choose *Read Codex* on the title screen or in the Guide. Open a subject. Follow a highlighted title with *A*. Press *B* for the previous page.',
   '4|In the illustrated Codex, press *Select* for the contents. Press *Start* to exit.'],
   ('If Start pauses the mine','Press B to resume. Press B on the open mine to return to the books. Press Start there for the Guide.','buttons'),icon=7,**SUPPORT)
 leaf('icons','Identify the symbols',
  'Held shows your stock. For sale shows the merchant’s stock. Need shows the cost in goods. Choose a symbol for an example. For the mine display, see page {gauges}.',kind='marks',
  tip=('Check your stock','Press Select in the books. Go to Trade. Scroll to Exchange and College. Choose Warehouse. Use Left and Right to switch between Raw and Products.'),**SUPPORT)
 pair('restore','Save or return to a saved shift',
  'The cartridge keeps one House. Saving that House replaces the old save immediately. Restore takes you back to the last save. You lose any changes since then.',
  ('f/saved-journal','Wait for SIGNED AND SEALED. The game has saved your House at the shift shown.'),
  ('training/safe/keep-old-house','Here the old House is on Shift 20. The new House is on Shift 0. Cancel keeps the old save.'),
  ['1|Press *B* to leave the mine. In the books, press *Start*. Choose *Save to cartridge*. For a different House, compare both shifts. To overwrite the old save, highlight *Replace saved House* and press *A*. Wait for *SIGNED AND SEALED*.',
   '2|To continue after a restart, choose *Enter*. Choose *Resume the House*. Check the date and the mine name.',
   '3|To restore during play, press *Start* in the books. Press *Right* for *Options*. Choose *Return to saved shift*. Read the shift on *BREAK THE SEAL*. You will lose unsaved changes. Choose *Restore the House* to continue. Press *B* to cancel.',
   '4|To change sound or tutorial notes, choose *Sound* or *Tutorial* in Options. For browser sound, check the speaker button too.'],
   ('Before you start another deed','Saving the same House updates it straight away. If you started the wrong deed, see page {wrong-deed}. For a browser backup, see page {portable}.','wrong-deed'),**SUPPORT)
 pair('wrong-deed','If you start the wrong deed',
  'If REPLACE SAVED HOUSE? appears, choose Cancel. That keeps the older House on the cartridge. You can now return to it.',
  ('training/safe/in-game-restore-return-option','The dial shows the new House at Shift 0. Saved 2 means you can still recover the House you saved at Shift 2.'),
  ('training/safe/in-game-restore-break-seal','Restore shift 2 identifies the save you can recover. Cancel is selected at first.'),
  ['!If the opening is still running|Do not save. Restart the handheld or reload *Undertaking.html*. Choose *Enter*. Choose *Resume the House*. Check the shift and your steward.',
   '!If you are in the books|Press *Start*. Press *Right* for *Options*. Choose *Return to saved shift*. Read the date on *BREAK THE SEAL*. Restoring loses your unsaved play. Highlight *Restore the House*. Check the date. Press *A (Z)* to accept.',
   '!If you already saved over it|On a cartridge, Resume opens the new save. In *Undertaking.html*, export your current save first. Open the book button. If *Reopen previous save* appears, choose it. Check the date before you save.'],
  ('If you are still on A Return Ticket','Choose Resume the House. The lesson player on a computer has separate copies. You can try a different route there.','practice'),**SUPPORT)
 leaf('practice','Start a practice lesson',
  'Unpack Undertaking-Clock-Edition-'+ROM[:8]+'.zip. Each lesson starts with its own save. Your campaign stays intact.',kind='quickpractice',
  tip=('Your main game','Open Undertaking.html for your campaign. To continue a saved lesson there, export your campaign first. Then follow the import steps on page {portable}.','portable'),**SUPPORT)
 leaf('lessons','Choose a practice lesson',
  'Open LESSONS.html in the offline pack. Find the lesson by name. In this table, each row links to its instructions in the manual.',kind='lessonlist',
  tip=('Other ways to play','PLAY.html contains 16 guided visits. JOURNAL.html contains 100 recorded journeys. Later visits and journeys reveal story decisions and endings.','portable'),**SUPPORT)
 pair('portable','Keep a copy of your game',
  'The green circle marks the book button. To export an older save before you replace it, skip step 1. Start at step 2.',
  ('training/browser/campaign-guide-title-print','In Undertaking.html, Guide & journal lets you export your campaign or import a copy.'),
  ('training/browser/lesson-guide-05-print','A lesson starts with its own save. Export lesson .sav downloads the most recent save in that lesson.'),
  ['1|In the House books, press *Start*. Choose *Save to cartridge*. Wait for *SIGNED AND SEALED*. The file contains your last save. Later unsaved moves will be missing.',
   '2|Use the book button on the player. In *Undertaking.html*, choose *Export .sav*. In *LESSONS.html*, choose *Export lesson .sav*. In a playable visit, choose *Export visit .sav*.',
   '3|Keep the downloaded file. Name it after your shift. If you make a new save, export again to keep that version too.',
   '4|Before importing, export your current campaign. In *Undertaking.html*, choose *Import .sav*. Select the file. Choose *Open copy & restart*. Choose *Enter*. Choose *Resume the House*. Check the shift before you save.'],
   ('When you import','The imported game opens as a copy. Save to cartridge replaces the active browser campaign. Export a backup before importing or moving the player.','practice'),toolbar=True,**SUPPORT)
 leaf('index','If you’re stuck','Choose a row. Use Back in your PDF reader to return. If Back is unavailable, use Contents to find your chapter.',kind='problems',**SUPPORT)
 leaf('last','Your next shift',kind='envoi',**SUPPORT)
