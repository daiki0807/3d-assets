import * as THREE from 'three';

/**
 * Deterministic PRNG for repeatable procedural weathering & facade details.
 */
function createRng(seed = 12345) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

/**
 * Converts a grayscale height canvas into a tangent-space normal map CanvasTexture
 * using a Sobel filter. Exports cleanly inside .glb via GLTFExporter.
 */
function heightCanvasToNormalTexture(heightCanvas, strength = 2.5, repeatX = 1, repeatY = 1) {
  const w = heightCanvas.width;
  const h = heightCanvas.height;
  const srcCtx = heightCanvas.getContext('2d');
  const src = srcCtx.getImageData(0, 0, w, h).data;

  const outCanvas = document.createElement('canvas');
  outCanvas.width = w;
  outCanvas.height = h;
  const outCtx = outCanvas.getContext('2d');
  const outImg = outCtx.createImageData(w, h);
  const dst = outImg.data;

  const sample = (x, y) => {
    const wx = ((x % w) + w) % w;
    const wy = ((y % h) + h) % h;
    return src[(wy * w + wx) * 4] / 255.0;
  };

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const tl = sample(x - 1, y - 1);
      const t = sample(x, y - 1);
      const tr = sample(x + 1, y - 1);
      const l = sample(x - 1, y);
      const r = sample(x + 1, y);
      const bl = sample(x - 1, y + 1);
      const b = sample(x, y + 1);
      const br = sample(x + 1, y + 1);

      const dx = (tr + 2 * r + br - (tl + 2 * l + bl)) * strength;
      const dy = (bl + 2 * b + br - (tl + 2 * t + tr)) * strength;
      const dz = 1.0;

      const invLen = 1.0 / Math.sqrt(dx * dx + dy * dy + dz * dz);
      const idx = (y * w + x) * 4;
      dst[idx] = Math.round((-dx * invLen * 0.5 + 0.5) * 255);
      dst[idx + 1] = Math.round((dy * invLen * 0.5 + 0.5) * 255);
      dst[idx + 2] = Math.round((dz * invLen * 0.5 + 0.5) * 255);
      dst[idx + 3] = 255;
    }
  }

  outCtx.putImageData(outImg, 0, 0);

  const tex = new THREE.CanvasTexture(outCanvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Adds fine organic surface noise & subtle vertical rain-streak weathering to a canvas.
 */
function paintWeathering(ctx, w, h, rand, grainAlpha = 0.045, streakCount = 45) {
  // Fine surface grain
  for (let i = 0; i < (w * h) / 48; i++) {
    const x = rand() * w;
    const y = rand() * h;
    const s = 1 + rand() * 2.5;
    ctx.fillStyle = rand() > 0.5 ? `rgba(255,255,255,${grainAlpha})` : `rgba(0,0,0,${grainAlpha * 1.2})`;
    ctx.fillRect(x, y, s, s);
  }
  // Subtle vertical rain streaks
  for (let i = 0; i < streakCount; i++) {
    const x = rand() * w;
    const y = rand() * h * 0.4;
    const len = 30 + rand() * (h * 0.55);
    const grad = ctx.createLinearGradient(x, y, x, y + len);
    grad.addColorStop(0, 'rgba(20, 22, 26, 0.08)');
    grad.addColorStop(1, 'rgba(20, 22, 26, 0.0)');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, 2 + rand() * 4, len);
  }
}

/**
 * 1. Office Curtain-Wall PBR Set (Albedo + Roughness + Normal + Emissive)
 */
function createOfficeFacadeSet() {
  const w = 512;
  const h = 512;
  const cCanvas = document.createElement('canvas');
  const rCanvas = document.createElement('canvas');
  const hCanvas = document.createElement('canvas');
  const eCanvas = document.createElement('canvas');
  [cCanvas, rCanvas, hCanvas, eCanvas].forEach((cv) => {
    cv.width = w;
    cv.height = h;
  });

  const cCtx = cCanvas.getContext('2d');
  const rCtx = rCanvas.getContext('2d');
  const hCtx = hCanvas.getContext('2d');
  const eCtx = eCanvas.getContext('2d');
  const rand = createRng(101);

  // Base metallic mullions & concrete spandrels
  cCtx.fillStyle = '#38414e';
  cCtx.fillRect(0, 0, w, h);
  rCtx.fillStyle = '#9e9e9e'; // ~0.62 roughness for anodized aluminum
  rCtx.fillRect(0, 0, w, h);
  hCtx.fillStyle = '#e0e0e0'; // Protruding mullions
  hCtx.fillRect(0, 0, w, h);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, w, h);

  const cols = 6;
  const rows = 8;
  const cellW = w / cols;
  const cellH = h / rows;

  for (let r = 0; r < rows; r++) {
    // Concrete/stone spandrel panel band with subtle bevel AO
    const sy = r * cellH;
    const spandrelH = cellH * 0.25;
    cCtx.fillStyle = '#2c3440';
    cCtx.fillRect(0, sy, w, spandrelH);
    cCtx.fillStyle = 'rgba(0,0,0,0.28)';
    cCtx.fillRect(0, sy + spandrelH - 3, w, 3);
    rCtx.fillStyle = '#c8c8c8'; // Matte spandrel
    rCtx.fillRect(0, sy, w, spandrelH);
    hCtx.fillStyle = '#ffffff';
    hCtx.fillRect(0, sy, w, spandrelH);

    for (let c = 0; c < cols; c++) {
      const gx = c * cellW + 5;
      const gy = sy + spandrelH + 3;
      const gw = cellW - 10;
      const gh = cellH - spandrelH - 6;

      const lit = rand() > 0.44;
      // Realistic architectural glass gradient (sky reflection + dark interior depth)
      const grad = cCtx.createLinearGradient(gx, gy, gx + gw * 0.3, gy + gh);
      if (lit) {
        grad.addColorStop(0, '#5a7e99');
        grad.addColorStop(0.5, '#7292a8');
        grad.addColorStop(1, '#3f5970');
      } else {
        grad.addColorStop(0, '#2a4157');
        grad.addColorStop(0.6, '#1f3347');
        grad.addColorStop(1, '#162433');
      }
      cCtx.fillStyle = grad;
      cCtx.fillRect(gx, gy, gw, gh);

      // Subtle horizontal blinds / interior ceiling fixture lines
      const blindDrop = gh * (0.12 + rand() * 0.38);
      cCtx.fillStyle = lit ? 'rgba(255, 240, 210, 0.14)' : 'rgba(180, 210, 235, 0.08)';
      cCtx.fillRect(gx, gy, gw, blindDrop);
      // Top shadow under spandrel overhang
      const aoGrad = cCtx.createLinearGradient(gx, gy, gx, gy + 12);
      aoGrad.addColorStop(0, 'rgba(0,0,0,0.45)');
      aoGrad.addColorStop(1, 'rgba(0,0,0,0)');
      cCtx.fillStyle = aoGrad;
      cCtx.fillRect(gx, gy, gw, 12);

      // Glass is very glossy (low roughness ~0.07)
      rCtx.fillStyle = '#141414';
      rCtx.fillRect(gx, gy, gw, gh);

      // Recessed glass in heightmap
      hCtx.fillStyle = '#303030';
      hCtx.fillRect(gx, gy, gw, gh);

      if (lit) {
        const eGrad = eCtx.createLinearGradient(gx, gy, gx, gy + gh);
        const warm = rand() > 0.32;
        eGrad.addColorStop(0, warm ? '#ffe3b3' : '#d6eeff');
        eGrad.addColorStop(1, warm ? '#c79b60' : '#7ba6c7');
        eCtx.fillStyle = eGrad;
        eCtx.fillRect(gx + 2, gy + 2, gw - 4, gh - 4);
      }
    }
  }

  paintWeathering(cCtx, w, h, rand, 0.025, 30);

  const map = new THREE.CanvasTexture(cCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;

  const roughnessMap = new THREE.CanvasTexture(rCanvas);
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping;

  const normalMap = heightCanvasToNormalTexture(hCanvas, 2.8);

  const emissiveMap = new THREE.CanvasTexture(eCanvas);
  emissiveMap.colorSpace = THREE.SRGBColorSpace;
  emissiveMap.wrapS = emissiveMap.wrapT = THREE.RepeatWrapping;

  return { map, roughnessMap, normalMap, emissiveMap };
}

/**
 * 2. Commercial Ceramic-Tiled Facade PBR Set (Weathered Japanese Zakkyo Building)
 */
function createCommercialFacadeSet() {
  const w = 512;
  const h = 512;
  const cCanvas = document.createElement('canvas');
  const rCanvas = document.createElement('canvas');
  const hCanvas = document.createElement('canvas');
  const eCanvas = document.createElement('canvas');
  [cCanvas, rCanvas, hCanvas, eCanvas].forEach((cv) => {
    cv.width = w;
    cv.height = h;
  });

  const cCtx = cCanvas.getContext('2d');
  const rCtx = rCanvas.getContext('2d');
  const hCtx = hCanvas.getContext('2d');
  const eCtx = eCanvas.getContext('2d');
  const rand = createRng(202);

  // Grout background
  cCtx.fillStyle = '#8b7d6b';
  cCtx.fillRect(0, 0, w, h);
  rCtx.fillStyle = '#e0e0e0'; // Matte mortar grout
  rCtx.fillRect(0, 0, w, h);
  hCtx.fillStyle = '#909090'; // Recessed grout
  hCtx.fillRect(0, 0, w, h);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, w, h);

  // Individual ceramic tiles with subtle per-tile shade variation
  const tileW = 32;
  const tileH = 16;
  for (let y = 0; y < h; y += tileH) {
    const offset = ((y / tileH) % 2) * (tileW * 0.5);
    for (let x = -tileW; x < w + tileW; x += tileW) {
      const shade = Math.round((rand() - 0.5) * 16);
      const rCol = Math.min(255, Math.max(0, 198 + shade));
      const gCol = Math.min(255, Math.max(0, 181 + shade));
      const bCol = Math.min(255, Math.max(0, 158 + shade));
      cCtx.fillStyle = `rgb(${rCol},${gCol},${bCol})`;
      cCtx.fillRect(x + offset + 1, y + 1, tileW - 2, tileH - 2);

      // Glazed ceramic tile is slightly smoother than grout
      rCtx.fillStyle = '#989898';
      rCtx.fillRect(x + offset + 1, y + 1, tileW - 2, tileH - 2);
      hCtx.fillStyle = '#dcdcdc';
      hCtx.fillRect(x + offset + 1, y + 1, tileW - 2, tileH - 2);
    }
  }

  paintWeathering(cCtx, w, h, rand, 0.04, 60);

  // Recessed tenant windows with sills, shadows, and rain streaks underneath
  const cols = 4;
  const rows = 4;
  const cellW = w / cols;
  const cellH = h / rows;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const wx = c * cellW + 15;
      const wy = r * cellH + 22;
      const ww = cellW - 30;
      const wh = cellH - 44;

      // Rain grime streak under window sill
      const grimeGrad = cCtx.createLinearGradient(wx, wy + wh + 6, wx, wy + wh + 26);
      grimeGrad.addColorStop(0, 'rgba(30, 26, 22, 0.28)');
      grimeGrad.addColorStop(1, 'rgba(30, 26, 22, 0)');
      cCtx.fillStyle = grimeGrad;
      cCtx.fillRect(wx - 2, wy + wh + 6, ww + 4, 20);

      // Dark aluminum outer frame
      cCtx.fillStyle = '#252930';
      cCtx.fillRect(wx - 5, wy - 5, ww + 10, wh + 10);
      rCtx.fillStyle = '#606060';
      rCtx.fillRect(wx - 5, wy - 5, ww + 10, wh + 10);
      hCtx.fillStyle = '#ffffff';
      hCtx.fillRect(wx - 5, wy - 5, ww + 10, wh + 10);

      // Window glass
      const lit = rand() > 0.35;
      const gGrad = cCtx.createLinearGradient(wx, wy, wx, wy + wh);
      if (lit) {
        gGrad.addColorStop(0, '#6c879e');
        gGrad.addColorStop(1, '#4c657a');
      } else {
        gGrad.addColorStop(0, '#273645');
        gGrad.addColorStop(1, '#192430');
      }
      cCtx.fillStyle = gGrad;
      cCtx.fillRect(wx, wy, ww, wh);

      // Top recess shadow inside window
      cCtx.fillStyle = 'rgba(0,0,0,0.42)';
      cCtx.fillRect(wx, wy, ww, 7);

      // Glossy glass roughness + deeply recessed height
      rCtx.fillStyle = '#181818';
      rCtx.fillRect(wx, wy, ww, wh);
      hCtx.fillStyle = '#202020';
      hCtx.fillRect(wx, wy, ww, wh);

      // Center sash bar
      cCtx.fillStyle = '#252930';
      cCtx.fillRect(wx + ww * 0.48, wy, 4, wh);
      hCtx.fillStyle = '#b0b0b0';
      hCtx.fillRect(wx + ww * 0.48, wy, 4, wh);

      if (lit) {
        eCtx.fillStyle = rand() > 0.42 ? '#ffe0a6' : '#cfeaff';
        eCtx.fillRect(wx + 2, wy + 2, ww * 0.45, wh - 4);
        eCtx.fillRect(wx + ww * 0.53, wy + 2, ww * 0.45, wh - 4);
      }
    }
  }

  const map = new THREE.CanvasTexture(cCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;

  const roughnessMap = new THREE.CanvasTexture(rCanvas);
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping;

  const normalMap = heightCanvasToNormalTexture(hCanvas, 2.6);

  const emissiveMap = new THREE.CanvasTexture(eCanvas);
  emissiveMap.colorSpace = THREE.SRGBColorSpace;
  emissiveMap.wrapS = emissiveMap.wrapT = THREE.RepeatWrapping;

  return { map, roughnessMap, normalMap, emissiveMap };
}

/**
 * 3. Architectural Concrete / Ceramic Tile / Stone / Asphalt / Kawara / Wood PBR Sets
 */
function createTiledSurfaceSet({ baseRgb, groutHex, tileW, tileH, seed, strength = 2.0, repeat = 3, baseRough = 0.78 }) {
  const size = 256;
  const cCanvas = document.createElement('canvas');
  const hCanvas = document.createElement('canvas');
  const rCanvas = document.createElement('canvas');
  [cCanvas, hCanvas, rCanvas].forEach((cv) => {
    cv.width = size;
    cv.height = size;
  });

  const cCtx = cCanvas.getContext('2d');
  const hCtx = hCanvas.getContext('2d');
  const rCtx = rCanvas.getContext('2d');
  const rand = createRng(seed);

  cCtx.fillStyle = groutHex;
  cCtx.fillRect(0, 0, size, size);
  hCtx.fillStyle = '#707070';
  hCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = '#e8e8e8';
  rCtx.fillRect(0, 0, size, size);

  const roughByte = Math.round(baseRough * 255);
  for (let y = 0; y < size; y += tileH) {
    const off = ((y / tileH) % 2) * (tileW * 0.5);
    for (let x = -tileW; x < size + tileW; x += tileW) {
      const d = Math.round((rand() - 0.5) * 14);
      cCtx.fillStyle = `rgb(${baseRgb[0] + d},${baseRgb[1] + d},${baseRgb[2] + d})`;
      cCtx.fillRect(x + off + 1, y + 1, tileW - 2, tileH - 2);
      hCtx.fillStyle = `rgb(${215 + d},${215 + d},${215 + d})`;
      hCtx.fillRect(x + off + 1, y + 1, tileW - 2, tileH - 2);
      const rb = Math.min(255, Math.max(40, roughByte + d));
      rCtx.fillStyle = `rgb(${rb},${rb},${rb})`;
      rCtx.fillRect(x + off + 1, y + 1, tileW - 2, tileH - 2);
    }
  }

  paintWeathering(cCtx, size, size, rand, 0.04, 24);

  const map = new THREE.CanvasTexture(cCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(repeat, repeat);
  map.anisotropy = 4;

  const roughnessMap = new THREE.CanvasTexture(rCanvas);
  roughnessMap.wrapS = roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.repeat.set(repeat, repeat);

  const normalMap = heightCanvasToNormalTexture(hCanvas, strength, repeat, repeat);

  return { map, roughnessMap, normalMap };
}

/**
 * Generates corrugated Japanese Kawara roof tile PBR textures.
 */
function createKawaraRoofSet() {
  const size = 256;
  const cCanvas = document.createElement('canvas');
  const hCanvas = document.createElement('canvas');
  [cCanvas, hCanvas].forEach((cv) => {
    cv.width = size;
    cv.height = size;
  });
  const cCtx = cCanvas.getContext('2d');
  const hCtx = hCanvas.getContext('2d');
  const rand = createRng(505);

  // Horizontal tile courses + sinusoidal vertical corrugation
  for (let y = 0; y < size; y++) {
    const courseFrac = (y % 32) / 32;
    for (let x = 0; x < size; x++) {
      const wave = 0.5 + 0.5 * Math.sin((x / 24) * Math.PI * 2);
      const lapShadow = courseFrac < 0.14 ? 0.55 : 0.85 + courseFrac * 0.15;
      const hVal = Math.round(wave * 170 * lapShadow + 50);
      hCtx.fillStyle = `rgb(${hVal},${hVal},${hVal})`;
      hCtx.fillRect(x, y, 1, 1);

      const cVal = Math.round((34 + wave * 24) * lapShadow);
      cCtx.fillStyle = `rgb(${cVal},${cVal + 3},${cVal + 8})`;
      cCtx.fillRect(x, y, 1, 1);
    }
  }
  paintWeathering(cCtx, size, size, rand, 0.03, 18);

  const map = new THREE.CanvasTexture(cCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(3, 2);
  map.anisotropy = 4;

  const normalMap = heightCanvasToNormalTexture(hCanvas, 3.6, 3, 2);
  return { map, normalMap };
}

/**
 * Generates weathered granular street asphalt PBR textures.
 */
function createAsphaltSet() {
  const size = 256;
  const cCanvas = document.createElement('canvas');
  const hCanvas = document.createElement('canvas');
  [cCanvas, hCanvas].forEach((cv) => {
    cv.width = size;
    cv.height = size;
  });
  const cCtx = cCanvas.getContext('2d');
  const hCtx = hCanvas.getContext('2d');
  const rand = createRng(707);

  cCtx.fillStyle = '#2c313a';
  cCtx.fillRect(0, 0, size, size);
  hCtx.fillStyle = '#808080';
  hCtx.fillRect(0, 0, size, size);

  for (let i = 0; i < 6000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const v = Math.round(32 + rand() * 34);
    cCtx.fillStyle = `rgb(${v},${v + 2},${v + 6})`;
    cCtx.fillRect(x, y, 2, 2);

    const hv = Math.round(70 + rand() * 120);
    hCtx.fillStyle = `rgb(${hv},${hv},${hv})`;
    hCtx.fillRect(x, y, 2, 2);
  }

  const map = new THREE.CanvasTexture(cCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(24, 24);
  map.anisotropy = 4;

  const normalMap = heightCanvasToNormalTexture(hCanvas, 1.4, 24, 24);
  return { map, normalMap };
}

/**
 * Generates a realistic Japanese convenience store tri-color illuminated fascia sign.
 */
function createKonbiniFasciaTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#f5f7fa';
  ctx.fillRect(0, 0, 512, 128);

  // Subtle horizontal panel seam & backlit vignette
  ctx.fillStyle = '#0e9f76';
  ctx.fillRect(0, 12, 512, 26);

  ctx.fillStyle = '#e85d24';
  ctx.fillRect(0, 44, 512, 14);

  ctx.fillStyle = '#1b6dc1';
  ctx.fillRect(0, 92, 512, 22);

  ctx.fillStyle = '#1e293b';
  ctx.font = 'bold 30px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('24H CITY MART', 256, 75);

  // Subtle panel joints
  ctx.strokeStyle = 'rgba(0,0,0,0.12)';
  ctx.lineWidth = 2;
  for (let x = 128; x < 512; x += 128) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 128);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createVerticalSignTexture(bgHex, accentHex, label) {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, 128, 512);

  ctx.strokeStyle = accentHex;
  ctx.lineWidth = 8;
  ctx.strokeRect(8, 8, 112, 496);

  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 46px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const chars = [...label];
  chars.forEach((ch, idx) => {
    ctx.fillText(ch, 64, 90 + idx * 82);
  });

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Shared photorealistic PBR material library for all 5 Japanese city buildings.
 */
export function createCityMaterials() {
  const office = createOfficeFacadeSet();
  const commercial = createCommercialFacadeSet();
  const concrete = createTiledSurfaceSet({
    baseRgb: [178, 182, 188],
    groutHex: '#7d828a',
    tileW: 64,
    tileH: 32,
    seed: 301,
    strength: 1.8,
    repeat: 3,
    baseRough: 0.86,
  });
  const darkStone = createTiledSurfaceSet({
    baseRgb: [62, 68, 77],
    groutHex: '#242830',
    tileW: 64,
    tileH: 32,
    seed: 302,
    strength: 2.2,
    repeat: 3,
    baseRough: 0.52,
  });
  const mansionWall = createTiledSurfaceSet({
    baseRgb: [222, 211, 196],
    groutHex: '#a89c8c',
    tileW: 32,
    tileH: 14,
    seed: 303,
    strength: 2.2,
    repeat: 4,
    baseRough: 0.72,
  });
  const cedar = createTiledSurfaceSet({
    baseRgb: [132, 84, 52],
    groutHex: '#4f301c',
    tileW: 16,
    tileH: 128,
    seed: 304,
    strength: 2.4,
    repeat: 3,
    baseRough: 0.76,
  });
  const kawara = createKawaraRoofSet();
  const asphalt = createAsphaltSet();
  const konbiniSignTex = createKonbiniFasciaTexture();
  const signRedTex = createVerticalSignTexture('#b82424', '#ffd43b', '酒処・喫茶');
  const signBlueTex = createVerticalSignTexture('#165a9c', '#74c0fc', 'ビル総合');

  const materials = {
    officeFacade: new THREE.MeshStandardMaterial({
      name: 'Mat_Office_CurtainWall',
      map: office.map,
      roughnessMap: office.roughnessMap,
      normalMap: office.normalMap,
      normalScale: new THREE.Vector2(1.0, 1.0),
      emissive: new THREE.Color(0xffffff),
      emissiveMap: office.emissiveMap,
      emissiveIntensity: 0.3,
      roughness: 1.0,
      metalness: 0.48,
    }),

    commercialFacade: new THREE.MeshStandardMaterial({
      name: 'Mat_Commercial_Facade',
      map: commercial.map,
      roughnessMap: commercial.roughnessMap,
      normalMap: commercial.normalMap,
      normalScale: new THREE.Vector2(1.1, 1.1),
      emissive: new THREE.Color(0xffffff),
      emissiveMap: commercial.emissiveMap,
      emissiveIntensity: 0.3,
      roughness: 1.0,
      metalness: 0.14,
    }),

    concrete: new THREE.MeshStandardMaterial({
      name: 'Mat_Concrete',
      map: concrete.map,
      roughnessMap: concrete.roughnessMap,
      normalMap: concrete.normalMap,
      normalScale: new THREE.Vector2(0.85, 0.85),
      roughness: 1.0,
      metalness: 0.04,
    }),

    darkStone: new THREE.MeshStandardMaterial({
      name: 'Mat_DarkStone',
      map: darkStone.map,
      roughnessMap: darkStone.roughnessMap,
      normalMap: darkStone.normalMap,
      normalScale: new THREE.Vector2(0.9, 0.9),
      roughness: 1.0,
      metalness: 0.14,
    }),

    mansionWall: new THREE.MeshStandardMaterial({
      name: 'Mat_Mansion_TileWall',
      map: mansionWall.map,
      roughnessMap: mansionWall.roughnessMap,
      normalMap: mansionWall.normalMap,
      normalScale: new THREE.Vector2(0.9, 0.9),
      roughness: 1.0,
      metalness: 0.05,
    }),

    whitePanel: new THREE.MeshStandardMaterial({
      name: 'Mat_WhitePanel',
      map: concrete.map,
      normalMap: concrete.normalMap,
      normalScale: new THREE.Vector2(0.35, 0.35),
      color: 0xf0f2f5,
      roughness: 0.56,
      metalness: 0.06,
    }),

    darkMetal: new THREE.MeshStandardMaterial({
      name: 'Mat_DarkMetal',
      color: 0x262c34,
      roughness: 0.32,
      metalness: 0.82,
    }),

    lightMetal: new THREE.MeshStandardMaterial({
      name: 'Mat_LightMetal',
      color: 0xaeb6c2,
      roughness: 0.36,
      metalness: 0.72,
    }),

    warmGlass: new THREE.MeshStandardMaterial({
      name: 'Mat_WarmWindowGlass',
      color: 0x5c758c,
      emissive: new THREE.Color(0xffd089),
      emissiveIntensity: 0.4,
      roughness: 0.08,
      metalness: 0.45,
    }),

    brightShopGlass: new THREE.MeshStandardMaterial({
      name: 'Mat_BrightShopGlass',
      color: 0x9ec4d9,
      emissive: new THREE.Color(0xeaf6ff),
      emissiveIntensity: 0.65,
      roughness: 0.08,
      metalness: 0.35,
    }),

    frostedGlass: new THREE.MeshStandardMaterial({
      name: 'Mat_FrostedGlass',
      color: 0xb7ccd9,
      roughness: 0.28,
      metalness: 0.15,
      transparent: true,
      opacity: 0.62,
    }),

    konbiniSign: new THREE.MeshStandardMaterial({
      name: 'Mat_Konbini_FasciaSign',
      map: konbiniSignTex,
      emissive: new THREE.Color(0xffffff),
      emissiveMap: konbiniSignTex,
      emissiveIntensity: 0.45,
      roughness: 0.28,
      metalness: 0.05,
    }),

    signRed: new THREE.MeshStandardMaterial({
      name: 'Mat_Sign_Red',
      map: signRedTex,
      emissive: new THREE.Color(0xffffff),
      emissiveMap: signRedTex,
      emissiveIntensity: 0.5,
      roughness: 0.26,
      metalness: 0.06,
    }),

    signBlue: new THREE.MeshStandardMaterial({
      name: 'Mat_Sign_Blue',
      map: signBlueTex,
      emissive: new THREE.Color(0xffffff),
      emissiveMap: signBlueTex,
      emissiveIntensity: 0.5,
      roughness: 0.26,
      metalness: 0.06,
    }),

    cedarWood: new THREE.MeshStandardMaterial({
      name: 'Mat_CedarWood',
      map: cedar.map,
      roughnessMap: cedar.roughnessMap,
      normalMap: cedar.normalMap,
      normalScale: new THREE.Vector2(1.0, 1.0),
      roughness: 1.0,
      metalness: 0.0,
    }),

    darkPlaster: new THREE.MeshStandardMaterial({
      name: 'Mat_DarkPlaster',
      normalMap: concrete.normalMap,
      normalScale: new THREE.Vector2(0.55, 0.55),
      color: 0x333136,
      roughness: 0.9,
      metalness: 0.0,
    }),

    creamPlaster: new THREE.MeshStandardMaterial({
      name: 'Mat_CreamPlaster',
      normalMap: concrete.normalMap,
      normalScale: new THREE.Vector2(0.45, 0.45),
      color: 0xe6dccb,
      roughness: 0.88,
      metalness: 0.0,
    }),

    roofTile: new THREE.MeshStandardMaterial({
      name: 'Mat_KawaraRoof',
      map: kawara.map,
      normalMap: kawara.normalMap,
      normalScale: new THREE.Vector2(1.4, 1.4),
      roughness: 0.42,
      metalness: 0.2,
    }),

    awningRed: new THREE.MeshStandardMaterial({
      name: 'Mat_Awning_Red',
      color: 0x992626,
      roughness: 0.9,
      metalness: 0.0,
    }),

    awningNavy: new THREE.MeshStandardMaterial({
      name: 'Mat_Awning_Navy',
      color: 0x1e3352,
      roughness: 0.9,
      metalness: 0.0,
    }),

    beaconRed: new THREE.MeshStandardMaterial({
      name: 'Mat_BeaconRed',
      color: 0xff3b30,
      emissive: new THREE.Color(0xff2a1f),
      emissiveIntensity: 1.5,
      roughness: 0.22,
      metalness: 0.0,
    }),

    asphalt: new THREE.MeshStandardMaterial({
      name: 'Mat_StreetAsphalt',
      map: asphalt.map,
      normalMap: asphalt.normalMap,
      normalScale: new THREE.Vector2(0.75, 0.75),
      roughness: 0.88,
      metalness: 0.04,
    }),

    goldEmblem: new THREE.MeshStandardMaterial({
      name: 'Mat_GoldEmblem',
      color: 0xe6be56,
      roughness: 0.24,
      metalness: 0.88,
    }),

    redLantern: new THREE.MeshStandardMaterial({
      name: 'Mat_RedLantern',
      color: 0xd92b24,
      emissive: new THREE.Color(0xff4224),
      emissiveIntensity: 1.1,
      roughness: 0.55,
      metalness: 0.0,
    }),

    streetLampGlow: new THREE.MeshStandardMaterial({
      name: 'Mat_StreetLampGlow',
      color: 0xfff8e6,
      emissive: new THREE.Color(0xffe6b3),
      emissiveIntensity: 1.4,
      roughness: 0.2,
      metalness: 0.0,
    }),

    signalGreen: new THREE.MeshStandardMaterial({
      name: 'Mat_SignalGreen',
      color: 0x10b981,
      emissive: new THREE.Color(0x10e89b),
      emissiveIntensity: 1.8,
      roughness: 0.18,
      metalness: 0.1,
    }),

    signalYellow: new THREE.MeshStandardMaterial({
      name: 'Mat_SignalYellow',
      color: 0x453512,
      emissive: new THREE.Color(0xf59e0b),
      emissiveIntensity: 0.15,
      roughness: 0.24,
      metalness: 0.1,
    }),

    signalRed: new THREE.MeshStandardMaterial({
      name: 'Mat_SignalRed',
      color: 0x4a1616,
      emissive: new THREE.Color(0xef4444),
      emissiveIntensity: 0.15,
      roughness: 0.24,
      metalness: 0.1,
    }),

    kobanSign: (() => {
      const cv = document.createElement('canvas');
      cv.width = 512;
      cv.height = 128;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#182b49';
      ctx.fillRect(0, 0, 512, 128);
      ctx.strokeStyle = '#e5be58';
      ctx.lineWidth = 6;
      ctx.strokeRect(8, 8, 496, 112);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 48px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('KOBAN  交番', 256, 66);
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_KobanSign',
        map: tex,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: tex,
        emissiveIntensity: 0.45,
        roughness: 0.3,
        metalness: 0.12,
      });
    })(),

    ramenSign: (() => {
      const cv = document.createElement('canvas');
      cv.width = 512;
      cv.height = 160;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#f5ead6';
      ctx.fillRect(0, 0, 512, 160);
      ctx.strokeStyle = '#8b231e';
      ctx.lineWidth = 10;
      ctx.strokeRect(10, 10, 492, 140);
      ctx.fillStyle = '#1f1a18';
      ctx.font = 'bold 64px serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('中華そば・拉麺', 256, 84);
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_RamenSign',
        map: tex,
        emissive: new THREE.Color(0xfff0d4),
        emissiveMap: tex,
        emissiveIntensity: 0.55,
        roughness: 0.4,
        metalness: 0.04,
      });
    })(),

    parkingSign: (() => {
      const cv = document.createElement('canvas');
      cv.width = 256;
      cv.height = 256;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#1458a8';
      ctx.fillRect(0, 0, 256, 256);
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 14;
      ctx.strokeRect(16, 16, 224, 224);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 148px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('P', 128, 120);
      ctx.fillStyle = '#fde047';
      ctx.font = 'bold 34px sans-serif';
      ctx.fillText('空 24H', 128, 212);
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_ParkingSign',
        map: tex,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: tex,
        emissiveIntensity: 0.65,
        roughness: 0.25,
        metalness: 0.08,
      });
    })(),

    vendingFront: (() => {
      const cv = document.createElement('canvas');
      cv.width = 256;
      cv.height = 512;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#c92a2a';
      ctx.fillRect(0, 0, 256, 512);
      // Lit drink display window
      ctx.fillStyle = '#eaf6ff';
      ctx.fillRect(16, 24, 224, 250);
      const colors = ['#2b8a3e', '#1971c2', '#e8590c', '#f59f00', '#c92a2a', '#6741d9', '#0ca678'];
      for (let row = 0; row < 3; row++) {
        const y = 42 + row * 78;
        ctx.fillStyle = '#cbd5e1';
        ctx.fillRect(20, y + 54, 216, 8);
        for (let col = 0; col < 7; col++) {
          ctx.fillStyle = colors[(row * 3 + col) % colors.length];
          ctx.fillRect(26 + col * 30, y + 6, 20, 46);
          ctx.fillStyle = 'rgba(255,255,255,0.4)';
          ctx.fillRect(28 + col * 30, y + 10, 5, 36);
        }
      }
      // Price & coin panel
      ctx.fillStyle = '#1e293b';
      ctx.fillRect(16, 290, 224, 52);
      ctx.fillStyle = '#38bdf8';
      ctx.fillRect(28, 304, 56, 24);
      // Dispense slot
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(24, 376, 208, 74);
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_VendingFront',
        map: tex,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: tex,
        emissiveIntensity: 0.45,
        roughness: 0.28,
        metalness: 0.2,
      });
    })(),

    busSign: (() => {
      const cv = document.createElement('canvas');
      cv.width = 256;
      cv.height = 256;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#f8fafc';
      ctx.fillRect(0, 0, 256, 256);
      ctx.fillStyle = '#1d4ed8';
      ctx.fillRect(0, 0, 256, 92);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 42px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('BUS', 128, 48);
      ctx.fillStyle = '#0f172a';
      ctx.font = 'bold 34px sans-serif';
      ctx.fillText('駅前中央', 128, 152);
      ctx.fillStyle = '#64748b';
      ctx.font = '24px sans-serif';
      ctx.fillText('のりば 1', 128, 208);
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_BusStopSign',
        map: tex,
        emissive: new THREE.Color(0xffffff),
        emissiveMap: tex,
        emissiveIntensity: 0.3,
        roughness: 0.35,
        metalness: 0.1,
      });
    })(),

    hazardStripe: (() => {
      const cv = document.createElement('canvas');
      cv.width = 256;
      cv.height = 64;
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#eab308';
      ctx.fillRect(0, 0, 256, 64);
      ctx.fillStyle = '#18181b';
      for (let x = -64; x < 320; x += 48) {
        ctx.beginPath();
        ctx.moveTo(x, 64);
        ctx.lineTo(x + 24, 64);
        ctx.lineTo(x + 48, 0);
        ctx.lineTo(x + 24, 0);
        ctx.closePath();
        ctx.fill();
      }
      const tex = new THREE.CanvasTexture(cv);
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
      return new THREE.MeshStandardMaterial({
        name: 'Mat_HazardStripe',
        map: tex,
        roughness: 0.5,
        metalness: 0.1,
      });
    })(),
  };

  /**
   * Adjusts emissive intensities for 'golden' | 'day' | 'night' lighting presets.
   */
  materials.setLightingMood = (mood) => {
    const isNight = mood === 'night';
    const isGolden = mood === 'golden';
    materials.officeFacade.emissiveIntensity = isNight ? 1.25 : isGolden ? 0.48 : 0.14;
    materials.commercialFacade.emissiveIntensity = isNight ? 1.2 : isGolden ? 0.45 : 0.14;
    materials.warmGlass.emissiveIntensity = isNight ? 1.45 : isGolden ? 0.65 : 0.2;
    materials.brightShopGlass.emissiveIntensity = isNight ? 1.5 : isGolden ? 0.85 : 0.45;
    materials.konbiniSign.emissiveIntensity = isNight ? 1.35 : isGolden ? 0.7 : 0.28;
    materials.signRed.emissiveIntensity = isNight ? 1.4 : isGolden ? 0.75 : 0.25;
    materials.signBlue.emissiveIntensity = isNight ? 1.4 : isGolden ? 0.75 : 0.25;
    materials.beaconRed.emissiveIntensity = isNight ? 2.8 : isGolden ? 1.8 : 1.0;
    materials.redLantern.emissiveIntensity = isNight ? 2.2 : isGolden ? 1.2 : 0.4;
    materials.streetLampGlow.emissiveIntensity = isNight ? 2.8 : isGolden ? 1.3 : 0.2;
    materials.kobanSign.emissiveIntensity = isNight ? 1.2 : isGolden ? 0.55 : 0.2;
    materials.ramenSign.emissiveIntensity = isNight ? 1.35 : isGolden ? 0.65 : 0.22;
    materials.parkingSign.emissiveIntensity = isNight ? 1.45 : isGolden ? 0.75 : 0.25;
    materials.vendingFront.emissiveIntensity = isNight ? 1.2 : isGolden ? 0.55 : 0.2;
    materials.busSign.emissiveIntensity = isNight ? 0.95 : isGolden ? 0.35 : 0.1;
  };

  return materials;
}
