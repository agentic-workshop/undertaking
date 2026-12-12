// ONO-091. Every deed gets the same names, page spans, plates and exits.
// Only the public awakening allows a different body on the marked leaves.
const article = (key, title, aliases, icon, source, ...pages) =>
  ({key, title, aliases, icon, source, pages});
const leaf = (art, lines, ...see) => ({art, lines, see});
const after = (art, lines, known, ...see) => ({art, lines, known, requires: 'crisis', see});
const summit = 'campaign/conclusion.c';
const terms = 'campaign/sleeper.c';

export default [
  article('underground', 'Minerals and goods', ['Underground', 'Ore or goods', 'Forbidden goods'],
    'FOXFIRE', 'src/world_ore.c',
    leaf('CAVE', [
      'From the survey notebook',
      '',
      'Ironstone     Grade 1   $5',
      'Copper ore    Grade 2   $8',
      'Violet ore    Grade 3   $12',
      '',
      'Prices are per ore. Above',
      'grade 1 use a Heavy drill.'
    ], 'ore_grades', 'drill'),
    leaf('PIT', [
      'The crew call a glinting',
      'vein forbidden. My ledger',
      'calls it Foxfire.',
      '',
      'Grade 3. Eight extra ore,',
      'two more ticks per cut.',
      'Cleavable copper is grade 2.',
      'One cut can bring up four.'
    ], 'ore_grades', 'ore_route'),
    leaf('DOCK', [
      'At the Saint Orra sheds',
      'a porter offers "pit blood".',
      'On the Exchange list it',
      'goes by the name of Ichor.',
      '',
      'A pit sells ore by grade.',
      'Samples follow by post.',
      'Check the Warehouse.'
    ], 'ichor', 'dividends'),
    {...leaf('CAVE', [
      'Watch for movement in the',
      'lamplight. These creatures',
      'can damage pit machinery.'
    ], 'creatures', 'repairs'), plate: 'THREATS'}),

  article('tremors', 'Tremors', ['Shaking ground', 'Tremor count'],
    'MOUNTAIN', terms,
    leaf('DESK', [
      'Tea ripples in the cup long',
      'after the train has gone.',
      '',
      'At the House desk choose',
      'Balance sheet. Press Right',
      'twice for Industry. Read',
      'Tremors there until the',
      'awakening.'
    ], 'awakening', 'house_cash'),
    leaf('MILL', [
      'Tremors build over time.',
      'Leases and fresh batches',
      'can stir the ground.',
      '',
      'A Cold still quiets Tonic',
      'production. A Governor',
      'does the same for Coils.'
    ], 'refinery', 'factory')),

  article('chapel', 'Ash Chapel', ['Chapel', 'Offering'],
    'REGION', summit,
    leaf('CHAPEL', [
      'Beyond the last glazed',
      'platform, stone steps lead',
      'to Ash Chapel. Find it on',
      'the Regional map.',
      '',
      'Bring Tonic from Physic Row.',
      'Read the terms before you',
      'promise anyone a crown.'
    ], 'tonic', 'pacts'),
    after('CHAPEL', [
      'The chapel keeps two books.',
      'One holds the names of',
      'those who swear an oath.',
      '',
      'The second opens when the',
      'mountain wakes.'
    ], [
      'Known   Extra time',
      '',
      'At T28 or below the chapel',
      'takes 1 Tonic for 5 shifts.',
      'This spends the phial.',
      'It leaves your oath alone.',
      '',
      'Allow time for the ride.'
    ], 'clock', 'travel_time')),

  article('pacts', 'Pacts', ['Oath', 'The Dispossessed'],
    'JOURNAL', terms,
    leaf('CHAPEL', [
      'Two claimants wait at Ash',
      'Chapel. Offer 1 Tonic and',
      'choose one to hear the terms.',
      'B declines before you sign.',
      '',
      'A pact gains an ally and',
      '1 leverage up to the limit.',
      'Tremors can rise by 15.'
    ], 'chapel', 'leverage'),
    leaf('CROWN', [
      'Read the small print.',
      '',
      'You promise to crown your',
      'ally. That path on Mount',
      'Orra requires a pact.',
      '',
      'The other two paths remain',
      'open. Both break the oath.'
    ], 'ascent', 'tremors')),

  article('awakening', 'Awakening', ['The Sleeper', 'Awake'],
    'MOUNTAIN', terms,
    leaf('PEAK', [
      'Prosperity stirs something',
      'beneath Saint Orra.',
      '',
      'A growing estate with ward',
      'votes and high Tremors can',
      'wake it. Election as Lord',
      'Provost wakes it if it',
      'still sleeps.'
    ], 'tremors', 'election'),
    after('PAPER', [
      'Sealed until the awakening.',
      '',
      'Read the notice when it',
      'comes. The city will name',
      'what sleeps below.'
    ], [
      'Known   The notice',
      '',
      'The first notice names the',
      'power and shows shifts left.',
      'Missed the name? Reopen',
      'Balance sheet and turn to',
      'Industry. It stands where',
      'Tremors used to be.'
    ], 'clock', 'ascent')),

  article('clock', 'The clock', ['Shifts left', 'Time running out', 'T counter'],
    'TRAVEL', terms,
    after('EXPRESS', [
      'The station clock counts',
      'shifts. Journeys, work and',
      'study all take time.',
      '',
      'When the mountain wakes,',
      'watch for a T beside House',
      'cash. It marks time left.'
    ], [
      'Known   T means shifts left.',
      '',
      'The alarm starts at T28.',
      'Each shift takes one away.',
      'At zero your time runs out.',
      '',
      'Read the arrival shift',
      'before you board the train.'
    ], 'travel_time', 'chapel')),

  article('ascent', 'Mount Orra', ['Ascent', 'Summit', 'The three paths'],
    'MOUNTAIN', summit,
    leaf('PEAK', [
      'The survey ends at a lock',
      'on Mount Orra. Only a Lord',
      'Provost may pass.',
      '',
      'If you arrive too early,',
      'return to Saint Orra. Visit',
      'the Council to check your',
      'claim to office.'
    ], 'election', 'regional_map'),
    after('PEAK', [
      'Spoiler warning',
      '',
      'The next account stays',
      'sealed until the awakening.',
      'Keep a place in the',
      'Warehouse for provisions.'
    ], [
      'Spoilers   The three paths',
      '',
      'Seal the mountain, crown',
      'a rival or open the gate.',
      'Only the crown needs an oath.',
      '',
      'Read the three paths at',
      'the summit before entering.'
    ], 'pacts', 'resolve')),

  article('resolve', 'Resolve', ['Trials', 'Defy', 'Withdraw from a trial'],
    'CREW', terms,
    after('CROWN', [
      'The city sends more than',
      'provisions up the mountain.',
      '',
      'Votes lend resolve. A living',
      'Regent lends more. Review',
      'your appointments before',
      'you leave Saint Orra.'
    ], [
      'Known   Resolve',
      '',
      'Three trials draw on your',
      'resolve. Read the loss at',
      'the right of each answer.',
      'Held shows what you have.',
      '',
      'Warning   At zero you fall.'
    ], 'vote', 'regent'),
    after('PAPER', [
      'Spoiler warning',
      '',
      'The terms of a trial stay',
      'sealed until the awakening.',
      'You can still learn how a',
      'House earns leverage.'
    ], [
      'Spoilers   Trial terms',
      '',
      'Give 1 spends the named good.',
      'A favour costs 1 leverage.',
      'Defy costs more resolve.',
      '',
      'Withdraw ends the attempt',
      'and takes one shift.'
    ], 'leverage', 'ascent')),
];
