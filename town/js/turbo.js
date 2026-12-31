// GRAVISのターボ飛行。レースカーのように、ギアが上がるたびに押し出される加速と、その見え方・音を受けもつ。
import * as THREE from 'three';

export const FLY = 9, TOP = 34; // ふつうの飛行と、ターボの最高の速さ（m/秒）
const GEARS = [15, 22.5, 29];
const glow = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false };
const V = () => new THREE.Vector3();

function engine() {
  const ctx = new (window.AudioContext || window.webkitAudioContext)(), out = ctx.createGain(), low = ctx.createBiquadFilter();
  out.gain.value = 0; low.type = 'lowpass'; low.frequency.value = 500; low.Q.value = 2; low.connect(out);
  const osc = [[1, 'sawtooth', .16], [2.01, 'sawtooth', .09], [.5, 'square', .08]].map(([k, type, v]) => {
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; g.gain.value = v; o.connect(g).connect(low); o.start(); return [o, k];
  });
  const buf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const wind = ctx.createBufferSource(), band = ctx.createBiquadFilter(), air = ctx.createGain();
  wind.buffer = buf; wind.loop = true; band.type = 'bandpass'; band.Q.value = .6; air.gain.value = 0; wind.connect(band).connect(air).connect(ctx.destination); wind.start();
  out.connect(ctx.destination);
  return (rev, power, speed) => {
    if (ctx.state === 'suspended') { if (!power && speed <= 0) return; ctx.resume().catch(() => {}); }
    const t = ctx.currentTime;
    for (const [o, k] of osc) o.frequency.setTargetAtTime((58 + rev * 150) * k, t, .025);
    low.frequency.setTargetAtTime(350 + rev * 1500 + power * 500, t, .04);
    out.gain.setTargetAtTime(power * .34, t, .06);
    band.frequency.setTargetAtTime(300 + speed * 45, t, .1); air.gain.setTargetAtTime(Math.max(0, speed / TOP) ** 2 * .22, t, .1);
  };
}

export function createTurbo(scene, body, touch) {
  const group = new THREE.Group(); group.visible = false; scene.add(group);
  const dir = new THREE.Vector3(0, 0, 1), vel = V(), a = V(), b = V(), side = V(), UP = new THREE.Vector3(0, 1, 0);
  let cruise = 0, gear = 0, shift = 0, kick = 0, power = 0, clock = 0, on = false, sound = null, burst = 9;

  // 足から出る炎。中に明るい節が並ぶ
  const cone = new THREE.CylinderGeometry(1, .12, 1, 20, 12, true).translate(0, -.5, 0);
  const flameMat = new THREE.ShaderMaterial({
    ...glow, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, p: { value: 0 } },
    vertexShader: `uniform float t; varying vec2 v; varying float rim;
      void main() { v = uv; vec3 q = position; float d = 1. - uv.y; q.xz *= (1. - d * .55) * (1. + .10 * sin(d * 26. - t * 60.)); vec4 w = modelViewMatrix * vec4(q, 1.); rim = abs(normalize(normalMatrix * normal).z); gl_Position = projectionMatrix * w; }`,
    fragmentShader: `uniform float t, p; varying vec2 v; varying float rim;
      void main() { float d = 1. - v.y, nodes = .55 + .45 * cos(d * 30. - 1.); float k = smoothstep(0., .07, d) * pow(1. - d, 1.7) * (.35 + .65 * rim) * (.75 + .25 * sin(t * 97. + d * 40.)); vec3 c = mix(vec3(.75, .96, 1.), mix(vec3(.10, .55, 1.), vec3(1., .34, .08), smoothstep(.45, 1., d)), smoothstep(.02, .3, d)); gl_FragColor = vec4(c * (1. + nodes * (1. - d) * 1.6), k * p); }`,
  });
  const flames = ['BootL', 'BootR'].map((n) => { const m = new THREE.Mesh(cone, flameMat); m.frustumCulled = false; group.add(m); return { bone: body.getObjectByName(n), m }; });

  // 手足の先から空中に残る光の筋
  const N = 36;
  const trails = [['BootL', .10, 0x49d9ff], ['BootR', .10, 0x49d9ff], ['HandL', .035, 0xff7a3a], ['HandR', .035, 0xff7a3a]].map(([n, width, color]) => {
    const g = new THREE.PlaneGeometry(1, 1, N - 1, 1), m = new THREE.Mesh(g, new THREE.ShaderMaterial({
      ...glow, side: THREE.DoubleSide, uniforms: { p: { value: 0 }, c: { value: new THREE.Color(color) } },
      vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: 'uniform float p; uniform vec3 c; varying vec2 v; void main() { float d = abs(v.y - .5) * 2.; gl_FragColor = vec4(c + exp(-d * 9.) * .7, p * pow(1. - v.x, 1.5) * (exp(-d * 7.) + .3 * (1. - d))); }',
    }));
    m.frustumCulled = false; group.add(m);
    return { bone: body.getObjectByName(n), m, width, past: [] };
  });

  // 街の中に止まっている細かい光。自分が速いほど長くのびて、横を流れていく
  const count = touch ? 90 : 200, BOX = 44, streakGeo = new THREE.InstancedBufferGeometry();
  streakGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3)); streakGeo.setIndex([0, 1, 2, 0, 2, 3]);
  streakGeo.setAttribute('seed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: count * 3 }, (_, i) => (Math.sin(i * 91.7 + 3) * 4375.85 % 1 + 1) % 1), 3)); streakGeo.instanceCount = count;
  const streakMat = new THREE.ShaderMaterial({
    ...glow, side: THREE.DoubleSide, uniforms: { at: { value: V() }, dir: { value: dir }, len: { value: 1 }, p: { value: 0 } },
    vertexShader: `attribute vec3 seed; uniform vec3 at, dir; uniform float len; varying vec2 v; varying float k;
      void main() { vec3 q = at + (fract(seed - at / ${BOX}.) - .5) * ${BOX}.; vec3 d = q - at; float off = length(d - dir * dot(d, dir)); k = smoothstep(1.6, 4., off) * (1. - smoothstep(14., 21., length(d)));
        vec3 s = normalize(cross(dir, q - cameraPosition) + 1e-4); v = vec2(position.x, position.y); gl_Position = projectionMatrix * viewMatrix * vec4(q - dir * position.x * len + s * position.y * .016, 1.); }`,
    fragmentShader: 'uniform float p; varying vec2 v; varying float k; void main() { gl_FragColor = vec4(.82, .95, 1., p * k * (1. - v.x) * (1. - v.y * v.y)); }',
  });
  const streaks = new THREE.Mesh(streakGeo, streakMat); streaks.frustumCulled = false; group.add(streaks);

  // 画面のふちから中心へ集まる線と、ふちの暗がり
  const lens = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    transparent: true, depthTest: false, depthWrite: false, fog: false, uniforms: { t: { value: 0 }, p: { value: 0 }, hit: { value: 0 }, wide: { value: 1 }, eye: { value: new THREE.Vector2() } },
    vertexShader: 'varying vec2 v; void main() { v = position.xy; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `uniform float t, p, hit, wide; uniform vec2 eye; varying vec2 v;
      float h(float n) { return fract(sin(n * 91.345) * 47453.5); }
      void main() { vec2 q = (v - eye) * vec2(max(wide, 1.), max(1. / wide, 1.)); float r = length(q) / 1.45, a = atan(q.y, q.x) / 6.28318 + .5, line = 0.;
        for (int i = 0; i < 2; i++) { float n = i == 0 ? 90. : 150., c = floor(a * n), f = abs(fract(a * n) - .5) * 2., s = h(c + float(i) * 37.), z = fract(s * 7. + t * (1.6 + s * 1.6)); line += step(.62, s) * (1. - smoothstep(.0, .55, f)) * smoothstep(.0, .25, z) * (1. - smoothstep(.55, 1., z)) * smoothstep(.42 + z * .25, 1., r); }
        float e = smoothstep(.55, 1.25, r); line = line * (.55 + hit * .5) * p; float dark = e * .42 * p; float al = clamp(line + dark, 0., .85); gl_FragColor = vec4(vec3(.86, .96, 1.) * line / max(al, 1e-3), al); }`,
  }));
  lens.frustumCulled = false; lens.renderOrder = 50; group.add(lens);

  // 点火とギアチェンジの衝撃の輪
  const ring = new THREE.Mesh(new THREE.RingGeometry(.80, 1, 64), new THREE.ShaderMaterial({
    ...glow, side: THREE.DoubleSide, uniforms: { k: { value: 0 } }, vertexShader: 'varying float r; void main() { r = length(position.xy); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform float k; varying float r; void main() { float d = (r - .8) / .2; gl_FragColor = vec4(.55, .9, 1., k * d * d * (1. - smoothstep(.93, 1., d))); }',
  }));
  group.add(ring);
  const pop = (size) => { burst = 0; ring.userData.size = size; ring.position.copy(vel).multiplyScalar(-.02).add(a.setFromMatrixPosition(body.getObjectByName('Hips').matrixWorld)); ring.quaternion.setFromUnitVectors(b.set(0, 0, 1), dir); };

  return {
    get power() { return power; }, get kick() { return kick; }, get gear() { return gear; },
    // 目標の速さを1コマぶん進める。ギアの切りかわりで一瞬だけ力が抜け、次のギアで押し出される
    drive(dt, want, base, real) {
      on = want;
      if (want) {
        if (cruise < base) cruise = Math.max(cruise, Math.min(base, real + 2));
        if (gear === 0) { gear = 1; kick = 1; shift = 0; pop(3.2); }
        shift = Math.max(0, shift - dt);
        cruise = Math.min(TOP, cruise + (shift ? 3 : 7 + 27 * (1 - (cruise / (TOP + 3)) ** 2)) * dt);
        if (gear <= GEARS.length && cruise > GEARS[gear - 1]) { gear++; shift = .1; kick = Math.max(kick, .7); pop(2.2); }
      } else {
        cruise = THREE.MathUtils.damp(cruise, base, cruise > FLY ? 2.6 : 8, dt);
        if (cruise < FLY + 1.5) gear = 0; else while (gear > 1 && cruise < GEARS[gear - 2] - 1) gear--;
      }
      return cruise;
    },
    slow(real) { if (cruise > real + 6) { cruise = real + 6; } }, // 壁に当たったとき
    stop() { cruise = gear = shift = kick = power = 0; on = false; for (const t of trails) t.past.length = 0; group.visible = false; sound?.(0, 0, 0); },
    update(dt, { flying, position, velocity, camera, seen, calm, audio }) {
      clock += dt; vel.copy(velocity); const speed = vel.length();
      if (speed > 1) dir.copy(vel).divideScalar(speed);
      kick = Math.max(0, kick - dt * 2.6);
      const goal = flying ? THREE.MathUtils.smoothstep(speed, FLY + .5, TOP * .92) * (on ? 1 : .55) : 0;
      power = THREE.MathUtils.damp(power, goal, on ? 7 : 4, dt); if (power < .004) power = 0;
      const lo = gear > 1 ? GEARS[gear - 2] : FLY, hi = GEARS[gear - 1] ?? TOP;
      if (audio && !sound && flying) sound = engine();
      sound?.(gear ? Math.min(1, Math.max(.1, (speed - lo * .72) / (hi - lo * .72))) : .05, audio && flying ? (gear ? on ? 1 : .35 : .12) : 0, audio && flying ? speed : 0);
      burst += dt;
      group.visible = power > 0 || burst < .5;
      if (!group.visible) { for (const t of trails) t.past.length = 0; return; }
      flameMat.uniforms.t.value = clock; flameMat.uniforms.p.value = Math.min(1, (on ? .5 : 0) + power * .7) * (seen ? 1 : 0);
      for (const { bone, m } of flames) {
        bone.getWorldPosition(m.position); m.position.addScaledVector(dir, -.12);
        m.quaternion.setFromUnitVectors(UP, dir); const w = .085 + .03 * power + .05 * kick; m.scale.set(w, (on ? .5 : .15) + power * 1.5 + kick * 1.1, w); m.visible = seen;
      }
      for (const { bone, m, width, past } of trails) {
        past.unshift({ t: clock, v: bone.getWorldPosition(V()) });
        while (past.length > 2 && clock - past[past.length - 2].t > .42) past.pop();
        m.visible = seen && past.length > 1; m.material.uniforms.p.value = power * .8;
        if (!m.visible) continue;
        const p = m.geometry.attributes.position, span = clock - past[past.length - 1].t; let k = 0;
        for (let j = 0; j < N; j++) {
          const at = clock - span * j / (N - 1); while (k < past.length - 2 && past[k + 1].t > at) k++;
          const u = (past[k].t - at) / Math.max(1e-5, past[k].t - past[k + 1].t); a.lerpVectors(past[k].v, past[k + 1].v, Math.min(1, Math.max(0, u)));
          side.subVectors(past[k].v, past[k + 1].v).cross(b.subVectors(camera.position, a)).normalize().multiplyScalar(width * (1 - .6 * j / N));
          p.setXYZ(j, a.x + side.x, a.y + side.y, a.z + side.z); p.setXYZ(N + j, a.x - side.x, a.y - side.y, a.z - side.z);
        }
        p.needsUpdate = true;
      }
      streakMat.uniforms.at.value.copy(position); streakMat.uniforms.len.value = .4 + speed * .085; streakMat.uniforms.p.value = power * .75; streaks.visible = !calm;
      const u = lens.material.uniforms; u.t.value = clock; u.p.value = power; u.hit.value = kick; u.wide.value = camera.aspect; lens.visible = !calm && power > 0;
      a.copy(position).project(camera); u.eye.value.set(THREE.MathUtils.clamp(a.x, -.4, .4), THREE.MathUtils.clamp(a.y, -.4, .4) + .1);
      const q = Math.min(1, burst / .5); ring.visible = q < 1; ring.scale.setScalar(.4 + (ring.userData.size || 1) * (1 - (1 - q) ** 3)); ring.material.uniforms.k.value = (1 - q) ** 2 * .9;
    },
  };
}
