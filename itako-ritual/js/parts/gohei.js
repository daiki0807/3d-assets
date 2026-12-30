import * as THREE from 'three';

/**
 * Builds a single 4-fold traditional zigzag shide (紙垂) mesh with subtle 3D fold depth.
 * @param {number} sideSign -1 for left (-X), +1 for right (+X)
 * @param {THREE.Material} material
 * @returns {THREE.Mesh}
 */
function createShideMesh(sideSign, material) {
  // 2D silhouette of a 4-tier lightning/zigzag paper shide (in meters, local to attachment point)
  // Coordinates are authored for +X side, then mirrored if sideSign === -1
  const pts = [
    [0.005, 0.0],
    [0.046, -0.006],
    [0.050, -0.052],
    [0.022, -0.049],
    [0.025, -0.088],
    [0.064, -0.095],
    [0.068, -0.146],
    [0.030, -0.142],
    [0.034, -0.184],
    [0.074, -0.192],
    [0.078, -0.252],
    [0.044, -0.249],
    [0.048, -0.282],
    [0.018, -0.278],
    [0.012, -0.214],
    [0.042, -0.218],
    [0.039, -0.172],
    [0.008, -0.168],
    [0.004, -0.114],
    [0.032, -0.118],
    [0.030, -0.074],
    [0.003, -0.070],
  ];

  const shape = new THREE.Shape();
  shape.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) {
    shape.lineTo(pts[i][0], pts[i][1]);
  }
  shape.closePath();

  const extrudeGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.0014,
    bevelEnabled: false,
    curveSegments: 4,
  });

  // Center extrusion in Z and add gentle 3D paper fold wave along Y and X
  extrudeGeo.translate(0, 0, -0.0007);
  const pos = extrudeGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);

    // Alternating fold pleats every ~0.07m vertically + slight outward flare
    const pleat = Math.sin(y * 42.0) * 0.012 * (x / 0.075);
    const flutter = Math.cos(y * 20.0 + x * 18.0) * 0.005;
    const finalX = x * sideSign;
    const finalZ = (z + pleat + flutter) * sideSign;

    pos.setXYZ(i, finalX, y, finalZ);
  }

  // If mirrored in X and Z together (180-deg around Y), winding order stays outward-facing!
  extrudeGeo.computeVertexNormals();

  const mesh = new THREE.Mesh(extrudeGeo, material);
  mesh.name = sideSign < 0 ? 'Gohei_Shide_Left' : 'Gohei_Shide_Right';
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

/**
 * 1. 御幣（ごへい / Gohei）
 * Origin (0, 0, 0): Base (bottom end) of the wooden handle.
 * Total length: 0.45 m (Y: 0.00 -> 0.45 m)
 */
export function createGohei(materials) {
  const group = new THREE.Group();
  group.name = 'Gohei';

  const handleLength = 0.45;

  // Main wooden shaft (檜串): slightly tapered, bottom at y = 0
  const shaftGeo = new THREE.CylinderGeometry(0.006, 0.0085, handleLength, 16);
  shaftGeo.translate(0, handleLength / 2, 0);
  const shaft = new THREE.Mesh(shaftGeo, materials.wood);
  shaft.name = 'Gohei_Handle';
  shaft.castShadow = true;
  shaft.receiveShadow = true;
  group.add(shaft);

  // Subtle chamfered base cap at y = 0
  const baseCapGeo = new THREE.CylinderGeometry(0.0088, 0.0076, 0.008, 16);
  baseCapGeo.translate(0, 0.004, 0);
  const baseCap = new THREE.Mesh(baseCapGeo, materials.wood);
  baseCap.name = 'Gohei_HandleBase';
  group.add(baseCap);

  // Upper split-wood clamp collar holding the paper shide (y = 0.36 ~ 0.448)
  const clampGeo = new THREE.BoxGeometry(0.014, 0.088, 0.011);
  clampGeo.translate(0, 0.404, 0);
  const clamp = new THREE.Mesh(clampGeo, materials.wood);
  clamp.name = 'Gohei_TopClamp';
  clamp.castShadow = true;
  group.add(clamp);

  // Red & Gold Mizuhiki (水引) decorative binding around y = 0.352
  const bindingGeo = new THREE.CylinderGeometry(0.0086, 0.0086, 0.022, 16);
  bindingGeo.translate(0, 0.352, 0);
  const binding = new THREE.Mesh(bindingGeo, materials.redLacquer);
  binding.name = 'Gohei_MizuhikiBinding';
  group.add(binding);

  const goldRingOffsets = [0.343, 0.352, 0.361];
  goldRingOffsets.forEach((yPos, idx) => {
    const ringGeo = new THREE.TorusGeometry(0.0088, 0.0013, 8, 24);
    ringGeo.rotateX(Math.PI / 2);
    ringGeo.translate(0, yPos, 0);
    const ring = new THREE.Mesh(ringGeo, materials.gold);
    ring.name = `Gohei_GoldCord_${idx + 1}`;
    group.add(ring);
  });

  // Left and Right zigzag paper Shide (紙垂) attached near top of shaft
  const shideLeft = createShideMesh(-1, materials.washi);
  shideLeft.position.set(0, 0.432, 0);
  group.add(shideLeft);

  const shideRight = createShideMesh(1, materials.washi);
  shideRight.position.set(0, 0.432, 0);
  group.add(shideRight);

  // Small top folded paper crown (幣の頂部折り返し)
  const crownGeo = new THREE.BoxGeometry(0.024, 0.018, 0.014);
  crownGeo.translate(0, 0.435, 0);
  const crown = new THREE.Mesh(crownGeo, materials.washi);
  crown.name = 'Gohei_PaperCrown';
  group.add(crown);

  return group;
}
