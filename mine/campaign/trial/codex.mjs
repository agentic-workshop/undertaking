// A trial reader has to describe both positions of each switch. Keep the
// same catalogue, illustrations, article links and private reveal gates.
export const inputs=[
  'campaign/trial.h','campaign/trial/codex.mjs','campaign/trial/market.inc',
  'campaign/trial/seams.inc','campaign/trial/steward.inc','campaign/trial/terms.inc'
];

export function trialArticles(source,header) {
  const book=structuredClone(source);
  const pages=key=>book.find(entry=>entry.key===key).pages;
  const price=header.match(/^#define TRIAL_CHAPEL_CAP (\d+)$/m)[1];
  const rent=header.match(/^#define TRIAL_UPKEEP_CAP (\d+)$/m)[1];
  pages('exchange')[0].lines=[
    'For sale is theirs. Held is',
    'yours. Sold means none left.',
    'Bids start $2 below the ask,',
    'or $3 below at 6 Heat.',
    '',
    'With Exchange bids on, full',
    'shelves bring lower bids.',
    'Trading takes no time.'
  ];
  pages('exchange')[2].lines=[
    'Check the whole lot price.',
    'Under the trial terms, bids',
    'fall in bands of 4 raw or',
    '16 finished goods above',
    'normal supply. Splitting a',
    'sale brings no extra cash.',
    'Stock returns by shift.',
    'Postal excess still pays $2.'
  ];
  pages('chapel')[1].known=[
    'Known   Extra time',
    '',
    'At T28 or below, buy 5 shifts',
    'for 1 Tonic. With Chapel dues',
    'on, later paid visits cost',
    'up to '+price+' Tonic per offering.',
    '',
    'Your oath stays as it was.'
  ];
  pages('blocks')[1].lines=[
    'One shift buys a block.',
    'Rent pays $1 per pair or',
    'part, up to $2 per support.',
    'Blocks 2 and 5 add support.',
    '',
    'Idle holdings can cost $'+rent,
    'after block 3. A standing',
    'batch waives the fee.'
  ];
  pages('command')[1].lines=[
    'A shift sends a crew. Carts',
    'wait for your return.',
    'Limit 3 plus pit grade. Add',
    '2 for a second live drill.',
    '',
    'On Long seams after the',
    'first sale, take 2 per rig',
    'or 3 per heavy.'
  ];
  pages('recovery')[2].lines=[
    'Dug east at depth 9 or 10?',
    'Follow that cut to X12.',
    'With no pit debt, $23 buys',
    'East gallery in Mine works.',
    '',
    'Or sign an East permit to',
    'let your steward build at',
    'depth 8 for the same fee.'
  ];
  pages('journal')[2].lines=[
    'Right opens Options. Read',
    'your signed terms here.',
    'Return to saved shift gives',
    'up unsaved play.',
    '',
    'A new deed or an import',
    'keeps the old save until',
    'you sign another.'
  ];
  return book;
}
