import * as THREE from 'three';

function addBox(parent, w, h, d, x, y, z, mat, name) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  mesh.position.set(x, y, z);
  mesh.name = name;
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}

/**
 * 7. ラーメン屋（路面飲食店 / RamenShop）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 6.2m (W) x 5.0m (H) x 6.6m (D)
 */
export function createRamenShop(materials) {
  const group = new THREE.Group();
  group.name = 'RamenShop';

  // Ground stone plinth
  addBox(group, 6.1, 0.18, 6.1, 0, 0.09, 0, materials.darkStone, 'Ramen_Plinth');

  // Main dark plaster & cedar timber structure
  addBox(group, 5.8, 3.6, 5.8, 0, 1.98, 0, materials.darkPlaster, 'Ramen_MainBody');

  // Cedar wood lower wainscoting & vertical slats across front
  addBox(group, 5.88, 1.15, 0.12, 0, 0.75, 2.9, materials.cedarWood, 'Ramen_WoodBase');
  for (let i = -5; i <= 5; i++) {
    if (i >= -1 && i <= 2) continue; // leave opening for sliding door
    addBox(group, 0.09, 2.35, 0.12, i * 0.48, 2.0, 2.94, materials.cedarWood, `Ramen_WoodSlat_${i + 6}`);
  }

  // Warm glowing interior window & sliding wooden entrance door
  addBox(group, 2.2, 1.5, 0.15, -1.5, 2.05, 2.88, materials.warmGlass, 'Ramen_Window');
  addBox(group, 1.6, 2.25, 0.16, 0.75, 1.3, 2.89, materials.cedarWood, 'Ramen_SlidingDoor');
  addBox(group, 1.15, 1.25, 0.18, 0.75, 1.62, 2.9, materials.warmGlass, 'Ramen_DoorGlass');

  // Sloped corrugated kawara eave overhang
  const eave = addBox(group, 6.2, 0.18, 1.3, 0, 3.15, 3.35, materials.roofTile, 'Ramen_FrontEave');
  eave.rotation.x = 0.25;

  // Red cloth Noren (のれん) hanging over entrance
  [0.15, 0.75, 1.35].forEach((nx, idx) => {
    addBox(group, 0.52, 0.76, 0.05, nx, 2.52, 3.42, materials.awningRed, `Ramen_Noren_${idx + 1}`);
  });

  // Glowing Red Lanterns (赤提灯 / Aka-chochin)
  [-2.35, 2.35].forEach((lx, idx) => {
    const lantern = new THREE.Mesh(new THREE.SphereGeometry(0.24, 14, 12), materials.redLantern);
    lantern.scale.set(0.85, 1.45, 0.85);
    lantern.position.set(lx, 2.48, 3.42);
    lantern.name = `Ramen_RedLantern_${idx + 1}`;
    group.add(lantern);
    addBox(group, 0.16, 0.06, 0.16, lx, 2.82, 3.42, materials.darkMetal, `Ramen_LanternCapTop_${idx + 1}`);
    addBox(group, 0.16, 0.06, 0.16, lx, 2.14, 3.42, materials.darkMetal, `Ramen_LanternCapBot_${idx + 1}`);
  });

  // Illuminated Wooden Fascia Signboard ("中華そば・拉麺")
  addBox(group, 4.4, 0.95, 0.22, 0, 4.18, 2.96, materials.ramenSign, 'Ramen_FasciaSign');

  // Roof parapet & kitchen exhaust vent duct (ダクト)
  addBox(group, 6.0, 0.55, 6.0, 0, 4.02, 0, materials.concrete, 'Ramen_RoofParapet');
  const ductVert = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 1.45, 12), materials.lightMetal);
  ductVert.position.set(-1.9, 4.65, -1.6);
  ductVert.name = 'Ramen_ExhaustDuct';
  ductVert.castShadow = true;
  group.add(ductVert);
  addBox(group, 0.72, 0.55, 0.72, -1.9, 5.25, -1.6, materials.lightMetal, 'Ramen_ExhaustHood');

  // Sidewalk A-frame wooden menu stand
  addBox(group, 0.65, 1.0, 0.08, -2.2, 0.52, 3.55, materials.cedarWood, 'Ramen_MenuStand');
  addBox(group, 0.52, 0.76, 0.09, -2.2, 0.56, 3.56, materials.creamPlaster, 'Ramen_MenuBoard');

  return group;
}
