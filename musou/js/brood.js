// 子蜘蛛。地の底の古寺にわく小さな敵。形と動きを計算で作り、ゾンビの GLB と同じ形（scene と animations）にして horde.js に渡す
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const LEG = [[.62, 1], [1.22, 1.05], [1.85, 1.05], [2.5, 1.15]].flatMap(([a, k]) => [-1, 1].map(s => [a * s, k, s])), FPS = 15, TALL = .46, clamp = THREE.MathUtils.clamp, ease = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };

/** 骨1本にくっついた部品に、色と骨の番号を付ける */
function part(g, bone, color, x = 0, y = 0, z = 0) { g = g.index ? g.toNonIndexed() : g; g.translate(x, y, z); g.computeVertexNormals(); const n = g.attributes.position.count, c = new THREE.Color(color), col = new Float32Array(n * 3), i = new Uint16Array(n * 4), w = new Float32Array(n * 4); for (let j = 0; j < n; j++) { c.toArray(col, j * 3); i[j * 4] = bone; w[j * 4] = 1; } g.deleteAttribute('uv'); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('skinIndex', new THREE.BufferAttribute(i, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4)); return g; }
/** 付け根から先へ細くなる棒 */
const rod = (len, a, b) => new THREE.CylinderGeometry(b, a, len, 5).translate(0, len / 2, 0).rotateX(Math.PI / 2);

/** 動き。t は秒。戻り値: { at 体の場所, turn 体の向き, leg(i) → [前後, 上げ, ひざ] } */
const POSES = {
  Idle: [1.6, true, t => ({ at: [0, TALL + .02 * Math.sin(t * 3.93), 0], leg: i => [0, .03 * Math.sin(t * 3.93 + i), 0] })],
  Walk: [.4, true, t => ({ at: [0, TALL + .018 * Math.sin(t * 31.4), 0], turn: [0, .04 * Math.sin(t * 15.7), 0], leg: i => { const p = t / .4 * 6.283 + ((i >> 1) + i % 2) % 2 * Math.PI; return [.38 * Math.cos(p), .34 * Math.max(0, Math.sin(p)), 0]; } })],
  Attack: [1.0, false, t => { const up = ease(t / .28) - ease((t - .32) / .12), hit = ease((t - .32) / .1) - ease((t - .5) / .4); return { at: [0, TALL + .16 * up - .06 * hit, .26 * hit], turn: [-.62 * up + .30 * hit, 0, 0], leg: i => i < 2 ? [.5 * up + .2 * hit, .95 * up - .1 * hit, -.5 * up] : [0, -.15 * up, 0] }; }],
  Leap: [2.7, false, t => { const low = ease(t / .3) - ease((t - .42) / .1), k = clamp((t - .45) / .53, 0, 1), air = t > .45 && t < .98 ? Math.sin(k * Math.PI) : 0, land = ease((t - .96) / .08) - ease((t - 1.5) / .8); return { at: [0, TALL - .18 * low + 1.05 * air - .22 * land, 0], turn: [-.25 * low - .5 * air + k * .5 * air, 0, 0], leg: i => [i < 2 ? .6 * air : -.35 * air, .5 * air + .22 * low + .28 * land, -.4 * air] }; }],
  Hit: [.5, false, t => { const k = Math.exp(-t * 7) * Math.min(1, t * 30); return { at: [0, TALL - .06 * k, -.12 * k], turn: [-.5 * k, .3 * k, 0], leg: i => [0, .5 * k, -.3 * k] }; }],
  Blow: [1.5, false, t => { const k = ease(t / .45), w = Math.sin(t * 24) * Math.exp(-t * 1.2) * .25; return { at: [0, TALL - .18 * k + .2 * Math.sin(Math.min(1, t / .5) * Math.PI), 0], turn: [-Math.PI * k, .5 * k, .2 * w], leg: i => [w * (i % 2 ? 1 : -1), .25 + .2 * k, -.7 * k + w * .5] }; }],
  GetUp: [1.5, false, t => { const k = 1 - ease((t - .35) / .5); return { at: [0, TALL - .18 * k + .18 * Math.sin((1 - k) * Math.PI), 0], turn: [-Math.PI * k, .5 * k, .25 * Math.sin(t * 17) * k], leg: i => [.3 * Math.sin(t * 21 + i) * k, .45 * k, -.7 * k] }; }],
  Death: [1.4, false, t => { const k = ease(t / .4); return { at: [0, TALL - .20 * k + .1 * Math.sin(k * Math.PI), 0], turn: [-Math.PI * k, .3 * k, 0], leg: i => [0, .3 + .35 * k, -1.35 * ease((t - .2) / .8)] }; }],
  Rise: [1.5, false, t => { const k = ease(t / .9); return { at: [0, -.5 + (.5 + TALL) * k, 0], turn: [-.5 * (1 - k) + .12 * Math.sin(t * 13) * (1 - k), 0, .12 * Math.sin(t * 17) * (1 - k)], leg: i => [.25 * Math.sin(t * 15 + i) * (1 - k), .9 * (1 - k), 0] }; }],
};

/** horde.js の models.spider になる。material の vertexColors で塗り分ける */
export function createBrood() {
  const hips = new THREE.Bone(), bones = [hips], geo = []; hips.name = 'Hips'; hips.position.y = TALL; const rest = [], q = new THREE.Quaternion(), e = new THREE.Euler();
  geo.push(part(new THREE.IcosahedronGeometry(.17, 1).scale(1, .72, 1.12), 0, 0x241c2c, 0, 0, .06), part(new THREE.IcosahedronGeometry(.29, 2).scale(.95, .86, 1.12), 0, 0x17121d, 0, .10, -.30), part(new THREE.IcosahedronGeometry(.13, 1).scale(1.05, .8, .9), 0, 0xa89d88, 0, -.005, .22)); for (const s of [-1, 1]) { geo.push(part(new THREE.ConeGeometry(.024, .15, 5).rotateX(Math.PI), 0, 0xb5a888, s * .05, -.11, .30)); for (const [x, y, z, r] of [[.035, .015, .335, .024], [.082, .03, .305, .020], [.05, .065, .30, .015]]) geo.push(part(new THREE.IcosahedronGeometry(r, 1), 0, 0xff1a08, s * x, y, z)); geo.push(part(new THREE.BoxGeometry(.035, .012, .24), 0, 0xb9b2b8, s * .07, .345, -.34)); } geo.push(part(new THREE.BoxGeometry(.10, .012, .05), 0, 0xb9b2b8, 0, .35, -.24));
  LEG.forEach(([a, k], i) => { const up = new THREE.Bone(), low = new THREE.Bone(); up.name = `Leg${i}`; low.name = `Shin${i}`; up.position.set(Math.sin(a) * .14, .0, Math.cos(a) * .16 + .03); up.quaternion.setFromEuler(e.set(-.62, a, 0, 'YXZ')); low.position.set(0, 0, .42 * k); low.quaternion.setFromEuler(e.set(1.62, 0, 0)); hips.add(up); up.add(low); bones.push(up, low); rest.push([a, k]);
    const at = bones.length - 2; geo.push(part(rod(.42 * k, .036, .027), at, 0x2b2133), part(new THREE.IcosahedronGeometry(.040, 0), at + 1, 0x8a1410), part(rod(.84 * k, .029, .004), at + 1, 0x15111a)); });
  // 部品は骨から見た場所で作ったので、立った姿勢の場所へ移してから骨につなぐ
  hips.updateMatrixWorld(true); geo.forEach(g => { const b = bones[g.attributes.skinIndex.getX(0)]; g.applyMatrix4(b.matrixWorld); }); const mesh = new THREE.SkinnedMesh(mergeGeometries(geo), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: .15, flatShading: true, emissive: 0x120406 })), scene = new THREE.Group(); mesh.name = 'Spider'; scene.add(mesh); mesh.add(hips); mesh.bind(new THREE.Skeleton(bones));
  const clip = (name, [len, , pose]) => {
    const n = Math.max(2, Math.round(len * FPS) + 1), T = Array.from({ length: n }, (_, i) => i / (n - 1) * len), P = [], R = [], L = LEG.map(() => [[], []]); for (const t of T) { const p = pose(t); P.push(...p.at); R.push(...q.setFromEuler(e.set(...(p.turn ?? [0, 0, 0]), 'YXZ')).toArray()); LEG.forEach(([a, , s], i) => { const [swing, lift, knee] = p.leg(i); L[i][0].push(...q.setFromEuler(e.set(-.62 - lift, a - swing * s, 0, 'YXZ')).toArray()); L[i][1].push(...q.setFromEuler(e.set(1.62 - knee, 0, 0, 'YXZ')).toArray()); }); }
    return new THREE.AnimationClip(name, len, [new THREE.VectorKeyframeTrack('Hips.position', T, P), new THREE.QuaternionKeyframeTrack('Hips.quaternion', T, R), ...L.flatMap(([a, b], i) => [new THREE.QuaternionKeyframeTrack(`Leg${i}.quaternion`, T, a), new THREE.QuaternionKeyframeTrack(`Shin${i}.quaternion`, T, b)])]);
  };
  const { Death, ...rest_ } = POSES; return { scene, animations: [...Object.entries(rest_).map(([n, p]) => clip(n, p)), clip('DeathBack', Death), clip('DeathFront', Death)] };
}
