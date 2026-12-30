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
 * 10. 交差点信号機（車両用＋歩行者用 / TrafficLight）
 * Origin (0, 0, 0): Ground center of main steel pole (y = 0), facing +Z.
 * Approximate size: 3.6m (W) x 5.8m (H) x 0.9m (D)
 */
export function createTrafficLight(materials) {
  const group = new THREE.Group();
  group.name = 'TrafficLight';

  // Concrete base collar
  const baseGeo = new THREE.CylinderGeometry(0.22, 0.26, 0.35, 14);
  baseGeo.translate(0, 0.175, 0);
  const base = new THREE.Mesh(baseGeo, materials.concrete);
  base.name = 'Traffic_ConcreteBase';
  base.castShadow = true;
  group.add(base);

  // Main galvanized steel pole (5.75m tall)
  const poleGeo = new THREE.CylinderGeometry(0.09, 0.13, 5.75, 16);
  poleGeo.translate(0, 2.875, 0);
  const pole = new THREE.Mesh(poleGeo, materials.lightMetal);
  pole.name = 'Traffic_MainPole';
  pole.castShadow = true;
  group.add(pole);

  // Horizontal cantilevered steel arm extending +X over roadway
  addBox(group, 3.25, 0.1, 0.1, 1.62, 5.25, 0, materials.lightMetal, 'Traffic_HorizontalArm');
  addBox(group, 1.6, 0.06, 0.06, 0.8, 4.78, 0, materials.lightMetal, 'Traffic_ArmBrace').rotation.z = 0.42;

  // Horizontal 3-light Japanese Vehicle Signal Housing
  const sigX = 2.55;
  const sigY = 5.22;
  addBox(group, 1.38, 0.46, 0.32, sigX, sigY, 0.12, materials.darkMetal, 'Traffic_VehicleHousing');

  // 3 LED Lenses (Left = Green/Blue, Center = Yellow, Right = Red) with hooded visors
  const lenses = [
    { dx: -0.42, mat: materials.signalGreen, name: 'Green' },
    { dx: 0.0, mat: materials.signalYellow, name: 'Yellow' },
    { dx: 0.42, mat: materials.signalRed, name: 'Red' },
  ];
  lenses.forEach(({ dx, mat, name }) => {
    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.145, 0.145, 0.06, 18), mat);
    lens.rotation.x = Math.PI / 2;
    lens.position.set(sigX + dx, sigY, 0.27);
    lens.name = `Traffic_Lens_${name}`;
    group.add(lens);

    // Upper protective sun visor hood
    const hood = new THREE.Mesh(
      new THREE.CylinderGeometry(0.16, 0.16, 0.24, 16, 1, true, -Math.PI * 0.55, Math.PI * 1.1),
      materials.darkMetal
    );
    hood.rotation.x = Math.PI / 2;
    hood.rotation.y = Math.PI / 2;
    hood.position.set(sigX + dx, sigY, 0.36);
    hood.name = `Traffic_Visor_${name}`;
    group.add(hood);
  });

  // Pedestrian Signal Box mounted lower on main pole (y = 3.1m)
  addBox(group, 0.34, 0.68, 0.24, 0.24, 3.15, 0.18, materials.darkMetal, 'Traffic_PedHousing');
  addBox(group, 0.22, 0.22, 0.04, 0.24, 3.31, 0.3, materials.signalRed, 'Traffic_PedRed');
  addBox(group, 0.22, 0.22, 0.04, 0.24, 2.99, 0.3, materials.signalGreen, 'Traffic_PedGreen');

  // Metal Signal Controller Cabinet near ground
  addBox(group, 0.42, 0.78, 0.3, -0.24, 1.45, 0.0, materials.lightMetal, 'Traffic_ControlCabinet');

  return group;
}
