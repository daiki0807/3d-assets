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
 * 1. オフィスビル（高層ガラスカーテンウォール / OfficeTower）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 12.0m (W) x 31.5m (H incl. antenna) x 10.6m (D)
 */
export function createOfficeTower(materials) {
  const group = new THREE.Group();
  group.name = 'OfficeTower';

  // 1F Stone Lobby Base (H: 4.0m)
  addBox(group, 12.0, 4.0, 10.0, 0, 2.0, 0, materials.darkStone, 'Office_LobbyBase');

  // Recessed glowing glass entrance on +Z
  addBox(group, 5.2, 3.1, 0.3, 0, 1.55, 4.92, materials.warmGlass, 'Office_EntranceGlass');
  // Entrance canopy & pillars
  addBox(group, 6.2, 0.32, 1.6, 0, 3.35, 5.55, materials.darkMetal, 'Office_EntranceCanopy');
  addBox(group, 0.28, 3.2, 0.28, -2.7, 1.6, 6.1, materials.darkMetal, 'Office_CanopyPillar_L');
  addBox(group, 0.28, 3.2, 0.28, 2.7, 1.6, 6.1, materials.darkMetal, 'Office_CanopyPillar_R');

  // Main Glass Tower Body (2F - 8F, H: 22.0m -> y = 4.0 to 26.0)
  const towerH = 22.0;
  const towerMat = materials.officeFacade;
  const sideMat = materials.officeFacade;
  const bodyGeo = new THREE.BoxGeometry(11.6, towerH, 9.6);
  const body = new THREE.Mesh(bodyGeo, [
    sideMat,
    sideMat,
    materials.concrete,
    materials.concrete,
    towerMat,
    towerMat,
  ]);
  body.position.set(0, 4.0 + towerH / 2, 0);
  body.name = 'Office_TowerBody';
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  // Corner vertical concrete fins for architectural depth
  const corners = [
    [-5.85, -4.85],
    [5.85, -4.85],
    [-5.85, 4.85],
    [5.85, 4.85],
  ];
  corners.forEach(([cx, cz], idx) => {
    addBox(group, 0.45, towerH + 0.6, 0.45, cx, 4.0 + towerH / 2, cz, materials.concrete, `Office_CornerFin_${idx + 1}`);
  });

  // Projecting horizontal floor spandrel ledges that cast crisp downward shadows across glass
  for (let f = 1; f <= 7; f++) {
    const yLedge = 4.0 + f * (towerH / 8);
    addBox(group, 11.9, 0.22, 9.9, 0, yLedge, 0, materials.concrete, `Office_FloorLedge_${f}`);
  }

  // Ground stone plinth step for grounded contact shadow
  addBox(group, 12.5, 0.18, 10.6, 0, 0.09, 0.15, materials.darkStone, 'Office_GroundPlinth');

  // Rooftop Parapet (y = 26.0 to 27.1)
  addBox(group, 12.1, 1.1, 0.4, 0, 26.55, 4.85, materials.concrete, 'Office_Parapet_Front');
  addBox(group, 12.1, 1.1, 0.4, 0, 26.55, -4.85, materials.concrete, 'Office_Parapet_Back');
  addBox(group, 0.4, 1.1, 9.7, -5.85, 26.55, 0, materials.concrete, 'Office_Parapet_Left');
  addBox(group, 0.4, 1.1, 9.7, 5.85, 26.55, 0, materials.concrete, 'Office_Parapet_Right');

  // Mechanical Penthouse & HVAC Chiller Units on roof
  addBox(group, 4.6, 2.6, 4.0, -1.8, 27.3, -1.0, materials.concrete, 'Office_Penthouse');
  addBox(group, 2.2, 1.3, 1.8, 2.8, 26.65, -1.5, materials.lightMetal, 'Office_HVAC_1');
  addBox(group, 2.2, 1.3, 1.8, 2.8, 26.65, 1.0, materials.lightMetal, 'Office_HVAC_2');

  // Slim rooftop radio antenna + red aviation beacon
  const mastGeo = new THREE.CylinderGeometry(0.06, 0.14, 3.2, 10);
  const mast = new THREE.Mesh(mastGeo, materials.lightMetal);
  mast.position.set(-1.8, 30.2, -1.0);
  mast.name = 'Office_RoofAntenna';
  group.add(mast);

  const beaconGeo = new THREE.SphereGeometry(0.16, 12, 10);
  const beacon = new THREE.Mesh(beaconGeo, materials.beaconRed);
  beacon.position.set(-1.8, 31.85, -1.0);
  beacon.name = 'Office_AviationBeacon';
  group.add(beacon);

  return group;
}
