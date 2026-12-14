// Use the campaign player's controls and emulator verbatim. Apply trial
// copy and journal policy at pack time so standard players are reproducible.
export function trialPlayer(template){
  const substitutions=[
    ['<title>Undertaking · Saint Orra</title>','<title>Undertaking · Balance Trials</title>'],
    ['</svg>Saint Orra</h1>','</svg>Balance Trials</h1>'],
    ['aria-label="Undertaking. Use arrows','aria-label="Undertaking Balance Trials. Use arrows'],
    [/<h3>First lease<\/h3>\n  <p>Press .+<\/p>/,
     `<h3>Trial terms</h3>
  <p>Press <strong>Z</strong> or tap <strong>A</strong> to begin. On a fresh deed, <strong>X</strong> toggles Quill’s tutorial. With a saved House, choose <strong>New deed with tutorial</strong> to play the lesson. Press <strong>Z</strong> to open the terms.</p>
  <p>All five rules start on. Use <strong>Up / Down</strong> to move and <strong>Z</strong> to toggle a rule, clear all rules or sign the deed. Highlight a rule and press <strong>Right</strong> for its details. After signing, press <strong>Start</strong>, turn <strong>Right</strong> and choose <strong>Review trial terms</strong>.</p>`],
    ['<h3>Cartridge journal</h3>','<h3>Trial journal</h3>'],
    [/<p>Moving from the illustrated Codex edition\?.+<\/p>/,
     `<p>This player has its own browser journal and previous save. To bring a deed from the published player, export its 8 KiB <strong>.sav</strong> there and import the file here. On <strong>Resume</strong>, review and sign the trial terms. Save in the House to keep the trial copy. The published player keeps its own save.</p>
  <p>Export an <strong>undertaking-trial.sav</strong> to carry a trial deed to another player of this edition. It resumes with the terms you signed.</p>`],
    ["storageKey='undertaking.journal.'+version","storageKey='undertaking.trials.journal.'+version"],
    ['(h[2]!==version&&h[2]!==4)','(h[2]!==version&&h[2]!==5&&h[2]!==4)'],
    ['(h[2]===4?0:version)','(h[2]===4?0:h[2])'],
    ['{sequence:h[3],turn:', '{version:h[2],sequence:h[3],turn:'],
    ['if(!next||archive&&','if(!next||next.version!==version||archive&&'],
    ["link.download='undertaking.sav'","link.download='undertaking-trial.sav'"],
    ['Choose an 8 KiB Undertaking save from version 4 or 5.',
     'Choose an 8 KiB Undertaking save from version 4, 5 or 6.'],
  ];
  for(const [from,to] of substitutions){
    const found=typeof from==='string'?template.includes(from):from.test(template);
    if(!found)throw Error('Missing campaign player text for trial: '+from);
    template=template.replace(from,to);
  }
  return template;
}
