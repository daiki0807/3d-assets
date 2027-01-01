// KAGERO。「斬る」を切り分けた2太刀と「回転斬り」を3連続攻撃にし、「兜割り」を必殺技にして、移動・回避・必殺技を受け持つ
import * as THREE from 'three';

// 技: 使う動き（書かなければ「斬る」）とその動きの範囲（秒）、速さ、当たる時刻（元の動きの秒）、届く距離と角度（片側・ラジアン）、威力、ふき飛ばし、sweep は刀が通った順に当たる、through は駆けぬけた道の両わきに当たる、lunge はふみこみの倍率、steer はこの時刻まで向きを変えられる、impact は地面をたたく時刻、lift は打ち上げる速さ、aloft は浮いた敵だけに当たる、sky は宙にいて攻撃を受けない時刻、until は次の技へつなげる終わり（すぎたら free から3連撃へ）、free は動ける時刻
export const MOVES = {
  cut1: { from: .70, to: 1.30, rate: 1.35, hit: [.97, 1.10], reach: 2.5, arc: 1.0, power: 1, push: 3.2, chain: 1.14, next: 'cut2' },
  cut2: { from: 1.72, to: 2.50, rate: 1.45, hit: [2.06, 2.20], reach: 2.8, arc: 1.0, power: 1, push: 4.6, chain: 2.24, next: 'spin' },
  spin: { clip: 'SpinSlash', from: 0, to: 1.28, rate: 1.12, hit: [.20, .62], sweep: true, lunge: 1, fade: .05, reach: 3.1, arc: Math.PI, power: 2, push: 8.5, blow: true, chain: .76, next: 'cut1' },
  dash: { clip: 'DashSlash', from: 0, to: 1.12, rate: 1, hit: [.13, .46], through: true, lunge: 1, fade: .05, reach: 2.1, arc: 1.75, power: 1, push: 2, chain: .68, next: 'cut1' },
  rise: { clip: 'RisingSlash', from: 0, to: 1.5, rate: 1.05, hit: [.24, .42], lunge: 1, reach: 3, arc: 1.3, power: 1, push: 0, blow: true, lift: 8, sky: [.24, 1.12], chain: .6, until: .92, free: 1.2, next: 'air' },
  air: { clip: 'AirSlash', from: 0, to: 1.22, rate: 1, hit: [.08, .30], aloft: true, lunge: 1, fade: .06, impact: .62, reach: 3, arc: Math.PI, power: 1, push: .6, blow: true, lift: 2.6, sky: [0, .62], chain: .9, free: .95, next: 'cut1' },
  special: { clip: 'HelmSplit', from: 0, to: 2.42, rate: 1, hit: [9, 9], lunge: 1, fade: .1, steer: .85, impact: 1.5, reach: 8, power: 12, push: 9, blow: true, chain: 2.02, next: 'cut1' },
};
const WALK = 6.2, RUNUP = .35, DODGE = { time: .34, speed: 13 }, angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

export function createHero(scene, gltf) {
  const root = gltf.scene, mixer = new THREE.AnimationMixer(root), acts = {}, clip = n => THREE.AnimationClip.findByName(gltf.animations, n); scene.add(root);
  root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
  // 「斬る」は前へふみこむ動きを含む。横の移動を動きから抜き出し、体の位置として進める
  const source = {}; for (const n of ['Slash', 'SpinSlash', 'DashSlash', 'RisingSlash', 'AirSlash', 'HelmSplit']) { const c = clip(n).clone(), hips = c.tracks.find(t => t.name === 'Hips.position'), path = { t: hips.times.slice(), v: hips.values.slice() }; for (let i = 0; i < hips.values.length; i += 3) hips.values[i] = hips.values[i + 2] = 0; source[n] = { c, path }; }
  const step = (path, t) => { let i = 0; while (i < path.t.length - 2 && path.t[i + 1] < t) i++; const f = THREE.MathUtils.clamp((t - path.t[i]) / (path.t[i + 1] - path.t[i]), 0, 1); return path.v[i * 3 + 2] * (1 - f) + path.v[i * 3 + 5] * f; };
  for (const [n, m] of Object.entries(MOVES)) { const c = THREE.AnimationUtils.subclip(source[m.clip ??= 'Slash'].c, n, Math.round(m.from * 60), Math.round(m.to * 60), 60); acts[n] = mixer.clipAction(c); acts[n].setLoop(THREE.LoopOnce); acts[n].clampWhenFinished = true; }
  for (const n of ['Idle', 'Run']) acts[n] = mixer.clipAction(clip(n));

  const h = { root, pos: root.position, yaw: Math.PI, hp: 100, max: 100, gauge: 0, move: null, clock: 0, struck: new Set(), safe: 0, dodge: 0, dir: new THREE.Vector3(), queue: null, landed: false, ran: 0, bank: 0, blade: 0, swept: 0, cool: 0, speed: 0, swingId: 0 };
  let now = null, hand, grip, tip; const a0 = new THREE.Vector3(), a1 = new THREE.Vector3();
  root.traverse(o => { const i = o.isSkinnedMesh && !hand ? o.skeleton.bones.findIndex(b => b.name === 'HandL') : -1; if (i < 0) return; hand = o.skeleton.bones[i]; grip = new THREE.Vector3(-.227, .838, .008).applyMatrix4(o.skeleton.boneInverses[i]); tip = new THREE.Vector3(-.16, -.56, .81).normalize().multiplyScalar(.97).add(new THREE.Vector3(-.227, .838, .008)).applyMatrix4(o.skeleton.boneInverses[i]); });
  /** 刀の向き（上から見た角度）と、前のコマから回った角度 */
  const track = () => { hand.updateWorldMatrix(true, false); a0.copy(grip).applyMatrix4(hand.matrixWorld); a1.copy(tip).applyMatrix4(hand.matrixWorld); const a = Math.atan2(a1.x - a0.x, a1.z - a0.z); h.swept = angleTo(h.blade, a); h.blade = a; };
  function play(n, fade = .12, rate = 1) { const a = acts[n], p = acts[now]; if (n === now && !MOVES[n]) { a.timeScale = rate; return; } a.reset(); a.timeScale = rate; a.play(); if (p && p !== a) a.crossFadeFrom(p, fade); now = n; }
  function start(n, aim, fade) { const m = MOVES[n]; h.move = n; h.clock = m.from; h.struck.clear(); h.queue = null; h.swingId++; h.yaw = aim(h.yaw, m); play(n, fade ?? m.fade ?? .07, 0); }
  h.reset = () => { h.pos.set(0, 0, 0); h.yaw = Math.PI; h.hp = h.max; h.gauge = 0; h.move = h.queue = null; h.safe = 1; h.dodge = h.cool = h.ran = 0; now = null; mixer.stopAllAction(); play('Idle', 0); };
  h.aloft = () => { const k = MOVES[h.move]?.sky; return !!k && h.clock >= k[0] && h.clock < k[1]; };
  h.hurt = n => { if (h.safe > 0 || h.move === 'special' || h.aloft() || h.hp <= 0) return false; h.hp = Math.max(0, h.hp - n); h.safe = .7; return true; };

  /** want: { x, z（世界の向き）, attack, special, dodge }、aim: 近くの敵へ向きを合わせる関数。戻り値は今が当たる瞬間の技 */
  h.update = (dt, want, aim, limit) => {
    const before = h.yaw;
    h.safe -= dt; h.cool -= dt; let live = null; h.landed = false; const len = Math.hypot(want.x, want.z), to = Math.atan2(want.x, want.z);
    if (want.dodge && h.cool <= 0 && h.move !== 'special' && !h.aloft()) { h.move = h.queue = null; h.dodge = DODGE.time; h.cool = .65; h.safe = Math.max(h.safe, DODGE.time + .1); if (len > .1) h.yaw = to; h.dir.set(Math.sin(h.yaw), 0, Math.cos(h.yaw)); play('Run', .06, 1.9); }
    if (want.special && h.gauge >= 100 && h.move !== 'special' && !h.aloft()) { h.gauge = 0; h.dodge = 0; start('special', aim); h.safe = 2.6; }
    if (want.rise && !['special', 'rise', 'air'].includes(h.move)) { const m = MOVES[h.move]; if (m && h.clock <= m.hit[1]) h.queue = 'rise'; else { h.dodge = 0; if (len > .1) h.yaw = to; start('rise', aim); } }
    // 助走（RUNUP 秒）のあとか、回避の途中に押すと突進斬り。押しっぱなしでは出ない。無敵は駆けぬける間だけで、止まったあとは隙になる
    else if (want.tap && (h.dodge > 0 || !h.move && h.ran >= RUNUP)) { h.dodge = 0; if (len > .1) h.yaw = to; start('dash', (yaw, m) => yaw + THREE.MathUtils.clamp(angleTo(yaw, aim(yaw, m)), -.45, .45)); h.safe = .42; h.cool = 1; }
    else if (want.attack && h.dodge <= 0) { if (!h.move) start('cut1', aim); else if (h.move !== 'special') h.queue ||= 'next'; }
    h.ran = !h.move && h.dodge <= 0 && len > .6 ? h.ran + dt : 0;
    if (h.dodge > 0) { h.dodge -= dt; h.pos.addScaledVector(h.dir, DODGE.speed * dt * Math.min(1, h.dodge / DODGE.time + .35)); }
    else if (h.move) {
      const m = MOVES[h.move], was = h.clock, track = source[m.clip].path; h.clock = Math.min(m.to, was + dt * m.rate); if (m.steer && was < m.steer && len > .1) h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 6));
      const d = (step(track, h.clock) - step(track, was)) * (m.lunge ?? 1.5); h.pos.x += Math.sin(h.yaw) * d; h.pos.z += Math.cos(h.yaw) * d; if (h.clock >= m.hit[0] && was <= m.hit[1]) live = h.move; h.landed = m.impact > was && m.impact <= h.clock;
      acts[h.move].time = h.clock - m.from;
      const late = h.clock > (m.until ?? 9); if (h.queue === 'rise' ? h.clock > m.hit[1] : h.queue && h.clock >= (late ? m.free : m.chain)) { if (len > .1) h.yaw = to; start(h.queue === 'rise' ? 'rise' : late ? 'cut1' : m.next, aim, h.move === 'spin' || h.move === 'dash' ? .13 : undefined); live = null; } else if (h.clock >= (m.free ?? m.chain + .04) && len > .1 || h.clock >= m.to) { h.move = null; play(len > .1 ? 'Run' : 'Idle', .2); }
    } else if (len > .1) { h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 16)); h.pos.x += want.x * WALK * dt; h.pos.z += want.z * WALK * dt; play('Run', .14, Math.max(.6, len));  // 動きの歩幅は WALK と同じ速さで作ってある
    }
    else play('Idle', .26);
    const r = Math.hypot(h.pos.x, h.pos.z); if (r > limit) { h.pos.x *= limit / r; h.pos.z *= limit / r; }
    const run = now === 'Run' && h.dodge <= 0 && !h.move && dt > 0, bank = run ? THREE.MathUtils.clamp(-angleTo(before, h.yaw) / dt * .05, -.34, .34) : 0; h.bank += (bank - h.bank) * (1 - Math.exp(-dt * (run ? 9 : 16))); root.rotation.set(0, h.yaw, h.bank, 'YXZ');  // 曲がる側へ体を傾ける
     mixer.update(dt); track(); return live;
  };
  return h;
}
