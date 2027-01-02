// 糸と布。絡新婦・土蜘蛛・地の底の古寺が使う、蜘蛛の巣の絵、やぶれた着物の布、張った糸、飛ぶ糸玉、床にはりつく糸
import * as THREE from 'three';

const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
export const picture = (c, color = true) => { const t = new THREE.CanvasTexture(c); if (color) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };

/** 蜘蛛の巣を1つ描く。n は縦糸の数、rings は横糸の数。rnd は 0〜1 を返す関数 */
export function spin(g, x, y, r, n, rings, ink, rnd, width = 1.4, torn = .12) {
  const arms = Array.from({ length: n }, (_, i) => [(i + (rnd() - .5) * .45) / n * 6.283, r * (.78 + rnd() * .3)]); g.strokeStyle = ink; g.lineCap = 'round'; g.lineWidth = width;
  for (const [a, l] of arms) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); } g.lineWidth = width * .7;
  for (let k = 1; k <= rings; k++) for (let i = 0; i < n; i++) { if (k > 2 && rnd() < torn) continue; const [a, l] = arms[i], [b, m] = arms[(i + 1) % n], t = (k / rings) ** 1.15 * .95, u = t * (.97 + rnd() * .05), mid = (a + b + (i === n - 1 ? 6.283 : 0)) / 2, sag = (l + m) / 2 * t * .80; g.beginPath(); g.moveTo(x + Math.cos(a) * l * t, y + Math.sin(a) * l * t); g.quadraticCurveTo(x + Math.cos(mid) * sag, y + Math.sin(mid) * sag, x + Math.cos(b) * m * u, y + Math.sin(b) * m * u); g.stroke(); }
}
/** 透けた背景に描いた巣の絵 */
export function webTexture(rnd, { size = 512, n = 15, rings = 11, ink = 'rgba(225,232,245,.9)', width = 1.6, torn = .1 } = {}) { const [c, g] = canvas(size, size); spin(g, size / 2, size / 2, size * .46, n, rings, ink, rnd, width, torn); return picture(c); }

/** 着物の布。上から下へ（v=1 → 0）。下のはしはぎざぎざに裂ける。web は巣の模様の数、tint は [上の色, 下の色] */
export function cloth(rnd, { w = 1024, h = 512, tint = ['#131018', '#2b1938'], web = 4, tear = .5, holes = 5 } = {}) {
  const [c, g] = canvas(w, h), s = g.createLinearGradient(0, 0, 0, h); s.addColorStop(0, tint[0]); s.addColorStop(1, tint[1]); g.fillStyle = s; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 46; i++) { const x = rnd() * w, b = 18 + rnd() * 70, k = g.createLinearGradient(x, 0, x + b, 0), v = rnd() < .55 ? '0,0,0' : '120,80,150'; k.addColorStop(0, `rgba(${v},0)`); k.addColorStop(.5, `rgba(${v},${.10 + rnd() * .22})`); k.addColorStop(1, `rgba(${v},0)`); g.fillStyle = k; g.fillRect(x, 0, b, h); }  // ひだの濃淡
  for (let i = 0; i < 5200; i++) { g.fillStyle = rnd() < .5 ? `rgba(0,0,0,${rnd() * .28})` : `rgba(170,140,190,${rnd() * .09})`; g.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 2, 2 + rnd() * 12); }  // 織り目
  for (let i = 0; i < web; i++) spin(g, (i + .2 + rnd() * .6) / web * w, h * (.30 + rnd() * .38), h * (.20 + rnd() * .14), 13, 8, 'rgba(206,200,222,.62)', rnd, 1.7, .05);
  g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; g.beginPath(); g.moveTo(0, h); let x = 0; const first = h * (1 - tear * (.3 + rnd() * .5)); g.lineTo(0, first); while (x < w) { const a = 14 + rnd() * 46, d = 14 + rnd() * 46; x += a; g.lineTo(Math.min(x, w), h * (1 - tear * (.55 + rnd() * .45))); x += d; g.lineTo(Math.min(x, w), x >= w ? first : h * (1 - rnd() ** 2 * .12)); } g.lineTo(w, h); g.fill();
  for (let i = 0; i < holes; i++) { g.beginPath(); g.ellipse(rnd() * w, h * (.45 + rnd() * .4), 3 + rnd() * 9, 10 + rnd() * 34, (rnd() - .5) * .5, 0, 7); g.fill(); } g.globalCompositeOperation = 'source-over';
  const t = picture(c); t.wrapS = THREE.RepeatWrapping; return t;
}
/** 髪の束の絵 */
export function strands(rnd, tint = [16, 13, 20]) { const [c, g] = canvas(256, 512); for (let i = 0; i < 190; i++) { const x = rnd() * 256, v = rnd() ** 3 * 46, end = 512 * (.72 + rnd() * .3); g.strokeStyle = `rgba(${tint[0] + v | 0},${tint[1] + v | 0},${tint[2] + v * 1.2 | 0},1)`; g.lineWidth = 1.4 + rnd() * 3; g.beginPath(); g.moveTo(x, 0); g.bezierCurveTo(x + (rnd() - .5) * 20, end * .35, x + (rnd() - .5) * 34, end * .7, x + (rnd() - .5) * 50, end); g.stroke(); } const t = picture(c); t.wrapS = THREE.RepeatWrapping; return t; }

/** 面を格子で作る。f(u, v) は点。布のゆれやすさ sway(u, v) を頂点におぼえさせる */
export function sheet(f, nu, nv, sway = () => 0, [ru, rv, ou = 0, ov = 0] = [1, 1]) {
  const P = [], U = [], W = [], I = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv; P.push(...f(u, v)); U.push(u * ru + ou, 1 - v * rv - ov); W.push(sway(u, v)); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1; I.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('sway', new THREE.Float32BufferAttribute(W, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}
/** 布の材質に、風と動きのなびきを足す。wind: { time, drag（体から見た、なびく向きと強さ） } */
export function flutter(m, wind) {
  const before = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { before.call(m, s, r); s.uniforms.uTime = wind.time; s.uniforms.uDrag = wind.drag;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float sway; uniform float uTime; uniform vec3 uDrag;').replace('#include <begin_vertex>', `#include <begin_vertex>
      { float w = sway * sway, a = uTime * 2.1 + position.x * 5. + position.z * 4. - position.y * 3.; transformed += uDrag * w + vec3(sin(a) * .055, sin(a * 1.7) * .02, cos(a * .83 + 1.) * .055) * w; }`); };
  const key = m.customProgramCacheKey?.() ?? ''; m.customProgramCacheKey = () => key + '-flutter'; return m;
}

const N = 46, SEG = 12;  // いちどに描ける糸の本数と、1本の節の数
const MOST = 12, FILM = 10;  // 飛ぶ糸玉と、床の糸の上限
/** 張った糸・糸玉・床の糸。糸は毎コマ line で引き直す（引かなかった糸は消える） */
export function createSilk(scene, rnd) {
  const g = new THREE.BufferGeometry(), at = new Float32Array(N * (SEG + 1) * 6), to = new Float32Array(N * (SEG + 1) * 6), k = new Float32Array(N * (SEG + 1) * 6), ix = [];
  for (let n = 0; n < N; n++) for (let i = 0; i < SEG; i++) { const a = (n * (SEG + 1) + i) * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } for (const [name, b] of [['position', at], ['to', to], ['k', k]]) g.setAttribute(name, new THREE.BufferAttribute(b, 3).setUsage(THREE.DynamicDrawUsage)); g.setIndex(ix);
  const ropes = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false, vertexShader: 'attribute vec3 to, k; varying vec2 v; void main() { v = k.xz; vec4 a = modelViewMatrix * vec4(position, 1.), b = modelViewMatrix * vec4(to, 1.); vec2 d = normalize(b.xy / -b.z - a.xy / -a.z + 1e-6); a.xy += vec2(-d.y, d.x) * k.x * max(k.y, -a.z * .0016); gl_Position = projectionMatrix * a; }', fragmentShader: 'varying vec2 v; void main() { float e = 1. - abs(v.x); gl_FragColor = vec4(mix(vec3(.22, .38, .85), vec3(.92, .96, 1.), e * e) * e * v.y, 1.); }' })); ropes.frustumCulled = false; ropes.renderOrder = 6; ropes.visible = false; scene.add(ropes);
  const balls = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.24, 2), new THREE.MeshStandardMaterial({ color: 0xdfe4ee, roughness: .55, emissive: 0x4a5a86, emissiveIntensity: .7 }), MOST); balls.castShadow = true; balls.frustumCulled = false; balls.count = 0; scene.add(balls);
  const film = new THREE.InstancedMesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { map: { value: webTexture(rnd, { size: 512, n: 17, rings: 9, width: 3.4, torn: .04, ink: '#fff' }) } }, vertexShader: 'attribute float life; varying vec2 v; varying float l; void main() { v = uv; l = life; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'uniform sampler2D map; varying vec2 v; varying float l; void main() { float d = length(v - .5) * 2.; if (d > 1.) discard; float a = texture2D(map, v).a * .85 + .17 * (1. - d * d); gl_FragColor = vec4(mix(vec3(.50, .58, .78), vec3(.93, .95, 1.), a), a * l); }' }), FILM), life = new THREE.InstancedBufferAttribute(new Float32Array(FILM), 1); film.geometry.setAttribute('life', life); film.frustumCulled = false; film.renderOrder = 2; film.count = 0; scene.add(film);
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), S = new THREE.Vector3(), e = new THREE.Euler(), up = new THREE.Vector3(), p = new THREE.Vector3(), shots = [], patches = []; let used = 0, clock = 0;
  const api = {
    shots, patches,
    /** a から b へ糸を1本。wide 太さ、sag たるみ、glow 明るさ、wave ふるえ */
    line(a, b, wide = .012, sag = 0, glow = 1, wave = 0) {
      if (used >= N) return; const base = used++ * (SEG + 1) * 2; let px = 0, py = 0, pz = 0;
      for (let i = 0; i <= SEG + 1; i++) { const t = Math.min(i, SEG + .01) / SEG, s = Math.sin(Math.min(1, t) * Math.PI), x = a.x + (b.x - a.x) * t + Math.sin(t * 19 + clock * 31) * wave * s, y = a.y + (b.y - a.y) * t - sag * 4 * t * (1 - t) + Math.sin(t * 13 - clock * 27) * wave * s, z = a.z + (b.z - a.z) * t + Math.cos(t * 17 + clock * 23) * wave * s;
        if (i) for (const d of [0, 1]) { const o = (base + (i - 1) * 2 + d) * 3; at[o] = px; at[o + 1] = py; at[o + 2] = pz; to[o] = x; to[o + 1] = y; to[o + 2] = z; k[o] = d ? 1 : -1; k[o + 1] = wide; k[o + 2] = glow; } px = x; py = y; pz = z; }
    },
    /** 糸玉を投げる。to に着くと床の糸になる。done は着いた知らせ */
    toss(from, to, time, high, r, done) { if (shots.length < MOST) shots.push({ from: from.clone(), to: to.clone().setY(0), t: 0, time, high, r, done, p: from.clone() }); },
    /** 床に糸をはる */
    lay(at, r, time) { if (patches.length >= FILM) patches.shift(); patches.push({ at: at.clone(), r, t: 0, time, yaw: Math.random() * 6.3 }); },
    /** その場所に糸があるか */
    sticky: at => patches.some(o => o.t > .1 && o.t < o.time - .5 && Math.hypot(at.x - o.at.x, at.z - o.at.z) < o.r * .92),
    clear() { shots.length = patches.length = used = 0; film.count = balls.count = 0; ropes.visible = false; g.setDrawRange(0, 0); },
    /** 糸玉と床の糸を進める。line より前に呼ぶ */
    update(dt) {
      clock += dt; used = 0; for (let i = shots.length - 1; i >= 0; i--) { const o = shots[i]; o.t += dt; const t = Math.min(1, o.t / o.time); o.p.lerpVectors(o.from, o.to, t); o.p.y += Math.sin(t * Math.PI) * o.high; if (t >= 1) { shots.splice(i, 1); api.lay(o.to, o.r, 7); o.done?.(o.to); } }
      for (let i = patches.length - 1; i >= 0; i--) if ((patches[i].t += dt) > patches[i].time) patches.splice(i, 1);
      shots.forEach((o, i) => balls.setMatrixAt(i, M.compose(o.p, q.setFromEuler(e.set(o.t * 9, o.t * 7, 0)), S.setScalar(1)))); balls.count = shots.length; balls.instanceMatrix.needsUpdate = true;
      patches.forEach((o, i) => { film.setMatrixAt(i, M.compose(p.set(o.at.x, .028 + i * .0006, o.at.z), q.setFromEuler(e.set(0, o.yaw, 0)), S.setScalar(o.r * (1 - (1 - Math.min(1, o.t * 6)) ** 2)))); life.setX(i, Math.min(1, (o.time - o.t) * 1.2)); }); film.count = patches.length; film.instanceMatrix.needsUpdate = life.needsUpdate = true;
      for (const o of shots) api.line(o.from, o.p, .014, .1, .8 * (1 - o.t / o.time), .05);
    },
    /** 引いた糸を画面へ送る。いちばん最後に呼ぶ */
    flush() { ropes.visible = used > 0; g.setDrawRange(0, used * SEG * 6); for (const n of ['position', 'to', 'k']) g.attributes[n].needsUpdate = true; },
    /** コンパイル用に、いちど全部を見せる */
    both(on) { ropes.visible = on; film.count = balls.count = on ? 1 : 0; },
  };
  return api;
}
