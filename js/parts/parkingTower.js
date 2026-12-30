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
 * 8. 立体駐車場（3層都市型パーキング / ParkingTower）
 * Origin (0, 0, 0): Ground center (y = 0), street entry facing +Z.
 * Approximate size: 11.4m (W) x 10.6m (H) x 9.6m (D)
 */
export function createParkingTower(materials) {
  const group = new THREE.Group();
  group.name = 'ParkingTower';

  const W = 11.0;
  const D = 9.0;
  const deckH = 3.1;
  const levels = 3; // 1F, 2F, 3F + roof deck

  // Ground concrete base pad
  addBox(group, W + 0.3, 0.2, D + 0.4, 0, 0.1, 0, materials.asphalt, 'Parking_GroundPad');

  // Structural corner & mid concrete columns
  const colXs = [-5.1, 0, 5.1];
  const colZs = [-4.1, 4.1];
  colXs.forEach((cx, ix) => {
    colZs.forEach((cz, iz) => {
      // Leave center-front open for wide vehicle entry
      if (ix === 1 && iz === 1) return;
      addBox(group, 0.52, deckH * levels + 0.6, 0.52, cx, (deckH * levels + 0.6) / 2, cz, materials.concrete, `Parking_Column_${ix}_${iz}`);
    });
  });

  // Stacked concrete parking decks + safety guardrails + steel wire barriers
  for (let lv = 1; lv <= levels; lv++) {
    const yDeck = lv * deckH;
    addBox(group, W, 0.34, D, 0, yDeck, 0, materials.concrete, `Parking_DeckSlab_${lv}F`);

    // Concrete knee-wall parapet around upper decks (casts deep interior floor shadows)
    addBox(group, W + 0.1, 1.05, 0.28, 0, yDeck + 0.68, D / 2 - 0.14, materials.concrete, `Parking_ParapetFront_${lv}F`);
    addBox(group, W + 0.1, 1.05, 0.28, 0, yDeck + 0.68, -D / 2 + 0.14, materials.concrete, `Parking_ParapetBack_${lv}F`);
    addBox(group, 0.28, 1.05, D, -W / 2 + 0.14, yDeck + 0.68, 0, materials.concrete, `Parking_ParapetLeft_${lv}F`);
    addBox(group, 0.28, 1.05, D, W / 2 - 0.14, yDeck + 0.68, 0, materials.concrete, `Parking_ParapetRight_${lv}F`);

    // Steel upper safety bar above parapet
    addBox(group, W, 0.08, 0.08, 0, yDeck + 1.48, D / 2 - 0.14, materials.darkMetal, `Parking_SafetyRail_${lv}F`);
  }

  // Interior dark shadow core (stairwell/elevator core on left-rear)
  addBox(group, 2.8, deckH * levels + 1.8, 3.2, -3.6, (deckH * levels + 1.8) / 2, -2.4, materials.darkStone, 'Parking_ElevatorCore');

  // 1F Entry Hazard Stripe Header Beam & Automatic Barrier Gate
  addBox(group, 7.6, 0.36, 0.24, 0.8, 2.65, 4.35, materials.hazardStripe, 'Parking_HeightBar');
  addBox(group, 0.45, 1.05, 0.45, -2.4, 0.58, 4.2, materials.lightMetal, 'Parking_TicketMachine');
  addBox(group, 3.2, 0.09, 0.09, -0.65, 0.92, 4.2, materials.hazardStripe, 'Parking_GateArm');

  // Illuminated Blue "P 空 24H" Projecting Signboard on right-front corner
  addBox(group, 0.28, 2.2, 2.2, 5.75, 7.2, 3.4, materials.parkingSign, 'Parking_BlueSign');
  addBox(group, 0.6, 0.14, 0.14, 5.35, 8.0, 3.4, materials.darkMetal, 'Parking_SignMount_1');
  addBox(group, 0.6, 0.14, 0.14, 5.35, 6.4, 3.4, materials.darkMetal, 'Parking_SignMount_2');

  // Interior ceiling fluorescent light strips on 1F & 2F
  [2.82, 5.92].forEach((ly, idx) => {
    addBox(group, 5.2, 0.08, 0.22, 0.8, ly, 1.5, materials.streetLampGlow, `Parking_CeilingLight_${idx + 1}`);
  });

  return group;
}
