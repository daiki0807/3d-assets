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
 * 3. マンション（現代集合住宅 / ApartmentBuilding）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 14.2m (W) x 17.2m (H) x 10.2m (D)
 */
export function createApartmentBuilding(materials) {
  const group = new THREE.Group();
  group.name = 'ApartmentBuilding';

  const width = 14.0;
  const depth = 8.8;
  const floorH = 3.0;
  const floors = 5; // 1F lobby/units + 2F-5F balconies -> 15.0m main roof

  // Main residential body
  addBox(group, width, floorH * floors, depth, 0, (floorH * floors) / 2, -0.4, materials.mansionWall, 'Mansion_MainBody');

  // 1F Covered Entrance Porch on center-front (+Z)
  addBox(group, 4.4, 3.0, 1.5, 0, 1.5, 4.4, materials.darkStone, 'Mansion_EntranceFrame');
  addBox(group, 3.2, 2.4, 0.2, 0, 1.25, 5.1, materials.warmGlass, 'Mansion_LobbyGlass');
  addBox(group, 4.8, 0.26, 2.0, 0, 3.05, 4.65, materials.concrete, 'Mansion_EntranceCanopy');

  // 1F side ground-floor windows
  [-4.6, 4.6].forEach((xPos, idx) => {
    addBox(group, 2.6, 1.7, 0.16, xPos, 1.55, 4.02, materials.warmGlass, `Mansion_1FWindow_${idx + 1}`);
  });

  // Balconies on 2F - 5F (3 units per floor across X)
  const unitXs = [-4.4, 0.0, 4.4];
  for (let f = 1; f < floors; f++) {
    const floorY = f * floorH;

    // Continuous balcony slab
    addBox(group, width + 0.2, 0.22, 1.4, 0, floorY + 0.11, 4.65, materials.concrete, `Mansion_BalconySlab_${f + 1}F`);

    // Frosted glass & metal handrail along balcony front
    addBox(group, width + 0.1, 1.05, 0.08, 0, floorY + 0.72, 5.3, materials.frostedGlass, `Mansion_BalconyGlass_${f + 1}F`);
    addBox(group, width + 0.2, 0.08, 0.12, 0, floorY + 1.26, 5.3, materials.darkMetal, `Mansion_BalconyRail_${f + 1}F`);

    // Privacy partition panels between apartment units
    [-2.2, 2.2].forEach((px, pIdx) => {
      addBox(group, 0.1, 2.4, 1.25, px, floorY + 1.35, 4.62, materials.concrete, `Mansion_Divider_${f + 1}F_${pIdx + 1}`);
    });

    // Sliding patio glass doors for each unit
    unitXs.forEach((ux, uIdx) => {
      addBox(group, 2.9, 2.15, 0.15, ux, floorY + 1.25, 4.02, materials.warmGlass, `Mansion_Door_${f + 1}F_${uIdx + 1}`);
      addBox(group, 0.08, 2.15, 0.18, ux, floorY + 1.25, 4.03, materials.darkMetal, `Mansion_DoorMullion_${f + 1}F_${uIdx + 1}`);
    });
  }

  // Rooftop Parapet & Elevator Machine Room (塔屋)
  const roofY = floorH * floors;
  addBox(group, width + 0.2, 0.9, 0.35, 0, roofY + 0.45, 3.9, materials.concrete, 'Mansion_Parapet_F');
  addBox(group, width + 0.2, 0.9, 0.35, 0, roofY + 0.45, -4.65, materials.concrete, 'Mansion_Parapet_B');
  addBox(group, 0.35, 0.9, depth + 0.1, -6.95, roofY + 0.45, -0.4, materials.concrete, 'Mansion_Parapet_L');
  addBox(group, 0.35, 0.9, depth + 0.1, 6.95, roofY + 0.45, -0.4, materials.concrete, 'Mansion_Parapet_R');

  addBox(group, 3.6, 2.2, 3.2, 0, roofY + 1.1, -1.6, materials.mansionWall, 'Mansion_ElevatorPenthouse');
  addBox(group, 3.8, 0.2, 3.4, 0, roofY + 2.25, -1.6, materials.concrete, 'Mansion_PenthouseRoof');

  return group;
}
