// 参道の石灯ろう。斬る・射る・ボスがぶつかると火がふくらみ、ひと呼吸おいて爆発して、まわりの敵を吹き飛ばす。しばらくすると元にもどる
import * as THREE from 'three';
import { masonry, skin, seeded, STONE } from './masonry.js';

// fuse 火がついてから爆発まで、reach 爆発の広さ、power 威力、lord 骸大将への威力、lift 打ち上げる速さ、back 元にもどるまでの秒、r 体がぶつかる太さ
export const LANTERN = { fuse: .42, reach: 4.3, power: 8, lord: 5, push: 9, lift: 7, back: 26, r: .46 };
const SPOTS = [-15, -7.5, 7.5, 15].flatMap(z => [[-4.3, z], [4.3, z]]).concat([[-13, 0], [13, 0]]), CHUNKS = 12;

/** 春日灯ろうの形（六角）。火袋の窓だけ光る */
function shape() {
  const m = masonry(), G = 0x93958e; m.turned([[0, 0], [.52, 0], [.52, .10], [.40, .17], [.34, .24], [.27, .27], [0, .27]], 6, G, STONE); m.turned([[.165, .25], [.150, .62], [.185, .66], [.185, .72], [.150, .76], [.160, 1.12]], 18, 0x8b8d86, STONE);
  m.turned([[0, 1.10], [.20, 1.10], [.40, 1.24], [.42, 1.34], [0, 1.34]], 6, G, STONE); for (let i = 0; i < 6; i++) { const a = (i + .5) / 6 * 6.283; m.box(.075, .36, .075, 0x8b8d86, STONE, Math.sin(a + .5236) * .262, 1.33, Math.cos(a + .5236) * .262, [0, a + .5236, 0], .012); }
  m.turned([[.215, 1.35], [.215, 1.67]], 6, 0x000000, 6); m.turned([[0, 1.67], [.30, 1.67], [.30, 1.70], [0, 1.70]], 6, G, STONE);
  // 笠。六つの角が反り上がる
  const cap = new THREE.LatheGeometry([[0, 1.70], [.58, 1.72], [.60, 1.79], [.42, 1.87], [.24, 1.98], [.12, 2.06], [0, 2.08]].map(([a, b]) => new THREE.Vector2(a, b)), 24), p = cap.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), r = Math.hypot(x, z), a = Math.atan2(x, z), k = Math.cos((((a % 1.0472) + 1.0472) % 1.0472) - .5236), c = ((1 - k) / .134); const s = .866 / k; p.setXYZ(i, x * s, p.getY(i) + .13 * c * c * (r / .6) ** 2, z * s); } cap.computeVertexNormals(); m.add(cap, G, STONE);
  m.turned([[0, 2.05], [.11, 2.07], [.13, 2.11], [.07, 2.14], [.12, 2.20], [.125, 2.26], [.07, 2.33], [0, 2.40]], 12, 0x8b8d86, STONE); return m.done();
}

/** fx は effects.js、act は { boom(場所, 青いか, 当たった数, 倒した数) } */
export function createLanterns(scene, horde, fx, act) {
  const n = SPOTS.length, rnd = seeded(5), heat = { value: 1 }, flame = { value: new THREE.Color(1, .42, .1) }, mat = skin(heat, flame), mesh = new THREE.InstancedMesh(shape(), mat, n), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), S = new THREE.Vector3(), v = new THREE.Vector3(), a = new THREE.Vector3(); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; scene.add(mesh);
  const list = SPOTS.map(([x, z], i) => ({ at: new THREE.Vector3(x, 0, z), yaw: rnd() * 6.3, lean: [(rnd() - .5) * .10, (rnd() - .5) * .10], state: 'lit', t: 0, rise: 1, seed: i * 1.7 }));
  // 火袋のまわりと地面の光。板を1回で描く
  const halo = new THREE.InstancedMesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { tint: flame }, vertexShader: 'attribute float k; varying vec2 p; varying float g; void main() { p = position.xy; g = k; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }', fragmentShader: 'uniform vec3 tint; varying vec2 p; varying float g; void main() { float d = length(p); if (d > 1.) discard; float a = pow(1. - d, 2.4); gl_FragColor = vec4(tint * a * g, 1.); }' }), n * 2), glow = new THREE.InstancedBufferAttribute(new Float32Array(n * 2), 1); halo.geometry.setAttribute('k', glow); halo.frustumCulled = false; halo.renderOrder = 4; scene.add(halo);
  const lamps = [0].map(() => { const l = new THREE.PointLight(0xffa04a, 0, 8, 1.7); l.userData.of = null; scene.add(l); return l; });
  // 砕けた石
  const rocks = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(.13, 0), new THREE.MeshStandardMaterial({ color: 0x777a72, roughness: .95, flatShading: true }), CHUNKS * 3), bits = Array.from({ length: CHUNKS * 3 }, () => ({ p: new THREE.Vector3(), v: new THREE.Vector3(), r: 0, w: 0, k: 1, t: 9 })); rocks.castShadow = true; rocks.frustumCulled = false; rocks.count = 0; scene.add(rocks); let next = 0;

  let deep = 0; const api = {
    list,
    /** 地の底（true）では、丸い石だたみのふちに並べて、紫の火にする */
    arrange(on) { deep = on ? 1 : 0; list.forEach((l, i) => { const a = (i + .5) / n * 6.283; on ? l.at.set(Math.sin(a) * 16.6, 0, Math.cos(a) * 16.6) : l.at.set(SPOTS[i][0], 0, SPOTS[i][1]); }); },
    /** at のまわり r の中にある灯ろうに火をつける */
    hit(at, r) { for (const l of list) if (l.state === 'lit' && Math.hypot(l.at.x - at.x, l.at.z - at.z) < r + .3) light(l); },
    reset() { for (const l of list) { l.state = 'lit'; l.t = 0; l.rise = 1; } for (const b of bits) b.t = 9; },
    /** hero は hero.js、shots は飛んでいる矢や弾（なければ空）、boss は骸大将、quake は広がる輪、omen は骸鬼の気配（0〜1） */
    update(dt, clock, hero, shots, boss, quake, omen) {
      if (deep) flame.value.setRGB(.34 + .66 * omen, .07, .95 - .68 * omen); else flame.value.setRGB(1 - .88 * omen, .42 + .1 * omen, .10 + .9 * omen); heat.value = 1.5 + .25 * Math.sin(clock * 9) * Math.sin(clock * 4.3) + omen * .8;
      const m = hero.moves[hero.move], swing = m && hero.clock >= m.hit[0] && hero.clock <= m.hit[1], beast = boss.state !== 'off' && boss.state !== 'dead' && boss.state !== 'rise';
      for (const l of list) {
        l.t += dt; if (l.state === 'gone') { if (l.t > LANTERN.back) { l.state = 'lit'; l.t = 0; l.rise = 0; } continue; }
        l.rise = Math.min(1, l.rise + dt * .8); const x = l.at.x - hero.pos.x, z = l.at.z - hero.pos.z, d = Math.hypot(x, z);
        // 通りぬけられないように押しもどす
        const near = LANTERN.r + .34; if (l.rise === 1 && d < near && d > 1e-3) { hero.pos.x -= x / d * (near - d); hero.pos.z -= z / d * (near - d); }
        if (l.rise === 1) for (const o of horde.all) { if (o.boss || o.state === 'off' || o.state === 'dead' || o.pos.y > 1) continue; const u = o.pos.x - l.at.x, w = o.pos.z - l.at.z, f = Math.hypot(u, w), r = LANTERN.r + o.k.r; if (f < r && f > 1e-3) { o.pos.x += u / f * (r - f) + w / f * dt * .8 * o.side; o.pos.z += w / f * (r - f) - u / f * dt * .8 * o.side; } }
        if (l.state === 'hot') { if (l.t >= LANTERN.fuse) blow(l, omen); continue; } if (l.rise < 1) continue;
        // 当たったか: 技・輪・矢や弾・ボスの体
        if (swing && d < m.reach + .2 && (m.arc > 3 || Math.abs(Math.atan2(Math.sin(Math.atan2(x, z) - hero.yaw), Math.cos(Math.atan2(x, z) - hero.yaw))) < m.arc)) light(l);
        else if (quake && Math.hypot(l.at.x - quake.at.x, l.at.z - quake.at.z) < quake.r) light(l);
        else if (beast && !boss.away && Math.hypot(l.at.x - boss.pos.x, l.at.z - boss.pos.z) < 1.25) light(l);
        else for (const o of shots) { if (o.wait > 0 || o.life <= 0 || o.p.y > 2.3) continue; const bx = o.v.x * dt, bz = o.v.z * dt, s = Math.hypot(bx, bz) || 1e-6, t = THREE.MathUtils.clamp(((o.p.x - l.at.x) * bx + (o.p.z - l.at.z) * bz) / (s * s), 0, 1); if (Math.hypot(o.p.x - bx * t - l.at.x, o.p.z - bz * t - l.at.z) < .42) { light(l); break; } }
      }
      draw(dt, clock, hero);
    },
  };
  function light(l) { if (l.state !== 'lit') return; l.state = 'hot'; l.t = 0; act.fuse?.(l.at); }
  function blow(l, omen) {
    l.state = 'gone'; l.t = 0; let hits = 0, kill = 0; for (let i = 0; i < CHUNKS; i++) { const b = bits[next++ % bits.length], c = Math.random() * 6.283, s = 2 + Math.random() * 5; b.p.set(l.at.x, .5 + Math.random() * 1.4, l.at.z); b.v.set(Math.cos(c) * s, 2.5 + Math.random() * 5, Math.sin(c) * s); b.r = Math.random() * 6; b.w = 6 + Math.random() * 12; b.k = .6 + Math.random() * 1.1; b.t = 0; }
    for (const z of horde.all) { if (z.away || z.state === 'off' || z.state === 'dead' || z.state === 'rise' && z.t < .5) continue; const d = Math.hypot(z.pos.x - l.at.x, z.pos.z - l.at.z); if (d > LANTERN.reach + z.k.r) continue; const near = 1 - d / (LANTERN.reach + 1); hits++; if (horde.strike(z, l.at, z.boss ? LANTERN.lord : LANTERN.power, LANTERN.push * (.5 + near), true, 0, LANTERN.lift * (.5 + .6 * near), 0, 'pierce')) kill++; fx.hit(z, a.subVectors(z.pos, l.at).setY(0).normalize(), true); }
    for (const o of list) if (o !== l && o.state === 'lit' && o.at.distanceTo(l.at) < LANTERN.reach) light(o); act.boom(l.at, omen > .5 && !deep, hits, kill);
  }
  function draw(dt, clock, hero) {
    const near = list.filter(l => l.state !== 'gone').sort((x, y) => x.at.distanceToSquared(hero.pos) - y.at.distanceToSquared(hero.pos)).slice(0, 1);
    list.forEach((l, i) => {
      const on = l.state !== 'gone', hot = l.state === 'hot' ? l.t / LANTERN.fuse : 0, k = on ? 1 : .0001, shake = hot * .035, fl = on ? l.rise * (.8 + .2 * Math.sin(clock * 11 + l.seed * 9) * Math.sin(clock * 5.3 + l.seed)) + hot * hot * 3.5 : 0; mesh.setMatrixAt(i, M.compose(v.set(l.at.x + Math.sin(clock * 83) * shake, -2.6 * (1 - l.rise) ** 2, l.at.z + Math.cos(clock * 71) * shake), q.setFromEuler(e.set(l.lean[0], l.yaw, l.lean[1], 'YXZ')), S.setScalar(k * (1 + hot * .05))));
      halo.setMatrixAt(i * 2, M.compose(v.set(l.at.x, 1.52 - 2.6 * (1 - l.rise) ** 2, l.at.z), halo.userData.face ?? q.identity(), S.setScalar(.85 + hot * 1.6))); glow.setX(i * 2, fl * .55); halo.setMatrixAt(i * 2 + 1, M.compose(v.set(l.at.x, .05, l.at.z), q.setFromEuler(e.set(-Math.PI / 2, 0, 0)), S.setScalar(2.6 + hot * 2))); glow.setX(i * 2 + 1, fl * .22);
    }); mesh.instanceMatrix.needsUpdate = halo.instanceMatrix.needsUpdate = glow.needsUpdate = true;
    // いちばん近くの1つだけ、まわりを本当に照らす。移るときは、いちど消してから
    for (const s of lamps) { const o = s.userData, keep = near.includes(o.of) && !lamps.some(x => x !== s && x.userData.of === o.of); if (!keep && s.intensity < .2) o.of = near.find(l => !lamps.some(x => x.userData.of === l)) ?? null; const hot = o.of?.state === 'hot' ? o.of.t / LANTERN.fuse : 0, goal = keep && o.of ? 7 + Math.sin(clock * 11 + o.of.seed * 9) + hot * 50 : 0; s.intensity += (goal - s.intensity) * (1 - Math.exp(-dt * (hot ? 25 : 7))); if (o.of) s.position.set(o.of.at.x, 1.75, o.of.at.z); s.color.copy(flame.value); }
    let c = 0; for (const b of bits) { if (b.t > 2.4) continue; b.t += dt; b.v.y -= 14 * dt; b.p.addScaledVector(b.v, dt); b.r += b.w * dt; if (b.p.y < .08) { b.p.y = .08; b.v.set(b.v.x * .45, Math.abs(b.v.y) * .3, b.v.z * .45); b.w *= .45; } rocks.setMatrixAt(c++, M.compose(b.p, q.setFromEuler(e.set(b.r, b.r * .7, 1)), S.setScalar(b.k * Math.min(1, (2.4 - b.t) * 2.5)))); } rocks.count = c; rocks.instanceMatrix.needsUpdate = true;
  }
  /** 光の板をカメラへ向ける */
  halo.onBeforeRender = (_, __, c) => { halo.userData.face = (halo.userData.face ?? new THREE.Quaternion()).copy(c.quaternion); };
  return api;
}
