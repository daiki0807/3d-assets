// 街の見た目を組み立てる。同じ形はまとめて描く（InstancedMesh）ので、建物や木が多くても軽い。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ROAD_X, ROAD_Z, ROAD_HALF, LOT, CURB, BLOCKS, SHORES, PADDIES, TERRACE, PATHS } from './layout.js';
import { BRIDGE_X, RIVER, bedY, buildBanks, fromWater, inRiver, riverZ } from './river.js';

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), SC = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
export const matrixOf = (p) => M.compose(V.set(p.x, p.y, p.z), Q.setFromAxisAngle(UP, p.rot), SC.setScalar(p.s ?? 1));

const texLoader = new THREE.TextureLoader();
function tex(name, color = true) {
  const t = texLoader.load(name.includes('/') ? name : `../city/blender/textures/${name}.png`);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

const draco = new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');
export function loadGLB(url, onProgress) {
  return new Promise((ok, ng) => new GLTFLoader().setDRACOLoader(draco).load(url, ok, onProgress, ng));
}

export function primitives(root, name) {
  const node = root.getObjectByName(name);
  if (!node) throw new Error(`モデルがありません: ${name}`);
  const out = [];
  node.traverse((o) => { if (o.isMesh) out.push({ geometry: o.geometry, material: o.material }); });
  return out;
}

export function instanced(prims, count, { cast = true, receive = true, dynamic = false } = {}) {
  return prims.map(({ geometry, material }) => {
    const m = new THREE.InstancedMesh(geometry, material, count);
    m.castShadow = cast && !material.transparent;
    m.receiveShadow = receive;
    if (dynamic) { m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; }
    return m;
  });
}

// 上から見た長方形の板。模様は世界座標でつなげる
function sheet(x0, z0, x1, z1, y, tile) {
  const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0).rotateX(-Math.PI / 2).translate((x0 + x1) / 2, y, (z0 + z1) / 2);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / tile, p.getZ(i) / tile);
  return g;
}
function block(w, h, d, x, y, z, ry = 0, rx = 0) {
  return new THREE.BoxGeometry(w, h, d).rotateX(rx).rotateY(ry).translate(x, y, z);
}

const LAWN = '../nature/blender/textures/lawn.jpg';
export const lawnTexture = () => tex(LAWN);

export function buildGround(scene) {
  const asphaltT = tex('asphalt_albedo'), paveT = tex('concrete_albedo');
  const asphalt = new THREE.MeshStandardMaterial({ map: asphaltT, color: new THREE.Color(1.9, 1.9, 1.95), roughness: .95 });
  const lotMat = new THREE.MeshStandardMaterial({ color: 0xa8a49b, roughness: .95 });
  const pave = new THREE.MeshStandardMaterial({ map: paveT, color: 0xd9d3c8, roughness: .9 });
  const curb = new THREE.MeshStandardMaterial({ color: 0xb9b7b0, roughness: .85 });
  const grass = new THREE.MeshStandardMaterial({ map: tex(LAWN), color: 0xd8d8d0, roughness: 1 });
  const sand = new THREE.MeshStandardMaterial({ color: 0xcdb78c, roughness: 1 });
  const paint = new THREE.MeshStandardMaterial({ color: 0xe9e9e4, roughness: .7, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const add = (geos, mat) => {
    const m = new THREE.Mesh(mergeGeometries(geos), mat);
    m.receiveShadow = true;
    scene.add(m);
    return m;
  };
  const RX = 60 + ROAD_HALF, RZ = 50 + ROAD_HALF, SZ = 200 + ROAD_HALF, N0 = RIVER.z - RIVER.half, N1 = RIVER.z + RIVER.half; // N0〜N1 は川
  add([sheet(-RX, -RZ, RX, N0, 0, 5), sheet(-RX, N1, RX, SZ, 0, 5), ...BRIDGE_X.map((x) => sheet(x - ROAD_HALF, N0, x + ROAD_HALF, N1, 0, 5))], asphalt);

  // 歩道と縁石
  const walk = [], edge = [];
  const rimEdge = (x0, z0, x1, z1) => {
    const w = .18, h = CURB + .012;
    edge.push(block(x1 - x0, h, w, (x0 + x1) / 2, h / 2, z0 + w / 2), block(x1 - x0, h, w, (x0 + x1) / 2, h / 2, z1 - w / 2),
      block(w, h, z1 - z0, x0 + w / 2, h / 2, (z0 + z1) / 2), block(w, h, z1 - z0, x1 - w / 2, h / 2, (z0 + z1) / 2));
  };
  for (const b of BLOCKS) { walk.push(sheet(b.x0, b.z0, b.x1, b.z1, CURB, 2.4)); rimEdge(b.x0, b.z0, b.x1, b.z1); }
  walk.push(sheet(-90, -78, 90, -RZ, CURB, 2.4), sheet(-90, SZ, 90, 226, CURB, 2.4));
  const w = .18, h = CURB + .012, side = (x, z0, z1) => edge.push(block(w, h, z1 - z0, x, h / 2, (z0 + z1) / 2));
  edge.push(block(2 * RX, h, w, 0, h / 2, -RZ - w / 2), block(2 * RX, h, w, 0, h / 2, SZ + w / 2));
  for (const s of [-1, 1]) for (const [z0, z1] of [[-RZ, N0], [N1, SZ]]) { walk.push(sheet(s < 0 ? -90 : RX, z0, s < 0 ? -RX : 90, z1, CURB, 2.4)); side(s * (RX + w / 2), z0, z1); }
  for (const b of SHORES) { // 川をはさむ区画
    walk.push(sheet(b.x0, b.z0, b.x1, N0, CURB, 2.4), sheet(b.x0, N1, b.x1, b.z1, CURB, 2.4));
    for (const z of [b.z0 + w / 2, b.z1 - w / 2]) edge.push(block(b.x1 - b.x0, h, w, (b.x0 + b.x1) / 2, h / 2, z));
    for (const x of [b.x0 + w / 2, b.x1 - w / 2]) { side(x, b.z0, N0); side(x, N1, b.z1); }
  }
  for (const x of BRIDGE_X) for (const s of [-1, 1]) walk.push(sheet(x + (s < 0 ? -7.5 : ROAD_HALF), N0, x + (s < 0 ? -ROAD_HALF : 7.5), N1, CURB, 2.4)); // 橋の歩道
  add(walk, pave);
  add(edge, curb);

  // 敷地
  const lots = [], y = CURB + .012;
  const inset = LOT - ROAD_HALF;
  for (const b of BLOCKS) if (b.id !== 'park' && b.id !== 'paddy') lots.push(sheet(b.x0 + inset, b.z0 + inset, b.x1 - inset, b.z1 - inset, y, 6));
  lots.push(sheet(-90, -78, -3.2, -50 - LOT, y, 6), sheet(3.2, -78, 90, -50 - LOT, y, 6), sheet(-90, 200 + LOT, 90, 226, y, 6));
  for (const [x0, x1, z] of [[-90, -60 - LOT, -50 - LOT], [LOT - 60, -LOT, 50 + LOT], [LOT, 60 - LOT, 50 + LOT], [60 + LOT, 90, -50 - LOT]]) lots.push(sheet(x0, z, x1, 73.4, y, 6), sheet(x0, 126.6, x1, Math.abs(x0 + x1) > 100 ? 200 + LOT : 150 - LOT, y, 6));
  add(lots, lotMat);
  for (const b of BLOCKS.filter((k) => k.id === 'paddy')) add([sheet(b.x0 + inset, b.z0 + inset, b.x1 - inset, b.z1 - inset, y, 5)], grass);
  const pk = BLOCKS.find((b) => b.id === 'park');
  add([sheet(pk.x0 + inset, pk.z0 + inset, pk.x1 - inset, pk.z1 - inset, y, 5)], grass);
  add(PATHS.map((r, i) => sheet(...r, y + .012 + i * .0006, 4)), sand);

  // 白線・横断歩道・停止線
  const lines = [], ly = .012, L = (x0, z0, x1, z1) => lines.push(sheet(x0, z0, x1, z1, ly, 1));
  const spansX = [[-60, 0], [0, 60]], spansZ = [[-50, 0], [0, 50], [50, 150], [150, 200]];
  for (const z of ROAD_Z) for (const [a, b] of spansX) {
    for (let x = a + 11; x < b - 11; x += 5) L(x, z - .07, x + 2.8, z + .07);
    for (const s of [-1, 1]) L(a + 10, z + s * (ROAD_HALF - .45) - .06, b - 10, z + s * (ROAD_HALF - .45) + .06);
  }
  for (const x of ROAD_X) for (const [a, b] of spansZ) {
    for (let z = a + 11; z < b - 11; z += 5) L(x - .07, z, x + .07, z + 2.8);
    for (const s of [-1, 1]) L(x + s * (ROAD_HALF - .45) - .06, a + 10, x + s * (ROAD_HALF - .45) + .06, b - 10);
  }
  for (const cx of ROAD_X) for (const cz of ROAD_Z) for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    if (Math.abs(cx + dx * 20) > 60 || cz + dz * 20 < -50 || cz + dz * 20 > 200) continue; // 道路のない側
    for (let o = -3.9; o < 4; o += .95) {
      if (dx) L(Math.min(cx + dx * 5, cx + dx * 8), cz + o, Math.max(cx + dx * 5, cx + dx * 8), cz + o + .45);
      else L(cx + o, Math.min(cz + dz * 5, cz + dz * 8), cx + o + .45, Math.max(cz + dz * 5, cz + dz * 8));
    }
    // 停止線は交差点に入ってくる側（左側通行）だけ
    const e = 9.1;
    if (dx > 0) L(cx + e, cz + .1, cx + e + .4, cz + 4.1);
    if (dx < 0) L(cx - e - .4, cz - 4.1, cx - e, cz - .1);
    if (dz > 0) L(cx - 4.1, cz + e, cx - .1, cz + e + .4);
    if (dz < 0) L(cx + .1, cz - e - .4, cx + 4.1, cz - e);
  }
  add(lines, paint);
  buildBanks(scene, new THREE.MeshStandardMaterial({ map: paveT, color: 0xb4b0a6, roughness: .95 }));

  // 田んぼ。水と、土のあぜ
  const dirt = new THREE.MeshStandardMaterial({ map: grass.map, color: 0xb59a78, roughness: 1 }), ridge = [];
  for (const [x0, z0, x1, z1] of PADDIES) ridge.push(block(x1 - x0 + 1.6, .3, .8, (x0 + x1) / 2, CURB - .03, z0 - .4), block(x1 - x0 + 1.6, .3, .8, (x0 + x1) / 2, CURB - .03, z1 + .4), block(.8, .3, z1 - z0, x0 - .4, CURB - .03, (z0 + z1) / 2), block(.8, .3, z1 - z0, x1 + .4, CURB - .03, (z0 + z1) / 2));
  for (const g of ridge) { const p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 2.5, (p.getZ(i) + p.getY(i)) / 2.5); }
  add(ridge, dirt);
  const paddy = new THREE.MeshStandardMaterial({ color: 0x4c5140, roughness: .09, metalness: .25 });
  paddy.onBeforeCompile = (s) => { // 稲を描かない遠くからは、水面を稲の緑にする
    s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\nfloat leafy = smoothstep(26., 58., length(vViewPosition)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.17, .27, .06), leafy);')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .95, leafy);')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor *= 1. - leafy;');
  };
  add(PADDIES.map((r) => sheet(...r, CURB + .035, 3)), paddy);
}

// 街の外の里山と、遠くの森
const hash = (x, z) => { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); };
const noise = (x, z) => {
    const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(hash(i, j), hash(i + 1, j), u), THREE.MathUtils.lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v);
  };
export function hillHeight(x, z) {
  const d = Math.hypot(Math.max(0, Math.abs(x) - 92), Math.max(0, z - 230, -86 - z - (Math.abs(x) < 20 ? 28 : 0)));
  const k = THREE.MathUtils.smoothstep(d, 0, 130);
  const v = THREE.MathUtils.smoothstep(Math.abs(z - riverZ(x)), RIVER.half, 78), v0 = THREE.MathUtils.smoothstep(Math.abs(z - riverZ(x)), RIVER.half, 34); // 川ぞいは谷
  return .1 + k * v * (10 + 34 * noise(x / 75 + 9, z / 75 + 4) + 7 * noise(x / 24, z / 24)) + (d > 0 ? Math.min(1, d / 8) * .8 * v0 : 0);
}
export function buildHills(scene) {
  const height = hillHeight;
  const g = new THREE.PlaneGeometry(960, 1080, 160, 180).rotateX(-Math.PI / 2).translate(0, 0, 70);
  const p = g.attributes.position, col = new Float32Array(p.count * 3), c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i);
    p.setY(i, height(x, z));
    c.setHSL(.24 + .06 * noise(x / 30, z / 30), .16, .58 + .2 * noise(x / 12, z / 12), THREE.SRGBColorSpace).toArray(col, i * 3);
  }
  // 街の下は板で隠れるので下げておく
  for (let i = 0; i < p.count; i++) if (Math.abs(p.getX(i)) < 86 && p.getZ(i) > -75 && p.getZ(i) < 223) p.setY(i, -1);
  for (let i = 0; i < p.count; i++) if (Math.abs(p.getX(i)) < 194 && Math.abs(p.getZ(i) - riverZ(p.getX(i))) < 28) p.setY(i, -6); // 川は river.js が作る
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  const ground = tex(LAWN);
  ground.repeat.set(117, 132);
  const hills = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, map: ground, roughness: 1 }));
  hills.receiveShadow = true;
  scene.add(hills);

  // 遠くの木は、木の写真を貼った板を十字に組む（左半分が杉、右半分がクスノキ）
  const sheetTex = texLoader.load('../nature/blender/textures/far_trees.png');
  sheetTex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshStandardMaterial({ map: sheetTex, color: new THREE.Color(1.8, 1.8, 1.7), alphaTest: .45, roughness: 1 });
  const cross = (u0, size) => {
    const q = [];
    for (const r of [0, Math.PI / 2, Math.PI, -Math.PI / 2]) {
      const p = new THREE.PlaneGeometry(size, size).translate(0, size / 2, 0).rotateY(r), uv = p.attributes.uv, no = p.attributes.normal;
      for (let i = 0; i < 4; i++) { uv.setX(i, u0 + (.004 + uv.getX(i) * .992) / 2); no.setXYZ(i, 0, 1, 0); }
      q.push(p);
    }
    return mergeGeometries(q);
  };
  const n = 3400, sets = [[cross(0, 12), n], [cross(.5, 9.5), n]].map(([geo, m]) => Object.assign(new THREE.InstancedMesh(geo, mat, m), { count: 0, receiveShadow: false }));
  for (let i = 0; sets[0].count + sets[1].count < n && i < 30000; i++) {
    const a = hash(i, 1) * Math.PI * 2, r = 105 + 200 * Math.sqrt(hash(i, 2)), x = Math.cos(a) * r, z = 70 + Math.sin(a) * r * 1.3;
    if (Math.abs(x) < 97 && z > -92 && z < 236 || Math.abs(x) < 200 && Math.abs(z - riverZ(x)) < 25) continue;
    if (Math.abs(x) < 17 && z > -114 && z < 0) continue;
    const m = sets[noise(x / 45 + 3, z / 45) + .25 * hash(i, 7) > .72 ? 1 : 0], s = .8 + .6 * hash(i, 3);
    m.setMatrixAt(m.count, M.compose(V.set(x, height(x, z) - .4, z), Q.setFromAxisAngle(UP, i), SC.set(s, s * (.9 + .3 * hash(i, 4)), s)));
    const b = .75 + .5 * hash(i, 5);
    m.setColorAt(m.count++, m === sets[0] ? c.setRGB(b * .72, b * 1.12, b * .8) : c.setRGB(b * (.8 + .25 * hash(i, 6)), b, b * .85));
  }
  scene.add(...sets);
  return height;
}

// 草。近くの区画だけを描く（戻り値の関数に、見ている場所を渡す）
export function buildGrass(scene, root, layout) {
  const grassPrims = primitives(root, 'grass_tuft'), rice = primitives(root, 'rice'), riceCells = new Map(), cells = new Map(), rnd = (i) => { const s = Math.sin(i * 91.7 + 13.1) * 43758.5453; return s - Math.floor(s); };
  let id = 0;
  const plant = (x, z, y, s) => {
    const k = `${Math.floor(x / 9)},${Math.floor(z / 9)}`;
    if (!cells.has(k)) cells.set(k, []);
    cells.get(k).push([x, y, z, s, id++ * 2.4]);
  };
  const inside = (x, z, r, pad) => x > r[0] - pad && x < r[2] + pad && z > r[1] - pad && z < r[3] + pad;
  const pk = BLOCKS.find((b) => b.id === 'park'), d = LOT - ROAD_HALF, { pond } = layout;
  const x0 = pk.x0 + d + .25, x1 = pk.x1 - d - .25, z0 = pk.z0 + d + .25, z1 = pk.z1 - d - .25;
  for (let i = 0; i < 4200; i++) {
    const x = x0 + (x1 - x0) * rnd(i), z = z0 + (z1 - z0) * rnd(i + .37);
    if (PATHS.some((r) => inside(x, z, r, .12)) || Math.hypot((x - pond.x) / (pond.rx + .75), (z - pond.z) / (pond.rz + .75)) < 1) continue;
    const patch = Math.sin(x * .55 + 1) * Math.sin(z * .47) + Math.sin(x * .21 - z * .3); // 草の濃いところと薄いところ
    if (patch < -.55 && rnd(i + .71) < .75) continue;
    plant(x, z, CURB + .012, .6 + .55 * rnd(i + .53) + .18 * Math.max(0, patch));
  }
  // 木や石の根元・池のふち・砂の道のふちは、背の高い草で地面となじませる
  for (const p of layout.placed) {
    if (p.far || !/tree|bamboo|boulder|hydrangea/.test(p.asset)) continue;
    if (!inside(p.x, p.z, [x0, z0, x1, z1], 0) && p.y < 1) continue;
    const r = { bamboo_grove: 1.5, mossy_boulder: 1.6, hydrangea_bush: .75 }[p.asset] ?? .5;
    for (let i = 0; i < 9; i++) { const a = i * .7 + p.x, q = r * p.s * (.85 + .4 * rnd(i + p.z)); plant(p.x + Math.cos(a) * q, p.z + Math.sin(a) * q, p.y + .01, 1 + .7 * rnd(i + p.x)); }
  }
  for (let i = 0; i < 110; i++) { const a = i / 110 * Math.PI * 2; if (rnd(i + .2) < .7) plant(pond.x + Math.cos(a) * (pond.rx + .7), pond.z + Math.sin(a) * (pond.rz + .7), CURB + .01, 1.1 + .9 * rnd(i)); }
  const T = TERRACE;
  for (let i = 0; i < 420; i++) { const x = (rnd(i + 5.1) * 2 - 1) * (T.x - .4), z = T.z0 + .6 + (T.z1 - T.z0 - 1.4) * rnd(i + 7.7); if (Math.abs(x) > 3.3 || z < -107) plant(x, z, T.y, .7 + .7 * rnd(i)); }

  // 川の土手と、川原のふち
  for (let i = 0; i < 9000; i++) {
    const x = -91 + 182 * rnd(i + .11), z = RIVER.z + (rnd(i + .43) * 2 - 1) * (RIVER.half - .4), s = fromWater(x, z);
    if (s < 2.6 || s < 4.2 && rnd(i + .9) < .45 || BRIDGE_X.some((b) => Math.abs(x - b) < 8.2)) continue;
    plant(x, z, bedY(x, z) - .01, .9 + 1.1 * rnd(i + .7) + (s < 4.5 ? .7 : 0));
  }
  // 田んぼの稲。1 m の列をならべる
  for (const [x0, z0, x1, z1] of PADDIES) for (let z = z0 + .45; z < z1 - .2; z += .5) for (let x = x0 + .7; x < x1 - .4; x += 1.0) {
    const k = `${Math.floor(x / 9)},${Math.floor(z / 9)}`;
    if (!riceCells.has(k)) riceCells.set(k, []);
    riceCells.get(k).push([x + .05 * rnd(id), CURB + .02, z + .05 * rnd(id + .5), .9 + .25 * rnd(id + .3), rnd(id++ + .8) < .5 ? 0 : Math.PI]);
  }

  const list = [];
  for (const [items, prims, reach] of [...[...cells.values()].map((c) => [c, grassPrims, 1]), ...[...riceCells.values()].map((c) => [c, rice, 1.7])]) {
    const ms = instanced(prims, items.length, { cast: false }), at = new THREE.Vector3();
    items.forEach(([x, y, z, s, r], i) => { at.x += x / items.length; at.z += z / items.length; ms.forEach((m) => m.setMatrixAt(i, M.compose(V.set(x, y, z), Q.setFromAxisAngle(UP, r), SC.setScalar(s)))); });
    scene.add(...ms);
    list.push({ ms, at, reach });
  }
  return (p, far) => { for (const { ms, at, reach } of list) { const on = Math.hypot(at.x - p.x, at.z - p.z) < far * reach; for (const m of ms) m.visible = on; } };
}

// 神社・公園の池とベンチ・電線（アセットにない部分は簡単な形で補う）
export function buildExtras(scene, layout, mats) {
  const T = TERRACE;
  const add = (geos, mat, cast = true) => {
    const m = new THREE.Mesh(mergeGeometries(geos.map((g) => (g.index ? g.toNonIndexed() : g))), mat);
    m.castShadow = cast; m.receiveShadow = true;
    scene.add(m);
    return m;
  };
  const stone = mats['city:Mat_DarkGranite'], cedar = mats['city:Mat_Cedar_Timber'], kawara = mats['city:Mat_Kawara_Roof'];
  const step = new THREE.MeshStandardMaterial({ color: 0x9d9b93, roughness: .95 });
  const moss = new THREE.MeshStandardMaterial({ map: tex(LAWN), color: 0xb8c4a4, roughness: 1 });
  const red = new THREE.MeshStandardMaterial({ color: 0xc23a22, roughness: .55 });
  const black = new THREE.MeshStandardMaterial({ color: 0x1d1c1e, roughness: .6 });
  const white = new THREE.MeshStandardMaterial({ color: 0xf4f1e8, roughness: .8, side: THREE.DoubleSide });

  // 石段と台地
  const n = 14, geos = [];
  for (let i = 0; i < n; i++) {
    const h = (T.y - CURB) * (i + 1) / n + CURB, d = (T.stairZ - T.z1) / n;
    geos.push(block(T.stairX * 2, h, d + .02, 0, h / 2, T.stairZ - d * (i + .5)));
  }
  for (const s of [-1, 1]) geos.push(block(.35, .5, T.stairZ - T.z1 + 1, s * (T.stairX + .17), T.y / 2 + .45, (T.stairZ + T.z1) / 2, 0, Math.atan((T.y - CURB) / (T.stairZ - T.z1))));
  add(geos, step);
  const w = T.x - T.stairX, zc = (T.z0 + T.z1) / 2, dz = T.z1 - T.z0;
  const wall = [];
  for (const s of [-1, 1]) for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) wall.push(block(w / 6 - .04, T.y / 4 - .03, .5, s * (T.stairX + w * (i + .5 + (r % 2 ? .12 : 0)) / 6.12), T.y * (r + .5) / 4, T.z1 + .05));
  add(wall, step);
  add([block(T.x * 2, T.y, dz - .1, 0, T.y / 2 - .01, zc)], step);
  add([sheet(-T.x, T.z0, T.x, T.z1 - .1, T.y, 5)], moss);
  const path = [];
  for (let z = T.z1 - .7; z > -100; z -= 1.15) path.push(block(2.5, .05, 1.06, 0, T.y + .012, z));
  for (let z = -51 - LOT + .5; z > T.stairZ; z -= 1.15) path.push(block(3, .05, 1.06, 0, CURB + .012, z));
  add(path, step);

  // 鳥居
  const tr = [], tb = [];
  for (const [z, hw, h, y] of [[-77.6, 2.9, 5.4, CURB], [-88, 2.3, 4.2, T.y]]) {
    for (const s of [-1, 1]) {
      tr.push(new THREE.CylinderGeometry(.19, .23, h, 14).translate(s * hw, y + h / 2, z));
      tb.push(new THREE.CylinderGeometry(.27, .29, .5, 14).translate(s * hw, y + .25, z));
    }
    tr.push(block(hw * 2 + 1.1, .28, .24, 0, y + h * .8, z), block(hw * 2 + 1.7, .3, .34, 0, y + h + .1, z), block(.3, h * .2, .16, 0, y + h * .91, z));
    tb.push(block(hw * 2 + 2.1, .2, .5, 0, y + h + .34, z));
  }
  add(tr, red); add(tb, black);

  // 社殿
  const y = T.y, z0 = -103;
  add([block(5.6, .5, 4.8, 0, y + .25, z0), block(2.4, .25, .7, 0, y + .12, z0 + 2.7)], stone);
  const wood = [block(3.8, 2.3, 2.8, 0, y + 1.65, z0 - .4)];
  for (const sx of [-1, 1]) wood.push(block(.2, 2.6, .2, sx * 2.1, y + 1.8, z0 + 1.8), block(.2, 2.6, .2, sx * 2.1, y + 1.8, z0 - 2));
  wood.push(block(4.6, .22, .22, 0, y + 3, z0 + 1.8), block(1, .7, .6, 0, y + .85, z0 + 1.7));
  add(wood, cedar);
  add([block(5.6, .16, 3.3, 0, y + 3.72, z0 + 1.45, 0, .52), block(5.6, .16, 3.3, 0, y + 3.72, z0 - 1.45, 0, -.52), block(5.8, .3, .4, 0, y + 4.56, z0)], kawara);
  const gable = new THREE.Shape([new THREE.Vector2(-2.3, 0), new THREE.Vector2(2.3, 0), new THREE.Vector2(0, 1.3)]);
  add([-2, 2].map((x) => new THREE.ShapeGeometry(gable).rotateY(Math.PI / 2).translate(x, y + 3.05, z0)), white);
  const rope = [new THREE.CylinderGeometry(.09, .09, 4.1, 10).rotateZ(Math.PI / 2).translate(0, y + 2.75, z0 + 1.95)];
  add(rope, new THREE.MeshStandardMaterial({ color: 0xcdb474, roughness: 1 }));
  add([-1.2, -.4, .4, 1.2].map((x) => new THREE.PlaneGeometry(.22, .5).translate(x, y + 2.42, z0 + 1.96)), white, false);

  // 川べりの街灯。丸い灯りは夜に光る
  const globe = new THREE.MeshStandardMaterial({ color: 0xfff6e4, emissive: 0xffd9a0, emissiveIntensity: 0, roughness: .4 }), iron = [], globes = [];
  for (const [x, z] of layout.posts) {
    iron.push(new THREE.CylinderGeometry(.045, .06, 3, 10).translate(x, CURB + 1.5, z), new THREE.CylinderGeometry(.1, .13, .4, 10).translate(x, CURB + .2, z), new THREE.CylinderGeometry(.12, .07, .1, 12).translate(x, CURB + 3.02, z));
    globes.push(new THREE.SphereGeometry(.2, 18, 12).translate(x, CURB + 3.24, z));
  }
  add(iron, black); add(globes, globe, false);

  // 池・ベンチ
  const { pond } = layout;
  const water = new THREE.Mesh(new THREE.CircleGeometry(1, 40).rotateX(-Math.PI / 2).scale(pond.rx, 1, pond.rz), new THREE.MeshStandardMaterial({ color: 0x2f6573, roughness: .06, metalness: .35 }));
  water.position.set(pond.x, CURB + .04, pond.z);
  scene.add(water);
  const rocks = [];
  for (let i = 0; i < 34; i++) {
    const a = i / 34 * Math.PI * 2, r = .38 + .2 * Math.abs(Math.sin(i * 7.3));
    rocks.push(new THREE.DodecahedronGeometry(r).scale(1.3, .75, 1).rotateY(i).translate(pond.x + Math.cos(a) * (pond.rx + .1), CURB + .1, pond.z + Math.sin(a) * (pond.rz + .1)));
  }
  add(rocks, step);
  const seat = [], leg = [];
  for (const b of layout.benches) {
    const f = Math.cos(b.rot);
    for (const o of [-.16, 0, .16]) seat.push(block(1.7, .05, .13, b.x, CURB + .45, b.z + o));
    seat.push(block(1.7, .13, .05, b.x, CURB + .68, b.z - f * .25), block(1.7, .13, .05, b.x, CURB + .85, b.z - f * .27));
    for (const o of [-.7, .7]) leg.push(block(.06, .45, .4, b.x + o, CURB + .22, b.z), block(.06, .5, .05, b.x + o, CURB + .68, b.z - f * .22));
  }
  add(seat, cedar); add(leg, black);

  // 電線（少したるませる）
  const pts = [];
  for (const [a, b] of layout.wires) for (const [h, o] of [[9.2, -.1], [9.2, .1], [8.5, -.1], [8.5, .1], [7.3, 0], [6.9, .05]]) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), sag = L * .022, nx = -(b[1] - a[1]) / L, nz = (b[0] - a[0]) / L;
    for (let i = 0; i < 10; i++) for (const t of [i / 10, (i + 1) / 10]) pts.push(a[0] + (b[0] - a[0]) * t + nx * o, h + CURB - 4 * sag * t * (1 - t), a[1] + (b[1] - a[1]) * t + nz * o);
  }
  const wg = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  scene.add(new THREE.LineSegments(wg, new THREE.LineBasicMaterial({ color: 0x15171c, transparent: true, opacity: .75 })));
  return { globe };
}

// 空
export const MOODS = {
  day: { label: '昼', top: 0x2f6fc4, mid: 0x86b7e8, low: 0xdcebf5, fog: 0xc3d8ea, sun: 0xfff3dd, sunI: 3.0, sunPos: [45, 70, 38], hemi: [0xe8f0fa, 0xa39c8a, 1.35], env: .75, exp: .88, glow: .3, cloud: 0xffffff, cloudA: .85, lamp: 0 },
  golden: { label: '夕方', top: 0x4a68a8, mid: 0xd9ab98, low: 0xffd9a0, fog: 0xdcb8a0, sun: 0xffb066, sunI: 3.2, sunPos: [-70, 26, 34], hemi: [0xc9bfd8, 0x8a7260, 1.0], env: .6, exp: 1, glow: 1, cloud: 0xffc3a0, cloudA: .8, lamp: .5 },
  night: { label: '夜', top: 0x050914, mid: 0x0f1a33, low: 0x263552, fog: 0x111a2c, sun: 0x9db8ee, sunI: .55, sunPos: [-40, 60, -20], hemi: [0x5870a8, 0x2a2930, .8], env: .5, exp: 1.15, glow: 2.2, cloud: 0x2b3854, cloudA: .5, lamp: 1 },
};

export function buildSky(scene) {
  const geo = new THREE.SphereGeometry(700, 32, 24);
  geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 3), 3));
  const dome = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false }));
  dome.renderOrder = -2;
  scene.add(dome);

  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128;
  const x = cv.getContext('2d');
  for (let i = 0; i < 26; i++) {
    const px = 40 + 176 * ((i * .618) % 1), r = 16 + 24 * ((i * .37) % 1), py = 82 - 34 * ((i * .27) % 1) * Math.sin(Math.PI * (px - 20) / 216);
    const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, 'rgba(255,255,255,.42)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 256, 128);
  }
  const cloudMat = new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), fog: false, depthWrite: false, transparent: true });
  const clouds = new THREE.Group();
  for (let i = 0; i < 16; i++) {
    const s = new THREE.Sprite(cloudMat), a = i * 2.4, r = 380 + 130 * ((i * .43) % 1);
    s.position.set(Math.cos(a) * r, 150 + 110 * ((i * .71) % 1), Math.sin(a) * r);
    const w = 120 + 120 * ((i * .33) % 1); s.scale.set(w, w * .42, 1); s.renderOrder = -1;
    clouds.add(s);
  }
  scene.add(clouds);
  return {
    dome, clouds,
    set(m) {
      const col = geo.attributes.color, pos = geo.attributes.position, c = new THREE.Color(), a = new THREE.Color(m.top), b = new THREE.Color(m.mid), l = new THREE.Color(m.low);
      for (let i = 0; i < pos.count; i++) {
        const e = Math.max(0, pos.getY(i) / 700);
        if (e < .28) c.lerpColors(l, b, e / .28); else c.lerpColors(b, a, Math.min(1, (e - .28) / .5));
        c.toArray(col.array, i * 3);
      }
      col.needsUpdate = true;
      cloudMat.color.set(m.cloud); cloudMat.opacity = m.cloudA;
    },
  };
}
