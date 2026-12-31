// 建物の屋根の高さ。モデルの形から読み取り、空を飛ぶときの当たり判定と、屋根への着地に使う。
import { primitives } from './world.js';
import { deckAt } from './river.js';

const CELL = .25, STEP = .45;
const BUILDING = /office|commercial|apartment|convenience|townhouse|police|ramen|parking|bath|school|fire/;

// 1種類の建物を真上から見て、マスごとにいちばん高い面を記録する
function scan(prims, { min, max }) {
  const w = Math.ceil((max[0] - min[0]) / CELL) + 1, d = Math.ceil((max[2] - min[2]) / CELL) + 1, top = new Float32Array(w * d);
  for (const { geometry: g } of prims) {
    const p = g.attributes.position, ix = g.index, n = ix ? ix.count : p.count, at = (i) => (ix ? ix.getX(i) : i);
    for (let i = 0; i < n; i += 3) {
      const a = at(i), b = at(i + 1), c = at(i + 2);
      const ax = (p.getX(a) - min[0]) / CELL, az = (p.getZ(a) - min[2]) / CELL, bx = (p.getX(b) - min[0]) / CELL, bz = (p.getZ(b) - min[2]) / CELL, cx = (p.getX(c) - min[0]) / CELL, cz = (p.getZ(c) - min[2]) / CELL;
      const area = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (Math.abs(area) < 1e-4) continue;
      const ay = p.getY(a), by = p.getY(b), cy = p.getY(c);
      for (let z = Math.max(0, Math.ceil(Math.min(az, bz, cz))); z <= Math.min(d - 1, Math.max(az, bz, cz)); z++) for (let x = Math.max(0, Math.ceil(Math.min(ax, bx, cx))); x <= Math.min(w - 1, Math.max(ax, bx, cx)); x++) {
        const u = ((bx - x) * (cz - z) - (cx - x) * (bz - z)) / area, v = ((cx - x) * (az - z) - (ax - x) * (cz - z)) / area;
        if (u < -.001 || v < -.001 || u + v > 1.001) continue;
        const y = u * ay + v * by + (1 - u - v) * cy;
        if (y > top[z * w + x]) top[z * w + x] = y;
      }
    }
  }
  return (x, z) => {
    const i = Math.round((x - min[0]) / CELL), j = Math.round((z - min[2]) / CELL);
    return i < 0 || j < 0 || i >= w || j >= d ? 0 : top[j * w + i];
  };
}

export function buildHeights(root, layout, meta, groundY) {
  const maps = new Map(), roofs = [];
  for (const p of layout.placed) {
    if (!BUILDING.test(p.asset)) continue;
    if (!maps.has(p.asset)) maps.set(p.asset, scan(primitives(root, p.asset), meta[p.asset]));
    const { min, max } = meta[p.asset];
    roofs.push({ p, map: maps.get(p.asset), c: Math.cos(p.rot), n: Math.sin(p.rot), r: Math.hypot(Math.max(-min[0], max[0]), Math.max(-min[2], max[2])) });
  }
  // その場所のいちばん高い屋根。軒先より低いもの（植木鉢や段差）は数えない
  function roofAt(x, z) {
    let h = deckAt(x, z) ?? -Infinity; // 橋の上も、屋根と同じようにあつかう
    for (const { p, map, c, n, r } of roofs) {
      const dx = x - p.x, dz = z - p.z;
      if (Math.abs(dx) > r || Math.abs(dz) > r) continue;
      const y = map(dx * c - dz * n, dx * n + dz * c);
      if (y > 2.2) h = Math.max(h, p.y + y);
    }
    return h;
  }
  // 箱ごとに「これより上なら通れる」高さを決める。屋根の低いところに合わせ、それより高い部分は blocked が見る
  for (const b of layout.boxes) {
    if (!b.from) continue;
    if (!BUILDING.test(b.from.asset)) { b.deck = b.from.y + b.from.s * meta[b.from.asset].max[1]; continue; }
    const hs = [];
    for (let x = b.x0 + .3; x < b.x1; x += .6) for (let z = b.z0 + .3; z < b.z1; z += .6) hs.push(roofAt(x, z));
    hs.push(roofAt((b.x0 + b.x1) / 2, (b.z0 + b.z1) / 2));
    hs.sort((a, c) => a - c);
    b.deck = Math.max(3, hs[Math.floor(hs.length * .1)]);
  }
  const inside = (b, x, z) => x > b.x0 && x < b.x1 && z > b.z0 && z < b.z1;
  return {
    roofAt,
    // 高さ y にいるときの足もと。屋根より上にいれば屋根、下にいれば地面
    floorAt(x, z, y) {
      const h = roofAt(x, z), g = groundY(x, z);
      return h > g && y >= h - STEP ? h : g;
    },
    // 屋根の上の塔屋や機械、車庫の上の壁など、箱だけでは分からない壁
    blocked(x, z, y) {
      const d = deckAt(x, z);
      if (d !== null && y < d - STEP && d - .6 - groundY(x, z) < 1.7) return true; // 頭がつかえる橋の下
      const room = layout.rooms.find((r) => inside(r, x, z));
      if (!room && !layout.near(x, z).some((b) => b.tall && inside(b, x, z) && y > b.deck - STEP)) return false;
      if (room && y + 1.9 < room.y) return false;
      return roofAt(x, z) > y + STEP;
    },
    ceiling: (x, z, y) => { const r = layout.rooms.find((k) => inside(k, x, z)); if (r && y < r.y) return r.y - 2.6; const d = deckAt(x, z); return d !== null && y < d - STEP ? Math.max(groundY(x, z), d - 2.6) : Infinity; },
  };
}
