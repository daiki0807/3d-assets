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
 * 9. 電柱＆街灯（日本のコンクリート電柱 / UtilityPole）
 * Origin (0, 0, 0): Ground center of pole base (y = 0), streetlamp arm extending +Z.
 * Approximate size: 2.0m (W) x 9.6m (H) x 2.2m (D)
 */
export function createUtilityPole(materials) {
  const group = new THREE.Group();
  group.name = 'UtilityPole';

  // Tapered concrete pole (9.5m tall)
  const poleGeo = new THREE.CylinderGeometry(0.11, 0.19, 9.5, 16);
  poleGeo.translate(0, 4.75, 0);
  const pole = new THREE.Mesh(poleGeo, materials.concrete);
  pole.name = 'Pole_ConcreteShaft';
  pole.castShadow = true;
  pole.receiveShadow = true;
  group.add(pole);

  // Protective hazard-striped bumper wrap near bottom (y = 0.8..1.8m)
  const wrapGeo = new THREE.CylinderGeometry(0.188, 0.198, 1.0, 16);
  wrapGeo.translate(0, 1.3, 0);
  const wrap = new THREE.Mesh(wrapGeo, materials.hazardStripe);
  wrap.name = 'Pole_HazardWrap';
  group.add(wrap);

  // Galvanized steel mounting bands & climbing pegs
  [3.6, 5.2, 6.8, 8.2, 9.0].forEach((yPos, idx) => {
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.155 - idx * 0.008, 0.158 - idx * 0.008, 0.08, 14), materials.darkMetal);
    band.position.y = yPos;
    band.name = `Pole_SteelBand_${idx + 1}`;
    group.add(band);
  });

  // Cylindrical pole-mounted transformer drum (変圧器)
  const transGeo = new THREE.CylinderGeometry(0.28, 0.28, 0.92, 16);
  const trans = new THREE.Mesh(transGeo, materials.lightMetal);
  trans.position.set(0.38, 6.75, 0);
  trans.name = 'Pole_TransformerDrum';
  trans.castShadow = true;
  group.add(trans);
  addBox(group, 0.3, 0.12, 0.18, 0.16, 6.95, 0, materials.darkMetal, 'Pole_TransformerBracket');

  // Dual upper steel crossarms (腕金) + ceramic insulators (がいし)
  [8.35, 9.05].forEach((cy, tier) => {
    addBox(group, 1.95, 0.08, 0.08, 0, cy, 0, materials.lightMetal, `Pole_Crossarm_${tier + 1}`);
    [-0.82, -0.38, 0.38, 0.82].forEach((ix, idx) => {
      const ins = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.055, 0.14, 10), materials.whitePanel);
      ins.position.set(ix, cy + 0.1, 0);
      ins.name = `Pole_Insulator_${tier + 1}_${idx + 1}`;
      group.add(ins);
    });
  });

  // Curved streetlamp arm extending toward road (+Z) with glowing LED head
  const arm = addBox(group, 0.07, 0.07, 1.75, 0, 5.55, 0.86, materials.lightMetal, 'Pole_LampArm');
  arm.rotation.x = -0.14;
  addBox(group, 0.32, 0.12, 0.56, 0, 5.72, 1.76, materials.lightMetal, 'Pole_LampHousing');
  addBox(group, 0.24, 0.05, 0.44, 0, 5.65, 1.76, materials.streetLampGlow, 'Pole_LampLED');

  // Small rectangular utility control box at y = 2.6m
  addBox(group, 0.34, 0.48, 0.22, 0, 2.6, 0.22, materials.lightMetal, 'Pole_ControlBox');

  return group;
}
