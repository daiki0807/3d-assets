import * as THREE from 'three';

/**
 * Builds a smooth tapered teardrop flame geometry using LatheGeometry.
 * Base sits below y = 0, widest around y = 0, tapering into a flame tail upward (+Y).
 */
function createFlameEnvelopeGeometry(baseRadius, tailHeight) {
  const points = [];
  const steps = 28;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps; // 0 (bottom) -> 1 (top tip)
    let r;
    let y;
    if (t < 0.35) {
      // Rounded lower bulb
      const a = (t / 0.35) * (Math.PI / 2);
      r = Math.sin(a) * baseRadius;
      y = -Math.cos(a) * baseRadius;
    } else {
      // Graceful tapering flame tail rising upward
      const u = (t - 0.35) / 0.65; // 0 -> 1
      r = baseRadius * Math.pow(1.0 - u, 1.65) * (1.0 + 0.12 * Math.sin(u * Math.PI * 2));
      y = u * tailHeight;
    }
    points.push(new THREE.Vector2(Math.max(0.0002, r), y));
  }

  const geo = new THREE.LatheGeometry(points, 24);
  geo.computeVertexNormals();
  return geo;
}

/**
 * 4. 浮遊する霊火（ひとだま / Hitodama）
 * Origin (0, 0, 0): Center of the glowing core sphere.
 * Includes userData.update(elapsedTime) for swaying/flickering animation
 * and userData.resetPose() for clean rest-pose .glb export.
 */
export function createHitodama(materials) {
  const group = new THREE.Group();
  group.name = 'Hitodama';

  // Inner animated container so root group stays strictly at (0, 0, 0)
  const floatRig = new THREE.Group();
  floatRig.name = 'Hitodama_Rig';
  group.add(floatRig);

  // 1. Bright emissive inner core sphere
  const coreGeo = new THREE.SphereGeometry(0.036, 24, 18);
  const core = new THREE.Mesh(coreGeo, materials.hitodamaCore);
  core.name = 'Hitodama_Core';
  floatRig.add(core);

  // 2. Semi-transparent outer teardrop flame envelope
  const outerGeo = createFlameEnvelopeGeometry(0.056, 0.215);
  // Save rest vertex positions for gentle flame-tail sway animation
  const outerPosAttr = outerGeo.attributes.position;
  const outerRestPositions = new Float32Array(outerPosAttr.array);

  const outerFlame = new THREE.Mesh(outerGeo, materials.hitodamaOuter);
  outerFlame.name = 'Hitodama_OuterFlame';
  floatRig.add(outerFlame);

  // 3. Secondary inner flame wisp for layered volumetric feel
  const innerWispGeo = createFlameEnvelopeGeometry(0.044, 0.155);
  const innerWisp = new THREE.Mesh(innerWispGeo, materials.hitodamaOuter);
  innerWisp.name = 'Hitodama_InnerWisp';
  innerWisp.rotation.y = Math.PI * 0.6;
  floatRig.add(innerWisp);

  // 4. Orbiting spirit sparks / embers around the core
  const sparkSpecs = [
    { radius: 0.0085, orbitR: 0.072, height: 0.03, speed: 1.4, phase: 0.0 },
    { radius: 0.0065, orbitR: 0.064, height: 0.08, speed: -1.8, phase: 1.9 },
    { radius: 0.0075, orbitR: 0.052, height: 0.13, speed: 2.1, phase: 3.4 },
    { radius: 0.0055, orbitR: 0.078, height: -0.01, speed: 1.1, phase: 4.8 },
    { radius: 0.0060, orbitR: 0.042, height: 0.17, speed: -2.4, phase: 2.6 },
  ];

  const sparks = sparkSpecs.map((spec, idx) => {
    const sparkGeo = new THREE.SphereGeometry(spec.radius, 12, 10);
    const spark = new THREE.Mesh(sparkGeo, materials.hitodamaSpark);
    spark.name = `Hitodama_Spark_${idx + 1}`;
    spark.position.set(
      Math.cos(spec.phase) * spec.orbitR,
      spec.height,
      Math.sin(spec.phase) * spec.orbitR
    );
    floatRig.add(spark);
    return { mesh: spark, spec };
  });

  // Animation update hook called per frame by app.js
  group.userData.update = (t) => {
    // Gentle vertical bobbing & subtle tilt
    floatRig.position.y = Math.sin(t * 2.4) * 0.014;
    floatRig.position.x = Math.sin(t * 1.5) * 0.006;

    // Breathing scale & emissive flicker
    const pulse = 1.0 + Math.sin(t * 4.2) * 0.05 + Math.sin(t * 7.3) * 0.025;
    core.scale.setScalar(pulse);
    materials.hitodamaCore.emissiveIntensity = 1.9 + Math.sin(t * 5.0) * 0.35;
    materials.hitodamaOuter.emissiveIntensity = 1.3 + Math.cos(t * 3.8) * 0.25;

    // Sway the upper flame tail organically in X/Z
    for (let i = 0; i < outerPosAttr.count; i++) {
      const rx = outerRestPositions[i * 3];
      const ry = outerRestPositions[i * 3 + 1];
      const rz = outerRestPositions[i * 3 + 2];

      const hFactor = Math.max(0, ry / 0.215);
      const bend = hFactor * hFactor;
      const swayX = Math.sin(t * 3.4 - ry * 14.0) * 0.022 * bend;
      const swayZ = Math.cos(t * 2.7 - ry * 12.0) * 0.018 * bend;

      outerPosAttr.setXYZ(i, rx + swayX, ry, rz + swayZ);
    }
    outerPosAttr.needsUpdate = true;

    // Inner wisp counter-rotation
    innerWisp.rotation.y = t * 0.9;
    innerWisp.rotation.z = Math.sin(t * 2.9) * 0.08;

    // Orbiting spirit sparks
    sparks.forEach(({ mesh, spec }) => {
      const angle = spec.phase + t * spec.speed;
      const yWave = Math.sin(t * 2.2 + spec.phase) * 0.016;
      mesh.position.set(
        Math.cos(angle) * spec.orbitR,
        spec.height + yWave,
        Math.sin(angle) * spec.orbitR
      );
      const s = 0.8 + 0.3 * Math.sin(t * 4.5 + spec.phase);
      mesh.scale.setScalar(s);
    });
  };

  // Reset to clean neutral rest pose before exporting .glb
  group.userData.resetPose = () => {
    floatRig.position.set(0, 0, 0);
    core.scale.setScalar(1.0);
    materials.hitodamaCore.emissiveIntensity = 2.0;
    materials.hitodamaOuter.emissiveIntensity = 1.35;
    outerPosAttr.array.set(outerRestPositions);
    outerPosAttr.needsUpdate = true;
    outerGeo.computeVertexNormals();
    innerWisp.rotation.set(0, Math.PI * 0.6, 0);
    sparks.forEach(({ mesh, spec }) => {
      mesh.position.set(
        Math.cos(spec.phase) * spec.orbitR,
        spec.height,
        Math.sin(spec.phase) * spec.orbitR
      );
      mesh.scale.setScalar(1.0);
    });
  };

  return group;
}
