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
 * 11. バス停＆自販機コーナー（BusStopCorner）
 * Origin (0, 0, 0): Ground center (y = 0), street front facing +Z.
 * Approximate size: 5.4m (W) x 2.8m (H) x 2.2m (D)
 */
export function createBusStopCorner(materials) {
  const group = new THREE.Group();
  group.name = 'BusStopCorner';

  // Concrete sidewalk pad
  addBox(group, 5.4, 0.12, 2.2, 0, 0.06, 0, materials.concrete, 'BusStop_Pad');

  // Modern steel & glass bus shelter (left-center, x = -2.3 to +0.9)
  [-2.2, -0.7, 0.8].forEach((px, idx) => {
    addBox(group, 0.1, 2.45, 0.1, px, 1.34, -0.75, materials.darkMetal, `BusStop_Post_${idx + 1}`);
  });
  // Slanted glass & dark-metal shelter roof
  const roof = addBox(group, 3.35, 0.12, 1.75, -0.7, 2.6, 0.02, materials.darkMetal, 'BusStop_RoofCanopy');
  roof.rotation.x = -0.08;
  // Back frosted glass windscreen panels
  addBox(group, 2.9, 2.0, 0.06, -0.7, 1.35, -0.75, materials.frostedGlass, 'BusStop_BackGlass');
  // Under-roof warm shelter light bar
  addBox(group, 2.2, 0.05, 0.12, -0.7, 2.52, -0.1, materials.streetLampGlow, 'BusStop_RoofLight');

  // Cedar wood waiting bench
  addBox(group, 2.3, 0.08, 0.45, -0.7, 0.52, -0.35, materials.cedarWood, 'BusStop_BenchSeat');
  addBox(group, 2.3, 0.36, 0.06, -0.7, 0.78, -0.56, materials.cedarWood, 'BusStop_BenchBack');
  [-1.65, 0.25].forEach((lx, idx) => {
    addBox(group, 0.08, 0.42, 0.42, lx, 0.3, -0.35, materials.darkMetal, `BusStop_BenchLeg_${idx + 1}`);
  });

  // Classic Japanese Bus Stop Signpost (丸型バス停標識) on left front
  const signPole = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 2.2, 12), materials.lightMetal);
  signPole.position.set(-2.38, 1.2, 0.65);
  signPole.name = 'BusStop_SignPole';
  signPole.castShadow = true;
  group.add(signPole);

  const signBase = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.26, 0.14, 14), materials.darkStone);
  signBase.position.set(-2.38, 0.18, 0.65);
  signBase.name = 'BusStop_SignBase';
  group.add(signBase);

  const signDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.05, 20), materials.busSign);
  signDisc.rotation.x = Math.PI / 2;
  signDisc.position.set(-2.38, 2.28, 0.65);
  signDisc.name = 'BusStop_RoundSign';
  signDisc.castShadow = true;
  group.add(signDisc);

  // Timetable display box on signpost
  addBox(group, 0.32, 0.52, 0.08, -2.38, 1.48, 0.65, materials.busSign, 'BusStop_Timetable');

  // Detailed Illuminated Beverage Vending Machine (自動販売機) on right side
  const vmGeo = new THREE.BoxGeometry(1.05, 1.88, 0.72);
  const vm = new THREE.Mesh(vmGeo, [
    materials.awningRed,
    materials.awningRed,
    materials.darkMetal,
    materials.darkMetal,
    materials.vendingFront,
    materials.awningRed,
  ]);
  vm.position.set(1.72, 1.06, -0.35);
  vm.name = 'BusStop_VendingMachine';
  vm.castShadow = true;
  vm.receiveShadow = true;
  group.add(vm);

  // Recycling bin beside vending machine
  addBox(group, 0.48, 0.82, 0.48, 2.48, 0.53, -0.38, materials.whitePanel, 'BusStop_RecycleBin');
  addBox(group, 0.44, 0.12, 0.44, 2.48, 0.96, -0.38, materials.darkMetal, 'BusStop_RecycleBinTop');

  return group;
}
