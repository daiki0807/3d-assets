// 骸鬼（怒った骸大将）だけの技。背中の4本うでで順にたたきつける「乱れ打ち」と、うでをのばしてつかみ、にぎりつぶす「つかみ」
import * as THREE from 'three';

// 時刻は技の秒。fury の印がある技は boss.js ではなく、ここで進める。soft の間は、うでが抜けない隙
export const FURY = {
  // slams うでが落ちる時刻、early どれだけ前に場所を決めて見せるか、r と jab は1発の広さと威力。最後の1発は spot と power
  Flurry: { fury: true, slams: [.85, 1.20, 1.55, 1.90], early: .42, r: 1.35, jab: 10, lock: 2.2, hit: [2.60, 2.66], end: 4.1, power: 18, spot: [3, 2.6], soft: [2.60, 3.7] },
  // half と len はつかめる帯の幅（片側）と長さ、power はつかんだときの傷
  Grab: { fury: true, lock: .70, hit: [.97, 1.10], end: 2.8, power: 6, half: .85, len: 6, step: [.84, .97], soft: [1.12, 2.45] },
  // ticks しめつける時刻と威力、slam 地面へたたきつける時刻と威力
  Crush: { fury: true, hit: [1.90, 1.90], end: 2.7, ticks: [[.70, 4], [1.05, 4], [1.40, 4]], power: 14, lift: .45 },
};
export const STRUGGLE = 7;  // ふりほどくのに必要な、連打の回数
const ORDER = [1, 0, 3, 2];  // 乱れ打ちで使ううで（oni.js の順: 上の左, 上の右, 下の左, 下の右）
const ease = x => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); }, angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

/** b は boss.js のボス、marks は地面の予告、hurt は主人公へ当てる関数 */
export function createFury(b, marks, hurt) {
  const hands = b.hands = [0, 1, 2, 3].map(() => ({ at: new THREE.Vector3(), w: 0 })), aims = [0, 1, 2, 3].map(() => new THREE.Vector3()), up = new THREE.Vector3(), to = new THREE.Vector3(), from = new THREE.Vector3(), f = { debut: [] }; let locked = 0, dash = 0;
  const out = (d, side, y, v) => v.set(b.pos.x + Math.sin(b.yaw) * d + Math.cos(b.yaw) * side, y, b.pos.z + Math.cos(b.yaw) * d - Math.sin(b.yaw) * side), side = i => i % 2 ? 1 : -1;
  f.reset = () => { f.debut = []; b.hold = null; for (const h of hands) h.w = 0; };
  f.start = () => { locked = 0; dash = 0; };
  /** うでを、ふつうの構えへもどしていく */
  f.rest = dt => { for (const h of hands) h.w *= Math.exp(-dt * 7); };
  /** つかみがはずれる。ふりほどいた・倒れた・勝負がついた */
  f.release = () => { if (!b.hold) return; b.hold = null; b.on?.('free', b.pos); };

  /** とどくまでの秒と、今の場所に当たるかを see に知らせる（見切りの判定） */
  f.danger = (n, act, t, hero, see) => {
    if (n === 'Flurry') { act.slams.forEach((T, i) => { if (i < locked) see(T - t, Math.hypot(hero.x - aims[i].x, hero.z - aims[i].z) < act.r + .35); }); if (t > 2.1) see(act.hit[0] - t, Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.spot[0] + .35); }
    else if (n === 'Grab' && t > act.lock) { const x = hero.x - from.x, z = hero.z - from.z, l = x * Math.sin(b.yaw) + z * Math.cos(b.yaw); see(act.hit[0] - t, l > -.2 && l < act.len && Math.abs(x * Math.cos(b.yaw) - z * Math.sin(b.yaw)) < act.half + .4); }
  };
  /** 戻り値: 次にすること（'end' 終わり、'Crush' つかんだ） */
  f.update = (dt, n, act, t, before, hero, go, turn) => {
    const cross = x => before < x && t >= x, dx = hero.x - b.pos.x, dz = hero.z - b.pos.z, far = Math.hypot(dx, dz), wait = act.hit[0]; b.u.warn.value = t < wait && n !== 'Crush' ? .06 + .26 * Math.abs(Math.sin(b.t * 10)) : Math.max(0, b.u.warn.value - dt * 4);
    if (n === 'Flurry') {
      if (t < act.lock) turn(t < 1.95 ? 2.4 : 3.4); if (t < 1.9 && far > 2.9) { const s = Math.min(1.9 * dt, far - 2.9); b.pos.x += Math.sin(b.yaw) * s; b.pos.z += Math.cos(b.yaw) * s; }
      act.slams.forEach((T, i) => {
        const h = hands[ORDER[i]], a = aims[i], see = T - act.early; if (t < see && t > .25) { out(.2, side(ORDER[i]) * 1.5, 4.1, h.at); h.w += (.8 - h.w) * (1 - Math.exp(-dt * 7)); }
        if (t >= see && locked === i) { locked++; const r = THREE.MathUtils.clamp(Math.hypot(dx + go.x * .1, dz + go.z * .1), 1.8, 5), w = b.yaw + THREE.MathUtils.clamp(angleTo(b.yaw, Math.atan2(dx + go.x * .1, dz + go.z * .1)), -1.1, 1.1); a.set(b.pos.x + Math.sin(w) * r, 0, b.pos.z + Math.cos(w) * r); }
        if (t >= see && t < T) { marks.spot(a, act.r, (t - see) / act.early, true); out(.3, side(ORDER[i]) * 1.2, 4.5, up); const k = ((t - see) / act.early) ** 4; h.at.lerpVectors(up, a, k); h.at.y += Math.sin(k * Math.PI) * .6; h.w += (1 - h.w) * (1 - Math.exp(-dt * 16)); }
        if (cross(T)) { b.on?.('slam', a); if (Math.hypot(hero.x - a.x, hero.z - a.z) < act.r) hurt(act.jab); }
        if (t >= T && t < 2.1) { h.at.copy(a); h.w = t < T + .16 ? 1 : h.w * Math.exp(-dt * 9); }
      });
      if (t > 2.1) { const k = (t - 2.1) / .5; out(act.spot[1], 0, 0, b.aim); if (k < 1) marks.spot(b.aim, act.spot[0], k, t > act.lock); hands.forEach((h, i) => { out(.1, side(i) * (i < 2 ? .9 : 1.7), i < 2 ? 4.8 : 4, up); out(act.spot[1] + (i < 2 ? .5 : -.5), side(i) * (i < 2 ? .6 : 1.2), .05, to); h.at.lerpVectors(up, to, Math.min(1, k) ** 4); if (k > 1) h.at.y += Math.abs(Math.sin(t * 11 + i)) * .05; if (t < act.soft[1]) h.w += (1 - h.w) * (1 - Math.exp(-dt * 14)); else h.w *= Math.exp(-dt * 7); }); }
      if (cross(wait - .1)) b.on?.('fall', b.pos); if (cross(wait)) { b.on?.('pound', b.aim, 'Vault'); if (Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.spot[0]) hurt(act.power); }
    } else if (n === 'Grab') {
      if (t < act.lock) { turn(5, Math.atan2(dx + go.x * .15, dz + go.z * .15)); from.copy(b.pos); dash = THREE.MathUtils.clamp(far - 2.8, 0, 2.2); } else { const s = act.step, d = dash * (ease((t - s[0]) / (s[1] - s[0])) - ease((before - s[0]) / (s[1] - s[0]))); b.pos.x += Math.sin(b.yaw) * d; b.pos.z += Math.cos(b.yaw) * d; }
      if (t < wait && t > .1) marks.strip(from, b.yaw, act.half, act.len, t / wait, t > act.lock); if (cross(wait - .12)) b.on?.('fall', b.pos);
      const x = hero.x - from.x, z = hero.z - from.z, along = x * Math.sin(b.yaw) + z * Math.cos(b.yaw), off = Math.abs(x * Math.cos(b.yaw) - z * Math.sin(b.yaw)), k = ((t - .72) / .25), reach = act.len - dash - .2;
      hands.forEach((h, i) => { const low = i > 1; out(-.3, side(i) * (low ? 1.7 : 1.3), low ? 2.2 : 3.9, up); out(reach * (low ? .6 : 1), side(i) * (low ? .9 : .42), low ? .7 : 1.1, to); if (t > 1.3) to.y = THREE.MathUtils.lerp(to.y, .06, ease((t - 1.3) / .25)); h.at.lerpVectors(up, to, THREE.MathUtils.clamp(k, 0, 1) ** 2); if (t > .25 && t < act.soft[1]) h.w += ((low ? .8 : 1) - h.w) * (1 - Math.exp(-dt * 12)); else h.w *= Math.exp(-dt * 6); });
      if (t >= wait && before <= act.hit[1] && along > -.2 && along < act.len && off < act.half + .1) { b.power = act.power; if (b.onGrab?.(b)) { b.hold = { at: hero.clone(), struggle: 0 }; from.copy(hero); b.on?.('catch', b.pos); return 'Crush'; } }
    } else {  // にぎりつぶし
      turn(1.5); if (b.hold) {
        const at = b.hold.at, rise = ease(t / act.lift), high = ease((t - 1.45) / .25), slam = THREE.MathUtils.clamp((t - 1.72) / .18, 0, 1) ** 2; out(1.75, Math.sin(t * 31) * .05 * rise, 1.75 + high * .8, to); at.lerpVectors(from, to, rise); if (slam > 0) { out(2.5, 0, 0, up); at.lerp(up, slam); }
        for (const [T, p] of act.ticks) if (cross(T)) { hurt(p, true); b.on?.('squeeze', at); }
        if (b.hold && b.hold.struggle >= STRUGGLE && t < 1.72) { f.release(); b.poise = Math.max(1, b.poise - 8); b.on?.('escape', b.pos); return 'end'; }
        if (b.hold && cross(wait)) { b.aim.copy(at).setY(0); hurt(act.power, true); b.on?.('pound', b.aim, 'Grab'); f.release(); }
        hands.forEach((h, i) => { h.at.copy(at); h.at.y += i < 2 ? .72 : .15; h.at.x += Math.cos(b.yaw) * side(i) * .2; h.at.z -= Math.sin(b.yaw) * side(i) * .2; h.w += (1 - h.w) * (1 - Math.exp(-dt * 20)); });
      } else f.rest(dt);
    }
    return t > act.end ? 'end' : '';
  };
  return f;
}
