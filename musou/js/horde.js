// ゾンビの群れ。体を使い回し、出てくる・追う・襲う・斬られる・火の粉になって消える、を受け持つ
import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

// 種類: 体力、移動（動き・速さの倍率・秒速）、体の半径、襲う距離、攻撃力、当たる時刻、襲う動きの速さ、群れの中の割合、leap 飛びかかりの攻撃力（書いた種類だけが飛ぶ）、smash 大振りの攻撃力（書いた種類だけが構えと大振りを使う）、deep 地の底の古寺での割合（なければ share と同じ）、high 火花の高さ、brow 目の高さ
export const KINDS = {
  walker: { hp: 2, gait: 'Walk', rate: 2.6, speed: 1.15, r: .36, reach: 1.45, power: 5, at: .46, pace: 1, share: 12 },
  runner: { hp: 2, gait: 'Run', rate: .9, speed: 3.1, r: .36, reach: 1.5, power: 4, at: .46, pace: 1.1, share: 8, leap: 9 },
  drifter: { hp: 1, gait: 'Walk', rate: 3.4, speed: .85, r: .33, reach: 1.4, power: 4, at: .46, pace: .9, share: 8 },
  brute: { hp: 12, gait: 'Walk', rate: 1.6, speed: .87, r: .62, reach: 2.2, power: 14, at: 1.0, pace: .95, share: 3, smash: 22, high: 1.4 },
  spider: { hp: 1, gait: 'Walk', rate: 1.35, speed: 2.5, r: .42, reach: 1.3, power: 4, at: .36, pace: 1, share: 0, deep: 15, leap: 7, high: .45, brow: .5 },  // 子蜘蛛（brood.js）。地の底の古寺だけに出る
};
// 飛びかかり: 始める距離、向きを決めて飛ぶ時刻、落ちる時刻、起き上がる時刻、いちどに飛べる数、こちらの動く先を読む強さ
export const LEAP = { near: 2.8, far: 6.2, go: .45, land: .98, end: 2.7, most: 2, lead: .6 };
// 構え: 続ける時間、これだけはじいたら大振りで返す、正面とみなす角度（片側）、向きを変える速さ。正面からの攻撃ははじく。打ち上げ斬りで崩れる
const GUARD = { time: 2.6, hits: 3, arc: 1.25, turn: 1.3 };
// 大振り: 始める距離、向きと落とす場所を決める時刻、地面をたたく時刻、こぶしが抜ける時刻、終わり、当たる半径、体から落とす場所までの距離、ふみこめる距離、いちどに出せる数
export const SMASH = { far: 4.6, lock: .98, hit: 1.22, free: 2.15, end: 2.75, r: 2.3, ahead: 1.25, step: 2.3, most: 2 };
const BREAK = 1.9, WEAK = 1.5;  // 崩れている時間、隙と背中への威力の倍率
// 玉突き: ふき飛んだ敵がほかの敵を巻きこむ。これより速く飛んでいる間、1体が巻きこむ数、つながる段数、威力、押す速さ
const BUMP = { fast: 4.6, most: 2, deep: 2, power: 1, push: 6.5 };
const ONCE = new Set(['Attack', 'Leap', 'Smash', 'Break', 'Hit', 'Blow', 'DeathBack', 'DeathFront', 'GetUp', 'Rise']), pick = a => a[Math.random() * a.length | 0], angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

/** 斬られた光り方と、ふちから燃えて消える表現を材質に足す */
const cool = { value: 0 };  // 光り方の色: 0 炎、1 青緑（HAYATE の矢）、2 紫（AETHER の槍）
export function burnable(base, same /* 別の姿と、光り方・燃え方をそろえるときの値 */) {
  const m = base.clone(), u = same ?? { flash: { value: 0 }, gone: { value: 0 }, warn: { value: 0 }, ward: { value: 0 }, gold: { value: 0 } /* 賞金首（events.js） */, cool }; m.userData.u = u;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uFlash: u.flash, uGone: u.gone, uWarn: u.warn, uWard: u.ward, uGold: u.gold, uCool: cool });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vBody;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBody = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vBody; uniform float uFlash, uGone, uWarn, uWard, uGold, uCool;
      float h3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
      float n3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + 1.), f.x), f.y), f.z); }`)
      .replace('#include <dithering_fragment>', `#include <dithering_fragment>
      float near = length(vViewPosition); if (near < 3.4 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > smoothstep(1.6, 3.4, near)) discard;  // カメラの手前にいる体は透かす
      if (uGone > 0.) { float k = n3(vBody * 9.) * .65 + n3(vBody * 27.) * .35 - uGone * 1.15 + .1; if (k < 0.) discard; float e = 1. - smoothstep(0., .13, k); gl_FragColor.rgb = mix(gl_FragColor.rgb * (1. - uGone * .7), mix(mix(mix(vec3(.9, .16, .02), vec3(1., .78, .3), e), mix(vec3(.02, .36, .8), vec3(.55, 1., 1.), e), min(uCool, 1.)), mix(vec3(.30, .06, .85), vec3(.84, .66, 1.), e), max(uCool - 1., 0.)), e); }
      gl_FragColor.rgb = mix(gl_FragColor.rgb, mix(mix(vec3(1., .72, .38), vec3(.45, .95, 1.), min(uCool, 1.)), vec3(.76, .58, 1.), max(uCool - 1., 0.)), uFlash * .55);
      float rim = 1. - abs(dot(normalize(normal), normalize(vViewPosition))); gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1., .07, .02), uWarn * (.28 + .72 * rim * rim)); gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1., .66, .16) * (dot(gl_FragColor.rgb, vec3(.5, .8, .3)) + .10) + vec3(1., .74, .26) * rim * rim * .9, uGold); gl_FragColor.rgb += vec3(.62, .78, 1.) * uWard * rim * rim;`);
  };
  m.customProgramCacheKey = () => 'zombie-burn'; return m;
}

export function createHorde(scene, models, blobs) {
  const all = [], spare = [], h = { all, alive: 0, most: 5 /* いちどに襲ってくる数 */, pace: 1 /* 次に大技を出すまでの間（大きいほど長い） */, attackers: 0, leapers: 0, smashers: 0, pass: false, cool, onLeap: null, onBrute: null, boost: null /* 札: 威力を変える */, onKill: null /* 札: 倒したとき */, still: false /* 見切り（flow.js）の間。斬った敵は宙で止まり、傷がたまる */, held: [] /* 止めている敵 */, onBump: null /* 玉突き */ }, was = new THREE.Vector3(), go = new THREE.Vector3(), d = new THREE.Vector3();
  function make(kind) {
    const k = KINDS[kind], src = models[kind], root = clone(src.scene), mixer = new THREE.AnimationMixer(root), acts = {}; let u; root.visible = false; scene.add(root);
    root.traverse(o => { if (o.isMesh) { o.material = burnable(o.material); u = o.material.userData.u; o.frustumCulled = false; o.castShadow = true; } });
    for (const c of src.animations) { const a = acts[c.name] = mixer.clipAction(c); if (ONCE.has(c.name)) { a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; } }
    return { kind, k, root, mixer, acts, u, pos: root.position, vel: new THREE.Vector3(), up: 0, hang: 0, yaw: 0, state: 'off', t: 0, hp: 0, now: null, wait: Math.random() * 2, hitDone: false, pace: .88 + Math.random() * .25, side: Math.random() < .5 ? -1 : 1, poise: 0, power: k.power, rest: 0, dash: 0, guarded: false, blocks: 0, aim: new THREE.Vector3() };
  }
  function play(z, n, fade = .12, rate = 1) { const a = z.acts[n], p = z.acts[z.now]; if (z.now === n && !ONCE.has(n)) return; a.reset(); a.timeScale = rate; if (!ONCE.has(n)) a.time = Math.random() * a.getClip().duration; if (n === 'Blow' && z.pos.y > .5) a.time = .35; a.play(); if (p && p !== a) a.crossFadeFrom(p, fade); z.now = n; }
  const enter = (z, s) => { if (z.state === 'attack' && s !== 'attack') h.attackers--; if (s === 'attack' && z.state !== 'attack') h.attackers++; if (z.state === 'leap' && s !== 'leap') { h.leapers--; z.u.warn.value = 0; } if (s === 'leap' && z.state !== 'leap') h.leapers++; if (z.state === 'smash' && s !== 'smash') { h.smashers--; z.u.warn.value = 0; } if (s === 'smash' && z.state !== 'smash') h.smashers++; if (s !== 'guard') z.u.ward.value = 0; z.state = s; z.t = 0; };
  const smash = z => { enter(z, 'smash'); play(z, 'Smash', .14); h.onBrute?.(z, 'smash'); };
  const low = z => !z.boss && z.state === 'down' || z.away || z.state === 'leap' && z.t > LEAP.go, ready = z => z.state !== 'off' && z.state !== 'dead';

  /** n体を用意する。作った体は捨てずに使い回す */
  h.fill = (n, deep) => { h.thaw(); const order = [], part = k => deep ? k.deep ?? k.share : k.share, sum = Object.values(KINDS).reduce((a, k) => a + part(k), 0); for (const [name, k] of Object.entries(KINDS)) for (let i = 0; i < Math.round(part(k) / sum * n); i++) order.push(name); for (const z of all) if (!z.boss) { z.state = 'off'; z.root.visible = false; z.mixer.stopAllAction(); } spare.push(...all.splice(0).filter(z => !z.boss)); for (const name of order) { const i = spare.findIndex(z => z.kind === name); all.push(i < 0 ? make(name) : spare.splice(i, 1)[0]); } h.attackers = h.leapers = h.smashers = 0; };
  /** ボスが出るときに、残りをまとめて燃やす（撃破数には入れない） */
  h.clear = at => { h.thaw(); for (const z of all) { if (z.boss || !ready(z)) continue; d.subVectors(z.pos, at).setY(0); if (d.lengthSq() > .01) d.normalize(); z.vel.copy(d).multiplyScalar(4); z.yaw = Math.atan2(-d.x, -d.z); z.hp = 0; z.up = 0; enter(z, 'dead'); play(z, 'DeathBack', .08, 1.4); } };
  h.spawn = (z, hero, limit, near = 4.5, far = 10) => {
    for (let i = 0; i < 20; i++) { const a = Math.random() * 6.283, r = near + Math.random() * (far - near); z.pos.set(hero.x + Math.sin(a) * r, 0, hero.z + Math.cos(a) * r); if (Math.hypot(z.pos.x, z.pos.z) < limit - .5) break; } if (Math.hypot(z.pos.x, z.pos.z) > limit) z.pos.setLength(limit - 1);
    z.hp = z.k.hp; z.rest = z.k.smash ? .3 + Math.random() * .9 : 1.5 + Math.random() * 4; z.u.warn.value = z.u.ward.value = z.u.gold.value = 0; z.gold = z.guarded = false; z.blocks = 0; z.wait = Math.random() * .5; z.poise = 0; z.yaw = Math.atan2(hero.x - z.pos.x, hero.z - z.pos.z); z.vel.set(0, 0, 0); z.up = z.hang = z.bumps = z.deep = 0; z.u.gone.value = z.u.flash.value = 0; z.root.visible = true; z.mixer.stopAllAction(); z.now = null; enter(z, 'rise'); play(z, 'Rise', 0, 1.7);
  };
  /** その場から消す（倒したことにはしない） */
  h.vanish = z => { if (z.held) loosen(z); z.root.visible = false; enter(z, 'off'); };
  /** 宙にいる敵を、生死をとわず地面へたたき落とす */
  h.smash = (at, r) => { for (const z of all) if (z.state !== 'off' && !z.held && z.pos.y > .3 && Math.hypot(z.pos.x - at.x, z.pos.z - at.z) < r) { z.up = -11; z.hang = 0; } };
  /** at のまわり reach の中にいる敵を浮かせ、near の輪まで引き寄せる（毎コマ呼ぶ。傷はつかない）。大型は重いので、地面を引きずられる */
  h.draw = (at, reach, near, high, dt) => { for (const z of all) { if (z.boss || z.held || !ready(z) || z.state === 'rise' && z.t < .6) continue; d.subVectors(at, z.pos).setY(0); const far = d.length(); if (far > reach) continue; d.divideScalar(far || 1); const big = z.kind === 'brute', v = THREE.MathUtils.clamp((far - near) * 4.5, -4, 11) * (big ? .3 : 1); if (big) { z.pos.addScaledVector(d, v * dt); continue; } if (z.state !== 'down' || z.now !== 'Blow') { enter(z, 'down'); play(z, 'Blow', .2, .8); } z.vel.lerp(d.multiplyScalar(v), 1 - Math.exp(-dt * 12)); z.hang = 0; z.up = (high * (.7 + .5 * (z.pace - .88) / .25) - z.pos.y) * 7; } };
  /** 見切りの間に斬った敵を、その場で止める。傷はためておき、時がもどってから次に strike したときに、まとめて入る */
  function hold(z, from, power, lift) {
    let o = z.held; if (!o) { o = z.held = { n: 0, power: 0, up: z.pos.y, t: 0 }; h.held.push(z); if (!z.boss) enter(z, 'hit'); } o.n++; o.t = 0; o.power += power; z.guarded = false; z.u.flash.value = 1; z.u.ward.value = Math.min(1.7, .5 + o.n * .2); if (z.boss) return false;
    const big = z.kind === 'brute'; o.up = Math.max(o.up, Math.min(big ? .3 : 1.7, o.up + (lift > 2 ? .7 : .2) * (big ? .3 : 1))); z.yaw = Math.atan2(from.x - z.pos.x, from.z - z.pos.z); play(z, 'Hit', .03); z.mixer.update(.06 + Math.random() * .09); return false;
  }
  const loosen = z => { const o = z.held; z.held = null; h.held.splice(h.held.indexOf(z), 1); z.u.ward.value = 0; z.root.rotation.x = z.root.rotation.z = 0; return o.power; };
  /** 止めていた敵を、傷を入れずにはなす（勝負の切りかわり） */
  h.thaw = () => { h.still = false; while (h.held.length) { const z = h.held[0]; loosen(z); if (!z.boss && z.state === 'hit') { z.up = 0; z.vel.set(0, 0, 0); } } };
  /** 斬る。power 威力、blow ふき飛ばす、swirl 左回りに巻きこむ強さ、lift 打ち上げる速さ、hang 頂点でとどまる秒数、
   *  way 構えた大型への効き方（'' はじかれる / 'break' 構えを崩す / 'pierce' 構えを無視する）。倒したら true。はじかれたら z.guarded が true になる */
  h.strike = (z, from, power, push, blow, swirl = 0, lift = 0, hang = 0, way = '') => {
    if (h.still) return hold(z, from, power, lift); const due = !!z.held; if (due) power += loosen(z) * 1.5; z.deep = 0;
    if (h.boost) power = h.boost(power); if (z.boss) { z.guarded = false; return z.strike(power, way, due); }
    const turned = Math.abs(angleTo(z.yaw, Math.atan2(from.x - z.pos.x, from.z - z.pos.z))), front = turned < GUARD.arc; z.guarded = z.state === 'guard' && front && way === '';
    if (z.guarded) { z.blocks++; z.u.ward.value = 2.2; d.subVectors(z.pos, from).setY(0).normalize(); z.vel.copy(d).multiplyScalar(.9); h.onBrute?.(z, 'block'); return false; }
    const open = z.state === 'break' || z.state === 'smash' && z.t > SMASH.hit || z.state === 'guard' && !front; if (open) power *= WEAK; const keep = z.state === 'break' || z.state === 'smash' || z.state === 'guard';
    d.subVectors(z.pos, from).setY(0); d.set(d.x + d.z * swirl, 0, d.z - d.x * swirl); if (d.lengthSq() < .01) d.set(Math.random() - .5, 0, Math.random() - .5); d.normalize(); z.hp -= power; z.u.flash.value = 1; const big = z.kind === 'brute', dead = z.hp <= 0; z.up = big && !dead ? 0 : lift * (big ? .6 : 1); z.hang = hang; blow ||= z.state === 'leap';  // 飛んでいる相手は撃ち落とす
    if (!keep || dead) z.yaw = Math.atan2(-d.x, -d.z); z.vel.copy(d).multiplyScalar(push * (big ? .3 : 1) * (.8 + Math.random() * .4));
    if (dead) { h.onKill?.(z); enter(z, 'dead'); const fly = blow || Math.random() < .35; if (fly) { z.vel.multiplyScalar(big ? 2 : 1.15); if (blow && !lift) z.up = big ? 1.6 : 2.6 + Math.random() * 2.2; } z.bumps = 0; play(z, fly ? 'Blow' : pick(['DeathBack', 'DeathBack', 'DeathFront']), .05, fly ? 1.05 : 1.35); return true; }
    if (big && z.state === 'guard' && way) { z.poise = 0; enter(z, 'break'); play(z, 'Break', .05); h.onBrute?.(z, 'break'); return false; }
    if (big && keep) return false;  // 大振りの途中と、崩れているあいだは、斬られてものけぞらない
    if (big) { z.poise += power; if (z.poise >= 4 && z.state !== 'rise') { z.poise = 0; enter(z, 'hit'); play(z, 'Hit', .05, .9); z.rest = Math.min(z.rest, .6); } return false; }
    if (blow || z.state === 'down') { z.bumps = 0; enter(z, 'down'); play(z, 'Blow', .05, 1.05); } else { enter(z, 'hit'); play(z, 'Hit', .04); } return false;
  };
  /** 気迫で、まわりの敵をのけぞらせて遠ざける（傷はつかない） */
  h.repel = (from, reach, push) => { for (const z of all) { if (z.boss || z.held || !ready(z) || z.state === 'rise' || z.state === 'down') continue; d.subVectors(z.pos, from).setY(0); const far = d.length(); if (far > reach) continue; d.divideScalar(far || 1); z.vel.copy(d).multiplyScalar(push * (1.25 - far / reach)); z.yaw = Math.atan2(-d.x, -d.z); enter(z, 'hit'); play(z, 'Hit', .06); } };
  h.update = (dt, hero, limit, onBite, onAsh) => {
    h.alive = 0; if (dt > 0) { go.subVectors(hero, was).divideScalar(dt).clampLength(0, 9); was.copy(hero); }
    for (const z of all) {
      if (z.boss) { z.update(dt, hero, limit); if (z.state !== 'off' && z.state !== 'dead') h.alive++; continue; }
      if (z.state === 'off') continue;
      if (z.held) { const o = z.held; h.alive++; o.t += dt; z.u.flash.value *= Math.exp(-dt * 9); z.pos.y += (o.up - z.pos.y) * (1 - Math.exp(-dt * 40)); const s = Math.exp(-o.t * 30) * .16 + .012; z.root.rotation.set(Math.sin(o.t * 400 + o.n) * s, z.yaw, Math.cos(o.t * 330 + o.n * 2) * s); continue; }  // 宙で止まり、斬られるたびにふるえる
      z.t += dt; z.u.flash.value *= Math.exp(-dt * 13); const k = z.k, dx = hero.x - z.pos.x, dz = hero.z - z.pos.z, far = Math.hypot(dx, dz), face = Math.atan2(dx, dz); if (z.state !== 'dead') h.alive++;
      const turn = s => { z.yaw += THREE.MathUtils.clamp(angleTo(z.yaw, face), -s * dt, s * dt); };
      if (z.state === 'rise') { if (z.t > 2.0) enter(z, 'chase'); }
      else if (z.state === 'chase') {
        turn(4); z.wait -= dt; z.rest -= dt; const close = k.reach * .8;
        if (far > close) { play(z, k.gait, .2, k.rate * z.pace); const w = far < 3.2 && h.attackers >= h.most ? .5 : 1, v = k.speed * z.pace * w * dt; z.pos.x += Math.sin(z.yaw) * v + Math.cos(z.yaw) * z.side * v * .25; z.pos.z += Math.cos(z.yaw) * v - Math.sin(z.yaw) * z.side * v * .25; } else play(z, 'Idle', .2);
        if (k.leap && z.rest <= 0 && far > LEAP.near && far < LEAP.far && h.leapers < LEAP.most && Math.abs(angleTo(z.yaw, face)) < .6) { enter(z, 'leap'); z.hitDone = false; z.dash = 0; play(z, 'Leap', .08); h.onLeap?.(z, 'ready'); }
        else if (k.smash && z.rest <= 0 && far < SMASH.far && Math.abs(angleTo(z.yaw, face)) < .7) { if (Math.random() < .55 || h.smashers >= SMASH.most) { enter(z, 'guard'); z.blocks = 0; play(z, 'Guard', .16); h.onBrute?.(z, 'guard'); } else smash(z); }
        else if (far < k.reach && z.wait <= 0 && h.attackers < h.most) { enter(z, 'attack'); z.hitDone = false; play(z, 'Attack', .1, k.pace); }
      } else if (z.state === 'attack') {
        const t = z.t * k.pace; if (t < k.at * .6) turn(3); if (!z.hitDone && t > k.at) { z.hitDone = true; z.power = k.power; if (far < k.reach + .25 && Math.abs(angleTo(z.yaw, face)) < .9) onBite(z); } if (t > z.acts.Attack.getClip().duration - .1) { enter(z, 'chase'); z.wait = .5 + Math.random() * 1.3; }
      } else if (z.state === 'leap') {
        const was = z.t - dt, air = LEAP.land - LEAP.go; z.u.warn.value = z.t < LEAP.go ? .25 + .75 * Math.abs(Math.sin(z.t * 15)) : Math.max(0, z.u.warn.value - dt * 3);
        // 着くころにいそうな所へ向ける。飛んだあとは曲がれない
        if (z.t < LEAP.go) { const x = dx + go.x * LEAP.lead * (LEAP.go - z.t + air * .8), w = dz + go.z * LEAP.lead * (LEAP.go - z.t + air * .8); z.yaw += THREE.MathUtils.clamp(angleTo(z.yaw, Math.atan2(x, w)), -6 * dt, 6 * dt); z.dash = THREE.MathUtils.clamp(Math.hypot(x, w) + .5, 2.6, 6.4) / air; }
        else { if (was < LEAP.go) h.onLeap?.(z, 'go'); const v = z.t < LEAP.land ? z.dash : z.dash * .45 * Math.exp(-(z.t - LEAP.land) * 7); z.pos.x += Math.sin(z.yaw) * v * dt; z.pos.z += Math.cos(z.yaw) * v * dt; if (was < LEAP.land && z.t >= LEAP.land) h.onLeap?.(z, 'land');
          if (!z.hitDone && z.t > LEAP.go + .05 && z.t < LEAP.land + .04 && Math.hypot(hero.x - z.pos.x - Math.sin(z.yaw) * .45, hero.z - z.pos.z - Math.cos(z.yaw) * .45) < .8) { z.hitDone = true; z.dash *= .35; z.power = k.leap; onBite(z); } }
        if (z.t > LEAP.end) { enter(z, 'chase'); z.rest = (4 + Math.random() * 4) * h.pace; z.wait = .4; }
      } else if (z.state === 'guard') {
        turn(GUARD.turn); const v = z.u.ward; v.value += (.55 - v.value) * (1 - Math.exp(-dt * 7));
        if (z.t > GUARD.time || z.blocks >= GUARD.hits && z.t > .5) { if (far < SMASH.far + .4 && h.smashers < SMASH.most) smash(z); else { enter(z, 'chase'); z.rest = 1 + Math.random() * 1.5; } }
      } else if (z.state === 'break') { if (z.t > BREAK) { enter(z, 'chase'); z.rest = 1.2 + Math.random() * 1.5; z.wait = .6; } }
      else if (z.state === 'smash') {
        const was = z.t - dt, u = z.u.warn; u.value = z.t < SMASH.hit ? .25 + .75 * Math.abs(Math.sin(z.t * 11)) : Math.max(0, u.value - dt * 4);
        if (z.t < SMASH.lock) { turn(2.6); z.dash = THREE.MathUtils.clamp(far - SMASH.ahead, 0, SMASH.step); z.aim.set(z.pos.x + Math.sin(z.yaw) * (z.dash + SMASH.ahead), 0, z.pos.z + Math.cos(z.yaw) * (z.dash + SMASH.ahead)); }
        else if (z.t < SMASH.hit) { const s = Math.min(1, dt / Math.max(SMASH.hit - was, dt)), x = z.aim.x - Math.sin(z.yaw) * SMASH.ahead - z.pos.x, w = z.aim.z - Math.cos(z.yaw) * SMASH.ahead - z.pos.z; z.pos.x += x * s; z.pos.z += w * s; }
        if (was < SMASH.hit && z.t >= SMASH.hit) { h.onBrute?.(z, 'pound'); if (Math.hypot(hero.x - z.aim.x, hero.z - z.aim.z) < SMASH.r) { z.power = k.smash; onBite(z); } }
        if (z.t > SMASH.end) { enter(z, 'chase'); z.rest = (1.6 + Math.random() * 2) * h.pace; z.wait = .8; }
      } else if (z.state === 'hit') { if (z.t > .5) enter(z, 'chase'); }
      else if (z.state === 'down') { if (z.now === 'Blow' && z.t > 1.5) { play(z, 'GetUp', .2, 1.5); } if (z.t > 2.95) enter(z, 'chase'); }
      else if (z.state === 'dead') { const g = (z.t - 1.05) / .85; if (g > 0) { z.u.gone.value = Math.min(1, g); onAsh(z, dt); } if (g >= 1) { z.root.visible = false; enter(z, 'off'); continue; } }
      if (z.vel.lengthSq() > .001) { z.pos.addScaledVector(z.vel, dt); z.vel.multiplyScalar(Math.exp(-dt * (z.now === 'Blow' ? 2.6 : 7))); }
      if (z.up || z.pos.y > 0) { z.pos.y += z.up * dt; if (z.up < 0 && z.hang > 0) { z.hang -= dt; z.up -= 1.5 * dt; } else z.up -= 15 * dt; if (z.state === 'down' || z.state === 'dead') z.t = Math.min(z.t, 1); if (z.pos.y <= 0) z.pos.y = z.up = 0; }
      z.root.rotation.y = z.yaw;
    }
    // 玉突き。ふき飛んだ体が、立っている敵をはね飛ばす
    if (!h.still) for (const a of all) {
      if (a.boss || a.now !== 'Blow' || a.bumps >= BUMP.most || (a.deep || 0) >= BUMP.deep || a.state !== 'down' && a.state !== 'dead' || a.pos.y > 1.9 || a.vel.lengthSq() < BUMP.fast ** 2) continue;
      for (const b of all) { if (b === a || b.boss || b.held || !ready(b) || b.state === 'down' || b.state === 'rise' || b.pos.y > 1.2) continue; const x = b.pos.x - a.pos.x, w = b.pos.z - a.pos.z; if (x * x + w * w > (a.k.r + b.k.r + .18) ** 2 || x * a.vel.x + w * a.vel.z < 0) continue; a.bumps++; const dead = h.strike(b, a.pos, BUMP.power, BUMP.push, true, 0, 2.5, 0, 'pierce'); b.deep = (a.deep || 0) + 1; a.vel.multiplyScalar(.72); h.onBump?.(a, b, dead); if (a.bumps >= BUMP.most) break; }
    }
    // 重ならないように押し合う
    for (let i = 0; i < all.length; i++) { const a = all[i]; if (!ready(a) || low(a) || a.held && !a.boss) continue; for (let j = i + 1; j < all.length; j++) { const b = all[j]; if (!ready(b) || low(b) || b.held && !b.boss) continue; const x = b.pos.x - a.pos.x, z = b.pos.z - a.pos.z, r = a.k.r + b.k.r, q = x * x + z * z; if (q < r * r && q > 1e-6) { const l = Math.sqrt(q), s = (r - l) / l * .5, w = a.boss ? 1 : b.boss ? 0 : a.k.r / r; a.pos.x -= x * s * 2 * (1 - w); a.pos.z -= z * s * 2 * (1 - w); b.pos.x += x * s * 2 * w; b.pos.z += z * s * 2 * w; } } const x = a.pos.x - hero.x, z = a.pos.z - hero.z, r = a.k.r + .34, l = Math.hypot(x, z); if (a.boss) { if (!h.pass && !a.away && !a.slip && a.state !== 'dead' && l < r && l > 1e-3) { hero.x -= x / l * (r - l); hero.z -= z / l * (r - l); } } else if (!h.pass && l < r && l > 1e-3) { a.pos.x += x / l * (r - l); a.pos.z += z / l * (r - l); } }
    let n = 0; for (const z of all) { if (z.state === 'off' || z.boss) continue; const r = Math.hypot(z.pos.x, z.pos.z); if (r > limit + 2) { z.pos.x *= (limit + 2) / r; z.pos.z *= (limit + 2) / r; } if (!z.held) z.mixer.update(dt); blobs?.(n++, z); } return n;
  };
  return h;
}
