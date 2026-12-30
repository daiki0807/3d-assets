import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';

import { createCityMaterials } from './materials.js';
import { BUILDING_DEFINITIONS } from './parts/index.js';

const viewport = document.getElementById('viewport');
const partButtonsEl = document.getElementById('part-buttons');
const moodButtonsEl = document.getElementById('mood-buttons');
const wireframeToggle = document.getElementById('wireframe-toggle');
const helpersToggle = document.getElementById('helpers-toggle');
const exportBtn = document.getElementById('export-glb-btn');
const exportStatus = document.getElementById('export-status');

const infoTitle = document.getElementById('info-title');
const infoOrigin = document.getElementById('info-origin');
const infoSize = document.getElementById('info-size');
const infoStats = document.getElementById('info-stats');
const infoUsage = document.getElementById('info-usage');

// --- Renderer (Filmic PBR + Soft Shadows) ---
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);

// --- Scene & Atmospheric Sky Dome ---
const scene = new THREE.Scene();

function createSkyTexture(topHex, midHex, horizonHex, sunGlowRgba) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');

  const grad = ctx.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0.0, topHex);
  grad.addColorStop(0.45, midHex);
  grad.addColorStop(0.62, horizonHex);
  grad.addColorStop(1.0, '#161b24');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 256);

  if (sunGlowRgba) {
    const sunGrad = ctx.createRadialGradient(365, 118, 4, 365, 118, 95);
    sunGrad.addColorStop(0, sunGlowRgba);
    sunGrad.addColorStop(1, 'rgba(255, 200, 140, 0)');
    ctx.fillStyle = sunGrad;
    ctx.fillRect(0, 0, 512, 256);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.mapping = THREE.EquirectangularReflectionMapping;
  return tex;
}

const SKY_TEXTURES = {
  golden: createSkyTexture('#1e3154', '#5c6b8a', '#e8a26e', 'rgba(255, 224, 170, 0.72)'),
  day: createSkyTexture('#2b5ca8', '#70a5e0', '#d4e6f7', 'rgba(255, 252, 235, 0.65)'),
  night: createSkyTexture('#070b14', '#10192b', '#1c2a42', null),
};

const pmremGenerator = new THREE.PMREMGenerator(renderer);
const studioEnvTex = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environment = studioEnvTex;

// --- Camera & OrbitControls ---
const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 400);
camera.position.set(20, 22, 32);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 4;
controls.maxDistance = 140;
controls.maxPolarAngle = Math.PI / 2 - 0.02;
controls.target.set(0, 14, 0);
controls.update();

// --- Lighting Rig (Cinematic Sun + Sky Bounce + Rim) ---
const hemiLight = new THREE.HemisphereLight(0xdbeafe, 0x2f3442, 0.7);
scene.add(hemiLight);

const sunLight = new THREE.DirectionalLight(0xffd7a3, 3.0);
sunLight.position.set(38, 22, 26);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.near = 2;
sunLight.shadow.camera.far = 160;
sunLight.shadow.camera.left = -46;
sunLight.shadow.camera.right = 46;
sunLight.shadow.camera.top = 46;
sunLight.shadow.camera.bottom = -46;
sunLight.shadow.bias = -0.0004;
sunLight.shadow.normalBias = 0.045;
scene.add(sunLight);

const rimLight = new THREE.DirectionalLight(0x88b4e8, 0.65);
rimLight.position.set(-28, 16, -24);
scene.add(rimLight);

// --- Materials ---
const materials = createCityMaterials();

// --- Realistic Street Ground & Scale Helpers (excluded from .glb export) ---
const helpersGroup = new THREE.Group();
helpersGroup.name = 'SceneHelpers';

// Textured weathered asphalt street receiving crisp building shadows
const ground = new THREE.Mesh(new THREE.PlaneGeometry(180, 180), materials.asphalt);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.015;
ground.receiveShadow = true;
helpersGroup.add(ground);

// Subtle raised concrete sidewalk apron along the building frontage (Z: -7 to +7.2)
const sidewalk = new THREE.Mesh(new THREE.BoxGeometry(72, 0.14, 15.2), materials.concrete);
sidewalk.position.set(0, -0.075, -0.2);
sidewalk.receiveShadow = true;
helpersGroup.add(sidewalk);

// 80m x 80m subtle reference grid (1 square = 2.0m)
const gridHelper = new THREE.GridHelper(80, 40, 0x64748b, 0x334155);
gridHelper.position.y = 0.005;
gridHelper.material.transparent = true;
gridHelper.material.opacity = 0.32;
helpersGroup.add(gridHelper);

// 4m AxesHelper at (0, 0, 0)
const axesHelper = new THREE.AxesHelper(4.0);
axesHelper.position.y = 0.02;
helpersGroup.add(axesHelper);

scene.add(helpersGroup);

// --- Lighting Mood Presets ---
function applyLightingMood(mood) {
  scene.background = SKY_TEXTURES[mood] || SKY_TEXTURES.golden;
  materials.setLightingMood(mood);

  if (mood === 'golden') {
    scene.fog = new THREE.FogExp2(0x3a3d4f, 0.0042);
    scene.environmentIntensity = 0.52;
    renderer.toneMappingExposure = 1.08;
    hemiLight.color.setHex(0xb8c8e8);
    hemiLight.groundColor.setHex(0x3a2e28);
    hemiLight.intensity = 0.65;
    sunLight.color.setHex(0xffcf91);
    sunLight.intensity = 3.1;
    sunLight.position.set(42, 20, 26); // Low golden afternoon angle -> dramatic long shadows
    rimLight.color.setHex(0x7aa4e0);
    rimLight.intensity = 0.7;
  } else if (mood === 'day') {
    scene.fog = new THREE.FogExp2(0x8eb2d6, 0.0032);
    scene.environmentIntensity = 0.72;
    renderer.toneMappingExposure = 1.02;
    hemiLight.color.setHex(0xdceeff);
    hemiLight.groundColor.setHex(0x475060);
    hemiLight.intensity = 0.9;
    sunLight.color.setHex(0xfffaf0);
    sunLight.intensity = 2.6;
    sunLight.position.set(30, 48, 28);
    rimLight.color.setHex(0xa8ccf0);
    rimLight.intensity = 0.55;
  } else {
    // Night
    scene.fog = new THREE.FogExp2(0x0b111e, 0.0055);
    scene.environmentIntensity = 0.2;
    renderer.toneMappingExposure = 1.15;
    hemiLight.color.setHex(0x3b527a);
    hemiLight.groundColor.setHex(0x16141a);
    hemiLight.intensity = 0.35;
    sunLight.color.setHex(0x9ec0f5);
    sunLight.intensity = 0.65;
    sunLight.position.set(-24, 34, 22);
    rimLight.color.setHex(0x4e74b5);
    rimLight.intensity = 0.45;
  }

  moodButtonsEl.querySelectorAll('.mood-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mood === mood);
  });
}

// --- Build Modular Buildings ---
const partGroups = new Map();
BUILDING_DEFINITIONS.forEach((def) => {
  const group = def.build(materials);
  group.visible = false;
  scene.add(group);
  partGroups.set(def.id, group);
});

let activeDef = BUILDING_DEFINITIONS[0];
let activeGroup = partGroups.get(activeDef.id);
let isWireframe = false;

function applyWireframe(group, enabled) {
  group.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m) m.wireframe = enabled;
    });
  });
}

function updateInfoPanel(def, group) {
  group.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(group);
  const size = new THREE.Vector3();
  box.getSize(size);

  let meshCount = 0;
  let triCount = 0;
  group.traverse((obj) => {
    if (obj.isMesh && obj.geometry) {
      meshCount += 1;
      const geo = obj.geometry;
      triCount += geo.index ? geo.index.count / 3 : geo.attributes.position.count / 3;
    }
  });

  infoTitle.textContent = `${def.label}（${def.subtitle}）`;
  infoOrigin.textContent = def.originNote;
  infoSize.textContent = `${size.x.toFixed(1)} × ${size.y.toFixed(1)} × ${size.z.toFixed(1)} m`;
  infoStats.textContent = `${meshCount} meshes / ${Math.round(triCount).toLocaleString()} tris`;
  infoUsage.textContent = def.usageHint;
}

function selectPart(partId) {
  const def = BUILDING_DEFINITIONS.find((p) => p.id === partId);
  if (!def) return;

  if (activeGroup) activeGroup.visible = false;

  activeDef = def;
  activeGroup = partGroups.get(def.id);
  activeGroup.visible = true;
  applyWireframe(activeGroup, isWireframe);

  partButtonsEl.querySelectorAll('.part-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.partId === def.id);
  });

  camera.position.set(...def.cameraPos);
  controls.target.set(...def.cameraTarget);
  controls.update();

  updateInfoPanel(def, activeGroup);
  exportStatus.textContent = '';
}

// --- Part Buttons ---
BUILDING_DEFINITIONS.forEach((def) => {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'part-btn';
  btn.dataset.partId = def.id;
  btn.textContent = def.label;
  btn.addEventListener('click', () => selectPart(def.id));
  partButtonsEl.appendChild(btn);
});

// --- Mood Buttons ---
moodButtonsEl.querySelectorAll('.mood-btn').forEach((btn) => {
  btn.addEventListener('click', () => applyLightingMood(btn.dataset.mood));
});

// --- Toggles ---
wireframeToggle.addEventListener('change', () => {
  isWireframe = wireframeToggle.checked;
  partGroups.forEach((g) => applyWireframe(g, isWireframe));
});

helpersToggle.addEventListener('change', () => {
  helpersGroup.visible = helpersToggle.checked;
});

// --- GLTFExporter (.glb binary with normal/roughness/emissive maps embedded) ---
const exporter = new GLTFExporter();

exportBtn.addEventListener('click', () => {
  if (!activeGroup) return;

  exportBtn.disabled = true;
  exportStatus.textContent = 'GLB を生成中...';

  const prevWireframe = isWireframe;
  if (prevWireframe) applyWireframe(activeGroup, false);
  activeGroup.updateMatrixWorld(true);

  exporter.parse(
    activeGroup,
    (result) => {
      if (prevWireframe) applyWireframe(activeGroup, true);

      if (result instanceof ArrayBuffer) {
        const blob = new Blob([result], { type: 'model/gltf-binary' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = activeDef.fileName;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);

        const kb = (result.byteLength / 1024).toFixed(1);
        exportStatus.textContent = `書き出し完了: ${activeDef.fileName} (${kb} KB)`;
      } else {
        exportStatus.textContent = 'エラー: バイナリGLBの生成に失敗しました';
      }
      exportBtn.disabled = false;
    },
    (error) => {
      if (prevWireframe) applyWireframe(activeGroup, true);
      console.error('GLTFExporter error:', error);
      exportStatus.textContent = 'エラー: GLB書き出しに失敗しました';
      exportBtn.disabled = false;
    },
    { binary: true, onlyVisible: true }
  );
});

// --- Resize ---
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// --- Init & Render Loop ---
applyLightingMood('golden');
selectPart('streetBlock');

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();
