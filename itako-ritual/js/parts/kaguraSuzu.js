import * as THREE from 'three';

/**
 * Creates a single small Japanese golden suzu bell (鈴) with equatorial rim and bottom slit.
 */
function createSingleBell(radius, materials, name) {
  const bellGroup = new THREE.Group();
  bellGroup.name = name;

  // Slightly oblate golden bell body
  const bodyGeo = new THREE.SphereGeometry(radius, 18, 14);
  bodyGeo.scale(1.0, 0.92, 1.0);
  const body = new THREE.Mesh(bodyGeo, materials.gold);
  body.name = `${name}_Body`;
  body.castShadow = true;
  bellGroup.add(body);

  // Characteristic equatorial raised seam band
  const rimGeo = new THREE.TorusGeometry(radius * 0.98, radius * 0.12, 8, 20);
  rimGeo.rotateX(Math.PI / 2);
  const rim = new THREE.Mesh(rimGeo, materials.gold);
  rim.name = `${name}_Rim`;
  bellGroup.add(rim);

  // Dark sound slit at the bottom of the bell
  const slitGeo = new THREE.BoxGeometry(radius * 1.15, radius * 0.22, radius * 0.22);
  slitGeo.translate(0, -radius * 0.82, 0);
  const slit = new THREE.Mesh(slitGeo, materials.blackLacquer);
  slit.name = `${name}_Slit`;
  bellGroup.add(slit);

  // Small attachment eyelet at the top
  const loopGeo = new THREE.TorusGeometry(radius * 0.26, radius * 0.08, 6, 12);
  loopGeo.translate(0, radius * 0.95, 0);
  const loop = new THREE.Mesh(loopGeo, materials.gold);
  loop.name = `${name}_Eyelet`;
  bellGroup.add(loop);

  return bellGroup;
}

/**
 * 2. 鈴（神楽鈴の簡易版 / Kagura Suzu）
 * Origin (0, 0, 0): Center of the grip handle.
 * Total height: ~0.305 m (Handle: y = -0.065 -> +0.065 m, Bells up to y = +0.232 m)
 */
export function createKaguraSuzu(materials) {
  const group = new THREE.Group();
  group.name = 'KaguraSuzu';

  const handleLen = 0.13;
  const handleHalf = handleLen / 2; // 0.065 m -> center is at y = 0

  // Lacquered grip handle centered at y = 0
  const handleGeo = new THREE.CylinderGeometry(0.0105, 0.0115, handleLen, 20);
  const handle = new THREE.Mesh(handleGeo, materials.redLacquer);
  handle.name = 'Suzu_Handle';
  handle.castShadow = true;
  handle.receiveShadow = true;
  group.add(handle);

  // Decorative black & gold grip bands
  [-0.042, 0.042].forEach((yPos, idx) => {
    const bandGeo = new THREE.CylinderGeometry(0.0118, 0.0118, 0.008, 20);
    bandGeo.translate(0, yPos, 0);
    const band = new THREE.Mesh(bandGeo, materials.gold);
    band.name = `Suzu_HandleBand_${idx + 1}`;
    group.add(band);
  });

  // Bottom pommel cap & tassel attachment ring
  const pommelGeo = new THREE.CylinderGeometry(0.012, 0.009, 0.012, 20);
  pommelGeo.translate(0, -handleHalf - 0.005, 0);
  const pommel = new THREE.Mesh(pommelGeo, materials.gold);
  pommel.name = 'Suzu_Pommel';
  group.add(pommel);

  const tasselRingGeo = new THREE.TorusGeometry(0.0075, 0.0018, 8, 18);
  tasselRingGeo.translate(0, -handleHalf - 0.015, 0);
  const tasselRing = new THREE.Mesh(tasselRingGeo, materials.gold);
  tasselRing.name = 'Suzu_TasselRing';
  group.add(tasselRing);

  // Upper hand-guard collar (鍔) at top of handle
  const collarGeo = new THREE.CylinderGeometry(0.018, 0.013, 0.012, 24);
  collarGeo.translate(0, handleHalf + 0.004, 0);
  const collar = new THREE.Mesh(collarGeo, materials.gold);
  collar.name = 'Suzu_Collar';
  group.add(collar);

  // Central vertical brass stem for the 3-tier bell tree
  const stemHeight = 0.155;
  const stemGeo = new THREE.CylinderGeometry(0.0038, 0.0052, stemHeight, 12);
  stemGeo.translate(0, handleHalf + 0.01 + stemHeight / 2, 0);
  const stem = new THREE.Mesh(stemGeo, materials.gold);
  stem.name = 'Suzu_CenterStem';
  group.add(stem);

  // Finial ornament at the very top
  const finialGeo = new THREE.ConeGeometry(0.006, 0.016, 12);
  finialGeo.translate(0, handleHalf + 0.01 + stemHeight + 0.007, 0);
  const finial = new THREE.Mesh(finialGeo, materials.gold);
  finial.name = 'Suzu_TopFinial';
  group.add(finial);

  // Traditional 3-tier Kagura Suzu configuration (7-5-3 = 15 golden bells)
  const tiers = [
    { name: 'Bottom', y: 0.114, ringRadius: 0.044, bellCount: 7, bellRadius: 0.0115 },
    { name: 'Middle', y: 0.162, ringRadius: 0.033, bellCount: 5, bellRadius: 0.0112 },
    { name: 'Top', y: 0.205, ringRadius: 0.020, bellCount: 3, bellRadius: 0.0108 },
  ];

  const bellTree = new THREE.Group();
  bellTree.name = 'Suzu_BellTree';

  tiers.forEach((tier, tIdx) => {
    const tierGroup = new THREE.Group();
    tierGroup.name = `Suzu_Tier_${tier.name}`;

    // Horizontal golden support ring
    const ringGeo = new THREE.TorusGeometry(tier.ringRadius, 0.0022, 8, 28);
    ringGeo.rotateX(Math.PI / 2);
    ringGeo.translate(0, tier.y, 0);
    const ring = new THREE.Mesh(ringGeo, materials.gold);
    ring.name = `Suzu_Ring_${tier.name}`;
    tierGroup.add(ring);

    // Spokes connecting central stem to ring & bells around circumference
    const spokeCount = tier.bellCount;
    for (let i = 0; i < spokeCount; i++) {
      const angle = (i / spokeCount) * Math.PI * 2 + tIdx * 0.45;
      const cos = Math.cos(angle);
      const sin = Math.sin(angle);

      // Spoke wire
      const spokeGeo = new THREE.CylinderGeometry(0.0014, 0.0014, tier.ringRadius, 6);
      spokeGeo.rotateZ(Math.PI / 2);
      spokeGeo.translate(tier.ringRadius / 2, 0, 0);
      const spoke = new THREE.Mesh(spokeGeo, materials.gold);
      spoke.position.set(0, tier.y, 0);
      spoke.rotation.y = -angle;
      spoke.name = `Suzu_Spoke_${tier.name}_${i + 1}`;
      tierGroup.add(spoke);

      // Golden bell hanging slightly outward from the ring
      const bellDist = tier.ringRadius + tier.bellRadius * 0.52;
      const bell = createSingleBell(tier.bellRadius, materials, `Suzu_Bell_${tier.name}_${i + 1}`);
      bell.position.set(cos * bellDist, tier.y - 0.008, sin * bellDist);
      // Slight outward tilt so slits face slightly downward/outward
      bell.rotation.y = -angle;
      bell.rotation.z = 0.22;
      tierGroup.add(bell);
    }

    bellTree.add(tierGroup);
  });

  group.add(bellTree);
  return group;
}
