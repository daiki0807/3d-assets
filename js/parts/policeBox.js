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
 * 6. 交番（駅前交番 / PoliceBox）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 5.2m (W) x 4.4m (H) x 4.6m (D)
 */
export function createPoliceBox(materials) {
  const group = new THREE.Group();
  group.name = 'PoliceBox';

  // Stone foundation plinth
  addBox(group, 5.1, 0.22, 4.3, 0, 0.11, 0, materials.darkStone, 'Koban_Plinth');

  // Main white architectural tile box
  addBox(group, 4.8, 3.3, 4.0, 0, 1.87, 0, materials.whitePanel, 'Koban_MainBody');

  // Dark slate corner accent pilasters
  [-2.38, 2.38].forEach((x, idx) => {
    addBox(group, 0.28, 3.35, 0.32, x, 1.89, 1.95, materials.darkStone, `Koban_Pilaster_${idx + 1}`);
  });

  // Recessed reception glass window & glass entrance door (+Z)
  addBox(group, 2.2, 1.8, 0.18, -0.95, 1.7, 1.98, materials.brightShopGlass, 'Koban_OfficeWindow');
  addBox(group, 2.32, 0.12, 0.26, -0.95, 0.78, 2.02, materials.darkMetal, 'Koban_WindowSill');
  addBox(group, 1.2, 2.35, 0.18, 1.15, 1.38, 1.98, materials.brightShopGlass, 'Koban_EntryDoor');
  addBox(group, 1.32, 0.1, 0.24, 1.15, 2.58, 2.0, materials.darkMetal, 'Koban_DoorFrame');

  // Overhanging deep flat roof canopy (casts crisp shadow on facade)
  addBox(group, 5.3, 0.36, 4.7, 0, 3.68, 0.25, materials.darkStone, 'Koban_RoofSlab');
  addBox(group, 5.42, 0.12, 4.82, 0, 3.9, 0.25, materials.concrete, 'Koban_RoofCap');

  // Illuminated "KOBAN 交番" fascia signboard
  addBox(group, 3.1, 0.62, 0.18, 0, 3.68, 2.62, materials.kobanSign, 'Koban_Signboard');

  // Gold police crest emblem above entrance
  const crest = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.08, 16), materials.goldEmblem);
  crest.rotation.x = Math.PI / 2;
  crest.position.set(0, 2.95, 2.05);
  crest.name = 'Koban_GoldCrest';
  group.add(crest);

  // Iconic glowing red police globe lamp (赤色灯) mounted beside door
  addBox(group, 0.14, 0.14, 0.26, 2.05, 2.75, 2.1, materials.darkMetal, 'Koban_LampBracket');
  const redGlobe = new THREE.Mesh(new THREE.SphereGeometry(0.17, 16, 12), materials.beaconRed);
  redGlobe.position.set(2.05, 2.92, 2.24);
  redGlobe.name = 'Koban_RedGlobeLamp';
  group.add(redGlobe);

  // Community bulletin board on left side wall
  addBox(group, 1.15, 0.85, 0.1, -1.65, 1.5, 2.08, materials.darkMetal, 'Koban_BulletinFrame');
  addBox(group, 1.0, 0.72, 0.05, -1.65, 1.5, 2.12, materials.creamPlaster, 'Koban_BulletinBoard');

  // Rooftop AC unit
  addBox(group, 1.1, 0.55, 0.75, -1.2, 4.18, -0.8, materials.lightMetal, 'Koban_RoofAC');

  return group;
}
