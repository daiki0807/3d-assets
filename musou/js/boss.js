// 骸大将（むくろだいしょう）。群れのあとに出てくるボス。地面から現れる・近づく・斬る・崩れる・怒る・果てる、を受け持つ
import * as THREE from 'three';
import { createOni } from './oni.js';
import { FURY, createFury } from './fury.js';

// 技: 使う動き、向きと落とす場所を決める時刻、当たる時刻（はじめ, おわり）、終わり、威力、ふみこみ（時刻のはじめ, おわり, 距離）、予告の形（fan 扇の半径と片側の角度 / spot 円の半径と体からの距離）、soft ここから soft[1] までは刀が抜けない隙
export const ACTS = {
  Sweep: { lock: .80, hit: [.93, 1.13], end: 1.95, power: 15, step: [.84, 1.10, 1.3], fan: [4.3, 1.95] },
  Back: { lock: .44, hit: [.52, .70], end: 1.65, power: 13, step: [.44, .68, 1.2], fan: [4.3, 1.95] },
  Cleave: { lock: .98, hit: [1.20, 1.26], end: 2.75, power: 21, step: [1.05, 1.20, 1.1], spot: [2.1, 2.8], soft: [1.26, 2.3], wave: true },
  Vault: { lock: .56, hit: [1.20, 1.26], end: 2.5, power: 19, step: [.56, 1.20, 0], spot: [3.1, 2.35], soft: [1.26, 2.1], air: [.60, 1.12] },
  ...FURY,  // 怒ったあとだけの技（fury.js）
};
// 体力、体勢（削りきると崩れる）、体勢がもどる速さ（毎秒）、崩れている時間、怒る体力の割合、隙への威力の倍率、鬼火の波（幅の片側・長さ・速さ・威力）
export const BOSS = { name: '骸大将', kana: 'むくろだいしょう', wild: '骸鬼' /* 怒った姿の名前 */, wildKana: 'むくろおに', hp: 140, poise: 20, mend: .9, down: 3.2, rage: .5, weak: 1.5, wave: { half: .75, len: 11, speed: 15, power: 12 }, near: 3.9 };
const ONCE = new Set(['Sweep', 'Back', 'Cleave', 'Vault', 'Howl', 'Break', 'Rise', 'Death', 'Flurry', 'Grab', 'Crush']), angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a)), clamp = THREE.MathUtils.clamp;
/** 大太刀の握りと向き（体の座標）。flame.js に渡して鬼火をまとわせる */
export const BLADE = { bone: 'HandR', grip: new THREE.Vector3(.326, 1.403, -.020), blade: new THREE.Vector3(0, .063, 1).normalize(), root: .32, tip: 2.57, size: 1.9, ghost: true, wave: false };

/** 地面の赤い予告。円・扇・帯の3つの形 */
export function createMarks(scene, n = 6) {
  const list = Array.from({ length: n }, () => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 0 }, fix: { value: 0 }, kind: { value: 0 }, arc: { value: 1 }, size: { value: new THREE.Vector2(1, 1) } },
    vertexShader: 'varying vec2 p; void main() { p = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec2 p; uniform float k, fix, kind, arc; uniform vec2 size;
      void main() { float d = length(p), in_, grow, t = clamp(k, 0., 1.);
        if (kind < .5) { in_ = (1. - d) * size.x; grow = d; }
        else if (kind < 1.5) { float a = abs(atan(p.x, p.y)); in_ = min((1. - d) * size.x, (arc - a) * d * size.x); grow = d; }
        else { in_ = min((1. - abs(p.x)) * size.x, (1. - abs(p.y)) * size.y); grow = (p.y + 1.) * .5; }
        if (in_ < 0.) discard; float rim = smoothstep(0., .02, in_) * (1. - smoothstep(.06, .10, in_)), fill = 1. - smoothstep(t - .03, t, grow), edge = smoothstep(t - .14, t, grow) * fill;
        float a = rim * .95 + fill * (.18 + .18 * fix) + edge * .35 + .07; gl_FragColor = vec4(mix(vec3(1., .10, .03), vec3(1., .45, .12), fix * rim), a * min(1., k * 6.)); }` })); m.visible = false; m.renderOrder = 2; m.frustumCulled = false; scene.add(m); return m; });
  let used = 0; const put = (kind, x, z, yaw, w, h, k, fix, arc = 1) => { const m = list[used++]; if (!m) return; const u = m.material.uniforms; m.visible = true; m.position.set(x, .036 + used * .001, z); m.rotation.y = yaw; m.scale.set(w, 1, h); u.kind.value = kind; u.size.value.set(w, h); u.k.value = k; u.fix.value = fix ? 1 : 0; u.arc.value = arc; };
  return { clear() { used = 0; for (const m of list) m.visible = false; }, spot: (at, r, k, fix) => put(0, at.x, at.z, 0, r, r, k, fix), fan: (at, yaw, r, arc, k, fix) => put(1, at.x, at.z, yaw, r, r, k, fix, arc), strip: (at, yaw, half, len, k, fix) => put(2, at.x + Math.sin(yaw) * len / 2, at.z + Math.cos(yaw) * len / 2, yaw, half, len / 2, k, fix) };
}

/** burnable は horde.js の、光る・燃えて消える材質 */
export function createBoss(scene, gltf, burnable) {
  const root = gltf.scene, mixer = new THREE.AnimationMixer(root), acts = {}, marks = createMarks(scene); let u; root.visible = false; scene.add(root);
  root.traverse(o => { if (o.isMesh) { o.material = burnable(o.material, u); u = o.material.userData.u; o.frustumCulled = false; o.castShadow = true; } });
  for (const c of gltf.animations) { const a = acts[c.name] = mixer.clipAction(c); if (ONCE.has(c.name)) { a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; } }
  const b = { boss: true, kind: 'boss', spec: BOSS, k: { r: .85, reach: 3, high: 1.95 }, root, pos: root.position, vel: new THREE.Vector3(), yaw: 0, state: 'off', t: 0, hp: 0, max: BOSS.hp, poise: 0, u, aim: new THREE.Vector3(), power: 0, guarded: false, rage: false, heat: 0, tempo: 1 /* 技の速さ */, pause: 1 /* 技と技の間の長さ */, life: 1 /* 体力の倍率 */, calm: false /* 勝負がついたあと。もう斬ってこない */, waves: [], away: false, now: null,
    on: null /* (何が起きたか, 場所) */, onBite: null, onGrab: null /* つかめたら true を返す */, hold: null /* つかんでいる相手の場所と、ふりほどいた回数 */, flame: null };
  const oni = b.oni = createOni(scene, root, u); let act = null, rate = 1, rest = 0, last = '', done = false, from = new THREE.Vector3(), swung = false, gait = ''; const go = new THREE.Vector3(), was = new THREE.Vector3(), spot = new THREE.Vector3();
  const play = (n, fade = .14, speed = 1) => { const a = acts[n], p = acts[b.now]; a.timeScale = speed; if (b.now === n && !ONCE.has(n)) return; a.reset(); a.timeScale = speed; a.play(); if (p && p !== a) a.crossFadeFrom(p, fade); b.now = n; };
  const enter = (s, n, fade, speed) => { b.state = s; b.t = 0; u.warn.value = 0; if (n) play(n, fade, speed); };
  const ahead = (d, out) => out.set(b.pos.x + Math.sin(b.yaw) * d, 0, b.pos.z + Math.cos(b.yaw) * d);
  function attack(n) { act = ACTS[n]; rate = (b.rage && !act.fury ? n === 'Back' ? 1.05 : 1.16 : 1) * b.tempo; enter('act', n, n === 'Back' || n === 'Crush' ? .05 : .16, rate); b.move = last = n; done = swung = false; from.copy(b.pos); if (act.fury) fury.start(); b.on?.('ready', b.pos, n); }
  function stalk(wait) { act = null; b.move = ''; gait = ''; enter('stalk', 'Idle', .25); rest = (wait ?? (b.rage ? .35 + Math.random() * .5 : .8 + Math.random() * .7)) * b.pause; }

  /** at に現れる。face の方を向く */
  b.rise = (at, face) => { b.pos.set(at.x, 0, at.z); b.yaw = Math.atan2(face.x - at.x, face.z - at.z); root.rotation.y = b.yaw; b.hp = b.max = Math.round(BOSS.hp * b.life); b.poise = BOSS.poise; b.rage = b.calm = false; oni.reset(); fury.reset(); b.heat = 0; b.waves.length = 0; u.gone.value = u.flash.value = u.ward.value = 0; last = ''; mixer.stopAllAction(); b.now = null; root.visible = true; b.away = true; enter('rise', 'Rise', 0); b.on?.('rise', b.pos); };
  b.hide = () => { b.state = 'off'; oni.hide(); fury.reset(); root.visible = false; b.away = true; b.waves.length = 0; marks.clear(); if (b.flame) b.flame.burn = false; };
  /** 斬られた。horde.strike から呼ばれる。倒したら true */
  b.strike = (power, way, due) => {
    if (due && b.away && b.state === 'act') { b.hp = Math.max(1, b.hp - power); u.flash.value = .8; return false; }  // 見切りの間にためた傷は、跳んでいる間でも消さない
    if (b.away || b.state === 'off' || b.state === 'dead') return false; const open = b.state === 'down' || b.state === 'act' && act.soft && b.t * rate > act.soft[0] && b.t * rate < act.soft[1], howl = b.state === 'howl';
    b.hp -= power * (open ? BOSS.weak : howl ? .4 : 1); u.flash.value = .8; b.open = open;
    if (b.hp <= 0) { b.hp = 0; b.waves.length = 0; marks.clear(); enter('dead', 'Death', .06); b.on?.('dead', b.pos); return true; }
    if (!b.rage && b.hp <= b.max * BOSS.rage && b.state !== 'down') { b.rage = true; b.poise = BOSS.poise; b.waves.length = 0; act = null; enter('howl', 'Howl', .1); fury.debut = ['Flurry', 'Grab']; return false; }
    if (b.state !== 'down' && !howl) { b.poise -= power * (way === 'break' ? 4 : way === 'pierce' ? 1.3 : 1) * (open ? 1.6 : 1); if (b.poise <= 0) { b.poise = 0; act = null; enter('down', 'Break', .05); b.on?.('break', b.pos); } }
    return false;
  };
  const hurt = (power, sure) => { b.power = power; b.onBite?.(b, sure); }, fury = createFury(b, marks, hurt);  // sure: つかまれていて、よけられない傷

  /** いちばん早くとどく攻撃まで、あと何秒か。今の場所に当たる攻撃がなければ 9（見切りの判定に使う） */
  b.danger = hero => {
    let soon = 9; const see = (s, hit) => { if (hit && s > 0 && s < soon) soon = s; }; if (b.calm || b.state === 'off' || b.state === 'dead') return soon;
    for (const w of b.waves) { const x = hero.x - w.at.x, z = hero.z - w.at.z, l = x * Math.sin(w.yaw) + z * Math.cos(w.yaw); if (!w.done) see((l - w.d) / BOSS.wave.speed, l < BOSS.wave.len && Math.abs(x * Math.cos(w.yaw) - z * Math.sin(w.yaw)) < BOSS.wave.half + .35); }
    if (b.state !== 'act') return soon; const t = b.t * rate; if (act.fury) { fury.danger(b.move, act, t, hero, (s, hit) => see(s / rate, hit)); return soon; }
    const dx = hero.x - b.pos.x, dz = hero.z - b.pos.z; see((act.hit[0] - t) / rate, act.fan ? Math.hypot(dx, dz) < act.fan[0] + 1 && Math.abs(angleTo(b.yaw, Math.atan2(dx, dz))) < act.fan[1] + .1 : Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.spot[0] + .35); return soon;
  };
  b.update = (dt, hero, limit) => {
    marks.clear(); if (b.state === 'off') return; if (dt > 0) { go.subVectors(hero, was).divideScalar(dt).clampLength(0, 7); was.copy(hero); }
    b.t += dt; const before = (b.t - dt) * rate, t = b.t * rate; u.flash.value *= Math.exp(-dt * 13); const dx = hero.x - b.pos.x, dz = hero.z - b.pos.z, far = Math.hypot(dx, dz), face = Math.atan2(dx, dz), off = Math.abs(angleTo(b.yaw, face)), turn = (s, to = face) => { b.yaw += clamp(angleTo(b.yaw, to), -s * dt, s * dt); }, cross = x => before < x && t >= x;
    b.heat += ((b.rage ? 1 : 0) - b.heat) * (1 - Math.exp(-dt * 3)); if (b.state !== 'down' && b.state !== 'dead') b.poise = Math.min(BOSS.poise, b.poise + BOSS.mend * dt);
    const T = b.t; if (b.hold && (b.calm || b.state !== 'act' || b.move !== 'Crush')) fury.release(); if (b.state !== 'act' || !act?.fury) fury.rest(dt);
    if (b.state === 'rise') { for (const [at, n] of [[.18, 'pierce'], [1.45, 'climb'], [3.62, 'swing']]) if (T - dt < at && T >= at) b.on?.(n, b.pos, 'Sweep'); if (T > 4.35) { b.away = false; stalk(.5); } }
    else if (b.state === 'stalk') {
      rest -= dt; turn(b.rage ? 3 : 2.3); const want = far > BOSS.near + 2.4 ? 'Run' : far > BOSS.near - .5 ? 'Walk' : 'Idle'; if (gait !== want && (gait !== 'Run' || far < BOSS.near + .6 || want === 'Idle')) gait = want;
      const v = (gait === 'Run' ? 4.3 : gait === 'Walk' ? 1.9 : 0) * (b.rage ? 1.12 : 1); play(gait || 'Idle', .22, gait === 'Run' ? .84 : gait === 'Walk' ? .93 : 1); b.pos.x += Math.sin(b.yaw) * v * dt; b.pos.z += Math.cos(b.yaw) * v * dt;
      if (b.test /* 自動チェック用: 次に出す技の名前 */ && off < 1) { const n = b.test; b.test = ''; attack(n); }
      else if (rest <= 0 && off < 1 && !b.calm) { const odds = far < 4.3 ? { Sweep: 5, Cleave: 3, Vault: far > 2.6 ? 2 : 1.3 } : far < 9.5 ? { Cleave: far < 7.5 ? 3 : 0, Vault: 4, Sweep: 0 } : {}; if (b.rage) { if (far < 7) odds.Flurry = 4; if (far > 1.8 && far < 6.5) odds.Grab = 3; } if (b.rage && fury.debut.length && far < 6.5) for (const n in odds) if (n !== fury.debut[0]) delete odds[n]; if (b.rage && far < 6.5 && fury.debut.length) odds[fury.debut.shift()] = 1; if (odds[last]) odds[last] *= .35; let s = Object.values(odds).reduce((a, x) => a + x, 0) * Math.random(); for (const [n, x] of Object.entries(odds)) if ((s -= x) < 0) { attack(n); break; } }
    }
    else if (b.state === 'act' && act.fury) { const next = fury.update(dt, b.move, act, t, before, hero, go, turn); if (next === 'end') stalk(b.move === 'Flurry' ? undefined : .9); else if (next) attack(next); }
    else if (b.state === 'act') {
      const n = b.move, [s0, s1, len] = act.step; if (t < act.lock) { const lead = n === 'Vault' ? .55 * (1.2 - t) : 0; turn(t < act.lock * .7 ? 5 : 2.6, Math.atan2(dx + go.x * lead, dz + go.z * lead)); }
      // ふみこみ。跳び斬りは、ねらった場所の手前へ降りる
      if (t < act.lock) { from.copy(b.pos); b.dash = n === 'Vault' ? clamp(Math.hypot(dx + go.x * .35, dz + go.z * .35) - act.spot[1], 0, 7.5) : Math.min(len, Math.max(0, far - 1.3)); } else { const f = x => { x = clamp((x - s0) / (s1 - s0), 0, 1); return n === 'Vault' ? x : x * x * (3 - 2 * x); }, d = b.dash * (f(t) - f(before)); b.pos.x += Math.sin(b.yaw) * d; b.pos.z += Math.cos(b.yaw) * d; }
      b.away = !!act.air && t > act.air[0] && t < act.air[1]; const k = t / act.hit[0], fix = t > act.lock; u.warn.value = t < act.hit[0] ? .06 + .26 * Math.abs(Math.sin(T * 10)) : Math.max(0, u.warn.value - dt * 4);
      if (t < act.hit[0] && t > .12) { spot.set(from.x + Math.sin(b.yaw) * b.dash, 0, from.z + Math.cos(b.yaw) * b.dash); if (act.fan) marks.fan(spot, b.yaw, act.fan[0], act.fan[1], k, fix); else { b.aim.set(spot.x + Math.sin(b.yaw) * act.spot[1], 0, spot.z + Math.cos(b.yaw) * act.spot[1]); marks.spot(b.aim, act.spot[0], k, fix); if (act.wave) for (const a of b.rage ? [-.55, 0, .55] : [0]) marks.strip(b.aim, b.yaw + a, BOSS.wave.half, BOSS.wave.len, k, fix); } }
      if (!swung && t > act.hit[0] - .1) { swung = true; b.on?.(n === 'Vault' ? 'fall' : 'swing', b.pos, n); } if (act.air && cross(act.air[0])) b.on?.('jump', b.pos);
      if (act.spot && cross(act.hit[0])) { ahead(act.spot[1], b.aim); b.on?.('pound', b.aim, n); if (act.wave) for (const a of b.rage ? [-.55, 0, .55] : [0]) b.waves.push({ at: b.aim.clone(), yaw: b.yaw + a, d: 0, done: false }); }
      if (!done && t >= act.hit[0] && before <= act.hit[1]) { const near = act.fan ? far < act.fan[0] && off < act.fan[1] : Math.hypot(hero.x - b.aim.x, hero.z - b.aim.z) < act.spot[0]; if (near) { done = true; hurt(act.power); } }
      if (n === 'Sweep' && b.rage && t > 1.3) attack('Back'); else if (t > act.end) stalk();
    }
    else if (b.state === 'down') { if (T > BOSS.down) { b.poise = BOSS.poise; if (!b.rage && b.hp <= b.max * BOSS.rage) { b.rage = true; enter('howl', 'Howl', .15); fury.debut = ['Flurry', 'Grab']; } else stalk(.2); } }
    else if (b.state === 'howl') { turn(2); if (T - dt < .66 && T >= .66) b.on?.('howl', b.pos); if (T > 2.2) stalk(.3); }
    else if (b.state === 'dead') { if (T - dt < 1.45 && T >= 1.45) b.on?.('kneel', b.pos); const g = (T - 3.4) / 1.6; if (g > 0) { u.gone.value = Math.min(1, g); b.on?.('ash', b.pos, dt); } if (g >= 1) b.hide(); }
    if (b.calm) { marks.clear(); b.waves.length = 0; }
    // 地面を走る鬼火の波
    for (const w of b.waves) { const s = w.d; w.d += BOSS.wave.speed * dt; marks.strip(w.at, w.yaw, BOSS.wave.half, BOSS.wave.len, 1, true); b.on?.('wave', w, s); const x = hero.x - w.at.x, z = hero.z - w.at.z, l = x * Math.sin(w.yaw) + z * Math.cos(w.yaw), side = Math.abs(x * Math.cos(w.yaw) - z * Math.sin(w.yaw)); if (!w.done && side < BOSS.wave.half + .2 && l > s - .7 && l < w.d && l < BOSS.wave.len) { w.done = true; hurt(BOSS.wave.power); } } b.waves = b.waves.filter(w => w.d < BOSS.wave.len);
    const r = Math.hypot(b.pos.x, b.pos.z); if (r > limit - .5) { b.pos.x *= (limit - .5) / r; b.pos.z *= (limit - .5) / r; } root.rotation.y = b.yaw; mixer.update(dt); oni.update(dt, b, b.state === 'act' ? act : null, b.t * rate);
  };
  b.hide(); return b;
}
