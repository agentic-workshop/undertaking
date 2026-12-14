const $ = id => document.getElementById(id);
const formatter = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
const cents = new Intl.NumberFormat('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const format = n => formatter.format(n);
const money = n => (n < 0 ? '−' : '') + '$' +
  (Number.isInteger(n) ? formatter : cents).format(Math.abs(n));
const tally = (n, total) => format(n) + ' / ' + format(total);
const cityKeys = Object.keys(data.city.combined.captures);
const arms = {combined: 'Combined', control: 'Control', all: 'All five', classic: 'Classic'};
const state = {
  tab: 'city', metric: 'cash', point: 139, cityScreen: cityKeys.at(-1), cityArm: 'combined',
  mineMode: 'home', homeShift: '48', twoShift: '48', warrantScreen: '02-remote-charge',
  tradeScreen: 'receipt', tradeArm: 'all', charter: '2/2', mask: 31,
  capGroup: 'all', capMetric: 'both',
};
const narrow = matchMedia('(max-width: 780px)');
let timer = 0;
let captureShift = () => {};

function segments(group, key, choices, active) {
  return '<div class="segments" role="group" aria-label="' + group + '">' +
    choices.map(([id, label]) => '<button data-setting="' + key + '" data-value="' + id +
      '" aria-pressed="' + (id === active) + '">' + label + '</button>').join('') + '</div>';
}

function title(text, controls = '') {
  return '<div class="plotHead"><h2>' + text + '</h2>' + controls + '</div>';
}

function metrics(items) {
  return '<div class="numbers">' + items.map(([n, label]) => '<div><strong>' + n +
    '</strong>' + label + '</div>').join('') + '</div>';
}

function grid(headers, values, highlight = -1) {
  return '<div class="tableClip"><table><thead><tr>' +
    headers.map(label => '<th scope="col">' + label + '</th>').join('') +
    '</tr></thead><tbody>' +
    values.map(([label, ...cells], i) => '<tr' + (i === highlight ? ' class="marked"' : '') +
      '><th scope="row">' + label + '</th>' + cells.map(cell => '<td>' + cell + '</td>').join('') +
      '</tr>').join('') + '</tbody></table></div>';
}

function note(heading, story, method) {
  $('summary').textContent = heading;
  $('story').innerHTML = story;
  $('method').innerHTML = method +
    '<p>Cartridge captures use the trial build <code>' + data.rom.slice(0, 8) +
    '</code>. The evidence and generation instructions accompany this edition in the trial records.</p>';
}

function enableSettings(element, render) {
  element.querySelectorAll('button[data-setting]').forEach(button => button.onclick = () => {
    const {setting, value} = button.dataset;
    state[setting] = value;
    render(setting);
    element.querySelector('[data-setting="' + setting + '"][data-value="' + value + '"]')
      ?.focus({preventScroll: true});
  });
}

function showCapture(item, {arm = '', controls = '', description = '', cycle = null} = {}) {
  const label = item.title + ' · Shift ' + item.shift;
  $('screen').src = item.src;
  $('screen').alt = (arm ? arm + ' cartridge screen. ' : 'Cartridge screen. ') + label;
  $('caption').textContent = label;
  $('gallery').classList.toggle('single-capture', !cycle);
  $('capture-options').innerHTML = controls;
  $('capture-note').textContent = description;
  $('prev').hidden = $('next').hidden = !cycle;
  captureShift = cycle || (() => {});
}

function gallery(options, current, update) {
  return step => update(options[(options.indexOf(current) + options.length + step) % options.length]);
}

const icon = playing => '<svg viewBox="0 0 12 12" aria-hidden="true"><path fill="currentColor" d="' +
  (playing ? 'M1 0h4v12H1zM7 0h4v12H7z' : 'M2 0 12 6 2 12Z') + '"/></svg>';

function setPlayback(playing) {
  $('go').innerHTML = icon(playing);
  $('go').setAttribute('aria-label', playing ? 'Pause ledger' : 'Play ledger');
}

function stop() {
  if (timer) clearInterval(timer);
  timer = 0;
  if ($('go')) setPlayback(false);
}

const cityDescriptions = {
  'fourth-block-quote': {combined: 'The fourth block costs $7. Idle net rent falls to $1 after $1 upkeep.',
    control: 'The fourth block costs $7. Idle net rent is $2.'},
  'ichor-lot-quote': {combined: 'This city route quotes 23 Ichor for $216.',
    control: 'This city route quotes 21 Ichor for $399.'},
  'mature-estate-quote': {combined: 'The $8 deed quotes $4 idle net rent after $2 upkeep.',
    control: 'The $8 deed quotes $6 idle net rent.'},
  'chapel-2-quote': {combined: 'The first offering of the second visit costs two Tonics.',
    control: 'The first offering of the second visit costs one Tonic.'},
  'chapel-2-first-offering': {combined: 'The offering took two Tonics and added five crisis shifts.',
    control: 'The offering took one Tonic and added five crisis shifts.'},
  'city-before-election': {combined: 'The combined House owns all 126 purchasable addresses.',
    control: 'The control House owns all 126 purchasable addresses.'},
  'council-quote': {combined: 'The combined House faces a $36 bond.',
    control: 'The control House faces the same $36 bond.'},
  score: {combined: 'The Warden ends with $396 and 19 crisis shifts left.',
    control: 'The Warden ends with $1,719 and 19 crisis shifts left.'},
};

function cityCapture() {
  const key = state.cityScreen;
  const arm = state.cityArm;
  const update = selected => {
    stop();
    state.cityScreen = selected;
    const point = data.city.combined.captures[selected].shift - 11;
    settleCity(point);
  };
  showCapture(data.city[arm].captures[key], {
    arm: arms[arm],
    controls: segments('City capture terms', 'cityArm', [['combined', 'Combined'], ['control', 'Control']], arm),
    cycle: gallery(cityKeys, key, update),
    description: cityDescriptions[key][arm],
  });
  enableSettings($('capture-options'), cityCapture);
  for (const button of $('decisions').querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.value === key));
  }
}

function drawCity() {
  const graph = $('graph'), small = narrow.matches;
  const [left, right, top, bottom, width, height] = small
    ? [73, 444, 15, 206, 460, 244] : [78, 836, 14, 233, 860, 268];
  const geometry = {left, right, width};
  const spending = state.metric === 'spent';
  const ceiling = spending ? 3000 : 1800;
  const ticks = spending ? [0, 750, 1500, 2250, 3000] : [0, 450, 900, 1350, 1800];
  const x = shift => left + (shift - 11) / 139 * (right - left);
  const y = value => bottom - value / ceiling * (bottom - top);
  graph.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
  graph.setAttribute('aria-label', (spending ? 'House spending since the restore' : 'House cash') +
    ' by shift for the combined and control runs. Use the slider for exact values.');
  const stroke = ' fill="none" stroke="var(--grid)"';
  const yAxis = ticks.map(v => '<path class="axes" d="M' + left + ' ' + y(v) + 'H' + right + '"' + stroke +
    '/><text x="' + (left - 8) + '" y="' + (y(v) + 6) + '" text-anchor="end" fill="var(--ink)">' +
    (v >= 1000 ? '$' + v / 1000 + 'k' : money(v)) + '</text>').join('');
  const xAxis = [11, 40, 80, 120, 150].map(v => '<path class="axes" d="M' + x(v) + ' ' + top + 'V' +
    bottom + '"' + stroke + '/><text x="' + x(v) + '" y="' + (bottom + 30) + '" text-anchor="' +
    (v === 150 ? 'end' : v === 11 ? 'start' : 'middle') + '" fill="var(--ink)">' + v + '</text>').join('');
  // Every step uses the last recorded settlement at that shift.
  const line = arm => data.city[arm].points.map((p, i) =>
    (i ? 'H' + x(i + 11) + 'V' : 'M' + x(11) + ' ') + y(p[state.metric])).join(' ');
  const series = (arm, colour, dashed = '') => '<path class="series" d="' + line(arm) +
    '" fill="none" stroke="var(--' + colour + ')" stroke-width="2.5"' + dashed +
    ' stroke-linejoin="round"/>';
  graph.innerHTML = yAxis + xAxis + '<path class="axes" d="M' + left + ' ' + top + 'V' + bottom + 'H' +
    right + '" fill="none" stroke="var(--quiet)" stroke-width="1.5"/>' +
    series('combined', 'sea') + series('control', 'copper', ' stroke-dasharray="5 3"') +
    '<g id="guide"><path class="axes" d="M0 ' + top + 'V' + bottom + '" stroke="var(--ink)" opacity=".65"/>' +
    '<circle id="combined-dot" r="5" fill="var(--sea)"/><circle id="control-dot" r="5" fill="var(--copper)"/></g>';
  graph.onclick = event => {
    stop();
    const rect = graph.getBoundingClientRect();
    const px = (event.clientX - rect.left) * geometry.width / rect.width;
    const i = Math.round((px - geometry.left) / (geometry.right - geometry.left) * 139);
    seekCity(Math.min(139, Math.max(0, i)));
  };
  return {x, y};
}

let cityPlot;

function settleCity(index, refreshCapture = true) {
  state.point = index;
  const shift = index + 11;
  const combined = data.city.combined.points[index], control = data.city.control.points[index];
  const metric = state.metric;
  $('combined-value').textContent = money(combined[metric]);
  $('control-value').textContent = money(control[metric]);
  const slider = $('scrub');
  slider.value = index;
  slider.setAttribute('aria-valuetext', 'Shift ' + shift + '. Combined ' + money(combined[metric]) +
    ', control ' + money(control[metric]));
  $('when').textContent = 'Shift ' + shift + ' of 150';
  $('figures').innerHTML = metrics([
    [format(combined.owned), 'Combined addresses'],
    [format(control.owned), 'Control addresses'],
    [combined.clock ? format(combined.clock) : 'Asleep', 'Combined crisis clock'],
  ]);
  $('guide').setAttribute('transform', 'translate(' + cityPlot.x(shift) + ' 0)');
  $('combined-dot').setAttribute('cy', cityPlot.y(combined[metric]));
  $('control-dot').setAttribute('cy', cityPlot.y(control[metric]));
  if (refreshCapture) cityCapture();
}

function seekCity(index) {
  const shift = index + 11;
  const key = cityKeys.findLast(key => data.city.combined.captures[key].shift <= shift) || cityKeys[0];
  const changed = state.cityScreen !== key;
  state.cityScreen = key;
  settleCity(index, changed);
}

function city() {
  $('view').innerHTML = title('The purse of deed 51A7', segments('Ledger measure', 'metric',
    [['cash', 'House cash'], ['spent', 'Spending']], state.metric)) +
    '<div class="key"><span style="--colour:var(--sea)">Combined <b id="combined-value"></b></span>' +
    '<span class="classic" style="--colour:var(--copper)">Control <b id="control-value"></b></span></div>' +
    '<svg class="chart" id="graph" role="img"></svg><div class="ruler">' +
    '<button id="go" aria-label="Play ledger">' + icon(false) + '</button>' +
    '<input id="scrub" type="range" min="0" max="139" aria-label="Recorded shift">' +
    '<output id="when" for="scrub" aria-live="off"></output></div><div id="figures"></div>' +
    '<div class="selection"><div class="subtitle">Compare a cartridge decision</div>' +
    '<div id="decisions" class="steps" role="group" aria-label="Decision screens">' +
    cityKeys.map(key => '<button data-value="' + key + '">' + data.city.combined.captures[key].title +
      '</button>').join('') + '</div></div>';
  enableSettings($('view'), () => { stop(); city(); });
  $('decisions').querySelectorAll('button').forEach(button => button.onclick = () => {
    stop();
    state.cityScreen = button.dataset.value;
    settleCity(data.city.combined.captures[state.cityScreen].shift - 11);
  });
  $('scrub').oninput = event => { stop(); seekCity(Number(event.target.value)); };
  $('go').onclick = () => {
    if (timer) return stop();
    if (state.point === 139) seekCity(0);
    setPlayback(true);
    timer = setInterval(() => {
      seekCity(Math.min(139, state.point + 1));
      if (state.point === 139) stop();
    }, 95);
  };
  cityPlot = drawCity();
  settleCity(state.point);
  const accountRows = [
    ['Raw sales', 'raw', money], ['Net ward receipts', 'wards', money], ['Idle upkeep', 'upkeep', money],
    ['Spent on Tonics', 'tonic_cost', money], ['Tonics paid at Chapel', 'tonic_used', format],
    ['Lowest recorded purse', 'min_cash', money],
  ].map(([label, key, render]) => [label, ...['combined', 'control'].map(arm => render(data.city[arm].totals[key]))]);
  note('The cost of finishing',
    '<p>Both Houses started on shift 11 with $277 and two working pits. Both acquired all 126 addresses on shift 145, stood on shift 147 and finished as Warden on shift 150 with 19 crisis shifts left. Each paid 16 Chapel offerings across four visits.</p>' +
    grid(['Item', 'Combined', 'Control'], accountRows),
    '<p>The recorded cartridge routes used the same starting journal and order policy. Combined enabled all five rules with the two-Tonic and $2 caps. Control kept the original rules. Neither route added wages, a loan, a concession or a pit visit after loading.</p>' +
    '<p>The plot takes the last recorded settlement in each shift. Spending is the change in House expenses since the journal restore. Idle upkeep comes out of ward rents before they reach the House. The photos show specific moments within a shift, including quotes before settlement.</p>');
}

const ruleNames = ['Exchange depth', 'Chapel escalation', 'Idle estate upkeep', 'Mature seams', 'East permits'];

function bar(kind, wins, count) {
  return '<div class="bar-line ' + (kind === 'Classic' ? 'classic' : '') + '"><span>' + kind +
    '</span><div class="bar-track" aria-hidden="true"><i style="--fraction:' + (wins / count * 100) +
    '%"></i></div><span>' + tally(wins, count) + '</span></div>';
}

function updateCouncil() {
  const groups = data.matrix[state.charter];
  const included = ruleNames.filter((_, i) => state.mask & (1 << i));
  $('enabled-rules').textContent = included.length ? included.join(' · ') : 'Original rules';
  $('council-result').innerHTML = '<div class="council-steps">' + [
    ['sample', 'Matched sample'], ['holdout', 'Held-out deeds'],
  ].map(([group, label]) => {
    const classic = groups[group]['0'], selected = groups[group][state.mask];
    const show = (name, policy, key) => '<h4>' + name + '</h4>' +
      bar('Selected', selected[policy][key], selected[policy].deeds) + bar('Classic', classic[policy][key], classic[policy].deeds);
    return '<section class="cohort" aria-label="' + label + '"><h3>' + label + '</h3>' +
      show('Ordinary Warden', 'warden', 'wardens') +
      show('Full ownership and Warden', 'estate', 'both') + '</section>';
  }).join('') + '</div>';
  const main = groups.sample[state.mask];
  $('council-detail').innerHTML = grid(['Estate route, matched sample', 'Selected', 'Classic'], [
    ['Warden', 'wardens', format], ['Full ownership', 'full', format], ['Whole-map majority', 'map_majority', format],
    ['Median addresses', 'owned', format], ['Median final purse', 'cash', money], ['Clock deaths', 'devoured_clock', format],
  ].map(([label, key, render]) => [label, render(main.estate[key]), render(groups.sample['0'].estate[key])]));
}

function council() {
  $('view').innerHTML = title('Five terms in the Council books', segments('Trial charter', 'charter',
    [['2/2', 'Playable 2 / 2'], ['3/3', 'Calibration 3 / 3']], state.charter)) +
    '<p class="description">The House sells raw goods and starts with its own funds. The two caps limit Tonics per Chapel offering and dollars of upkeep per idle ward each shift.</p>' +
    '<form id="rule-form"><fieldset><legend>Terms in force</legend><div class="rules">' +
    ruleNames.map((label, i) => '<label><input type="checkbox" value="' + (1 << i) + '"' +
      ((state.mask & (1 << i)) ? ' checked' : '') + '>' + label + '</label>').join('') +
    '</div><div class="presets"><button type="button" id="all-terms">Enable all</button>' +
    '<button type="button" id="clear-terms">Clear all</button></div></fieldset></form>' +
    '<p id="enabled-rules" class="applied" aria-live="polite"></p><div id="council-result" aria-live="polite"></div>' +
    '<p class="description">Both opening routes build their galleries by hand. Enabling East permits makes them available. The Council routes leave the permit unsigned.</p>' +
    '<details class="ledger-detail"><summary>Estate account</summary><div id="council-detail"></div></details>';
  enableSettings($('view'), council);
  const inputs = [...$('rule-form').querySelectorAll('input')];
  $('rule-form').onchange = () => {
    state.mask = inputs.filter(input => input.checked).reduce((mask, input) => mask | Number(input.value), 0);
    updateCouncil();
  };
  for (const [id, mask] of [['all-terms', 31], ['clear-terms', 0]]) {
    $(id).onclick = () => {
      state.mask = mask;
      inputs.forEach(input => { input.checked = Boolean(mask & Number(input.value)); });
      updateCouncil();
    };
  }
  updateCouncil();
  showCapture(data.city.combined.captures['council-quote'], {
    description: 'The signed 51A7 bond quote illustrates the Council order. Counts here come from the separate fresh-house cohorts.',
  });
  note('The two routes',
    '<p>The ordinary route leases three workshops, gains votes, buys rite goods, stands and heads to the summit. The Estate route leases all four workshops and keeps buying eligible adjoining blocks while protecting enough time to stand and ascend.</p>' +
    '<p>Full ownership is the four workshops and every purchasable block in the deed. Whole-map majority counts all 143 cells. The two measures are recorded separately.</p>',
    '<p>Each charter has results for all 32 combinations of rules. The first calibration used the more demanding 3 / 3 caps. The same 1,024 deeds are used for the matched sample and another 128 for the held-out run. Both policies start a fresh House, sign the Growth Note, open Home and Red and walk to Saint Orra. Orders, receipts, incident reports and crisis time use the native simulation.</p>');
}

const capOrder = ['2/1', '2/2', '2/3', '3/1', '3/2', '3/3'];

function caps() {
  const group = state.capGroup;
  const key = state.capMetric;
  const result = capOrder.map(cap => {
    const cases = data.caps[cap][group];
    const label = cap.replace('/', ' / ');
    return [label, tally(cases.estate[key], cases.estate.deeds), tally(cases.guarded[key], cases.guarded.deeds)];
  });
  const ordinary = group==='all'
    ? 'The ordinary Warden route won on <strong>65,536 / 65,536</strong> deeds under both the playable and first trial terms.'
    : '<strong>' + tally(data.caps['2/2'][group].warden.wardens, data.caps['2/2'][group].warden.deeds) +
      '</strong> ordinary Warden endings at each cap pair.';
  $('view').innerHTML = title('Six ways to set the caps', segments('Sensitivity cohort', 'capGroup',
    [['all', 'All deeds'], ['sample', '1,024 matched'], ['holdout', '128 held out']], group)) +
    '<p class="description">All five terms remain active. The rows give the maximum Tonics per Chapel offering and dollars of idle upkeep per ward shift.</p>' +
    '<div class="timing">' + segments('Estate outcome', 'capMetric',
    [['both', 'Full ownership and Warden'], ['wardens', 'Warden']], key) + '</div>' +
    grid(['Chapel / upkeep', 'Stand after buying', 'Early office'], result, 1) +
    '<p class="description">' + ordinary +
    ' That route makes no Chapel visit and takes no additional blocks.</p>' +
    '<p class="fine">The shaded row is playable. The Estate routes use their own funds. Counts show outcomes by shift 210. An unfinished run can still win later.</p>';
  enableSettings($('view'), caps);
  showCapture(data.city.combined.captures['chapel-2-quote'], {
    description: 'The repeat Chapel quote in the playable charter costs two Tonics per offering.',
  });
  note('How the two Estate schedules work',
    '<p>Stand after buying keeps the election for the end of the purchase schedule. Early office stands as soon as it qualifies after the natural awakening, then keeps buying against the remaining travel and rite reserve.</p>',
    '<p>Both Estate strategies ran on all 65,536 deeds at each cap pair. The smaller matched and held-out groups are subsets of those deeds. Each count describes a fixed strategy. A player can choose another order, including taking paid work if rents stop.</p>');
}

function mineHeader(text) {
  return title(text, segments('Mine account', 'mineMode',
    [['home', 'Home pit'], ['two', 'Two pits'], ['ichor', '21 Ichor']], state.mineMode));
}

const warrantNotes = {
  '01-survey': 'The survey quotes $23 on completion. The West trigger is 12 ore. The House must retain $12 and the pit $28.',
  '02-signed': 'The permit names Inez Shaw and binds the surveyed shallow East face.',
  '02-remote-charge': 'At Red pit, the House pays $23 to build East at Home. The remote drill works during the build shift.',
  '03-home-report-in-transit': 'The latest Home report available at Red is from shift 27. The shift 29 dispatch is due in two shifts.',
  '04-completed-works': 'The Home works confirm the completed permit and installed drill.',
  '02-no-build': 'With the permit revoked, Home still has one drill and its unworked East stock.',
};

function warrantGallery() {
  const options = Object.keys(data.warrant.captures);
  const key = state.warrantScreen;
  showCapture(data.warrant.captures[key], {
    description: warrantNotes[key],
    cycle: gallery(options, key, selected => { state.warrantScreen = selected; warrantGallery(); }),
    controls: segments('Shift 29 permit', 'warrantScreen', [
      ['02-remote-charge', 'Signed'], ['02-no-build', 'Revoked'],
    ], key),
  });
  enableSettings($('capture-options'), warrantGallery);
}

function home() {
  const plans = data.mine.home;
  const cutoff = state.homeShift;
  const no = plans.combined[cutoff], yes = plans.combined_service[cutoff];
  $('view').innerHTML = mineHeader('A reported fault at Home') +
    '<p class="description">Both policies use longer seams, a signed East permit and the same 256 deeds. The service policy acts once on a delivered incident report if the fee can be paid.</p>' +
    '<div class="options">' + segments('Home cutoff', 'homeShift', [['48', 'Shift 48'], ['72', 'Shift 72']], cutoff) + '</div>' +
    grid(['By shift ' + cutoff, 'No service', 'One response'], [
      ['East built', 'commission'], ['Shaw deaths', 'shaw_deaths'], ['Still shipping', 'cutoff_shippers'],
      ['Paid service', 'service_deeds'], ['Owner returned', 'first_return'], ['Median ore sold', 'home_sold'],
      ['Median last shipment', 'last_ship'], ['Median owner orders', 'owner_orders'], ['Median purse', 'cash', money],
    ].map(([label, key, render = format]) => [label, render(no[key]), render(yes[key])])) +
    '<details class="ledger-detail"><summary>West-only references</summary>' +
    grid(['By shift ' + cutoff, 'Classic West', 'Longer West'], [
      ['Median ore sold', 'home_sold'], ['Median last shipment', 'last_ship'],
      ['Shaw deaths', 'shaw_deaths'], ['Median purse', 'cash', money],
    ].map(([label, key, render = format]) =>
      [label, render(plans.baseline[cutoff][key]), render(plans.longer[cutoff][key])])) + '</details>';
  warrantGallery();
  note('The permit on deed 51A7', permitAccount(),
    '<p>The Home policies share the Growth Note, opening withdrawal, Shaw appointment, one patrol and the ride to Orra. Results use native orders and delivered reports. The service count measures deeds that reached a paid intervention by the selected cutoff.</p>');
}

function permitAccount() {
  const {signed, revoked} = data.warrant.rows;
  return '<p>Both cartridge visits advanced the same shift from Red. At Home the signed permit paid for a second drill. The latest report available at Red remained on shift 27.</p>' +
    grid(['After shift 29', 'Signed', 'Revoked'], [
      ['House purse', money(signed.cash), money(revoked.cash)], ['East ore at Home', signed.east, revoked.east],
      ['Home drills', signed.drills, revoked.drills],
    ]);
}

function two() {
  const plans = data.mine.two;
  const cutoff = state.twoShift;
  $('view').innerHTML = mineHeader('Cash from two pits') +
    '<p class="description">Each route holds its samples and waits in Orra. Classic and combined manual open East by hand. Combined permit leaves East to the steward.</p>' +
    '<div class="options">' + segments('Two-pit cutoff', 'twoShift',
      [['12', '12'], ['24', '24'], ['48', '48'], ['72', '72']], cutoff) + '</div>' +
    grid(['By shift ' + cutoff, 'Classic manual', 'Combined manual', 'Combined permit'], [
      ['Median purse', 'cash', money], ['Median purse less note', 'net_of_note', money],
      ['Red capital repaid', 'red_recovery'], ['East built', 'commission'], ['Median Home ore sold', 'home_sold'],
    ].map(([label, key, render = format]) => [label, ...['two_hold', 'two_all_manual_hold', 'two_all_hold']
      .map(plan => render(plans[plan][cutoff][key]))]));
  warrantGallery();
  note('The permit on deed 51A7', permitAccount(),
    '<p>The two-pit policies share 256 matched deeds. They obtain a Home gallery or sign its permit, buy and build Red, hire for Red and then travel to Orra. Red repayment counts when posted Red remittances cover its opening costs. The note comparison deducts outstanding Growth Note principal.</p>');
}

function exchangeGallery() {
  const {tradeArm: arm, tradeScreen: key} = state;
  const account = data.exchange[arm];
  const item = account.captures[key];
  const options = Object.keys(account.captures);
  const description = key === 'quote'
    ? 'The first piece earns $19. The last earns ' + (arm === 'all' ? '$4.' : '$19.')
    : 'The signed lot pays ' + money(account.proceeds) + ', leaving ' + money(account.after) + ' in the House.';
  showCapture(item, {
    arm: arms[arm], description,
    controls: segments('Exchange capture terms', 'tradeArm', [['all', 'All five'], ['classic', 'Classic']], arm),
    cycle: gallery(options, key, value => { state.tradeScreen = value; exchangeGallery(); }),
  });
  enableSettings($('capture-options'), exchangeGallery);
  for (const button of $('trade-steps').querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.value === key));
  }
}

function ichor() {
  const {classic, all} = data.exchange;
  $('view').innerHTML = mineHeader('One lot of 21 Ichor') +
    '<p class="description">Deed 51A7 enters both branches with the same $323 purse, 21 Ichor held and eight on the public shelf, on shift 22.</p>' +
    metrics([[money(classic.proceeds), 'Classic sale'], [money(all.proceeds), 'All-five sale']]) +
    '<div class="options" id="trade-steps">' + segments('Exchange capture', 'tradeScreen',
      [['quote', 'Quote'], ['receipt', 'Receipt']], state.tradeScreen) + '</div>' +
    grid(['After the sale', 'Classic', 'All five'], [
      ['House purse', money(classic.after), money(all.after)], ['Public shelf', '29', '29'], ['Ichor held', '0', '0'],
    ]);
  exchangeGallery();
  note('The matched Exchange replay',
    '<p>The all-five bid pays $19, $15 and $9 for four pieces each, then $4 for the remaining nine. The classic bid pays $19 throughout. Both sales settle within shift 22.</p>',
    '<p>This matched sale starts from the same imported journal at the counter. The city route has already spent time under different terms before arriving at the Exchange, and sells 23 versus 21 Ichor. Its own order and quoted lots remain in the City ledger.</p>');
}

function mine() {
  const views = {home, two, ichor};
  views[state.mineMode]();
  enableSettings($('view'), setting => {
    if (setting === 'tradeScreen') exchangeGallery();
    else mine();
  });
}

const views = {city, mine, council, caps};
document.querySelectorAll('nav button').forEach(button => button.onclick = () => {
  stop();
  state.tab = button.dataset.tab;
  document.querySelectorAll('nav button').forEach(tab =>
    tab.setAttribute('aria-pressed', String(tab === button)));
  $('notes').open = false;
  views[state.tab]();
});
$('prev').onclick = () => captureShift(-1);
$('next').onclick = () => captureShift(1);
narrow.addEventListener('change', () => {
  if (state.tab === 'city') {
    cityPlot = drawCity();
    settleCity(state.point);
  }
});
city();
