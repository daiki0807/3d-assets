// 信号・車・通行人。どれも毎フレーム動かす。
import * as THREE from 'three';
import { makeLoop, BLOCKS, ROAD_HALF, CURB } from './layout.js';
import { primitives, instanced } from './world.js';

const PAINTS = [0xf2f2ef, 0x20242c, 0x8d1f24, 0x2b4a78, 0xb9bec5, 0x3f5d52, 0xd8c9a6, 0x56606e];
const PEOPLE = ['salaryman', 'casual_woman', 'hoodie_youth', 'coat_woman'];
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
  const loops = BLOCKS.map((b) => {
    const o = ROAD_HALF / 2, loop = makeLoop(b.x0 - o, b.z0 - o, b.x1 + o, b.z1 + o, 4, false);
    let best = 1e9;
    for (let s = 0; s < loop.length; s += .5) { const p = loop.at(s), d = Math.hypot(p.x, p.z); if (d < best) { best = d; loop.center = s; } }
    for (let s = loop.center - 4; ; s -= .1) {
      const p = loop.at(s);
      if (Math.max(Math.abs(p.x), Math.abs(p.z)) > 9.3) { loop.stop = ((s % loop.length) + loop.length) % loop.length; loop.group = Math.abs(p.dx) > .5 ? 'EW' : 'NS'; break; }
    }
    return loop;
  });
  loops.push(makeLoop(-60 - 2.25, -50 - 2.25, 60 + 2.25, 50 + 2.25, 5, true));
  const cars = [], models = ['sedan', 'suv', 'kei'];
  loops.forEach((loop, i) => {
    const n = i === 4 ? 4 : 2;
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

// --- 人の部品。スカートで脚が短い人は、腰の高さから振れるように支点を上げる ---
const PARTS = ['Body', 'Arm_L', 'Arm_R', 'Leg_L', 'Leg_R'];
function personParts(root, meta, name) {
  return PARTS.map((part) => {
    const piv = [...meta[name].pivots[part]];
    let prims = primitives(root, `${name}__${part}`);
    if (part.startsWith('Leg') && piv[1] < .7) {
      const lift = .8 - piv[1];
      prims = prims.map((p) => ({ ...p, geometry: p.geometry.clone().translate(0, -lift, 0) }));
      piv[1] = .8;
    }
    return { part, piv, prims, stride: meta[name].pivots.Leg_L[1] < .7 ? .3 : .52 };
  });
}
const swing = (part, phase, amount, stride) => {
  const a = Math.sin(phase) * amount;
  return part === 'Leg_L' ? a * stride : part === 'Leg_R' ? -a * stride : part === 'Arm_L' ? -a * .5 : part === 'Arm_R' ? a * .38 : 0;
};

export function createAvatar(root, meta, name) {
  const g = new THREE.Group(), parts = personParts(root, meta, name).map((p) => {
    const n = new THREE.Group();
    n.position.set(...p.piv);
    p.prims.forEach((x) => { const k = new THREE.Mesh(x.geometry, x.material); k.castShadow = true; k.receiveShadow = true; n.add(k); });
    g.add(n);
    return { ...p, node: n };
  });
  let phase = 0, amount = 0;
  g.animate = (dt, speed, air) => {
    phase += dt * (speed > 4.5 ? 11.5 : 7.6) * (speed > .2 ? 1 : 0);
    amount += ((speed > .2 ? (speed > 4.5 ? 1.5 : 1) : 0) - amount) * Math.min(1, dt * 10);
    for (const p of parts) p.node.rotation.x = air ? (p.part === 'Leg_L' ? -.5 : p.part === 'Leg_R' ? .3 : p.part === 'Body' ? 0 : -.5) : swing(p.part, phase, amount, p.stride);
    parts[0].node.position.y = Math.abs(Math.cos(phase)) * .025 * amount;
  };
  return g;
}

export function createPeople(scene, root, meta) {
  const people = [], o = ROAD_HALF + 1.95;
  const loops = BLOCKS.map((b) => makeLoop(b.x0 + 1.95, b.z0 + 1.95, b.x1 - 1.95, b.z1 - 1.95, 1.2, true));
  loops.push(makeLoop(-60 - o, -50 - o, 60 + o, 50 + o, 1.5, true));
  loops.forEach((loop, i) => {
    const n = i === 4 ? 9 : 5;
    for (let k = 0; k < n; k++) {
      const dir = k % 2 ? 1 : -1;
      people.push({ loop, dir, s: loop.length * ((k + .37 * i) / n), lane: dir * (.45 + .2 * ((k * .7) % 1)), speed: 1.05 + ((k * 5 + i * 3) % 7) * .08, model: PEOPLE[(k + i) % 4], phase: k * 1.3, amount: 1, y: CURB });
    }
  });
  // 立っている人
  [[-31.2, 7.3, Math.PI, 0], [-29.8, 7.2, Math.PI, 3], [-33.6, 21, -.9, 1], [-32.8, 20.3, -.4, 2], [2.2, -98, 2.8, 1], [20.4, -22.8, 2.2, 2], [47, 20.6, .4, 3]]
    .forEach(([x, z, rot, m], i) => people.push({ x, z, rot, model: PEOPLE[m], phase: i, amount: 0, y: z < -86 ? 2.55 : CURB }));

  const sets = PEOPLE.map((name) => {
    const list = people.filter((p) => p.model === name);
    const parts = personParts(root, meta, name).map((p) => ({ ...p, meshes: instanced(p.prims, list.length, { dynamic: true }) }));
    parts.forEach((p) => scene.add(...p.meshes));
    return { list, parts };
  });
  return {
    people,
    update(dt, player, visible) {
      for (const p of people) {
        if (!p.loop) { p.phase += dt * 1.4; continue; }
        const at = p.loop.at(p.s), sx = -at.dz * p.lane, sz = at.dx * p.lane;
        p.x = at.x + sx; p.z = at.z + sz;
        const hx = at.dx * p.dir, hz = at.dz * p.dir;
        p.rot = Math.atan2(hx, hz);
        const dx = player.x - p.x, dz = player.z - p.z;
        const blocked = Math.hypot(dx, dz) < 1.15 && dx * hx + dz * hz > 0;
        p.amount += ((blocked ? 0 : 1) - p.amount) * Math.min(1, dt * 8);
        if (!blocked) { p.s += p.dir * p.speed * dt; p.phase += dt * p.speed * 5.4; }
      }
      for (const { list, parts } of sets) {
        let count = 0;
        for (const p of list) {
          if (!visible(p.x, p.y + 1, p.z, 1.6)) continue;
          const i = count++;
          m1.compose(v.set(p.x, p.y + Math.abs(Math.cos(p.phase)) * .02 * p.amount, p.z), q.setFromAxisAngle(UP, p.rot), ONE);
          for (const part of parts) {
            const idle = p.loop ? 0 : Math.sin(p.phase) * .03;
            const a = swing(part.part, p.phase, p.amount, part.stride) + (part.part.startsWith('Arm') ? idle : 0);
            m2.compose(v.set(...part.piv), q.setFromEuler(e.set(a, 0, 0)), ONE).premultiply(m1);
            for (const k of part.meshes) k.setMatrixAt(i, m2);
          }
        }
        for (const part of parts) for (const k of part.meshes) {
          k.count = count;
          k.instanceMatrix.needsUpdate = true;
        }
      }
    },
  };
}
