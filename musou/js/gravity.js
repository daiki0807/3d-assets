// GRAVIS の重力。こぶしと蹴り足の光の玉・光の尾、打った瞬間の輪、必殺で敵を浮かせて引き寄せる力。技の数値は heroes.js、動きは gravis/blender/fight.py
import * as THREE from 'three';

const LIMBS = ['HandL', 'HandR', 'BootL'];  // 本人の右手、左手、右足
const USE = { cut1: [1, 0, 0], cut2: [0, 1, 0], spin: [0, 0, 1], dash: [1, 0, 0], rise: [1, 0, 0], air: [1, 1, 0], special: [1, 1, 0] };  // 技ごとに光る手足
const PULL = { from: .12, to: 1.34, reach: 7.5, near: 1.9, high: 1.7 };  // 必殺で引き寄せる時刻（動きの秒）、とどく広さ、集める輪の大きさ、浮かせる高さ（m）
const KEEP = 13, CUT = 4, ROWS = (KEEP - 1) * CUT + 1, LIFE = .2;  // 光の尾: おぼえておくコマ数、コマの間の分けかた、消えるまでの秒
const GLOW = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, side: THREE.DoubleSide };

/** 刀の炎（kagero/flame.js）と同じ呼び方で使える、重力の光。pillar は地面から噴き上げる光の柱と、まわりを照らす明かりに使う青い炎 */
export function createGravity(scene, hero, horde, fx, pillar) {
  const bones = LIMBS.map(n => hero.root.getObjectByName(n)), off = bones.map((b, i) => b.position.clone().setLength(i < 2 ? .085 : .05)), time = { value: 0 };
  // 光の玉。まん中が暗く、ふちが渦をまく
  const orbs = LIMBS.map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ ...GLOW, uniforms: { time, k: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = uv * 2. - 1.; vec4 c = modelViewMatrix * vec4(0., 0., 0., 1.); c.xy += position.xy * length(modelMatrix[0].xyz); c.z += .12; gl_Position = projectionMatrix * c; }',
    fragmentShader: 'varying vec2 p; uniform float time, k; void main() { float d = length(p), a = atan(p.y, p.x), swirl = .5 + .5 * sin(a * 3. - time * 11. + d * 9.), rim = exp(-pow((d - .46) * 6.5, 2.)), halo = pow(max(0., 1. - d), 2.2); vec3 c = mix(vec3(.05, .34, 1.), vec3(.62, .95, 1.), rim * swirl); gl_FragColor = vec4(c * (rim * (.35 + .75 * swirl) + halo * .75) * k, 1.); }' })); m.frustumCulled = false; m.renderOrder = 6; m.visible = false; scene.add(m); return m; });
  // 光の尾。手足が通った道を、いつもカメラへ向く帯にする
  const pos = new THREE.BufferAttribute(new Float32Array(LIMBS.length * ROWS * 6), 3).setUsage(THREE.DynamicDrawUsage), info = new THREE.BufferAttribute(new Float32Array(LIMBS.length * ROWS * 6), 3).setUsage(THREE.DynamicDrawUsage), index = [];
  LIMBS.forEach((_, l) => { for (let i = 0; i < ROWS - 1; i++) { const o = (l * ROWS + i) * 2; index.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', pos); g.setAttribute('info', info); g.setIndex(index);
  const tail = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...GLOW, uniforms: { time }, vertexShader: 'attribute vec3 info; varying vec3 k; void main() { k = info; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec3 k; uniform float time; void main() { float y = abs(k.x), old = k.y, core = pow(1. - y, 3.), line = .6 + .4 * sin(k.x * 17. + old * 9. - time * 30.); float a = ((1. - y) * (1. - y) * .5 * line + core * .8) * pow(1. - old, 1.4) * k.z; gl_FragColor = vec4(mix(vec3(.04, .30, 1.), vec3(.66, .96, 1.), core * (1. - old)) * a, 1.); }' })); tail.frustumCulled = false; tail.renderOrder = 5; scene.add(tail);
  // 打った瞬間に、まっすぐ飛ぶ輪（蹴りでは、体のまわりへ広がる）
  const waves = [0, 1, 2].map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ ...GLOW, uniforms: { x: { value: 1 } }, vertexShader: 'varying vec2 p; void main() { p = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 p; uniform float x; void main() { float d = length(p), w = .30 - .2 * x, a = smoothstep(.96 - w, .9, d) * (1. - smoothstep(.9, 1., d)) + max(0., .9 - d) * .22 * (1. - x); gl_FragColor = vec4(mix(vec3(.55, .93, 1.), vec3(.05, .32, 1.), x) * a * (1. - x) * (1. - x), 1.); }' })); m.frustumCulled = false; m.renderOrder = 6; m.visible = false; scene.add(m); return { m, age: 1, size: 1, far: 0, from: new THREE.Vector3(), dir: new THREE.Vector3() }; });
  const path = LIMBS.map(() => []), heat = [0, 0, 0], at = LIMBS.map(() => new THREE.Vector3()), a = new THREE.Vector3(), b = new THREE.Vector3(), side = new THREE.Vector3(), mid = new THREE.Vector3(); let level = 0, next = 0, sent = -1, was = 0, owed = 0;
  /** なめらかな曲線の上の点 */
  const spline = (p0, p1, p2, p3, t, out) => { const t2 = t * t, t3 = t2 * t; for (const k of ['x', 'y', 'z']) out[k] = .5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t3); return out; };
  function wave(from, flat, size, far) { const w = waves[next]; next = (next + 1) % waves.length; w.age = 0; w.size = size; w.far = far; w.from.copy(from); w.dir.set(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)); w.m.rotation.set(flat ? -Math.PI / 2 : 0, flat ? 0 : hero.yaw, 0, 'YXZ'); }
  const api = {
    burn: false, cut: false, ring: false, charge: 0,
    tip: () => mid.addVectors(at[0], at[1]).multiplyScalar(.5).clone(),
    erupt: (...p) => pillar.erupt(...p),
    /** ほかの主人公に替わったとき、残った光を消す */
    rest() { level = owed = was = 0; heat.fill(0); for (const q of path) q.length = 0; for (const w of waves) { w.age = 1; w.m.visible = false; } for (const o of orbs) o.visible = false; tail.visible = false; pillar.light.intensity = 0; },
    update(dt, camera) {
      pillar.update(dt, camera); if (dt <= 0) return; time.value += dt; level += ((api.burn ? 1 : 0) - level) * (1 - Math.exp(-dt * 7)); hero.root.updateWorldMatrix(true, true);
      const m = hero.moves[hero.move], use = USE[hero.move], t = hero.clock, live = m && (hero.move === 'special' ? t < m.impact + .1 : t > m.hit[0] - .16 && t < Math.max(m.hit[1], m.impact || 0) + .05);
      tail.visible = !!live || Math.max(...heat) > .01;
      bones.forEach((o, i) => {
        o.localToWorld(at[i].copy(off[i])); heat[i] += ((live && use[i] ? 1 : 0) - heat[i]) * (1 - Math.exp(-dt * (live ? 26 : 8))); const k = level * ((i < 2 ? .3 : 0) + heat[i] * .7 + (i < 2 ? api.charge * .12 : 0)); orbs[i].visible = k > .01; orbs[i].position.copy(at[i]); orbs[i].scale.setScalar(.15 + .09 * heat[i] + (i < 2 ? .07 * api.charge : 0)); orbs[i].material.uniforms.k.value = Math.min(k, 1.25);
        const q = path[i]; for (const e of q) e.age += dt; q.unshift({ p: at[i].clone(), age: 0, k: heat[i] * level }); if (q.length > KEEP) q.pop(); if (!tail.visible) return;
        for (let j = 0; j < ROWS; j++) { const s = Math.min(Math.floor(j / CUT), KEEP - 2), n = e => q[Math.max(0, Math.min(e, q.length - 1))], f = j / CUT - s, e1 = n(s), e2 = n(s + 1); spline(n(s - 1).p, e1.p, e2.p, n(s + 2).p, f, a); spline(n(s - 1).p, e1.p, e2.p, n(s + 2).p, Math.min(f + .05, 1.05), b); const old = Math.min(1, (e1.age + (e2.age - e1.age) * f) / LIFE), w = (i < 2 ? .085 : .12) * (1.25 - old * .9); side.subVectors(b, a).cross(b.subVectors(camera.position, a)); const l = side.length(); side.multiplyScalar(l > 1e-7 ? w / l : 0); const o = (i * ROWS + j) * 2, power = e1.k + (e2.k - e1.k) * f; pos.setXYZ(o, a.x + side.x, a.y + side.y, a.z + side.z); pos.setXYZ(o + 1, a.x - side.x, a.y - side.y, a.z - side.z); info.setXYZ(o, -1, old, power); info.setXYZ(o + 1, 1, old, power); }
      }); pos.needsUpdate = info.needsUpdate = true;
      // 打った瞬間の輪
      if (m && hero.swingId !== sent && t >= (hero.move === 'special' ? 9 : hero.move === 'dash' ? .25 : m.hit[0] + .05)) { sent = hero.swingId; if (hero.move === 'spin' || hero.move === 'air') wave(a.copy(hero.pos).setY(hero.move === 'spin' ? .95 : 2.2), true, m.reach, 0); else if (hero.move !== 'rise') wave(at[hero.move === 'cut2' ? 1 : 0], false, hero.move === 'dash' ? 1.15 : .7, hero.move === 'dash' ? 2.6 : 1.5); }
      for (const w of waves) { w.age += dt / .3; w.m.visible = w.age < 1; if (!w.m.visible) continue; const x = 1 - (1 - w.age) ** 2.4; w.m.material.uniforms.x.value = w.age; w.m.position.copy(w.from).addScaledVector(w.dir, w.far * x); w.m.scale.setScalar(w.size * (.25 + .75 * x)); }
      // 必殺: まわりの敵を浮かせて引き寄せ、着地の直前にまとめて落とす
      if (hero.move === 'special') {
        if (t > PULL.from && t < PULL.to) { horde.draw(hero.pos, PULL.reach, PULL.near, PULL.high * Math.min(1, (t - PULL.from) / .5), dt); owed += dt * 46; while (owed > 1) { owed--; const c = Math.random() * 6.283, r = 1.5 + Math.random() * 5; fx.rise(a.set(hero.pos.x + Math.cos(c) * r, .05, hero.pos.z + Math.sin(c) * r)); } }
        else if (t >= PULL.to && was < PULL.to) horde.smash(hero.pos, PULL.reach + 1);
      }
      was = hero.move === 'special' ? t : 0;
      const hot = Math.max(heat[0], heat[1], heat[2]), lit = heat[2] > .5 ? at[2] : heat[1] > heat[0] ? at[1] : at[0]; pillar.light.position.copy(lit); pillar.light.intensity = level * (1.4 + hot * 7 + api.charge * 2.5);
    }
  };
  return api;
}
