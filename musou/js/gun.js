// KESTREL の銃。連写とショットガンの切りかえ、弾、薬きょう、てき弾、必殺の光線を受け持つ。弾の飛び方と当たりは bow.js の矢と同じ仕組みを使う
import * as THREE from 'three';
import { createBow } from './bow.js';

export const GUNS = [{ id: 'auto', name: '連写', move: 'cut1' }, { id: 'shell', name: 'ショットガン', move: 'shell' }];  // C キーか「切替」で入れかわる
const WHITE = new THREE.Color(1, 1, 1), BLUE = new THREE.Color(.10, .55, 1), AMBER = new THREE.Color(1, .36, .05), GRAVITY = 15, CASES = 48, BEAM = { len: 15, half: .5 };
const additive = (fragment, uniforms) => new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: fragment });

/** hero は hero.js、act は { hit: 弾が当たったとき, blast: てき弾・光線が当たったとき, shake: 画面のゆれ, touch: てき弾・光線がとどいた場所（灯ろうに火がつく） } */
export function createGun(scene, hero, horde, fx, sound, act) {
  const tint = { value: BLUE.clone() }, api = createBow(scene, hero.root, horde, fx, act.hit, { nock: 'Muzzle', tint }), muzzle = hero.root.getObjectByName('Muzzle'), barrel = hero.root.getObjectByName('Barrel'), glows = [];
  hero.root.traverse(o => { if (o.isMesh) for (const m of [o.material].flat()) if (m.name === 'Mode' && !glows.includes(m)) glows.push(m); });
  const p = new THREE.Vector3(), d = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(), m = new THREE.Matrix4(), e = new THREE.Euler(), live = z => !z.away && z.state !== 'off' && z.state !== 'dead' && !(z.state === 'rise' && z.t < .5), tall = z => z.pos.y + (z.k.high < 1 ? z.k.high : z.boss ? 1.6 : z.kind === 'brute' ? 1.45 : 1.15);

  // 銃口の光。十字に組んだ板と、正面の円
  const fire = additive('uniform vec3 tint; uniform float k; varying vec2 v; void main() { float y = abs(v.y - .5) * 2., a = pow(max(0., 1. - v.x), 1.5) * max(0., 1. - y / (.25 + .75 * v.x)) * k; gl_FragColor = vec4(mix(tint, vec3(1.), a * .8) * a * 2.4, 1.); }', { tint, k: { value: 0 } }), flash = new THREE.Group(), leaf = new THREE.PlaneGeometry(1, .5).translate(.5, 0, 0).rotateY(-Math.PI / 2);
  for (const r of [0, Math.PI / 2, Math.PI / 4]) { const k = new THREE.Mesh(leaf, fire); k.rotation.z = r; flash.add(k); } flash.visible = false; flash.traverse(o => { o.frustumCulled = false; o.renderOrder = 7; }); scene.add(flash);
  const lamp = new THREE.PointLight(0x66b8ff, 0, 9, 1.8); scene.add(lamp); let lit = 0;
  // 薬きょう
  const cases = new THREE.InstancedMesh(new THREE.CylinderGeometry(.009, .009, .05, 6), new THREE.MeshStandardMaterial({ color: 0xd9a15c, metalness: .9, roughness: .35, emissive: 0x3a2008 }), CASES), brass = Array.from({ length: CASES }, () => ({ p: new THREE.Vector3(), v: new THREE.Vector3(), r: 0, w: 0, t: 9, big: 1 })); cases.frustumCulled = false; scene.add(cases); let next = 0;
  const eject = big => { const c = brass[next++ % CASES]; barrel.getWorldPosition(c.p); const yaw = hero.yaw; c.p.x += Math.sin(yaw) * .1; c.p.z += Math.cos(yaw) * .1; const k = 1.5 + Math.random() * .9; c.v.set(-Math.cos(yaw) * k - Math.sin(yaw) * .5, 2 + Math.random() * .9, Math.sin(yaw) * k - Math.cos(yaw) * .5); c.r = Math.random() * 6; c.w = 14 + Math.random() * 14; c.t = 0; c.big = big; };
  // てき弾
  const ball = new THREE.Mesh(new THREE.SphereGeometry(.07, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffc27a, toneMapped: false })), shells = []; ball.visible = false; scene.add(ball);
  // 光線
  const ray = new THREE.Group(), glare = { value: 0 }, clock = { value: 0 }, sheet = new THREE.PlaneGeometry(1, 1).translate(.5, 0, 0).rotateY(-Math.PI / 2), beam = additive('uniform float k, t; varying vec2 v; void main() { float y = abs(v.y - .5) * 2., w = .82 + .18 * sin(v.x * 60. - t * 70.), core = smoothstep(.30 * w, .05, y), halo = pow(max(0., 1. - y), 2.5), end = smoothstep(0., .02, v.x) * smoothstep(1., .86, v.x); gl_FragColor = vec4((vec3(.75, .95, 1.) * core * 1.8 + vec3(.05, .42, 1.) * halo * 1.1) * end * k, 1.); }', { k: glare, t: clock });
  for (const r of [0, Math.PI / 2]) { const k = new THREE.Mesh(sheet, beam); k.rotation.z = r; ray.add(k); } ray.visible = false; ray.traverse(o => { o.frustumCulled = false; o.renderOrder = 8; }); scene.add(ray); let swept = null, burnt = 0, pump = 0; const done = new Set();

  /** 銃口の位置を p、銃身の向きを d に入れる */
  const bore = () => { muzzle.getWorldPosition(p); d.copy(p).sub(barrel.getWorldPosition(a)).normalize(); };
  const paint = () => { const c = hero.gun ? AMBER : BLUE; tint.value.copy(c); lamp.color.copy(c).lerp(WHITE, .35); for (const g of glows) { g.emissive.copy(c); g.color.copy(c).multiplyScalar(.6); } };
  /** 0 = 連写、1 = ショットガン */
  api.select = i => { hero.gun = i; paint(); document.body.dataset.gun = GUNS[i].id; };
  api.swap = () => { api.select(1 - hero.gun); sound.swap(hero.gun); muzzle.getWorldPosition(p); fx.spark(p, 5); return GUNS[hero.gun].name; };
  const blaze = (size, big) => { lit = 1; flash.scale.set(size * .8, size * .8, size * (.85 + Math.random() * .4)); flash.userData.spin = Math.random() * 3; lamp.userData.power = big ? 26 : 11; };
  /** 銃口から、ねらった敵（いなければ正面）へ向かう向き */
  const line = (yaw, at, aimed) => { muzzle.getWorldPosition(p); const k = aimed ? Math.max(1.2, Math.hypot(aimed.pos.x - p.x, aimed.pos.z - p.z)) : 1, y = aimed ? THREE.MathUtils.clamp((tall(aimed) - p.y) / k, -.5, .9) : -.02; return d.set(Math.sin(yaw), y, Math.cos(yaw)); };

  /** 撃つ。shot は heroes.js の表 */
  api.loose = (shot, yaw, at, aimed) => {
    if (shot.beam) { done.clear(); swept = null; burnt = 0; sound.beam(); act.shake(.8); return; }
    if (shot.bomb) { muzzle.getWorldPosition(p); const far = aimed ? THREE.MathUtils.clamp(Math.hypot(aimed.pos.x - at.x, aimed.pos.z - at.z), 2, shot.range) : shot.range * .6, to = new THREE.Vector3(at.x + Math.sin(yaw) * far, .1, at.z + Math.cos(yaw) * far), T = .2 + far * .035; shells.push({ p: p.clone(), v: new THREE.Vector3((to.x - p.x) / T, (to.y - p.y) / T + GRAVITY * T / 2, (to.z - p.z) / T), t: T, shot }); blaze(.7, true); sound.launch(); act.shake(.4); return; }
    line(yaw, at, aimed); const base = Math.atan2(d.x, d.z), flat = Math.hypot(d.x, d.z);
    for (let i = 0; i < shot.count; i++) { const even = shot.count > 1 ? (i / (shot.count - 1) - .5) * 1.6 : 0, w = base + (even + (Math.random() - .5) * (shot.count > 1 ? .4 : 2)) * shot.spread, y = d.y / flat + (Math.random() - .5) * shot.spread * (shot.count > 1 ? .55 : 1); api.add({ p: p.clone(), v: new THREE.Vector3(Math.sin(w), y, Math.cos(w)).normalize().multiplyScalar(shot.speed * (.94 + Math.random() * .12)), shot, left: shot.pierce, life: shot.range / shot.speed, big: shot.count > 1 ? .8 : .62 }); }
    blaze(shot.count > 1 ? 1.25 : .62, shot.count > 1); if (shot.count > 1) { clearTimeout(pump); pump = setTimeout(() => hero.root.visible && eject(1.7), 300); sound.shotgun(); act.shake(.55); } else { eject(1); sound.rifle(); act.shake(.07, true); }
  };

  function explode(o) {
    const at = o.p.clone().setY(0), t = o.shot; let n = 0, kill = 0; fx.crack(at, 2.3, true); fx.ring(at, t.reach + .8); fx.burst(at, 34, 2.4); fx.spout(at, .3, 18, 1.1); sound.thud(true); act.shake(.9); act.touch(at, t.reach);
    for (const z of horde.all) { if (!live(z)) continue; const far = Math.hypot(z.pos.x - at.x, z.pos.z - at.z); if (far > t.reach + z.k.r) continue; n++; if (horde.strike(z, at, t.power, t.push, true, 0, t.lift * (.92 + Math.random() * .16), .5, 'break')) kill++; fx.hit(z, a.subVectors(z.pos, at).setY(0).normalize(), true); }
    if (n) act.blast(n, kill, true);
  }
  /** 光線。銃の向きにそって出し、前のコマから通ったところにいる敵へ1回ずつ当てる */
  function sweep(dt) {
    const t = hero.moves.special, on = hero.move === 'special' && hero.clock >= t.loose && hero.clock < t.shot.until; glare.value += ((on ? 1 : 0) - glare.value) * (1 - Math.exp(-dt * (on ? 40 : 16))); ray.visible = glare.value > .02; if (!ray.visible) return;
    clock.value += dt; bore(); ray.position.copy(p); ray.quaternion.setFromUnitVectors(b.set(0, 0, 1), d); const len = d.y < -.02 ? Math.min(BEAM.len, p.y / -d.y) : BEAM.len; ray.scale.set(.75 + Math.random() * .2, .75 + Math.random() * .2, len); if (!on) return;
    const yaw = Math.atan2(d.x, d.z), was = swept ?? yaw, turned = Math.atan2(Math.sin(yaw - was), Math.cos(yaw - was)); swept = yaw; lit = 1; lamp.userData.power = 30; let n = 0, kill = 0; const shot = t.shot;
    for (const z of horde.all) { if (!live(z) || done.has(z)) continue; const x = z.pos.x - hero.pos.x, w = z.pos.z - hero.pos.z, far = Math.hypot(x, w); if (far > shot.reach) continue; const back = Math.atan2(Math.sin(yaw - Math.atan2(x, w)), Math.cos(yaw - Math.atan2(x, w))), wide = Math.atan2(BEAM.half + z.k.r, Math.max(far, .5)); if (back < Math.min(turned, 0) - wide || back > Math.max(turned, 0) + wide) continue; done.add(z); n++; if (horde.strike(z, hero.pos, shot.power, shot.push, true, 0, 4 + Math.random() * 3, 0, 'pierce')) kill++; fx.hit(z, a.set(x, 0, w).normalize(), true); }
    for (burnt += dt * 60; burnt > 1; burnt--) { const r = 2.5 + Math.random() * (len - 3), k = yaw - Math.random() * turned; fx.spout(a.set(p.x + Math.sin(k) * r, 0, p.z + Math.cos(k) * r), .15, 2, .9); act.touch(a, .6); }
    act.shake(.5); if (n) act.blast(n, kill, false);
  }
  const fly = api.update, wipe = api.clear;
  api.clear = () => { wipe(); clearTimeout(pump); shells.length = 0; ball.visible = flash.visible = ray.visible = false; glare.value = lit = lamp.intensity = 0; for (const c of brass) c.t = 9; cases.count = 0; };
  api.update = dt => {
    fly(dt); sweep(dt); lit = Math.max(0, lit - dt * 22); flash.visible = lit > .05 && !ray.visible; fire.uniforms.k.value = lit; bore(); if (flash.visible) { flash.position.copy(p); flash.quaternion.setFromUnitVectors(b.set(0, 0, 1), d).multiply(q.setFromAxisAngle(b, flash.userData.spin)); } lamp.position.copy(p); lamp.intensity = lit * (lamp.userData.power || 0);
    for (let i = shells.length - 1; i >= 0; i--) { const o = shells[i]; o.v.y -= GRAVITY * dt; o.p.addScaledVector(o.v, dt); if ((o.t -= dt) <= 0 || o.p.y < .05) { shells.splice(i, 1); explode(o); } } ball.visible = shells.length > 0; if (ball.visible) { ball.position.copy(shells[0].p); fx.spark(ball.position, 1); }
    let n = 0; for (const c of brass) { if (c.t > 1.6) continue; c.t += dt; c.v.y -= 9.8 * dt; c.p.addScaledVector(c.v, dt); c.r += c.w * dt; if (c.p.y < .015) { c.p.y = .015; c.v.set(c.v.x * .4, Math.abs(c.v.y) * .35, c.v.z * .4); c.w *= .4; } const k = c.big * Math.min(1, (1.6 - c.t) * 4); cases.setMatrixAt(n++, m.compose(c.p, q.setFromEuler(e.set(c.r, c.r * .6, 1.3)), s.set(k, k, k))); } cases.count = n; cases.instanceMatrix.needsUpdate = true;
  };
  api.select(0); api.clear(); return api;
}
