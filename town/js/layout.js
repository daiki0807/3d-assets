// 街の地図。単位は m、+X が東、+Z が南。道路の中心線を基準に、建物・木・電柱などの置き場所を決める。
import { ARCH, bedY, bridgeBoxes, inRiver, riverProps } from './river.js';

export const ROAD_X = [-60, 0, 60];
export const ROAD_Z = [-50, 0, 50, 150, 200]; // 50 と 150 のあいだに、さくら川
export const ROAD_HALF = 4.5; // 道路の中心から縁石まで
export const WALK = 3.2; // 歩道の幅
export const CURB = 0.15; // 歩道の高さ
export const LOT = ROAD_HALF + WALK; // 道路の中心から敷地まで
export const EDGE = { x: 84, z0: -76, z1: 224 }; // 街の外周
export const TERRACE = { x: 13, z0: -110, z1: -86, y: 2.55, stairX: 2.6, stairZ: -79 };

const S = 0, E = Math.PI / 2, N = Math.PI, W = -Math.PI / 2; // 建物の正面の向き

export const BLOCKS = [
  { id: 'office', x0: -60, z0: -50, x1: 0, z1: 0 },
  { id: 'shops', x0: 0, z0: -50, x1: 60, z1: 0 },
  { id: 'park', x0: -60, z0: 0, x1: 0, z1: 50 },
  { id: 'homes', x0: 0, z0: 0, x1: 60, z1: 50 },
  { id: 'paddy', x0: -60, z0: 150, x1: 0, z1: 200 },
  { id: 'south', x0: 0, z0: 150, x1: 60, z1: 200 },
].map(inset);
// 川をはさむ2つの区画。まん中を川が通る
export const SHORES = [{ x0: -60, z0: 50, x1: 0, z1: 150 }, { x0: 0, z0: 50, x1: 60, z1: 150 }].map(inset);
function inset(b) { return { ...b, x0: b.x0 + ROAD_HALF, z0: b.z0 + ROAD_HALF, x1: b.x1 - ROAD_HALF, z1: b.z1 - ROAD_HALF }; }
// 田んぼ [x0, z0, x1, z1]。あいだは、あぜ道
export const PADDIES = [-51.6, -36.6, -21.6].flatMap((x) => [158.6, 176].map((z) => [x, z, x + 13.4, z + 15.4]));

export const AREAS = [
  { name: '中央交差点', x0: -15, z0: -12, x1: 15, z1: 12 },
  { name: '山の神社', x0: -14, z0: -112, x1: 14, z1: -76 },
  { name: 'オフィス街', x0: -60, z0: -50, x1: 0, z1: 0 },
  { name: '商店街', x0: 0, z0: -50, x1: 60, z1: 0 },
  { name: 'さくら公園', x0: -60, z0: 0, x1: 0, z1: 50 },
  { name: '住宅街', x0: 0, z0: 0, x1: 60, z1: 50 },
  { name: '北通り', x0: -84, z0: -76, x1: 84, z1: -50 },
  { name: 'さくら川', x0: -86, z0: 73, x1: 86, z1: 126.5 },
  { name: '里の田んぼ', x0: -60, z0: 150, x1: 0, z1: 200 },
  { name: 'みなみ町', x0: 0, z0: 150, x1: 60, z1: 200 },
  { name: '川むこう通り', x0: -86, z0: 126.5, x1: 86, z1: 150 },
  { name: '里の南通り', x0: -86, z0: 150, x1: 86, z1: 226 },
  { name: '南通り', x0: -84, z0: 50, x1: 84, z1: 76 },
  { name: '西通り', x0: -86, z0: -50, x1: -60, z1: 50 },
  { name: '東通り', x0: 60, z0: -50, x1: 86, z1: 50 },
];

// 地図から移動できる場所（yaw はカメラの向き。0 で北を見る）
export const SPOTS = [
  { name: '中央交差点', x: 12, z: 6.5, yaw: 1.42 },
  { name: '商店街', x: 20, z: -6.4, yaw: -1.5 },
  { name: '銭湯「松の湯」', x: 33.6, z: -1.4, yaw: -.1 },
  { name: 'さくら消防署', x: -16.4, z: -1.2, yaw: .05 },
  { name: 'オフィス街', x: -30, z: -6.4, yaw: 1.5 },
  { name: 'さくら公園', x: -30, z: 38, yaw: 0 },
  { name: 'さくら小学校', x: 21.6, z: 51.5, yaw: 0 },
  { name: '住宅街', x: 30, z: 25, yaw: 1.57 },
  { name: '山の神社', x: 0, z: -72, yaw: 0 },
  { name: 'さくら川の川原', x: 20, z: 88, yaw: 1.2 },
  { name: '太鼓橋', x: -30, z: 77.6, yaw: 3.14 },
  { name: '里の田んぼ', x: -37.4, z: 152.6, yaw: 3.0 },
  { name: 'みなみ町', x: 8, z: 145.6, yaw: -2 },
];

// 建物の玄関など、一段高い床 { x0, z0, x1, z1, y }
const floors = [];

// 公園の砂の道 [x0, z0, x1, z1]
export const PATHS = [[-31.6, 32.4, -28.4, 42.3], [-42, 32.4, -17, 35.6], [-42, 16, -17, 18.6], [-44.6, 16, -42, 35.6], [-17, 16, -14.6, 35.6], [-27, 10.4, -24.6, 16], [-14.7, 24.6, -7.7, 27]];

export function buildLayout(meta) {
  const placed = []; // { asset, x, y, z, rot, s }
  const boxes = []; // 当たり判定 { x0, z0, x1, z1, tall, deck }。deck より上なら通れる（置いた物から作った箱は heights.js が決める）
  const lamps = [];
  const wires = [];

  const addBox = (x0, z0, x1, z1, tall = false, deck = 1.2, from = null) => boxes.push({ x0, z0, x1, z1, tall, deck, from });

  function put(asset, x, z, rot = 0, y = CURB, s = 1, solid = true) {
    const p = { asset, x, y, z, rot, s };
    placed.push(p);
    if (!solid) return p;
    const c = Math.cos(rot), n = Math.sin(rot);
    for (const [ax, az, bx, bz, wall] of meta[asset].boxes || []) {
      const xs = [], zs = [];
      for (const lx of [ax, bx]) for (const lz of [az, bz]) {
        xs.push(x + s * (lx * c + lz * n));
        zs.push(z + s * (-lx * n + lz * c));
      }
      const b = [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)];
      addBox(...b, !!wall || !/stone/.test(asset) && b[2] - b[0] > 2.5 && b[3] - b[1] > 2.5 && meta[asset].max[1] > 3 && !asset.includes('tree') && !asset.includes('bamboo'), 0, p);
    }
    return p;
  }

  // 建物を通り沿いに、正面を line にそろえて from〜to の間へ等間隔に並べる
  function row(facing, line, from, to, names) {
    const widths = names.map((n) => meta[n].max[0] - meta[n].min[0]);
    const gap = (to - from - widths.reduce((a, b) => a + b, 0)) / Math.max(1, names.length - 1);
    if (gap < 0.2) throw new Error(`敷地に入りません: ${names} (${gap.toFixed(2)}m)`);
    let t = from;
    return names.map((n, i) => {
      const { min, max } = meta[n];
      const along = facing === S || facing === W ? t - min[0] : t + max[0];
      const dir = facing === S || facing === E ? 1 : -1;
      const across = line - dir * max[2];
      t += widths[i] + gap;
      return facing === S || facing === N ? put(n, along, across, facing) : put(n, across, along, facing);
    });
  }

  const office = 'office_tower', comm = 'commercial_building', apt = 'apartment_building', konbini = 'convenience_store';
  const town = 'townhouse_shop', koban = 'police_box', ramen = 'ramen_shop', parking = 'parking_tower', bath = 'public_bath', school = 'elementary_school', fire = 'fire_station';

  // --- 4つの街区 ---
  const inX = 60 - LOT, inZ = 50 - LOT;
  row(S, -LOT, -inX, -LOT, [parking, office, fire]);
  row(N, -inZ, -inX, -LOT, [apt, comm, konbini, ramen]);
  const f = placed.find((p) => p.asset === fire);
  const rooms = [{ x0: f.x - 8, z0: f.z - 10, x1: f.x + 2.2, z1: f.z, y: f.y + 3.8 }]; // 中に入れる車庫。y は天井の高さ
  row(S, -LOT, LOT, inX, [konbini, ramen, bath, comm]);
  {
    const b = placed.find((p) => p.asset === bath);
    floors.length = 0;
    floors.push({ x0: f.x + 2.35, z0: f.z, x1: f.x + 5.65, z1: f.z + 1.35, y: f.y + .15 }, { x0: f.x - 3.7, z0: f.z - 10.9, x1: f.x - 2.35, z1: f.z - 10, y: f.y + .15 });
    floors.push({ x0: b.x - 2.25, z0: b.z + 4.6, x1: b.x + 2.25, z1: b.z + 6.8, y: b.y + .31 }, { x0: b.x - 2.75, z0: b.z + 4.6, x1: b.x + 2.75, z1: b.z + 7.25, y: b.y + .16 });
  }
  row(N, -inZ, LOT, inX, [office, apt, town, ramen]);
  row(N, LOT, LOT, inX, [koban, town, town, comm, konbini]);
  row(S, inZ, LOT, inX, [school, town, ramen]);
  {
    const b = placed.find((p) => p.asset === school);
    for (const [w, d, y] of [[2.75, 4.83, .5], [2.91, 5.15, .34], [3.07, 5.47, .17]]) floors.push({ x0: b.x - w, z0: b.z + 2.2, x1: b.x + w, z1: b.z + d, y: b.y + y });
    put('sakura_tree', b.x + 12.1, b.z + 5.5, 1, CURB, .6);
  }

  // --- 外周の通り ---
  const oz = 50 + LOT, ox = 60 + LOT;
  row(S, -oz, -80, -8, [apt, town, comm, konbini, office, ramen]);
  row(S, -oz, 8, 80, [comm, town, apt, ramen, town, parking]);
  // 川の手前。橋へ続く道のところはあける
  row(N, oz, -52, -8, [town, ramen, konbini, comm]);
  row(N, oz, 8, 52, [town, office, town, konbini]);
  put(comm, -75, oz + meta[comm].max[2], N); put(comm, 75, oz + meta[comm].max[2], N);
  // 川のむこう
  const bz = 150 - LOT, sz = 200 + LOT;
  row(S, bz, -52, -8, [town, apt, ramen, konbini]);
  row(S, bz, 8, 52, [comm, town, apt, ramen]);
  put(town, -75, bz - meta[town].max[2], S); put(konbini, 75.5, bz - meta[konbini].max[2], S);
  row(N, 150 + LOT, LOT, inX, [town, comm, town, ramen, town]);
  row(S, 200 - LOT, LOT, inX, [town, apt, town, konbini]);
  row(N, sz, -82, -8, [town, apt, ramen, konbini, comm, apt]);
  row(N, sz, 8, 82, [apt, town, office, town, konbini, comm]);
  row(E, -ox, 154, 197, [town, comm, town, ramen]);
  row(W, ox, 154, 197, [ramen, town, comm, town]);
  row(E, -ox, -46, 46, [comm, town, office, town, apt, ramen, konbini]);
  row(W, ox, -46, 46, [apt, konbini, town, comm, ramen, office, town]);

  // --- さくら公園 ---
  put('bus_stop_corner', -30, LOT + 1.4, N);
  const P = (a, x, z, r = 0, s = 1) => put(a, x, z, r, CURB, s);
  [[-47, 15, .3], [-40, 20.5, 2], [-20, 15.5, 4], [-13, 22, 1], [-14, 35, 5], [-22, 38.5, 3], [-40, 38, 2.6], [-47.5, 30, .9]].forEach(([x, z, r]) => P('sakura_tree', x, z, r));
  [[-12, 12.5, 1], [-49, 39.5, 3]].forEach(([x, z, r]) => P('broadleaf_tree', x, z, r));
  [[-49, 21.5, 0], [-50, 25, 1.4], [-46.5, 23.8, 2.6]].forEach(([x, z, r]) => P('bamboo_grove', x, z, r, .9));
  [[-37.6, 22.5, .4, 1], [-22.6, 28.5, 2.2, .85], [-36.5, 30.6, 4, .6]].forEach(([x, z, r, s]) => P('mossy_boulder', x, z, r, s));
  for (let i = 0; i < 9; i++) P('hydrangea_bush', -50 + i * 2.1, 9.6, i * 1.7, .9);
  for (let i = 0; i < 6; i++) P('hydrangea_bush', -19 + i * 2, 41, i * 2.1, .9);
  const pond = { x: -30, z: 26, rx: 6.4, rz: 4.6 };
  for (const k of [1, .8, .5]) { // 楕円を重ねた箱で近似
    const w = pond.rx * k, h = pond.rz * Math.sqrt(1 - k * k * .92);
    addBox(pond.x - w, pond.z - h, pond.x + w, pond.z + h);
  }
  const benches = [[-30, 34.4, Math.PI], [-24.5, 34.4, Math.PI], [-35.5, 34.4, Math.PI], [-30, 17.4, 0]].map(([x, z, rot]) => ({ x, z, rot }));

  // --- 路地の木 ---
  [[-46, -25, 0], [-12, -25.5, 2]].forEach(([x, z, r]) => put('broadleaf_tree', x, z, r, CURB, .75));
  [[47, 25, 3]].forEach(([x, z, r]) => put('sakura_tree', x, z, r, CURB, .8));
  put('broadleaf_tree', 23.5, -28.6, 1, CURB, .7);
  [[12, 21, 0], [14, 21.6, 2], [38, 27.5, 1], [-30, -22.6, 2], [20, -26, 1]].forEach(([x, z, r]) => put('hydrangea_bush', x, z, r, CURB, .9));

  // --- 外周の並木（街の端の目かくし） ---
  const rim = [];
  for (let x = -84; x <= 84; x += 12) { if (Math.abs(x) > 14) rim.push([x, -80]); rim.push([x + 4, 230]); }
  for (let z = -66; z <= 220; z += 12) { if (Math.abs(z - 100) > 27) rim.push([-88, z]); if (Math.abs(z - 95) > 27) rim.push([88, z + 5]); }
  rim.forEach(([x, z], i) => { const p = put(i % 3 ? 'cedar_tree' : 'broadleaf_tree', x, z, i * 1.9, .1, .95 + (i % 5) * .09, false); p.far = true; });

  // --- さくら川。両岸の桜並木、川石、ススキ ---
  boxes.push(...bridgeBoxes());
  for (const p of riverProps()) put(p.asset, p.x, p.z, p.rot, bedY(p.x, p.z) - .03, p.s, p.solid);
  for (const bx of [-60, 0, 60]) placed.push({ asset: 'bridge_road', x: bx, y: 0, z: 100, rot: 0, s: 1 });
  placed.push({ asset: 'bridge_arch', x: ARCH.x, y: 0, z: 100, rot: 0, s: 1 });
  [-81, -72.5, -50, -40.5, -20.5, -11, 11.5, 21, 30.5, 40, 50, 72.5, 81].forEach((x, i) => {
    put('sakura_tree', x, 78.3, i * 1.7, CURB, .78 + (i % 3) * .06);
    if (i % 4 !== 2) put('sakura_tree', x + 1.5, 121.8, i * 2.3 + 1, CURB, .78 + ((i + 1) % 3) * .06);
  });
  for (const z of [77.95, 122.05]) for (const x of [-35.5, 25.7, 35.2]) benches.push({ x, z, rot: z < 100 ? 0 : Math.PI });

  benches.forEach((b) => addBox(b.x - .9, b.z - .3, b.x + .9, b.z + .3));

  // 川べりの街灯
  const posts = [];
  for (const [z, inner] of [[79.2, 1], [120.8, -1]]) for (const x of [-68.5, -53.5, -34, -26, -8.8, 8.8, 25.7, 35.3, 53.5, 68.5]) { posts.push([x, z]); addBox(x - .1, z - .1, x + .1, z + .1); lamps.push([x, 3.5, z + inner * .3]); }

  // --- 里の田んぼ ---
  for (const [x0, z0, x1, z1] of PADDIES) for (const f of [[x0 - .8, z0 - .8, x1 + .8, z0], [x0 - .8, z1, x1 + .8, z1 + .8], [x0 - .8, z0, x0, z1], [x1, z0, x1 + .8, z1]]) floors.push({ x0: f[0], z0: f[1], x1: f[2], z1: f[3], y: CURB + .12 });
  put('broadleaf_tree', -9.6, 190.4, 2, CURB, .8);
  [[-9.8, 159], [-9.6, 161.2], [-9.9, 186.6]].forEach(([x, z], i) => put('hydrangea_bush', x, z, i * 2, CURB, .8));
  [[12, 174.5, 1], [47.5, 176, 2.4]].forEach(([x, z, r]) => put('sakura_tree', x, z, r, CURB, .8));
  [[20, 175, 0], [22, 174.6, 1], [33, 176, 2], [40, 174.8, 1.4]].forEach(([x, z, r]) => put('hydrangea_bush', x, z, r, CURB, .9));

  // --- 神社 ---
  const T = TERRACE;
  [[-10, -89.5, 0], [10, -89.5, 2], [-10.5, -98, 1], [10.5, -98, 3], [-9, -107, 5], [9, -107, 4]].forEach(([x, z, r]) => put('cedar_tree', x, z, r, T.y));
  [[-5.5, -90, 1], [5.5, -90, 2.5]].forEach(([x, z, r]) => put('mossy_boulder', x, z, r, T.y, .5));
  [[-4.6, -80, 1], [4.6, -80, 3], [-4.6, -83, 2], [4.6, -83, 0]].forEach(([x, z, r]) => put('hydrangea_bush', x, z, r, .15));
  addBox(-2.7, -105.2, 2.7, -100.6, false, T.y + 5.5); // 社殿
  for (const [z, w] of [[-77.6, 2.9], [-88, 2.3]]) for (const sx of [-1, 1]) addBox(sx * w - .22, z - .22, sx * w + .22, z + .22, false, z < -80 ? T.y + 4 : 5.6); // 鳥居の柱

  // --- 電柱・街灯と電線 ---
  function poleLine(points, rot) {
    let prev = null;
    for (const [x, z] of points) {
      put('utility_pole', x, z, rot);
      lamps.push([x + Math.sin(rot) * 1.76, 5.55 + CURB, z + Math.cos(rot) * 1.76]);
      if (prev) wires.push([prev, [x, z]]);
      prev = [x, z];
    }
  }
  const c = ROAD_HALF + .55;
  const xs = [-76, -52, -31, -10.5, 10.5, 31, 52, 76];
  poleLine(xs.filter((x) => Math.abs(x) < 55).map((x) => [x, -c]), S);
  poleLine(xs.map((x) => [x, -50 - c]), S);
  poleLine(xs.map((x) => [x, 50 + c]), N);
  poleLine([-41, -25, -10, 10, 25, 41].map((z) => [-c, z]), E);
  poleLine([-41, -22, 0, 22, 41].map((z) => [-60 - c, z]), E);
  poleLine([-41, -22, 0, 22, 41].map((z) => [60 + c, z]), W);
  poleLine(xs.map((x) => [x, 150 - c]), S);
  poleLine(xs.map((x) => [x, 200 + c]), N);
  poleLine([160, 175, 190].map((z) => [-c, z]), E);
  poleLine([160, 178, 194].map((z) => [-60 - c, z]), E);
  poleLine([160, 178, 194].map((z) => [60 + c, z]), W);

  // --- 中央交差点の信号（正面の向きごとに4本） ---
  const signals = [S, E, N, W].map((rot) => {
    const f = [Math.sin(rot), Math.cos(rot)], a = [Math.cos(rot), -Math.sin(rot)], d = 5.25;
    const x = -f[0] * d - a[0] * d, z = -f[1] * d - a[1] * d;
    addBox(x - .3, z - .3, x + .3, z + .3, false, 6.6);
    return { x, z, rot, group: rot === S || rot === N ? 'NS' : 'EW' };
  });

  // --- 止まっている車 ---
  const parked = [];
  const park = (model, x, z, rot, y, color) => {
    parked.push({ model, x, y, z, rot, color });
    if (y < 1) {
      const m = meta[model], q = Math.abs(Math.sin(rot)) > .5, hx = q ? m.max[2] : m.max[0], hz = q ? m.max[0] : m.max[2];
      addBox(x - hx, z - hz, x + hx, z + hz, false, m.max[1] + .2);
    }
  };
  placed.filter((p) => p.asset === parking).forEach((p, k) => {
    const list = [['suv', 2.6, -1, 0], ['kei', 2.7, -1, 1], ['sedan', -.4, -.8, 1], ['sedan', 2.6, .2, 2], ['suv', .2, -.6, 2], ['kei', 2.4, -.5, 3], ['suv', -.6, 1.2, 3]];
    list.forEach(([m, lx, lz, floor], i) => {
      const co = Math.cos(p.rot), si = Math.sin(p.rot);
      park(m, p.x + lx * co + lz * si, p.z - lx * si + lz * co, p.rot + (i % 2 ? Math.PI : 0), p.y + (floor ? floor * 3.1 + .17 : .2), i + k * 3);
    });
  });
  park('kei', -36, -26, E, CURB, 1);
  park('sedan', 45, -26.4, W, CURB, 4);
  park('kei', 30.5, 21.4, W, CURB, 6);
  park('kei', 27, 175.4, W, CURB, 2);

  // --- 道ばたの小物。人の通り道（縁石から1〜2.9m）をあけて、車道ぎわか店の前に置く ---
  const e = ROAD_HALF + .45, rail = ROAD_HALF + .32;
  const bike = (x, z, rot, color, y = CURB) => { put('bicycle', x, z, rot, y).color = color; };
  // 駐輪場と自転車。前輪を台にさす
  put('cycle_shelter', -18, 10.4, N);
  [-1.55, -.93, .31, 1.55].forEach((x, i) => { placed.push({ asset: 'bicycle', x: -18 - x, y: CURB + .012, z: 10.4 - .2, rot: S, s: 1, color: i }); });
  [[18.5, -9.5, N, 4], [19.1, -9.6, N, 1], [41.05, 9.7, S, 2], [13.45, 9.8, S, 3], [21.9, 9.8, S, 0], [-26.9, -40.4, S, 5], [36.7, 40.2, N, 2]].forEach((b) => bike(...b));
  [[18.4, -e - .1, N], [14.6, e + .1, S], [-26.5, -50 + e + .1, S]].forEach(([x, z, r]) => put('postbox', x, z, r));
  // 標識は、左側を走る車から見える向き
  [[-e, -39.4, S], [50, -e, W], [e, 39.4, N], [-50, e, E]].forEach(([x, z, r]) => put('sign_stop', x, z, r));
  [[16, -e, W], [-44, -e, W], [44, e, E], [-14, e, E], [e, 15, N], [-e, -16, S]].forEach(([x, z, r]) => put('sign_speed30', x, z, r));
  [[-9, -50 - e, W], [9, 50 + e, E], [60 + e, -9, N], [-60 - e, 9, S]].forEach(([x, z, r]) => put('sign_crosswalk', x, z, r));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) put('curve_mirror', sx * (60 + e + .3), sz * (50 + e + .3), Math.atan2(-sx, -sz));
  [12.3, 16.3, 27, 31].forEach((x) => put('guardrail', x, 50 - rail, S)); // 小学校の前
  [14.5, 18.5, 31, 35].forEach((z) => put('guardrail', -rail, z, E)); // 公園のわき
  [21, 25, 29].forEach((z) => put('guardrail', rail, z, W));
  // 川のむこう
  const gap = (z, n) => { // 建物と建物のすき間の、まん中の x
    const list = placed.filter((p) => Math.abs(p.z - z) < 6 && p.x > (n < 0 ? -55 : 5) && p.x < (n < 0 ? -5 : 55) && /shop|store|building|office/.test(p.asset)).sort((a, b) => a.x - b.x), i = Math.abs(n), h = (p) => (meta[p.asset].max[0] - meta[p.asset].min[0]) / 2;
    return (list[i - 1].x + h(list[i - 1]) + list[i].x - h(list[i])) / 2;
  };
  [[gap(162, 1), 158.3, S, 1], [gap(162, 3), 158.4, S, 5], [gap(137, -1), 141.6, N, 0], [gap(137, 2), 141.5, N, 3]].forEach((b) => bike(...b));
  [[14, 150 + e + .1, S], [-14, 150 - e - .1, N]].forEach(([x, z, r]) => put('postbox', x, z, r));
  [[16, 150 - e, W], [-44, 150 - e, W], [44, 150 + e, E], [e, 170, N], [-e, 184, S]].forEach(([x, z, r]) => put('sign_speed30', x, z, r));
  [[-9, 150 - e, W], [9, 200 + e, E]].forEach(([x, z, r]) => put('sign_crosswalk', x, z, r));
  for (const sx of [-1, 1]) put('curve_mirror', sx * (60 + e + .08), 200 + e + .08, Math.atan2(-sx, -1));
  [['nobori_ramen', 44.2, 142.05, S], ['nobori_welcome', 27.5, 157.98, S], ['nobori_open', -9.6, 142.05, S]].forEach(([n, x, z, r]) => put(n, x, z, r));
  put('shop_board', 12.5, 158.1, N);
  // 店先
  [['nobori_ramen', 20.35, -7.95, S], ['nobori_ramen', -13.95, -42.05, S], ['nobori_ramen', 46.1, 42.05, S], ['nobori_welcome', 43.2, -7.95, S], ['nobori_welcome', 31.2, 7.98, S], ['nobori_open', 40.6, 7.98, S], ['nobori_open', -15.2, -42.05, S]].forEach(([n, x, z, r]) => put(n, x, z, r));
  [[15.6, 8.1, N], [24.1, 8.1, N], [42.9, 41.9, S], [38.8, -41.9, N]].forEach(([x, z, r]) => put('shop_board', x, z, r));
  // 攻撃で飛ぶコーンと段ボール { asset, x, y, z, rot }
  const loose = [];
  const cone = (x, z, y = groundY(x, z)) => loose.push({ asset: 'traffic_cone', x, y, z, rot: x * 3.7 + z });
  const crate = (x, z, rot = 0, up = 0) => loose.push({ asset: 'cardboard_box', x, y: groundY(x, z) + up * .3, z, rot });
  for (let i = 0; i < 6; i++) cone(16 + i * 1.7, 4.05); // 道路わきの工事
  [[-50.6, -4.95], [-42.4, -4.95], [-27.8, 11.4], [-23.9, 11.4], [18.9, 45.9], [24.3, 45.9], [-36.3, 41.9], [-32.3, 41.9]].forEach(([x, z]) => cone(x, z));
  [[23.2, 8.3, .2], [23.2, 8.3, .32, 1], [-7.85, -31.2, 1.5], [-7.85, -30.6, 1.62], [-7.85, -30.9, 1.5, 1], [-7.9, -28, 1.3], [7.9, -26, 1.5], [7.9, -25.4, 1.7], [7.9, -25.7, 1.6, 1]].forEach((c) => crate(...c));
  [[-8.9, 74.6], [8.9, 74.6], [-51.4, 125.4]].forEach(([x, z]) => cone(x, z));
  [[7.9, 176, .3], [7.95, 176.5, .5], [7.9, 176.2, .4, 1]].forEach((c) => crate(...c));
  // 公園の芝生に積んだ段ボールの山
  for (let row = 0; row < 4; row++) for (let i = 0; i < 4 - row; i++) crate(-34.3 + (i - (3 - row) / 2) * .49, 40.4, (i % 2 - .5) * .05, row);

  // --- さがしもの ---
  const treasures = [
    { id: 'gohei', name: '御幣（ごへい）', hint: '山の神社の、社殿の前', x: 0, z: -98.4, y: T.y },
    { id: 'kaguraSuzu', name: '神楽鈴（かぐらすず）', hint: '商店街のうらの路地', x: 27, z: -25.4, y: CURB },
    { id: 'kitsuneMask', name: '狐面（きつねめん）', hint: 'オフィス街の立体駐車場の1階', x: placed.find((p) => p.asset === parking).x + .6, z: placed.find((p) => p.asset === parking).z - 1.5, y: CURB + .2 },
    { id: 'hitodama', name: '霊火（ひとだま）', hint: 'さくら公園の竹やぶのそば', x: -44, z: 25.6, y: CURB },
  ];

  // 当たり判定は、いる場所の近くの箱だけを調べる
  const cells = new Map(), CELL = 8, none = [];
  for (const b of boxes) for (let i = Math.floor((b.x0 - 1) / CELL); i <= Math.floor((b.x1 + 1) / CELL); i++) for (let j = Math.floor((b.z0 - 1) / CELL); j <= Math.floor((b.z1 + 1) / CELL); j++) { const k = i * 1000 + j; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(b); }
  const near = (x, z) => cells.get(Math.floor(x / CELL) * 1000 + Math.floor(z / CELL)) || none;

  return { near, posts, placed, boxes, loose, lamps, wires, signals, parked, benches, pond, treasures, rooms };
}

// 足もとの高さ
export function groundY(x, z) {
  if (inRiver(x, z)) return bedY(x, z); // 橋の上は heights.js が見る
  for (const f of floors) if (x > f.x0 && x < f.x1 && z > f.z0 && z < f.z1) return f.y;
  const T = TERRACE;
  if (Math.abs(x) < T.x && z < T.z1 && z > T.z0) return T.y;
  if (Math.abs(x) < T.stairX && z <= T.stairZ && z >= T.z1) return CURB + (T.y - CURB) * (T.stairZ - z) / (T.stairZ - T.z1);
  const onRoad = Math.abs(x) < 60 + ROAD_HALF && z > -50 - ROAD_HALF && z < 200 + ROAD_HALF
    && !BLOCKS.some((b) => x > b.x0 && x < b.x1 && z > b.z0 && z < b.z1) && !SHORES.some((b) => x > b.x0 && x < b.x1 && z > b.z0 && z < b.z1);
  return onRoad ? 0 : CURB;
}

// 歩ける範囲
export function inBounds(x, z) {
  if (Math.abs(x) < 12.6 && z < -74) return z > TERRACE.z0 + .5;
  return Math.abs(x) < EDGE.x && z > EDGE.z0 && z < EDGE.z1;
}

// 角の丸い長方形の周回コース。at(s) で位置と向きを返す
export function makeLoop(x0, z0, x1, z1, r, clockwise) {
  // clockwise: 上から見て（北が上）時計回り
  const w = x1 - x0 - 2 * r, h = z1 - z0 - 2 * r, q = Math.PI * r / 2;
  const segs = [
    { len: w, f: (t) => [x0 + r + t, z0, 1, 0] },
    { len: q, f: (t) => arc(x1 - r, z0 + r, -Math.PI / 2 + t / r) },
    { len: h, f: (t) => [x1, z0 + r + t, 0, 1] },
    { len: q, f: (t) => arc(x1 - r, z1 - r, t / r) },
    { len: w, f: (t) => [x1 - r - t, z1, -1, 0] },
    { len: q, f: (t) => arc(x0 + r, z1 - r, Math.PI / 2 + t / r) },
    { len: h, f: (t) => [x0, z1 - r - t, 0, -1] },
    { len: q, f: (t) => arc(x0 + r, z0 + r, Math.PI + t / r) },
  ];
  const arc = (cx, cz, a) => [cx + r * Math.cos(a), cz + r * Math.sin(a), -Math.sin(a), Math.cos(a)];
  const length = 2 * (w + h) + 4 * q;
  return {
    length,
    at(s) {
      let t = ((clockwise ? s : -s) % length + length) % length;
      for (const g of segs) {
        if (t <= g.len) {
          const [x, z, dx, dz] = g.f(t), k = clockwise ? 1 : -1;
          return { x, z, dx: dx * k, dz: dz * k };
        }
        t -= g.len;
      }
      return this.at(0);
    },
  };
}
