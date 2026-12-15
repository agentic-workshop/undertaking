const visit = FIELD_BOOK_ENTRY;
let archive = decode(visit.battery);
if (!journal(archive)) throw Error('The visit journal has no signed entry.');

function journalLabel() {
  $('files').classList.add('present');
  $('save-status').textContent = 'Visit copy · Shift ' + journal(archive).turn;
}
function keep(bytes) {
  const next = journal(bytes);
  if (!next || bytes.subarray(next.start, next.start + 4096)
    .every((n, i) => n === archive[next.start + i])) return;
  archive = bytes;
  journalLabel();
  flash('Visit saved · Shift ' + next.turn);
}
$('export').onclick = () => {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([archive], {type:'application/octet-stream'}));
  link.download = 'undertaking-' + visit.id + '-visit.sav';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
};
journalLabel();
