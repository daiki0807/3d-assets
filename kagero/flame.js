// 刀の炎。刀身で燃える炎、斬った軌道に残る炎、前へ飛ぶ斬撃、地面を走る火柱、噴き出す炎と火の粉、まわりを照らす明かり。
//   const flame = createFlame(scene, hero);  毎フレーム flame.update(秒, camera)
//   flame.burn = true で火がつき、false で消える。flame.level は今の火の強さ（0〜1）。
//   flame.charge（0〜1）で刀の炎をふくらませる。flame.ring = true のあいだに斬り終わると、斬撃が前ではなく四方へ輪になって広がる。
//   flame.cut = false にすると、刀を速く動かしても斬撃を出さない（走って振り向いたときなど）。
//   flame.erupt(中心, 半径, 本数) で、地面から輪の形に火柱を噴き上げる。
//   flame.shock は斬った衝撃の強さ（1から0へ減る）。画面のゆれなどに使う。
import * as THREE from 'three';

const GRIP = new THREE.Vector3(-.201, .838, .008), BLADE = new THREE.Vector3(-.16, -.56, .81).normalize();  // rig.py と同じ値
const ROOT = .15, TIP = .97, PUFFS = 1000, SPARKS = 460, TRAIL = 110, TRAIL_LIFE = .46, WAVE_LIFE = .78, WAVE_REACH = 2.3;
const NOISE = `
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.), f.x), f.y); }
float fbm(vec2 p) { return noise(p) * .55 + noise(p * 2.03 + 7.1) * .29 + noise(p * 4.1 + 3.7) * .16; }
`, FIRE = 'vec3 fire(float x) { x = clamp(x, 0., 1.); vec3 c = mix(vec3(.34, .02, .01), vec3(.93, .20, .02), smoothstep(.0, .34, x)); c = mix(c, vec3(1., .56, .08), smoothstep(.28, .62, x)); return mix(c, vec3(1., .95, .70), smoothstep(.62, 1., x)); }', GHOST = 'vec3 fire(float x) { x = clamp(x, 0., 1.); vec3 c = mix(vec3(.01, .05, .22), vec3(.03, .30, .78), smoothstep(.0, .34, x)); c = mix(c, vec3(.18, .74, .98), smoothstep(.28, .62, x)); return mix(c, vec3(.82, 1., .98), smoothstep(.62, 1., x)); }', VIOLET = 'vec3 fire(float x) { x = clamp(x, 0., 1.); vec3 c = mix(vec3(.07, .01, .24), vec3(.34, .08, .86), smoothstep(.0, .34, x)); c = mix(c, vec3(.62, .36, 1.), smoothstep(.28, .62, x)); return mix(c, vec3(.95, .88, 1.), smoothstep(.62, 1., x)); }';
let tint = FIRE;
const material = (uniforms, vertexShader, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader: NOISE + tint + fragmentShader, transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
const rnd = (a = 1, b) => b === undefined ? (Math.random() * 2 - 1) * a : a + Math.random() * (b - a);

/** 1枚ずつカメラを向く四角の集まり */
function sprites(count, uniforms, fragment) {
  const g = new THREE.InstancedBufferGeometry(), a = {}; g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (const [k, n] of [['at', 3], ['vel', 3], ['info', 4]]) { a[k] = new THREE.InstancedBufferAttribute(new Float32Array(count * n), n).setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a[k]); }
  g.instanceCount = 0;
  const mesh = new THREE.Mesh(g, material(uniforms, `
    attribute vec3 at, vel; attribute vec4 info; varying vec2 p; varying vec3 k; varying float high; uniform float stretch;
    void main() {
      p = position.xy; k = info.yzw; vec4 c = viewMatrix * vec4(at, 1.); vec2 d = (viewMatrix * vec4(vel, 0.)).xy; float l = length(d); d = l > .001 ? d / l : vec2(0, 1);
      c.xy += (vec2(d.y, -d.x) * p.x + d * p.y * (1. + min(l * stretch, 5.))) * info.x; high = (inverse(viewMatrix) * c).y; gl_Position = projectionMatrix * c;
    }`, fragment)); mesh.frustumCulled = false; mesh.renderOrder = 5;
  const list = []; let next = 0;
  return {
    mesh, list,
    add(at, vel, size, life, heat) { const o = { at: at.clone(), vel: vel.clone(), size, life, heat, age: 0, seed: Math.random() }; if (list.length < count) list.push(o); else { list[next] = o; next = (next + 1) % count; } },
    update(dt, drag, lift, grow) {
      let n = 0; const k = Math.exp(-drag * dt);
      for (let i = list.length - 1; i >= 0; i--) {
        const o = list[i]; o.age += dt; if (o.age >= o.life) { list[i] = list[list.length - 1]; list.pop(); continue; }
        o.vel.multiplyScalar(k); o.vel.y += lift * dt; o.at.addScaledVector(o.vel, dt); if (o.at.y < .01) { o.at.y = .01; o.vel.y = Math.abs(o.vel.y) * .3; }
      }
      for (const o of list) { const x = o.age / o.life; a.at.setXYZ(n, o.at.x, o.at.y, o.at.z); a.vel.setXYZ(n, o.vel.x, o.vel.y, o.vel.z); a.info.setXYZW(n++, o.size * (1 + grow * x), x, o.seed, o.heat); }
      g.instanceCount = n; for (const q of Object.values(a)) q.needsUpdate = true;
    }
  };
}

/** o を書くと、ほかの武器にも付けられる: bone 手の骨、grip と blade 握りの位置と刃の向き（体の座標）、root と tip 刃の始まりと先、size 炎の大きさ、ghost 青い鬼火にする、violet 紫の光にする、wave: false で斬撃を飛ばさない */
export function createFlame(scene, hero, { bone = 'HandL', grip = GRIP, blade = BLADE, root: near = ROOT, tip: end = TIP, size: big = 1, ghost = false, violet = false, wave = true } = {}) {
  tint = ghost ? GHOST : violet ? VIOLET : FIRE; let hand, root, tip; const time = { value: 0 }, level = { value: 0 }, group = new THREE.Group(); scene.add(group);
  hero.traverse(o => {
    if (!o.isSkinnedMesh) return; const i = o.skeleton.bones.findIndex(b => b.name === bone); if (i < 0 || hand) return;
    hand = o.skeleton.bones[i]; const at = d => grip.clone().addScaledVector(blade, d).applyMatrix4(o.skeleton.boneInverses[i]); root = at(near); tip = at(end);
  });

  // ちぎれて上がる炎
  const puffs = sprites(PUFFS, { time, stretch: { value: .5 } }, `
    varying vec2 p; varying vec3 k; varying float high; uniform float time;
    void main() {
      float x = k.x, s = k.y * 37.; vec2 q = p; q.x += (noise(vec2(p.y * 1.6 - time * 5., s)) - .5) * .7 * (p.y + 1.); q.x *= 1. + .55 * (p.y + .2);
      float d = 1. - length(q * vec2(1.15, 1.)); float n = fbm(p * 1.7 + vec2(s, s - time * 3.2)); float v = d * 1.45 - (1. - n) * .95 - x * x * .7 + .10;
      float a = smoothstep(.0, .55, v) * smoothstep(0., .10, x) * (1. - smoothstep(.35, 1., x)) * mix(.85, .55, k.z) * smoothstep(.0, .14, high); if (a < .004) discard;
      vec3 c = fire((v * .85 + .22 + k.z * .12 - x * .30) * mix(.12, 1., smoothstep(.0, .80, a))); gl_FragColor = vec4(c * a, a * .30);
    }`);
  // 火の粉
  const sparks = sprites(SPARKS, { time, stretch: { value: 1.6 } }, `
    varying vec2 p; varying vec3 k; uniform float time;
    void main() { float a = smoothstep(1., .1, length(p)) * (1. - k.x * k.x) * (.7 + .3 * sin(time * 40. + k.y * 60.)); gl_FragColor = vec4(fire(1. - k.x * .7) * a, a * .3); }`);
  // 刀身をつつむ炎
  const COLS = 40, wrapPos = new THREE.BufferAttribute(new Float32Array((COLS + 1) * 9), 3).setUsage(THREE.DynamicDrawUsage), wrapUv = [], wrapIdx = [];
  for (let i = 0; i <= COLS; i++) { wrapUv.push(i / COLS, -1, i / COLS, 0, i / COLS, 1); if (i < COLS) for (const j of [0, 1]) { const o = i * 3 + j; wrapIdx.push(o, o + 1, o + 3, o + 1, o + 4, o + 3); } }
  const wg = new THREE.BufferGeometry(); wg.setAttribute('position', wrapPos); wg.setAttribute('uv', new THREE.Float32BufferAttribute(wrapUv, 2)); wg.setIndex(wrapIdx);
  const wrap = new THREE.Mesh(wg, material({ time, level }, `varying vec2 p; void main() { p = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`, `
    varying vec2 p; uniform float time, level;
    void main() {
      float on = smoothstep(p.x - .12, p.x + .02, level * 1.14), y = abs(p.y); float n = fbm(vec2(p.x * 9. - time * 4.6, p.y * 1.3 + time * .7)), m = fbm(vec2(p.x * 20. - time * 8., p.y * 2.6 - 4.));
      float v = (1. - y) * 1.25 - (1. - n) * .95 + (m - .5) * .35; v *= smoothstep(-.02, .10, p.x) * (1. - smoothstep(.93, 1., p.x)); float core = smoothstep(.26, .0, y) * .75;
      float a = max(smoothstep(.0, .40, v) * .9, core * (1. - smoothstep(.97, 1., p.x))) * on; if (a < .004) discard; vec3 c = fire(v * 1.25 + core * .9 + .12); gl_FragColor = vec4(c * a, a * .55);
    }`)); wrap.frustumCulled = false; wrap.renderOrder = 4;
  // 斬った軌道に残る炎
  const tPos = new THREE.BufferAttribute(new Float32Array(TRAIL * 6), 3).setUsage(THREE.DynamicDrawUsage), tInfo = new THREE.BufferAttribute(new Float32Array(TRAIL * 8), 4).setUsage(THREE.DynamicDrawUsage), tIdx = [];
  for (let i = 0; i < TRAIL - 1; i++) tIdx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', tPos); tg.setAttribute('info', tInfo); tg.setIndex(tIdx); tg.setDrawRange(0, 0);
  const crescent = (geometry, old) => new THREE.Mesh(geometry, material({ time, old }, `attribute vec4 info; varying vec4 k; varying float high; uniform float old; void main() { k = info; high = (modelMatrix * vec4(position, 1.)).y; if (old >= 0.) k.x = old; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`, `
    varying vec4 k; varying float high; uniform float time;
    void main() {
      float x = k.x, v = k.y, n = fbm(vec2(k.w * 3.2 - time * 1.2, v * 3.4 - time * 2.6)), m = fbm(vec2(k.w * 1.3, v * 9. - time * 5.));
      float lick = fbm(vec2(k.w * 5.5 - time * 2., v * 1.6 - time * 3.4)), rim = .62 + lick * .40 + x * .06; float body = pow(smoothstep(.05, .66, v), 1.5) * (1. - smoothstep(rim - .16, rim, v)); float e = body * (1.45 - x * .60) * k.z - (1. - n) * (.42 + x * 1.05) - (1. - m) * .42 + .10;
      float a = smoothstep(.0, .34, e) * (1. - smoothstep(.6, 1., x)) * smoothstep(.0, .22, high); if (a < .004) discard; vec3 c = fire(e * 1.25 + .22 - x * .50); gl_FragColor = vec4(c * a, a * .55);
    }`)), arc = crescent(tg, { value: -1 }); arc.frustumCulled = false; arc.renderOrder = 3;
  // 前へ飛ぶ斬撃。斬り終わりに、軌道の形を写しとって飛ばす
  const waves = [0, 1, 2].map(() => { const g = new THREE.BufferGeometry(), old = { value: 0 }; g.setAttribute('position', tPos.clone()); g.setAttribute('info', tInfo.clone()); g.setIndex(tIdx); const mesh = crescent(g, old); mesh.frustumCulled = false; mesh.renderOrder = 6; mesh.visible = false; group.add(mesh); return { mesh, old, age: 9, dir: new THREE.Vector3(), mid: new THREE.Vector3(), foot: new THREE.Vector3(), owed: 0 }; });
  const light = new THREE.PointLight(ghost ? 0x3f9dff : violet ? 0x8a4dff : 0xff7a26, 0, 5.5, 1.6); group.add(arc, wrap, puffs.mesh, sparks.mesh, light);

  const A = new THREE.Vector3(), B = new THREE.Vector3(), A0 = new THREE.Vector3(), B0 = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3(), d0 = new THREE.Vector3(), d1 = new THREE.Vector3(), at = new THREE.Vector3(), v = new THREE.Vector3(), side = new THREE.Vector3(), view = new THREE.Vector3(), axis = new THREE.Vector3(), swing = new THREE.Vector3();
  const trail = []; let fresh = true, owed = 0, nextWave = 0, across = new THREE.Vector3(), length = 0, flash = 0, hot = false;
  const api = {
    burn: false, ring: false, cut: true, charge: 0, level: 0, flash: 0, shock: 0, light,
    /** 刀の先のほうの位置 */
    tip() { return hand.localToWorld(v.copy(root).lerp(tip, .7)).clone(); },
    /** 地面の輪（中心 at、半径 r）から、n 本の火柱を噴き上げる */
    erupt(at, r, n, tall = 1) { for (let i = 0; i < n; i++) { const c = Math.random() * Math.PI * 2, x = Math.cos(c), z = Math.sin(c), q = new THREE.Vector3(at.x + x * (r + rnd(.3)), .05, at.z + z * (r + rnd(.3))); for (let j = 0; j < 3; j++) puffs.add(q, new THREE.Vector3(x * 2 + rnd(.5), rnd(3, 11) * tall, z * 2 + rnd(.5)), rnd(.14, .30) * (.6 + .4 * tall), rnd(.35, .75), 1); if (i % 2) sparks.add(q, new THREE.Vector3(x * 3 + rnd(2), rnd(4, 9) * tall, z * 3 + rnd(2)), rnd(.008, .018), rnd(.6, 1.5), 1); } },
    update(dt, camera) {
      if (!hand || dt <= 0) return; hand.updateWorldMatrix(true, false); A.copy(root).applyMatrix4(hand.matrixWorld); B.copy(tip).applyMatrix4(hand.matrixWorld); if (fresh) { A0.copy(A); B0.copy(B); fresh = false; }
      time.value += dt; api.level = level.value = THREE.MathUtils.clamp(level.value + (api.burn ? dt / .38 : -dt / .7), 0, 1); const lit = level.value, L = B.distanceTo(A);
      swing.copy(B).sub(B0).divideScalar(dt); const speed = swing.length(), power = Math.min(THREE.MathUtils.smoothstep(speed, 9, 24), api.cut ? 1 : .2) * lit; d0.copy(B0).sub(A0).normalize(); d1.copy(B).sub(A).normalize(); const angle = d0.angleTo(d1); axis.crossVectors(d0, d1).normalize();
      // 1コマのあいだに通った道すじを細かく分けて、炎のすきまをなくす
      const steps = Math.max(1, Math.min(14, Math.ceil(angle / .045))), pose = f => { a.lerpVectors(A0, A, f); d.copy(d0); if (angle > 1e-4) d.applyAxisAngle(axis, angle * f); b.copy(a).addScaledVector(d, L); };
      for (const q of trail) q.age += dt; while (trail.length && trail[0].age > TRAIL_LIFE) trail.shift();
      // 続けて斬るとき、前の軌道の終わりと次の始まりが線でつながらないように、見えない点をはさむ
      if (power > .02 && trail.length && trail[trail.length - 1].power === 0) { pose(0); trail.push({ a: a.clone().addScaledVector(d, L * .22), d: d.clone(), L: L * .78, age: dt, power: 0, length }); }
      if (power > .02 || (trail.length && trail[trail.length - 1].power > 0)) for (let i = 1; i <= steps; i++) { pose(i / steps); length += speed * dt / steps; trail.push({ a: a.clone().addScaledVector(d, L * .22), d: d.clone(), L: L * .78, age: dt * (1 - i / steps), power, length }); if (trail.length > TRAIL) trail.shift(); }
      trail.forEach((q, i) => { const x = q.age / TRAIL_LIFE, rise = x * x * .16; for (const e of [0, 1]) { const o = i * 2 + e; at.copy(q.a).addScaledVector(q.d, e ? q.L * (1.42 + x * .38) : -q.L * x * .1); tPos.setXYZ(o, at.x, at.y + rise, at.z); tInfo.setXYZW(o, x, e, q.power, q.length); } });
      tPos.needsUpdate = tInfo.needsUpdate = true; tg.setDrawRange(0, Math.max(0, trail.length - 1) * 6);
      // 刀身から出る炎。速く振るほど多く、振った向きへ流れる
      owed += dt * (lit * (190 + api.charge * 260) + power * 430); const n = Math.min(Math.floor(owed), 60); owed = Math.min(owed - n, 2);
      for (let i = 0; i < n; i++) {
        pose(Math.random()); const u = Math.random() ** .8; if (u > lit * 1.1) continue; at.lerpVectors(a, b, u); at.x += rnd(.012); at.y += rnd(.012); at.z += rnd(.012);
        v.copy(swing).multiplyScalar(u * rnd(.05, .20) * (power > .1 ? 1 : .4)); v.x += rnd(.16); v.y += rnd(.25, .8); v.z += rnd(.16); puffs.add(at, v, rnd(.04, .095) * big * (1 + power * .5 + api.charge * .55), rnd(.26, .54) * (1 + power * .35), power);
        if (Math.random() < .07 + power * .22) { v.copy(swing).multiplyScalar(u * rnd(.08, .38)); v.x += rnd(.7); v.y += rnd(.3, 1.7); v.z += rnd(.7); sparks.add(at, v, rnd(.004, .009), rnd(.4, 1.1), 1); }
      }
      // 斬る瞬間に、刀の向きへバッと噴き出す
      if (power > .75 && !hot) {
        hot = true; flash = 1; for (let i = 0; i < 60; i++) { pose(Math.random()); const u = rnd(.35, 1); at.lerpVectors(a, b, u); v.copy(d).multiplyScalar(rnd(.8, 4.2)).addScaledVector(swing, rnd(.04, .17)); v.x += rnd(.7); v.y += rnd(.7); v.z += rnd(.7); puffs.add(at, v, rnd(.06, .13), rnd(.26, .55), 1); }
        for (let i = 0; i < 170; i++) { pose(Math.random()); at.lerpVectors(a, b, rnd(.4, 1)); v.copy(d).multiplyScalar(rnd(.5, 5)).addScaledVector(swing, rnd(.03, .26)); v.x += rnd(1.2); v.y += rnd(1.4); v.z += rnd(1.2); sparks.add(at, v, rnd(.005, .011), rnd(.5, 1.3), 1); }
      }
      if (power < .25 && hot && !wave) hot = false;
      if (power < .25 && hot) {
        hot = false; api.shock = 1; const w = waves[nextWave]; nextWave = (nextWave + 1) % waves.length; w.age = 0; w.owed = 0; w.dir.set(0, 0, 1).transformDirection(hero.matrixWorld).setY(0).normalize(); w.mid.set(0, 0, 0); let k = 0;
        for (const q of trail) if (q.power > .3) { w.mid.addScaledVector(q.a, 1).addScaledVector(q.d, q.L * .7); k++; } w.mid.divideScalar(Math.max(k, 1)); w.foot.copy(A).setY(0); w.ring = api.ring; if (w.ring) { hand.getWorldPosition(w.foot); for (let o = hand; o; o = o.parent) if (o.name === 'Hips') o.getWorldPosition(w.foot); w.foot.y = 0; w.mid.set(w.foot.x, w.mid.y, w.foot.z); w.dir.set(0, 0, 0); }
        const g = w.mesh.geometry; g.attributes.position.array.set(tPos.array); g.attributes.info.array.set(tInfo.array); g.attributes.position.needsUpdate = g.attributes.info.needsUpdate = true; g.setDrawRange(0, Math.max(0, trail.length - 1) * 6);
        for (let i = 0; i < 64; i++) { const c = i / 64 * Math.PI * 2; at.copy(w.foot).addScaledVector(w.dir, -.35); at.x += Math.cos(c) * .3; at.z += Math.sin(c) * .3; at.y = .05; v.set(Math.cos(c), 0, Math.sin(c)).multiplyScalar(rnd(4.2, 6.4)); v.y = rnd(.1, .9); puffs.add(at, v, rnd(.07, .13), rnd(.3, .5), 1); if (i % 2) { v.y = rnd(1, 3.4); sparks.add(at, v, rnd(.005, .010), rnd(.5, 1.2), 1); } }
      }
      for (const w of waves) {
        w.age += dt; const x = w.age / WAVE_LIFE; w.mesh.visible = x < 1; if (x >= 1) continue; const gone = WAVE_REACH * (1 - (1 - x) ** (w.ring ? 2.2 : 1.35)), size = 1 + (w.ring ? .62 * gone : .4 * x); w.old.value = .10 + x * .88;
        w.mesh.scale.setScalar(size); w.mesh.position.copy(w.mid).multiplyScalar(1 - size).addScaledVector(w.dir, w.ring ? 0 : gone); across.set(w.dir.z, 0, -w.dir.x); if (w.ring) w.mesh.scale.y = 1 + .25 * x, w.mesh.position.y = w.mid.y * (1 - w.mesh.scale.y);
        w.owed += dt * (w.ring ? 620 : 260) * (1 - x * .5); while (w.owed > 1) { w.owed--; if (w.ring) { const c = Math.random() * Math.PI * 2; w.dir.set(Math.cos(c), 0, Math.sin(c)); } at.copy(w.foot).addScaledVector(w.dir, (w.ring ? 1.1 : .2) + gone + rnd(.22)).addScaledVector(across, rnd(.12 + x * .22)); at.y = .03; v.copy(w.dir).multiplyScalar(rnd(.2, 1.4)); v.x += rnd(.4); v.z += rnd(.4); v.y = rnd(2.2, 6.2) * (1 - x * .45); puffs.add(at, v, rnd(.08, .17), rnd(.3, .62), 1); if (w.ring) { const e = puffs.list[puffs.list.length - 1]; e.vel.y *= .55; } if (Math.random() < .35) { v.y *= 1.1; v.x += rnd(1); v.z += rnd(1); sparks.add(at, v, rnd(.005, .011), rnd(.5, 1.3), 1); } }
      }
      api.shock *= Math.exp(-dt * 7);
      flash *= Math.exp(-dt * 4.2); api.flash = flash; puffs.update(dt, 4.2, 2.6, .9); sparks.update(dt, 1.7, -3.2, 0);
      // 刀身をつつむ炎をカメラに向ける
      view.copy(camera.position).sub(A); view.normalize(); side.crossVectors(d1, view).normalize(); wrap.visible = lit > .001;
      for (let i = 0; i <= COLS; i++) { const u = i / COLS, w = (.105 + .06 * api.charge) * big * (.65 + .5 * Math.sin(Math.PI * Math.min(1, u * 1.05))) * (.9 + .1 * Math.sin(time.value * 19 + u * 11)); at.lerpVectors(A, B, u * 1.07 - .01).addScaledVector(view, .03); const up = .035 * u; for (const e of [-1, 0, 1]) wrapPos.setXYZ(i * 3 + e + 1, at.x + side.x * w * e, at.y + side.y * w * e + (e ? up : 0), at.z + side.z * w * e); }
      wrapPos.needsUpdate = true;
      light.position.lerpVectors(A, B, .55); light.position.y += .06; light.intensity = lit * (3.4 + api.charge * 3 + .8 * Math.sin(time.value * 23) + .6 * Math.sin(time.value * 37.7)) + flash * 17; A0.copy(A); B0.copy(B);
    }
  };
  return api;
}
