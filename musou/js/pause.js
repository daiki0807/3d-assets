// 途中で止める小窓。「続ける」か「メニューに戻る」を選ぶ
export function createPause(button, box, { can, hold, resume, home }) {
  const p = { on: false }, [stay, leave] = box.querySelectorAll('button');
  p.open = () => { if (p.on || !can()) return; p.on = true; hold(); box.showModal(); stay.focus(); };
  const close = () => { if (!p.on) return false; p.on = false; box.close(); return true; };
  button.addEventListener('click', p.open);
  stay.addEventListener('click', () => { if (close()) resume(); });
  leave.addEventListener('click', () => { if (close()) home(); });
  box.addEventListener('cancel', e => { e.preventDefault(); if (close()) resume(); });  // Esc をもう一度
  addEventListener('keydown', e => { if (e.code === 'Escape' && !e.repeat && !p.on && can()) { e.preventDefault(); p.open(); } });
  return p;
}
