// GRAVISが飛びながら撃つ攻撃。光弾・衝撃波・重力弾の飛び方と、当たったときの光・かけら・音を受けもつ。
// 街の物はこわれず、人にも影響しない。
import * as THREE from 'three';

const KINDS = {
  bolt: { speed: 95, life: 1.5, wait: .13, size: 1 },
  wave: { speed: 42, life: 1.15, wait: .75, size: 2.4 },
  orb: { speed: 27, life: 3.4, wait: 1.3, size: 5 },
};
const CYAN = new THREE.Color(0x35dcff), GOLD = new THREE.Color(0xff8a35), VIOLET = new THREE.Color(0x8f6bff);
const glow = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false };
const UP = new THREE.Vector3(0, 1, 0), FRONT = new THREE.Vector3(0, 0, 1);
const V = () => new THREE.Vector3();

// 音は波形をその場で作る
function synth() {
  const ctx = new (window.AudioContext || window.webkitAudioContext)(), noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = noise.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return (type, from, to, len, gain, hiss = 0, cut = 1200) => {
    if (ctx.state === 'suspended') ctx.resume().catch(() => {});
    const t = ctx.currentTime, end = t + len, env = (v) => { const g = ctx.createGain(); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0008, end); g.connect(ctx.destination); return g; };
    const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, end); o.connect(env(gain)); o.start(t); o.stop(end);
    if (!hiss) return;
    const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(); n.buffer = noise; f.type = 'lowpass'; f.frequency.setValueAtTime(cut, t); f.frequency.exponentialRampToValueAtTime(90, end);
    n.connect(f).connect(env(hiss)); n.start(t); n.stop(end);
  };
}

export function createArsenal(scene, touch, solid, onBlast = () => {}) {
  const group = new THREE.Group(); scene.add(group);
  const a = V(), b = V(), c = V(), m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = V(), none = new THREE.Matrix4().makeScale(0, 0, 0);
  const wait = { bolt: 0, wave: 0, orb: 0 }; let clock = 0, shake = 0, voice = null, loud = false;
  const say = (...n) => { if (!loud) return; voice ??= synth(); voice(...n); };

  const cv = document.createElement('canvas'); cv.width = cv.height = 64;
  const x2 = cv.getContext('2d'), gr = x2.createRadialGradient(32, 32, 0, 32, 32, 32);
  for (const [k, o] of [[0, 1], [.12, .9], [.3, .36], [.6, .08], [1, 0]]) gr.addColorStop(k, `rgba(255,255,255,${o})`);
  x2.fillStyle = gr; x2.fillRect(0, 0, 64, 64);
  const soft = new THREE.CanvasTexture(cv);
  const add = (o) => { o.visible = false; o.frustumCulled = false; group.add(o); return o; };
  const flare = (color) => add(new THREE.Sprite(new THREE.SpriteMaterial({ ...glow, map: soft, color })));
  const place = 'gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);';

  // 光弾：進む向きに長くのびた光
  const boltGeo = new THREE.PlaneGeometry(1, 1), boltMat = new THREE.ShaderMaterial({
    ...glow, side: THREE.DoubleSide, vertexShader: `varying vec2 v; void main() { v = uv; ${place} }`,
    fragmentShader: 'varying vec2 v; void main() { float d = abs(v.x - .5) * 2., t = smoothstep(0., .75, v.y) * (1. - smoothstep(.9, 1., v.y)); gl_FragColor = vec4(vec3(.1, .75, 1.) * exp(-d * 4.) * 1.3 + vec3(1.) * exp(-d * d * 60.) * 1.4, t * (1. - d)); }',
  });
  // 衝撃波：お椀の形の波が三重に広がりながら進む
  const waveGeo = new THREE.SphereGeometry(1, 40, 10, 0, Math.PI * 2, 0, Math.PI * .36).rotateX(Math.PI / 2);
  const waveMat = () => new THREE.ShaderMaterial({
    ...glow, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, k: { value: 1 } }, vertexShader: `varying vec2 v; void main() { v = uv; ${place} }`,
    fragmentShader: 'uniform float t, k; varying vec2 v; void main() { float r = 1. - v.y, w = .72 + .28 * sin(v.x * 75.4 + sin(v.x * 31.4 + t * 9.) * 1.5 + t * 22.); float f = .07 * r + 1.5 * smoothstep(.55, .97, r) * (1. - smoothstep(.97, 1., r)) * w + .3 * exp(-pow((r - .55) * 13., 2.)); gl_FragColor = vec4(mix(vec3(.12, .7, 1.), vec3(.9, 1., 1.), smoothstep(.8, 1., r)), f * k); }',
  });
  // 重力弾：黒い芯のまわりが光り、輪が回る
  const ball = new THREE.SphereGeometry(1, 28, 18), hoop = new THREE.TorusGeometry(1, .022, 6, 56);
  const rim = (color) => new THREE.ShaderMaterial({
    ...glow, uniforms: { c: { value: color.clone() }, k: { value: 1 }, p: { value: 2.4 } },
    vertexShader: 'varying float f; void main() { vec4 w = modelViewMatrix * vec4(position, 1.); f = 1. - abs(dot(normalize(normalMatrix * normal), normalize(w.xyz))); gl_Position = projectionMatrix * w; }',
    fragmentShader: 'uniform vec3 c; uniform float k, p; varying float f; void main() { float e = pow(f, p); gl_FragColor = vec4(c + e * .6, e * k); }',
  });

  // 手もとの閃光
  const flashes = Array.from({ length: 3 }, () => ({ age: 9, size: 1, v: V(), o: flare(CYAN) }));
  const shots = [];
  const make = (kind, n, build) => { for (let i = 0; i < n; i++) shots.push({ kind, on: false, at: V(), dir: V(), speed: 0, age: 0, side: V(), spin: i, ...build() }); };
  make('bolt', touch ? 12 : 16, () => ({ parts: [add(new THREE.Mesh(boltGeo, boltMat)), flare(CYAN), flare(0xffffff)] }));
  make('wave', 3, () => ({ parts: [0, 1, 2].map(() => add(new THREE.Mesh(waveGeo, waveMat()))) }));
  make('orb', 3, () => ({ parts: [add(new THREE.Mesh(ball, new THREE.MeshBasicMaterial({ color: 0x05060f }))), add(new THREE.Mesh(ball, rim(VIOLET))), ...[0, 1, 2].map((i) => add(new THREE.Mesh(hoop, new THREE.MeshBasicMaterial({ ...glow, color: i % 2 ? CYAN : VIOLET })))), flare(VIOLET)] }));

  // 当たったときの光の玉・輪・きらめき
  const ringGeo = new THREE.RingGeometry(.55, 1, 56);
  const blasts = Array.from({ length: 12 }, () => ({
    age: 9, size: 1, len: .5, at: V(), shell: add(new THREE.Mesh(ball, rim(CYAN))), spark: flare(CYAN),
    ring: add(new THREE.Mesh(ringGeo, new THREE.ShaderMaterial({
      ...glow, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color() }, k: { value: 0 } }, vertexShader: `varying float r; void main() { r = length(position.xy); ${place} }`,
      fragmentShader: 'uniform vec3 c; uniform float k; varying float r; void main() { float d = (r - .55) / .45; gl_FragColor = vec4(c + pow(d, 6.) * .7, k * d * d * (1. - smoothstep(.94, 1., d))); }',
    }))),
  }));

  // 火花と石のかけら
  const bits = (n, geo, mat) => {
    const mesh = new THREE.InstancedMesh(geo, mat, n); mesh.frustumCulled = false; mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < n; i++) mesh.setMatrixAt(i, none);
    group.add(mesh); return { mesh, next: 0, live: 0, list: Array.from({ length: n }, () => ({ at: V(), v: V(), age: 9, len: 1, size: 0, floor: 0 })) };
  };
  const sparks = bits(touch ? 160 : 320, new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ ...glow }));
  const rocks = bits(touch ? 30 : 60, new THREE.DodecahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: 0x77797c, roughness: .95, flatShading: true }));
  for (let i = 0; i < sparks.list.length; i++) sparks.mesh.setColorAt(i, CYAN);
  const toss = (set, at, normal, speed, size, len, color) => {
    const i = set.next, p = set.list[i]; set.next = (i + 1) % set.list.length;
    p.at.copy(at); p.v.randomDirection().multiplyScalar(speed * (.35 + Math.random() * .65)).addScaledVector(normal, speed * .55);
    p.age = 0; p.len = len * (.5 + Math.random() * .5); p.size = size * (.5 + Math.random() * .8); set.live = Math.max(set.live, p.len);
    if (color) { set.mesh.setColorAt(i, color); set.mesh.instanceColor.needsUpdate = true; }
  };

  function blast(at, normal, size, color = CYAN, hard = true) {
    onBlast(at, size);
    const wide = THREE.MathUtils.clamp(at.distanceTo(eye) / 28, 1, 2.4); // 遠くの着弾も見えるように、光だけ大きくする
    const e = blasts.reduce((x, y) => (y.age / y.len > x.age / x.len ? y : x));
    e.age = 0; e.size = size * wide; e.len = .28 + size * .09; e.at.copy(at).addScaledVector(normal, .08);
    e.ring.quaternion.setFromUnitVectors(FRONT, normal); e.shell.material.uniforms.c.value.copy(color); e.ring.material.uniforms.c.value.copy(color); e.spark.material.color.copy(color);
    const n = Math.round((touch ? 5 : 9) + size * (touch ? 7 : 15));
    for (let i = 0; i < n; i++) toss(sparks, e.at, normal, 4 + size * 2.4, Math.min(.04, .02 + size * .006), .35 + size * .09, i % 4 ? color : GOLD);
    if (hard) for (let i = 0, k = Math.round(size * (touch ? 2 : 4)); i < k; i++) toss(rocks, e.at, normal, 2.5 + size * 1.1, .035 + size * .014, 1.3);
    const far = Math.min(1, 14 / Math.max(14, at.distanceTo(eye)));
    shake = Math.min(1, Math.max(shake, size * .16 * far));
    say('sine', 190 - size * 16, 30, .16 + size * .13, Math.min(.5, .12 + size * .09) * far, Math.min(.45, .1 + size * .08) * far, 700 + 900 / size);
  }
  const eye = V();

  // 当たった面の向き。1方向ずつ戻してみて、外へ出られた向きを使う
  function facing(from, to, dir) {
    if (!solid(to.x, from.y, to.z)) return c.set(0, -Math.sign(dir.y) || 1, 0);
    if (!solid(from.x, to.y, to.z)) return c.set(-Math.sign(dir.x) || 1, 0, 0);
    if (!solid(to.x, to.y, from.z)) return c.set(0, 0, -Math.sign(dir.z) || 1);
    return c.copy(dir).negate();
  }
  function hide(p) { p.on = false; for (const o of p.parts) o.visible = false; }
  function finish(p, normal) {
    hide(p);
    blast(p.at, normal || c.copy(p.dir).negate(), KINDS[p.kind].size, p.kind === 'orb' ? VIOLET : CYAN, !!normal);
    if (p.kind === 'orb') blast(p.at, normal || UP, 3, CYAN, false);
  }

  return {
    get shake() { return shake; },
    get live() { return shots.filter((p) => p.on).length; },
    get blasts() { return blasts.filter((e) => e.age < e.len); },
    ready: (kind) => wait[kind] <= 0,
    // from から target へ撃つ。飛んでいる速さは弾に上乗せする
    fire(kind, from, target, velocity, audio) {
      if (wait[kind] > 0) return false;
      const k = KINDS[kind], p = shots.filter((o) => o.kind === kind).sort((x, y) => y.on - x.on || y.age - x.age).at(-1), old = shots.filter((o) => o.kind === kind && o.on).sort((x, y) => y.age - x.age)[0];
      const shot = p.on ? old : p; loud = audio; wait[kind] = k.wait;
      shot.on = true; shot.age = 0; shot.at.copy(from); shot.dir.subVectors(target, from).normalize();
      shot.speed = k.speed + Math.max(0, velocity.dot(shot.dir));
      const f = flashes.reduce((x, y) => (y.age > x.age ? y : x)); f.age = 0; f.size = kind === 'bolt' ? 1.5 : 3; f.v.copy(velocity); f.o.position.copy(from); f.o.material.color.copy(kind === 'orb' ? VIOLET : CYAN);
      if (kind === 'bolt') say('sawtooth', 1500, 210, .13, .09, .05, 3500);
      else if (kind === 'wave') { say('sine', 240, 38, .5, .34, .3, 2600); shake = Math.max(shake, .3); }
      else { say('sine', 60, 260, .55, .3, .12, 500); shake = Math.max(shake, .22); }
      return true;
    },
    slam(at, audio) { loud = audio; blast(at, UP, 5.5, GOLD); blast(at, UP, 3.2, CYAN, false); },
    clear() { shots.forEach(hide); for (const f of flashes) { f.age = 9; f.o.visible = false; } for (const e of blasts) { e.age = 9; e.shell.visible = e.ring.visible = e.spark.visible = false; } for (const t of [sparks, rocks]) { t.live = 0; t.list.forEach((p, i) => { p.age = 9; t.mesh.setMatrixAt(i, none); }); t.mesh.instanceMatrix.needsUpdate = true; } shake = 0; wait.bolt = wait.wave = wait.orb = 0; },
    update(dt, camera, audio) {
      clock += dt; loud = audio; eye.copy(camera.position); shake = Math.max(0, shake - dt * 2.4);
      for (const k in wait) wait[k] = Math.max(0, wait[k] - dt);
      for (const p of shots) {
        if (!p.on) continue;
        p.age += dt; const k = KINDS[p.kind], n = Math.max(1, Math.ceil(p.speed * dt / .4)); let hit = null;
        for (let i = 0; i < n && !hit; i++) {
          a.copy(p.at); p.at.addScaledVector(p.dir, p.speed * dt / n);
          if (solid(p.at.x, p.at.y, p.at.z)) { hit = facing(a, p.at, p.dir); p.at.copy(a); }
        }
        if (hit || p.age > k.life) { if (hit || p.kind === 'orb') finish(p, hit); else hide(p); continue; }
        const [o] = p.parts, grow = Math.min(1, p.age / .1);
        for (const e of p.parts) { e.visible = true; e.position.copy(p.at); }
        if (p.kind === 'bolt') {
          const len = Math.min(5.5, .8 + p.speed * p.age * .9); p.side.subVectors(eye, p.at).cross(p.dir).normalize(); b.crossVectors(p.side, p.dir);
          o.quaternion.setFromRotationMatrix(m.makeBasis(p.side, p.dir, b)); o.scale.set(.5, len, 1); o.position.addScaledVector(p.dir, -len * .42); const far = 1 + p.at.distanceTo(eye) * .035; p.parts[1].scale.setScalar(1.25 * far); p.parts[2].scale.setScalar(.42 * far);
        } else if (p.kind === 'wave') {
          const fade = 1 - THREE.MathUtils.smoothstep(p.age / k.life, .45, 1);
          p.parts.forEach((e, i) => { const r = (.5 + p.age * 4.6) * (1 - i * .2); e.quaternion.setFromUnitVectors(FRONT, p.dir); e.position.addScaledVector(p.dir, -r - i * .85); e.scale.setScalar(r); e.material.uniforms.t.value = clock + i; e.material.uniforms.k.value = fade * (.95 - i * .24); });
        } else {
          const r = .52 * grow * (1 + .05 * Math.sin(clock * 23)); o.scale.setScalar(r * .8); p.parts[1].scale.setScalar(r * 1.25);
          for (let i = 0; i < 3; i++) { const h = p.parts[2 + i]; h.rotation.set(clock * (3 + i) + i * 2, clock * (4 - i) + i, 0); h.scale.setScalar(r * (1.45 + i * .3)); }
          p.parts[5].scale.setScalar(r * 6); p.parts[5].material.opacity = .55;
          if (Math.random() < dt * 40) { toss(sparks, p.at, UP, 1.4, .022, .5, VIOLET); }
        }
      }
      for (const f of flashes) { f.age += dt; const k = 1 - f.age / .11; f.o.visible = k > 0; if (k > 0) { f.o.position.addScaledVector(f.v, dt); f.o.scale.setScalar(f.size * (.6 + .4 * k)); f.o.material.opacity = k; } }
      for (const e of blasts) {
        if (e.age >= e.len) { if (e.ring.visible) e.shell.visible = e.ring.visible = e.spark.visible = false; continue; }
        e.age += dt; const t = Math.min(1, e.age / e.len), out = 1 - (1 - t) ** 3, off = (1 - t) ** 2;
        e.shell.visible = e.ring.visible = e.spark.visible = true;
        for (const o of [e.shell, e.ring, e.spark]) o.position.copy(e.at);
        e.shell.scale.setScalar(.1 + e.size * .55 * out); e.shell.material.uniforms.k.value = off * .8;
        e.ring.scale.setScalar(.1 + e.size * out); e.ring.material.uniforms.k.value = off * 1.1;
        e.spark.scale.setScalar(e.size * (1.5 - t)); e.spark.material.opacity = (1 - t) ** 3;
      }
      for (const set of [sparks, rocks]) {
        if (set.live <= 0) continue;
        set.live -= dt; const stone = set === rocks;
        set.list.forEach((p, i) => {
          if (p.age > 8) return;
          p.age += dt; const k = 1 - p.age / p.len;
          if (k <= 0) { p.age = 9; set.mesh.setMatrixAt(i, none); return; }
          p.v.y -= (stone ? 14 : 6) * dt; if (!stone) p.v.multiplyScalar(1 - Math.min(.9, dt * 2.2));
          b.copy(p.at).addScaledVector(p.v, dt);
          if (stone && p.v.y < 0 && solid(b.x, b.y, b.z)) { p.v.y *= -.32; p.v.x *= .55; p.v.z *= .55; } else p.at.copy(b);
          if (stone) { q.setFromAxisAngle(a.set(.5, .7, .5).normalize(), p.age * 9 + i); s.setScalar(p.size * Math.min(1, k * 4)); }
          else { const v = p.v.length(); q.setFromUnitVectors(UP, a.copy(p.v).divideScalar(v || 1)); s.set(p.size * k, Math.max(p.size, v * .05), p.size * k); }
          set.mesh.setMatrixAt(i, m.compose(p.at, q, s));
        });
        set.mesh.instanceMatrix.needsUpdate = true;
      }
    },
  };
}
