import * as THREE from 'three';
import { buildLayout, groundY, inBounds, AREAS, SPOTS, ROAD_HALF, BLOCKS, SHORES, PADDIES, TERRACE, CURB } from './layout.js';
import { RIVER, ARCH, BRIDGE_X, buildRiver, deckAt, fromWater, inRiver } from './river.js';
import { loadGLB, primitives, instanced, matrixOf, buildGround, buildHills, hillHeight, lawnTexture, buildGrass, buildExtras, buildSky, MOODS } from './world.js';
import { createSignals, createCars, createPeople } from './traffic.js';
import { buildPeople, createAvatar } from './people.js';
import { createVisibility } from './visibility.js';
import { createInput } from './controls.js';
import { buildHeights } from './heights.js';
import { spring } from './smooth.js';
import { createArsenal } from './arsenal.js';
import { createDebris } from './debris.js';
import { createTurbo, FLY, TOP } from './turbo.js';
import { PART_DEFINITIONS } from '../../itako-ritual/js/parts/index.js';
import { createMaterialLibrary } from '../../itako-ritual/js/materials.js';

let hero = null, heroLoad, selected = 'hoodie_youth';
const $ = (id) => document.getElementById(id);
const touchDevice = matchMedia('(pointer: coarse)').matches;
document.body.classList.toggle('touch', touchDevice);

const visibility = createVisibility();
const renderer = new THREE.WebGLRenderer({ antialias: !touchDevice, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
$('view').appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 1, .1, 1600);
const hemi = new THREE.HemisphereLight();
const sun = new THREE.DirectionalLight();
sun.castShadow = true;
const R = touchDevice ? 28 : 48;
Object.assign(sun.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: 260 });
sun.shadow.mapSize.setScalar(touchDevice ? 1024 : 2048);
sun.shadow.bias = -.0004; sun.shadow.normalBias = .04;
scene.add(hemi, sun, sun.target);
const lampLights = Array.from({ length: 5 }, () => { const l = new THREE.PointLight(0xffdca8, 0, 22, 1.6); scene.add(l); return l; });

function resize() {
  renderer.setPixelRatio(Math.min(devicePixelRatio, lite ? 1 : touchDevice ? 1.3 : 1.75) * quality);
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.fov = camera.aspect < 1 ? 72 : 60;
  camera.updateProjectionMatrix();
}
let lite = false, quality = 1, showGrass = null;
addEventListener('resize', resize);
resize();

const input = createInput(renderer.domElement, $('stick'), $('knob'));
const player = { x: 7, z: 7, y: CURB, vy: 0, rot: Math.PI, speed: 0, vx: 0, vz: 0, turn: 0, thrust: 0, air: false, climb: 0, spin: 0, dx: 0, dz: 1 };
const SKY = 55; // 飛べる高さの上限
let heights, hillAt, river, globe, turbo = null, arsenal = null, debris = null, struck = 0;
const breeze = { value: 0 }; // のぼり旗をゆらす時間
const BIKES = [0x2d6fa8, 0xb9bec4, 0x9c2f2b, 0x2f6b4f, 0xe6dfcf, 0x31343a];
let dive = null; // 急降下アタックの経過時間
let aiming = 0, hand = 0; // 撃った直後に体を的へ向ける時間と、次に撃つ手
let layout, signals, cars, crowd, avatar, sky, rootNode, metaData, treasures = [], first = false, mood = 'day', started = false, area = '', clock = 0;

// --- 時間帯 ---
const pmrem = new THREE.PMREMGenerator(renderer);
const glowing = new Map();
function setMood(name) {
  mood = name;
  const m = MOODS[name];
  sky.set(m);
  lampLights.forEach((L) => { L.visible = m.lamp > 0; });
  if (globe) globe.emissiveIntensity = m.lamp * 2.4;
  scene.fog = new THREE.Fog(m.fog, 90, name === 'night' ? 480 : 760);
  sun.color.set(m.sun); sun.intensity = m.sunI;
  hemi.color.set(m.hemi[0]); hemi.groundColor.set(m.hemi[1]); hemi.intensity = m.hemi[2];
  renderer.toneMappingExposure = m.exp;
  const env = new THREE.Scene();
  env.add(sky.dome.clone(), new THREE.Mesh(new THREE.CircleGeometry(690, 24).rotateX(-Math.PI / 2).translate(0, -4, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(m.fog).multiplyScalar(.45), fog: false })));
  scene.environment?.dispose();
  scene.environment = pmrem.fromScene(env, 0, 1, 900).texture;
  scene.environmentIntensity = m.env;
  hero?.setMood(name);
  for (const [mat, base] of glowing) mat.emissiveIntensity = base * m.glow;
  document.querySelectorAll('[data-mood]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.mood === name));
}

// --- 読み込み ---
async function load() {
  metaData = await (await fetch('./models/town_assets.json')).json();
  layout = buildLayout(metaData);
  const folk = loadGLB('./models/townspeople.glb');
  folk.catch(() => {}); // 失敗は下の await で受け取る
  const gltf = await loadGLB('./models/town_assets.glb', (e) => {
    const p = Math.min(1, e.loaded / (e.total || 10540000));
    $('bar').style.width = `${p * 100}%`;
    $('status').textContent = p < 1 ? `街を読み込んでいます… ${Math.round(p * 100)}%` : '建物を並べています…';
  });
  buildPeople((await folk).scene);
  rootNode = gltf.scene;
  heights = buildHeights(rootNode, layout, metaData, groundY);
  const mats = {};
  rootNode.traverse((o) => { if (o.isMesh) mats[o.material.name] = o.material; });

  sky = buildSky(scene);
  buildGround(scene);
  hillAt = buildHills(scene);
  river = buildRiver(scene, { hill: hillHeight, lawn: lawnTexture(), anisotropy: touchDevice ? 4 : 8, props: layout.placed.filter((p) => /river_stone/.test(p.asset)).map((p) => ({ ...p, r: metaData[p.asset].max[0] })) });
  globe = buildExtras(scene, layout, mats).globe;
  showGrass = buildGrass(scene, rootNode, layout);
  for (const m of Object.values(mats)) {
    for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = touchDevice ? 4 : 8; // ななめから見てもぼやけないように
    if (m.transparent) { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; } // 壁の汚れの層がちらつかないように
  }
  for (const m of Object.values(mats)) if (m.alphaTest > 0) { m.alphaToCoverage = true; if (m.map) m.map.anisotropy = 4; } // 葉のふちをなめらかに

  sway(mats['street:Street_Cloth']);
  debris = createDebris(scene, rootNode, layout.loose, { floorAt: (x, z, y) => { const f = heights.floorAt(x, z, y); return f < RIVER.water && inRiver(x, z) ? RIVER.water - .1 : f; }, boxes: layout.boxes });
  const groups = new Map();
  for (const p of layout.placed) { const tree = /tree|bamboo|hydrangea|boulder|stone|susuki/.test(p.asset), k = p.asset + (p.far ? '|far' : '|') + (tree ? (Math.abs(p.x) > Math.abs(p.z) ? (p.x > 0 ? 'E' : 'W') : p.z > 0 ? (p.z > 100 ? 'S2' : 'S') : 'N') : ''); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(p); }
  for (const [k, list] of groups) {
    const ms = instanced(primitives(rootNode, k.split('|')[0]), list.length, { cast: !k.includes('|far') });
    const matrices = list.map(p => matrixOf(p).clone()), small = SMALL.test(k);
    const colors = k.startsWith('bicycle') ? list.map((p) => new THREE.Color(BIKES[p.color % BIKES.length])) : undefined;
    if (colors) for (const m of ms) if (/Frame/.test(m.material.name)) { m.material = m.material.clone(); m.material.color.set(0xffffff); colors.forEach((c, i) => m.setColorAt(i, c)); }
    matrices.forEach((matrix, i) => ms.forEach(m => m.setMatrixAt(i, matrix)));
    if (list.length > 1 || small) visibility.register(ms, matrices, { far: small ? (touchDevice ? 48 : 85) : Infinity, colors });
    scene.add(...ms);
  }
  signals = createSignals(scene, rootNode, layout.signals);
  cars = createCars(scene, rootNode, metaData, layout.parked, signals);
  crowd = createPeople(scene, touchDevice);
  scene.traverse((o) => {
    const m = o.material;
    if (!m || Array.isArray(m) || !m.emissive || glowing.has(m)) return;
    if (m.emissiveIntensity > 0 && (m.emissive.r + m.emissive.g + m.emissive.b) > 0 && !/Signal_/.test(m.name)) glowing.set(m, m.emissiveIntensity);
  });
  buildTreasures();
  setMood('day');
  if (selected === 'gravis') {
    // Keep rendering the overview while the optional character downloads.
    avatar = createAvatar('hoodie_youth');
    scene.add(avatar);
  }
  pickAvatar(selected);
  buildMap();
  // 初めて見えた瞬間に止まらないように、画像と描き方を先に準備しておく
  for (const m of Object.values(mats)) for (const t of [m.map, m.normalMap, m.roughnessMap, m.metalnessMap, m.emissiveMap]) if (t) renderer.initTexture(t);
  renderer.compile(scene, camera);
  $('loading').hidden = true;
  renderer.setAnimationLoop(frame);

  // 山は遠景なので、街を表示してから読み込む
  loadGLB('../mountain/models/mountain_japanese_peak.glb').then((g) => {
    g.scene.scale.setScalar(4.6);
    g.scene.position.set(-25, -6, -370);
    scene.add(g.scene);
  }).catch((e) => console.warn('山を読み込めませんでした', e));
}

const SMALL = /^(bicycle|cycle|postbox|sign|curve|guardrail|shop_board|nobori|river_stone_[345]|susuki|hydrangea)/;
// のぼり旗の布を風でゆらす。竿から離れたところほど大きく動く
function sway(mat) {
  mat.onBeforeCompile = (s) => {
    s.uniforms.breeze = breeze;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float breeze;').replace('#include <begin_vertex>', `#include <begin_vertex>
      { float far = clamp(position.x / .6, 0., 1.), low = 1. - .7 * clamp((position.y - .57) / 1.8, 0., 1.), at = breeze + instanceMatrix[3].x * .7 + instanceMatrix[3].z;
        transformed.z += far * low * (.075 * sin(at * 2.6 - position.x * 7. + position.y * 1.6) + .05 * sin(at * 1.1)); }`);
  };
}

async function pickAvatar(name) {
  selected = name;
  document.querySelectorAll('[data-avatar]').forEach(b => b.setAttribute('aria-pressed', b.dataset.avatar === name));
  if (!rootNode) return;
  if (name === 'gravis') {
    $('start').disabled = true;
    $('status').textContent = 'GRAVISを読み込んでいます…';
    try {
      heroLoad ??= import('./gravis.js').then(m => m.createGravis(renderer));
      const loaded = await heroLoad;
      if (selected !== name) return;
      hero = loaded;
    } catch (err) {
      heroLoad = null;
      if (selected !== name) return;
      console.error(err);
      pickAvatar('hoodie_youth');
      $('status').textContent = 'GRAVISを読み込めませんでした。もう一度選んでください。';
      return;
    }
  } else hero = null;
  if (avatar) scene.remove(avatar);
  avatar = hero ? hero.avatar : createAvatar(name);
  scene.add(avatar);
  turbo?.stop(); arsenal?.clear();
  if (hero) { turbo ??= createTurbo(scene, hero.body, touchDevice); arsenal ??= createArsenal(scene, touchDevice, (x, y, z) => solidAt(x, y, z) || debris.touch(x, y, z), (at, size) => debris.blow(at.x, at.y, at.z, .7 + size * .95, 4.5 + size * 1.5)); hero.setMood(mood); renderer.compile(scene, camera); }
  $('start').disabled = false;
  $('status').textContent = hero ? '4つの技と空を飛ぶ力が使えます' : '準備ができました';
}

// --- さがしもの ---
function buildTreasures() {
  const lib = createMaterialLibrary();
  const ringGeo = new THREE.RingGeometry(.55, .68, 40).rotateX(-Math.PI / 2);
  treasures = layout.treasures.map((t) => {
    const g = new THREE.Group(), item = PART_DEFINITIONS.find((p) => p.id === t.id).build(lib);
    const box = new THREE.Box3().setFromObject(item), size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
    const holder = new THREE.Group();
    item.position.sub(mid); holder.add(item);
    holder.scale.setScalar(.85 / Math.max(size.x, size.y, size.z));
    holder.position.y = 1.15;
    const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xffd34d, transparent: true, opacity: .9 }));
    ring.position.y = .04;
    g.add(holder, ring);
    g.position.set(t.x, t.y, t.z);
    scene.add(g);
    return { ...t, g, holder, ring, item, found: false };
  });
  drawQuest();
}
function drawQuest() {
  const n = treasures.filter((t) => t.found).length;
  $('quest-count').textContent = `${n} / ${treasures.length}`;
  $('quest-list').replaceChildren(...treasures.map((t) => {
    const li = document.createElement('li');
    li.className = t.found ? 'done' : '';
    li.textContent = t.found ? t.name : `ヒント：${t.hint}`;
    return li;
  }));
}
let toastTimer;
function toast(text, ms = 2600) {
  $('toast').textContent = text; $('toast').classList.add('on');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').classList.remove('on'), ms);
}

// --- 地図 ---
const mapBase = document.createElement('canvas');
const MAP = { x0: -92, z0: -114, w: 184, h: 342, k: 4 };
function buildMap() {
  mapBase.width = MAP.w * MAP.k; mapBase.height = MAP.h * MAP.k;
  const c = mapBase.getContext('2d');
  c.scale(MAP.k, MAP.k); c.translate(-MAP.x0, -MAP.z0);
  const rect = (col, x0, z0, x1, z1) => { c.fillStyle = col; c.fillRect(x0, z0, x1 - x0, z1 - z0); };
  rect('#a9c39a', MAP.x0, MAP.z0, 92, 228); rect('#e9e4da', -90, -78, 90, 226);
  rect('#ffffff', -60 - ROAD_HALF, -50 - ROAD_HALF, 60 + ROAD_HALF, 200 + ROAD_HALF);
  for (const b of [...BLOCKS, ...SHORES]) rect(/park|paddy/.test(b.id) ? '#b7d7a0' : '#e9e4da', b.x0, b.z0, b.x1, b.z1);
  for (const r of PADDIES) rect('#9fcf9a', ...r);
  // 川と橋
  rect('#b7d7a0', -92, RIVER.z - RIVER.half, 92, RIVER.z + RIVER.half);
  for (let x = -92; x < 92; x += .5) for (const [w, col] of [[2.6, '#d9d2c0'], [0, '#8fc0d6']]) { let a = null, b = 0; for (let z = 80; z < 120; z += .25) if (fromWater(x, z) < w) { a ??= z; b = z; } rect(col, x, a, x + .55, b + .25); }
  for (const x of BRIDGE_X) { rect('#e9e4da', x - 7.7, 79.5, x + 7.7, 120.5); rect('#ffffff', x - ROAD_HALF, 79.5, x + ROAD_HALF, 120.5); }
  rect('#cf4a33', ARCH.x - 1.5, 80.5, ARCH.x + 1.5, 119.5);
  rect('#c5cfae', -TERRACE.x, TERRACE.z0, TERRACE.x, TERRACE.z1); rect('#d8d2c4', -1.5, -100, 1.5, -57);
  c.fillStyle = '#8fc0d6'; c.beginPath(); c.ellipse(layout.pond.x, layout.pond.z, layout.pond.rx, layout.pond.rz, 0, 0, 7); c.fill();
  for (const p of layout.placed) {
    const m = metaData[p.asset];
    if (/tree|bamboo|hydrangea/.test(p.asset)) { c.fillStyle = /sakura/.test(p.asset) ? '#f0b7c8' : '#7fa86c'; c.beginPath(); c.arc(p.x, p.z, /hydra/.test(p.asset) ? .9 : 2.6, 0, 7); c.fill(); continue; }
    if (!/office|commercial|apartment|convenience|townhouse|police|ramen|parking|bath|school|fire/.test(p.asset)) continue;
    c.save(); c.translate(p.x, p.z); c.rotate(-p.rot);
    c.fillStyle = { convenience_store: '#6fae8e', ramen_shop: '#d98a5b', police_box: '#4f78b8', townhouse_shop: '#c9a37a', public_bath: '#5f86b5', elementary_school: '#b5654f', fire_station: '#d6402b' }[p.asset] || '#aeb4c0';
    const [x0, z0, x1, z1] = /fire/.test(p.asset) ? [-8, -10, 8, 0] : /bath|school/.test(p.asset) ? m.boxes[0] : [m.min[0], m.min[2], m.max[0], m.max[2]]; // 前庭や煙突は除く
    c.fillRect(x0, z0, x1 - x0, z1 - z0); c.restore();
  }
  rect('#b5543f', -2.7, -105.2, 2.7, -100.6);
  $('spots').replaceChildren(...SPOTS.map((s) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = s.name;
    b.onclick = () => { teleport(s); toggleMap(false); };
    return b;
  }));
}
function drawMap(cv, span) {
  const c = cv.getContext('2d'), W = cv.width, H = cv.height, k = W / span;
  c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#a9c39a'; c.fillRect(0, 0, W, H);
  const full = span >= MAP.w, cx = full ? MAP.x0 + MAP.w / 2 : player.x, cz = full ? MAP.z0 + MAP.h / 2 : player.z;
  c.translate(W / 2, H / 2); c.scale(k, k); c.translate(-cx, -cz);
  c.drawImage(mapBase, MAP.x0, MAP.z0, MAP.w, MAP.h);
  if (full) {
    c.textAlign = 'center'; c.font = '700 8px "Hiragino Sans","Noto Sans JP",sans-serif'; c.lineWidth = 2.2; c.lineJoin = 'round';
    for (const s of AREAS.filter((k) => !/通り|交差点/.test(k.name))) { const x = (s.x0 + s.x1) / 2, z = s.name === '山の神社' ? -93 : (s.z0 + s.z1) / 2; c.strokeStyle = '#fff'; c.strokeText(s.name, x, z + 2); c.fillStyle = '#26313d'; c.fillText(s.name, x, z + 2); }
  }
  c.translate(player.x, player.z); c.rotate(-input.yaw); c.scale(1 / k, 1 / k);
  const r = W / (full ? 60 : 20);
  c.fillStyle = '#d6402b'; c.strokeStyle = '#fff'; c.lineWidth = r * .3;
  c.beginPath(); c.moveTo(0, -r); c.lineTo(r * .72, r * .8); c.lineTo(0, r * .4); c.lineTo(-r * .72, r * .8); c.closePath(); c.stroke(); c.fill();
}
function toggleMap(on = $('map').hidden) {
  $('map').hidden = !on;
  input.enabled = started && !on;
  if (on) drawMap($('bigmap'), MAP.w);
}
function teleport(s) {
  hero?.reset(); arsenal?.clear(); debris.reset(); dive = ready = null; aiming = 0;
  halt();
  Object.assign(player, { x: s.x, z: s.z, y: deckAt(s.x, s.z) ?? groundY(s.x, s.z), vy: 0, rot: s.yaw + Math.PI, air: false });
  input.yaw = s.yaw; input.pitch = -.12; camPos = null;
}

// --- 移動と当たり判定 ---
const RAD = .34;
function pushOut(x, z) {
  for (let k = 0; k < 2; k++) for (const b of layout.near(x, z)) {
    if (player.y > b.deck - .3 || player.y + 1.8 < b.low) continue; // 上を飛びこえている、または下をくぐっている
    if (x < b.x0 - RAD || x > b.x1 + RAD || z < b.z0 - RAD || z > b.z1 + RAD) continue;
    const nx = Math.max(b.x0, Math.min(x, b.x1)), nz = Math.max(b.z0, Math.min(z, b.z1));
    let dx = x - nx, dz = z - nz, d = Math.hypot(dx, dz);
    if (d >= RAD) continue;
    if (d > 1e-5) { x = nx + dx / d * RAD; z = nz + dz / d * RAD; continue; }
    const o = [[x - b.x0, -1, 0], [b.x1 - x, 1, 0], [z - b.z0, 0, -1], [b.z1 - z, 0, 1]].sort((a, c) => a[0] - c[0])[0];
    if (o[1]) x = o[1] < 0 ? b.x0 - RAD : b.x1 + RAD; else z = o[2] < 0 ? b.z0 - RAD : b.z1 + RAD;
  }
  return [x, z];
}
function pushFromCars(x, z) {
  if (player.y > 2.1) return [x, z];
  for (const c of cars.moving) {
    if (c.dx === undefined) continue;
    const dx = x - c.x, dz = z - c.z, f = dx * c.dx + dz * c.dz, s = dx * -c.dz + dz * c.dx, hf = cars.half(c) + RAD, hs = .98 + RAD;
    if (Math.abs(f) >= hf || Math.abs(s) >= hs) continue;
    const k = Math.sign(s || 1) * hs - s;
    x += -c.dz * k; z += c.dx * k;
  }
  return [x, z];
}
// 弾が当たる場所か。地面・山・建物・木・車を見る
function solidAt(x, y, z) {
  if (y < (Math.abs(x) > 92 && !inRiver(x, z) || z > 230 || z < -86 && Math.abs(x) > 14 || z < -112 ? hillAt(x, z) : groundY(x, z)) + .02) return true;
  if (layout.rooms.some((r) => y > r.y && y < r.y + 4.3 && x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1)) return true;
  const roof = heights.roofAt(x, z);
  if (y < roof && y > roof - .6) return true;
  for (const b of layout.near(x, z)) if (x > b.x0 && x < b.x1 && z > b.z0 && z < b.z1 && !(y < b.low) && y < (b.tall ? Math.max(b.deck, roof) : b.deck)) return true;
  if (y < 1.6) for (const c of cars.moving) {
    if (c.dx === undefined) continue;
    const dx = x - c.x, dz = z - c.z;
    if (Math.abs(dx * c.dx + dz * c.dz) < cars.half(c) && Math.abs(dz * c.dx - dx * c.dz) < .85) return true;
  }
  return false;
}
// 照準（画面の中央より少し上）の先にある場所
const aimAt = new THREE.Vector3(), muzzle = new THREE.Vector3(), shotV = new THREE.Vector3(), ray = new THREE.Vector3();
function findAim() {
  camera.updateMatrixWorld();
  ray.set(0, touchDevice && camera.aspect < 1 ? .44 : .2, .5).unproject(camera).sub(camera.position).normalize();
  for (let d = (camPos || 0) + 2.5; d < 150; d += .5) { aimAt.copy(camera.position).addScaledVector(ray, d); if (solidAt(aimAt.x, aimAt.y, aimAt.z) || debris.touch(aimAt.x, aimAt.y, aimAt.z)) break; }
  return aimAt;
}
const SHOT = { 6: 'orb', 7: 'wave', 8: 'bolt' };
let ready = null; // 腕が上がるのを待っている攻撃
function shoot(id) {
  if (!hero.flying || dive || ready || !arsenal.ready(SHOT[id])) return;
  ready = { id, side: id === 8 ? hand : id === 7 ? 2 : 0, t: 0 };
  if (id === 8) hand = 1 - hand;
}
function release(dt) {
  if (!ready) return;
  if (!hero.flying || dive) { ready = null; return; }
  const { id, side } = ready;
  hero.raise(findAim(), side); aiming = .4; ready.t += dt;
  if (hero.raised(side) < .72 && ready.t < .14) return;
  ready = null;
  hero.shoot(aimAt, side, muzzle);
  arsenal.fire(SHOT[id], muzzle, aimAt, shotV.set(player.vx, player.climb, player.vz), hero.sound);
}
const canStand = (x, z) => inBounds(x, z) && groundY(x, z) - player.y < .45 && !heights.blocked(x, z, player.y);
const floorHere = (y = player.y) => heights.floorAt(player.x, player.z, y);
function step(x, z) {
  [x, z] = pushOut(...pushFromCars(x, z));
  if (canStand(x, z)) { player.x = x; player.z = z; return; }
  if (canStand(x, player.z)) player.x = x; else if (canStand(player.x, z)) player.z = z;
}
function halt() { player.speed = player.real = player.vx = player.vz = player.turn = player.thrust = player.climb = player.spin = 0; turbo?.stop(); }
const turning = { x: 0, v: 0 };
function move(dt) {
  input.poll(dt);
  const s = Math.sin(input.yaw), c = Math.cos(input.yaw), len = Math.hypot(input.mx, input.mz);
  if (hero?.busy && !dive) {
    // 走りながら技を出したら、勢いを残してすべりながら止まる
    const e = Math.exp(-8 * dt), vx = player.vx * e, vz = player.vz * e, v = Math.hypot(vx, vz);
    halt();
    if (v > .05) { player.vx = vx; player.vz = vz; player.speed = player.real = v; }
    input.jump = false;
    const n = Math.max(1, Math.ceil(v * dt / .2));
    for (let i = 0; i < n; i++) step(player.x + player.vx * dt / n, player.z + player.vz * dt / n);
    player.y = floorHere();
    return;
  }
  const pace = input.stickLength > .05 ? THREE.MathUtils.smoothstep(input.stickLength, .72, .99) : Number(input.run);
  const flying = !!hero?.flying, boost = flying && input.boost && !dive;
  const speed = len * (hero ? (flying ? FLY : 1.9 + pace * 6.3) : input.run ? 7.6 : 3.3);
  // 速さと向きをまとめてなめらかに変える。止まるときも曲がるときも、1コマで切り替わらない
  const px = player.x, pz = player.z, was = player.speed, facing = player.rot;
  let dx = len > .05 ? (-s * input.mz + c * input.mx) / len : 0, dz = len > .05 ? (-c * input.mz - s * input.mx) / len : 0;
  let goal = speed, steer = len > .05;
  if (dive) { dx = Math.sin(player.rot); dz = Math.cos(player.rot); goal = 3; steer = false; player.dx = dx; player.dz = dz; } // 急降下は、向いているほうへ突っこむ
  else if (flying) {
    // ターボは、方向キーを押していなくても見ている向きへ進む。離すと、すべるように元の速さへもどる
    if (boost && !steer) { dx = -s; dz = -c; steer = true; }
    goal = turbo.drive(dt, boost, speed, player.speed);
    if (steer) { player.dx = dx; player.dz = dz; } else { dx = player.dx; dz = player.dz; }
  } else { player.dx = Math.sin(player.rot); player.dz = Math.cos(player.rot); }
  const grip = hero ? (len > .05 ? 8 : 10) : 13;
  player.vx = THREE.MathUtils.damp(player.vx, dx * goal, grip, dt);
  player.vz = THREE.MathUtils.damp(player.vz, dz * goal, grip, dt);
  player.speed = Math.hypot(player.vx, player.vz);
  if (len <= .05 && player.speed < .06) player.vx = player.vz = player.speed = 0;
  const n = Math.max(1, Math.ceil(player.speed * dt / .2));
  for (let i = 0; i < n; i++) step(player.x + player.vx * dt / n, player.z + player.vz * dt / n);
  aiming = Math.max(0, aiming - dt);
  const aimed = flying && aiming > 0 && !dive;
  if (steer || aimed) {
    const want = aimed ? Math.atan2(aimAt.x - player.x, aimAt.z - player.z) : Math.atan2(dx, dz), diff = Math.atan2(Math.sin(want - player.rot), Math.cos(want - player.rot));
    turning.x = -diff; turning.v = player.spin; spring(turning, 0, aimed ? 17 : flying ? 12 : 20, dt);
    player.rot += diff + turning.x; player.spin = turning.v;
  } else { player.spin *= Math.exp(-14 * dt); player.rot += player.spin * dt; }
  const span = Math.max(dt, 1e-3);
  player.real = Math.hypot(player.x - px, player.z - pz) / span;
  if (player.real < player.speed * .97) { player.vx = (player.x - px) / span; player.vz = (player.z - pz) / span; if (flying) turbo.slow(player.real); } // 壁に当たったら、壁ぞいの速さに
  player.turn = (player.rot - facing) / span;
  player.thrust = (Math.min(player.speed, player.real) - was) / span;
  if (flying) {
    input.jump = false; player.air = false; player.vy = 0;
    player.climb = THREE.MathUtils.damp(player.climb, input.up * (boost ? 15 : 7.5), 6, dt);
    const before = player.y, g = floorHere();
    if (dive) {
      // 一瞬だけ浮いて力をため、地面か屋根まで一気に落ちる
      dive.t += dt;
      player.climb = dive.t < .2 ? 5 : THREE.MathUtils.damp(dive.v, -46, 7, dt); dive.v = player.climb;
      player.y = Math.min(SKY, heights.ceiling(player.x, player.z, before), before + player.climb * dt);
      const left = (player.y - g) / -player.climb; if (player.climb < -5 && left < .15) hero.brace(Math.max(0, left));
      if (dive.t > .2 && player.y <= g) { player.y = g; dive = null; arsenal.slam(turboAt.set(player.x, g + .05, player.z), hero.sound); halt(); hero.slam(); }
      return;
    }
    // 低く飛んでいる間は、これまでどおり地面の段差にそって進む
    if (before - g < .5 && player.climb <= .02) player.y = THREE.MathUtils.damp(before, g, 16, dt);
    else player.y = Math.min(SKY, heights.ceiling(player.x, player.z, before), Math.max(g, before + player.climb * dt));
    if (player.y <= g + .001 && player.climb < 0 || player.y >= SKY) player.climb = 0;
    return;
  }
  if (player.climb) { player.vy = player.climb; player.climb = 0; }
  if (input.jump && !player.air) { player.vy = 4.6; player.air = true; }
  input.jump = false;
  const before = player.y;
  let g = floorHere();
  if (player.air) {
    player.vy = Math.max(-24, player.vy - 12.5 * dt); player.y += player.vy * dt;
    g = floorHere(Math.max(before, player.y));
    if (player.y <= g) { player.y = g; player.air = false; player.vy = 0; }
  } else if (player.y - g > .5) player.air = true;
  else player.y = THREE.MathUtils.damp(player.y, g, 16, dt);
}

// Keep the dash inside the same walls and street boundaries as walking.
function moveDash(distance) {
  const count = Math.ceil(distance / .09);
  for (let i = 0; i < count; i++) {
    step(player.x + Math.sin(player.rot) * distance / count, player.z + Math.cos(player.rot) * distance / count);
  }
  player.y = floorHere();
}

// --- カメラ ---
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const turboAt = new THREE.Vector3(), turboV = new THREE.Vector3();
let camPos = null, floorWas = 0, shaken = 0, rush = 0;
const camY = { x: 0, v: 0 }, camLift = { x: 0, v: 0 }, camBack = { x: 0, v: 0 }, camRoll = { x: 0, v: 0 };
const look = new THREE.Vector3(), want = new THREE.Vector3();
const sunX = new THREE.Vector3(), sunY = new THREE.Vector3(), sunZ = new THREE.Vector3();
function blockedAt(x, y, z) {
  if (y < groundY(x, z) + .25) return true;
  if (layout.rooms.some((r) => y > r.y && y < r.y + 4.3 && x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1)) return true;
  // 飛んでいるときは、壁より外へ張り出した軒にも入らない
  if (hero?.flying) for (const ox of [-.25, .25]) for (const oz of [-.25, .25]) { const r = heights.roofAt(x + ox, z + oz); if (y > r - 1.3 && y < r + .3) return true; }
  return layout.near(x, z).some((b) => b.tall && y < Math.max(b.deck, heights.roofAt(x, z)) + .25 && x > b.x0 - .3 && x < b.x1 + .3 && z > b.z0 - .3 && z < b.z1 + .3);
}
function moveCamera(dt) {
  // 全力で走ると、少しだけ視野が広がる
  rush = THREE.MathUtils.damp(rush, hero && !hero.busy && !reduceMotion.matches ? THREE.MathUtils.smoothstep(player.speed, 4, 8.2) : 0, 4, dt);
  // ターボでは、視野がぐっと広がり、カメラが置いていかれる。ギアが上がるたびに、もう一押し
  const boost = hero && !reduceMotion.matches ? turbo.power : 0, kick = boost ? turbo.kick : 0;
  const fov = (camera.aspect < 1 ? 72 : 60) + rush * 6 + boost * 20 + kick * 7;
  if (Math.abs(camera.fov - fov) > .01) { camera.fov = fov; camera.updateProjectionMatrix(); }
  const cp = Math.cos(input.pitch), f = new THREE.Vector3(-Math.sin(input.yaw) * cp, Math.sin(input.pitch), -Math.cos(input.yaw) * cp);
  // 高さは、体の上下の速さに合わせて動かし、急に止まったときだけ少し遅れてついていく
  if (camPos === null) { camY.x = player.y; camY.v = camLift.v = camBack.v = 0; camLift.x = hero?.lift || 0; }
  else {
    const v = (player.y - floorWas) / Math.max(dt, 1e-3), fast = player.air || hero?.flying;
    camY.v = THREE.MathUtils.clamp(camY.v, -Math.max(18, Math.abs(v)), Math.max(18, Math.abs(v)));
    if (dt) spring(camY, player.y, fast || hero?.busy ? 17 : 22, dt, fast ? v : 0);
    spring(camLift, hero?.lift || 0, 11, dt);
  }
  floorWas = player.y;
  const lift = camLift.x;
  look.set(player.x, camY.x + 1.55 + lift * (first ? 1 : .72), player.z);
  if (first) { camera.position.copy(look); camera.lookAt(look.add(f)); return; }
  let d = .4;
  const portrait = hero && touchDevice && camera.aspect < 1;
  const distance = input.zoom + lift * .56 + (portrait ? .56 : 0) + boost * .5 + kick * .7;
  const hit = (k) => { want.copy(look).addScaledVector(f, -k - .15); if (hero?.flying) want.y += .12 * k; return blockedAt(want.x, want.y, want.z); };
  while (d < distance && !hit(d)) d += .15;
  if (d >= distance) d = distance;
  else if (d > .4) { let a = d - .15; for (let i = 0; i < 5; i++) { const m = (a + d) / 2; if (hit(m)) d = m; else a = m; } d = a; } // 15cm刻みで跳ばないように
  if (camPos === null) { camBack.x = d; camBack.v = 0; } else spring(camBack, d, d < camPos ? 26 : 7, dt);
  camPos = camBack.x = Math.max(.25, camBack.x);
  camera.position.copy(look).addScaledVector(f, -camPos);
  camera.position.y += .12 * camPos;
  look.addScaledVector(f, 6);
  camera.lookAt(look);
  if (portrait) camera.rotateX(-.177);
  if (hero && !reduceMotion.matches) {
    camera.rotateX(hero.shake * .24);
    const k = (shaken = THREE.MathUtils.damp(shaken, arsenal.shake, 22, dt)) ** 2 * .045; if (k) { camera.rotateX(k * Math.sin(clock * 83)); camera.rotateY(k * Math.sin(clock * 61 + 1)); }
  }
  if (boost) {
    const k = boost * .0028 + kick * .005;
    camera.rotateX(k * Math.sin(clock * 67)); camera.rotateY(k * Math.sin(clock * 49 + 1));
  }
  spring(camRoll, THREE.MathUtils.clamp(player.turn * boost * .045, -.16, .16), 9, dt); camera.rotateZ(camRoll.x);
}

// コーンと段ボールに、体・車・地上の技の勢いを伝える
function scatter(dt) {
  const { x, y, z } = player;
  debris.bump(x, y, z, RAD, player.vx, player.vz);
  if (hero) {
    const t = hero.landed, s = Math.sin(player.rot), c = Math.cos(player.rot);
    if (hero.mode === 6 && t > -1.25 && t < 0) debris.float(x, z, 7);
    if (hero.mode === 8 && t > -.25 && t < .2) debris.bump(x + s * .3, y, z + c * .3, .75, s * 11, c * 11);
    if (hero.mode >= 6 && t >= 0 && struck < 0) { if (hero.mode === 6) debris.blow(x, y, z, 7, 5); if (hero.mode === 7) debris.blow(x + s * 1.2, y + .6, z + c * 1.2, 7.5, 14); if (hero.mode === 9) debris.blow(x, y, z, 6.5, 9); }
    struck = t;
  }
  for (const k of cars.moving) if (k.dx !== undefined) for (const o of [-1.3, 0, 1.3]) debris.bump(k.x + k.dx * o, 0, k.z + k.dz * o, .95, k.dx * k.v, k.dz * k.v, 1.4);
  for (const p of crowd.people) if (p.loop && Math.abs(p.x - x) < 45 && Math.abs(p.z - z) < 45) debris.bump(p.x, p.y, p.z, .22, Math.sin(p.rot) * p.speed * p.amount, Math.cos(p.rot) * p.speed * p.amount);
  debris.update(dt, player);
}

let last = 0, hud = 0;
document.addEventListener('visibilitychange', () => { last = 0; });
function frame(now) {
  // 画面に出る間隔と同じだけ進める。ずらすと、コマが飛んだときに速さが波打つ
  const dt = last ? Math.min(.1, Math.max(0, (now - last) / 1000)) : 0;
  last = now; clock += dt;
  update(dt);
  renderer.render(scene, camera);
  watchSpeed(now);
}
// 遅い端末では、画質を少しずつ下げ、それでも遅ければ影を消す
let slow = 0, seen = 0, prev = 0;
function watchSpeed(now) {
  const ms = now - prev; prev = now;
  if (!started || document.hidden || ms > 250 || lite) return;
  seen++; if (ms > 27) slow++;
  if (seen < 36) return;
  if (slow > 19) { if (quality > .72) { quality = Math.max(.72, quality - .14); resize(); } else setLite(); }
  seen = slow = 0;
}
function update(dt) {
  signals.update(clock);
  move(dt);
  if (hero) {
    hero.advance(dt, Math.min(player.speed, player.real || 0), player.air, moveDash, player.turn, player.thrust, { climb: player.climb, turbo: turbo.power, time: clock, dive: !!dive });
    updatePowers();
  }
  avatar.position.set(player.x, player.y, player.z);
  avatar.rotation.y = player.rot;
  const visible = !first && (camPos === null || camPos > .8);
  if (hero) {
    hero.body.visible = visible;
    hero.renderEffects();
  } else {
    avatar.visible = visible;
    avatar.animate(dt, Math.min(player.speed, player.real + .5), player.air && player.y - groundY(player.x, player.z) > .08);
  }
  if (started) moveCamera(dt);
  else {
    const a = clock * .05 + .6;
    camera.position.set(Math.sin(a) * 62, 34, Math.cos(a) * 62 - 6);
    camera.lookAt(0, 4, -8);
  }
  if (started && hero) turbo.update(dt, { flying: hero.flying, position: turboAt.set(player.x, player.y + 1.6, player.z), velocity: turboV.set(player.vx, player.climb, player.vz), camera, seen: visible, calm: reduceMotion.matches, audio: hero.sound });
  if (started && hero) {
    if (input.fire) shoot(8);
    release(dt);
    arsenal.update(dt, camera, hero.sound);
  }
  if (started) scatter(dt);
  breeze.value = clock;
  river.advance(dt);
  visibility.update(camera, player, lite ? 0 : touchDevice ? 13 : 23);
  crowd.update(dt, player, camera.position, visibility.visible);
  cars.update(dt, player.y < 2.4 ? [player] : [], visibility.visible);
  // 影と街灯は、今いる場所のまわりだけ
  const m = MOODS[mood], cx = started ? player.x : 0, cz = started ? player.z : 0;
  // 影の画素の目に合わせて動かす。ずれると、走るたびに影のふちがちらつく
  const texel = 2 * R / sun.shadow.mapSize.x;
  sunZ.set(...m.sunPos).normalize(); sunX.set(0, 1, 0).cross(sunZ).normalize(); sunY.copy(sunZ).cross(sunX);
  want.set(cx, 0, cz);
  const along = [Math.round(want.dot(sunX) / texel) * texel, Math.round(want.dot(sunY) / texel) * texel, want.dot(sunZ)];
  sun.target.position.set(0, 0, 0).addScaledVector(sunX, along[0]).addScaledVector(sunY, along[1]).addScaledVector(sunZ, along[2]);
  sun.position.copy(sun.target.position).addScaledVector(sunZ, 110);
  if (m.lamp) {
    const near = layout.lamps.map((l) => [l, (l[0] - cx) ** 2 + (l[2] - cz) ** 2]).sort((a, b) => a[1] - b[1]);
    lampLights.forEach((L, i) => { L.position.set(...near[i][0]); L.intensity = 60 * m.lamp * THREE.MathUtils.clamp(1.6 - near[i][1] / 1100, 0, 1); });
  }
  showGrass(camera.position, lite ? 16 : touchDevice ? 27 : 42);
  sky.dome.position.set(camera.position.x, 0, camera.position.z);
  sky.clouds.rotation.y = clock * .002;

  for (const t of treasures) {
    if (t.found) continue;
    t.holder.rotation.y = clock * 1.1; t.holder.position.y = 1.15 + Math.sin(clock * 2) * .07;
    t.ring.scale.setScalar(1 + .12 * Math.sin(clock * 3));
    t.item.userData.update?.(clock);
    if (started && Math.hypot(t.x - player.x, t.z - player.z) < 1.3 && Math.abs(t.y - player.y) < 1.5) {
      t.found = true; scene.remove(t.g); drawQuest();
      toast(treasures.every((k) => k.found) ? `「${t.name}」を見つけた！　4つ全部そろいました` : `「${t.name}」を見つけた！`, 4200);
    }
  }
  hud += dt;
  if (started && hero?.flying) {
    const kmh = Math.round(Math.hypot(player.speed, player.climb) * 3.6);
    $('kmh').textContent = kmh; $('high').textContent = Math.round(player.y);
    $('meter').style.setProperty('--k', Math.min(1, kmh / (TOP * 3.6))); $('meter').classList.toggle('hot', turbo.gear > 0);
  }
  if (started && hud > .12) {
    hud = 0;
    drawMap($('mini'), 74);
    const a = AREAS.find((k) => player.x >= k.x0 && player.x <= k.x1 && player.z >= k.z0 && player.z <= k.z1);
    if (a && a.name !== area) { area = a.name; $('area').textContent = area; }
  }
}

// --- 画面のボタン ---
$('start').onclick = () => {
  started = true; input.enabled = true;
  $('powers').hidden = !hero;
  guideFor(false);
  if (hero) updatePowers();
  teleport(SPOTS[0]);
  document.body.classList.add('playing');
  $('intro').hidden = true; $('hud').hidden = false;
  document.activeElement?.blur();
  toast(hero ? 'GRAVIS　地上でも空でも技を使えます' : '道を歩いて、4つのさがしものを見つけよう', 3000);
};
document.querySelectorAll('[data-avatar]').forEach(b => { b.onclick = () => pickAvatar(b.dataset.avatar); });
if (new URLSearchParams(location.search).get('avatar') === 'gravis') pickAvatar('gravis');

// 操作ガイドに出す行を、歩いているときと飛んでいるときで入れかえる
function guideFor(up) {
  document.querySelectorAll('#guidelist > [class]').forEach((k) => {
    const c = k.classList;
    k.hidden = c.contains('hero-key') && !hero || c.contains('air-key') && !up || c.contains('ground-key') && up;
  });
}
const powerButtons = [...document.querySelectorAll('[data-power]')];
for (const b of powerButtons) b.dataset.ground = b.lastChild.textContent;
{ // 光弾のボタンは、押している間つづけて撃つ
  const b = powerButtons.find((k) => k.dataset.power === '8'), set = (v) => () => { input.hold.fire = v && !!hero?.flying; };
  b.addEventListener('pointerdown', (e) => { set(true)(); if (input.hold.fire) { e.preventDefault(); b.setPointerCapture(e.pointerId); } });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(t, set(false));
  b.oncontextmenu = (e) => e.preventDefault();
}
const flightButtons = [['up', 'up'], ['down', 'down'], ['turbo', 'boost']].map(([id, k]) => [$(id), k]);
for (const [b, k] of flightButtons) {
  const set = (v) => (e) => { e.preventDefault(); input.hold[k] = v; b.classList.toggle('on', v); };
  b.onpointerdown = (e) => { set(true)(e); b.setPointerCapture(e.pointerId); };
  b.onpointerup = b.onpointercancel = b.onlostpointercapture = set(false);
  b.oncontextmenu = (e) => e.preventDefault();
}
let lastPowerState = '';
function updatePowers() {
  const state = [hero.mode, hero.flying, hero.sound, player.air, !!dive, input.fire, arsenal.ready('orb'), arsenal.ready('wave')].join('/'), up = hero.flying;
  if (state === lastPowerState) return;
  lastPowerState = state;
  for (const b of powerButtons) {
    b.classList.toggle('on', Number(b.dataset.power) === hero.mode || up && (b.dataset.power === '8' && input.fire || b.dataset.power === '9' && !!dive));
    b.disabled = hero.busy || player.air || !!dive || up && b.dataset.power < 8 && !arsenal.ready(SHOT[b.dataset.power]);
    b.lastChild.textContent = up ? b.dataset.air : b.dataset.ground;
  }
  // 飛んでいる間は、技が空中用にかわり、飛行のボタンもならぶ
  $('powers').classList.toggle('air', up); $('aim').hidden = !up; if (!up) input.hold.fire = false;
  flightButtons.forEach(([b, k]) => { b.hidden = !up; if (!up) { input.hold[k] = false; b.classList.remove('on'); } });
  guideFor(up); $('meter').hidden = !up; $('fly').lastChild.textContent = up ? touchDevice ? '降りる' : '飛行をやめる' : '空を飛ぶ';
  $('fly').disabled = hero.busy || !!dive;
  $('fly').setAttribute('aria-pressed', hero.flying);
  $('sound').setAttribute('aria-pressed', hero.sound);
  $('sound').textContent = hero.sound ? '音 ON' : '音 OFF';
  $('jump').hidden = up; $('jump').disabled = hero.busy;
}
function activate(id) {
  if (!hero || !input.enabled || hero.busy || player.air && id !== 'fly') return;
  if (dive) return;
  if (id === 'fly') { hero.fly(); if (hero.flying) toast(touchDevice ? '飛びながら、照準の先へ攻撃を撃てます' : 'Space で上昇、C で下降、Shift でターボ。7・8・9・0 で攻撃', 3000); }
  else if (!hero.flying) {
    if (first) player.rot = input.yaw + Math.PI;
    hero.cast(id);
  } else if (id === 9) dive = { t: 0, v: 5 };
  else shoot(id);
  updatePowers();
}
powerButtons.forEach(b => { b.onclick = (e) => { if (hero?.flying && b.dataset.power === '8' && e.detail) return; activate(Number(b.dataset.power)); }; });
$('fly').onclick = () => activate('fly');
$('sound').onclick = () => { hero.audio(); updatePowers(); };
document.querySelectorAll('[data-mood]').forEach((b) => { b.onclick = () => { if (sky) setMood(b.dataset.mood); b.blur(); }; });
const setView = () => { first = !first; camPos = null; $('viewbtn').textContent = first ? 'うしろから見る' : '自分の目で見る'; $('viewbtn').blur(); };
const setLite = () => {
  lite = !lite; sun.castShadow = !lite; resize();
  $('litebtn').setAttribute('aria-pressed', lite); $('litebtn').blur();
};
$('viewbtn').onclick = setView;
$('litebtn').onclick = setLite;
$('mini').onclick = () => toggleMap(true);
$('mapclose').onclick = () => toggleMap(false);
$('jump').onpointerdown = (e) => { e.preventDefault(); input.jump = true; };
// 操作ガイド（パソコンだけ）。Hキーか見出しで、出したりかくしたりできる
const setGuide = (open) => {
  $('guidelist').hidden = !open; $('guide').classList.toggle('closed', !open);
  $('guidebtn').setAttribute('aria-expanded', open); $('guidehint').textContent = open ? 'でかくす' : 'でひらく'; $('guidebtn').blur();
};
$('guidebtn').onclick = () => setGuide($('guidelist').hidden);
const guideKeys = [...document.querySelectorAll('#guide [data-key]')].map((el) => [el, el.dataset.key.split(' ')]);
const light = (code, on) => { for (const [el, codes] of guideKeys) if (codes.includes(code)) el.classList.toggle('on', on); };
addEventListener('keydown', (e) => { if (!e.metaKey && !e.ctrlKey) light(e.code, true); });
addEventListener('keyup', (e) => light(e.code, false));
addEventListener('blur', () => guideKeys.forEach(([el]) => el.classList.remove('on')));

addEventListener('keydown', (e) => {
  if (!started || e.repeat || e.metaKey || e.ctrlKey) return;
  if (hero && input.enabled) {
    const id = { Digit7: 6, Digit8: 7, Digit9: 8, Digit0: 9, KeyF: 'fly' }[e.code];
    if (id !== undefined) activate(id);
  }
  if (e.code === 'KeyV') setView();
  if (e.code === 'KeyM') toggleMap();
  if (e.code === 'KeyH') setGuide($('guidelist').hidden);
  if (e.code === 'Escape' && !$('map').hidden) toggleMap(false);
});

// 動作確認用
window.__town = { get hero() { return hero; }, get turbo() { return turbo; }, get heights() { return heights; }, get arsenal() { return arsenal; }, get debris() { return debris; }, get river() { return river; }, get visibility() { return visibility; }, get dive() { return dive; }, activate, solidAt, findAim, fly: () => activate('fly'), player, input, camera, renderer, scene, get layout() { return layout; }, get cars() { return cars; }, get crowd() { return crowd; }, get treasures() { return treasures; }, signals: () => signals.state, teleport, setMood, step, update(dt) { clock += dt; update(dt); }, render: () => renderer.render(scene, camera) };

load().catch((e) => { console.error(e); $('status').textContent = '読み込みに失敗しました。ページを再読み込みしてください。'; $('loading').hidden = false; });
