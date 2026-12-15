// In a dialog frame a browser can send a tap's simulated mouse click to a
// different position. Activate the original button on release and suppress
// the duplicate. Joypad buttons have their own multi-pointer handlers.
(() => {
  let tap;
  const staysInside = point => tap && point.identifier === tap.id
    && Math.hypot(point.clientX - tap.x, point.clientY - tap.y) <= 12
    && tap.button.contains(document.elementFromPoint(point.clientX, point.clientY));

  document.addEventListener('touchstart', event => {
    tap = null;
    const button = event.target.closest('button:not([data-key])');
    if (!button || button.disabled || !event.cancelable) return;
    event.preventDefault();
    if (event.touches.length !== 1) return;
    const point = event.touches[0];
    tap = {button, id: point.identifier, x: point.clientX, y: point.clientY};
  }, {passive: false});

  document.addEventListener('touchmove', event => {
    if (event.touches.length !== 1 || !staysInside(event.touches[0])) tap = null;
  }, {passive: true});
  document.addEventListener('touchcancel', () => {tap = null}, {passive: true});
  document.addEventListener('touchend', event => {
    if (!tap) return;
    const button = tap.button;
    const valid = !event.touches.length && event.changedTouches.length === 1
      && staysInside(event.changedTouches[0]) && !button.disabled;
    tap = null;
    if (event.cancelable) event.preventDefault();
    if (valid) button.click();
  }, {passive: false});
})();
