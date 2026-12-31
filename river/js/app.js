import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const MODEL_URL = './models/river_mountain_stream.glb';

const canvas = document.getElementById('viewer-canvas');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const specSizeEl = document.getElementById('spec-size');
const flowSlider = document.getElementById('flow-speed');
const flowLabel = document.getElementById('flow-speed-label');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.06;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 250);
camera.position.set(7.5, 6.2, 15.8);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.target.set(0, 0.6, -1.0);
controls.minDistance = 4;
controls.maxDistance = 50;
controls.maxPolarAngle = Math.PI * 0.49;
controls.autoRotateSpeed = 0.45;

// Lights
const hemiLight = new THREE.HemisphereLight(0xd8eeff, 0x263826, 0.9);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xfff5e4, 2.9);
sunLight.position.set(16, 20, -14);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 2;
sunLight.shadow.camera.far = 70;
const d = 18;
sunLight.shadow.camera.left = -d;
sunLight.shadow.camera.right = d;
sunLight.shadow.camera.top = d;
sunLight.shadow.camera.bottom = -d;
sunLight.shadow.bias = -0.0003;
sunLight.shadow.normalBias = 0.025;
scene.add(sunLight);

const rimLight = new THREE.DirectionalLight(0x88c5e8, 0.65);
rimLight.position.set(-14, 10, 12);
scene.add(rimLight);

// Helpers
const helperGroup = new THREE.Group();
const grid = new THREE.GridHelper(32, 32, 0x4b6a7a, 0x20303a);
grid.position.y = -0.25;
helperGroup.add(grid);
const axes = new THREE.AxesHelper(4);
axes.position.y = -0.22;
helperGroup.add(axes);
scene.add(helperGroup);

const PRESETS = {
  day: {
    bg: 0x6ea8d6,
    fog: 0x9ac6e6,
    fogDensity: 0.011,
    sunColor: 0xfff8eb,
    sunIntensity: 2.95,
    sunPos: [16, 22, -14],
    hemiSky: 0xdcf0ff,
    hemiGround: 0x2b3e28,
    hemiIntensity: 0.92,
    exposure: 1.04,
  },
  morning: {
    bg: 0x8ea9bc,
    fog: 0xaac2d1,
    fogDensity: 0.018,
    sunColor: 0xffe8c8,
    sunIntensity: 2.25,
    sunPos: [-18, 12, -10],
    hemiSky: 0xcbe0f0,
    hemiGround: 0x2e4032,
    hemiIntensity: 1.05,
    exposure: 1.0,
  },
  sunset: {
    bg: 0x242838,
    fog: 0x3b3340,
    fogDensity: 0.014,
    sunColor: 0xffb870,
    sunIntensity: 3.1,
    sunPos: [20, 9, -18],
    hemiSky: 0x9eb4db,
    hemiGround: 0x282d24,
    hemiIntensity: 0.72,
    exposure: 1.08,
  },
};

function applyPreset(name) {
  const p = PRESETS[name] || PRESETS.day;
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

applyPreset('day');

// Animated water texture references
let loadedRoot = null;
const waterTextures = [];
const foamTextures = [];
let foamMaterial = null;
let flowSpeed = 1.0;

const loader = new GLTFLoader();
loader.load(
  MODEL_URL,
  (gltf) => {
    loadedRoot = gltf.scene;
    loadedRoot.traverse((obj) => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m) return;
        const mname = (m.name || '').toLowerCase();
        if (mname.includes('water')) {
          obj.castShadow = false;
          obj.receiveShadow = true;
          m.transparent = true;
          m.opacity = 0.86;
          m.roughness = 0.08;
          m.metalness = 0.05;
          m.depthWrite = false;
          if (m.map) {
            m.map.wrapS = THREE.RepeatWrapping;
            m.map.wrapT = THREE.RepeatWrapping;
            waterTextures.push(m.map);
          }
          if (m.normalMap) {
            m.normalMap.wrapS = THREE.RepeatWrapping;
            m.normalMap.wrapT = THREE.RepeatWrapping;
            waterTextures.push(m.normalMap);
          }
          m.needsUpdate = true;
        } else if (mname.includes('foam')) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          m.transparent = true;
          m.opacity = 0.88;
          m.depthWrite = false;
          m.side = THREE.DoubleSide;
          foamMaterial = m;
          if (m.map) {
            m.map.wrapS = THREE.ClampToEdgeWrapping;
            m.map.wrapT = THREE.RepeatWrapping;
            foamTextures.push(m.map);
          }
          m.needsUpdate = true;
        } else if (mname.includes('reed')) {
          obj.castShadow = true;
          obj.receiveShadow = true;
          m.side = THREE.DoubleSide;
        } else {
          obj.castShadow = true;
          obj.receiveShadow = true;
        }
      });
    });

    scene.add(loadedRoot);

    const box = new THREE.Box3().setFromObject(loadedRoot);
    const size = new THREE.Vector3();
    box.getSize(size);
    specSizeEl.textContent = `W ${size.x.toFixed(1)}m × L ${size.z.toFixed(1)}m × H ${size.y.toFixed(1)}m`;

    loadingOverlay.classList.add('hidden');
  },
  (xhr) => {
    if (xhr.total) {
      const pct = Math.round((xhr.loaded / xhr.total) * 100);
      loadingText.textContent = `渓流モデルを読み込み中... (${pct}%)`;
    }
  },
  (err) => {
    console.error(err);
    loadingText.textContent = 'モデルの読み込みに失敗しました。';
  }
);

// UI Controls
flowSlider.addEventListener('input', (e) => {
  flowSpeed = parseFloat(e.target.value);
  if (flowSpeed === 0) flowLabel.textContent = '静止 (0.0x)';
  else if (flowSpeed < 0.7) flowLabel.textContent = `せせらぎ (${flowSpeed.toFixed(1)}x)`;
  else if (flowSpeed <= 1.4) flowLabel.textContent = `標準 (${flowSpeed.toFixed(1)}x)`;
  else flowLabel.textContent = `急流 (${flowSpeed.toFixed(1)}x)`;
});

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
  a.download = 'river_mountain_stream.glb';
  document.body.appendChild(a);
  a.click();
  a.remove();
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  // Scroll water ripples & foam wakes downstream in real time!
  if (flowSpeed > 0) {
    waterTextures.forEach((tex, idx) => {
      tex.offset.y = (tex.offset.y + dt * 0.42 * flowSpeed) % 1.0;
      tex.offset.x = Math.sin(elapsed * 0.7 + idx) * 0.015;
    });
    foamTextures.forEach((tex) => {
      tex.offset.y = (tex.offset.y + dt * 0.58 * flowSpeed) % 1.0;
    });
    if (foamMaterial) {
      foamMaterial.opacity = 0.76 + Math.sin(elapsed * 2.8) * 0.10;
    }
  }

  controls.update();
  renderer.render(scene, camera);
}
animate();
