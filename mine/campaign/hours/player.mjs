// Keep the controller, LCD, sound and Binjgb runner from the campaign player.
// The Hours edition supplies its own furniture, guide and transfer policy.
import {BUILD_LABEL} from './build-number.mjs';

const crest=`<svg class="crest" aria-hidden="true" viewBox="0 0 38 38">
      <path fill-rule="evenodd" d="M15 1h8v4h5v3h4v5h3v4h3v5h-3v4h-3v5h-4v3h-5v4h-8v-4h-5v-3H6v-5H3v-4H0v-5h3v-4h3V8h4V5h5zm0 6v2h-4v3H8v4H6v6h2v4h3v3h4v2h8v-2h4v-3h3v-4h2v-6h-2v-4h-3V9h-4V7z"/>
      <path d="M17 10h4v3h-4zm0 15h4v3h-4zM10 17h3v4h-3zm15 0h3v4h-3z"/>
      <path d="M18 14h2v4h4v2h-6z" fill="#a6d5b6"/>
    </svg>`;

const furniture=`
:root { --cream:#f6dfae; --brass:#dcb37b; --mint:#a6d5b6; --iron:#100d12 }
body { background:#171117 }
body::after {
  background:radial-gradient(ellipse at 50% 40%,#271a242e 35%,#1710167d 85%),
    linear-gradient(#1a121c1a 38%,#110e181a 62%,#120e18b0 100%);
}
main {
  background:linear-gradient(113deg,#70513a3d,#271c2440 34%,#1c162240 71%,#70493536),
    linear-gradient(#40302f 0%,#251c27 18%,#2d2129 80%,#442f31 90%,#281f29 100%);
  box-shadow:0 0 0 2px #100a13,0 10px 0 -3px #1d1316,0 11px 0 -2px #100910,
    0 29px 38px #110b19b3,0 0 70px #1a0e22a1,inset 1px 0 #987454,
    inset -1px 0 #745046,inset 0 2px #d8ab73,inset 0 -2px #855b49;
}
h1 { letter-spacing:.08em; color:#f6d89d; white-space:nowrap }
.crest { width:35px; height:35px; fill:#dcb37b; filter:drop-shadow(0 2px #1b1116) }
.wordmark small { display:block; margin-bottom:3px; font:600 9px/1 var(--mono);
  letter-spacing:.17em; color:#dfb990 }
.wordmark span { display:block; font-size:17px; font-variant:small-caps; text-transform:none }
#build-label { display:block; margin-top:4px; font:600 11px/1.1 var(--mono);
  letter-spacing:.035em; color:var(--cream); text-transform:none }
#pad button,#pad i { border-color:#947354 }
#action button { background:radial-gradient(ellipse at 36% 19%,#965a4e,#693443 60%,#3c2333) }
dialog { background:linear-gradient(#3b2930,#231c27); width:min(450px,94vw) }
dialog header { background:#3b2930 }
dialog p { line-height:1.5 }
dialog .usage dd { line-height:1.45 }
.file-actions:has(> #rollback[hidden]) { display:none }
@media (max-width:500px) {
  .crest { width:29px; height:30px }
  .wordmark span { font-size:15px; letter-spacing:.055em }
}
@media (max-width:355px) {
  .crest { width:25px }
  .wordmark span { font-size:14px }
}
`;

const instructions=`  <h3>First deed</h3>
  <p>Press <strong>A</strong> on the title screen. On the first deed, press <strong>B</strong> to toggle Quill’s tutorial, then <strong>A</strong> to sign. If you already have a journal, choose <strong>Resume the House</strong> or <strong>New deed with tutorial</strong>.</p>
  <p>On your first visit to town, wait on the map for Inez. When the lift breaks, compare offers from <strong>Exchange Bank</strong>, the <strong>Cinder Club</strong> and <strong>Saint’s Well</strong>. Use the D-pad to highlight a place and <strong>A</strong> to enter. At <strong>Central Station</strong>, choose the first action to ride back to the pit. Aim at the surface lift, press <strong>A</strong> and choose <strong>Repair</strong>. Confirm the $12 fitting to put the lift back to work.</p>
  <p>Move between links with <strong>Up / Down</strong>. Press Down after the last link to reach the next page. Press <strong>A</strong> on a marked word, then tap <strong>B</strong> to return. In Core, choose <strong>Guide → Tutorials</strong> to read any chapter.</p>`;

const journalHelp=`  <h3>House journal</h3>
  <p id="save-status"></p>
  <div class="file-actions">
    <button id="export" disabled>Export .sav</button>
    <button id="import">Import .sav</button>
    <input id="upload" type="file" hidden accept=".sav">
  </div>
  <div class="file-actions"><button id="rollback" hidden></button></div>
  <p id="transfer" role="status"></p>
  <div class="file-actions" id="confirm" hidden>
    <button id="cancel">Cancel</button>
    <button id="replace">Open copy &amp; restart</button>
  </div>
  <p id="storage"></p>
  <p>This build keeps a separate browser save. To continue a Build 001 game, export its save first. Open a copy here. Keep the original for Build 001.</p>
  <p>Press <strong>Start</strong> to open the Journal. After fitting the first lift drum, choose <strong>Save to cartridge</strong>. Keep an exported <strong>undertaking-hours.sav</strong> with your files.</p>
  <p>Bring an 8 KiB <strong>.sav</strong> from the illustrated Codex, Saint Orra, Balance Trials or House of Hours. Choose <strong>Resume the House</strong> and save in the game to keep the imported copy. <strong>Reopen previous save</strong> opens the journal it replaced.</p>`;

const guide=`  <h3>Find a screen and get back</h3>
  <p>Press <strong>Select</strong> for Core. Its tabs are <strong>Go</strong>, <strong>Staff</strong>, <strong>Work</strong>, <strong>Trade</strong> and <strong>Guide</strong>. Go lists House, Holdings, City, Region, Mine books and the Street directory. Looking at a place on a map costs no time. Review the trip to see how many shifts it will take.</p>
  <p><strong>Work</strong> has paid jobs, patents, railway planning and charters. At a working mine it lists Mine works, Crew and stations, Coal orders, Plans and budget, and Service and patrols. In Saint Orra, visit <strong>Central Station (G7)</strong> for the timetable and rail research or <strong>Saint’s Well (E7)</strong> for Bell, Stag and Moth investigations.</p>
  <p><strong>Left / Right</strong> change tabs. <strong>Up / Down</strong> move the highlight and scroll the list. <strong>A</strong> opens the selected row. In a reading, move to an <strong>[i]</strong> word and press <strong>A</strong> to follow it. Tap <strong>B</strong> to return to the same word. Hold <strong>B</strong> for half a second to close the menus and resume the last mine or map.</p>
  <h3>Work the mine</h3>
  <p>Move the cursor with the D-pad and press <strong>A</strong> for orders on that square. At a machine you can staff the rig, order coal or fit an upgrade when those actions are available. Choose <strong>Inspect</strong> to see the machine’s condition. Choose <strong>Info</strong> for creatures or open ground. A locked fitting opens the patent and shows the two costs. The House pays for the research. The mine pays for installation. Before repair, tap <strong>B</strong> in the mine for House and town. After repair, tap <strong>B</strong> to meet Inez and open the pit books. On later visits, <strong>B</strong> opens Mine books. Choose <strong>Enter live mine</strong> to move the cursor again. Select the working lift and choose <strong>City map</strong> to locate a city door. <strong>A + B</strong> switches the lens in a working mine or on the city and regional maps. <strong>Start</strong> opens the Journal.</p>
  <p>A flash and sparks show which machine a creature hit. A <strong>cross</strong> means the machine needs repair. <strong>Two bars</strong> mean it has stopped. Use <strong>Inspect</strong> to check its crew, power or ore.</p>
  <p>In the mine, the dial fills one quarter every 16 ticks. A bell rings at 64 ticks. The crew gets paid every 96 ticks. In the books the dial shows the quarters you have spent on orders.</p>
  <p>In close view, the bar at the right shows the mine till. Its mark is the cost of unpaid bills plus $4 for each hand on the next field payday. Red means the mine is short. Orange means it has $0 to $5 to spare. Yellow means it has at least $6 to spare. To risk a shortage, select <strong>Spend anyway</strong> and press <strong>A</strong>. Press <strong>B</strong> to cancel.</p>
  <p>To move money to the House, open <strong>Work → Mine works</strong>. With one hand, $52 and no unpaid bills, <strong>Send spare cash</strong> moves $42 and leaves $10. <strong>Send all</strong> leaves $0. If you cannot cover the next payroll, the crew can stop work. Read the shortfall before you agree.</p>
  <h3>Commission a steward</h3>
  <p>Open <strong>Work → Plans and budget</strong>. Appoint an officer if the mine has no steward. Use <strong>One project</strong> for a single project or press Right for <strong>Standing</strong> to allow repairs and new tunnels under one spending limit. Select Thrift, Yield, Safer mining or Fuel. <strong>Safer mining</strong> favours shallow, well-lit routes. Your steward may choose to dig a gallery. Check the job, location and price before you sign.</p>
  <p>The steward can do one job per shift using an idle hand or a hand from a spent rig. If the review asks for a hand, use <strong>Hire or free a hand</strong> and leave the hand available. The House pays for jobs and keeps $12. Hiring, wages and coal are separate. Use <strong>Set a standing coal bid</strong> to authorize purchases. The steward cannot take loans for you.</p>
  <p>Use <strong>Read work order</strong> to see completed jobs, total spending and any reason for waiting. From a different holding, open <strong>Holdings</strong>, select the mine, then open the <strong>Steward</strong> tab. <strong>Withdraw work order</strong> stops future work. Wages and coal bids continue until you change them separately. Advance shifts to see a signed order progress.</p>
  <h3>Protect your holding</h3>
  <p>At the mine, open <strong>Service &amp; patrols</strong>. Press <strong>Right</strong> for <strong>Protection</strong>. Choose <strong>Hire patrol $12</strong>. The House pays for two risk checks. Even a quiet check uses one. To hire from another location, first travel to the holding. Opening its map leaves you where you are.</p>
  <p>For a permanent improvement, open <strong>Permanent works and gear</strong>. Choose one work per pair. You can build either the Wage court to reduce Politics risk or the Pay chest vault to reduce Crime risk. The review shows how each choice changes the odds.</p>
  <h3>Lend to a family</h3>
  <p>In Saint Orra, open <strong>Trade → Letters of credit → Lend or settle</strong>. Press <strong>Right</strong> for <strong>Advances</strong>. Choose a family to review its offer. You lend $26 from House cash. The family repays you automatically after four shifts.</p>
  <p>Check the <strong>Shift report</strong>. If Eberl repays $37, you get your $26 back and earn $11. The change in House cash includes the whole $37, other income and expenses. A repeat loan can lose money. Check how much the family will repay before signing.</p>
  <h3>Read the illustrated Codex</h3>
  <p>Choose <strong>Read Codex</strong> on the title screen, or <strong>Illustrated Codex</strong> in the Journal. In the title book, <strong>Select</strong> opens Contents and <strong>Start</strong> exits. In a campaign, <strong>Select</strong> opens Core and <strong>Start</strong> opens the Journal.</p>`;

export function hoursPlayer(template){
  const changes=[
    ['<title>Undertaking · Saint Orra</title>',`<title>Undertaking · House of Hours · ${BUILD_LABEL}</title>`],
    ['content="#171020"','content="#171117"'],
    [/<h1>.*?<\/h1>/s,`<h1>${crest}<span class="wordmark"><small>Undertaking</small><span>House of Hours</span><b id="build-label">${BUILD_LABEL}</b></span></h1>`],
    ['</style>',`${furniture}</style>`],
    ['aria-label="Undertaking. Use arrows','aria-label="Undertaking, House of Hours. Use arrows'],
    ['id="dialog-title">Field guide','id="dialog-title">Guide &amp; journal'],
    [/Quick start, save files and controls/g, 'Guide &amp; journal'],
    [/  <h3>First lease<\/h3>.*?(?=  <h3>Keyboard)/s,`${journalHelp}\n${instructions}\n${guide}\n`],
    ['<dt>Shift</dt><dd>Select</dd>','<dt>Shift</dt><dd>Select / Core</dd>'],
    ['<dt>Enter</dt><dd>Start</dd>','<dt>Enter</dt><dd>Start / Journal</dd>'],
    ["storageKey='undertaking.journal.'+version","storageKey='undertaking.stewards.journal.'+version"],
    ['(h[2]!==version&&h[2]!==4)','(h[2]<4||h[2]>version)'],
    ['(h[2]===4?0:version)','(h[2]===4?0:h[2])'],
    ['{sequence:h[3],turn:', '{version:h[2],sequence:h[3],turn:'],
    ['if(!next||archive&&','if(!next||next.version!==version||archive&&'],
    ["link.download='undertaking.sav'",`const openedVersion=journal(archive).version;
  link.download=openedVersion===version?'undertaking-hours.sav':'undertaking-copy-v'+openedVersion+'.sav'`],
    ["'Open shift '+journal(bytes).turn+'? Restarting loses unsaved play. The browser save only changes when you save in the game.'",
     "'Open a copy of shift '+journal(bytes).turn+'? Restarting loses unsaved play. Save in the game when you are ready to keep this copy.'"],
    ['Choose an 8 KiB Undertaking save from version 4 or 5.',
     'Choose a signed 8 KiB Undertaking journal from versions 4 through 7.'],
    ["  }catch{\n    $('transfer').textContent='Could not read this file.",
     "  }catch{\n    if(!dialog.open || file!==$('upload').files[0])return;\n    $('transfer').textContent='Could not read this file."],
  ];
  for(const [from,to] of changes){
    const found=typeof from==='string'?template.includes(from):from.test(template);
    if(!found)throw Error('Missing campaign player text for Hours: '+from);
    template=template.replace(from,()=>to);
  }
  return template;
}
