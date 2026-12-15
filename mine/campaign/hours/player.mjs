// Keep the controller, LCD, sound and Binjgb runner from the campaign player.
// The Hours edition supplies its own furniture, guide and transfer policy.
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
  <p>Quill can guide you from the broken lift to the Exchange Bank in Saint Orra and back with a repair. Start opens the field guide in the House books.</p>`;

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
  <p>In the House books, press <strong>Start</strong> and choose <strong>Save to cartridge</strong>. Keep an exported <strong>undertaking-hours.sav</strong> with your files.</p>
  <p>Bring an 8 KiB <strong>.sav</strong> from the illustrated Codex, Saint Orra, Balance Trials or House of Hours. Choose <strong>Resume the House</strong> and save in the game to keep the imported copy. <strong>Reopen previous save</strong> opens the journal it replaced.</p>`;

const guide=`  <h3>House books and field work</h3>
  <p><strong>Left / Right</strong> change the subject of a book. <strong>Up / Down</strong> choose a line and keep reading. <strong>A</strong> opens the selected line. Choose <strong>[i]</strong> to read the Codex of terms, then press <strong>B</strong> to return to that exact row.</p>
  <p>In the House and on the maps, <strong>Select</strong> opens the Cabinet. Its books hold your staff, holdings, patents and cases. In the mine, <strong>Select</strong> opens the Mine Office. Use it to check work crews and fuel. Press <strong>B</strong> on open ground to go to the House books.</p>
  <p>Press <strong>A + B</strong> together to change the mine lens or fold a map. On the map, use the D-pad to move and <strong>A</strong> to inspect a place. Review prices and terms before signing an order.</p>
  <h3>Read Codex</h3>
  <p>Choose <strong>Read Codex</strong> on the title screen or in the Journal to open the illustrated book. Use <strong>Up / Down</strong> to choose a row and continue to the next page. <strong>A</strong> follows a link and <strong>B</strong> retraces your steps. In this book, <strong>Select</strong> opens Contents and <strong>Start</strong> exits.</p>`;

export function hoursPlayer(template){
  const changes=[
    ['<title>Undertaking · Saint Orra</title>','<title>Undertaking · House of Hours</title>'],
    ['content="#171020"','content="#171117"'],
    [/<h1>.*?<\/h1>/s,`<h1>${crest}<span class="wordmark"><small>Undertaking</small><span>House of Hours</span></span></h1>`],
    ['</style>',`${furniture}</style>`],
    ['aria-label="Undertaking. Use arrows','aria-label="Undertaking, House of Hours. Use arrows'],
    ['id="dialog-title">Field guide','id="dialog-title">Guide &amp; journal'],
    [/  <h3>First lease<\/h3>.*?(?=  <h3>Keyboard)/s,`${journalHelp}\n${instructions}\n${guide}\n`],
    ['<dt>Shift</dt><dd>Select</dd>','<dt>Shift</dt><dd>Select / Cabinet or Mine Office</dd>'],
    ['<dt>Enter</dt><dd>Start</dd>','<dt>Enter</dt><dd>Start / Field guide or pause in the mine</dd>'],
    ["storageKey='undertaking.journal.'+version","storageKey='undertaking.hours.journal.'+version"],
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
