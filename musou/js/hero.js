// 主人公。移動・回避・技の進み方を受け持つ。技の中身（MOVES）は heroes.js
import * as THREE from 'three';

const WALK = 6.2, RUNUP = .35, DODGE = { time: .34, speed: 13 }, angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

export function createHero(scene, gltf, kit) {
  const MOVES = kit.moves, interp = (T, t) => { let i = 0; while (i < T.length - 2 && T[i + 1][0] < t) i++; return THREE.MathUtils.mapLinear(Math.min(Math.max(t, T[i][0]), T[i + 1][0]), T[i][0], T[i + 1][0], T[i][1], T[i + 1][1]); };
  const weapon = { bone: 'HandL', grip: [-.227, .838, .008], blade: [-.16, -.56, .81], tip: .97, ...kit.weapon }, smooth = kit.smooth ? createSmooth(gltf.scene) : null;
  const struck = m => m.loose ?? m.hit[1];  // 技の用がすむ時刻（斬り終わる、矢を放つ）。ここから打ち上げ・跳ぶ技へつなげる
  const at = (m, t) => m.time ? interp(m.time, t) : t;  // 技の時刻 → 動きの時刻
  const root = gltf.scene, mixer = new THREE.AnimationMixer(root), acts = {}, clip = n => THREE.AnimationClip.findByName(gltf.animations, n); scene.add(root);
  root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
  // 「斬る」は前へふみこむ動きを含む。横の移動を動きから抜き出し、体の位置として進める
  const source = {}; for (const n of kit.clips) { const c = clip(n).clone(), hips = c.tracks.find(t => t.name === 'Hips.position'), path = { t: hips.times.slice(), v: hips.values.slice() }; for (let i = 0; i < hips.values.length; i += 3) hips.values[i] = hips.values[i + 2] = 0; source[n] = { c, path }; }
  const step = (path, t) => { let i = 0; while (i < path.t.length - 2 && path.t[i + 1] < t) i++; const f = THREE.MathUtils.clamp((t - path.t[i]) / (path.t[i + 1] - path.t[i]), 0, 1); return path.v[i * 3 + 2] * (1 - f) + path.v[i * 3 + 5] * f; };
  const legs = kit.strides && createLegs(mixer, clip, kit);
  for (const [n, m] of Object.entries(MOVES)) { const c = THREE.AnimationUtils.subclip(source[m.clip ??= 'Slash'].c, n, Math.round(at(m, m.from) * 60), Math.round(at(m, m.to) * 60), 60); if (m.walk) c.tracks = c.tracks.filter(t => !(kit.waist ? WAIST : LEGS).test(t.name)); acts[n] = mixer.clipAction(c); acts[n].setLoop(THREE.LoopOnce); acts[n].clampWhenFinished = true; }
  for (const n of ['Idle', 'Run']) acts[n] = mixer.clipAction(clip(n)); const slip = source.Evade ? 'Evade' : 'Run'; if (source.Evade) { acts.Evade = mixer.clipAction(source.Evade.c); acts.Evade.setLoop(THREE.LoopOnce); acts.Evade.clampWhenFinished = true; }  // 回避の動き
  if (source.Settle) { acts.Settle = mixer.clipAction(source.Settle.c); acts.Settle.setLoop(THREE.LoopOnce); acts.Settle.clampWhenFinished = true; }  // 撃ち終わりの決め（AXION）

  const h = { root, kit, moves: MOVES, loosed: '' /* このコマで矢を放った技。同じコマで次の技へ移ることがある */, pos: root.position, yaw: Math.PI, hp: 100, max: 100, gauge: 0, move: null, clock: 0, struck: new Set(), safe: 0, dodge: 0, dir: new THREE.Vector3(), queue: null, landed: false, ran: 0, bank: 0, gun: 0 /* 0 連写、1 ショットガン */, trigger: 0 /* 引き金を引いている残り秒 */, blade: 0, swept: 0, cool: 0, speed: 0, swingId: 0, close: null /* 体術がとどく敵への向きを返す（twin.js）。いなければ undefined */, kata: 0 /* 次の型までの残り秒 */, fired: 0 /* 撃ち続けている秒 */ };
  let now = null, hand, grip, tip, turn = 0 /* 見た目の向きの、本当の向きからのずれ */, spun = 0 /* その速さ */; const pace = new THREE.Vector3();  // 走りの速度（なめらかな主人公だけ）
  const a0 = new THREE.Vector3(), a1 = new THREE.Vector3();
  if (kit.blade) root.traverse(o => { const i = o.isSkinnedMesh && !hand ? o.skeleton.bones.findIndex(b => b.name === weapon.bone) : -1; if (i < 0) return; hand = o.skeleton.bones[i]; const g = new THREE.Vector3(...weapon.grip); grip = g.clone().applyMatrix4(o.skeleton.boneInverses[i]); tip = new THREE.Vector3(...weapon.blade).normalize().multiplyScalar(weapon.tip).add(g).applyMatrix4(o.skeleton.boneInverses[i]); });
  const arrow = kit.blade || kit.gun ? null : root.getObjectByName('Arrow');  // 放った矢は bow.js が飛ばすので、モデルの矢はかくす
  /** 刀の向き（上から見た角度）と、前のコマから回った角度 */
  const track = () => { if (!hand) return; hand.updateWorldMatrix(true, false); a0.copy(grip).applyMatrix4(hand.matrixWorld); a1.copy(tip).applyMatrix4(hand.matrixWorld); const a = Math.atan2(a1.x - a0.x, a1.z - a0.z); h.swept = angleTo(h.blade, a); h.blade = a; };
  function play(n, fade = .12, rate = 1) { const a = acts[n], p = acts[now]; if (n === now && !MOVES[n]) { a.timeScale = rate; return; } a.reset(); a.timeScale = rate; a.play(); if (p && p !== a) { if (smooth) p.stop(); else a.crossFadeFrom(p, fade); } if (smooth && now) smooth.cut(fade, MOVES[n]?.kata || MOVES[now]?.kata ? 22 : 9); now = n; }
  function start(n, aim, fade) { if (n === 'cut1' && h.gun) n = 'shell'; const m = MOVES[n]; if (legs) m.walk ? legs.start() : legs.stop(); h.move = n; h.clock = m.from; h.struck.clear(); h.queue = null; h.swingId++; h.yaw = aim(h.yaw, m); play(n, fade ?? m.fade ?? .07, 0); }
  /** 撃ちながら歩く。引き金を引いている間、体をねらう敵へ向けたまま、好きな向きへ動ける */
  function shoot(dt, want, aim, len, to) {
    const m = MOVES[h.move], was = h.clock, foe = want.attack && h.kata <= 0 ? h.close?.(want) : undefined; if (foe !== undefined) { start('kata1', () => foe, .17); return; }
    h.fired += dt; h.clock += dt * m.rate; if (want.attack) h.trigger = .09; else h.trigger -= dt;
    const goal = aim(h.yaw, m); h.yaw += angleTo(h.yaw, goal === h.yaw && len > .1 ? to : goal) * (1 - Math.exp(-dt * 20));
    a0.set(want.x, 0, want.z).multiplyScalar(WALK * m.walk); pace.lerp(a0, 1 - Math.exp(-dt * 12)); h.pos.addScaledVector(pace, dt); legs.walk(pace, h.yaw, dt, h.clock);
    for (const s of m.shots) if (s > was && s <= h.clock) h.loosed = h.move;
    acts[h.move].time = Math.min(h.clock, m.to) - m.from; const shot = m.shots.findLast(s => s <= h.clock) ?? 0, over = m.shots.length > 1 && h.trigger <= 0 && h.clock > shot + .05;
    if (h.clock >= m.to || over) { if (h.trigger > 0) { if ((h.move === 'shell') === !!h.gun) { h.clock = m.from + (h.clock - m.to) % (m.to - m.from); if (m.shots[0] <= h.clock) h.loosed = h.move; } else start('cut1', aim); } else { h.move = null; legs.stop(); play(len > .1 ? 'Run' : acts.Settle && h.fired > .7 ? 'Settle' : 'Idle', .22); h.fired = 0; } }
  }
  h.reset = () => { h.pos.set(0, 0, 0); h.fall = 0; h.yaw = Math.PI; h.hp = h.max; h.gauge = 0; h.move = h.queue = null; h.safe = 1; h.dodge = h.cool = h.ran = 0; now = null; mixer.stopAllAction(); legs?.stop(); h.trigger = 0; smooth?.clear(); pace.set(0, 0, 0); turn = spun = 0; play('Idle', 0); };
  /** つかまれた。出しかけの技をやめる */
  h.seize = () => { h.move = h.queue = null; h.dodge = h.ran = 0; h.trigger = 0; legs?.stop(); pace.set(0, 0, 0); };
  h.aloft = () => { const k = MOVES[h.move]?.sky; return !!k && h.clock >= k[0] && h.clock < k[1]; };
  h.hurt = n => { if (h.safe > 0 || h.move === 'special' || h.aloft() || h.hp <= 0) return false; h.hp = Math.max(0, h.hp - n); h.safe = .7; return true; };

  /** want: { x, z（世界の向き）, attack, special, dodge }、aim: 近くの敵へ向きを合わせる関数。戻り値は今が当たる瞬間の技 */
  h.update = (dt, want, aim, limit) => {
    const before = h.yaw;
    h.safe -= dt; h.cool -= dt; h.kata -= dt; let live = null; h.landed = false; h.loosed = ''; const len = Math.hypot(want.x, want.z), to = Math.atan2(want.x, want.z);
    if (want.dodge && h.cool <= 0 && h.move !== 'special' && !h.aloft()) { h.move = h.queue = null; legs?.stop(); h.dodge = DODGE.time; h.cool = .65; h.safe = Math.max(h.safe, DODGE.time + .1); if (len > .1) h.yaw = to; h.dir.set(Math.sin(h.yaw), 0, Math.cos(h.yaw)); play(slip, .06, slip === 'Run' ? 1.9 : 1.35); }
    if (want.special && h.gauge >= 100 && h.move !== 'special' && !h.aloft()) { h.gauge = 0; h.dodge = 0; start('special', aim); h.safe = 2.6; }
    if (want.rise && !['special', 'rise', 'air'].includes(h.move)) { const m = MOVES[h.move]; if (m && !m.walk && h.clock <= struck(m)) h.queue = 'rise'; else { h.dodge = 0; if (len > .1) h.yaw = to; start('rise', aim); } }
    // 助走（RUNUP 秒）のあとか、回避の途中に押すと突進斬り。押しっぱなしでは出ない。無敵は駆けぬける間だけで、止まったあとは隙になる
    else if (want.tap && (h.dodge > 0 || !h.move && h.ran >= (kit.runup ?? RUNUP))) { h.dodge = 0; if (len > .1) h.yaw = to; start('dash', (yaw, m) => yaw + THREE.MathUtils.clamp(angleTo(yaw, aim(yaw, m)), -.45, .45)); h.safe = .42; h.cool = 1; }
    else if (want.attack && h.dodge <= 0) { if (!h.move) start('cut1', aim); else if (h.move !== 'special') h.queue ||= 'next'; }
    h.ran = !h.move && h.dodge <= 0 && len > .6 ? h.ran + dt : 0;
    if (h.dodge > 0) { h.dodge -= dt; h.pos.addScaledVector(h.dir, DODGE.speed * dt * Math.min(1, h.dodge / DODGE.time + .35)); pace.copy(h.dir).multiplyScalar(4.5); }
    else if (MOVES[h.move]?.walk) shoot(dt, want, aim, len, to);
    else if (h.move) {
      const m = MOVES[h.move], was = h.clock, track = source[m.clip].path; h.clock = Math.min(m.to, was + dt * m.rate); if (m.steer && was < m.steer && len > .1) h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 6));
      const d = (step(track, at(m, h.clock)) - step(track, at(m, was))) * (m.lunge ?? 1.5); h.pos.x += Math.sin(h.yaw) * d; h.pos.z += Math.cos(h.yaw) * d; if (h.clock >= m.hit[0] && was <= m.hit[1]) live = h.move; h.landed = m.impact > was && m.impact <= h.clock; h.loosed = m.loose > was && m.loose <= h.clock ? h.move : '';
      acts[h.move].time = at(m, h.clock) - at(m, m.from);
      const late = h.clock > (m.until ?? 9); if (m.kata && h.queue === 'next' && h.clock >= m.chain) { const foe = m.next === 'cut1' ? undefined : h.close?.(want, m.flow); if (foe === undefined) { h.kata = .9; h.fired = 1; start('cut1', aim, .28); } else start(m.next, () => foe, .17); live = null; } else if (h.queue === 'rise' ? h.clock > struck(m) : h.queue && h.clock >= (late ? m.free : m.chain)) { if (len > .1) h.yaw = to; start(h.queue === 'rise' ? 'rise' : late ? 'cut1' : m.next, aim, h.move === 'spin' || h.move === 'dash' ? .13 : undefined); live = null; } else if (h.clock >= (m.free ?? m.chain + .04) && len > .1 || h.clock >= m.to) { h.move = null; play(len > .1 ? 'Run' : 'Idle', .2); }
      if (smooth) { pace.multiplyScalar(Math.exp(-dt * 18)); h.pos.addScaledVector(pace, dt); if (!h.move && len > .1) pace.set(want.x, 0, want.z).multiplyScalar(WALK * .45); }
    } else if (smooth) {  // 走り出しと止まりに、加速と減速をつける。足の速さも合わせるので、足がすべらない
      const on = len > .1; a0.set(want.x, 0, want.z).multiplyScalar(on ? WALK : 0); pace.lerp(a0, 1 - Math.exp(-dt * (on ? 13 : 11))); h.pos.addScaledVector(pace, dt); if (on) h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 13)); const v = pace.length();
      if (on || now === 'Run' && v > 1.7) play('Run', .2, Math.max(.5, v / WALK)); else if ((now !== 'Evade' || v < 1.2) && !(now === 'Settle' && acts.Settle.time < .94)) play('Idle', .32);  // 回避のあとは、すべりが止まるまで低い姿勢のまま
    } else if (len > .1) { h.yaw += angleTo(h.yaw, to) * (1 - Math.exp(-dt * 16)); h.pos.x += want.x * WALK * dt; h.pos.z += want.z * WALK * dt; play('Run', .14, Math.max(.6, len));  // 動きの歩幅は WALK と同じ速さで作ってある
    }
    else play('Idle', .26);
    const r = Math.hypot(h.pos.x, h.pos.z); if (r > limit) { h.pos.x *= limit / r; h.pos.z *= limit / r; }
    const run = now === 'Run' && h.dodge <= 0 && !h.move && dt > 0, bank = run ? THREE.MathUtils.clamp(-angleTo(before, h.yaw) / dt * .05, -.34, .34) : 0; h.bank += (bank - h.bank) * (1 - Math.exp(-dt * (run ? 9 : 16))); if (smooth) { const d = angleTo(before, h.yaw); if (Math.abs(d) > dt * 14) turn = angleTo(0, turn - d); const f = MOVES[h.move]?.kata ? 15 : 26 /* 型は、ふり向きをゆっくりつなぐ */, e = spun + f * turn, k = Math.exp(-f * dt); turn = (turn + e * dt) * k; spun = (spun - f * e * dt) * k; } root.rotation.set(0, h.yaw + turn, h.bank, 'YXZ');  // 曲がる側へ体を傾ける
     if (smooth) smooth.update(mixer, dt); else mixer.update(dt); if (arrow && !(h.clock < MOVES[h.move]?.loose)) arrow.scale.setScalar(.001); track(); return live;
  };
  return h;
}

/** 撃ちながら歩くときの足。上半身の動きに重ね、8方向の歩きのうち、進む向きに近い2つを混ぜる */
const LEGS = /^(Hips|Thigh|Shin|Boot)/, WAIST = /^(Hips|Spine|Thigh|Shin|Boot)/;  // WAIST: 腰を進む向きへひねる主人公（waist: true）。みぞおちで、ひねりをもどす
function createLegs(mixer, clip, kit) {
  const only = c => { c = c.clone(); c.name += 'Legs'; c.tracks = c.tracks.filter(t => (kit.waist ? WAIST : LEGS).test(t.name)); return c; }, stand = mixer.clipAction(only(clip('Auto'))), ways = kit.strides.map(n => mixer.clipAction(only(clip(n)))), all = [stand, ...ways], mix = all.map(() => 0); let on = false, beat = 0;
  return {
    start() { if (on) return; on = true; mix.fill(0); mix[0] = 1; for (const [i, a] of all.entries()) { a.reset(); a.timeScale = 0; a.setEffectiveWeight(mix[i]); a.play(); } },
    stop() { if (!on) return; on = false; for (const a of all) a.stop(); },
    walk(pace, yaw, dt, clock) {
      const v = pace.length(), go = Math.min(1, v / 1.1), k = 1 - Math.exp(-dt * 14), T = ways[0].getClip().duration, turn = v > .05 ? (Math.atan2(pace.x, pace.z) - yaw) / (Math.PI / 4) : 0, at = (turn % 8 + 8) % 8, lo = Math.floor(at) % 8, f = at - Math.floor(at);
      beat = (beat + dt * Math.max(.55, v / (kit.pace ?? 3.2))) % T;  // 足の動きを作ったときの速さ（blender の PACE）
      if (kit.waist) stand.time = clock % stand.getClip().duration;  // 立って撃つときの足さばきを、上半身の構えに合わせる
      for (const [i, a] of all.entries()) { const want = !i ? 1 - go : i - 1 === lo ? (1 - f) * go : i - 1 === (lo + 1) % 8 ? f * go : 0; mix[i] += (want - mix[i]) * k; a.setEffectiveWeight(mix[i]); if (i) a.time = beat; }
    },
  };
}

/** 動きのつなぎ目をなめらかにする。切りかえた瞬間の姿勢と勢いのずれをおぼえ、ばねのように 0 へもどす（2つの動きを混ぜないので、槍や足が中途はんぱな形にならない） */
function createSmooth(root) {
  const bones = []; root.traverse(o => { if (o.isBone) bones.push({ o, slide: o.name === 'Hips' || o.name === 'Glaive', q: new THREE.Quaternion(), p: new THREE.Vector3(), q1: o.quaternion.clone(), p1: o.position.clone(), w: new THREE.Vector3(), u: new THREE.Vector3(), x: new THREE.Vector3(), v: new THREE.Vector3(), y: new THREE.Vector3(), s: new THREE.Vector3() }); });
  const q = new THREE.Quaternion(), e = new THREE.Vector3(), LAG = 1 / 60; let fade = 0, top = 9 /* 引きつぐ勢いの上限（ラジアン/秒） */, stiff = 20, lively = false, seen = false;
  /** 回転 ⇔ 軸×角度 */
  const log = (r, out) => { if (r.w < 0) r.set(-r.x, -r.y, -r.z, -r.w); const s = Math.hypot(r.x, r.y, r.z); return out.set(r.x, r.y, r.z).multiplyScalar(s < 1e-6 ? 2 : 2 * Math.atan2(s, r.w) / s); }, exp = (w, r) => { const a = w.length(), k = a < 1e-6 ? .5 : Math.sin(a / 2) / a; return r.set(w.x * k, w.y * k, w.z * k, Math.cos(a / 2)); };
  const spring = (x, v, dt) => { const k = Math.exp(-stiff * dt); e.copy(x).multiplyScalar(stiff).add(v); x.addScaledVector(e, dt).multiplyScalar(k); v.addScaledVector(e, -stiff * dt).multiplyScalar(k); };
  return {
    cut(t, limit = 9) { fade = Math.max(t, .05); top = limit; },
    clear() { fade = 0; lively = seen = false; for (const b of bones) for (const k of ['x', 'v', 'y', 's', 'w', 'u']) b[k].set(0, 0, 0); },
    update(mixer, dt) {
      if (dt <= 0) return;  // 当たった瞬間の一時停止では、見えている姿勢のまま止める
      if (seen) for (const b of bones) { b.o.quaternion.copy(b.q); if (b.slide) b.o.position.copy(b.p); }  // ずらす前の姿勢にもどしてから、動きを進める
      mixer.update(dt);
      if (fade && seen) {  // 切りかわった。見えていた姿勢 q1 と勢い w を引きつぐ
        stiff = THREE.MathUtils.clamp(3.2 / fade, 11, 34); fade = 0; lively = true;
        for (const b of bones) { log(q.copy(b.o.quaternion).invert().premultiply(b.q1), b.x); b.v.copy(b.w).clampLength(0, top); if (b.slide) { b.y.copy(b.p1).sub(b.o.position); b.s.copy(b.u).clampLength(0, 2); } }
      }
      fade = 0; let most = 0; const k = 1 - Math.exp(-dt / LAG);
      for (const b of bones) {
        b.q.copy(b.o.quaternion); if (b.slide) b.p.copy(b.o.position);
        if (lively) { spring(b.x, b.v, dt); most = Math.max(most, b.x.lengthSq(), b.v.lengthSq() * .01, b.y.lengthSq(), b.s.lengthSq() * .01); b.o.quaternion.premultiply(exp(b.x, q)); if (b.slide) { spring(b.y, b.s, dt); b.o.position.add(b.y); } }
        if (seen) { log(q.copy(b.q1).invert().premultiply(b.o.quaternion), e); b.w.lerp(e.divideScalar(dt), k); if (b.slide) b.u.lerp(e.copy(b.o.position).sub(b.p1).divideScalar(dt), k); } b.q1.copy(b.o.quaternion); if (b.slide) b.p1.copy(b.o.position);
      }
      if (lively && most < 1e-7) lively = false; seen = true;
    },
    /** 自動チェック用: いちばん大きいずれ（度） */
    get most() { return Math.max(...bones.map(b => b.x.length())) * 57.3; }
  };
}
