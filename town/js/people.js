// 街の人。骨つきのモデルを、同じ人どうしまとめて描く（InstancedMesh）。
// 動きは先に骨の行列にして画像へ書きこみ、頂点シェーダーで読む。人数がふえても計算はほとんどふえない。
import * as THREE from 'three';
import { gaitClip, GAITS } from './gait.js';

const FRAMES = 48, ROWS = FRAMES + 1;
const rad = Math.PI / 180;
const turn = (x, y = 0, z = 0) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x * rad, y * rad, z * rad, 'ZYX'));

// ふつうの人の歩き。ヒーローより歩幅がせまく、体もうでもあまり動かさない
const WALK = {
  name: 'Walk', speed: 1.3, stride: 1.24, duty: .62, reach: .27, hip: .952, bob: .014, low: .06, width: .078,
  contact: [[0, -13], [.08, -2], [.2, 0], [.36, 3], [.48, 17], [.62, 44]],
  swing: [[.71, 8, 60, 3], [.8, 25, 57, -8], [.9, 28, 28, -10]],
  lean: [1, 1.5, 2.5], head: 0, pelvis: 5, chest: 5, roll: 2.5, arm: [2, 19], elbow: [17, 9], out: 7, ribbon: 0,
};
const STYLES = {
  salaryman: { walk: { arm: [2, 20] }, right: .45, cloth: { Wool: [0x2a3142, 0x3a3b3f, 0x4a4038, 0x24282b, 0x55595f] } },
  casual_woman: { walk: { width: .058, roll: 3.6, pelvis: 6.5, arm: [2, 17], out: 6 }, left: .35, cloth: { Knit: [0xc08e58, 0x8d3f45, 0x7f93a6, 0xd9cdb8, 0x5c6b4a], Wool: [0x59683f, 0x2f3d5c, 0x8a6f58, 0x3a3a40, 0x7b3f3a] } },
  hoodie_youth: { walk: { arm: [4, 18], elbow: [24, 9], lean: [2, 4, 7], head: 3, out: 9 }, cloth: { Jersey: [0x3f6b52, 0x8f8f92, 0xb5532f, 0x2f4a78, 0xc9a24a], Denim: [0x3c5277, 0x2b2f3a, 0x6b7f9c, 0x8a7a5c, 0x3c5277] } },
  coat_woman: { walk: { width: .055, roll: 3.4, pelvis: 6, arm: [2, 18], out: 7 }, right: .4, cloth: { Wool: [0xc3a273, 0x56606e, 0x8c3f3a, 0x3b3f45, 0xb9b2a6], Knit: [0x9a4a36, 0xe4ddd0, 0x3a3a40, 0xd6c7a8, 0x54708a] } },
};
export const PEOPLE = Object.keys(STYLES);

// 立っているとき：息をして、少しだけ体重を移し、ときどき周りを見る
function idle(p) {
  const u = p * Math.PI * 2, breath = Math.sin(u * 3), sway = Math.sin(u), q = {}, chest = turn(1 + breath * .9, 0, sway * 2);
  q.pos = [.012 * sway, .977 + .0015 * breath, 0];
  q.Hips = turn(-90).multiply(turn(0, sway * 1.2)); q.Spine = turn(1, -sway * .8); q.Chest = chest;
  q.Helmet = turn(3 - breath * .6, 0, 13 * Math.sin(u + 1) + 5 * Math.sin(2 * u));
  for (const [s, k] of [['L', -1], ['R', 1]]) {
    q['Arm' + s] = turn(1 - breath, -k * 6.5, -k * 4); q['Elbow' + s] = turn(-13 - k * 3, 0, k * 6); q['Hand' + s] = turn(-4);
    q['Thigh' + s] = turn(-5, -sway * 1.2, k * 5); q['Shin' + s] = turn(9.5); q['Boot' + s] = turn(-4.5);
  }
  return q;
}
// ジャンプ中
function air() {
  const q = { pos: [0, .96, 0], Hips: turn(-90).multiply(turn(8)), Spine: turn(5), Chest: turn(5), Helmet: turn(-6) };
  for (const [s, k] of [['L', -1], ['R', 1]]) {
    q['Arm' + s] = turn(k > 0 ? 26 : -34, -k * 26); q['Elbow' + s] = turn(-46); q['Hand' + s] = turn(-6);
    q['Thigh' + s] = turn(k > 0 ? -58 : 4); q['Shin' + s] = turn(k > 0 ? 74 : 52); q['Boot' + s] = turn(16);
  }
  return q;
}
// gait.js の動きから、1こまぶんの骨の向きを取り出す
function clipPose(clip) {
  const tracks = new Map(clip.tracks.map((t) => [t.name.split('.')[0] + (t.name.endsWith('position') ? '.pos' : ''), t]));
  const get = (name, i) => new THREE.Quaternion().fromArray(tracks.get(name).values, i * 4);
  const n = tracks.get('Hips').times.length - 1;
  return (p) => {
    const i = Math.round(p * n), q = { pos: [...tracks.get('Hips.pos').values.slice(i * 3, i * 3 + 3)] };
    for (const k of ['Hips', 'Spine', 'Chest', 'Helmet']) q[k] = get(k, i);
    for (const s of ['L', 'R']) {
      q['Arm' + s] = get('Clavicle' + s, i).multiply(get('Arm' + s, i));
      for (const k of ['Elbow', 'Hand', 'Thigh', 'Shin', 'Boot']) q[k + s] = get(k + s, i);
    }
    return q;
  };
}

const CLIPS = ['idle', 'walk', 'jog', 'sprint', 'air'];
const STILL = turn(1);

// 1人ぶんの準備：骨の動きの画像、近く用と遠く用の形、材質
function prepare(root, name) {
  const style = STYLES[name], near = [], far = [];
  let skeleton, scale = 1;
  root.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    if (!o.name.startsWith(name)) return;
    const distant = o.name.startsWith(name + '_far');
    (distant ? far : near).push({ geometry: o.geometry, source: o.material });
    if (!distant) { skeleton = o.skeleton; scale = o.userData.scale ?? o.parent.userData.scale; }
  });
  const bones = Object.fromEntries(skeleton.bones.map((b) => [(b.userData.name ?? b.name).replace(name, '').replace(':', ''), b]));
  const order = skeleton.bones.map((b) => Object.keys(bones).find((k) => bones[k] === b));
  const walk = { ...WALK, ...style.walk };
  const poses = [idle, clipPose(gaitClip(walk)), clipPose(gaitClip(GAITS[1])), clipPose(gaitClip(GAITS[2])), air];
  const W = order.length * 3, data = new Uint16Array(W * ROWS * CLIPS.length * 4), m = new THREE.Matrix4(), bag = new THREE.Vector3(), half = THREE.DataUtils.toHalfFloat;
  const calm = (q, s) => { const k = style[s === 'L' ? 'left' : 'right']; if (k) q['Arm' + s].slerp(turn(s === 'L' ? -3 : 2, s === 'L' ? 3.5 : -9), 1 - k); }; // かばんを持つ側は、あまり振らない
  poses.forEach((pose, c) => {
    for (let f = 0; f < ROWS; f++) {
      const q = pose(f / FRAMES); calm(q, 'L'); calm(q, 'R');
      bones.Hips.position.set(...q.pos);
      for (const k of order) if (q[k]) bones[k].quaternion.copy(q[k]);
      bones.Hips.updateMatrixWorld(true);
      // 手さげかばんは手の位置についていくが、向きはあまり変わらない
      bag.setFromMatrixPosition(bones.HandR.matrixWorld); bones.Bag.position.copy(bones.Hips.worldToLocal(bag)); bones.Bag.quaternion.copy(q.Hips).invert().multiply(turn(-90)).slerp(STILL, .15); bones.Bag.updateMatrixWorld(true);
      skeleton.bones.forEach((b, j) => {
        const a = m.multiplyMatrices(b.matrixWorld, skeleton.boneInverses[j]).elements;
        for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) data[((c * ROWS + f) * W + j * 3 + r) * 4 + k] = half(a[k * 4 + r]);
      });
    }
  });
  const map = new THREE.DataTexture(data, W, ROWS * CLIPS.length, THREE.RGBAFormat, THREE.HalfFloatType);
  map.magFilter = map.minFilter = THREE.LinearFilter; map.needsUpdate = true;

  const code = `
    attribute vec4 skinIndex; attribute vec4 skinWeight; attribute vec4 aPose;
    uniform highp sampler2D uBones;
    vec4 boneRow(float x) { x = (x + .5) / ${W}.; return mix(texture2D(uBones, vec2(x, aPose.x)), texture2D(uBones, vec2(x, aPose.y)), aPose.z); }
    mat4 bodySkin() {
      vec4 a = vec4(0.), b = vec4(0.), c = vec4(0.), w = skinWeight / dot(skinWeight, vec4(1.));
      for (int i = 0; i < 4; i++) { if (w[i] < .004) continue; float x = skinIndex[i] * 3.; a += w[i] * boneRow(x); b += w[i] * boneRow(x + 1.); c += w[i] * boneRow(x + 2.); }
      return transpose(mat4(a, b, c, vec4(0., 0., 0., 1.)));
    }`;
  const patch = (mat, normals) => {
    mat.onBeforeCompile = (s) => {
      s.uniforms.uBones = { value: map };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + code);
      if (normals) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nmat4 bodyM = bodySkin(); objectNormal = mat3(bodyM) * objectNormal;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = (bodyM * vec4(transformed, 1.)).xyz;');
      else s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = (bodySkin() * vec4(transformed, 1.)).xyz;');
    };
    mat.customProgramCacheKey = () => 'townsfolk' + normals;
    return mat;
  };
  const depth = patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), false), made = new Map();
  for (const p of [...near, ...far]) {
    if (!made.has(p.source)) made.set(p.source, patch(p.source.clone(), true));
    p.material = made.get(p.source);
    for (const t of [p.material.map, p.material.normalMap]) if (t) t.anisotropy = 4;
  }
  const cloth = Object.fromEntries(Object.entries(style.cloth).map(([k, list]) => {
    const base = new THREE.Color(list[0]);
    return [k, list.map((h) => { const c = new THREE.Color(h); return c.setRGB(c.r / base.r, c.g / base.g, c.b / base.b); })];
  }));
  return { name, scale, stride: walk.stride * scale, near, far, depth, cloth };
}

const kits = new Map();
export function buildPeople(root) { for (const name of PEOPLE) kits.set(name, prepare(root, name)); }

// 同じ人を count 人まで描く入れ物
function group(kit, list, count) {
  const pose = new THREE.InstancedBufferAttribute(new Float32Array(count * 4), 4).setUsage(THREE.DynamicDrawUsage);
  const meshes = list.map((p) => {
    const g = new THREE.BufferGeometry();
    for (const [k, a] of Object.entries(p.geometry.attributes)) g.setAttribute(k, a);
    g.setIndex(p.geometry.index); g.setAttribute('aPose', pose);
    const m = new THREE.InstancedMesh(g, p.material, count);
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    m.customDepthMaterial = kit.depth; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.count = 0;
    m.userData.cloth = kit.cloth[p.source.name];
    if (m.userData.cloth) { m.setColorAt(0, new THREE.Color(1, 1, 1)); m.instanceColor.setUsage(THREE.DynamicDrawUsage); }
    return m;
  });
  let n = 0;
  return {
    meshes,
    begin() { n = 0; },
    add(matrix, a, b, mix, look = 0) {
      pose.setXYZW(n, a, b, mix, 0);
      for (const m of meshes) { m.setMatrixAt(n, matrix); if (m.userData.cloth) m.setColorAt(n, m.userData.cloth[look % m.userData.cloth.length]); }
      n++;
    },
    end() {
      pose.needsUpdate = true;
      for (const m of meshes) { m.count = n; m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
    },
  };
}
// 動きの種類と位相（0〜1）から、画像の中の高さを出す
const row = (clip, p) => (clip * ROWS + .5 + (p - Math.floor(p)) * FRAMES) / (ROWS * CLIPS.length);

const M = new THREE.Matrix4(), V = new THREE.Vector3(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);

export function createCrowdSets(scene, people, touch) {
  const reach = touch ? 9 : 15;
  const sets = PEOPLE.map((name) => {
    const kit = kits.get(name), list = people.filter((p) => p.model === name);
    const near = group(kit, kit.near, list.length), far = group(kit, kit.far, list.length);
    list.forEach((p, i) => { p.look = i; p.size = kit.scale * (.975 + .05 * ((i * .618) % 1)); p.stride = kit.stride * p.size / kit.scale; p.rest = i * .37; });
    scene.add(...near.meshes, ...far.meshes);
    return { list, near, far };
  });
  return (dt, eye, visible) => {
    for (const { list, near, far } of sets) {
      near.begin(); far.begin();
      for (const p of list) {
        p.rest += dt / 9;
        if (!visible(p.x, p.y + 1, p.z, 1.6)) continue;
        M.compose(V.set(p.x, p.y, p.z), Q.setFromAxisAngle(UP, p.rot), S.setScalar(p.size));
        const close = Math.hypot(p.x - eye.x, p.y - eye.y, p.z - eye.z) < reach + (p.close ? 1.5 : 0);
        p.close = close; (close ? near : far).add(M, row(0, p.rest), row(1, p.phase), p.amount, p.look);
      }
      near.end(); far.end();
    }
  };
}

// 自分で動かす人
export function createAvatar(name) {
  const kit = kits.get(name), g = new THREE.Group(), body = group(kit, kit.near, 1), s = kit.scale;
  g.add(...body.meshes); M.makeScale(s, s, s);
  const steps = [[0, 0], [1.3 * s, kit.stride], [4.6 * s, 2.62 * s], [8.2 * s, 3.8 * s]];
  let phase = 0, rest = 0, pace = 0, lift = 0;
  const own = new THREE.Matrix4().makeScale(s, s, s);
  g.animate = (dt, speed, up) => {
    pace += (speed - pace) * Math.min(1, dt * 10); if (speed < .05 && pace < .05) pace = 0;
    lift += ((up ? 1 : 0) - lift) * Math.min(1, dt * 12); if (!up && lift < .02) lift = 0;
    let i = 0; while (i < 2 && pace > steps[i + 1][0]) i++;
    const [v0, d0] = steps[i], [v1, d1] = steps[i + 1], t = Math.min(1, Math.max(0, (pace - v0) / (v1 - v0)));
    const stride = i ? d0 + (d1 - d0) * t : d1;
    phase += dt * pace / stride * (1 - lift * .8); rest += dt / 9;
    const a = row(i, i ? phase : rest), b = row(i + 1, phase);
    body.begin();
    if (lift > 0) body.add(own, t > .5 ? b : a, row(4, 0), lift); else body.add(own, a, b, t);
    body.end();
  };
  g.animate(0, 0, false);
  return g;
}
