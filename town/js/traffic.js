// 信号・車・通行人。どれも毎フレーム動かす。
import * as THREE from 'three';
import { makeLoop, BLOCKS, SHORES, ROAD_HALF, CURB, groundY } from './layout.js';
import { ARCH, deckAt } from './river.js';
import { primitives, instanced } from './world.js';
import { PEOPLE, createCrowdSets } from './people.js';

const PAINTS = [0xf2f2ef, 0x20242c, 0x8d1f24, 0x2b4a78, 0xb9bec5, 0x3f5d52, 0xd8c9a6, 0x56606e];
const UP = new THREE.Vector3(0, 1, 0), ONE = new THREE.Vector3(1, 1, 1);
const m1 = new THREE.Matrix4(), m2 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3();

// --- 信号 ---
export function createSignals(scene, root, signals) {
  const lens = { NS: {}, EW: {} };
  for (const group of ['NS', 'EW']) {
    const list = signals.filter((s) => s.group === group);
    const prims = primitives(root, 'traffic_light').map((p) => {
      const k = /Signal_(\w+)/.exec(p.material.name)?.[1];
      if (!k) return p;
      const material = p.material.clone();
      lens[group][k] = { material, color: material.color.clone(), emissive: material.emissive.clone() };
      return { ...p, material };
    });
    const ms = instanced(prims, list.length);
    list.forEach((s, i) => ms.forEach((im) => im.setMatrixAt(i, m1.compose(v.set(s.x, CURB, s.z), q.setFromAxisAngle(UP, s.rot), ONE))));
    scene.add(...ms);
  }
  const state = { NS: '', EW: '' };
  return {
    state,
    update(t) {
      const c = t % 32;
      const next = { EW: c < 12 ? 'Green' : c < 14.5 ? 'Yellow' : 'Red', NS: c < 16 ? 'Red' : c < 28 ? 'Green' : c < 30.5 ? 'Yellow' : 'Red' };
      for (const g of ['NS', 'EW']) {
        if (state[g] === next[g]) continue;
        state[g] = next[g];
        for (const [k, L] of Object.entries(lens[g])) {
          const on = k === next[g];
          L.material.color.copy(L.color).multiplyScalar(on ? 1 : .12);
          L.material.emissive.copy(L.emissive).multiplyScalar(on ? 1 : .02);
        }
      }
    },
  };
}

// --- 車 ---
export function createCars(scene, root, meta, parked, signals) {
  // 左側通行。街区を左折で回るコースと、外周を右折で回るコースは交わらない
  const loops = [...BLOCKS, ...SHORES].map((b, i) => {
    const o = ROAD_HALF / 2, loop = makeLoop(b.x0 - o, b.z0 - o, b.x1 + o, b.z1 + o, 4, false);
    if (i > 3) return loop; // 信号と「止まれ」があるのは、北の4つの街区
    let best = 1e9;
    for (let s = 0; s < loop.length; s += .5) { const p = loop.at(s), d = Math.hypot(p.x, p.z); if (d < best) { best = d; loop.center = s; } }
    for (let s = loop.center - 4; ; s -= .1) {
      const p = loop.at(s);
      if (Math.max(Math.abs(p.x), Math.abs(p.z)) > 9.3) { loop.stop = ((s % loop.length) + loop.length) % loop.length; loop.group = Math.abs(p.dx) > .5 ? 'EW' : 'NS'; break; }
    }
    // 外周の通りへ出る手前（「止まれ」の標識のところ）
    for (let s = 0; s < loop.length; s += .1) {
      const p = loop.at(s), q = loop.at(s + .1), out = (k) => (Math.abs(k.z) < 4 ? Math.abs(k.x) - 60 : Math.abs(k.x) < 4 ? Math.abs(k.z) - 50 : -99);
      if (out(p) < -9.7 && out(p) > -11 && out(q) >= -9.7) { loop.halt = s; break; }
    }
    return loop;
  });
  loops.push(makeLoop(-60 - 2.25, -50 - 2.25, 60 + 2.25, 200 + 2.25, 5, true));
  const cars = [], models = ['sedan', 'suv', 'kei'];
  loops.forEach((loop, i) => {
    const n = loop === loops.at(-1) ? 6 : 2;
    for (let k = 0; k < n; k++) cars.push({ loop, s: loop.length * (k / n + .13 * i), v: 0, max: 7 + (k * 1.7 + i) % 2.2, model: models[(i + k) % 3], color: i * 2 + k + 1, spin: 0, moving: true, wait: 0 });
  });
  parked.forEach((p) => cars.push({ ...p, moving: false, spin: 0 }));

  const sets = {};
  for (const name of models) {
    const list = cars.filter((c) => c.model === name);
    const body = instanced(primitives(root, `${name}__Body`).map((p) => {
      if (!/_paint/.test(p.material.name)) return p;
      const material = p.material.clone(); material.color.set(0xffffff);
      return { ...p, material };
    }), list.length, { dynamic: true });
    const wheel = instanced(primitives(root, `${name}__Wheel`), list.length * 4, { dynamic: true, cast: false });
    for (const c of list) c.paint = new THREE.Color(PAINTS[c.color % PAINTS.length]);
    scene.add(...body, ...wheel);
    sets[name] = { list, body, wheel, wheels: Object.entries(meta[name].wheels), radius: meta[name].radius, half: meta[name].max[2] };
  }

  function place(c, i, set) {
    m1.compose(v.set(c.x, c.y, c.z), q.setFromAxisAngle(UP, c.rot), ONE);
    for (const b of set.body) {
      b.setMatrixAt(i, m1);
      if (/_paint/.test(b.material.name)) b.setColorAt(i, c.paint);
    }
    set.wheels.forEach(([id, p], k) => {
      // 右側の車輪は左の部品を半回転して使う
      const right = id[1] === 'R';
      m2.compose(v.set(p[0], p[1], p[2]), q.setFromEuler(e.set(right ? -c.spin : c.spin, right ? Math.PI : 0, 0, 'YXZ')), ONE).premultiply(m1);
      for (const w of set.wheel) w.setMatrixAt(i * 4 + k, m2);
    });
  }
  for (const set of Object.values(sets)) set.list.forEach((c, i) => { if (!c.moving) place(c, i, set); });

  const moving = cars.filter((c) => c.moving);
  return {
    moving, loops,
    update(dt, obstacles, visible) {
      for (const c of moving) {
        const { loop } = c, half = sets[c.model].half, len = loop.length;
        let room = 40;
        for (const o of moving) if (o !== c && o.loop === loop) room = Math.min(room, ((o.s - c.s) % len + len) % len - half - sets[o.model].half - 1.6);
        if (loop.stop !== undefined && signals.state[loop.group] !== 'Green') {
          const d = ((loop.stop - c.s) % len + len) % len - half;
          const canStop = d > c.v * c.v / 12;
          if (d > -.5 && (signals.state[loop.group] === 'Red' || canStop)) room = Math.min(room, d);
        }
        if (loop.halt !== undefined) { // 一時停止。1秒止まってから出る
          const d = ((loop.halt - c.s) % len + len) % len - half;
          if (d > 20) c.wait = 0;
          else if (d > -.6 && c.wait < 1) { room = Math.min(room, Math.max(0, d)); if (d < .5 && c.v < .3) c.wait += dt; }
        }
        for (const o of obstacles) {
          const dx = o.x - c.x, dz = o.z - c.z;
          if (dx * dx + dz * dz > 200) continue;
          const f = dx * c.dx + dz * c.dz, side = Math.abs(dx * c.dz - dz * c.dx);
          if (f > 0 && f < 14 && side < 1.5) room = Math.min(room, f - half - 1.3);
        }
        const p2 = loop.at(c.s + 5), bend = c.dx === undefined ? 1 : p2.dx * c.dx + p2.dz * c.dz;
        const target = Math.min(bend < .97 ? 4 : c.max, Math.sqrt(Math.max(0, room) * 7));
        c.v += THREE.MathUtils.clamp(target - c.v, -11 * dt, 2.6 * dt);
        if (room <= .05) c.v = 0;
        c.s += c.v * dt;
        const p = loop.at(c.s);
        Object.assign(c, p, { y: 0, rot: Math.atan2(p.dx, p.dz) });
        c.spin += c.v * dt / sets[c.model].radius;
      }
      for (const set of Object.values(sets)) {
        let count = 0;
        for (const c of set.list) if (visible(c.x, c.y + 1, c.z, 3.5)) place(c, count++, set);
        for (const b of set.body) {
          b.count = count;
          b.instanceMatrix.needsUpdate = true;
          if (b.instanceColor) b.instanceColor.needsUpdate = true;
        }
        for (const w of set.wheel) { w.count = count * 4; w.instanceMatrix.needsUpdate = true; }
      }
    },
    half: (c) => sets[c.model].half,
  };
}

// --- 通行人。体の形と動きは people.js ---
export function createPeople(scene, touch) {
  const people = [], o = ROAD_HALF + 1.95;
  const loops = BLOCKS.map((b) => makeLoop(b.x0 + 1.95, b.z0 + 1.95, b.x1 - 1.95, b.z1 - 1.95, 1.2, true));
  loops.push(makeLoop(-60 - o, -50 - o, 60 + o, 200 + o, 1.5, true));
  // 川べりの道
  for (const [x0, x1] of [[-50, -10], [10, 50]]) for (const z of [74.4, 123.4]) loops.push(makeLoop(x0, z, x1, z + 2.2, .9, true));
  loops.forEach((loop, i) => {
    const n = i === BLOCKS.length ? 14 : i > BLOCKS.length ? 3 : 5;
    for (let k = 0; k < n; k++) {
      const dir = k % 2 ? 1 : -1;
      people.push({ loop, dir, s: loop.length * ((k + .37 * i) / n), lane: dir * (.45 + .2 * ((k * .7) % 1)), speed: 1.05 + ((k * 5 + i * 3) % 7) * .08, model: PEOPLE[(k + i) % 4], phase: k * 1.3, amount: 1, y: CURB });
    }
  });
  // 立っている人
  [[-31.2, 7.3, Math.PI, 0], [-29.8, 7.2, Math.PI, 3], [-33.6, 21, -.9, 1], [-32.8, 20.3, -.4, 2], [2.2, -98, 2.8, 1], [20.4, -22.8, 2.2, 2], [47, 20.6, .4, 3], [ARCH.x + .8, 101, 1.6, 2], [ARCH.x + .8, 99.6, 1.4, 0], [-37.4, 175, .3, 1], [24, 81.6, .2, 3]]
    .forEach(([x, z, rot, m], i) => people.push({ x, z, rot, model: PEOPLE[m], phase: i, amount: 0, y: z < -86 ? 2.55 : deckAt(x, z) ?? groundY(x, z) }));

  const draw = createCrowdSets(scene, people, touch);
  return {
    people,
    update(dt, player, eye, visible) {
      for (const p of people) {
        if (!p.loop) continue;
        const at = p.loop.at(p.s), sx = -at.dz * p.lane, sz = at.dx * p.lane;
        p.x = at.x + sx; p.z = at.z + sz;
        const hx = at.dx * p.dir, hz = at.dz * p.dir;
        p.rot = Math.atan2(hx, hz);
        const dx = player.x - p.x, dz = player.z - p.z;
        const blocked = Math.abs(player.y - p.y) < 2 && Math.hypot(dx, dz) < 1.15 && dx * hx + dz * hz > 0;
        p.amount += ((blocked ? 0 : 1) - p.amount) * Math.min(1, dt * 8);
        if (!blocked) { p.s += p.dir * p.speed * dt; p.phase += dt * p.speed / p.stride; }
      }
      draw(dt, eye, visible);
    },
  };
}
