// 地の底のボス。人の姿「絡新婦（じょろうぐも）」で糸を使い、体力が半分になると大蜘蛛「土蜘蛛（つちぐも）」に変わる。main.js からは、骸大将（boss.js）と同じ窓口で使う
import * as THREE from 'three';
import { createMarks } from './boss.js';
import { createBody } from './jorogumo.js';
import { createSilk } from './silk.js';
import { STRUGGLE } from './fury.js';
import { seeded } from './masonry.js';

// 技: lock 向きと場所を決める時刻、hit 当たる時刻（はじめ, おわり）、end 終わり、power 威力、soft 隙（この間は傷が1.5倍、体勢も大きく削れる）
//     fan 扇の半径と片側の角度、half・len 帯の幅（片側）と長さ、casts 糸玉を投げる時刻、fly 糸玉が飛ぶ秒、r 糸玉の広さ
export const SPELLS = {
  // 人の姿
  Lash: { lock: .62, hit: [.80, .92], end: 1.75, power: 13, fan: [5.2, 1.15], soft: [.95, 1.55] },            // 糸の鞭で前をなぎ払う
  Glide: { lock: .74, hit: [.88, 1.14], end: 2.1, power: 15, half: .95, len: 8.5, soft: [1.16, 1.95] },        // すべるように駆けぬけて斬る
  Reel: { lock: .76, hit: [.96, 1.08], end: 2.7, power: 5, half: .62, len: 9.5, soft: [1.15, 2.4] },           // 糸をのばす。当たると引き寄せる
  Bind: { hit: [1.95, 1.95], end: 2.9, power: 14, pull: .85, ticks: [[.75, 3], [1.15, 3]] },                   // 引き寄せてしめつけ、斬りはらう。連打でほどける
  Nest: { lock: .3, casts: [.62, .88, 1.14], fly: .62, r: 1.45, power: 7, hit: [9, 9], end: 2.3, soft: [1.3, 2.0] },  // 糸玉を3つ投げる。落ちた床は足が重くなる
  // 土蜘蛛
  Stab: { beast: true, stabs: [.75, 1.08, 1.41, 1.74], early: .42, r: 1.25, jab: 10, lock: 2.1, hit: [2.50, 2.56], power: 18, spot: [2.5, 3.1], end: 4.1, soft: [2.5, 3.8] },  // 前脚で順に突き刺し、最後は2本同時
  Drop: { beast: true, air: [.50, 1.95], lock: 1.50, hit: [1.95, 2.01], power: 22, r: 3.3, end: 3.6, soft: [1.98, 3.3] },  // 跳び上がって、真上から押しつぶす
  Rush: { beast: true, lock: .86, hit: [1.02, 1.56], power: 18, half: 1.55, len: 11.5, end: 2.8, soft: [1.6, 2.6] },       // まっすぐ突進
  Spit: { beast: true, lock: .4, casts: [.70, .80, .90, 1.0, 1.10], fly: .66, r: 1.45, power: 8, hit: [9, 9], end: 2.5, soft: [1.15, 2.1] },  // 糸玉を5つ、扇にまき散らす
  Call: { beast: true, hit: [9, 9], end: 2.1, soft: [.9, 1.8] },                                                // 子蜘蛛を呼ぶ
};
// hint 負けたときに出す助言。体力、体勢、体勢がもどる速さ（毎秒）、崩れている時間、変身する体力の割合、隙への威力の倍率、leg 脚（横とうしろ）をねらったときに体勢を削る倍率、mire 床の糸の上での走る速さ、near 近づく距離（人・土蜘蛛）、brood いちどに呼ぶ子蜘蛛
export const WEAVER = { name: '絡新婦', kana: 'じょろうぐも', wild: '土蜘蛛', wildKana: 'つちぐも', hp: 210, poise: 28, mend: .9, down: 3.4, rage: .5, weak: 1.5, leg: 1.6, mire: .5, near: [3.3, 4.4], brood: 5, hint: '床に赤い形が出たら、外へよける。技のあとの隙と、土蜘蛛の脚（横とうしろ）をねらうと、体勢が崩れやすい。' };
const clamp = THREE.MathUtils.clamp, mix = THREE.MathUtils.lerp, ease = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }, angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a)), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const MORPH = 1.25, HANG = 7.5;  // 変身する時刻、降りてくる高さ

export function createWeaver(scene, burnable) {
  const rnd = seeded(31), body = createBody(scene, burnable, rnd), silk = createSilk(scene, rnd), marks = createMarks(scene, 8), { lady, spider, u } = body, root = body.root; body.reset(); body.show(false);
  const b = { boss: true, kind: 'boss', name: WEAVER.name, wild: WEAVER.wild, spec: WEAVER, k: { r: .5, reach: 3, high: 1.35 }, brow: 2.0, snout: .45, root, pos: root.position, vel: V(), yaw: 0, state: 'off', t: 0, hp: 0, max: WEAVER.hp, poise: 0, u, aim: V(), power: 0, guarded: false, away: true, rage: false, calm: false, waves: [], hold: null, held: null, open: false, heat: 0, now: '', move: '', life: 1, tempo: 1, pause: 1, test: '', wide: 0 /* カメラをどれだけ引くか */, mire: 1 /* 主人公の走る速さの倍率 */, slip: false /* すべり斬り・突進で、主人公を押さずに駆けぬけている間 */, on: null, onBite: null, onGrab: null, oni: { both: on => { body.both(on); silk.both(on); if (!on) body.show(false); } } };
  let act = null, rest = 0, last = '', before = '', fired = 0, done = false, struckAt = 9, dash = 0, broods = 0, sway = 0; const hero = V(), was = V(), go = V(), from = V(), to = V(), A = V(), B = V(), C = V(), aims = Array.from({ length: 5 }, () => V());
  const fwd = (d, side, y, out) => out.set(b.pos.x + Math.sin(b.yaw) * d + Math.cos(b.yaw) * side, y, b.pos.z + Math.cos(b.yaw) * d - Math.sin(b.yaw) * side), enter = s => { b.state = s; b.t = 0; u.warn.value = 0; }, hurt = (p, sure) => { b.power = p; b.onBite?.(b, sure); };
  const along = at => { const x = at.x - from.x, z = at.z - from.z; return [x * Math.sin(b.yaw) + z * Math.cos(b.yaw), Math.abs(x * Math.cos(b.yaw) - z * Math.sin(b.yaw))]; };
  const free = () => { if (!b.hold) return; b.hold = null; b.on?.('free', b.pos); };
  function attack(n) { act = SPELLS[n]; enter('act'); b.move = n; before = last; last = n; fired = 0; done = false; dash = 0; from.copy(b.pos); }
  function stalk(wait) { act = null; b.move = ''; enter('stalk'); rest = (wait ?? (b.rage ? .5 + Math.random() * .6 : .75 + Math.random() * .7)) * b.pause; if (Math.random() < .5) sway = -sway; }
  function beast() { body.wear(true); body.sprout(0); spider.reset(); spider.size = .35; b.k.r = 1.45; b.k.high = 1.2; b.brow = 2.15; b.snout = 1.5; }
  function human() { body.reset(); b.k.r = .5; b.k.high = 1.35; b.brow = 2.0; b.snout = .45; }

  /** 天井から、糸をつたって降りてくる */
  b.rise = (at, face) => { b.pos.set(at.x, HANG, at.z); b.yaw = Math.atan2(face.x - at.x, face.z - at.z); b.hp = b.max = Math.round(WEAVER.hp * b.life); b.poise = WEAVER.poise; b.rage = b.calm = false; b.held = null; b.heat = 0; broods = 0; sway = 1; free(); human(); silk.clear(); body.show(true); act = null; last = before = b.move = ''; was.copy(face); go.set(0, 0, 0); enter('rise'); b.away = true; };
  b.hide = () => { b.state = 'off'; b.hold = null; b.away = true; body.show(false); silk.clear(); marks.clear(); b.mire = 1; b.wide = 0; b.waves.length = 0; };
  /** 斬られた。horde.strike から呼ばれる。倒したら true */
  b.strike = (power, way, due) => {
    if (due && b.away && b.state === 'act') { b.hp = Math.max(1, b.hp - power); u.flash.value = .8; return false; }  // 見切りの間にためた傷は、跳んでいる間でも消さない
    if (b.away || b.state === 'off' || b.state === 'dead' || b.state === 'rise') return false; const t = b.t * b.tempo, open = b.state === 'down' || b.state === 'act' && act.soft && t > act.soft[0] && t < act.soft[1], howl = b.state === 'howl'; b.hp -= power * (open ? WEAVER.weak : howl ? .35 : 1); u.flash.value = .8; b.open = open;
    if (b.hp <= 0) { b.hp = 0; act = null; free(); marks.clear(); silk.clear(); enter('dead'); b.on?.('dead', b.pos); return true; }
    if (!b.rage && b.hp <= b.max * WEAVER.rage && b.state !== 'down') { change(); return false; }
    if (b.state !== 'down' && !howl) { const side = b.rage && Math.abs(angleTo(b.yaw, Math.atan2(hero.x - b.pos.x, hero.z - b.pos.z))) > .7 ? WEAVER.leg : 1; b.poise -= power * (way === 'break' ? 4 : way === 'pierce' ? 1.3 : 1) * (open ? 1.6 : 1) * side; if (b.poise <= 0) { b.poise = 0; act = null; free(); enter('down'); b.on?.('break', b.pos); } }
    return false;
  };
  function change() { b.rage = true; b.poise = WEAVER.poise; act = null; free(); silk.clear(); enter('howl'); b.on?.('stir', b.pos); }

  /** いちばん早くとどく攻撃まで、あと何秒か。今の場所に当たる攻撃がなければ 9（見切りの判定に使う） */
  b.danger = at => {
    let soon = 9; const see = (s, hit) => { s /= b.tempo; if (hit && s > 0 && s < soon) soon = s; }; if (b.calm || b.state === 'off' || b.state === 'dead') return soon;
    for (const o of silk.shots) { const s = o.time - o.t; if (s > 0 && s < soon && Math.hypot(at.x - o.to.x, at.z - o.to.z) < o.r + .3) soon = s; } if (b.state !== 'act') return soon;
    const t = b.t * b.tempo, dx = at.x - b.pos.x, dz = at.z - b.pos.z, far = Math.hypot(dx, dz), off = Math.abs(angleTo(b.yaw, Math.atan2(dx, dz)));
    if (act.fan) see(act.hit[0] - t, far < act.fan[0] + .6 && off < act.fan[1] + .1);
    else if (b.move === 'Glide' || b.move === 'Rush') { if (t > act.lock - .25) { const [l, s] = along(at), k = clamp((l - b.k.r) / Math.max(dash, 1), 0, 1); see(act.hit[0] - t + k * (act.hit[1] - act.hit[0]), l > -.5 && l < act.len + 1 && s < act.half + .5); } }
    else if (b.move === 'Reel') { const [l, s] = along(at); if (t > act.lock - .3) see(act.hit[0] - t, l > 0 && l < act.len && s < act.half + .45); }
    else if (b.move === 'Drop') { if (t > 1.1) see(act.hit[0] - t, Math.hypot(at.x - b.aim.x, at.z - b.aim.z) < act.r + .35); }
    else if (b.move === 'Stab') { act.stabs.forEach((T, i) => { if (i < fired) see(T - t, Math.hypot(at.x - aims[i].x, at.z - aims[i].z) < act.r + .35); }); if (t > 2.05) see(act.hit[0] - t, Math.hypot(at.x - b.aim.x, at.z - b.aim.z) < act.spot[0] + .35); }
    return soon;
  };

  const turn = (s, dt, at) => { b.yaw += clamp(angleTo(b.yaw, at), -s * dt, s * dt); }, hands = (lx, ly, lz, rx, ry, rz) => { lady.arms[0].hand.set(-lx, ly, lz); lady.arms[1].hand.set(rx, ry, rz); };
  /** 前へすべる技（すべり斬り・突進）の進みぐあい */
  const slide = (t, prev) => { const f = x => ease((x - act.hit[0]) / (act.hit[1] - act.hit[0])), d = dash * (f(t) - f(prev)); b.pos.x += Math.sin(b.yaw) * d; b.pos.z += Math.cos(b.yaw) * d; };
  const sweep = (t, prev) => { if (!done && t >= act.hit[0] && prev <= act.hit[1] + .04 && Math.hypot(hero.x - b.pos.x, hero.z - b.pos.z) < b.k.r + .75) { const [l, s] = along(hero); if (l > -.2 && s < act.half + .2) { done = true; hurt(act.power); } } };
  const cast = (spot, power) => { b.rage ? spider.head.getWorldPosition(C).y -= .1 : lady.tip(fired % 2, 1, C); silk.toss(C, spot, act.fly / b.tempo, b.rage ? 1.1 : 1.6, act.r, at => { b.on?.('splat', at); if (!b.calm && Math.hypot(hero.x - at.x, hero.z - at.z) < act?.r || !b.calm && Math.hypot(hero.x - at.x, hero.z - at.z) < 1.45) hurt(power); }); b.on?.('cast', C.clone()); };

  /** 技の進み。1コマぶん */
  function perform(dt, t, prev, dx, dz, far, face) {
    const n = b.move, cross = x => prev < x && t >= x, wind = act.hit[0] < 9 ? act.hit[0] : act.casts?.[0] ?? .9; u.warn.value = t < wind && n !== 'Bind' ? .05 + .20 * Math.abs(Math.sin(b.t * 10)) : Math.max(0, u.warn.value - dt * 4);
    if (n === 'Lash') {
      if (t < act.lock) { turn(4.5, dt, Math.atan2(dx + go.x * .12, dz + go.z * .12)); if (far > 4) { b.pos.x += Math.sin(b.yaw) * 2.4 * dt; b.pos.z += Math.cos(b.yaw) * 2.4 * dt; } } if (t < wind && t > .1) marks.fan(b.pos, b.yaw, act.fan[0], act.fan[1], t / wind, t > act.lock);
      const k = ease((t - .72) / .24), end = ease((t - 1.1) / .5); hands(.30, 1.0, .2, mix(mix(.62, -.34, k), .42, end), mix(mix(1.75, 1.05, k), .98, end), mix(mix(-.12, .5, k), .16, end)); lady.twist = mix(mix(-.55, .7, k), 0, end); lady.lean = .18 * k * (1 - end);
      if (cross(.70)) b.on?.('swing', b.pos); if (t > .66 && t < 1.25) { const a = b.yaw + mix(-act.fan[1], act.fan[1], ease((t - .74) / .22)) * -1, glow = 1 - clamp((t - 1) / .25, 0, 1); for (let i = 0; i < 4; i++) { const w = a + i * .13, r = act.fan[0] * (.96 - i * .05) * ease((t - .62) / .16); silk.line(lady.tip(1, i, A), B.set(b.pos.x + Math.sin(w) * r, .35 + i * .18, b.pos.z + Math.cos(w) * r), .03, -.15, glow * 1.3, .12); } }
      if (!done && t >= act.hit[0] && prev <= act.hit[1]) { const off = Math.abs(angleTo(b.yaw, face)); if (far < act.fan[0] && off < act.fan[1]) { done = true; hurt(act.power); } }
    } else if (n === 'Glide') {
      if (t < act.lock) { turn(5, dt, Math.atan2(dx + go.x * .2, dz + go.z * .2)); from.copy(b.pos); dash = clamp(far + 2.6, 4, act.len); } else slide(t, prev); if (t < wind && t > .1) marks.strip(from, b.yaw, act.half, act.len, t / wind, t > act.lock); if (cross(act.hit[0])) b.on?.('dash', b.pos); if (t > act.hit[0] && t < act.hit[1]) b.on?.('trail', b.pos, dt); sweep(t, prev);
      const k = ease((t - .80) / .14), end = ease((t - 1.4) / .5); hands(mix(mix(.25, .68, k), .42, end), mix(mix(1.45, 1.15, k), .98, end), mix(mix(.34, -.1, k), .16, end), mix(mix(.25, .68, k), .42, end), mix(mix(1.45, 1.15, k), .98, end), mix(mix(.34, -.1, k), .16, end)); lady.lean = mix(-.16 * ease(t / .5), .55, k) * (1 - end);
    } else if (n === 'Reel') {
      if (t < act.lock) { turn(5, dt, Math.atan2(dx + go.x * .18, dz + go.z * .18)); from.copy(b.pos); } if (t < wind && t > .1) marks.strip(from, b.yaw, act.half, act.len, t / wind, t > act.lock); const k = ease((t - .78) / .12), end = ease((t - 2.0) / .5), ready = ease(t / .5); hands(mix(mix(.2, .12, k), .42, end), mix(1.35 + .2 * ready, .98, end), mix(mix(.1, .58, k), .16, end), mix(mix(.2, .12, k), .42, end), mix(1.35 + .2 * ready, .98, end), mix(mix(.1, .58, k), .16, end)); lady.lean = .2 * k * (1 - end);
      if (cross(.84)) b.on?.('swing', b.pos); const shot = clamp((t - .84) / .14, 0, 1) * (1 - ease((t - 1.35) / .5)); if (shot > .01) for (let i = 0; i < 6; i++) silk.line(lady.tip(i % 2, i % 4, A), fwd(act.len * shot, (i - 2.5) * .17, .9 + .12 * Math.sin(i * 2), B), .022, .12 * (t > 1.1 ? 2 : 0), 1.1, .08);
      const [l, s] = along(hero); if (!done && t >= act.hit[0] && prev <= act.hit[1] && l > 0 && l < act.len && s < act.half + .1) { b.power = act.power; if (b.onGrab?.(b)) { done = true; b.hold = { at: hero.clone().setY(hero.y + .9), struggle: 0, text: '糸に からまれた！ 連打で ふりほどけ' }; to.copy(b.hold.at); b.on?.('catch', b.pos); return 'Bind'; } }
    } else if (n === 'Bind') {
      if (b.hold) {
        const at = b.hold.at, k = ease(t / act.pull), lift = ease((t - .8) / .4), x = fwd(1.55, 0, 1.0 + .55 * lift, A); at.lerpVectors(to, x, k); at.x += Math.sin(t * 34) * .025; hands(.16, 1.3, mix(.58, .3, k), mix(.16, .5, ease((t - 1.5) / .3)), mix(1.3, 1.7, ease((t - 1.5) / .3)), mix(.34, -.05, ease((t - 1.5) / .3))); lady.lean = -.14 * k;
        for (const [T, p] of act.ticks) if (cross(T)) { hurt(p, true); b.on?.('squeeze', at); if (!b.hold) return 'end'; } for (let i = 0; i < 8; i++) silk.line(lady.tip(i % 2, i % 4, A), B.set(at.x + Math.sin(i * 2.4) * .22, at.y - .45 + i * .13, at.z + Math.cos(i * 2.4) * .22), .018, 0, 1.2, .02); for (let i = 0; i < 5; i++) { const w = i * 1.26 + t * 2, y = at.y - .5 + i * .24; silk.line(A.set(at.x + Math.sin(w) * .33, y, at.z + Math.cos(w) * .33), B.set(at.x - Math.sin(w) * .33, y + .1, at.z - Math.cos(w) * .33), .02, -.1, 1); }
        if (b.hold.struggle >= STRUGGLE && t < act.hit[0] - .1) { free(); b.poise = Math.max(1, b.poise - 8); b.on?.('escape', b.pos); return 'end'; }
        if (cross(act.hit[0])) { b.aim.copy(at).setY(0); hurt(act.power, true); b.on?.('pound', b.aim, 'Bind'); free(); }
      } else { const k = ease((t - act.hit[0]) / .15), end = ease((t - 2.4) / .4); hands(.3, 1, .2, mix(mix(.5, -.3, k), .42, end), mix(mix(1.7, .9, k), .98, end), mix(mix(-.05, .5, k), .16, end)); lady.lean = .25 * k * (1 - end); }
    } else if (n === 'Nest' || n === 'Spit') {
      if (t < act.casts.at(-1)) turn(n === 'Spit' ? 2.6 : 4, dt, face); const last = act.casts.length, k = ease(t / .5), end = ease((t - act.casts.at(-1) - .2) / .5); if (n === 'Nest') { const f = Math.sin(t * 12) * .1; hands(.42, mix(.98, 1.72 + f, k * (1 - end)), .16 + .2 * k * (1 - end), .42, mix(.98, 1.72 - f, k * (1 - end)), .16 + .2 * k * (1 - end)); lady.lean = -.12 * k * (1 - end); } else { spider.pitch += (-.26 * k * (1 - end) - spider.pitch) * (1 - Math.exp(-dt * 9)); spider.jaw += ((t > .55 && end < .5 ? 1 : 0) - spider.jaw) * (1 - Math.exp(-dt * 12)); }
      while (fired < last && t >= act.casts[fired]) { const i = fired; if (n === 'Nest') { const w = Math.random() * 6.283, r = i ? .9 + Math.random() * 1.3 : 0; A.set(hero.x + go.x * .35 + Math.sin(w) * r, 0, hero.z + go.z * .35 + Math.cos(w) * r); } else { const w = b.yaw + (i - 2) * .36, r = clamp(far + (i % 2 ? 1.2 : -.2), 3.2, 9); A.set(b.pos.x + Math.sin(w) * r, 0, b.pos.z + Math.cos(w) * r); } cast(A, act.power); fired++; }
    } else if (n === 'Stab') {
      if (t < act.lock) turn(t < 1.9 ? 2.2 : 3.2, dt, face); if (t < 1.8 && far > 3.6) { const s = Math.min(2.2 * dt, far - 3.6); b.pos.x += Math.sin(b.yaw) * s; b.pos.z += Math.cos(b.yaw) * s; } spider.pitch += ((t < 2.05 ? -.10 : t < 2.48 ? -.42 : t < 3.7 ? .16 : 0) - spider.pitch) * (1 - Math.exp(-dt * (t > 2.46 && t < 2.7 ? 26 : 7)));
      act.stabs.forEach((T, i) => { const l = spider.legs[i % 2], a = aims[i], see = T - act.early; if (t >= see && fired === i) { fired++; const r = clamp(Math.hypot(dx + go.x * .12, dz + go.z * .12), 2.3, 5.6), w = b.yaw + clamp(angleTo(b.yaw, Math.atan2(dx + go.x * .12, dz + go.z * .12)), -1, 1); a.set(b.pos.x + Math.sin(w) * r, 0, b.pos.z + Math.cos(w) * r); }
        if (t >= see && t < T) { const k = (t - see) / act.early; marks.spot(a, act.r, k, true); fwd(2.2, l.s * .9, 3.9, B); l.grab.lerpVectors(B, a, k ** 4); l.w += (1 - l.w) * (1 - Math.exp(-dt * 16)); } if (cross(T)) { b.on?.('stab', a); if (Math.hypot(hero.x - a.x, hero.z - a.z) < act.r) hurt(act.jab); } if (t >= T && t < Math.min(T + .24, 2.05)) { l.grab.copy(a); l.w = 1; } });
      if (t > 2.05) { const k = (t - 2.05) / (wind - 2.05); if (t < act.lock + .05 || prev <= 2.05) fwd(act.spot[1], 0, 0, b.aim); if (k < 1) marks.spot(b.aim, act.spot[0], k, t > act.lock); for (const i of [0, 1]) { const l = spider.legs[i]; fwd(1.9, l.s * 1.0, 4.3, A); B.copy(b.aim); B.x += Math.cos(b.yaw) * l.s * .55; B.z -= Math.sin(b.yaw) * l.s * .55; l.grab.lerpVectors(A, B, Math.min(1, k) ** 4); if (k > 1) l.grab.y += Math.abs(Math.sin(t * 13 + i)) * .05; l.w = t < act.soft[1] ? l.w + (1 - l.w) * (1 - Math.exp(-dt * 14)) : l.w * Math.exp(-dt * 8); } } if (cross(wind - .1)) b.on?.('swing', b.pos); if (cross(wind)) { b.on?.('pound', b.aim, 'Stab'); if (Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.spot[0]) hurt(act.power); }
    } else if (n === 'Drop') {
      const [up, down] = act.air; if (t < up) { spider.sink = .75 * ease(t / .4); turn(3, dt, face); } else if (t < down) { if (cross(up)) { b.on?.('jump', b.pos); b.away = true; } const k = (t - up) / .5; spider.sink *= Math.exp(-dt * 12); if (t < act.lock) { const s = 1 - Math.exp(-dt * 7); b.pos.x += dx * s; b.pos.z += dz * s; } b.aim.set(b.pos.x, 0, b.pos.z); b.pos.y = t < 1.7 ? Math.min(13, 13 * ease(k)) : 13 * (1 - ((t - 1.7) / (down - 1.7)) ** 2); marks.spot(b.aim, act.r, clamp((t - .85) / (down - .85), .02, 1), t > act.lock); silk.line(A.copy(b.pos).setY(b.pos.y + 1.6), B.copy(b.pos).setY(16), .03, 0, .9); if (cross(1.7)) b.on?.('fall', b.pos); }
      else { if (prev < down) { b.pos.y = 0; b.away = false; spider.sink = 1.0; b.aim.set(b.pos.x, 0, b.pos.z); b.on?.('pound', b.aim, 'Drop'); if (Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.r) hurt(act.power); } spider.sink += ((t < act.soft[1] ? .55 : 0) - spider.sink) * (1 - Math.exp(-dt * 6)); }
    } else if (n === 'Rush') {
      if (t < act.lock) { turn(3.4, dt, Math.atan2(dx + go.x * .25, dz + go.z * .25)); from.copy(b.pos); dash = clamp(far + 3.5, 5, act.len - 1.5); spider.pitch += (.12 - spider.pitch) * (1 - Math.exp(-dt * 8)); spider.sink = .4 * ease(t / .6); const s = Math.sin(t * 38) * .03; spider.roll = s; } else { slide(t, prev); spider.roll *= Math.exp(-dt * 12); spider.sink += ((t > act.hit[1] && t < act.soft[1] ? .5 : .15) - spider.sink) * (1 - Math.exp(-dt * 8)); if (t > act.hit[1]) spider.pitch *= Math.exp(-dt * 5); }
      if (t < wind && t > .1) marks.strip(from, b.yaw, act.half, act.len, t / wind, t > act.lock); if (cross(act.hit[0])) b.on?.('dash', b.pos); if (t > act.hit[0] && t < act.hit[1]) b.on?.('trample', b.pos, dt); sweep(t, prev); spider.jaw += ((t < act.hit[1] ? 1 : 0) - spider.jaw) * (1 - Math.exp(-dt * 10));
    } else if (n === 'Call') { const k = ease(t / .6) * (1 - ease((t - 1.3) / .5)); spider.pitch = -.5 * k; spider.jaw = k; for (const i of [0, 1]) { const l = spider.legs[i]; fwd(2.0, l.s * 1.9, 3.6 + .25 * Math.sin(t * 20 + i * 2), l.grab); l.w = k; } if (cross(.85)) b.on?.('call', b.pos, WEAVER.brood); }
    return t > act.end ? 'end' : '';
  }
  /** 次に出す技を、離れぐあいと体の姿で選ぶ */
  function choose(far) {
    let odds; if (!b.rage) odds = { Lash: far < 5.6 ? 5 : 0, Glide: far > 3 ? 4 : 1.5, Reel: far > 2.6 && far < 9 ? 3.2 : .5, Nest: 2.4 };
    else { odds = { Stab: far < 6.5 ? 5 : 0, Drop: 3, Rush: far > 4 ? 4 : 1.2, Spit: far > 3.2 ? 2.8 : 1, Call: broods > 2 ? 2.2 : 0 }; broods++; } odds[last] = (odds[last] ?? 0) * .25; odds[before] = (odds[before] ?? 0) * .7;
    let sum = 0; for (const k in odds) sum += odds[k]; let r = Math.random() * sum; for (const k in odds) if ((r -= odds[k]) < 0) return k; return b.rage ? 'Drop' : 'Glide';
  }

  b.update = (dt, at, limit) => {
    marks.clear(); if (b.state === 'off') return; if (dt > 0) { go.subVectors(at, was).divideScalar(dt).clampLength(0, 7).setY(0); was.copy(at); } hero.copy(at); silk.update(dt); b.t += dt; u.flash.value *= Math.exp(-dt * 13);
    const dx = at.x - b.pos.x, dz = at.z - b.pos.z, far = Math.hypot(dx, dz), face = Math.atan2(dx, dz), off = Math.abs(angleTo(b.yaw, face)), T = b.t, prev = T - dt, cue = x => prev < x && T >= x; b.heat += ((b.rage ? 1 : 0) - b.heat) * (1 - Math.exp(-dt * 3)); b.wide += ((b.rage ? 2.3 : 0) - b.wide) * (1 - Math.exp(-dt * 1.5)); if (b.state !== 'down' && b.state !== 'dead') b.poise = Math.min(WEAVER.poise, b.poise + WEAVER.mend * dt); b.mire = !b.calm && silk.sticky(at) ? WEAVER.mire : 1;
    b.slip = b.state === 'act' && (b.move === 'Glide' || b.move === 'Rush') && T * b.tempo > act.hit[0] - .05 && T * b.tempo < act.hit[1] + .05; let quick = 8; if (!b.rage || b.state === 'howl' && T < MORPH) { if (b.state !== 'act') { lady.twist *= Math.exp(-dt * 6); lady.lean *= Math.exp(-dt * 6); } } else { const k = Math.exp(-dt * 6); if (b.state !== 'act') { spider.pitch *= k; spider.roll *= k; spider.jaw *= k; } if (!['down', 'dead'].includes(b.state) && b.state !== 'act') spider.sink *= k; if (b.move !== 'Stab' && b.move !== 'Call' || b.state !== 'act') for (const l of spider.legs) l.w *= Math.exp(-dt * 9); }
    if (b.calm && b.state === 'act') { free(); if (b.pos.y > 0) b.pos.y = 0; b.away = false; stalk(9); } if (b.hold && b.move !== 'Bind') free();
    if (b.state === 'rise') {
      const k = ease(T / 2.1); b.pos.y = HANG * (1 - k); if (T < 2.3) silk.line(A.copy(b.pos).setY(b.pos.y + 2.2), B.set(b.pos.x, 16, b.pos.z), .022, 0, 1, .01); hands(mix(.2, .55, k), mix(1.72, 1.2, ease((T - 2.1) / .5)), .08, mix(.2, .55, k), mix(1.72, 1.2, ease((T - 2.1) / .5)), .08); lady.nod = mix(.45, 0, ease((T - 2.3) / .6)); if (cue(.15)) b.on?.('thread', b.pos); if (cue(1.5)) b.on?.('appear', b.pos); if (cue(2.1)) { b.pos.y = 0; b.on?.('land', b.pos); } for (let i = 0; i < 8; i++) if (T > 2.5) silk.line(lady.tip(i % 2, i % 4, A), B.set(A.x + (A.x - b.pos.x) * .5, 0, A.z + (A.z - b.pos.z) * .5), .010, .12, .7 * Math.min(1, (T - 2.5) * 2)); if (T > 3.7) { b.pos.y = 0; b.away = false; stalk(.4); }
    } else if (b.state === 'stalk') {
      rest -= dt; turn(b.rage ? 2.6 : 3.4, dt, face); const near = WEAVER.near[b.rage ? 1 : 0], v = far > near + .4 ? (far > near + 3 ? 4.4 : b.rage ? 3.2 : 2.5) : !b.rage && far < near - 1.1 ? -1.8 : 0, side = b.rage ? .7 : 1.25; if (!b.calm) { b.pos.x += (Math.sin(b.yaw) * v + Math.cos(b.yaw) * sway * side) * dt; b.pos.z += (Math.cos(b.yaw) * v - Math.sin(b.yaw) * sway * side) * dt; } if (!b.rage) { const w = Math.sin(body.clock * 1.5) * .05; hands(.42, 1.0 + w, .20, .42, 1.0 - w, .20); for (let i = 0; i < 8; i++) { lady.tip(i % 2, i % 4, A); silk.line(A, B.set(A.x + Math.sin(i * 2 + body.clock) * .12 - Math.sin(b.yaw) * .25, .05, A.z + Math.cos(i * 2 + body.clock) * .12 - Math.cos(b.yaw) * .25), .008, -.10, .5, .02); } }
      if (b.test /* 自動チェック用: 次に出す技の名前 */ && off < 1) { const n = b.test; b.test = ''; attack(n); } else if (rest <= 0 && off < .9 && !b.calm) attack(choose(far));
    } else if (b.state === 'act') { const t = T * b.tempo, next = perform(dt, t, (T - dt) * b.tempo, dx, dz, far, face); quick = 17; if (b.state === 'act' && next === 'end') stalk(); else if (b.state === 'act' && next) attack(next); }
    else if (b.state === 'down') { quick = 5; if (b.rage) { b.pos.y = Math.max(0, b.pos.y - 22 * dt); b.away = false; spider.sink += (.95 - spider.sink) * (1 - Math.exp(-dt * 9)); spider.pitch += (.10 - spider.pitch) * (1 - Math.exp(-dt * 7)); spider.roll += (.14 - spider.roll) * (1 - Math.exp(-dt * 5)); } else { lady.lift += (-.34 - lady.lift) * (1 - Math.exp(-dt * 8)); lady.lean = mix(lady.lean, .5, 1 - Math.exp(-dt * 8)); hands(.30, .72, .34, .30, .72, .34); } if (T > WEAVER.down) { b.poise = WEAVER.poise; if (!b.rage && b.hp <= b.max * WEAVER.rage) change(); else stalk(.2); } }
    else if (b.state === 'howl') { // 背中から脚が突き出し、糸につつまれて、土蜘蛛になる
      if (T < MORPH) { body.sprout(T / .9); const k = ease(T / .5), j = Math.sin(T * 46) * .035 * k; lady.lean = mix(.25, -.45, ease((T - .45) / .4)) + j; hands(.46 + j, mix(.98, 1.62, k), -.1, .46 - j, mix(.98, 1.62, k), -.1); lady.lift = .28 * k; quick = 14; for (let i = 0; i < 16; i++) { const w = i * .3927 + T * 1.5, r = mix(5.5, .5, ease(T / MORPH)); silk.line(A.set(b.pos.x + Math.sin(w) * r, .02, b.pos.z + Math.cos(w) * r), B.set(b.pos.x + Math.sin(w * 3) * .25, .7 + i * .09, b.pos.z + Math.cos(w * 3) * .25), .016, -.1 * k, k, .03); } if (cue(.35)) b.on?.('crackle', b.pos); }
      else { if (!body.beast) { beast(); u.flash.value = 1.4; b.on?.('howl', b.pos); } spider.size += (1 - spider.size) * (1 - Math.exp(-dt * 7)); const k = ease((T - MORPH) / .35) * (1 - ease((T - MORPH - 1.1) / .5)); spider.pitch = -.52 * k; spider.jaw = k; for (const i of [0, 1]) { const l = spider.legs[i]; fwd(2.0, l.s * 2.0, 3.7 + .2 * Math.sin(T * 22 + i), l.grab); l.w = k; } turn(2, dt, face); if (T > MORPH + 2) { spider.size = 1; stalk(.3); } }
    } else if (b.state === 'dead') {
      b.pos.y = Math.max(0, b.pos.y - 22 * dt); if (b.rage && body.beast) { const k = ease((T - .3) / 1.1); spider.curl = k; spider.sink = .82 * ease((T - .2) / .8); spider.roll = .22 * k + Math.sin(T * 30) * .03 * Math.max(0, 1 - T / 1.4); spider.jaw = k; if (cue(1.1)) b.on?.('kneel', b.pos); } else { lady.lift += (-.5 - lady.lift) * (1 - Math.exp(-dt * 3)); lady.lean = mix(lady.lean, .7, 1 - Math.exp(-dt * 3)); hands(.25, .6, .4, .25, .6, .4); if (cue(1.1)) b.on?.('kneel', b.pos); } const g = (T - 2.6) / 1.9; if (g > 0) { u.gone.value = Math.min(1, g); b.on?.('ash', b.pos, dt); } if (g >= 1) { b.hide(); return; }
    }
    if (!b.rage && b.state !== 'down' && b.state !== 'howl' && b.state !== 'dead') lady.lift += (.05 - lady.lift) * (1 - Math.exp(-dt * 7)); if (b.calm) { marks.clear(); silk.shots.length = 0; }
    const r = Math.hypot(b.pos.x, b.pos.z), edge = limit - (b.rage ? 2.2 : .5); if (r > edge) { b.pos.x *= edge / r; b.pos.z *= edge / r; } body.update(dt, b.yaw, quick); silk.flush();
  };
  spider.onStep = at => { if (b.state === 'stalk' || b.state === 'act') b.on?.('step', at); }; b.silk = silk; b.body = body; b.hide(); return b;
}
