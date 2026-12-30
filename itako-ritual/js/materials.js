import * as THREE from 'three';

/**
 * Generates a subtle procedural Hinoki (Japanese cypress) wood grain CanvasTexture.
 */
function createWoodTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#e3c79e';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Subtle vertical wood grain fibers
  for (let i = 0; i < 180; i++) {
    const x = (i / 180) * canvas.width;
    const tone = i % 3 === 0 ? 'rgba(168, 126, 76, 0.16)' : 'rgba(255, 244, 224, 0.14)';
    ctx.strokeStyle = tone;
    ctx.lineWidth = 1 + (i % 2);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    for (let y = 0; y <= canvas.height; y += 32) {
      const wave = Math.sin(y * 0.015 + i * 0.35) * 2.2;
      ctx.lineTo(x + wave, y);
    }
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

/**
 * Generates a subtle procedural Washi (Japanese handmade paper) fiber texture.
 */
function createWashiTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#f8f6f0';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Soft fibrous specks & fine kozo fibers
  let seed = 42;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };

  for (let i = 0; i < 420; i++) {
    const x = rand() * canvas.width;
    const y = rand() * canvas.height;
    const len = 6 + rand() * 18;
    const angle = rand() * Math.PI * 2;
    ctx.strokeStyle = rand() > 0.5 ? 'rgba(225, 218, 204, 0.35)' : 'rgba(255, 255, 255, 0.55)';
    ctx.lineWidth = 0.8 + rand() * 0.8;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(angle) * len, y + Math.sin(angle) * len);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

/**
 * Generates the painted texture for the Kitsune Mask (white gofun base + vermilion red markings).
 * UV convention: u in [0,1] maps left (-X) to right (+X), v in [0,1] maps chin (bottom) to forehead (top).
 */
export function createKitsuneMaskTexture() {
  const size = 1024;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  // Warm white gofun lacquer base
  ctx.fillStyle = '#f6f2e9';
  ctx.fillRect(0, 0, size, size);

  // Subtle warm shading near edges
  const radGrad = ctx.createRadialGradient(size * 0.5, size * 0.48, size * 0.15, size * 0.5, size * 0.5, size * 0.56);
  radGrad.addColorStop(0, 'rgba(255, 253, 248, 0.25)');
  radGrad.addColorStop(1, 'rgba(226, 216, 200, 0.28)');
  ctx.fillStyle = radGrad;
  ctx.fillRect(0, 0, size, size);

  const red = '#c9231a';
  const darkInk = '#1c181a';

  // Helper to draw symmetrically on left and right around u = 0.5
  const drawSym = (fn) => {
    fn(1);
    ctx.save();
    ctx.translate(size, 0);
    ctx.scale(-1, 1);
    fn(-1);
    ctx.restore();
  };

  // 1. Forehead diamond / flame crest (額の朱紋)
  ctx.fillStyle = red;
  ctx.beginPath();
  ctx.moveTo(size * 0.5, size * 0.16);
  ctx.quadraticCurveTo(size * 0.545, size * 0.24, size * 0.5, size * 0.32);
  ctx.quadraticCurveTo(size * 0.455, size * 0.24, size * 0.5, size * 0.16);
  ctx.fill();

  // Small accent dot above forehead crest
  ctx.beginPath();
  ctx.arc(size * 0.5, size * 0.125, size * 0.013, 0, Math.PI * 2);
  ctx.fill();

  // Sweeping eyebrow / forehead curls
  drawSym(() => {
    ctx.strokeStyle = red;
    ctx.lineWidth = size * 0.016;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(size * 0.54, size * 0.27);
    ctx.bezierCurveTo(size * 0.64, size * 0.21, size * 0.74, size * 0.22, size * 0.80, size * 0.28);
    ctx.stroke();

    // Inner curl accent
    ctx.lineWidth = size * 0.01;
    ctx.beginPath();
    ctx.moveTo(size * 0.56, size * 0.31);
    ctx.quadraticCurveTo(size * 0.64, size * 0.27, size * 0.72, size * 0.30);
    ctx.stroke();
  });

  // 2. Slanted Fox Eyes (切れ長の狐目: red kumadori outer + ink slit)
  drawSym(() => {
    // Red eye makeup wing
    ctx.fillStyle = red;
    ctx.beginPath();
    ctx.moveTo(size * 0.57, size * 0.465);
    ctx.quadraticCurveTo(size * 0.67, size * 0.37, size * 0.81, size * 0.355);
    ctx.quadraticCurveTo(size * 0.74, size * 0.46, size * 0.57, size * 0.465);
    ctx.fill();

    // Dark eye slit inside
    ctx.fillStyle = darkInk;
    ctx.beginPath();
    ctx.moveTo(size * 0.59, size * 0.452);
    ctx.quadraticCurveTo(size * 0.675, size * 0.398, size * 0.765, size * 0.382);
    ctx.quadraticCurveTo(size * 0.70, size * 0.448, size * 0.59, size * 0.452);
    ctx.fill();

    // Lower delicate red eyeliner
    ctx.strokeStyle = red;
    ctx.lineWidth = size * 0.008;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(size * 0.60, size * 0.48);
    ctx.quadraticCurveTo(size * 0.69, size * 0.46, size * 0.78, size * 0.415);
    ctx.stroke();
  });

  // 3. Cheek whisker / swirl strokes (頬の朱線)
  drawSym(() => {
    ctx.strokeStyle = red;
    ctx.lineCap = 'round';

    // Upper cheek stroke
    ctx.lineWidth = size * 0.014;
    ctx.beginPath();
    ctx.moveTo(size * 0.63, size * 0.58);
    ctx.quadraticCurveTo(size * 0.74, size * 0.56, size * 0.83, size * 0.50);
    ctx.stroke();

    // Middle cheek stroke
    ctx.lineWidth = size * 0.012;
    ctx.beginPath();
    ctx.moveTo(size * 0.61, size * 0.635);
    ctx.quadraticCurveTo(size * 0.72, size * 0.625, size * 0.81, size * 0.58);
    ctx.stroke();

    // Lower cheek stroke
    ctx.lineWidth = size * 0.009;
    ctx.beginPath();
    ctx.moveTo(size * 0.59, size * 0.685);
    ctx.quadraticCurveTo(size * 0.68, size * 0.685, size * 0.76, size * 0.655);
    ctx.stroke();
  });

  // 4. Nose tip & serene fox mouth (鼻先と口元)
  ctx.fillStyle = darkInk;
  ctx.beginPath();
  ctx.moveTo(size * 0.5, size * 0.675);
  ctx.quadraticCurveTo(size * 0.532, size * 0.675, size * 0.522, size * 0.708);
  ctx.quadraticCurveTo(size * 0.5, size * 0.725, size * 0.478, size * 0.708);
  ctx.quadraticCurveTo(size * 0.468, size * 0.675, size * 0.5, size * 0.675);
  ctx.fill();

  // Subtle red mouth line
  ctx.strokeStyle = red;
  ctx.lineWidth = size * 0.011;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(size * 0.5, size * 0.72);
  ctx.lineTo(size * 0.5, size * 0.765);
  ctx.stroke();

  drawSym(() => {
    ctx.strokeStyle = red;
    ctx.lineWidth = size * 0.012;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(size * 0.5, size * 0.765);
    ctx.quadraticCurveTo(size * 0.55, size * 0.785, size * 0.605, size * 0.745);
    ctx.stroke();
  });

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * Shared PBR material library (MeshStandardMaterial for clean glTF 2.0 export).
 */
export function createMaterialLibrary() {
  const woodTex = createWoodTexture();
  const washiTex = createWashiTexture();
  const maskTex = createKitsuneMaskTexture();

  return {
    // 檜（ひのき）木製持ち手
    wood: new THREE.MeshStandardMaterial({
      name: 'Mat_HinokiWood',
      map: woodTex,
      color: 0xf4e3c6,
      roughness: 0.74,
      metalness: 0.0,
    }),

    // 白和紙（紙垂用）
    washi: new THREE.MeshStandardMaterial({
      name: 'Mat_WashiPaper',
      map: washiTex,
      color: 0xffffff,
      roughness: 0.88,
      metalness: 0.0,
      side: THREE.DoubleSide,
    }),

    // 金（神楽鈴・装飾金具）
    gold: new THREE.MeshStandardMaterial({
      name: 'Mat_KaguraGold',
      color: 0xe8be54,
      roughness: 0.22,
      metalness: 0.92,
    }),

    // 朱漆（しゅうるし：柄・水引・耳内側）
    redLacquer: new THREE.MeshStandardMaterial({
      name: 'Mat_RedLacquer',
      color: 0xb81d18,
      roughness: 0.18,
      metalness: 0.06,
    }),

    // 黒漆（くろうるし：鈴のスリット内・柄アクセント）
    blackLacquer: new THREE.MeshStandardMaterial({
      name: 'Mat_BlackLacquer',
      color: 0x161417,
      roughness: 0.2,
      metalness: 0.08,
    }),

    // 狐面（胡粉白地＋朱模様）
    kitsuneMaskFace: new THREE.MeshStandardMaterial({
      name: 'Mat_KitsuneMask_Painted',
      map: maskTex,
      roughness: 0.3,
      metalness: 0.04,
      side: THREE.DoubleSide,
    }),

    // 狐面白地（耳外側・裏面用）
    kitsuneMaskWhite: new THREE.MeshStandardMaterial({
      name: 'Mat_KitsuneMask_White',
      color: 0xf5f1e8,
      roughness: 0.32,
      metalness: 0.04,
      side: THREE.DoubleSide,
    }),

    // 霊火：内芯（高輝度シアン白発光）
    hitodamaCore: new THREE.MeshStandardMaterial({
      name: 'Mat_Hitodama_Core',
      color: 0xe2fbff,
      emissive: 0x7ef0ff,
      emissiveIntensity: 2.0,
      roughness: 0.2,
      metalness: 0.0,
      transparent: true,
      opacity: 0.92,
    }),

    // 霊火：外炎（半透明シアン青発光）
    hitodamaOuter: new THREE.MeshStandardMaterial({
      name: 'Mat_Hitodama_OuterFlame',
      color: 0x52d6ff,
      emissive: 0x1b9eff,
      emissiveIntensity: 1.35,
      roughness: 0.25,
      metalness: 0.0,
      transparent: true,
      opacity: 0.46,
      depthWrite: false,
      side: THREE.DoubleSide,
    }),

    // 霊火：周囲の火の粉（淡い青紫発光）
    hitodamaSpark: new THREE.MeshStandardMaterial({
      name: 'Mat_Hitodama_Spark',
      color: 0xc2f0ff,
      emissive: 0x62b8ff,
      emissiveIntensity: 1.8,
      roughness: 0.2,
      metalness: 0.0,
      transparent: true,
      opacity: 0.78,
      depthWrite: false,
    }),
  };
}
