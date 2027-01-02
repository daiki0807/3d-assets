// 当たった火花・消えるときの灰・地面の光の輪。1回の描画にまとめてある
import * as THREE from 'three';

export function createEffects(scene, max = 900) {
  const g = new THREE.BufferGeometry(), pos = new Float32Array(max * 3), info = new Float32Array(max * 3), list = []; let next = 0;
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('info', new THREE.BufferAttribute(info, 3).setUsage(THREE.DynamicDrawUsage));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: { scale: { value: 500 } },
    vertexShader: 'attribute vec3 info; varying vec3 k0; uniform float scale; void main() { k0 = info; vec4 c = modelViewMatrix * vec4(position, 1.); gl_PointSize = info.x * scale / -c.z; gl_Position = projectionMatrix * c; }',
    fragmentShader: 'varying vec3 k0; void main() { vec3 k = k0; float cold = step(5., k.z), dusk = step(15., k.z); k.z -= (cold + dusk) * 10.; float d = length(gl_PointCoord - .5) * 2.; float a = pow(max(0., 1. - d), 1.6) * (1. - k.y * k.y); float f = clamp(k.y * 1.4 + d * .5 - k.z * .4, 0., 1.); gl_FragColor = vec4(mix(mix(mix(vec3(1., .93, .7), vec3(1., .26, .04), f), mix(vec3(.75, 1., 1.), vec3(.03, .5, 1.), f), cold), mix(vec3(.95, .86, 1.), vec3(.42, .12, 1.), f), dusk) * a * (1. + k.z), 1.); }' });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 7; scene.add(p);
  let ice = 0; const cold = f => (...a) => { ice = api.cool * 10; f(...a); ice = 0; };  // 主人公の矢や光から出る粒だけ、色を変える
  const add = (x, y, z, vx, vy, vz, size, life, heat, fall) => { const o = { x, y, z, vx, vy, vz, size, life, heat: heat + ice, fall, age: 0 }; if (list.length < max) list.push(o); else { list[next] = o; next = (next + 1) % max; } }, r = (a = 1) => (Math.random() * 2 - 1) * a;
  const ringM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, side: THREE.DoubleSide, uniforms: { x: { value: 1 }, cool: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 p; uniform float x, cool; void main() { float d = length(p), a = smoothstep(.72, .95, d) * (1. - smoothstep(.95, 1., d)) * (1. - x); gl_FragColor = vec4(mix(mix(vec3(1., .42, .1), vec3(.1, .75, 1.), min(cool, 1.)), vec3(.52, .24, 1.), max(cool - 1., 0.)) * a * .55, 1.); }' });
  const ring = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), ringM); ring.rotation.x = -Math.PI / 2; ring.visible = false; scene.add(ring); let wide = 1;
  // 地割れ。中心から走るひびが赤く光り、だんだん冷える
  const crackM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { t: { value: 9 }, seed: { value: 0 }, dusk: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `
    varying vec2 p; uniform float t, seed, dusk; vec2 h(vec2 q) { q += seed; return fract(sin(vec2(dot(q, vec2(127.1, 311.7)), dot(q, vec2(269.5, 183.3)))) * 43758.5453); }
    float edge(vec2 x) { vec2 n = floor(x), f = fract(x), mr, mg; float md = 8.; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 g = vec2(i, j), r = g + h(n + g) - f; float d = dot(r, r); if (d < md) { md = d; mr = r; mg = g; } } md = 8.; for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { vec2 g = mg + vec2(i, j), r = g + h(n + g) - f; if (dot(mr - r, mr - r) > 1e-4) md = min(md, dot(.5 * (mr + r), normalize(r - mr))); } return md; }
    void main() { float d = length(p), a = atan(p.y, p.x); if (d > 1.) discard; float grow = smoothstep(d * .22, d * .22 + .05, t), reach = .62 + .36 * h(vec2(floor(a * 3.5), 3.)).x, fade = smoothstep(reach, reach - .45, d);
      float e = min(edge(vec2(a * 2.2, log(d + .03) * 2.3)) * 1.1, edge(p * 6.) * 1.8 + .02), w = .075 * fade * grow, line = smoothstep(w, w * .25, e) * step(.001, w), glow = smoothstep(w + .22, 0., e) * fade * grow, heat = exp(-t * 1.15), end = 1. - smoothstep(2.6, 3.8, t);
      vec3 c = mix(vec3(.05, .03, .025), mix(vec3(1., .22, .03), vec3(1., .86, .5), heat * heat), smoothstep(.03, .5, heat)) * line + vec3(1., .25, .04) * glow * heat * .55; c = mix(c, dusk > 1.5 ? c.grb * vec3(1.5, .6, 1.) + c.r * vec3(.16, .0, .85) : c.bgr * vec3(1., 1.9, 1.), min(dusk, 1.)); gl_FragColor = vec4(c, (line * .92 + glow * heat * .15 + (1. - smoothstep(0., .5, d)) * .35) * end); }`, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
  const spots = [0, 1].map(() => { const s = new THREE.Mesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: 0 }, fix: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 p; uniform float k, fix; void main() { float d = length(p); if (d > 1.) discard; float rim = smoothstep(.93, .96, d) * (1. - smoothstep(.985, 1., d)), fill = 1. - smoothstep(k - .03, k, d), edge = smoothstep(k - .14, k, d) * fill; float a = rim * .95 + fill * (.20 + .18 * fix) + edge * .4 + .07; gl_FragColor = vec4(mix(vec3(1., .10, .03), vec3(1., .45, .12), fix * rim), a * min(1., k * 6.)); }' })); s.visible = false; s.renderOrder = 2; s.frustumCulled = false; scene.add(s); return s; });
  const crack = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), crackM); crack.rotation.x = -Math.PI / 2; crack.visible = false; crack.renderOrder = 1; scene.add(crack);
  // 突進斬りが通った道。地面に赤く光る筋が残って冷える
  const streakM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { t: { value: 9 }, len: { value: 1 }, cool: { value: 0 } }, vertexShader: 'varying vec2 p; void main() { p = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `
    varying vec2 p; uniform float t, len, cool; float h(float x) { return fract(sin(x * 127.1) * 43758.5); } float n(float x) { float i = floor(x), f = fract(x); return mix(h(i), h(i + 1.), f * f * (3. - 2. * f)); }
    void main() { float s = p.y * len, x = (p.x - .5) * 2., bend = (n(s * 2.3) - .5) * .16 + (n(s * 9.) - .5) * .07, taper = smoothstep(0., .9, s) * smoothstep(0., .7, len - s), d = abs(x - bend), w = (.05 + .05 * n(s * 6. + 4.)) * taper, heat = exp(-t * 1.5), line = smoothstep(w, w * .3, d) * step(.001, w), glow = smoothstep(.6, 0., d) * taper * heat, end = 1. - smoothstep(1.6, 2.6, t);
      vec3 c = mix(vec3(.05, .03, .025), mix(vec3(1., .25, .03), vec3(1., .88, .55), heat), smoothstep(.05, .5, heat)) * line + vec3(1., .28, .05) * glow * glow * .8; c = mix(c, cool > 1.5 ? c.grb * vec3(1.7, .55, 1.) + c.r * vec3(.18, .0, .9) : c.bgr * vec3(1., 1.9, 1.), min(cool, 1.)); gl_FragColor = vec4(c * end, (line * .9 + glow * .15) * end); }`, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
  const streak = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2).rotateY(Math.PI), streakM); streak.visible = false; streak.renderOrder = 1; scene.add(streak);
  const api = { cool: 0,  // 主人公の光の色: 0 炎、1 青緑、2 紫
    /** from から dir の向きへ、長さ len の焼けた筋をのばす */
    streak(from, dir, len) { streak.position.copy(from).addScaledVector(dir, len / 2).setY(.03); streak.rotation.y = Math.atan2(dir.x, dir.z); streak.scale.set(1.5, 1, len); streakM.uniforms.len.value = len; streakM.uniforms.t.value = 0; streakM.uniforms.cool.value = api.cool; streak.visible = true; },
    /** 地面のひび。mine を真にすると、主人公の光の色になる */
    crack(at, size, mine) { crackM.uniforms.dusk.value = mine ? api.cool : 0; crack.position.set(at.x, .025, at.z); crack.scale.setScalar(size); crackM.uniforms.t.value = 0; crackM.uniforms.seed.value = Math.random() * 50; crack.visible = true; },
    /** まわりの火の粉が at に吸いこまれる */
    gather: cold((at, n) => { for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, d = 1.6 + Math.random() * 2.2, y = r(1) - .5, life = .35 + Math.random() * .25, x = Math.cos(a) * d, z = Math.sin(a) * d; add(at.x + x, Math.max(.05, at.y + y), at.z + z, -x / life, -y / life, -z / life, .05 + Math.random() * .06, life, .7, 0); } }),
    /** 矢が刺さった所の光 */
    spark: cold((at, n) => { add(at.x, at.y + .05, at.z, 0, 0, 0, .2 + n * .045, .1, .6, 0); for (let i = 0; i < n; i++) add(at.x, at.y + .05, at.z, r(2.2), 1 + Math.random() * 2.8, r(2.2), .03 + Math.random() * .05, .2 + Math.random() * .3, .8, 9); }),
    /** 中心 at、半径 k の輪から、光の粒を n 本ふき上げる */
    spout: cold((at, k, n, tall) => { for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, x = Math.cos(a), z = Math.sin(a), d = k + r(.25); for (let j = 0; j < 4; j++) add(at.x + x * d, .05 + j * .05, at.z + z * d, x * .5 + r(.5) - z * 1.6, (1.8 + Math.random() * 4.5) * tall, z * .5 + r(.5) + x * 1.6, .06 + Math.random() * .10, .3 + Math.random() * .35, .5, 3); } }),
    /** 地面から、重さをなくした光の粒がゆっくり浮き上がる */
    rise: cold(at => add(at.x, at.y, at.z, r(.2), 1.4 + Math.random() * 1.8, r(.2), .05 + Math.random() * .07, .6 + Math.random() * .5, .6, -1.5)),
    /** 大振りが落ちる場所の予告。外の輪が当たる広さ、中の赤がひろがりきると落ちる */
    marks(list, k) { spots.forEach((s, i) => { const z = list[i]; s.visible = !!z; if (!z) return; s.position.set(z.aim.x, .035, z.aim.z); s.scale.setScalar(k.r); s.material.uniforms.k.value = z.t / k.hit; s.material.uniforms.fix.value = z.t > k.lock ? 1 : 0; }); },
    /** 構えにはじかれた火花。broken は崩したとき */
    clang(z, from, broken) { const dx = from.x - z.pos.x, dz = from.z - z.pos.z, l = Math.hypot(dx, dz) || 1, x = dx / l, w = dz / l, y = 1.55, n = broken ? 34 : 18; add(z.pos.x + x * .75, y, z.pos.z + w * .75, 0, 0, 0, broken ? 1.3 : .8, .1, 1, 0); for (let i = 0; i < n; i++) add(z.pos.x + x * .7 + r(.2), y + r(.3), z.pos.z + w * .7 + r(.2), x * 3 + r(broken ? 7 : 4.5), 1 + Math.random() * 4.5, w * 3 + r(broken ? 7 : 4.5), .03 + Math.random() * .05, .2 + Math.random() * .35, 1, 11); },
    /** ボスが土を破って出る、着地する。土くれが輪になって飛ぶ */
    burst(at, n, wide) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, v = wide * (.5 + Math.random()); add(at.x + Math.cos(a) * .4 * wide * .3, .08, at.z + Math.sin(a) * .4 * wide * .3, Math.cos(a) * v, 1.5 + Math.random() * 4.5, Math.sin(a) * v, .08 + Math.random() * .16, .5 + Math.random() * .6, 0, 9); } },
    /** 攻撃が当たる寸前の、目の光 */
    glint(z, big) { const y = z.pos.y + (z.brow ?? z.k.brow ?? (z.boss ? 2.9 : z.kind === 'brute' ? 1.95 : 1.5)), o = z.snout ?? .25, x = z.pos.x + Math.sin(z.yaw) * o, w = z.pos.z + Math.cos(z.yaw) * o; add(x, y, w, 0, 0, 0, big ? 1.05 : .5, big ? .3 : .2, 11, 0); add(x, y, w, 0, 0, 0, big ? .6 : .22, big ? .34 : .22, 12, 0); },
    /** 土けむり */
    dust(at, yaw, k) { for (let i = 0; i < 16 * k; i++) add(at.x + Math.sin(yaw) * .6 * k + r(.35), .06 + Math.random() * .1, at.z + Math.cos(yaw) * .6 * k + r(.35), Math.sin(yaw) * 1.2 + r(1.6), .5 + Math.random() * .9, Math.cos(yaw) * 1.2 + r(1.6), .10 + Math.random() * .12, .35 + Math.random() * .3, 0, 2); },
    hit: cold((z, dir, big) => { const y = z.pos.y + (z.k.high ?? 1.1), n = big ? 20 : 13, { x, z: w } = z.pos; add(x - dir.x * .3, y, w - dir.z * .3, 0, 0, 0, big ? .62 : .7, .1, .2, 0); for (let i = 0; i < n; i++) add(x - dir.x * .25 + r(.12), y + r(.3), w - dir.z * .25 + r(.12), dir.x * 3.5 + r(4), 1 + Math.random() * 4, dir.z * 3.5 + r(4), .05 + Math.random() * .07, .25 + Math.random() * .4, .8, 9); }),
    ash: cold((z, dt) => { if (Math.random() > dt * 42) return; const s = z.kind === 'brute' ? 1.3 : .85, back = z.now === 'DeathFront' ? 1 : -1, l = Math.random() * s * back; add(z.pos.x + Math.sin(z.yaw) * l + r(.25), z.pos.y + .12 + Math.random() * .25, z.pos.z + Math.cos(z.yaw) * l + r(.25), r(.35), .6 + Math.random() * 1.3, r(.35), .035 + Math.random() * .05, .5 + Math.random() * .8, .3, -.6); }),
    /** hot を真にすると、主人公によらず赤い輪になる（敵の技） */
    ring(at, size, hot) { ringM.uniforms.cool.value = hot ? 0 : api.cool; ring.position.set(at.x, .04, at.z); wide = size; ringM.uniforms.x.value = 0; ring.visible = true; },
    /** 前の勝負の粒・筋・ひびを消す */
    clear() { list.length = 0; streak.visible = crack.visible = ring.visible = false; },
    update(dt, height) {
      m.uniforms.scale.value = height; for (let i = list.length - 1; i >= 0; i--) { const o = list[i]; o.age += dt; if (o.age >= o.life) { list[i] = list[list.length - 1]; list.pop(); continue; } o.vy -= o.fall * dt; o.x += o.vx * dt; o.y = Math.max(.02, o.y + o.vy * dt); o.z += o.vz * dt; }
      if (next >= list.length) next = 0; list.forEach((o, i) => { pos[i * 3] = o.x; pos[i * 3 + 1] = o.y; pos[i * 3 + 2] = o.z; info[i * 3] = o.size; info[i * 3 + 1] = o.age / o.life; info[i * 3 + 2] = o.heat; }); g.setDrawRange(0, list.length); g.attributes.position.needsUpdate = g.attributes.info.needsUpdate = true;
      if (streak.visible && (streakM.uniforms.t.value += dt) > 2.6) streak.visible = false;
      if (crack.visible && (crackM.uniforms.t.value += dt) > 3.8) crack.visible = false;
      if (ring.visible) { const x = ringM.uniforms.x.value += dt / .45; ring.scale.setScalar(wide * (1 - (1 - Math.min(x, 1)) ** 3) + .01); if (x >= 1) ring.visible = false; }
    }
  };
  return api;
}
