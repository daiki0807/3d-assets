import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';

import { createMaterialLibrary } from './materials.js';
import { PART_DEFINITIONS } from './parts/index.js';

const viewport = document.getElementById('viewport');
const partButtonsEl = document.getElementById('part-buttons');
const wireframeToggle = document.getElementById('wireframe-toggle');
const helpersToggle = document.getElementById('helpers-toggle');
const exportBtn = document.getElementById('export-glb-btn');
const exportStatus = document.getElementById('export-status');

const infoTitle = document.getElementById('info-title');
const infoOrigin = document.getElementById('info-origin');
const infoSize = document.getElementById('info-size');
const infoStats = document.getElementById('info-stats');
const infoAttach = document.getElementById('info-attach');

// --- Renderer ---
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);

// --- Scene & Procedural Studio IBL (for Gold / Lacquer PBR reflections) ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x11141b);

const pmremGenerator = new THREE.PMREMGenerator(renderer);
scene.environment = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.75;

// --- Camera & OrbitControls ---
const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.005, 50);
camera.position.set(0.34, 0.28, 0.56);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 0.12;
controls.maxDistance = 3.0;
controls.target.set(0, 0.22, 0);
controls.update();

// --- Studio Three-Point Lighting ---
const hemiLight = new THREE.HemisphereLight(0xdce8ff, 0x262936, 0.55);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff7eb, 1.6);
keyLight.position.set(1.2, 2.0, 1.5);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.near = 0.1;
keyLight.shadow.camera.far = 6;
keyLight.shadow.camera.left = -0.6;
keyLight.shadow.camera.right = 0.6;
keyLight.shadow.camera.top = 0.6;
keyLight.shadow.camera.bottom = -0.6;
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight(0x9ec5ff, 0.85);
rimLight.position.set(-1.3, 1.0, -1.2);
scene.add(rimLight);

// --- Scale & Origin Helpers (1 unit = 1m) ---
const helpersGroup = new THREE.Group();
helpersGroup.name = 'SceneHelpers';

// 1.0m x 1.0m grid, 10 divisions -> 0.1m (10cm) per square
const gridHelper = new THREE.GridHelper(1.0, 10, 0x5c667d, 0x2a3040);
helpersGroup.add(gridHelper);

// AxesHelper: 0.25m length (+X red, +Y green, +Z blue) at exact origin (0,0,0)
const axesHelper = new THREE.AxesHelper(0.25);
helpersGroup.add(axesHelper);

// Small marker dot at (0, 0, 0) so the pivot point is unmistakable
const originDot = new THREE.Mesh(
  new THREE.SphereGeometry(0.0045, 12, 10),
  new THREE.MeshBasicMaterial({ color: 0xffd166 })
);
helpersGroup.add(originDot);

scene.add(helpersGroup);

// --- Build Modular Parts ---
const materials = createMaterialLibrary();
const partGroups = new Map();

PART_DEFINITIONS.forEach((def) => {
  const group = def.build(materials);
  group.visible = false;
  scene.add(group);
  partGroups.set(def.id, group);
});

let activeDef = PART_DEFINITIONS[0];
let activeGroup = partGroups.get(activeDef.id);
let isWireframe = false;

/**
 * Applies wireframe state to all MeshStandardMaterials inside a Group.
 */
function applyWireframe(group, enabled) {
  group.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m) m.wireframe = enabled;
    });
  });
}

/**
 * Computes bounding box dimensions & geometry stats for the active part.
 */
function updateInfoPanel(def, group) {
  // Temporarily reset pose if animated so reported dimensions reflect rest pose
  if (typeof group.userData.resetPose === 'function') {
    group.userData.resetPose();
  }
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
  infoSize.textContent = `${size.x.toFixed(3)} × ${size.y.toFixed(3)} × ${size.z.toFixed(3)} m`;
  infoStats.textContent = `${meshCount} meshes / ${Math.round(triCount).toLocaleString()} tris`;
  infoAttach.textContent = def.attachHint;
}

/**
 * Switches the currently displayed 3D asset part.
 */
function selectPart(partId) {
  const def = PART_DEFINITIONS.find((p) => p.id === partId);
  if (!def) return;

  if (activeGroup) {
    activeGroup.visible = false;
  }

  activeDef = def;
  activeGroup = partGroups.get(def.id);
  activeGroup.visible = true;
  applyWireframe(activeGroup, isWireframe);

  // Update button highlight
  partButtonsEl.querySelectorAll('.part-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.partId === def.id);
  });

  // Frame camera cleanly for the selected part
  camera.position.set(...def.cameraPos);
  controls.target.set(...def.cameraTarget);
  controls.update();

  updateInfoPanel(def, activeGroup);
  exportStatus.textContent = '';
}

// --- Build Part Switcher Buttons ---
PART_DEFINITIONS.forEach((def) => {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'part-btn';
  btn.dataset.partId = def.id;
  btn.textContent = def.label;
  btn.addEventListener('click', () => selectPart(def.id));
  partButtonsEl.appendChild(btn);
});

// --- UI Event Listeners ---
wireframeToggle.addEventListener('change', () => {
  isWireframe = wireframeToggle.checked;
  partGroups.forEach((g) => applyWireframe(g, isWireframe));
});

helpersToggle.addEventListener('change', () => {
  helpersGroup.visible = helpersToggle.checked;
});

// --- GLTFExporter (.glb binary export) ---
const exporter = new GLTFExporter();

exportBtn.addEventListener('click', () => {
  if (!activeGroup) return;

  exportBtn.disabled = true;
  exportStatus.textContent = 'GLB を生成中...';

  // Ensure exported asset is in clean rest pose and solid (non-wireframe) shading
  const prevWireframe = isWireframe;
  if (prevWireframe) applyWireframe(activeGroup, false);
  if (typeof activeGroup.userData.resetPose === 'function') {
    activeGroup.userData.resetPose();
  }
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

// --- Resize Handler ---
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// --- Initialize & Animation Loop ---
selectPart(PART_DEFINITIONS[0].id);

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const elapsed = clock.getElapsedTime();

  if (activeGroup && typeof activeGroup.userData.update === 'function') {
    activeGroup.userData.update(elapsed);
  }

  controls.update();
  renderer.render(scene, camera);
}
animate();
