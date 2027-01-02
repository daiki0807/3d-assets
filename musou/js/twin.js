// AXION の二丁拳銃。左右で別々の敵をねらう腕、近づいた敵への3連の型、回り撃ち、跳んでの撃ち下ろし、2本の光線、背中の噴射を受け持つ。弾の飛び方と当たりは bow.js の矢と同じ仕組みを使う
import * as THREE from 'three';
import { createBow } from './bow.js';

const AMBER = new THREE.Color(1, .34, .04), SIDES = ['L', 'R'] /* 骨の名前の L は本人の右手 */, BEAM = { len: 15, half: .55 }, JET = [.100, 1.424, -.215] /* 噴射口。blender/build_axion.py の JET */, SPREAD = .8 /* 2人目をさがす角度（片側・ラジアン） */, BEND = { cut1: .85, rise: .8, dash: .5 } /* 腕を敵へ曲げてよい角度 */, CLOSE = 1.4 /* 体術を出しはじめる近さ（m。敵の太さは別に足す） */;
const additive = (fragment, uniforms) => new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: fragment });
const angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

/** hero は hero.js、act は gun.js と同じ（hit 弾が当たった、blast 光線が当たった、shake 画面のゆれ、touch 光線がとどいた場所） */
export function createTwin(scene, hero, horde, fx, sound, act) {
  const tint = { value: AMBER.clone() }, api = createBow(scene, hero.root, horde, fx, act.hit, { nock: 'MuzzleL', tint }), bone = n => hero.root.getObjectByName(n), chest = bone('Chest');
  const p = new THREE.Vector3(), d = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), r = new THREE.Quaternion(), FWD = new THREE.Vector3(0, 0, 1);
  const live = z => !z.away && z.state !== 'off' && z.state !== 'dead' && !(z.state === 'rise' && z.t < .5), tall = z => z.pos.y + (z.k.high < 1 ? z.k.high : z.boss ? 1.6 : z.kind === 'brute' ? 1.45 : 1.15);

  // 十字に組んだ板。銃口の光・光線・噴射に使う
  const sheet = (w, rolls, material, order) => { const g = new THREE.Group(), leaf = new THREE.PlaneGeometry(1, w).translate(.5, 0, 0).rotateY(-Math.PI / 2); for (const k of rolls) { const m = new THREE.Mesh(leaf, material); m.rotation.z = k; m.frustumCulled = false; m.renderOrder = order; g.add(m); } g.visible = false; scene.add(g); return g; };
  const clock = { value: 0 }, glare = { value: 0 }, heat = { value: 0 };
  const beam = additive('uniform float k, t; varying vec2 v; void main() { float y = abs(v.y - .5) * 2., w = .82 + .18 * sin(v.x * 60. - t * 70.), core = smoothstep(.30 * w, .05, y), halo = pow(max(0., 1. - y), 2.5), end = smoothstep(0., .02, v.x) * smoothstep(1., .86, v.x); gl_FragColor = vec4((vec3(1., .88, .62) * core * 1.8 + vec3(1., .30, .03) * halo * 1.1) * end * k, 1.); }', { k: glare, t: clock });
  const flare = additive('uniform float k, t; varying vec2 v; void main() { float y = abs(v.y - .5) * 2., w = (1. - v.x) * (.75 + .25 * sin(v.x * 26. - t * 90.)), c = max(0., 1. - y / max(w, .02)), a = c * (1. - v.x) * smoothstep(0., .04, v.x); gl_FragColor = vec4(mix(vec3(1., .26, .02), vec3(1., .86, .55), c * c * (1. - v.x)) * a * k * 2., 1.); }', { k: heat, t: clock });
  const arms = SIDES.map((s, i) => {
    const k = { value: 0 }, fire = additive('uniform vec3 tint; uniform float k; varying vec2 v; void main() { float y = abs(v.y - .5) * 2., a = pow(max(0., 1. - v.x), 1.5) * max(0., 1. - y / (.25 + .75 * v.x)) * k; gl_FragColor = vec4(mix(tint, vec3(1.), a * .8) * a * 2.4, 1.); }', { tint, k });
    return { i, arm: bone('Arm' + s), barrel: bone('Barrel' + s), muzzle: bone('Muzzle' + s), k, lit: 0, spin: 0, mark: null, bend: new THREE.Quaternion(), base: new THREE.Quaternion(), set: new THREE.Quaternion(0, 0, 0, 0), flash: sheet(.5, [0, Math.PI / 2, Math.PI / 4], fire, 7), ray: sheet(1, [0, Math.PI / 2], beam, 8), swept: null, done: new Set() };
  });
  const lamp = new THREE.PointLight(0xffa050, 0, 9, 1.8), jets = [-1, 1].map(s => ({ at: new THREE.Vector3(JET[0] * s, JET[1], JET[2]), s, o: sheet(.34, [0, Math.PI / 2], flare, 7) })); scene.add(lamp); let power = 0, was = 0, swing = -1, turned = false, lag = 1 / 60, burnt = 0;
  hero.root.traverse(o => { const i = o.isSkinnedMesh && !jets.inverse ? o.skeleton.bones.indexOf(chest) : -1; if (i >= 0) jets.inverse = o.skeleton.boneInverses[i]; });

  // 体術の軌跡。払う銃身と、蹴る足が通ったあとに光の帯を残す。span: 出す時刻、from・to: 帯の両はしの骨
  const TRAIL = { kata1: { span: [.06, .20], from: 'BarrelR', to: 'MuzzleR', out: .5 }, kata2: { span: [.06, .32], from: 'BarrelL', to: 'MuzzleL', out: .4 }, kata3: { span: [.13, .47], from: 'ShinL', to: 'BootL', out: .35 } }, KEEP = 20, LIFE = .20;
  const trail = { rows: [], at: new Float32Array(KEEP * 6), k: new Float32Array(KEEP * 4), geo: new THREE.BufferGeometry() };
  for (const [n, size] of [['at', 3], ['k', 2]]) trail.geo.setAttribute(n === 'at' ? 'position' : n, new THREE.BufferAttribute(trail[n], size).setUsage(THREE.DynamicDrawUsage)); trail.geo.setIndex(Array.from({ length: KEEP - 1 }, (_, i) => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 2, i * 2 + 1, i * 2 + 3]).flat());
  trail.mesh = new THREE.Mesh(trail.geo, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false, vertexShader: 'attribute vec2 k; varying vec2 v; void main() { v = k; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 v; void main() { float a = v.x * v.x * smoothstep(.45, 1., v.y); gl_FragColor = vec4(mix(vec3(1., .26, .02), vec3(1., .86, .55), a * v.y * v.y) * a * 1.5, 1.); }' })); trail.mesh.frustumCulled = false; trail.mesh.renderOrder = 7; trail.mesh.visible = false; scene.add(trail.mesh);
  function streak(dt) {
    const T = TRAIL[hero.move], R = trail.rows; for (const o of R) o.t += dt; while (R.length && R.at(-1).t > LIFE) R.pop();
    if (T && dt > 0 && hero.clock > T.span[0] && hero.clock < T.span[1]) { const x = bone(T.from).getWorldPosition(new THREE.Vector3()), y = bone(T.to).getWorldPosition(new THREE.Vector3()); y.addScaledVector(d.subVectors(y, x).normalize(), T.out); if (R.length && R[0].id !== hero.swingId) R.length = 0; R.unshift({ x, y, t: 0, id: hero.swingId }); if (R.length > KEEP) R.pop(); }
    trail.mesh.visible = R.length > 1; if (!trail.mesh.visible) return;
    for (let i = 0; i < KEEP; i++) { const o = R[Math.min(i, R.length - 1)], k = Math.max(0, 1 - o.t / LIFE); o.x.toArray(trail.at, i * 6); o.y.toArray(trail.at, i * 6 + 3); trail.k.set([k, 0, k, 1], i * 4); } trail.geo.attributes.position.needsUpdate = trail.geo.attributes.k.needsUpdate = true;
  }

  /** 銃口の位置を p、銃身の向きを d に入れる */
  const bore = h => { h.muzzle.getWorldPosition(p); d.copy(p).sub(h.barrel.getWorldPosition(a)).normalize(); };
  const toward = (h, z) => { h.arm.getWorldPosition(a); b.set(z.pos.x, tall(z), z.pos.z).sub(a); return b.normalize(); };
  /** 銃身が、ねらった敵を向くように、肩から腕を曲げる。1コマに1回 */
  function bend() {
    if (turned) return; turned = true;
    for (const h of arms) {
      if (!h.arm.quaternion.equals(h.set)) h.base.copy(h.arm.quaternion);  // 一時停止のコマでは動きが進まないので、前に曲げた分を重ねない
      h.arm.quaternion.copy(h.base); h.arm.updateWorldMatrix(true, true); const most = BEND[hero.move]; q.identity();
      if (most && h.mark && live(h.mark)) { bore(h); q.setFromUnitVectors(d, toward(h, h.mark)); const w = 2 * Math.acos(Math.min(1, Math.abs(q.w))); if (w > most) hero.move === 'dash' ? q.identity() : q.slerp(r.identity(), 1 - most / w); } else h.mark = null;
      h.bend.slerp(q, 1 - Math.exp(-lag * 24)); h.arm.parent.getWorldQuaternion(r); h.arm.quaternion.premultiply(q.copy(r).invert().multiply(h.bend).multiply(r)); h.set.copy(h.arm.quaternion); h.arm.updateWorldMatrix(false, true);
    }
  }
  /** 正面の敵（prey）と、その次にねらいやすい敵を、左右の銃へ分ける。1人しかいなければ、両方で撃つ */
  function share(yaw, prey) {
    let other = null, best = 99; if (prey) for (const z of horde.all) { if (z === prey || !live(z) || api.lying(z)) continue; const far = z.pos.distanceTo(hero.pos), off = Math.abs(angleTo(yaw, Math.atan2(z.pos.x - hero.pos.x, z.pos.z - hero.pos.z))), s = far * .4 + off * 4; if (far < hero.kit.aim.near && off < SPREAD && s < best) { best = s; other = z; } }
    const side = z => angleTo(yaw, Math.atan2(z.pos.x - hero.pos.x, z.pos.z - hero.pos.z)), [x, y] = other ? [prey, other].sort((m, n) => side(m) - side(n)) : [prey, prey]; arms[0].mark = x; arms[1].mark = y;  // 右手は右よりの敵へ
  }
  /** 1発。to がいれば敵へ、いなければ銃身の向きへ */
  function shoot(h, shot, to, yaw) {
    bore(h); if (to) { b.set(to.pos.x - p.x, 0, to.pos.z - p.z); if (b.length() > .5) d.set(b.x, tall(to) - p.y, b.z).normalize(); else d.set(to.pos.x - hero.pos.x, 0, to.pos.z - hero.pos.z).normalize(); } else if (yaw !== undefined) d.set(Math.sin(yaw), -.02, Math.cos(yaw));
    const k = shot.spread; d.x += (Math.random() - .5) * 2 * k; d.y += (Math.random() - .5) * k; d.z += (Math.random() - .5) * 2 * k; api.add({ p: p.clone(), v: d.clone().normalize().multiplyScalar(shot.speed), shot, left: shot.pierce, life: shot.range / shot.speed, big: .72, to: shot.seek ? to : undefined });
    h.lit = 1; h.spin = Math.random() * 3; h.flash.scale.set(.55, .55, .5 + Math.random() * .3); power = 11; lamp.position.copy(p); sound.pistol(h.i); act.shake(.07, true);
  }
  api.select = () => {};
  /** 撃つ。shot は heroes.js の表 */
  api.loose = (shot, yaw, at, aimed) => {
    if (shot.beam) { for (const h of arms) { h.done.clear(); h.swept = null; } burnt = 0; sound.beam(); act.shake(.8); return; }
    share(yaw, aimed); bend(); const h = arms[Math.max(0, hero.moves.cut1.shots.findLastIndex(s => s <= hero.clock)) % 2]; shoot(h, shot, h.mark, yaw);
  };
  /** 体術がとどく、いちばん近い敵への向き。後ろの敵にもふり向く。スティックを敵と反対へたおしている間は出さない */
  hero.close = (want, reach = CLOSE) => {
    let best = 99, to; for (const z of horde.all) { if (!live(z) || api.lying(z) || z.pos.y > 1) continue; const x = z.pos.x - hero.pos.x, w = z.pos.z - hero.pos.z, far = Math.hypot(x, w) - z.k.r, a = Math.atan2(x, w), off = Math.abs(angleTo(hero.yaw, a)); if (far > reach || Math.hypot(want.x, want.z) > .1 && want.x * x + want.z * w < 0) continue; const s = far + off * .5; if (s < best) { best = s; to = a; } }
    return to;
  };
  /** 回り撃ちと、跳んでの撃ち下ろし。volley の間、左右交互に撃つ */
  function volley(m) {
    const { from, to, every, at, hands } = m.volley;
    if (at) { for (const [i, s] of at.entries()) if (s > was && s <= hero.clock) point(m, arms[hands[i]]); return; }
    for (let i = Math.max(0, Math.ceil((was - from) / every + 1e-6)); from + i * every <= Math.min(hero.clock, to); i++) {
      const h = arms[i % 2], near = horde.all.filter(z => live(z) && !api.lying(z) && z.pos.distanceTo(hero.pos) < m.shot.range); bend(); bore(h); h.mark = null;
      if (m.shot.seek) { near.sort((x, y) => (y.pos.y > .5) - (x.pos.y > .5) || x.pos.distanceToSquared(hero.pos) - y.pos.distanceToSquared(hero.pos)); h.mark = near[i % Math.min(near.length, 6)] ?? null; }  // 浮いた敵から順に
      else h.mark = ahead(near, .4);  // 銃口の先の敵
      shoot(h, m.shot, h.mark);
    }
  }
  /** 銃身の向き d から off 以内で、いちばんねらいやすい敵 */
  function ahead(list, wide) { let best = 99, mark = null; for (const z of list) { const off = Math.abs(angleTo(Math.atan2(d.x, d.z), Math.atan2(z.pos.x - hero.pos.x, z.pos.z - hero.pos.z))), s = off * 3 + z.pos.distanceTo(hero.pos) * .2; if (off < wide && s < best) { best = s; mark = z; } } return mark; }
  /** 型の途中の1発。銃を向けた先に敵がいれば、その敵へ。いなければ、銃身の向きへ水平に */
  function point(m, h) { bend(); bore(h); h.mark = null; const to = ahead(horde.all.filter(z => live(z) && !api.lying(z) && z.pos.distanceTo(hero.pos) < m.shot.range), .5); shoot(h, m.shot, to, Math.atan2(d.x, d.z)); act.shake(.1, true); }
  /** 2本の光線。銃の向きにそって出し、前のコマから通ったところにいる敵へ、1本につき1回ずつ当てる */
  function sweep(dt) {
    const t = hero.moves.special, on = hero.move === 'special' && hero.clock >= t.loose && hero.clock < t.shot.until; glare.value += ((on ? 1 : 0) - glare.value) * (1 - Math.exp(-dt * (on ? 40 : 16))); const seen = glare.value > .02; let n = 0, kill = 0; burnt += on ? dt * 50 : 0;
    for (const h of arms) {
      h.ray.visible = seen; if (!seen) continue; bore(h); h.ray.position.copy(p); h.ray.quaternion.setFromUnitVectors(FWD, d); const len = d.y < -.02 ? Math.min(BEAM.len, p.y / -d.y) : BEAM.len; h.ray.scale.set(.75 + Math.random() * .2, .75 + Math.random() * .2, len); if (!on) continue;
      const yaw = Math.atan2(d.x, d.z), turn = angleTo(h.swept ?? yaw, yaw), shot = t.shot; h.swept = yaw; h.lit = 1; power = 26; lamp.position.copy(hero.pos).setY(1.9);
      for (const z of horde.all) { if (!live(z) || h.done.has(z)) continue; const x = z.pos.x - hero.pos.x, w = z.pos.z - hero.pos.z, far = Math.hypot(x, w); if (far > shot.reach + z.k.r) continue; const back = angleTo(Math.atan2(x, w), yaw), wide = Math.atan2(BEAM.half + z.k.r, Math.max(far, .5)); if (back < Math.min(turn, 0) - wide || back > Math.max(turn, 0) + wide) continue; h.done.add(z); n++; if (horde.strike(z, hero.pos, shot.power, shot.push, true, 0, 4 + Math.random() * 3, 0, 'pierce')) kill++; fx.hit(z, a.set(x, 0, w).normalize(), true); }
      for (let i = Math.floor(burnt); i > 0; i--) { const far = len * (.72 + Math.random() * .28), k = yaw - Math.random() * turn; fx.spout(a.set(p.x + Math.sin(k) * far, 0, p.z + Math.cos(k) * far), .15, 2, .9); }
      for (let far = 1; far <= shot.reach; far += 1.2) for (const k of [yaw, yaw - turn / 2]) act.touch(a.set(hero.pos.x + Math.sin(k) * far, 0, hero.pos.z + Math.cos(k) * far), .7);  // 光線が通ったところの灯ろうに火がつく
    }
    burnt %= 1; if (on) act.shake(.5); if (n) act.blast(n, kill, false);
  }
  /** 背中の噴射。跳ぶ・回る・かわす・必殺で浮くあいだ、噴き出す */
  function burn(dt) {
    const c = hero.clock, m = hero.move, on = m === 'rise' ? c > .17 && c < .38 ? 1 : c > 1 && c < 1.14 ? .7 : 0 /* 逆さの間は止める */ : m === 'dash' ? c > .06 && c < .6 ? .8 : 0 : m === 'special' ? c > 1 && c < 1.35 ? 1 : c > 1.35 && c < 2.15 ? .6 : 0 : hero.dodge > .05 ? .9 : 0; heat.value += (on - heat.value) * (1 - Math.exp(-dt * (on > heat.value ? 34 : 12)));
    if (m === 'rise' && was < .2 && c >= .2 || m === 'special' && was < 1.02 && c >= 1.02) { sound.jet(); fx.ring(hero.pos, m === 'rise' ? 3.6 : 5); fx.spout(a.copy(hero.pos).setY(0), .5, 26, 1.1); act.shake(.45); }
    for (const j of jets) { j.o.visible = heat.value > .03 && !!jets.inverse; if (!j.o.visible) continue; p.copy(j.at).applyMatrix4(jets.inverse).applyMatrix4(chest.matrixWorld); const back = m === 'dash' || hero.dodge > 0 ? 1 : .35; d.set(j.s * .16, back - 1.15, -back).transformDirection(hero.root.matrixWorld); j.o.position.copy(p); j.o.quaternion.setFromUnitVectors(FWD, d); j.o.scale.set(.7, .7, heat.value * (.75 + Math.random() * .3)); }
  }
  const fly = api.update, wipe = api.clear;
  api.clear = () => { wipe(); glare.value = heat.value = power = lamp.intensity = 0; for (const h of arms) { h.lit = h.k.value = 0; h.mark = null; h.bend.identity(); h.flash.visible = h.ray.visible = false; } for (const j of jets) j.o.visible = false; trail.rows.length = 0; trail.mesh.visible = false; };
  api.update = dt => {
    if (hero.swingId !== swing) { swing = hero.swingId; was = 0; if (hero.moves[hero.move]?.kata) sound.punch(); } clock.value += dt; bend(); const m = hero.moves[hero.move]; if (m?.volley && hero.clock > was) volley(m); if (hero.move === 'kata3' && was < .2 && hero.clock >= .2) { sound.gust(); fx.ring(hero.pos, 2.6); } fly(dt); sweep(dt); burn(dt); streak(dt); was = hero.move ? hero.clock : 0; let most = 0;
    for (const h of arms) { if (h.lit < 1) h.lit = Math.max(0, h.lit - dt * 20); most = Math.max(most, h.lit); h.k.value = h.lit; h.flash.visible = h.lit > .05 && !h.ray.visible; if (h.flash.visible) { bore(h); h.flash.position.copy(p); h.flash.quaternion.setFromUnitVectors(FWD, d).multiply(q.setFromAxisAngle(FWD, h.spin)); } if (h.lit === 1 && dt > 0) h.lit = .999; }
    lamp.intensity = most * power; if (dt > 0) lag = dt; turned = false;
  };
  api.arms = arms; api.clear(); return api;
}
