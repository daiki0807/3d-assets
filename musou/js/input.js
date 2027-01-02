// キーボード・マウス・タッチの入力
export function createInput(view, stick, knob, buttons) {
  const keys = new Set(), press = { attack: false, special: false, dodge: false, rise: false, swap: false }, holds = new Set(), look = new Map(), i = { yaw: 0, pitch: .36, on: false, touch: [0, 0] };
  const act = { KeyJ: 'attack', KeyK: 'special', KeyE: 'special', KeyF: 'rise', KeyL: 'rise', Space: 'dodge', ShiftLeft: 'dodge', KeyC: 'swap' }, used = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'KeyQ', 'KeyR', ...Object.keys(act)];
  addEventListener('keydown', e => { if (!i.on || e.metaKey || e.ctrlKey || e.altKey || !used.includes(e.code)) return; e.preventDefault(); keys.add(e.code); if (act[e.code]) { if (!e.repeat) press[act[e.code]] = true; holds.add(act[e.code]); } });
  addEventListener('keyup', e => { keys.delete(e.code); holds.delete(act[e.code]); }); const clear = () => { keys.clear(); holds.clear(); look.clear(); i.touch = [0, 0]; knob.style.transform = ''; }; addEventListener('blur', clear); i.clear = clear;
  // マウス: 左で斬る、右か中ボタンのドラッグで見回す。指: 画面のドラッグで見回す
  view.addEventListener('contextmenu', e => e.preventDefault());
  view.addEventListener('pointerdown', e => { if (!i.on) return; if (e.pointerType === 'mouse' && e.button === 0) { press.attack = true; holds.add('attack'); } look.set(e.pointerId, [e.clientX, e.clientY]); try { view.setPointerCapture(e.pointerId); } catch {} });
  view.addEventListener('pointermove', e => { const p = look.get(e.pointerId); if (!p) return; i.yaw -= (e.clientX - p[0]) * .0052; i.pitch = Math.min(1.1, Math.max(.06, i.pitch + (e.clientY - p[1]) * .004)); look.set(e.pointerId, [e.clientX, e.clientY]); });
  for (const n of ['pointerup', 'pointercancel']) view.addEventListener(n, e => { look.delete(e.pointerId); if (e.pointerType === 'mouse') holds.delete('attack'); });
  let id = null; const move = e => { const r = stick.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / R, y = (e.clientY - r.top - R) / R; const d = Math.hypot(x, y); if (d > 1) { x /= d; y /= d; } i.touch = [x, y]; knob.style.transform = `translate(${x * R * .6}px, ${y * R * .6}px)`; };
  stick.addEventListener('pointerdown', e => { id = e.pointerId; stick.setPointerCapture(id); move(e); }); stick.addEventListener('pointermove', e => { if (e.pointerId === id) move(e); }); for (const n of ['pointerup', 'pointercancel']) stick.addEventListener(n, e => { if (e.pointerId === id) { id = null; i.touch = [0, 0]; knob.style.transform = ''; } });
  for (const b of buttons) { const n = b.dataset.act; b.addEventListener('pointerdown', e => { e.preventDefault(); press[n] = true; holds.add(n); b.setPointerCapture(e.pointerId); }); for (const q of ['pointerup', 'pointercancel']) b.addEventListener(q, () => holds.delete(n)); b.addEventListener('contextmenu', e => e.preventDefault()); }
  // iPhone は touch-action があっても、連打を「2回たたいて拡大」と受け取ることがある。指のタッチを受け止めて止める。もう拡大していたら、画面をつまんで戻せるようにする
  const vv = window.visualViewport, zoomed = () => !!vv && vv.scale > 1.02, hold = { passive: false }; let last = 0;
  for (const b of buttons) b.addEventListener('touchstart', e => { if (e.cancelable) e.preventDefault(); }, hold);
  for (const el of [view, stick]) el.addEventListener('touchstart', e => { if (!zoomed() && e.cancelable) e.preventDefault(); }, hold);
  document.addEventListener('touchend', e => { const quick = e.timeStamp - last < 350; last = e.timeStamp; if (quick && !zoomed() && e.cancelable && !e.target.closest?.('button, label, input, a')) e.preventDefault(); }, hold);
  document.addEventListener('gesturestart', e => { if (i.on && !zoomed()) e.preventDefault(); }, hold);
  vv?.addEventListener('resize', () => document.documentElement.classList.toggle('zoomed', zoomed()));
  /** 押しっぱなしでも続けて斬れる */
  i.poll = dt => { const k = (...c) => c.some(x => keys.has(x)) ? 1 : 0; i.yaw += (k('KeyQ') - k('KeyR')) * 2.4 * dt; let x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft') + i.touch[0], y = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown') - i.touch[1]; const d = Math.hypot(x, y); if (d > 1) { x /= d; y /= d; } const s = Math.sin(i.yaw), c = Math.cos(i.yaw), o = { x: x * c - y * s, z: -x * s - y * c, attack: press.attack || holds.has('attack'), tap: press.attack, special: press.special, dodge: press.dodge, rise: press.rise, swap: press.swap, side: x }; press.attack = press.special = press.dodge = press.rise = press.swap = false; return o; };
  return i;
}
