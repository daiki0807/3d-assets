// 動きに「勢い」を持たせてつなぐ。目標が急に変わっても、速さを保ったまま追いつく（行きすぎない強さのばね）
import * as THREE from 'three';

// 数や座標の1成分用。s = { x, v }。aim は目標、aimV は目標の動く速さ
export function spring(s, aim, w, dt, aimV = 0) {
  const x = s.x - aim, v = s.v - aimV, k = (v + w * x) * dt, e = Math.exp(-w * dt);
  s.x = aim + (x + k) * e; s.v = aimV + (v - w * k) * e;
  return s.x;
}

// 骨の姿勢用。restore() で元の姿勢へ戻してからアニメーションを進め、apply() でなめらかにした姿勢を入れる
export function smoothPose(root, hips) {
  const bones = [];
  root.traverse((o) => { if (o.isBone) bones.push({ o, raw: o.quaternion.clone(), q: o.quaternion.clone(), v: new THREE.Vector3() }); });
  const raw = hips.position.clone(), at = ['x', 'y', 'z'].map((k) => ({ k, x: raw[k], v: 0 }));
  const d = new THREE.Quaternion(), r = new THREE.Vector3(), t = new THREE.Vector3();
  let fresh = true, dirty = false;
  return {
    restore() { if (!dirty) return; for (const b of bones) b.o.quaternion.copy(b.raw); hips.position.copy(raw); dirty = false; },
    snap() { fresh = true; for (const b of bones) b.v.set(0, 0, 0); for (const a of at) a.v = 0; },
    shift(z) { at[2].x -= z; }, // ダッシュで進んだ分を、体から地図の位置へ移したとき
    apply(w, dt) {
      dirty = true; raw.copy(hips.position);
      const e = Math.exp(-w * dt);
      for (const b of bones) {
        b.raw.copy(b.o.quaternion);
        if (fresh) { b.q.copy(b.raw); continue; }
        d.copy(b.raw).invert().premultiply(b.q); if (d.w < 0) d.set(-d.x, -d.y, -d.z, -d.w);
        const s = Math.hypot(d.x, d.y, d.z), a = s > 1e-6 ? 2 * Math.atan2(s, d.w) / s : 2;
        r.set(d.x, d.y, d.z).multiplyScalar(a);
        t.copy(b.v).addScaledVector(r, w).multiplyScalar(dt);
        b.v.addScaledVector(t, -w).multiplyScalar(e); r.add(t).multiplyScalar(e);
        const n = r.length(); if (n > 1e-6) { r.divideScalar(n); d.setFromAxisAngle(r, n); } else d.identity();
        b.q.copy(d).multiply(b.raw).normalize(); b.o.quaternion.copy(b.q);
      }
      for (const a of at) { if (fresh) a.x = raw[a.k]; else spring(a, raw[a.k], w, dt); hips.position[a.k] = a.x; }
      fresh = false;
    },
  };
}
