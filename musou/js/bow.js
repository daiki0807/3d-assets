// HAYATE の光の矢。放つ・飛ぶ・貫く・空から降る、を受け持つ。矢は1回の描画にまとめてある
import * as THREE from 'three';

const MAX = 220, UP = new THREE.Vector3(0, 1, 0), FWD = new THREE.Vector3(0, 0, 1);

function look(length, width, head) {
  // 矢じりと、うしろへ消える光のすじ。十字に組んだ板なので、どこから見ても見える
  const g = new THREE.BufferGeometry(), p = [], k = [], quad = (ax, w0, w1, z0, z1, a0, a1) => { const v = (w, z, a) => { p.push(ax ? 0 : w, ax ? w : 0, z); k.push(Math.sign(w), a); }; v(-w0, z0, a0); v(w0, z0, a0); v(w1, z1, a1); v(-w0, z0, a0); v(w1, z1, a1); v(-w1, z1, a1); };
  for (const ax of [0, 1]) { quad(ax, width * .25, width, -length, -.1, 0, .9); quad(ax, head, head * .3, -.22, .22, 1, 1.4); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('k', new THREE.Float32BufferAttribute(k, 2)); return g;
}

/** onHit(当たった数, 倒した数, 強い矢か, たまるゲージ) は、矢が敵に当たったコマに呼ばれる。kind: 矢が出る骨と、光の色（KESTREL の弾にも使う。gun.js） */
export function createBow(scene, root, horde, fx, onHit, { nock: from_ = 'Arrow', tint = { value: new THREE.Color(.05, .55, .95) } } = {}) {
  const mesh = new THREE.InstancedMesh(look(2.6, .035, .075), new THREE.ShaderMaterial({ uniforms: { tint }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false,
    vertexShader: 'attribute vec2 k; varying vec2 v; void main() { v = k; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform vec3 tint; varying vec2 v; void main() { float c = 1. - abs(v.x); float a = v.y * v.y * (.35 + .65 * c); gl_FragColor = vec4(mix(tint, vec3(.75, 1., 1.), c * min(v.y, 1.)) * a * 1.5, 1.); }' }), MAX);
  mesh.frustumCulled = false; mesh.renderOrder = 6; mesh.count = 0; scene.add(mesh);
  const nock = root.getObjectByName(from_), list = [], m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), from = new THREE.Vector3();
  const live = z => !z.away && z.state !== 'off' && z.state !== 'dead' && !(z.state === 'rise' && z.t < .5), tall = z => z.pos.y + (z.k.high < 1 ? z.k.high : z.boss ? 1.6 : z.kind === 'brute' ? 1.45 : 1.15), lying = z => !z.boss && z.pos.y < .4 && (z.state === 'down' && z.t > .35 && z.t < 2.2 || z.state === 'leap' && z.t > 1.1 && z.t < 2.2);
  const api = { list, lying, rain: 0, sky: 0 };
  const add = o => { if (list.length < MAX) list.push({ age: 0, gone: 0, hit: new Set(), ...o }); }; api.add = add;
  api.clear = () => { list.length = 0; mesh.count = 0; };
  api.nock = () => nock.getWorldPosition(new THREE.Vector3());

  /** 矢を放つ。aimed はねらった敵（いなければ null） */
  api.loose = (shot, yaw, at, aimed) => {
    nock.getWorldPosition(from);
    if (shot.rain) return api.storm(shot, yaw, at);
    if (shot.seek) {  // 浮いた敵から順に1本ずつ。余った矢は、足もとの敵と地面へ扇に
      const near = horde.all.filter(z => live(z) && z.pos.distanceTo(at) < shot.range).sort((x, y) => (y.pos.y > .5) - (x.pos.y > .5) || x.pos.distanceToSquared(at) - y.pos.distanceToSquared(at)).slice(0, shot.count);
      for (let i = 0; i < shot.count; i++) { const z = near[i], w = yaw + (i / (shot.count - 1) - .5) * 2 * shot.spread, v = z ? a.set(z.pos.x, tall(z), z.pos.z).sub(from).normalize().clone() : new THREE.Vector3(Math.sin(w), -.42, Math.cos(w)).normalize(); add({ p: from.clone(), v: v.multiplyScalar(shot.speed), shot, left: shot.pierce, life: shot.range * 1.3 / shot.speed, to: z || null }); }
      return;
    }
    const x = Math.sin(yaw), z = Math.cos(yaw), y = aimed ? THREE.MathUtils.clamp((tall(aimed) - from.y) / Math.max(1.5, aimed.pos.distanceTo(at)), -.35, .3) : -.012;
    for (let i = 0; i < shot.count; i++) { const w = shot.count > 1 ? (i / (shot.count - 1) - .5) * 2 * shot.spread : 0, c = Math.cos(w), n = Math.sin(w); add({ p: from.clone(), v: new THREE.Vector3(x * c + z * n, y, z * c - x * n).normalize().multiplyScalar(shot.speed), shot, left: shot.pierce, life: shot.range / shot.speed }); }
  };

  /** 天へ射た矢が無数に分かれて降る。まわりの敵には必ず1本ずつ、残りは地面へ */
  api.storm = (shot, yaw, at) => {
    const mid = new THREE.Vector3(at.x + Math.sin(yaw) * 2.2, 0, at.z + Math.cos(yaw) * 2.2), prey = horde.all.filter(z => live(z) && z.pos.distanceTo(mid) < shot.reach);
    add({ p: from.clone(), v: new THREE.Vector3(Math.sin(yaw) * .57, .82, Math.cos(yaw) * .57).multiplyScalar(44), shot, left: 0, life: .5, big: 2.2 });
    const fall = (to, x, z, wait, prize) => add({ p: new THREE.Vector3(), v: new THREE.Vector3(), shot, left: 1, life: 9, wait, to, x, z, prize, falling: true, big: prize ? 1.5 : 1 });
    prey.forEach((z, i) => fall(z, z.pos.x, z.pos.z, .42 + .95 * (i + Math.random()) / Math.max(prey.length, 1), true));
    for (let i = 0; i < shot.count; i++) { const c = Math.random() * 6.283, r = Math.sqrt(Math.random()) * shot.reach; fall(null, mid.x + Math.sin(c) * r, mid.z + Math.cos(c) * r, .38 + Math.random() * 1.25, false); }
  };

  function strike(o, z) {
    o.hit.add(z); from.copy(o.falling ? a.set(z.pos.x - (Math.random() - .5), 0, z.pos.z - (Math.random() - .5)) : a.set(z.pos.x - o.v.x * .04, 0, z.pos.z - o.v.z * .04)); const t = o.shot, dead = horde.strike(z, from, z.boss ? t.lord ?? t.power : t.power, t.push, !!t.blow || !!t.rain, 0, t.rain ? 3 + Math.random() * 2 : t.seek ? z.pos.y > .5 ? -9 : 1.5 : 0, 0, t.rain ? 'pierce' : t.near && o.age < t.near / t.speed ? 'break' : '');
    if (z.guarded) { o.life = 0; return [0, 0]; }
    fx.hit(z, b.copy(z.pos).sub(from).setY(0).normalize(), !!t.blow || !!t.rain); return [dead ? 1 : 0, 1];
  }
  /** 矢を dt 秒進める */
  api.update = dt => {
    let kill = 0, hits = 0, gain = 0, strong = false; const count = (r, o) => { kill += r[0]; hits += r[1]; if (!o.shot.rain) gain += (r[1] * 2.5 + r[0] * 2) * (o.shot.gain ?? 1); };
    for (const o of list) {
      if (o.falling && o.life > 0 && o.to?.away && o.to.state !== 'off' && o.to.state !== 'dead') { o.wait = Math.max(o.wait - dt, .01); continue; }  // 骸大将が跳んでいる間は、降りるまで待って降らせる
      if (o.wait > 0) { if ((o.wait -= dt) > 0) continue; if (o.to) { if (!live(o.to)) o.to = null; else { o.x = o.to.pos.x; o.z = o.to.pos.z; } } o.p.set(o.x - .5, 15, o.z - 1.4); o.v.set(.5, -15, 1.4).normalize().multiplyScalar(52); }
      if (o.gone > 0) { o.gone -= dt; continue; }
      o.age += dt; if (o.falling && o.to && live(o.to)) { const k = o.p.y / 15; o.x = o.to.pos.x; o.z = o.to.pos.z; o.p.x = o.x - .5 * k; o.p.z = o.z - 1.4 * k; }
      if (o.to && o.shot.seek && live(o.to)) o.v.copy(a.set(o.to.pos.x, tall(o.to), o.to.pos.z).sub(o.p)).normalize().multiplyScalar(o.shot.speed);
      a.copy(o.p); o.p.addScaledVector(o.v, dt);
      if (o.falling) { const low = o.to && live(o.to) ? tall(o.to) * .6 : .04; if (o.p.y <= low) { if (o.to && live(o.to)) { count(strike(o, o.to), o); strong = true; } o.p.y = Math.max(o.p.y, .04); fx.spark(o.p, o.prize ? 9 : 3); o.gone = .32; o.life = 0; o.stuck = true; } continue; }
      if (o.left > 0) {  // 通った線の近くにいる敵へ、手前から順に
        const dx = o.p.x - a.x, dz = o.p.z - a.z, len = Math.hypot(dx, dz) || 1e-6, near = [];
        for (const z of horde.all) { if (!live(z) || o.hit.has(z) || lying(z)) continue; const x = z.pos.x - a.x, w = z.pos.z - a.z, t = THREE.MathUtils.clamp((x * dx + w * dz) / (len * len), 0, 1); if (Math.hypot(x - dx * t, w - dz * t) < z.k.r + .24 && a.y + (o.p.y - a.y) * t < z.pos.y + (z.boss ? 3 : z.kind === 'brute' ? 2.6 : 2.1) && a.y + (o.p.y - a.y) * t > z.pos.y - .2) near.push([t, z]); }
        near.sort((x, y) => x[0] - y[0]); for (const [, z] of near) { count(strike(o, z), o); strong ||= !!o.shot.blow; if (!horde.still && --o.left <= 0 || o.life <= 0) { o.life = 0; break; } }
      }
      if (o.p.y < .05 && o.life > 0) { o.p.y = .05; fx.spark(o.p, 4); o.life = 0; o.gone = .25; o.stuck = true; }
      if (Math.hypot(o.p.x, o.p.z) > 30) o.life = 0;
    }
    let n = 0; for (let i = list.length - 1; i >= 0; i--) { const o = list[i]; if (!(o.wait > 0) && o.gone <= 0 && o.age >= o.life) { list[i] = list[list.length - 1]; list.pop(); } }
    for (const o of list) { if (o.wait > 0) continue; q.setFromUnitVectors(FWD, a.copy(o.v).normalize()); const w = (o.big || 1) * (o.gone > 0 ? o.gone / .32 : 1), l = o.stuck ? .5 : Math.min(1, o.age * 38 / 2.6 + .12); mesh.setMatrixAt(n++, m.compose(o.p, q, s.set(w, w, l * (o.big > 2 ? 1.6 : 1)))); }
    mesh.count = n; mesh.instanceMatrix.needsUpdate = true; if (hits) onHit(hits, kill, strong, gain);
  };
  return api;
}

/** 刀の炎（kagero/flame.js）と同じ呼び方で使える、HAYATE の光。矢をつがえた所へ光を集め、地面から光の粒を噴く */
export function createGlow(bow, fx) { return { burn: false, cut: false, ring: false, charge: 0, tip: bow.nock, erupt: (at, r, n, tall = 1) => fx.spout(at, r, n, tall), update() {} }; }
