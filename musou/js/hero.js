// KAGERO。「斬る」の動きを切り分けて3連続攻撃にし、移動・回避・必殺技を受け持つ
import * as THREE from 'three';

// 技: 使う動きの範囲（秒）、速さ、当たる時刻（元の動きの秒）、届く距離と角度（片側・ラジアン）、威力、ふき飛ばし、止めて回る角度
export const MOVES = {
  cut1: { from: .70, to: 1.30, rate: 1.35, hit: [.97, 1.10], reach: 2.5, arc: 1.0, power: 1, push: 3.2, chain: 1.14, next: 'cut2' },
  cut2: { from: 1.72, to: 2.50, rate: 1.45, hit: [2.06, 2.20], reach: 2.8, arc: 1.0, power: 1, push: 4.6, chain: 2.24, next: 'spin' },
  spin: { from: .84, to: 1.34, rate: 1.5, hit: [1.0, 1.06], reach: 3.0, arc: Math.PI, power: 2, push: 8, blow: true, spinAt: 1.03, turns: 1, spinTime: .40, chain: 1.24, next: 'cut1' },
  special: { from: .80, to: 1.40, rate: 1.4, hit: [1.0, 1.06], reach: 5.6, arc: Math.PI, power: 6, push: 11, blow: true, spinAt: 1.03, turns: 4, spinTime: 1.15, chain: 1.36, next: 'cut1' },
};
const WALK = 6.2, DODGE = { time: .34, speed: 13 }, angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

export function createHero(scene, gltf) {
  const root = gltf.scene, mixer = new THREE.AnimationMixer(root), acts = {}, clip = n => THREE.AnimationClip.findByName(gltf.animations, n); scene.add(root);
  root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
  // 「斬る」は前へふみこむ動きを含む。横の移動を動きから抜き出し、体の位置として進める
  const slash = clip('Slash').clone(), hips = slash.tracks.find(t => t.name === 'Hips.position'), path = { t: hips.times.slice(), v: hips.values.slice() };
  for (let i = 0; i < hips.values.length; i += 3) hips.values[i] = hips.values[i + 2] = 0;
  const step = t => { let i = 0; while (i < path.t.length - 2 && path.t[i + 1] < t) i++; const f = THREE.MathUtils.clamp((t - path.t[i]) / (path.t[i + 1] - path.t[i]), 0, 1); return path.v[i * 3 + 2] * (1 - f) + path.v[i * 3 + 5] * f; };
  for (const [n, m] of Object.entries(MOVES)) { const c = THREE.AnimationUtils.subclip(slash, n, Math.round(m.from * 60), Math.round(m.to * 60), 60); acts[n] = mixer.clipAction(c); acts[n].setLoop(THREE.LoopOnce); acts[n].clampWhenFinished = true; }
  for (const n of ['Idle', 'Run']) acts[n] = mixer.clipAction(clip(n));

  const h = { root, pos: root.position, yaw: Math.PI, hp: 100, max: 100, gauge: 0, move: null, clock: 0, held: 0, struck: new Set(), safe: 0, dodge: 0, dir: new THREE.Vector3(), queue: null, cool: 0, speed: 0, swingId: 0 };
  let now = null;
  function play(n, fade = .12, rate = 1) { const a = acts[n], p = acts[now]; if (n === now && !MOVES[n]) { a.timeScale = rate; return; } a.reset(); a.timeScale = rate; a.play(); if (p && p !== a) a.crossFadeFrom(p, fade); now = n; }
  function start(n, aim) { const m = MOVES[n]; h.move = n; h.clock = m.from; h.held = 0; h.struck.clear(); h.queue = null; h.swingId++; h.yaw = aim(h.yaw, m); play(n, .07, 0); }
  h.reset = () => { h.pos.set(0, 0, 0); h.yaw = Math.PI; h.hp = h.max; h.gauge = 0; h.move = h.queue = null; h.safe = 1; h.dodge = h.cool = 0; now = null; mixer.stopAllAction(); play('Idle', 0); };
  h.hurt = n => { if (h.safe > 0 || h.move === 'special' || h.hp <= 0) return false; h.hp = Math.max(0, h.hp - n); h.safe = .7; return true; };

  /** want: { x, z（世界の向き）, attack, special, dodge }、aim: 近くの敵へ向きを合わせる関数。戻り値は今が当たる瞬間の技 */
  h.update = (dt, want, aim, limit) => {
    h.safe -= dt; h.cool -= dt; let live = null; const len = Math.hypot(want.x, want.z), to = Math.atan2(want.x, want.z);
    if (want.dodge && h.cool <= 0 && h.move !== 'special') { h.move = h.queue = null; h.dodge = DODGE.time; h.cool = .65; h.safe = Math.max(h.safe, DODGE.time + .1); if (len > .1) h.yaw = to; h.dir.set(Math.sin(h.yaw), 0, Math.cos(h.yaw)); play('Run', .06, 1.9); }
    if (want.special && h.gauge >= 100 && h.move !== 'special') { h.gauge = 0; h.dodge = 0; start('special', aim); h.safe = 2; }
    if (want.attack && h.dodge <= 0) { if (!h.move) start('cut1', aim); else if (h.move !== 'special') h.queue = true; }
    if (h.dodge > 0) { h.dodge -= dt; h.pos.addScaledVector(h.dir, DODGE.speed * dt * Math.min(1, h.dodge / DODGE.time + .35)); }
    else if (h.move) {
      const m = MOVES[h.move], was = h.clock; let turn = 0;
      if (m.spinAt && was >= m.spinAt && h.held < m.spinTime) { const f = Math.min(1, (h.held + dt) / m.spinTime), g = h.held / m.spinTime, e = x => x * x * (3 - 2 * x); turn = (e(f) - e(g)) * Math.PI * 2 * m.turns; h.held += dt; live = h.move; if (m.turns > 1 && Math.floor(f * m.turns) > Math.floor(g * m.turns)) h.struck.clear(); if (len > .1 && m.turns > 1) { h.pos.x += want.x * 3 * dt; h.pos.z += want.z * 3 * dt; } }
      else { h.clock = Math.min(m.to, was + dt * m.rate); if (m.spinAt && was < m.spinAt) h.clock = Math.min(h.clock, m.spinAt); const d = (step(h.clock) - step(was)) * 1.5; h.pos.x += Math.sin(h.yaw) * d; h.pos.z += Math.cos(h.yaw) * d; if (h.clock >= m.hit[0] && was <= m.hit[1]) live = h.move; }
      h.yaw += turn; acts[h.move].time = h.clock - m.from;
      if (h.clock >= m.chain && h.queue) { if (len > .1) h.yaw = to; start(m.next, aim); live = null; } else if (h.clock >= m.chain + .04 && len > .1 || h.clock >= m.to) { h.move = null; play(len > .1 ? 'Run' : 'Idle', .2); }
    } else if (len > .1) { h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 16)); h.pos.x += want.x * WALK * dt; h.pos.z += want.z * WALK * dt; play('Run', .14, 1.15 * Math.max(.6, len)); }
    else play('Idle', .2);
    const r = Math.hypot(h.pos.x, h.pos.z); if (r > limit) { h.pos.x *= limit / r; h.pos.z *= limit / r; }
    root.rotation.y = h.yaw; mixer.update(dt); return live;
  };
  return h;
}
