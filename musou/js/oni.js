// 骸大将が怒った姿「骸鬼（むくろおに）」。姿の入れかえ、背中から生えた4本の骨のうで、まわりを回る鬼火を受け持つ
import * as THREE from 'three';

// 背中のうでの構え: [前へ振る, 上げる, ひじを曲げる]（ラジアン）。上の2本, 下の2本
const POSE = {
  rest: [[.10, -.10, .25], [.15, -.15, .35]], fold: [[-.5, -1.5, 1.9], [-.5, -1.2, 2.0]], roar: [[-.45, .30, -.25], [-.50, .42, -.20]],
  ready: [[-.75, .35, .55], [-.70, .45, .45]], strike: [[1.15, -.55, .15], [1.05, -.10, .25]], limp: [[.55, -1.15, .7], [.5, -.85, .8]],
};
const WISPS = 7, TAIL = 9;

/** boss.js の createBoss から使う。root はボスの体、u は体の材質の値 */
export function createOni(scene, root, u) {
  const armour = [], beast = []; root.traverse(o => { if (o.isMesh) (o.name.startsWith('oni') ? beast : armour).push(o); });
  // うでの骨。体の向きの軸（X 横, Y 上, Z 前）で回せるように、親の向きを覚えておく
  root.updateMatrixWorld(true); const inv = root.getWorldQuaternion(new THREE.Quaternion()).invert(), arms = [], q = new THREE.Quaternion(), r = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3();
  for (const [pair, [up, fore]] of [['A', 'B'], ['C', 'D']].entries()) for (const [side, s] of [['L', -1], ['R', 1]]) { const joint = n => { const bone = root.getObjectByName('Oni' + n + side); return bone && { bone, rest: bone.quaternion.clone(), from: inv.clone().multiply(bone.parent.getWorldQuaternion(new THREE.Quaternion())) }; }; const a = joint(up), b = joint(fore); if (a && b) arms.push({ pair, s, a, b, now: [...POSE.fold[pair]], phase: arms.length * 1.7 }); }
  const bend = (j, x, y, z) => { q.setFromEuler(e.set(x, y, z, 'YZX')); r.copy(j.from).invert().multiply(q).multiply(j.from); j.bone.quaternion.copy(r).multiply(j.rest); };
  // 鬼火: 尾をひく青い火の玉
  const geo = new THREE.BufferGeometry(), at = new Float32Array(WISPS * TAIL * 3), age = new Float32Array(WISPS * TAIL).map((_, i) => i % TAIL / TAIL); geo.setAttribute('position', new THREE.BufferAttribute(at, 3)); geo.setAttribute('age', new THREE.BufferAttribute(age, 1));
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 }, size: { value: 1 } },
    vertexShader: 'attribute float age; uniform float size; varying float a; void main() { a = age; vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = size * (1. - a * .75) / -p.z; }',
    fragmentShader: 'uniform float k; varying float a; void main() { float d = length(gl_PointCoord - .5) * 2.; if (d > 1.) discard; float c = pow(1. - d, 2.2); gl_FragColor = vec4(mix(vec3(.05, .35, 1.), vec3(.65, 1., 1.), smoothstep(.25, .8, c) * (1. - a)) * k, c * (1. - a) * k); }' });
  const fire = new THREE.Points(geo, mat); fire.frustumCulled = false; fire.visible = false; fire.renderOrder = 7; scene.add(fire); const view = new THREE.Vector2(); fire.onBeforeRender = (g, _, c) => { mat.uniforms.size.value = g.getDrawingBufferSize(view).y * .34 * c.projectionMatrix.elements[5] * .5; };

  const o = { on: false, size: 1 }; let clock = 0, fresh = true;
  const wear = on => { o.on = on; for (const m of armour) m.visible = !on; for (const m of beast) m.visible = on; };
  /** よろいの姿にもどす */
  o.reset = () => { wear(false); o.size = 1; root.scale.setScalar(1); mat.uniforms.k.value = 0; fire.visible = false; fresh = true; for (const a of arms) a.now = [...POSE.fold[a.pair]]; };
  o.drop = () => { scene.remove(fire); geo.dispose(); mat.dispose(); };
  o.hide = () => { fire.visible = false; };
  /** コンパイル用に、一度だけ両方を見せる */
  o.both = on => { for (const m of [...armour, ...beast]) m.visible = on || m.visible; fire.visible = on; if (!on) o.reset(); };

  /** b: ボスの状態。act: 出している技（boss.js の ACTS）、t: 技の時刻 */
  o.update = (dt, b, act, t) => {
    if (b.state === 'howl') { // 叫びながら、よろいと鬼の姿がちらつき、砕けて入れかわる
      const T = b.t; if (!o.on || T < .70) { if (T >= .66) { wear(true); u.flash.value = 1; } else if (T > .30) { const k = Math.sin(T * 74) > 1.1 - (T - .30) * 3.4; if (beast[0]?.visible !== k) { wear(k); if (k) u.flash.value = .55; } } }
    } else if (b.rage && !o.on) wear(true);
    const grown = b.rage && (b.state !== 'howl' || b.t > .66); o.size += ((grown ? 1.1 : 1) - o.size) * (1 - Math.exp(-dt * 5)); root.scale.setScalar(o.size); if (!o.on) return;
    clock += dt; let pose = 'rest', quick = 6; if (b.state === 'howl') { pose = b.t < .66 ? 'fold' : 'roar'; quick = 9; } else if (b.state === 'down' || b.state === 'dead') { pose = 'limp'; quick = 7; } else if (act) { const h = act.hit[0]; if (t < h - .06) { pose = 'ready'; quick = 7; } else if (t < h + .45) { pose = 'strike'; quick = 22; } }
    for (const a of arms) {
      const to = POSE[pose][a.pair], live = pose === 'limp' ? .25 : pose === 'strike' ? .2 : 1, w = Math.sin(clock * 1.7 + a.phase), w2 = Math.sin(clock * 2.3 + a.phase * 1.9); for (let i = 0; i < 3; i++) a.now[i] += (to[i] - a.now[i]) * (1 - Math.exp(-dt * quick)); const [f, l, k] = a.now;
      bend(a.a, 0, -a.s * (f + .10 * w * live), a.s * (l + .09 * w2 * live)); bend(a.b, -(k + .14 * w2 * live) * .5, -a.s * (k * .6 + .12 * w * live), 0);
    }
    const glow = mat.uniforms.k; glow.value += ((b.state === 'dead' ? 0 : pose === 'limp' ? .35 : 1) - glow.value) * (1 - Math.exp(-dt * 2.5)); fire.visible = glow.value > .01;
    for (let i = 0; i < WISPS; i++) {
      const g = clock * (.9 + i % 3 * .22) * (i % 2 ? 1 : -1) + i * 2.4, d = (1.55 + .35 * Math.sin(clock * .7 + i)) * o.size; v.set(b.pos.x + Math.cos(g) * d, b.pos.y + 1.5 + .95 * Math.sin(clock * .8 + i * 1.3), b.pos.z + Math.sin(g) * d); const n = i * TAIL * 3;
      if (fresh) for (let j = 0; j < TAIL; j++) v.toArray(at, n + j * 3); else { v.toArray(at, n); for (let j = 1; j < TAIL; j++) for (let c = 0; c < 3; c++) at[n + j * 3 + c] += (at[n + j * 3 - 3 + c] + (c === 1 ? .02 : 0) - at[n + j * 3 + c]) * (1 - Math.exp(-dt * 26)); }
    }
    fresh = false; geo.attributes.position.needsUpdate = true;
  };
  o.reset(); return o;
}
