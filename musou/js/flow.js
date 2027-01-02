// 見切り。攻撃が当たる寸前に回避すると、まわりの時が遅くなる。その間に斬った敵は宙で止まり、時がもどると、ためた傷がまとめて入って次々にふき飛ぶ
import * as THREE from 'three';
import { KINDS, LEAP, SMASH } from './horde.js';

// early・keen: 当たる何秒前からの回避を見切りとみなすか（ふつうの攻撃・大技）。leap: 飛びかかりは、跳ぶ何秒前からか。wide: 敵の手がとどく距離より、どれだけ遠くまで見切れるか。time・long: 遅くなる長さ（ふつう・大技）。slow: まわりの速さ。haste: 主人公の速さ。rest: 次に使えるまで（ふつう・大将戦）。snap: はじける前の、ため。gap・whole: はじける間と、全体の長さの上限
export const FLOW = { early: .42, keen: .58, leap: .28, wide: .55, time: 2.3, long: 3.0, slow: .1, haste: 1.35, rest: 5, duel: 3.5, snap: .24, gap: .06, whole: .62 };
const angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

/** act は { enter(大技か), snap(数), pop(敵, 何番目, 全部で, 倒したか), end(数, 倒した数), glint(敵) } */
export function createFlow(horde, lord /* いまのボスを返す */, act) {
  const f = { state: '' /* slow 遅い間 → snap ため → pop はじける */, t: 0, rest: 0, on: false, k: 0 /* 画面の変わりぐあい 0〜1 */, left: 1 /* 残り時間の割合 */, long: 0 }, queue = []; let sum = 0, kill = 0, total = 0, glinted = null, sign = null /* 目の光った敵 */, open = 0 /* その合図が生きている、残りの秒 */;
  /** 主人公に当たる寸前の攻撃のうち、いちばん早いもの */
  function sense(at) {
    let best = null, soon = 9; const see = (s, z, big) => { if (s > -.02 && s < (big ? FLOW.keen : FLOW.early) && s < soon) { soon = s; best = { z, big, s }; } };
    for (const z of horde.all) {
      if (z.boss) { see(z.danger(at), z, true); continue; } const x = at.x - z.pos.x, w = at.z - z.pos.z, far = Math.hypot(x, w), off = Math.abs(angleTo(z.yaw, Math.atan2(x, w)));
      if (z.state === 'attack' && !z.hitDone && far < z.k.reach + FLOW.wide && off < 1) see(z.k.at / z.k.pace - z.t, z, z.kind === 'brute');
      else if (z.state === 'leap' && !z.hitDone && z.t > LEAP.go - FLOW.leap && z.t < LEAP.land && off < .6) { const s = Math.max(0, LEAP.go - z.t) + Math.max(0, far - 1) / Math.max(z.dash, 1); if (s < LEAP.land - z.t + .1) see(s, z, true); }
      else if (z.state === 'smash' && z.t < SMASH.hit && Math.hypot(at.x - z.aim.x, at.z - z.aim.z) < SMASH.r + .3) see(SMASH.hit - z.t, z, true);
    }
    return best;
  }
  /** 回避した瞬間に呼ぶ。見切れたら 'flow'、まだ休みの間なら 'spark'、当たる攻撃がなければ '' */
  f.dodge = at => {
    if (f.state) return ''; const d = sense(at) || (open > 0 ? sign : null) /* 光ったあとに敵がひるんでも、当たるはずだった時までは見切れる */; if (!d) return ''; if (f.rest > 0) return 'spark';
    f.state = 'slow'; f.on = true; f.long = f.t = d.big ? FLOW.long : FLOW.time; f.left = 1; horde.still = true; open = 0; act.enter(d.big, d.z); return 'flow';
  };
  /** 途中でやめる（大将が出る・決着・やり直し） */
  f.stop = () => { f.state = ''; f.on = false; f.t = 0; queue.length = 0; horde.thaw(); glinted = sign = null; open = 0; };
  f.reset = () => { f.stop(); f.rest = 0; f.k = 0; };
  /** まわりの速さの倍率 */
  f.world = () => f.state === 'slow' || f.state === 'snap' ? FLOW.slow : 1;
  f.hero = () => f.state === 'slow' ? FLOW.haste : 1;
  f.update = (dt, real, at, live) => {
    f.k += ((f.state === 'slow' || f.state === 'snap' ? 1 : 0) - f.k) * (1 - Math.exp(-real * (f.state ? 14 : 9)));
    if (!f.state) { f.rest -= dt; open -= dt; if (live && f.rest <= 0) { const d = sense(at); if (d && glinted !== d.z && d.s > .18 /* 間に合わない合図は出さない */) { act.glint(d.z, d.big, d.s); sign = d; open = d.s; } glinted = d?.z ?? null; } else glinted = null; return; }
    f.t -= dt;
    if (f.state === 'slow') { f.left = Math.max(0, f.t / f.long); if (f.t > 0) return; f.left = 0; f.rest = lord().state !== 'off' ? FLOW.duel : FLOW.rest; f.on = false; if (!horde.held.length) { f.state = ''; horde.still = false; act.end(0, 0); return; }
      f.state = 'snap'; f.on = true; f.t = FLOW.snap; act.snap(horde.held.length); return; }
    if (f.state === 'snap') { if (f.t > 0) return; f.state = 'pop'; f.on = false; horde.still = false; f.t = 0; sum = kill = 0; queue.push(...[...horde.held].sort((a, b) => a.pos.distanceToSquared(at) - b.pos.distanceToSquared(at))); total = queue.length; }
    // 近い敵から順に、はじける
    const gap = Math.min(FLOW.gap, FLOW.whole / total);
    while (f.t <= 0 && queue.length) { f.t += gap; const z = queue.shift(); if (!z.held) { sum++; continue; } const big = z.kind === 'brute', dead = horde.strike(z, at, 1, big ? 9 : 13, true, 0, big ? 3 : 4.5 + Math.random() * 2.5, 0, 'pierce'); sum++; if (dead) kill++; act.pop(z, sum, total, dead); if (f.state !== 'pop') return; }
    if (!queue.length) { f.state = ''; act.end(total, kill); }
  };
  return f;
}
