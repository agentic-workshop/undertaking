'use strict';

const modal = document.getElementById('lesson-player');
const session = document.getElementById('session-frame');
const modalTitle = document.getElementById('session-title');
let opener;

function openCheckpoint() {
  const id = opener.dataset.play;
  const title = document.getElementById(id + '-title').textContent;
  const player = JSON.parse(document.getElementById('packed-player').textContent);
  const battery = JSON.parse(document.getElementById('packed-saves').textContent)[id];
  const frame = document.createElement('iframe');
  frame.title = title + ' cartridge player';
  // Match the fieldbook. A fresh opaque origin on every open or reset.
  frame.setAttribute('sandbox', 'allow-scripts allow-downloads');
  frame.setAttribute('allow', 'gamepad *');
  frame.addEventListener('load', () => {
    if (modal.open && document.activeElement === modalTitle) frame.focus();
  }, {once: true});
  frame.srcdoc = player.replace('FIELD_BOOK_ENTRY', () => JSON.stringify({id, battery}));
  modalTitle.textContent = title;
  session.replaceChildren(frame);
  if (!modal.open) modal.showModal();
  modalTitle.focus();
}

document.querySelectorAll('button[data-play]').forEach(button => {
  button.addEventListener('click', () => {
    opener = button;
    openCheckpoint();
  });
});
document.getElementById('reset-lesson').addEventListener('click', openCheckpoint);
document.getElementById('close-lesson').addEventListener('click', () => modal.close());
modal.addEventListener('close', () => {
  session.replaceChildren();
  opener?.focus();
});
