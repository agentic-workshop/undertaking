'use strict';

// Each subject keeps its own selected visit, just like a page marker.
for (const list of document.querySelectorAll('[role="tablist"]')) {
  const tabs = Array.from(list.querySelectorAll(':scope > [role="tab"]'));
  const vertical = list.getAttribute('aria-orientation') === 'vertical';
  const previous = vertical ? 'ArrowUp' : 'ArrowLeft';
  const next = vertical ? 'ArrowDown' : 'ArrowRight';
  function chooseTab(tab, focus = false) {
    for (const item of tabs) {
      const selected = tab === item;
      item.setAttribute('aria-selected', String(selected));
      item.tabIndex = selected ? 0 : -1;
      document.getElementById(item.getAttribute('aria-controls')).hidden = !selected;
    }
    if (focus) tab.focus();
  }
  for (const [index, tab] of tabs.entries()) {
    tab.addEventListener('click', () => chooseTab(tab));
    tab.addEventListener('keydown', event => {
      let selection;
      if (event.key === previous) selection = (index + tabs.length - 1) % tabs.length;
      else if (event.key === next) selection = (index + 1) % tabs.length;
      else if (event.key === 'Home') selection = 0;
      else if (event.key === 'End') selection = tabs.length - 1;
      else return;
      event.preventDefault();
      chooseTab(tabs[selection], true);
    });
  }
}

// Reading a sample selects its subject and position without starting a game.
// Guides made with a shorter list omit the unavailable shortcuts.
function selectVisit(hash) {
  if (!hash.startsWith('#visit-')) return;
  const panel = document.getElementById(hash.slice(1));
  const chapter = panel?.closest('.dispatch');
  if (!chapter) return;
  document.getElementById(chapter.getAttribute('aria-labelledby')).click();
  document.getElementById(panel.getAttribute('aria-labelledby')).click();
  panel.focus({preventScroll: true});
  panel.scrollIntoView({block: 'center'});
}
for (const link of document.querySelectorAll('a.sample')) {
  if (!document.getElementById(link.hash.slice(1))) link.hidden = true;
  else link.addEventListener('click', event => {
    if (location.hash !== link.hash) return;
    event.preventDefault();
    selectVisit(link.hash);
  });
}
window.addEventListener('hashchange', () => selectVisit(location.hash));
selectVisit(location.hash);

const modal = document.getElementById('visit-player');
const session = document.getElementById('session-frame');
const modalTitle = document.getElementById('session-title');
let opener;
document.querySelectorAll('button[data-play]').forEach(button => {
  button.addEventListener('click', () => {
    const id = button.dataset.play;
    const panel = document.getElementById('visit-' + id);
    const battery = panel.querySelector('a[download]').href.split(',')[1];
    const player = JSON.parse(document.getElementById('packed-player').textContent);
    const title = panel.querySelector('h3').textContent;
    const frame = document.createElement('iframe');
    frame.title = title + ' cartridge player';
    // A fresh opaque origin per opening. No storage access or top-level navigation.
    frame.setAttribute('sandbox', 'allow-scripts allow-downloads');
    frame.setAttribute('allow', 'gamepad *');
    frame.addEventListener('load', () => {
      if (modal.open && document.activeElement === modalTitle) frame.focus();
    }, {once: true});
    frame.srcdoc = player.replace('FIELD_BOOK_ENTRY', () => JSON.stringify({id, battery}));
    modalTitle.textContent = title;
    opener = button;
    session.replaceChildren(frame);
    modal.showModal();
    modalTitle.focus();
  });
});
function closeVisit() {
  session.replaceChildren();
  modal.close();
  opener?.focus();
}
document.getElementById('leave-visit').addEventListener('click', closeVisit);
modal.addEventListener('cancel', event => {
  event.preventDefault();
  closeVisit();
});
