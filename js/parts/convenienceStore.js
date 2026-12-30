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
 * 4. コンビニ（路面店舗 / ConvenienceStore）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 10.4m (W) x 4.4m (H) x 7.4m (D)
 */
export function createConvenienceStore(materials) {
  const group = new THREE.Group();
  group.name = 'ConvenienceStore';

  // Main single-story store shell (10.0m x 3.8m x 7.0m)
  addBox(group, 10.0, 3.8, 7.0, 0, 1.9, 0, materials.whitePanel, 'Konbini_MainBody');

  // Dark plinth trim along base
  addBox(group, 10.1, 0.35, 7.1, 0, 0.175, 0, materials.darkStone, 'Konbini_BaseTrim');

  // Iconic glowing tri-color fascia signboard wrapping front (+Z) and corners
  addBox(group, 10.35, 0.95, 0.35, 0, 3.35, 3.6, materials.konbiniSign, 'Konbini_FasciaSign_Front');
  addBox(group, 0.25, 0.95, 7.25, -5.08, 3.35, 0.08, materials.konbiniSign, 'Konbini_FasciaSign_Left');
  addBox(group, 0.25, 0.95, 7.25, 5.08, 3.35, 0.08, materials.konbiniSign, 'Konbini_FasciaSign_Right');

  // Large brightly lit storefront windows (+Z)
  addBox(group, 3.6, 2.35, 0.16, -2.8, 1.48, 3.5, materials.brightShopGlass, 'Konbini_Window_Left');
  addBox(group, 2.6, 2.35, 0.16, 3.2, 1.48, 3.5, materials.brightShopGlass, 'Konbini_Window_Right');

  // Automatic sliding entrance doors (center-right)
  addBox(group, 2.2, 2.35, 0.18, 0.4, 1.48, 3.51, materials.brightShopGlass, 'Konbini_AutoDoors');
  addBox(group, 2.35, 0.12, 0.22, 0.4, 2.66, 3.52, materials.darkMetal, 'Konbini_DoorHeader');
  addBox(group, 0.08, 2.35, 0.22, 0.4, 1.48, 3.53, materials.darkMetal, 'Konbini_DoorCenterFrame');

  // Vertical aluminum mullions
  [-4.6, -1.0, 1.85, 4.5].forEach((mx, idx) => {
    addBox(group, 0.1, 2.4, 0.2, mx, 1.48, 3.52, materials.darkMetal, `Konbini_Mullion_${idx + 1}`);
  });

  // Side street details: Vending machine (自販機) + Trash bin + safety bollards
  addBox(group, 0.95, 1.85, 0.65, -4.3, 0.925, 3.85, materials.whitePanel, 'Konbini_VendingMachine');
  addBox(group, 0.78, 0.92, 0.08, -4.3, 1.25, 4.18, materials.brightShopGlass, 'Konbini_VendingDisplay');
  addBox(group, 0.75, 0.85, 0.5, 4.35, 0.425, 3.8, materials.lightMetal, 'Konbini_TrashBin');

  // Deep overhanging canopy soffit above storefront (casts crisp shadow on glass)
  addBox(group, 10.45, 0.16, 0.95, 0, 2.86, 3.88, materials.darkMetal, 'Konbini_CanopyOverhang');

  // Steel safety bollards along storefront sidewalk
  [-2.6, -0.9, 1.9, 3.3].forEach((bx, idx) => {
    const bol = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 0.72, 10), materials.lightMetal);
    bol.position.set(bx, 0.36, 4.25);
    bol.name = `Konbini_Bollard_${idx + 1}`;
    bol.castShadow = true;
    bol.receiveShadow = true;
    group.add(bol);
  });

  // Rooftop HVAC compressor units
  addBox(group, 1.8, 0.65, 1.2, -2.0, 4.12, -1.4, materials.lightMetal, 'Konbini_RoofHVAC_1');
  addBox(group, 1.4, 0.55, 1.1, 1.6, 4.07, -1.6, materials.lightMetal, 'Konbini_RoofHVAC_2');

  return group;
}
