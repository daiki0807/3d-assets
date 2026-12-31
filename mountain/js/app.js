import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const MODEL_URL = './models/mountain_japanese_peak.glb';

const canvas = document.getElementById('viewer-canvas');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const specSizeEl = document.getElementById('spec-size');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.2, 600);
camera.position.set(38, 22, 52);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.target.set(0, 8.5, 0);
controls.minDistance = 12;
controls.maxDistance = 140;
controls.maxPolarAngle = Math.PI * 0.495;
controls.autoRotate = false;
controls.autoRotateSpeed = 0.55;

// Lights
const hemiLight = new THREE.HemisphereLight(0xbfd8f5, 0x2a3b26, 0.72);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xffe1b8, 2.8);
sunLight.position.set(42, 26, 28);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 5;
sunLight.shadow.camera.far = 160;
const d = 42;
sunLight.shadow.camera.left = -d;
sunLight.shadow.camera.right = d;
sunLight.shadow.camera.top = d;
sunLight.shadow.camera.bottom = -d;
sunLight.shadow.bias = -0.0004;
sunLight.shadow.normalBias = 0.03;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0x88b4e6, 0.55);
fillLight.position.set(-36, 18, -32);
scene.add(fillLight);

// Subtle horizon ground disc
const groundGeo = new THREE.CircleGeometry(180, 64);
const groundMat = new THREE.MeshStandardMaterial({
  color: 0x1e2c1c,
  roughness: 0.96,
  metalness: 0.0,
});
const groundMesh = new THREE.Mesh(groundGeo, groundMat);
groundMesh.rotation.x = -Math.PI / 2;
groundMesh.position.y = -0.06;
groundMesh.receiveShadow = true;
scene.add(groundMesh);

// Grid & Origin Axes Helpers
const helperGroup = new THREE.Group();
const grid = new THREE.GridHelper(80, 40, 0x4b637c, 0x253240);
grid.position.y = 0.02;
helperGroup.add(grid);
const axes = new THREE.AxesHelper(12);
axes.position.y = 0.04;
helperGroup.add(axes);
scene.add(helperGroup);

// Lighting presets
const PRESETS = {
  golden: {
    bg: 0x1c2432,
    fog: 0x2a2933,
    fogDensity: 0.0042,
    sunColor: 0xffd296,
    sunIntensity: 3.1,
    sunPos: [46, 20, 22],
    hemiSky: 0x99b8e6,
    hemiGround: 0x2c3624,
    hemiIntensity: 0.68,
    exposure: 1.08,
  },
  morning: {
    bg: 0x7b98b8,
    fog: 0x9ab3cb,
    fogDensity: 0.0062,
    sunColor: 0xfff0d8,
    sunIntensity: 2.35,
    sunPos: [-40, 24, 34],
    hemiSky: 0xcbe0f7,
    hemiGround: 0x3b4d38,
    hemiIntensity: 0.92,
    exposure: 1.02,
  },
  day: {
    bg: 0x6ea6dc,
    fog: 0x9ec5e8,
    fogDensity: 0.0032,
    sunColor: 0xffffff,
    sunIntensity: 2.85,
    sunPos: [30, 52, 34],
    hemiSky: 0xd8ecff,
    hemiGround: 0x3b4b34,
    hemiIntensity: 0.88,
    exposure: 1.0,
  },
};

function applyPreset(name) {
  const p = PRESETS[name] || PRESETS.golden;
  scene.background = new THREE.Color(p.bg);
  scene.fog = new THREE.FogExp2(p.fog, p.fogDensity);
  sunLight.color.setHex(p.sunColor);
  sunLight.intensity = p.sunIntensity;
  sunLight.position.set(...p.sunPos);
  hemiLight.color.setHex(p.hemiSky);
  hemiLight.groundColor.setHex(p.hemiGround);
  hemiLight.intensity = p.hemiIntensity;
  renderer.toneMappingExposure = p.exposure;
}

applyPreset('golden');

// Load GLB
let loadedRoot = null;
const loader = new GLTFLoader();

loader.load(
  MODEL_URL,
  (gltf) => {
    loadedRoot = gltf.scene;
    loadedRoot.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.castShadow = true;
      obj.receiveShadow = true;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m) return;
        if (m.name && m.name.toLowerCase().includes('needle')) {
          m.side = THREE.DoubleSide;
          m.alphaTest = 0.42;
          m.transparent = false;
        }
        if (m.name && m.name.toLowerCase().includes('granite')) {
          m.color.setHex(0x747068);
        }
        m.needsUpdate = true;
      });
    });

    scene.add(loadedRoot);

    const box = new THREE.Box3().setFromObject(loadedRoot);
    const size = new THREE.Vector3();
    box.getSize(size);
    specSizeEl.textContent = `W ${size.x.toFixed(1)}m × D ${size.z.toFixed(1)}m × H ${size.y.toFixed(1)}m`;

    loadingOverlay.classList.add('hidden');
  },
  (xhr) => {
    if (xhr.total) {
      const pct = Math.round((xhr.loaded / xhr.total) * 100);
      loadingText.textContent = `山岳モデルを読み込み中... (${pct}%)`;
    }
  },
  (err) => {
    console.error(err);
    loadingText.textContent = 'モデルの読み込みに失敗しました。';
  }
);

// UI controls
document.querySelectorAll('#light-presets .preset-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#light-presets .preset-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    applyPreset(btn.dataset.preset);
  });
});

document.getElementById('toggle-wireframe').addEventListener('change', (e) => {
  if (!loadedRoot) return;
  loadedRoot.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m) m.wireframe = e.target.checked;
    });
  });
});

document.getElementById('toggle-helpers').addEventListener('change', (e) => {
  helperGroup.visible = e.target.checked;
});

document.getElementById('toggle-autorotate').addEventListener('change', (e) => {
  controls.autoRotate = e.target.checked;
});

document.getElementById('btn-download').addEventListener('click', () => {
  const a = document.createElement('a');
  a.href = MODEL_URL;
  a.download = 'mountain_japanese_peak.glb';
  document.body.appendChild(a);
  a.click();
  a.remove();
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();
