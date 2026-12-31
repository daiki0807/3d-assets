// さくら川。川の形（足もとの高さ）と、土手・水面・橋を作る。水は +X（東）へ流れる。
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createWater, rippleTexture } from '../../river/js/water.js';

export const RIVER = { z: 100, half: 20, water: -2.95, flat: -2.7 }; // 川の中心・土手の上までの幅・水面と川原の高さ
export const BRIDGE_X = [-60, 0, 60];
export const ARCH = { x: -30, half: 19.5, rise: 1.9 };
const BANK = .15;
const smooth = (x, a, b) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// 街の外では、山のあいだへ曲がっていく
export const riverZ = (x) => { const d = Math.max(0, Math.abs(x) - 92); return RIVER.z + Math.sign(x) * d * d / 170; };
const midT = (x) => 4 * Math.sin(x / 21) + 1.5 * Math.sin(x / 9 + 1);
const widthT = (x) => 6 + .9 * Math.sin(x / 15 + 2);
export const fromWater = (x, z) => Math.abs(z - riverZ(x) - midT(x)) - widthT(x); // 水ぎわからの距離。川の中は負
export const inRiver = (x, z) => Math.abs(z - riverZ(x)) < RIVER.half;
const lump = (x, z) => Math.sin(x * 1.3 + z * .7) * .5 + Math.sin(x * .41 - z * 1.7 + 2) * .5;

export function bedY(x, z) {
  const a = Math.abs(z - riverZ(x)), s = fromWater(x, z);
  let y = BANK + (RIVER.flat - BANK) * smooth(RIVER.half - a, 0, 8);
  y = Math.min(y, RIVER.water + .27 * smooth(s, -.1, 2.6) + 3 * smooth(s, 2.6, 7));
  if (s < 0) y = Math.min(y, RIVER.water - .55 * Math.min(1, -s / 2.2) ** .7);
  y += .05 * lump(x, z) * smooth(RIVER.half - a, .5, 3);
  for (const bx of BRIDGE_X) { const k = smooth(9.6 - Math.abs(x - bx), 0, 1.4); if (k) y += (Math.min(y, -1.15) - y) * k; } // 橋の下は、けたに当たらない高さに
  return y;
}

// 橋の上の高さ。橋がなければ null
export function deckAt(x, z) {
  const t = z - RIVER.z;
  if (Math.abs(t) > RIVER.half + .1) return null;
  for (const bx of BRIDGE_X) { const d = Math.abs(x - bx); if (d < 7.75) return d < 4.5 ? 0 : BANK; }
  if (Math.abs(x - ARCH.x) < 1.42 && Math.abs(t) < ARCH.half) return BANK + ARCH.rise * (1 - (t / ARCH.half) ** 2);
  return null;
}

// 手すりと橋脚の当たり判定。low より下は、くぐれる
export function bridgeBoxes() {
  const out = [], add = (x0, z0, x1, z1, deck, low) => out.push({ x0, z0, x1, z1, tall: false, deck, low, from: null });
  for (const bx of BRIDGE_X) for (const s of [-1, 1]) {
    add(bx + s * 7.7 - .22, 79.7, bx + s * 7.7 + .22, 120.3, 1.2, -.7);
    for (const z of [93, 107]) add(bx + s * 4.6 - .55, z - .55, bx + s * 4.6 + .55, z + .55, -.7, -9);
  }
  for (const s of [-1, 1]) {
    for (let t = -ARCH.half; t < ARCH.half - .1; t += 3) { const y = deckAt(ARCH.x, RIVER.z + Math.min(ARCH.half - .1, Math.max(.1 - ARCH.half, t + 1.5))); add(ARCH.x + s * 1.42 - .12, RIVER.z + t, ARCH.x + s * 1.42 + .12, RIVER.z + t + 3, y + 1.15, y - .6); }
    for (const t of [-13.5, -7.6, 7.6, 13.5]) add(ARCH.x + s * 1.55 - .3, RIVER.z + t - .3, ARCH.x + s * 1.55 + .3, RIVER.z + t + .3, .4, -9);
  }
  return out;
}

const rnd = (i) => { const s = Math.sin(i * 78.233 + 4.1) * 43758.5453; return s - Math.floor(s); };
// 川石とススキの置き場所 { asset, x, z, rot, s, solid }
export function riverProps() {
  const out = [], near = (x, r) => BRIDGE_X.some((b) => Math.abs(x - b) < 8 + r) || Math.abs(x - ARCH.x) < 2.6;
  const free = (x, z, r) => out.every((p) => Math.hypot(p.x - x, p.z - z) > r + p.r);
  for (let i = 0; i < 900 && out.length < 150; i++) {
    const x = -112 + 224 * rnd(i), far = rnd(i + .3) < .28, s = far ? -5 * rnd(i + .6) : 2.6 * rnd(i + .6) - .7, side = rnd(i + .8) < .5 ? -1 : 1;
    const z = riverZ(x) + midT(x) + side * (widthT(x) + s), k = [1, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 5][Math.floor(rnd(i + .9) * 13)], r = [0, .95, .68, .5, .36, .23][k];
    if (near(x, r) || !free(x, z, r * 1.1)) continue;
    out.push({ asset: `river_stone_${k}`, x, z, rot: rnd(i + .1) * 6.3, s: .85 + .5 * rnd(i + .2), r, solid: k < 3 });
  }
  const stones = out.length;
  for (let i = 0; i < 400 && out.length < stones + 62; i++) {
    const x = -90 + 180 * rnd(i + .45), side = rnd(i + .15) < .5 ? -1 : 1, z = RIVER.z + midT(x) + side * (widthT(x) + 2.3 + 2.6 * rnd(i + .75));
    if (near(x, .8) || Math.abs(z - RIVER.z) > 18 || !free(x, z, .8)) continue;
    out.push({ asset: 'susuki', x, z, rot: rnd(i) * 6.3, s: .75 + .4 * rnd(i + .5), r: .5, solid: false });
  }
  return out;
}

// 土手と川底・水面。hill は街の外の山の高さ、stones は水の中の石（まわりに泡が立つ）
export function buildRiver(scene, { hill, lawn, anisotropy, props }) {
  const load = (name, color) => { const t = new THREE.TextureLoader().load(`../river/blender/textures/${name}`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = anisotropy; if (color) t.colorSpace = THREE.SRGBColorSpace; return t; };
  // 網の目。街の中は細かく、外は粗く
  const xs = [], ts = [];
  for (let x = -196; x <= 196.01; x += Math.abs(x + .01) < 96 ? 1 : 4) xs.push(x);
  for (let t = -20; t <= 20.01; t += .8) ts.push(t);
  ts.unshift(-36, -30, -25); ts.push(25, 30, 36);
  const pos = [], uv = [], stony = [], idx = [], m = ts.length;
  for (const x of xs) for (const t of ts) {
    const z = riverZ(x) + t, out = Math.abs(t) > 20.01;
    pos.push(x, out ? (Math.abs(x) > 89 ? hill(x, z) + .06 : -.4) : bedY(x, z), z);
    uv.push(x / 2.4, z / 2.4);
    stony.push(1 - smooth(fromWater(x, z) + .7 * lump(x * 1.7, z * 1.3), 1.9, 4.2));
  }
  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < m - 1; j++) { const a = i * m + j, b = a + m; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('stony', new THREE.Float32BufferAttribute(stony, 1));
  g.setIndex(idx);
  g.computeVertexNormals();
  const time = { value: 0 };
  const mat = new THREE.MeshStandardMaterial({ map: lawn, normalMap: load('river_gravel_n.jpg'), roughness: 1 });
  const gravel = { value: load('river_gravel.jpg', true) }, ripple = { value: rippleTexture() };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uGravel: gravel, uRipple: ripple, uTime: time });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float stony; varying float vStony; varying vec3 vAt;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvStony = stony; vAt = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vStony; varying vec3 vAt; uniform sampler2D uGravel, uRipple; uniform float uTime; float pebbly;')
      .replace('#include <map_fragment>', `
        vec3 stone = texture2D(uGravel, vMapUv).rgb, turf = texture2D(map, vMapUv * .55).rgb * vec3(.80, .86, .76);
        pebbly = smoothstep(.36, .64, vStony + (dot(stone, vec3(.33)) - .2) * .5);
        float under = ${RIVER.water.toFixed(2)} - vAt.y;
        stone *= mix(1., .48, smoothstep(-.13, .0, under)); // ぬれた石は暗い
        // 川底にゆれる光の網
        vec2 w = vAt.xz; float p = texture2D(uRipple, w / 1.7 + vec2(-uTime * .11, uTime * .03)).b, q = texture2D(uRipple, w / 1.3 + vec2(-uTime * .05, -uTime * .04) + .4).b;
        stone *= 1. + 1.5 * smoothstep(.0, .2, under) * pow(1. - min(1., abs(p - q) * 3.2), 7.);
        diffuseColor.rgb *= mix(turf, stone, pebbly);`)
      .replace('#include <normal_fragment_maps>', `
        vec3 mapN = texture2D(normalMap, vNormalMapUv).xyz * 2. - 1.; mapN.xy *= pebbly;
        normal = normalize(tbn * mapN);`);
  };
  const land = new THREE.Mesh(g, mat);
  land.receiveShadow = true;
  scene.add(land);

  // 水面
  const wet = props.filter((p) => /stone/.test(p.asset) && fromWater(p.x, p.z) < .4 && p.r > .3), n = 27, wp = [], wu = [], wd = [], wi = [];
  const cols = [];
  for (let x = -194; x <= 194; x += Math.abs(x) < 100 ? .4 : 2) cols.push(x);
  for (const x of cols) {
    const close = wet.filter((p) => x - p.x > -2 && x - p.x < 5), w = widthT(x) + .9;
    for (let j = 0; j < n; j++) {
      const t = (j / (n - 1) * 2 - 1) * w, z = riverZ(x) + midT(x) + t;
      let foam = .16 * smooth(Math.sin(x / 13 + 1) + .3 * Math.sin(x * .9 + t), .75, 1.2);
      for (const p of close) {
        const dx = x - p.x, dz = z - p.z, r = p.r * p.s, d = Math.hypot(dx, dz);
        foam = Math.max(foam, .7 * Math.exp(-((Math.max(0, d - r) / .28) ** 2)), dx > 0 ? .8 * Math.exp(-dx / (r * 3 + .4)) * Math.exp(-((dz / (r * .6 + .1 * dx + .12)) ** 2)) : 0);
      }
      wp.push(x, RIVER.water, z); wu.push(t, x); wd.push(RIVER.water - bedY(x, z), foam);
    }
  }
  for (let i = 0; i < cols.length - 1; i++) for (let j = 0; j < n - 1; j++) { const a = i * n + j, b = a + n; wi.push(a, a + 1, b, b, a + 1, b + 1); }
  const wg = new THREE.BufferGeometry();
  wg.setAttribute('position', new THREE.Float32BufferAttribute(wp, 3));
  wg.setAttribute('uv', new THREE.Float32BufferAttribute(wu, 2));
  wg.setAttribute('uv1', new THREE.Float32BufferAttribute(wd, 2));
  wg.setIndex(wi);
  wg.computeVertexNormals();
  const water = createWater({ speed: .9, clear: 2.3 }), surface = new THREE.Mesh(wg, water);
  surface.receiveShadow = true;
  scene.add(surface);
  return { water: surface, advance(dt) { time.value += dt; water.userData.advance(dt); } };
}

// 土手におりる石段と、土手の上のふち石
export const STEPS = [[-45, -1], [-16, -1], [16, -1], [45, -1], [-45, 1], [-16, 1], [16, 1], [45, 1]];
export function buildBanks(scene, stone) {
  const geos = [], box = (w, h, d, x, y, z) => geos.push(new THREE.BoxGeometry(w, h, d).translate(x, y, z));
  for (const [x, s] of STEPS) for (let i = 0; i < 20; i++) {
    const z = RIVER.z + s * (RIVER.half - .2 - i * .4), y = Math.max(bedY(x - .8, z), bedY(x + .8, z), bedY(x, z + .2), bedY(x, z - .2));
    if (y > RIVER.flat + .06) box(1.9, .5, .42, x, y - .22, z);
  }
  const gaps = [...BRIDGE_X.map((x) => [x - 7.5, x + 7.5]), [ARCH.x - 1.5, ARCH.x + 1.5], ...STEPS.slice(0, 4).map(([x]) => [x - .95, x + .95])].sort((a, b) => a[0] - b[0]);
  let from = -90;
  for (const [a, b] of [...gaps, [90, 90]]) { if (a > from) for (const s of [-1, 1]) box(a - from, .5, .34, (a + from) / 2, .02, RIVER.z + s * (RIVER.half + .1)); from = Math.max(from, b); }
  const m = new THREE.Mesh(mergeGeometries(geos), stone);
  m.castShadow = m.receiveShadow = true;
  scene.add(m);
}
