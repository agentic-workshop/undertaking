// ONO-089. Public rules and a worked statement. No live ledger is read here.
export default [
  // The House
  {key:'house_cash', title:'House cash', aliases:['Draw surplus','Send to pit','Balance sheet'],
   icon:'HOUSE', source:'campaign/estates.c', pages:[
     {art:'DESK', lines:[
       'Select from a statement goes',
       'to the House desk. House cash',
       'pays for leases and hires.',
       'Each pit pays its own crew.',
       '',
       'In Mine works, Draw surplus',
       'sends all above $24 to the',
       'House. Clear arrears first.'], see:['till','dividends']},
     {art:'DOCK', lines:[
       'Send to pit puts $24 of',
       'House cash in the local till.',
       'East gallery costs the House',
       '$23 at Mine works.',
       '',
       'Short? Open Run the works.',
       'One shift pays $9 on the quay',
       'or $6 with a gang elsewhere.'], see:['recovery','city_credit']}
   ]},
  {key:'dividends', title:'Pit dividends', aliases:['No dividend','Pit surplus','Cargo in transit'],
   icon:'MONEY', source:'campaign/shifts.c', pages:[
     {art:'PIT', lines:[
       'A pit posts its spare cash.',
       'Open Holdings. Pick the pit.',
       'Compare Report with Now.',
       '',
       'In command, trucks pay into',
       'the pit till. A gang working',
       'a shift posts the surplus',
       'over $28 after a sale.'], see:['statements','house_cash']},
     {art:'RAIL', lines:[
       'A gang pays $4 per load for',
       'wages and coal. Allow for',
       'the opening agreement and',
       'the $28 reserve before profit.',
       '',
       'No sale? Check for arrears,',
       'a fault or a dry seam. A full',
       'cart waits for your command.'], see:['depot','recovery']},
     {art:'DOCK', lines:[
       'A gang sends one sample,',
       'two for a sale of four or',
       'more units. A tithe takes all.',
       '',
       'Samples and money ride with',
       'the statement. Use them on',
       'arrival. Goods over 99 sell',
       'for $2 each on delivery.'], see:['statements','tithe']}
   ]},
  {key:'statements', title:'Dated statements', aliases:['Dispatches','Next mail','Old report'],
   icon:'JOURNAL', source:'campaign/letters.c', pages:[
     {art:'PAPER', lines:[
       'Report dates the last word',
       'to reach your desk. Now is',
       'the House shift. Next mail',
       'counts shifts to delivery.',
       '',
       'A pit marked Open may have',
       'stopped since the seal went',
       'on. Visit for a fresh count.'], see:['relay','travel_time']},
     {art:'NONE', lines:[
       'Example     Orphan Hill',
       '',
       'Report 32       Now 34',
       'Ore under drills       68',
       'Next mail in 2 shifts.',
       '',
       'At 35 the report still says 32.',
       'At 36 the mail arrives.',
       '',
       'Report 33       Now 36',
       'Ore under drills       62',
       'Sold 6 for $30. Costs $4.',
       'The House gets $26 and 2 Salt.'], see:['dividends','relay']},
     {art:'DESK', lines:[
       'Press Right on a statement.',
       'On file names the steward',
       'at the last report. Order',
       'shows a change since then.',
       '',
       'Open Dispatches for news.',
       'Reading the Codex leaves your',
       'unread letters alone.'], see:['posting','escalation']}
   ]},
  {key:'steward', title:'Inez Shaw', aliases:['Steward','Hire an officer','Officers & regent'],
   icon:'WORKER', source:'campaign/directory.c', pages:[
     {art:'RIDER', lines:[
       'Retain Inez for $8. Choose',
       'a post. Her Mine rank of 3',
       'gives her 4 at a pit.'], see:['posting','authority']},
     {art:'DESK', lines:[
       'Open Officers & regent.',
       'Turn the page for three more',
       'names. Pick an officer and',
       'pay the fee from House cash.',
       '',
       'At liberty means hired and',
       'free to post. An empty chair',
       'can sign no repair bill.'], see:['posting','house_cash']}
   ]},
  {key:'authority', title:'Authority', aliases:['Rank','Matching trade','Saves'],
   icon:'WORKER', source:'campaign/shifts.c', pages:[
     {art:'PAPER', lines:[
       'The rank a steward can use.',
       'Match the trade for +1 rank.',
       'Mine covers the three pits.',
       'Rail covers Depot and Relay.',
       'Ward covers city workshops',
       'and the Regent seat.',
       'Saves counts reported rescues.',
       'Four earn a lasting +1 rank.'], see:['steward','journal']},
     {art:'PIT', lines:[
       'Authority must reach severity',
       'after defences. The bill is',
       '$3 plus $2 per grade. Pits pay',
       'locally and must keep $6.',
       'The House pays elsewhere.',
       '',
       'At severity 4 Inez can pay',
       '$11 from $17 and leave $6.'], see:['escalation','house_cash']}
   ]},
  {key:'posting', title:'Posting an officer', aliases:['Recall','Transfer','Vacant post','Appointment'],
   icon:'TITLES', source:'campaign/estates.c', pages:[
     {art:'DESK', lines:[
       'Open a hired officer and',
       'Choose a post. Check their',
       'authority there and confirm.',
       'One officer, one chair.',
       '',
       'A transfer leaves the old',
       'post empty. Recall from duty',
       'keeps the officer on staff.'], see:['authority','regent']},
     {art:'MILL', lines:[
       'A pit gang works without a',
       'steward. If trouble comes,',
       'nobody can sign for repairs.',
       '',
       'At a workshop an empty chair',
       'also halts standing orders.',
       'Post a replacement before',
       'the next shift.'], see:['standing_order','escalation']}
   ]},
  {key:'escalation', title:'Escalation', aliases:['Severity','Patrols','Officer in danger'],
   icon:'WARNING', source:'campaign/shifts.c', pages:[
     {art:'PIT', lines:[
       'A fault your steward cannot',
       'settle comes to your desk.',
       'Sending a new officer alone',
       'will not clear an old fault.',
       '',
       'Visit Service & patrols.',
       'House pays for the repairs.',
       'A dry seam needs fresh ore.'], see:['authority','recovery']},
     {art:'PAPER', lines:[
       'At severity 5 or more, an',
       'officer still on duty can die',
       'five shifts after the fault.',
       'Count from the incident. The',
       'warning spends time in post.',
       '',
       'Recall fast if you cannot go.',
       'News can overtake an order.'], see:['posting','statements']},
     {art:'RAIL', lines:[
       'A patrol rides before the',
       'steward gets a bill. It cuts',
       'risk by three.',
       '',
       'At Service & patrols, buy two',
       'for $12. Each meets one new',
       'incident. Check how many',
       'remain before you leave.'], see:['relay','authority']}
   ]},
  {key:'regent', title:'City Regent', aliases:['Absent Regent','Protect votes'],
   icon:'CITY', source:'campaign/council.c', pages:[
     {art:'CROWN', lines:[
       'Your presence in Saint Orra',
       'adds 3 to ward defence when',
       'rivals attack support. Away,',
       'a Regent adds authority.',
       '',
       'Open Officers & regent.',
       'A Ward officer gets +1 here.',
       'Check who loses a steward.'], see:['posting','support']}
   ]},
  {key:'journal', title:'Journal', aliases:['Save to cartridge','Temporary bookmark','Resume the House','Failed save'],
   icon:'JOURNAL', source:'campaign/desk.c', pages:[
     {art:'PAPER', lines:[
       'After the first repair, open',
       'the House. Start brings up',
       'the Journal. Pick Save to',
       'cartridge. Wait for the seal.',
       '',
       'SIGNED AND SEALED',
       'Next time choose Enter, then',
       'Resume the House.'], see:['return_house','controls']},
     {art:'PAPER', lines:[
       'TEMPORARY BOOKMARK',
       'Power off and it is lost.',
       'Use Return to saved shift',
       'while the game is running.',
       '',
       'Could not verify save?',
       'The new entry failed. Your',
       'last signed copy survives.'], see:['return_house','controls']},
     {art:'DESK', lines:[
       'Right in the Journal opens',
       'Options. Return to saved',
       'shift gives up unsaved play',
       'once you confirm.',
       '',
       'A new deed leaves the old',
       'journal intact until you save',
       'the new House.'], see:['regional_map','first_shift']}
   ]},

  // Travel
  {key:'town_street', title:'Opening street', aliases:['Pit Station','First town map','Rider'],
   icon:'TRAVEL', source:'house/story.c', pages:[
     {art:'DISTRICT', lines:[
       'On your first ride to town,',
       'B finds Pit Station. Up goes',
       'to Exchange Bank. Across the',
       'street lie the Club and Well.',
       '',
       'A enters. The street can face',
       'either way. Read the name',
       'under the drawing.'], see:['first_note','city_map']},
     {art:'PIT', lines:[
       'At first the pit runs as you',
       'watch it or walk the street.',
       'At mine tick 32, about eight',
       'seconds in, the drum breaks.',
       '',
       'Only the rider moves now.',
       'Select on the street opens',
       'the ledger and pauses time.'], see:['drum','command']}
   ]},
  {key:'regional_map', title:'Regional map', aliases:['Seed','Deed','Map legend'],
   icon:'REGION', source:'campaign/reach.c', pages:[
     {art:'ATLAS', lines:[
       'The Reach is 17 hexes wide',
       'and 13 rows from the ice to',
       'the salt marsh. Move with',
       'the D-pad. Read the label.',
       '',
       'A+B shows the whole chart.',
       'Press again for a close look.',
       'A opens a stop or a ticket.'], see:['rail_petition','travel_time']},
     {art:'ATLAS', lines:[
       'Three pits, Depot, Relay,',
       'Orra, Chapel and mountain',
       'lie at the heart of the map.',
       'The other 27 central hexes',
       'hold leads in nine cases.',
       '',
       'Twelve outer stations await',
       'a railway and a charter.'], see:['survey','outlying']},
     {art:'PAPER', lines:[
       'On the deed, Left and Right',
       'pick a digit. Up and Down',
       'change it. Start rolls again.',
       'Select calls up 51A7.',
       '',
       'A signs. The seed sets pit',
       'names, addresses and prices.',
       'Find it again in the Journal.'], see:['journal','first_shift']}
   ]},
  {key:'survey', title:'Survey leads', aliases:['Wild country','Private deal','File a case'],
   icon:'REGION', source:'campaign/country.c', pages:[
     {art:'SHORE', lines:[
       'Nine cases, three stops each.',
       'Try a central lead. Read',
       'both offers before you act.',
       'Each costs a shift. You get',
       'one choice at each stop.',
       '',
       'Pick Follow on the receipt',
       'to price a ride to a lead.'], see:['travel_time','regional_map']},
     {art:'PAPER', lines:[
       'File for cash, up to two',
       'samples and a College note',
       'if you have room. A hired',
       'specialist raises your fee.',
       '',
       'File all three in one case',
       'for 1 leverage. One private',
       'deal costs you that bonus.'], see:['college','leverage']}
   ]},
  {key:'travel_time', title:'Travel time', aliases:['Night mail','Set out','Shifts'],
   icon:'TRAVEL', source:'campaign/estates.c', pages:[
     {art:'EXPRESS', plate:'TRAIN', lines:[
       'A on a distant hex shows the',
       'arrival shift. B cancels.',
       'Choose Set out to depart.'], see:['depot','relay']},
     {art:'EXPRESS', lines:[
       'The fare is time. Allow one',
       'shift per two hexes. Round up.',
       'Three hexes take two shifts',
       'by road. Your holdings',
       'keep working while you ride.',
       '',
       'At your stop, collect the',
       'mail and a fresh statement.'], see:['rail_trips','statements']},
     {art:'DESK', lines:[
       'After the drum repair, 64',
       'ticks in command pass one',
       'House shift. Pit menus pause.',
       '',
       'House maps and books pause.',
       'Reading this costs no time.',
       'Orders like paid work and',
       'College study pass shifts.'], see:['command','town_street']}
   ]},
  {key:'depot', title:'Iron Depot', aliases:['Freight charges','Shorter rides'],
   icon:'FREIGHT', source:'campaign/shifts.c', pages:[
     {art:'DOCK', lines:[
       'Lease Iron Depot. Keep it',
       'open to save one shift on',
       'roads over two hexes.',
       '',
       'Each gang also pays $2 per',
       'load instead of $4. A truck',
       'under your command pays the',
       'usual rates.'], see:['travel_time','dividends']}
   ]},
  {key:'relay', title:'Dove Relay', aliases:['Late post','Mail delay','Telegraph'],
   icon:'RAIL', source:'campaign/survey.c', pages:[
     {art:'RAIL', lines:[
       'By road allow a shift plus',
       'one per two hexes, rounded',
       'up. At four hexes a letter',
       'takes three shifts by road.',
       '',
       'Lease Dove Relay. While open,',
       'it cuts one shift. At grade 2',
       'all new post takes one shift.'], see:['statements','depot']},
     {art:'EXPRESS', lines:[
       'A letter on the road keeps',
       'its delivery date unless you',
       'visit. Watch Next mail.',
       '',
       'The open Relay also gives',
       'your other holdings one more',
       'point of defence against',
       'incidents.'], see:['authority','escalation']}
   ]},
  {key:'city_map', title:'Saint Orra map', aliases:['City map','Town map','Street plan'],
   icon:'CITY', source:'campaign/streets.c', pages:[
     {art:'DISTRICT', lines:[
       'After the repair, B opens',
       'the House. Visit Saint Orra',
       'takes you to the Exchange.',
       'On every plan it is at F7.',
       '',
       'Use the D-pad to walk. A',
       'opens a door or inspects a',
       'block. Walking costs no time.'], see:['exchange','regional_map']},
     {art:'MILL', lines:[
       'The Street directory in the',
       'Exchange will mark any door.',
       'Find your workshop there.',
       'Neighbourhood points to the',
       'next block you can take.',
       '',
       'A+B shows all 143 squares.',
       'A+B again shows the street.'], see:['wards','blocks']},
     {art:'DISTRICT', lines:[
       'A bright line surrounds your',
       'blocks. A stalled ward keeps',
       'its ground but loses rents.',
       'Restore service or win back',
       'the missing support.',
       '',
       'A gold star at an office is',
       'a privilege worth keeping.'], see:['privileges','support']}
   ]}
];
