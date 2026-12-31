import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const ASSETS = {
  pack: {
    name: '全5種セット（rocks_pack_5.glb）',
    file: 'rocks_pack_5.glb',
    desc: '花崗岩・川石・断層岩壁・玄武岩柱状節理・砕石の一括配置セット',
    camPos: [0.5, 4.6, 12.2],
    target: [0, 1.1, 0],
  },
  granite: {
    name: '花崗岩の巨石（rock_granite_boulder.glb）',
    file: 'rock_granite_boulder.glb',
    desc: '石英・黒雲母の斑点と鋭い劈開面・地衣類を含む風化花崗岩',
    camPos: [3.2, 2.2, 3.8],
    target: [0, 0.75, 0],
  },
  river: {
    name: '苔むした川石群（rock_mossy_river.glb）',
    file: 'rock_mossy_river.glb',
    desc: '水流で丸みを帯びた濡れ艶のある川石＋上面の深緑ベルベット苔',
    camPos: [2.8, 2.0, 3.2],
    target: [0, 0.4, 0],
  },
  cliff: {
    name: '断層・地層の岩壁（rock_layered_cliff.glb）',
    file: 'rock_layered_cliff.glb',
    desc: '水平の堆積地層と鉄分筋、崩落した転石を含む崖・岩壁パーツ',
    camPos: [4.2, 2.8, 5.2],
    target: [0, 1.35, 0],
  },
  basalt: {
    name: '玄武岩の柱状節理（rock_basalt_columns.glb）',
    file: 'rock_basalt_columns.glb',
    desc: '六角柱が段差状に並ぶ火山岩クラスター（渓谷・海岸向け）',
    camPos: [3.6, 2.6, 4.4],
    target: [0, 1.15, 0],
  },
  scree: {
    name: 'ガレ場・砕石クラスター（rock_scree_cluster.glb）',
    file: 'rock_scree_cluster.glb',
    desc: '登山道・崖下・山麓の地面馴染ませ用 14石セット',
    camPos: [3.2, 2.4, 3.6],
    target: [0, 0.35, 0],
  },
};

const canvas = document.getElementById('viewer-canvas');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const specNameEl = document.getElementById('spec-name');
const specSizeEl = document.getElementById('spec-size');
const specDescEl = document.getElementById('spec-desc');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 200);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.minDistance = 1.4;
controls.maxDistance = 40;
controls.maxPolarAngle = Math.PI * 0.495;
controls.autoRotateSpeed = 0.7;

// Lights
const hemiLight = new THREE.HemisphereLight(0xd2e4f8, 0x2f3528, 0.78);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xffe1b5, 2.85);
sunLight.position.set(12, 10, 9);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 1;
sunLight.shadow.camera.far = 45;
const d = 10;
sunLight.shadow.camera.left = -d;
sunLight.shadow.camera.right = d;
sunLight.shadow.camera.top = d;
sunLight.shadow.camera.bottom = -d;
sunLight.shadow.bias = -0.0003;
sunLight.shadow.normalBias = 0.02;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0x90b5de, 0.55);
fillLight.position.set(-10, 6, -8);
scene.add(fillLight);

// Ground
const groundMesh = new THREE.Mesh(
  new THREE.CircleGeometry(40, 64),
  new THREE.MeshStandardMaterial({ color: 0x232820, roughness: 0.95, metalness: 0.0 })
);
groundMesh.rotation.x = -Math.PI / 2;
groundMesh.position.y = -0.005;
groundMesh.receiveShadow = true;
scene.add(groundMesh);

// Helpers
const helperGroup = new THREE.Group();
const grid = new THREE.GridHelper(20, 20, 0x5d6673, 0x2d333b);
grid.position.y = 0.002;
helperGroup.add(grid);
const axes = new THREE.AxesHelper(2.5);
axes.position.y = 0.01;
helperGroup.add(axes);
scene.add(helperGroup);

const PRESETS = {
  afternoon: {
    bg: 0x1a1e26,
    fog: 0x22252e,
    sunColor: 0xffd7a0,
    sunIntensity: 3.0,
    sunPos: [13, 8.5, 8],
    hemiSky: 0x9fbce0,
    hemiGround: 0x2f3428,
    hemiIntensity: 0.68,
    exposure: 1.06,
  },
  day: {
    bg: 0x6ea0cf,
    fog: 0x9abde0,
    sunColor: 0xffffff,
    sunIntensity: 2.75,
    sunPos: [9, 16, 10],
    hemiSky: 0xdceeff,
    hemiGround: 0x3b4434,
    hemiIntensity: 0.9,
    exposure: 0.98,
  },
  overcast: {
    bg: 0x2a3330,
    fog: 0x323d39,
    sunColor: 0xd7e6e2,
    sunIntensity: 1.65,
    sunPos: [-8, 12, 10],
    hemiSky: 0xb7d1c8,
    hemiGround: 0x273324,
    hemiIntensity: 1.15,
    exposure: 1.04,
  },
};

function applyPreset(name) {
  const p = PRESETS[name] || PRESETS.afternoon;
  scene.background = new THREE.Color(p.bg);
  scene.fog = new THREE.FogExp2(p.fog, 0.018);
  sunLight.color.setHex(p.sunColor);
  sunLight.intensity = p.sunIntensity;
  sunLight.position.set(...p.sunPos);
  hemiLight.color.setHex(p.hemiSky);
  hemiLight.groundColor.setHex(p.hemiGround);
  hemiLight.intensity = p.hemiIntensity;
  renderer.toneMappingExposure = p.exposure;
}

applyPreset('afternoon');

const loader = new GLTFLoader();
const cache = new Map();
let currentId = 'pack';
let currentRoot = null;
let wireframeOn = false;

function setWireframe(root, enabled) {
  if (!root) return;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m) m.wireframe = enabled;
    });
  });
}

function showAsset(id) {
  const meta = ASSETS[id];
  if (!meta) return;
  currentId = id;
  specNameEl.textContent = meta.name;
  specDescEl.textContent = meta.desc;

  if (currentRoot) {
    scene.remove(currentRoot);
    currentRoot = null;
  }

  const finishMount = (root) => {
    currentRoot = root;
    setWireframe(currentRoot, wireframeOn);
    scene.add(currentRoot);

    const box = new THREE.Box3().setFromObject(currentRoot);
    const size = new THREE.Vector3();
    box.getSize(size);
    specSizeEl.textContent = `W ${size.x.toFixed(2)}m × D ${size.z.toFixed(2)}m × H ${size.y.toFixed(2)}m`;

    camera.position.set(...meta.camPos);
    controls.target.set(...meta.target);
    controls.update();
    loadingOverlay.classList.add('hidden');
  };

  if (cache.has(id)) {
    finishMount(cache.get(id));
    return;
  }

  loadingOverlay.classList.remove('hidden');
  loadingText.textContent = `${meta.name} を読み込み中...`;

  loader.load(
    `./models/${meta.file}`,
    (gltf) => {
      const root = gltf.scene;
      root.traverse((obj) => {
        if (!obj.isMesh) return;
        obj.castShadow = true;
        obj.receiveShadow = true;
      });
      cache.set(id, root);
      if (currentId === id) finishMount(root);
    },
    undefined,
    (err) => {
      console.error(err);
      loadingText.textContent = 'モデルの読み込みに失敗しました。';
    }
  );
}

// UI events
document.querySelectorAll('#asset-buttons .asset-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#asset-buttons .asset-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    showAsset(btn.dataset.id);
  });
});

document.querySelectorAll('#light-presets .preset-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#light-presets .preset-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    applyPreset(btn.dataset.preset);
  });
});

document.getElementById('toggle-wireframe').addEventListener('change', (e) => {
  wireframeOn = e.target.checked;
  setWireframe(currentRoot, wireframeOn);
});

document.getElementById('toggle-helpers').addEventListener('change', (e) => {
  helperGroup.visible = e.target.checked;
});

document.getElementById('toggle-autorotate').addEventListener('change', (e) => {
  controls.autoRotate = e.target.checked;
});

document.getElementById('btn-download').addEventListener('click', () => {
  const meta = ASSETS[currentId];
  const a = document.createElement('a');
  a.href = `./models/${meta.file}`;
  a.download = meta.file;
  document.body.appendChild(a);
  a.click();
  a.remove();
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

showAsset('pack');

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();
