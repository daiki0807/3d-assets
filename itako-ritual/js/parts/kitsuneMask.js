import * as THREE from 'three';

/**
 * Evaluates a point on the sculpted Kitsune Mask surface in meters.
 * Target width: 0.18 m (halfWidth max = 0.09 m).
 * @param {number} u Normalized horizontal coordinate in [-1, 1]
 * @param {number} v Normalized vertical coordinate in [-1, 1] (bottom chin = -1, top forehead = +1)
 */
function evalMaskSurface(u, v) {
  // Mask silhouette contour: broad upper cheeks tapering to a pointed fox chin
  let halfWidth;
  if (v >= 0) {
    // Forehead rounding from max width 0.090m at v=0..0.25 down to 0.056m at top
    halfWidth = 0.090 * (1.0 - 0.38 * Math.pow(v, 2.2));
  } else {
    // Lower cheeks tapering smoothly to a slender fox muzzle/chin (0.016m at v=-1)
    const t = -v; // 0 -> 1
    halfWidth = 0.090 * (1.0 - 0.82 * Math.pow(t, 1.35));
  }

  // Slight circular rounding of the outer boundary so corners aren't boxy
  const edgeRound = Math.sqrt(Math.max(0.0001, 1.0 - 0.18 * u * u * v * v));
  const x = u * halfWidth * edgeRound;

  // Vertical span: ~0.185 m for the face plate (ears add extra height above)
  const yCenterOffset = 0.004;
  const yHalf = 0.094;
  const y = v * yHalf * (1.0 - 0.12 * u * u) + yCenterOffset;

  // Sculpted Z depth (facing +Z):
  // 1. Base concave mask curvature wrapping slightly around forehead/face
  const wrapBack = -0.026 * (u * u) - 0.014 * (v * v);

  // 2. Central fox snout ridge projecting forward (+Z)
  const snoutV = (v + 0.36) / 0.55;
  const snoutU = u / 0.52;
  const snoutBump = 0.068 * Math.exp(-(snoutU * snoutU * 1.4 + snoutV * snoutV * 1.35));

  // 3. Sharp bridge of the nose connecting forehead to snout tip
  const bridgeV = (v + 0.02) / 0.65;
  const bridgeU = u / 0.24;
  const noseBridge = 0.022 * Math.exp(-(bridgeU * bridgeU * 1.8 + bridgeV * bridgeV * 1.2));

  // 4. Cheekbone fullness
  const cheekL = Math.exp(-(((u + 0.48) / 0.32) ** 2 + ((v - 0.08) / 0.35) ** 2));
  const cheekR = Math.exp(-(((u - 0.48) / 0.32) ** 2 + ((v - 0.08) / 0.35) ** 2));
  const cheekbones = 0.014 * (cheekL + cheekR);

  // 5. Subtle brow ridge
  const brow = 0.008 * Math.exp(-(((v - 0.50) / 0.28) ** 2 + (u / 0.72) ** 2));

  const z = wrapBack + snoutBump + noseBridge + cheekbones + brow;
  return { x, y, z };
}

/**
 * Builds the sculpted front & back thin-shell Kitsune mask geometry.
 * Ensures the center of the BACK surface sits strictly at (0, 0, 0).
 */
function createMaskShellGeometry(segU = 40, segV = 40, thickness = 0.004) {
  // Compute center z offset so the BACK surface center (u=0, v=0) is at z = 0
  const centerFront = evalMaskSurface(0, 0);
  const zShift = -(centerFront.z - thickness);

  const cols = segU + 1;
  const rows = segV + 1;
  const vertCountPerSide = cols * rows;

  const positions = [];
  const uvs = [];
  const indicesFront = [];
  const indicesBack = [];

  // Front surface vertices (0 .. vertCountPerSide - 1)
  for (let iv = 0; iv <= segV; iv++) {
    const vNorm = iv / segV; // 0 (bottom) -> 1 (top)
    const v = vNorm * 2 - 1;
    for (let iu = 0; iu <= segU; iu++) {
      const uNorm = iu / segU; // 0 (left) -> 1 (right)
      const u = uNorm * 2 - 1;
      const p = evalMaskSurface(u, v);
      positions.push(p.x, p.y, p.z + zShift);
      // Canvas texture has v=0 at top, Three.js CanvasTexture flipY=true maps uv.y=1 to top
      uvs.push(uNorm, vNorm);
    }
  }

  // Back surface vertices (vertCountPerSide .. 2*vertCountPerSide - 1)
  for (let iv = 0; iv <= segV; iv++) {
    const vNorm = iv / segV;
    const v = vNorm * 2 - 1;
    for (let iu = 0; iu <= segU; iu++) {
      const uNorm = iu / segU;
      const u = uNorm * 2 - 1;
      const p = evalMaskSurface(u, v);
      positions.push(p.x, p.y, p.z + zShift - thickness);
      uvs.push(uNorm, vNorm);
    }
  }

  // Front triangles (+Z facing)
  for (let iv = 0; iv < segV; iv++) {
    for (let iu = 0; iu < segU; iu++) {
      const a = iv * cols + iu;
      const b = a + 1;
      const c = a + cols;
      const d = c + 1;
      indicesFront.push(a, b, d, a, d, c);
    }
  }

  // Back triangles (-Z facing, reversed winding)
  const off = vertCountPerSide;
  for (let iv = 0; iv < segV; iv++) {
    for (let iu = 0; iu < segU; iu++) {
      const a = off + iv * cols + iu;
      const b = a + 1;
      const c = a + cols;
      const d = c + 1;
      indicesBack.push(a, d, b, a, c, d);
    }
  }

  // Stitch outer perimeter rim between front and back
  const stitchEdge = (f1, f2) => {
    const b1 = f1 + off;
    const b2 = f2 + off;
    indicesBack.push(f1, b1, b2, f1, b2, f2);
  };
  // Bottom edge
  for (let iu = 0; iu < segU; iu++) stitchEdge(iu + 1, iu);
  // Top edge
  for (let iu = 0; iu < segU; iu++) stitchEdge(segV * cols + iu, segV * cols + iu + 1);
  // Left edge
  for (let iv = 0; iv < segV; iv++) stitchEdge(iv * cols, (iv + 1) * cols);
  // Right edge
  for (let iv = 0; iv < segV; iv++) stitchEdge((iv + 1) * cols + segU, iv * cols + segU);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex([...indicesFront, ...indicesBack]);

  // Material group 0: Painted front face; Material group 1: White back & rim
  geo.addGroup(0, indicesFront.length, 0);
  geo.addGroup(indicesFront.length, indicesBack.length, 1);

  geo.computeVertexNormals();
  return { geo, zShift };
}

/**
 * Builds a single pointed fox ear (white outer shell + vermilion red inner recess).
 */
function createFoxEar(sideSign, materials) {
  const earGroup = new THREE.Group();
  earGroup.name = sideSign < 0 ? 'KitsuneMask_Ear_Left' : 'KitsuneMask_Ear_Right';

  // Outer white pointed ear
  const outerGeo = new THREE.ConeGeometry(0.024, 0.072, 4);
  outerGeo.scale(1.0, 1.0, 0.55);
  outerGeo.rotateY(Math.PI / 4);
  outerGeo.translate(0, 0.036, 0);
  const outer = new THREE.Mesh(outerGeo, materials.kitsuneMaskWhite);
  outer.name = `${earGroup.name}_Outer`;
  outer.castShadow = true;
  earGroup.add(outer);

  // Inner vermilion red ear triangle
  const innerGeo = new THREE.ConeGeometry(0.015, 0.052, 4);
  innerGeo.scale(1.0, 1.0, 0.35);
  innerGeo.rotateY(Math.PI / 4);
  innerGeo.translate(0, 0.030, 0.0055);
  const inner = new THREE.Mesh(innerGeo, materials.redLacquer);
  inner.name = `${earGroup.name}_Inner`;
  earGroup.add(inner);

  return earGroup;
}

/**
 * 3. 狐面（きつねめん / Kitsune Mask）
 * Origin (0, 0, 0): Center of the BACK surface (concave inner side).
 * Width: 0.18 m, Height (with ears): ~0.24 m, Depth: ~0.09 m
 */
export function createKitsuneMask(materials) {
  const group = new THREE.Group();
  group.name = 'KitsuneMask';

  const { geo, zShift } = createMaskShellGeometry(40, 40, 0.004);
  const faceMesh = new THREE.Mesh(geo, [materials.kitsuneMaskFace, materials.kitsuneMaskWhite]);
  faceMesh.name = 'KitsuneMask_Face';
  faceMesh.castShadow = true;
  faceMesh.receiveShadow = true;
  group.add(faceMesh);

  // Left & right fox ears perched on upper forehead
  const earAnchor = evalMaskSurface(0.62, 0.84);
  [-1, 1].forEach((sideSign) => {
    const ear = createFoxEar(sideSign, materials);
    ear.position.set(sideSign * Math.abs(earAnchor.x), earAnchor.y - 0.008, earAnchor.z + zShift - 0.003);
    ear.rotation.z = -sideSign * 0.24;
    ear.rotation.x = 0.08;
    ear.rotation.y = sideSign * 0.18;
    group.add(ear);
  });

  // Subtle red lacquer cord eyelets on left & right temples (for headband/string)
  const templeAnchor = evalMaskSurface(0.98, 0.18);
  [-1, 1].forEach((sideSign) => {
    const eyeletGeo = new THREE.TorusGeometry(0.0055, 0.0016, 8, 16);
    eyeletGeo.rotateY(Math.PI / 2);
    const eyelet = new THREE.Mesh(eyeletGeo, materials.redLacquer);
    eyelet.name = sideSign < 0 ? 'KitsuneMask_CordMount_Left' : 'KitsuneMask_CordMount_Right';
    eyelet.position.set(sideSign * (Math.abs(templeAnchor.x) + 0.001), templeAnchor.y, templeAnchor.z + zShift - 0.004);
    group.add(eyelet);
  });

  return group;
}
