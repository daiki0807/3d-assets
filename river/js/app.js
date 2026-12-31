import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createWater } from './water.js';

// 表示するモデル。view は [カメラの位置, 見る場所]
const MODELS = {
  river_mountain_stream: { label: '渓流', note: '川底・川原・草の土手・石・水面・ススキ', view: [[7.6, 5.4, 13.5], [-.2, .2, .5]] },
  river_stones: { label: '川石 5種', note: '大きさのちがう5つの石。1つずつ使える', view: [[1.6, 2.6, 5.4], [-.1, .3, 0]] },
  river_susuki: { label: 'ススキ', note: 'しだれる葉と銀色の穂', view: [[1.6, 1.7, 3.2], [0, .85, 0]] },
  river_rice: { label: '稲', note: '1 m に4株の列。田んぼにならべて使う', view: [[.7, .75, 1.5], [0, .25, 0]] },
  river_bridge_road: { label: '道路の橋', note: '長さ 40 m。車道は高さ 0、川底は 3.5 m 下', view: [[27, 7, 27], [0, -1, 0]] },
  river_bridge_arch: { label: '太鼓橋', note: '長さ 39 m・幅 3 m の朱色の橋', view: [[20, 5, 20], [0, 0, 0]] },
};

const $ = (id) => document.getElementById(id);
const canvas = $('viewer-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, 1, .1, 1200);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = .06;
controls.minDistance = .8;
controls.maxDistance = 70;
controls.maxPolarAngle = Math.PI * .495;
controls.autoRotateSpeed = .45;

const hemi = new THREE.HemisphereLight();
const sun = new THREE.DirectionalLight();
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -.0003;
sun.shadow.normalBias = .025;
scene.add(hemi, sun);

const helpers = new THREE.Group();
helpers.add(new THREE.GridHelper(60, 60, 0x6d7f86, 0x8b9a9f), new THREE.AxesHelper(4));
helpers.visible = false;
scene.add(helpers);

// 空。水面に映りこむので、明るさの差をつけておく
const PRESETS = {
  day: { top: 0x2f6fc4, mid: 0x86b7e8, low: 0xe6eff5, sun: 0xfff3dd, power: 3.2, at: [9, 20, -8], hemi: [0xe8f0fa, 0x8f8a70, 1.1], env: .8, exposure: .92 },
  morning: { top: 0x7f9db8, mid: 0xb4c6d2, low: 0xf1ece0, sun: 0xffe3bd, power: 2.3, at: [-17, 9, -10], hemi: [0xdbe7ee, 0x7f8070, 1.2], env: .9, exposure: .95 },
  sunset: { top: 0x3c5792, mid: 0xc99a90, low: 0xffcf95, sun: 0xffaa5e, power: 3.2, at: [18, 8, -16], hemi: [0xc9bfd8, 0x7a6552, .9], env: .75, exposure: 1.02 },
};
const skyGeo = new THREE.SphereGeometry(600, 32, 24);
skyGeo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(skyGeo.attributes.position.count * 3), 3));
const sky = new THREE.Mesh(skyGeo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false }));
scene.add(sky);
const pmrem = new THREE.PMREMGenerator(renderer);
function applyPreset(name) {
  const p = PRESETS[name], col = skyGeo.attributes.color, pos = skyGeo.attributes.position, c = new THREE.Color(), [a, b, l] = [p.top, p.mid, p.low].map((h) => new THREE.Color(h));
  for (let i = 0; i < pos.count; i++) {
    const e = pos.getY(i) / 600;
    if (e < 0) c.copy(l).multiplyScalar(.62); else if (e < .28) c.lerpColors(l, b, e / .28); else c.lerpColors(b, a, Math.min(1, (e - .28) / .5));
    c.toArray(col.array, i * 3);
  }
  col.needsUpdate = true;
  sun.color.set(p.sun); sun.intensity = p.power; sun.position.set(...p.at).multiplyScalar(2);
  hemi.color.set(p.hemi[0]); hemi.groundColor.set(p.hemi[1]); hemi.intensity = p.hemi[2];
  renderer.toneMappingExposure = p.exposure;
  const env = new THREE.Scene();
  env.add(sky.clone());
  scene.environment?.dispose();
  scene.environment = pmrem.fromScene(env, 0, 1, 900).texture;
  scene.environmentIntensity = p.env;
}
applyPreset('day');

const water = createWater();
const loader = new GLTFLoader();
let shown = null, current = '', ticket = 0;

async function show(name) {
  const mine = ++ticket, url = `./models/${name}.glb`;
  current = name;
  document.querySelectorAll('[data-model]').forEach((b) => b.classList.toggle('active', b.dataset.model === name));
  $('loading-text').textContent = `${MODELS[name].label}を読み込んでいます…`;
  $('loading-overlay').classList.remove('hidden');
  try {
    const { scene: root } = await loader.loadAsync(url, (e) => { if (e.total) $('loading-text').textContent = `${MODELS[name].label}を読み込んでいます… ${Math.round(e.loaded / e.total * 100)}%`; });
    if (mine !== ticket) return;
    if (shown) { scene.remove(shown); shown.traverse((o) => { if (o.isMesh) o.geometry.dispose(); }); }
    let tris = 0;
    root.traverse((o) => {
      if (!o.isMesh) return;
      tris += (o.geometry.index?.count ?? o.geometry.attributes.position.count) / 3;
      const wet = /Water/.test(o.material.name);
      if (wet) o.material = water;
      for (const t of [o.material.map, o.material.normalMap]) if (t) t.anisotropy = 8;
      o.castShadow = !wet && !/Bed|Turf/.test(o.name); o.receiveShadow = true;
      o.material.wireframe = $('toggle-wireframe').checked;
    });
    shown = root;
    scene.add(root);
    const size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3()), r = Math.max(size.x, size.z) * .62 + 1;
    Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 1, far: 120 });
    sun.shadow.camera.updateProjectionMatrix();
    $('spec-name').textContent = MODELS[name].note;
    $('spec-size').textContent = `幅 ${size.x.toFixed(2)} × 奥行 ${size.z.toFixed(2)} × 高さ ${size.y.toFixed(2)} m`;
    $('spec-tris').textContent = Math.round(tris).toLocaleString();
    $('flow-section').hidden = name !== 'river_mountain_stream';
    const [at, look] = MODELS[name].view, far = camera.aspect < 1 ? 1.5 : 1;
    controls.target.set(...look);
    camera.position.set(...at).sub(controls.target).multiplyScalar(far).add(controls.target);
    $('loading-overlay').classList.add('hidden');
  } catch (err) {
    console.error(err);
    if (mine === ticket) $('loading-text').textContent = 'モデルを読み込めませんでした。ページを再読み込みしてください。';
  }
}

$('models').replaceChildren(...Object.entries(MODELS).map(([id, m]) => {
  const b = document.createElement('button');
  b.className = 'preset-btn'; b.dataset.model = id; b.textContent = m.label;
  b.onclick = () => show(id);
  return b;
}));

$('flow-speed').addEventListener('input', (e) => {
  const v = water.userData.speed = parseFloat(e.target.value);
  $('flow-speed-label').textContent = `${v === 0 ? '静止' : v < .7 ? 'せせらぎ' : v <= 1.4 ? '標準' : '急流'} (${v.toFixed(1)}x)`;
});
document.querySelectorAll('[data-preset]').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('[data-preset]').forEach((o) => o.classList.toggle('active', o === b));
  applyPreset(b.dataset.preset);
}));
$('toggle-wireframe').addEventListener('change', (e) => shown?.traverse((o) => { if (o.isMesh) o.material.wireframe = e.target.checked; }));
$('toggle-helpers').addEventListener('change', (e) => { helpers.visible = e.target.checked; });
$('toggle-autorotate').addEventListener('change', (e) => { controls.autoRotate = e.target.checked; });
$('btn-download').addEventListener('click', () => {
  const a = document.createElement('a');
  a.href = `./models/${current}.glb`; a.download = `${current}.glb`;
  document.body.appendChild(a); a.click(); a.remove();
});

function resize() {
  camera.aspect = innerWidth / innerHeight;
  // 左のパネルに隠れないように、絵を右へずらす
  const pad = innerWidth > 800 ? 300 : 0;
  camera.setViewOffset(innerWidth, innerHeight, -pad / 2, 0, innerWidth, innerHeight);
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', resize);
resize();
show('river_mountain_stream');

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  water.userData.advance(Math.min(clock.getDelta(), .05));
  controls.update();
  renderer.render(scene, camera);
});
window.__river = { camera, controls, show, scene, water };
