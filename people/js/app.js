import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const PEOPLE_DEFINITIONS = [
  {
    id: 'salaryman',
    label: 'スーツ会社員',
    subtitle: 'Salaryman (Male)',
    fileName: 'people_salaryman.glb',
    originNote: '足元中心 (0, 0, 0) / +Z正面',
    usageHint: '駅前・オフィス街・通勤時間帯の通行人向け',
    cameraPos: [1.5, 1.35, 2.5],
    cameraTarget: [0, 0.92, 0],
  },
  {
    id: 'casualWoman',
    label: 'カジュアル女性',
    subtitle: 'Casual Woman',
    fileName: 'people_casual_woman.glb',
    originNote: '足元中心 (0, 0, 0) / +Z正面',
    usageHint: '商店街・カフェ・休日のお出かけ通行人向け',
    cameraPos: [1.4, 1.25, 2.4],
    cameraTarget: [0, 0.85, 0],
  },
  {
    id: 'hoodieYouth',
    label: 'パーカー若者',
    subtitle: 'Hoodie Youth (Male)',
    fileName: 'people_hoodie_youth.glb',
    originNote: '足元中心 (0, 0, 0) / +Z正面',
    usageHint: '学生街・コンビニ前・公園の通行人向け',
    cameraPos: [1.5, 1.32, 2.5],
    cameraTarget: [0, 0.90, 0],
  },
  {
    id: 'coatWoman',
    label: 'コート女性',
    subtitle: 'Trench Coat Woman',
    fileName: 'people_coat_woman.glb',
    originNote: '足元中心 (0, 0, 0) / +Z正面',
    usageHint: '大通り・バス停・秋冬の街並み通行人向け',
    cameraPos: [1.4, 1.28, 2.4],
    cameraTarget: [0, 0.88, 0],
  },
  {
    id: 'civiliansPack4',
    label: '4人並べ',
    subtitle: 'All 4 Civilians Lineup',
    fileName: 'people_civilians_pack_4.glb',
    originNote: '中央足元 (0, 0, 0) / +Z正面',
    usageHint: '身長差・服装バリエーション比較用パック',
    cameraPos: [0.0, 1.45, 4.6],
    cameraTarget: [0, 0.92, 0],
  },
];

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
const infoUsage = document.getElementById('info-usage');

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.06;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
viewport.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1b2230);

const pmremGenerator = new THREE.PMREMGenerator(renderer);
scene.environment = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.65;

const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.05, 80);
camera.position.set(0.0, 1.45, 4.6);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 0.8;
controls.maxDistance = 16;
controls.maxPolarAngle = Math.PI / 2 - 0.02;
controls.target.set(0, 0.92, 0);
controls.update();

const hemiLight = new THREE.HemisphereLight(0xdcebff, 0x2c3240, 0.8);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff1dc, 2.4);
keyLight.position.set(4.5, 6.0, 5.0);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.near = 0.5;
keyLight.shadow.camera.far = 25;
keyLight.shadow.camera.left = -4;
keyLight.shadow.camera.right = 4;
keyLight.shadow.camera.top = 4;
keyLight.shadow.camera.bottom = -4;
keyLight.shadow.bias = -0.0004;
keyLight.shadow.normalBias = 0.02;
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight(0x93c5fd, 0.75);
rimLight.position.set(-4.0, 3.5, -4.5);
scene.add(rimLight);

const helpersGroup = new THREE.Group();
const floor = new THREE.Mesh(
  new THREE.CircleGeometry(12, 48),
  new THREE.MeshStandardMaterial({ color: 0x262c38, roughness: 0.9, metalness: 0.04 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -0.005;
floor.receiveShadow = true;
helpersGroup.add(floor);

// 6m x 6m grid, 12 divisions -> 0.5m per square
const gridHelper = new THREE.GridHelper(6, 12, 0x64748b, 0x334155);
gridHelper.position.y = 0.002;
helpersGroup.add(gridHelper);

const axesHelper = new THREE.AxesHelper(0.8);
axesHelper.position.y = 0.006;
helpersGroup.add(axesHelper);
scene.add(helpersGroup);

const gltfLoader = new GLTFLoader();
const loadedGroups = new Map();
let activeDef = PEOPLE_DEFINITIONS[4];
let activeGroup = null;
let isWireframe = false;

function applyWireframe(group, enabled) {
  if (!group) return;
  group.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => { if (m) m.wireframe = enabled; });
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

  infoTitle.textContent = `${def.label}（Blender 4.0 製）`;
  infoOrigin.textContent = def.originNote;
  infoSize.textContent = `${size.x.toFixed(2)} × ${size.y.toFixed(2)} × ${size.z.toFixed(2)} m`;
  infoStats.textContent = `${meshCount} meshes / ${Math.round(triCount).toLocaleString()} tris`;
  infoUsage.textContent = def.usageHint;
}

async function loadPart(def) {
  if (loadedGroups.has(def.id)) return loadedGroups.get(def.id);
  const gltf = await gltfLoader.loadAsync(`./models/${def.fileName}`);
  const group = gltf.scene;
  group.traverse((obj) => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });
  group.visible = false;
  scene.add(group);
  loadedGroups.set(def.id, group);
  return group;
}

async function selectPart(partId) {
  const def = PEOPLE_DEFINITIONS.find((p) => p.id === partId);
  if (!def) return;
  activeDef = def;

  partButtonsEl.querySelectorAll('.part-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.partId === def.id);
  });

  exportStatus.textContent = 'Blender GLB を読み込み中...';
  try {
    const group = await loadPart(def);
    if (activeGroup) activeGroup.visible = false;
    activeGroup = group;
    activeGroup.visible = true;
    applyWireframe(activeGroup, isWireframe);

    camera.position.set(...def.cameraPos);
    controls.target.set(...def.cameraTarget);
    controls.update();

    updateInfoPanel(def, activeGroup);
    exportStatus.textContent = '';
  } catch (err) {
    console.error(err);
    exportStatus.textContent = 'エラー: GLB読み込みに失敗しました';
  }
}

PEOPLE_DEFINITIONS.forEach((def) => {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'part-btn';
  btn.dataset.partId = def.id;
  btn.textContent = def.label;
  btn.addEventListener('click', () => selectPart(def.id));
  partButtonsEl.appendChild(btn);
});

wireframeToggle.addEventListener('change', () => {
  isWireframe = wireframeToggle.checked;
  loadedGroups.forEach((g) => applyWireframe(g, isWireframe));
});

helpersToggle.addEventListener('change', () => {
  helpersGroup.visible = helpersToggle.checked;
});

exportBtn.addEventListener('click', () => {
  if (!activeDef) return;
  const link = document.createElement('a');
  link.href = `./models/${activeDef.fileName}`;
  link.download = activeDef.fileName;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  exportStatus.textContent = `ダウンロード開始: ${activeDef.fileName}`;
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

selectPart('civiliansPack4');

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();
