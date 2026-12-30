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
 * 2. 雑居ビル（商業テナントビル / CommercialBuilding）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 9.2m (W incl. side signs) x 18.2m (H) x 8.8m (D)
 */
export function createCommercialBuilding(materials) {
  const group = new THREE.Group();
  group.name = 'CommercialBuilding';

  // 1F Commercial Shopfront Base (H: 3.6m)
  addBox(group, 8.0, 3.6, 8.0, 0, 1.8, 0, materials.darkStone, 'Commercial_1FBase');

  // 1F Shopfront glass & red awning (+Z)
  addBox(group, 4.6, 2.5, 0.2, -1.0, 1.35, 3.98, materials.warmGlass, 'Commercial_ShopWindow');
  // Entrance door on right side
  addBox(group, 1.6, 2.5, 0.2, 2.5, 1.35, 3.98, materials.darkMetal, 'Commercial_TenantEntry');

  // Slanted storefront awning
  const awning = addBox(group, 5.2, 0.16, 1.25, -1.0, 2.95, 4.45, materials.awningRed, 'Commercial_Awning');
  awning.rotation.x = 0.28;

  // Upper Tenant Floors (2F - 5F, H: 12.4m -> y = 3.6 to 16.0)
  const upperH = 12.4;
  const upperGeo = new THREE.BoxGeometry(8.0, upperH, 8.0);
  const upper = new THREE.Mesh(upperGeo, [
    materials.commercialFacade,
    materials.commercialFacade,
    materials.concrete,
    materials.concrete,
    materials.commercialFacade,
    materials.commercialFacade,
  ]);
  upper.position.set(0, 3.6 + upperH / 2, 0);
  upper.name = 'Commercial_UpperFloors';
  upper.castShadow = true;
  upper.receiveShadow = true;
  group.add(upper);

  // Horizontal concrete floor ledges on front (+Z) for Japanese zakkyo look
  [6.7, 9.8, 12.9, 16.0].forEach((yPos, idx) => {
    addBox(group, 8.24, 0.28, 0.42, 0, yPos, 4.08, materials.concrete, `Commercial_Ledge_${idx + 1}`);
  });

  // Exterior wall-mounted AC outdoor units (室外機) & vertical rain pipe for authentic downtown realism
  [7.15, 10.25, 13.35].forEach((yPos, idx) => {
    addBox(group, 0.82, 0.62, 0.36, -2.9, yPos, 4.18, materials.lightMetal, `Commercial_WallAC_${idx + 1}`);
    addBox(group, 0.36, 0.36, 0.04, -2.75, yPos, 4.37, materials.darkMetal, `Commercial_WallACFan_${idx + 1}`);
  });
  const pipeGeo = new THREE.CylinderGeometry(0.08, 0.08, 15.8, 8);
  const pipe = new THREE.Mesh(pipeGeo, materials.darkMetal);
  pipe.position.set(3.85, 8.0, 4.08);
  pipe.name = 'Commercial_DrainPipe';
  pipe.castShadow = true;
  group.add(pipe);

  // Projecting vertical illuminated signboards (袖看板) on +X and -X front corners
  addBox(group, 0.28, 5.4, 1.05, 4.55, 10.6, 3.3, materials.signRed, 'Commercial_SideSign_Red');
  addBox(group, 0.55, 0.12, 0.12, 4.18, 12.6, 3.3, materials.darkMetal, 'Commercial_SignBracket_R1');
  addBox(group, 0.55, 0.12, 0.12, 4.18, 8.6, 3.3, materials.darkMetal, 'Commercial_SignBracket_R2');

  addBox(group, 0.28, 4.6, 0.95, -4.5, 12.0, 3.3, materials.signBlue, 'Commercial_SideSign_Blue');
  addBox(group, 0.5, 0.12, 0.12, -4.15, 13.7, 3.3, materials.darkMetal, 'Commercial_SignBracket_L1');
  addBox(group, 0.5, 0.12, 0.12, -4.15, 10.3, 3.3, materials.darkMetal, 'Commercial_SignBracket_L2');

  // Rooftop parapet
  addBox(group, 8.2, 0.85, 0.3, 0, 16.42, 3.9, materials.concrete, 'Commercial_Parapet_F');
  addBox(group, 8.2, 0.85, 0.3, 0, 16.42, -3.9, materials.concrete, 'Commercial_Parapet_B');
  addBox(group, 0.3, 0.85, 7.8, -3.95, 16.42, 0, materials.concrete, 'Commercial_Parapet_L');
  addBox(group, 0.3, 0.85, 7.8, 3.95, 16.42, 0, materials.concrete, 'Commercial_Parapet_R');

  // Rooftop water tank (高架水槽) + steel frame + AC units
  addBox(group, 1.8, 1.5, 1.8, -1.8, 17.55, -1.6, materials.lightMetal, 'Commercial_WaterTank');
  addBox(group, 1.6, 0.8, 1.6, -1.8, 16.4, -1.6, materials.darkMetal, 'Commercial_WaterTankStand');
  addBox(group, 1.4, 0.95, 1.1, 1.9, 16.48, -1.2, materials.lightMetal, 'Commercial_RoofAC_1');
  addBox(group, 1.4, 0.95, 1.1, 1.9, 16.48, 0.6, materials.lightMetal, 'Commercial_RoofAC_2');

  return group;
}
