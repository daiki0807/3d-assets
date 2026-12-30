import * as THREE from 'three';

function addBox(parent, w, h, d, x, y, z, mat, name) {
  const geo = new THREE.BoxGeometry(w, h, d);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(x, y, z);
  mesh.name = name;
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}

/**
 * 5. 町家・カフェ店舗（2階建て低層店舗 / TownhouseShop）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 7.0m (W) x 8.0m (H) x 8.8m (D)
 */
export function createTownhouseShop(materials) {
  const group = new THREE.Group();
  group.name = 'TownhouseShop';

  // 1F Dark Plaster Cafe/Shop Base (6.4m x 3.2m x 7.8m)
  addBox(group, 6.4, 3.2, 7.8, 0, 1.6, 0, materials.darkPlaster, 'Townhouse_1FBody');

  // 2F Warm Cream Plaster Body (6.4m x 2.8m x 7.8m -> y = 3.2 to 6.0)
  addBox(group, 6.4, 2.8, 7.8, 0, 4.6, 0, materials.creamPlaster, 'Townhouse_2FBody');

  // Exposed cedar timber corner posts & mid-beam
  addBox(group, 6.56, 0.24, 7.96, 0, 3.22, 0, materials.cedarWood, 'Townhouse_MidBeam');
  [-3.18, 3.18].forEach((xPos, idx) => {
    addBox(group, 0.22, 6.0, 0.22, xPos, 3.0, 3.88, materials.cedarWood, `Townhouse_FrontPost_${idx + 1}`);
  });

  // 1F Warm glowing cafe display window & wooden entrance door (+Z)
  addBox(group, 3.2, 2.0, 0.16, -1.1, 1.25, 3.9, materials.warmGlass, 'Townhouse_CafeWindow');
  addBox(group, 1.35, 2.25, 0.18, 1.8, 1.125, 3.9, materials.cedarWood, 'Townhouse_EntranceDoor');
  addBox(group, 0.72, 1.0, 0.2, 1.8, 1.48, 3.92, materials.warmGlass, 'Townhouse_DoorGlass');

  // Lower 1F pitched eaves (庇 / hisashi) & navy fabric shop awning
  const eave = addBox(group, 6.8, 0.16, 1.15, 0, 3.0, 4.3, materials.roofTile, 'Townhouse_1FEave');
  eave.rotation.x = 0.24;

  // Traditional navy noren / fabric curtain panels under eaves
  [-1.9, -1.1, -0.3].forEach((nx, idx) => {
    addBox(group, 0.68, 0.72, 0.05, nx, 2.52, 4.45, materials.awningNavy, `Townhouse_Noren_${idx + 1}`);
  });

  // Warm glowing hanging paper lantern (提灯) beside entrance
  const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 10), materials.warmGlass);
  lantern.scale.set(0.85, 1.35, 0.85);
  lantern.position.set(2.75, 2.38, 4.32);
  lantern.name = 'Townhouse_Lantern';
  group.add(lantern);

  // Ground stone entrance threshold step
  addBox(group, 1.75, 0.14, 0.55, 1.8, 0.07, 4.18, materials.darkStone, 'Townhouse_StoneStep');

  // 2F Japanese wooden lattice window (格子窓 / koshi)
  addBox(group, 4.2, 1.5, 0.16, 0, 4.65, 3.9, materials.warmGlass, 'Townhouse_2FWindow');
  for (let i = -7; i <= 7; i++) {
    addBox(group, 0.07, 1.56, 0.12, i * 0.28, 4.65, 4.02, materials.cedarWood, `Townhouse_LatticeBar_${i + 8}`);
  }
  addBox(group, 4.35, 0.1, 0.16, 0, 5.42, 4.02, materials.cedarWood, 'Townhouse_LatticeTop');
  addBox(group, 4.35, 0.1, 0.16, 0, 3.88, 4.02, materials.cedarWood, 'Townhouse_LatticeBottom');

  // Pitched Kawara Roof (切妻屋根: front & back slopes + ridge beam)
  const roofWidth = 7.1;
  const slopeLen = 5.1;
  const slopeAngle = 0.42; // ~24 degrees

  const frontSlope = addBox(group, roofWidth, 0.22, slopeLen, 0, 6.88, 2.2, materials.roofTile, 'Townhouse_RoofFront');
  frontSlope.rotation.x = slopeAngle;

  const backSlope = addBox(group, roofWidth, 0.22, slopeLen, 0, 6.88, -2.2, materials.roofTile, 'Townhouse_RoofBack');
  backSlope.rotation.x = -slopeAngle;

  // Roof ridge cap (棟瓦)
  addBox(group, roofWidth + 0.1, 0.34, 0.42, 0, 7.95, 0, materials.roofTile, 'Townhouse_RoofRidge');

  // Gable end triangular fill walls on -X and +X
  const gableShape = new THREE.Shape();
  gableShape.moveTo(-3.9, 0);
  gableShape.lineTo(3.9, 0);
  gableShape.lineTo(0, 1.85);
  gableShape.closePath();
  const gableGeo = new THREE.ExtrudeGeometry(gableShape, { depth: 6.38, bevelEnabled: false });
  gableGeo.rotateY(Math.PI / 2);
  gableGeo.translate(-3.19, 6.0, 0);
  const gable = new THREE.Mesh(gableGeo, materials.creamPlaster);
  gable.name = 'Townhouse_GableWalls';
  gable.castShadow = true;
  gable.receiveShadow = true;
  group.add(gable);

  return group;
}
