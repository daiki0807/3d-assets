// 当たった火花・消えるときの灰・地面の光の輪。1回の描画にまとめてある
import * as THREE from 'three';

export function createEffects(scene, max = 900) {
  const g = new THREE.BufferGeometry(), pos = new Float32Array(max * 3), info = new Float32Array(max * 3), list = []; let next = 0;
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('info', new THREE.BufferAttribute(info, 3).setUsage(THREE.DynamicDrawUsage));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: { scale: { value: 500 } },
    vertexShader: 'attribute vec3 info; varying vec3 k; uniform float scale; void main() { k = info; vec4 c = modelViewMatrix * vec4(position, 1.); gl_PointSize = info.x * scale / -c.z; gl_Position = projectionMatrix * c; }',
    fragmentShader: 'varying vec3 k; void main() { float d = length(gl_PointCoord - .5) * 2.; float a = pow(max(0., 1. - d), 1.6) * (1. - k.y * k.y); gl_FragColor = vec4(mix(vec3(1., .93, .7), vec3(1., .26, .04), clamp(k.y * 1.4 + d * .5 - k.z * .4, 0., 1.)) * a * (1. + k.z), 1.); }' });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 7; scene.add(p);
  const add = (x, y, z, vx, vy, vz, size, life, heat, fall) => { const o = { x, y, z, vx, vy, vz, size, life, heat, fall, age: 0 }; if (list.length < max) list.push(o); else { list[next] = o; next = (next + 1) % max; } }, r = (a = 1) => (Math.random() * 2 - 1) * a;
  const ringM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, side: THREE.DoubleSide, uniforms: { x: { value: 1 } }, vertexShader: 'varying vec2 p; void main() { p = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec2 p; uniform float x; void main() { float d = length(p), a = smoothstep(.72, .95, d) * (1. - smoothstep(.95, 1., d)) * (1. - x); gl_FragColor = vec4(vec3(1., .42, .1) * a * .55, 1.); }' });
  const ring = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), ringM); ring.rotation.x = -Math.PI / 2; ring.visible = false; scene.add(ring); let wide = 1;
  return {
    hit(z, dir, big) { const y = z.kind === 'brute' ? 1.4 : 1.1, n = big ? 20 : 13, { x, z: w } = z.pos; add(x - dir.x * .3, y, w - dir.z * .3, 0, 0, 0, big ? .62 : .7, .1, .2, 0); for (let i = 0; i < n; i++) add(x - dir.x * .25 + r(.12), y + r(.3), w - dir.z * .25 + r(.12), dir.x * 3.5 + r(4), 1 + Math.random() * 4, dir.z * 3.5 + r(4), .05 + Math.random() * .07, .25 + Math.random() * .4, .8, 9); },
    ash(z, dt) { if (Math.random() > dt * 42) return; const s = z.kind === 'brute' ? 1.3 : .85, back = z.now === 'DeathFront' ? 1 : -1, l = Math.random() * s * back; add(z.pos.x + Math.sin(z.yaw) * l + r(.25), .12 + Math.random() * .25, z.pos.z + Math.cos(z.yaw) * l + r(.25), r(.35), .6 + Math.random() * 1.3, r(.35), .035 + Math.random() * .05, .5 + Math.random() * .8, .3, -.6); },
    ring(at, size) { ring.position.set(at.x, .04, at.z); wide = size; ringM.uniforms.x.value = 0; ring.visible = true; },
    update(dt, height) {
      m.uniforms.scale.value = height; for (let i = list.length - 1; i >= 0; i--) { const o = list[i]; o.age += dt; if (o.age >= o.life) { list[i] = list[list.length - 1]; list.pop(); continue; } o.vy -= o.fall * dt; o.x += o.vx * dt; o.y = Math.max(.02, o.y + o.vy * dt); o.z += o.vz * dt; }
      if (next >= list.length) next = 0; list.forEach((o, i) => { pos[i * 3] = o.x; pos[i * 3 + 1] = o.y; pos[i * 3 + 2] = o.z; info[i * 3] = o.size; info[i * 3 + 1] = o.age / o.life; info[i * 3 + 2] = o.heat; }); g.setDrawRange(0, list.length); g.attributes.position.needsUpdate = g.attributes.info.needsUpdate = true;
      if (ring.visible) { const x = ringM.uniforms.x.value += dt / .45; ring.scale.setScalar(wide * (1 - (1 - Math.min(x, 1)) ** 3) + .01); if (x >= 1) ring.visible = false; }
    }
  };
}
