// 三角コーンと段ボール。攻撃・爆風・体当たりで飛び、転がって止まる。しばらくして離れると元の場所にもどる。
// 角の点が地面やほかの箱に当たる力を計算するだけの、小さな物理。止まっている物は計算しない。
import * as THREE from 'three';
import { instanced, primitives } from './world.js';

const V = () => new THREE.Vector3();
// mid は重心の高さ、half は箱の半分の寸法、k は回りにくさ
const KINDS = {
  traffic_cone: { mid: .2, r: .17, k: .052, points: [[-.19, 0, -.19], [.19, 0, -.19], [.19, 0, .19], [-.19, 0, .19], [.03, .7, 0], [-.015, .7, .026], [-.015, .7, -.026]] },
  cardboard_box: { mid: .15, r: .21, k: .031, half: [.23, .15, .17], points: [-1, 1].flatMap((x) => [0, .3].flatMap((y) => [-1, 1].map((z) => [x * .23, y, z * .17]))) },
};
const G = 12.5, STEP = 1 / 120;

export function createDebris(scene, root, spots, { floorAt, boxes }) {
  const all = [], sets = [];
  for (const [name, kind] of Object.entries(KINDS)) {
    const list = spots.filter((s) => s.asset === name).map((s) => {
      const p = { kind, home: s, at: V(), q: new THREE.Quaternion(), v: V(), w: V(), awake: false, still: 0, away: 0, moved: false, lift: 0 };
      p.points = kind.points.map(([x, y, z]) => new THREE.Vector3(x, y - kind.mid, z)); p.arms = p.points.map(V);
      return p;
    });
    if (!list.length) continue;
    const meshes = instanced(primitives(root, name), list.length, { dynamic: true });
    scene.add(...meshes); sets.push({ list, meshes, dirty: true }); all.push(...list);
  }
  const UP = V().set(0, 1, 0), a = V(), b = V(), c = V(), n = V(), rel = V(), t = V(), m = new THREE.Matrix4(), one = V().setScalar(1), iq = new THREE.Quaternion(), dq = new THREE.Quaternion();

  function home(p) {
    p.at.set(p.home.x, p.home.y + p.kind.mid, p.home.z); p.q.setFromAxisAngle(UP, p.home.rot);
    p.v.set(0, 0, 0); p.w.set(0, 0, 0); p.awake = p.moved = false; p.still = p.away = p.lift = 0;
  }
  all.forEach(home);
  function wake(p, spread = true) {
    p.still = p.away = 0; p.moved = true;
    if (p.awake) return;
    p.awake = true;
    if (spread) for (const o of all) if (!o.awake && Math.abs(o.at.x - p.at.x) < .62 && Math.abs(o.at.z - p.at.z) < .62 && o.at.y > p.at.y + .1) wake(o); // 上に積んだ箱も落ちる
  }
  // 点 arm（重心から）に、向き n の力を加える
  function push(p, arm, dir, j) { p.v.addScaledVector(dir, j); p.w.addScaledVector(t.crossVectors(arm, dir), j / p.kind.k); }
  const give = (p, arm, dir) => 1 + t.crossVectors(arm, dir).lengthSq() / p.kind.k;
  // 点が面に当たった。はね返りと、こすれて止まる力
  function contact(p, arm, dir, deep, bounce, grip, other = null) {
    rel.crossVectors(p.w, arm).add(p.v);
    if (other) { a.copy(p.at).add(arm).sub(other.at); rel.sub(c.crossVectors(other.w, a)).sub(other.v); }
    const vn = rel.dot(dir), share = other?.awake ? .5 : 1;
    p.at.addScaledVector(dir, Math.max(0, deep - .002) * .35 * share);
    if (vn >= 0) return;
    const j = -(1 + (vn < -1.2 ? bounce : 0)) * vn / (give(p, arm, dir) + (other ? 1 : 0));
    push(p, arm, dir, j);
    if (other && j > .25) { wake(other); }
    if (other?.awake) other.v.addScaledVector(dir, -j);
    rel.addScaledVector(dir, -vn); const slide = rel.length();
    if (slide > 1e-4) { rel.divideScalar(slide); b.copy(rel); push(p, arm, b, -Math.min(grip * j, slide / give(p, arm, b))); }
  }
  function solve(p, dt) {
    p.lift = Math.max(0, p.lift - dt);
    if (p.lift > 0) { p.v.y += (Math.min(3, (1.7 + p.home.rot % 1 - (p.at.y - p.ground)) * 3) - p.v.y) * dt * 5; p.v.x *= 1 - dt * 2; p.v.z *= 1 - dt * 2; } else p.v.y -= G * dt;
    const speed = p.v.length(); if (speed > 24) p.v.multiplyScalar(24 / speed);
    p.at.addScaledVector(p.v, dt);
    const spin = p.w.length();
    if (spin > 22) p.w.multiplyScalar(22 / spin);
    if (spin > 1e-5) p.q.premultiply(dq.setFromAxisAngle(a.copy(p.w).divideScalar(spin), Math.min(spin, 22) * dt)).normalize();
    // 建物・木・標識などの壁
    const r = p.kind.r;
    for (const k of p.near) {
      if (p.at.y > k.deck || p.at.x < k.x0 - r || p.at.x > k.x1 + r || p.at.z < k.z0 - r || p.at.z > k.z1 + r) continue;
      const dx = p.at.x - THREE.MathUtils.clamp(p.at.x, k.x0, k.x1), dz = p.at.z - THREE.MathUtils.clamp(p.at.z, k.z0, k.z1), d = Math.hypot(dx, dz);
      if (d >= r) continue;
      let deep = r - d;
      if (d > 1e-5) n.set(dx / d, 0, dz / d);
      else { const [o, x, z] = [[p.at.x - k.x0, -1, 0], [k.x1 - p.at.x, 1, 0], [p.at.z - k.z0, 0, -1], [k.z1 - p.at.z, 0, 1]].sort((e, f) => e[0] - f[0])[0]; n.set(x, 0, z); deep = r + o; }
      p.at.addScaledVector(n, deep);
      const vn = p.v.dot(n); if (vn < 0) { p.v.addScaledVector(n, -1.4 * vn); p.w.addScaledVector(b.crossVectors(UP, n), vn * -1.2); }
    }
    p.arms.forEach((arm, i) => arm.copy(p.points[i]).applyQuaternion(p.q));
    for (const arm of p.arms) {
      const x = p.at.x + arm.x, y = p.at.y + arm.y, z = p.at.z + arm.z, g = floorAt(x, z, p.at.y + .1);
      if (y < g && g - y < .5) contact(p, arm, UP, g - y, .28, .6);
    }
    // ほかの段ボールの面に角が当たったとき
    for (const o of p.others) {
      if (Math.abs(o.at.x - p.at.x) > .75 || Math.abs(o.at.y - p.at.y) > .75 || Math.abs(o.at.z - p.at.z) > .75) continue;
      iq.copy(o.q).invert(); const [hx, hy, hz] = o.kind.half;
      for (const arm of p.arms) {
        a.copy(p.at).add(arm).sub(o.at).applyQuaternion(iq);
        const px = hx - Math.abs(a.x), py = hy - Math.abs(a.y), pz = hz - Math.abs(a.z);
        if (px <= 0 || py <= 0 || pz <= 0) continue;
        const deep = Math.min(px, py, pz);
        n.set(deep === px ? Math.sign(a.x) : 0, deep === py && deep !== px ? Math.sign(a.y) : 0, deep === pz && deep !== px && deep !== py ? Math.sign(a.z) : 0).applyQuaternion(o.q);
        contact(p, arm, n, deep, .1, .5, o);
      }
    }
    p.v.multiplyScalar(1 - .12 * dt); p.w.multiplyScalar(1 - .9 * dt);
  }
  const crates = all.filter((p) => p.kind.half);

  return {
    all,
    get awake() { return all.filter((p) => p.awake).length; },
    // 弾が当たる場所か
    touch(x, y, z) { for (const p of all) if (Math.abs(x - p.at.x) < .3 && Math.abs(z - p.at.z) < .3 && Math.abs(y - p.at.y) < .4) return true; return false; },
    // 爆風。中心に近いほど強く、少し上向きに飛ばす
    blow(x, y, z, reach, power) {
      for (const p of all) {
        a.set(p.at.x - x, p.at.y - y, p.at.z - z); const d = a.length();
        if (d > reach) continue;
        const k = power * (1 - .75 * d / reach);
        wake(p); p.lift = 0;
        a.y = Math.max(a.y, 0) + .55 * Math.max(.4, d); a.normalize(); p.v.addScaledVector(a, k);
        p.w.x += (Math.random() - .5) * k * 2.4 + a.z * k; p.w.y += (Math.random() - .5) * k * 1.4; p.w.z += (Math.random() - .5) * k * 2.4 - a.x * k;
      }
    },
    // 重力操作。まわりの物がふわりと浮く
    float(x, z, reach) { for (const p of all) if (Math.hypot(p.at.x - x, p.at.z - z) < reach) { wake(p); if (!p.lift) p.w.set(Math.random() - .5, Math.random() - .5, Math.random() - .5).multiplyScalar(3); p.lift = .12; } },
    // 人や車がぶつかった
    bump(x, y, z, r, vx, vz, tall = 1.8) {
      for (const p of all) {
        const dx = p.at.x - x, dz = p.at.z - z, d = Math.hypot(dx, dz), reach = r + p.kind.r;
        if (d >= reach || p.at.y > y + tall || p.at.y < y - .3) continue;
        const nx = d > .01 ? dx / d : 1, nz = d > .01 ? dz / d : 0, along = (vx - p.v.x) * nx + (vz - p.v.z) * nz;
        if (along <= .05 && d > reach - .05) continue;
        wake(p); p.at.x += nx * (reach - d) * .5; p.at.z += nz * (reach - d) * .5;
        if (along > 0) { p.v.x += nx * along * 1.15; p.v.z += nz * along * 1.15; p.v.y += Math.min(2.6, along * .3); p.w.x += nz * along * 2.2; p.w.z -= nx * along * 2.2; }
      }
    },
    reset() { all.forEach(home); for (const s of sets) s.dirty = true; },
    update(dt, player) {
      const live = all.filter((p) => p.awake);
      for (const p of live) {
        const far = Math.max(1.2, p.v.length() * dt + .6);
        p.near = boxes.filter((k) => !(p.at.y < k.low) && p.at.x > k.x0 - far && p.at.x < k.x1 + far && p.at.z > k.z0 - far && p.at.z < k.z1 + far);
        p.others = crates.filter((o) => o !== p && Math.abs(o.at.x - p.at.x) < far + .6 && Math.abs(o.at.z - p.at.z) < far + .6);
        p.ground = floorAt(p.at.x, p.at.z, p.at.y);
      }
      const steps = Math.min(8, Math.max(1, Math.round(dt / STEP)));
      if (dt > 0) for (let i = 0; i < steps; i++) for (const p of live) solve(p, Math.min(dt, .067) / steps);
      for (const p of live) {
        // ゆっくりのまま2秒たったら、小さなゆれが残っていても止める
        p.slow = p.v.lengthSq() < .06 && p.w.lengthSq() < 1 ? (p.slow || 0) + dt : 0;
        const quiet = p.slow > 2 || p.v.lengthSq() < .02 && p.w.lengthSq() < .25;
        p.still = quiet ? p.still + dt : 0;
        if (p.still > .35) { p.awake = false; p.v.set(0, 0, 0); p.w.set(0, 0, 0); }
        if (p.at.y < -3) home(p);
      }
      // 離れてしばらくしたら片づける（見ている前では動かさない）
      for (const p of all) if (p.moved && !p.awake) { p.away = Math.hypot(p.at.x - player.x, p.at.z - player.z) > 38 && Math.hypot(p.home.x - player.x, p.home.z - player.z) > 38 ? p.away + dt : 0; if (p.away > 6) { home(p); for (const s of sets) s.dirty = true; } }
      for (const s of sets) {
        if (!s.dirty && !s.list.some((p) => p.awake || p.still)) continue;
        s.list.forEach((p, i) => { a.set(0, -p.kind.mid, 0).applyQuaternion(p.q).add(p.at); m.compose(a, p.q, one); for (const e of s.meshes) e.setMatrixAt(i, m); if (!p.awake) p.still = 0; });
        for (const e of s.meshes) e.instanceMatrix.needsUpdate = true;
        s.dirty = false;
      }
    },
  };
}
