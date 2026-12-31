import * as THREE from 'three';

// A single visible tree used to bring every instance in the same district
// into the draw call. Keep only visible instances and nearby shadow casters.
export function createVisibility() {
  const view = new THREE.Frustum(), projection = new THREE.Matrix4();
  const sphere = new THREE.Sphere();
  const groups = [];
  let range = 0, x = 0, z = 0;
  function visible(px, py, pz, radius) {
    if ((x - px) ** 2 + (z - pz) ** 2 < (range + radius) ** 2) return true;
    sphere.center.set(px, py, pz);
    sphere.radius = radius;
    return view.intersectsSphere(sphere);
  }
  // colors を渡すと色もいっしょに並べかえる。far より遠い小物は描かない
  function register(meshes, matrices, { far = Infinity, colors } = {}) {
    const bounds = new THREE.Sphere();
    for (const mesh of meshes) {
      const g = mesh.geometry;
      if (!g.boundingSphere) g.computeBoundingSphere();
      bounds.union(g.boundingSphere);
      // Retain the full group bounds when the visible prefix changes.
      mesh.computeBoundingSphere();
    }
    const items = matrices.map((matrix, i) => ({ matrix, ball: bounds.clone().applyMatrix4(matrix), color: colors?.[i] }));
    groups.push({ meshes, items, order: items.slice(), far });
  }
  function update(camera, player, shadowRange) {
    x = player.x; z = player.z; range = shadowRange;
    camera.updateMatrixWorld();
    view.setFromProjectionMatrix(projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const { meshes, items, order, far } of groups) {
      let count = 0, dirty = false;
      for (const item of items) {
        const { center: p, radius } = item.ball;
        if (far < Infinity && (camera.position.x - p.x) ** 2 + (camera.position.z - p.z) ** 2 > far * far) continue;
        if (!visible(p.x, p.y, p.z, radius)) continue;
        if (order[count] !== item) {
          for (const mesh of meshes) { mesh.setMatrixAt(count, item.matrix); if (item.color && mesh.instanceColor) { mesh.setColorAt(count, item.color); mesh.instanceColor.needsUpdate = true; } }
          order[count] = item;
          dirty = true;
        }
        count++;
      }
      for (const mesh of meshes) {
        mesh.visible = count > 0;
        mesh.count = count;
        if (dirty) mesh.instanceMatrix.needsUpdate = true;
      }
    }
  }
  return { register, update, visible };
}
