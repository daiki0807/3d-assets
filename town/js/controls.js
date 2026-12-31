// キーボード・マウス・タッチの入力をまとめる
export function createInput(el, stick, knob) {
  const keys = new Set(), input = { yaw: 0, pitch: -.12, mx: 0, mz: 0, run: false, jump: false, zoom: 4.4, enabled: false, up: 0, boost: false, fire: false, hold: { up: false, down: false, boost: false, fire: false } };
  const used = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'KeyC', 'Digit9', 'ShiftLeft', 'ShiftRight']);
  addEventListener('keydown', (ev) => {
    if (!input.enabled || !used.has(ev.code) || ev.metaKey || ev.ctrlKey) return;
    ev.preventDefault();
    if (ev.code === 'Space' && !ev.repeat) input.jump = true;
    keys.add(ev.code);
  });
  addEventListener('keyup', (ev) => keys.delete(ev.code));
  addEventListener('blur', () => { keys.clear(); input.hold.up = input.hold.down = input.hold.boost = input.hold.fire = false; });

  const look = new Map();
  let pinch = 0, touch = [0, 0], stickId = null;
  el.addEventListener('pointerdown', (ev) => { look.set(ev.pointerId, [ev.clientX, ev.clientY]); el.setPointerCapture(ev.pointerId); });
  el.addEventListener('pointermove', (ev) => {
    const p = look.get(ev.pointerId);
    if (!p || !input.enabled) return;
    const dx = ev.clientX - p[0], dy = ev.clientY - p[1];
    look.set(ev.pointerId, [ev.clientX, ev.clientY]);
    if (look.size === 2) {
      const [a, b] = [...look.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (pinch) input.zoom = Math.min(9, Math.max(2.2, input.zoom - (d - pinch) * .02));
      pinch = d;
      return;
    }
    input.yaw -= dx * .0042;
    input.pitch = Math.min(.9, Math.max(-1.1, input.pitch - dy * .0036));
  });
  const end = (ev) => { look.delete(ev.pointerId); pinch = 0; };
  el.addEventListener('pointerup', end);
  el.addEventListener('pointercancel', end);
  el.addEventListener('wheel', (ev) => { ev.preventDefault(); input.zoom = Math.min(9, Math.max(2.2, input.zoom + ev.deltaY * .004)); }, { passive: false });

  const move = (ev) => {
    const r = stick.getBoundingClientRect(), R = r.width / 2;
    let x = (ev.clientX - r.left - R) / R, y = (ev.clientY - r.top - R) / R;
    const d = Math.hypot(x, y); if (d > 1) { x /= d; y /= d; }
    touch = [x, y];
    knob.style.transform = `translate(${x * R * .6}px, ${y * R * .6}px)`;
  };
  stick.addEventListener('pointerdown', (ev) => { stickId = ev.pointerId; stick.setPointerCapture(stickId); move(ev); });
  stick.addEventListener('pointermove', (ev) => { if (ev.pointerId === stickId) move(ev); });
  const drop = (ev) => { if (ev.pointerId === stickId) { stickId = null; touch = [0, 0]; knob.style.transform = ''; } };
  stick.addEventListener('pointerup', drop);
  stick.addEventListener('pointercancel', drop);

  input.poll = (dt) => {
    input.stickLength = Math.hypot(...touch);
    const k = (...c) => c.some((x) => keys.has(x)) ? 1 : 0;
    if (!input.enabled) { input.mx = input.mz = 0; input.up = 0; input.run = input.jump = input.boost = input.fire = false; return; }
    input.yaw += (k('ArrowLeft') - k('ArrowRight')) * 2 * dt;
    input.mx = k('KeyD') - k('KeyA') + touch[0];
    input.mz = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown') - touch[1];
    const d = Math.hypot(input.mx, input.mz);
    if (d > 1) { input.mx /= d; input.mz /= d; }
    // 飛んでいるときの上昇・下降とターボ
    input.up = (k('Space') || +input.hold.up) - (k('KeyC') || +input.hold.down);
    input.boost = !!k('ShiftLeft', 'ShiftRight') || input.hold.boost;
    input.fire = !!k('Digit9') || input.hold.fire; // 飛行中の光弾は、押している間つづけて撃つ
    input.run = !!k('ShiftLeft', 'ShiftRight') || input.stickLength > .93;
  };
  return input;
}
