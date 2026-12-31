// 街の見た目を組み立てる。同じ形はまとめて描く（InstancedMesh）ので、建物や木が多くても軽い。
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ROAD_X, ROAD_Z, ROAD_HALF, LOT, CURB, BLOCKS, TERRACE } from './layout.js';

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), SC = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
export const matrixOf = (p) => M.compose(V.set(p.x, p.y, p.z), Q.setFromAxisAngle(UP, p.rot), SC.setScalar(p.s ?? 1));

const texLoader = new THREE.TextureLoader();
function tex(name, color = true) {
  const t = texLoader.load(`../city/blender/textures/${name}.png`);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function loadGLB(url, onProgress) {
  return new Promise((ok, ng) => new GLTFLoader().load(url, ok, onProgress, ng));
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

export function buildGround(scene) {
  const asphaltT = tex('asphalt_albedo'), paveT = tex('concrete_albedo');
  const asphalt = new THREE.MeshStandardMaterial({ map: asphaltT, color: new THREE.Color(1.9, 1.9, 1.95), roughness: .95 });
  const lotMat = new THREE.MeshStandardMaterial({ color: 0xa8a49b, roughness: .95 });
  const pave = new THREE.MeshStandardMaterial({ map: paveT, color: 0xd9d3c8, roughness: .9 });
  const curb = new THREE.MeshStandardMaterial({ color: 0xb9b7b0, roughness: .85 });
  const grass = new THREE.MeshStandardMaterial({ color: 0x7f9660, roughness: 1 });
  const sand = new THREE.MeshStandardMaterial({ color: 0xcdb78c, roughness: 1 });
  const paint = new THREE.MeshStandardMaterial({ color: 0xe9e9e4, roughness: .7, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const add = (geos, mat) => {
    const m = new THREE.Mesh(mergeGeometries(geos), mat);
    m.receiveShadow = true;
    scene.add(m);
    return m;
  };
  const RX = 60 + ROAD_HALF, RZ = 50 + ROAD_HALF;
  add([sheet(-RX, -RZ, RX, RZ, 0, 5)], asphalt);

  // 歩道と縁石
  const walk = [], edge = [];
  const rimEdge = (x0, z0, x1, z1) => {
    const w = .18, h = CURB + .012;
    edge.push(block(x1 - x0, h, w, (x0 + x1) / 2, h / 2, z0 + w / 2), block(x1 - x0, h, w, (x0 + x1) / 2, h / 2, z1 - w / 2),
      block(w, h, z1 - z0, x0 + w / 2, h / 2, (z0 + z1) / 2), block(w, h, z1 - z0, x1 - w / 2, h / 2, (z0 + z1) / 2));
  };
  for (const b of BLOCKS) { walk.push(sheet(b.x0, b.z0, b.x1, b.z1, CURB, 2.4)); rimEdge(b.x0, b.z0, b.x1, b.z1); }
  walk.push(sheet(-90, -78, 90, -RZ, CURB, 2.4), sheet(-90, RZ, 90, 76, CURB, 2.4), sheet(-90, -RZ, -RX, RZ, CURB, 2.4), sheet(RX, -RZ, 90, RZ, CURB, 2.4));
  {
    const w = .18, h = CURB + .012;
    edge.push(block(2 * RX, h, w, 0, h / 2, -RZ - w / 2), block(2 * RX, h, w, 0, h / 2, RZ + w / 2), block(w, h, 2 * RZ, -RX - w / 2, h / 2, 0), block(w, h, 2 * RZ, RX + w / 2, h / 2, 0));
  }
  add(walk, pave);
  add(edge, curb);

  // 敷地
  const lots = [], y = CURB + .012;
  const inset = LOT - ROAD_HALF;
  for (const b of BLOCKS) if (b.id !== 'park') lots.push(sheet(b.x0 + inset, b.z0 + inset, b.x1 - inset, b.z1 - inset, y, 6));
  lots.push(sheet(-90, -78, -3.2, -50 - LOT, y, 6), sheet(3.2, -78, 90, -50 - LOT, y, 6), sheet(-90, 50 + LOT, 90, 76, y, 6), sheet(-90, -50 - LOT, -60 - LOT, 50 + LOT, y, 6), sheet(60 + LOT, -50 - LOT, 90, 50 + LOT, y, 6));
  add(lots, lotMat);
  const pk = BLOCKS.find((b) => b.id === 'park');
  add([sheet(pk.x0 + inset, pk.z0 + inset, pk.x1 - inset, pk.z1 - inset, y, 6)], grass);
  add([sheet(-31.6, 32.4, -28.4, pk.z1 - inset, y + .015, 4), sheet(-42, 32.4, -17, 35.6, y + .012, 4), sheet(-42, 16, -17, 18.6, y + .012, 4), sheet(-44.6, 16, -42, 35.6, y + .014, 4), sheet(-17, 16, -14.6, 35.6, y + .014, 4), sheet(-27, pk.z0 + inset + 2.7, -24.6, 16, y + .014, 4), sheet(-14.7, 24.6, pk.x1 - inset, 27, y + .012, 4)], sand);

  // 白線・横断歩道・停止線
  const lines = [], ly = .012, L = (x0, z0, x1, z1) => lines.push(sheet(x0, z0, x1, z1, ly, 1));
  const spansX = [[-60, 0], [0, 60]], spansZ = [[-50, 0], [0, 50]];
  for (const z of ROAD_Z) for (const [a, b] of spansX) {
    for (let x = a + 11; x < b - 11; x += 5) L(x, z - .07, x + 2.8, z + .07);
    for (const s of [-1, 1]) L(a + 10, z + s * (ROAD_HALF - .45) - .06, b - 10, z + s * (ROAD_HALF - .45) + .06);
  }
  for (const x of ROAD_X) for (const [a, b] of spansZ) {
    for (let z = a + 11; z < b - 11; z += 5) L(x - .07, z, x + .07, z + 2.8);
    for (const s of [-1, 1]) L(x + s * (ROAD_HALF - .45) - .06, a + 10, x + s * (ROAD_HALF - .45) + .06, b - 10);
  }
  for (const cx of ROAD_X) for (const cz of ROAD_Z) for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    if (Math.abs(cx + dx * 20) > 60 || Math.abs(cz + dz * 20) > 50) continue; // 道路のない側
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
}

// 街の外の里山と、遠くの森
export function buildHills(scene) {
  const hash = (x, z) => { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); };
  const noise = (x, z) => {
    const i = Math.floor(x), j = Math.floor(z), f = x - i, g = z - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(hash(i, j), hash(i + 1, j), u), THREE.MathUtils.lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v);
  };
  const height = (x, z) => {
    const d = Math.hypot(Math.max(0, Math.abs(x) - 92), Math.max(0, z - 80, -86 - z - (Math.abs(x) < 20 ? 28 : 0)));
    const k = THREE.MathUtils.smoothstep(d, 0, 130);
    return .1 + k * (10 + 34 * noise(x / 75 + 9, z / 75 + 4) + 7 * noise(x / 24, z / 24)) + (d > 0 ? Math.min(1, d / 8) * .8 : 0);
  };
  const g = new THREE.PlaneGeometry(900, 900, 150, 150).rotateX(-Math.PI / 2);
  const p = g.attributes.position, col = new Float32Array(p.count * 3), c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i);
    p.setY(i, height(x, z));
    c.setHSL(.25 + .05 * noise(x / 30, z / 30), .24, .31 + .1 * noise(x / 12, z / 12), THREE.SRGBColorSpace).toArray(col, i * 3);
  }
  // 街の下は板で隠れるので下げておく
  for (let i = 0; i < p.count; i++) if (Math.abs(p.getX(i)) < 86 && p.getZ(i) > -75 && p.getZ(i) < 73) p.setY(i, -1);
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  const hills = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 }));
  hills.receiveShadow = true;
  scene.add(hills);

  const cone = mergeGeometries([new THREE.ConeGeometry(2.6, 6, 7, 1, true).translate(0, 4.4, 0), new THREE.ConeGeometry(1.9, 5, 7, 1, true).translate(0, 7.4, 0)]);
  const n = 1500, trees = new THREE.InstancedMesh(cone, new THREE.MeshStandardMaterial({ roughness: 1, flatShading: true }), n);
  let k = 0;
  for (let i = 0; k < n && i < 20000; i++) {
    const a = hash(i, 1) * Math.PI * 2, r = 105 + 190 * Math.sqrt(hash(i, 2)), x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (Math.abs(x) < 97 && z > -92 && z < 86) continue;
    if (Math.abs(x) < 17 && z > -114 && z < 0) continue;
    const s = .75 + .8 * hash(i, 3);
    trees.setMatrixAt(k, M.compose(V.set(x, height(x, z) - .5, z), Q.setFromAxisAngle(UP, i), SC.set(s, s * (.9 + .4 * hash(i, 4)), s)));
    trees.setColorAt(k++, c.setHSL(.27 + .1 * hash(i, 5), .26, .2 + .12 * hash(i, 6), THREE.SRGBColorSpace));
  }
  trees.count = k;
  scene.add(trees);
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
  const moss = new THREE.MeshStandardMaterial({ color: 0x7c8f58, roughness: 1 });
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
  add([block(T.x * 2, T.y, dz - .1, 0, T.y / 2 - .005, zc)], moss);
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
