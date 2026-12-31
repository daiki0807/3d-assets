// GRAVISの歩き・小走り・全力疾走。3つとも同じ部品で作り、同じ足の位相でなめらかに混ぜる。
import { AnimationClip, Euler, Quaternion, QuaternionKeyframeTrack, VectorKeyframeTrack } from 'three';

const rad = Math.PI / 180, tau = 2 * Math.PI, LEG = .44, HIP = .109, FRAMES = 96;
const { sin, cos } = Math;
const mix = (a, b, t) => a + (b - a) * t;
// 角度はすべて度。骨組みの座標はZが上、-Yが前
const rot = (x, y = 0, z = 0) => new Quaternion().setFromEuler(new Euler(x * rad, y * rad, z * rad, 'ZYX'));

// speed: この速さで足が地面に対して止まって見える / stride: 1周期（2歩）で進む距離 / duty: 片足が地面についている割合
// contact: かかとの上がり [位相, 角度] / swing: 空中の足 [位相, ももの前上げ, ひざの曲げ, 足首]
export const GAITS = [
  {
    name: 'TownWalk', speed: 1.9, stride: 1.42, duty: .6, reach: .33, hip: .944, bob: .017, low: .05, width: .075,
    contact: [[0, -14], [.08, -2], [.2, 0], [.34, 3], [.46, 18], [.6, 48]],
    swing: [[.7, 11, 68, 4], [.8, 31, 62, -9], [.9, 32, 30, -10]],
    lean: [2, 3, 5], head: 1, pelvis: 6, chest: 8, roll: 3, arm: [2, 25], elbow: [24, 12], out: 9, ribbon: -48,
  },
  {
    name: 'TownJog', speed: 4.6, stride: 2.62, duty: .34, reach: .28, hip: .926, bob: .029, low: .14, width: .055,
    contact: [[0, -3], [.05, 0], [.12, 2], [.19, 12], [.27, 34], [.34, 58]],
    swing: [[.44, -5, 72, 10], [.55, 26, 98, 3], [.66, 49, 90, -6], [.77, 50, 62, -9], [.89, 34, 30, -5]],
    lean: [6, 11, 15], head: 3, pelvis: 9, chest: 13, roll: 4, arm: [5, 42], elbow: [84, 14], out: 11, ribbon: -22,
  },
  {
    name: 'TownSprint', speed: 8.2, stride: 3.8, duty: .235, reach: .25, hip: .93, bob: .034, low: .11, width: .04,
    contact: [[0, 0], [.045, 0], [.09, 5], [.14, 20], [.19, 42], [.235, 64]],
    swing: [[.33, -19, 66, 13], [.44, 15, 116, 9], [.55, 55, 126, -2], [.66, 79, 106, -8], [.76, 75, 76, -10], [.86, 53, 46, -8], [.94, 36, 28, -4]],
    lean: [9, 18, 25], head: 5, pelvis: 11, chest: 17, roll: 5, arm: [6, 60], elbow: [92, 24], out: 14, ribbon: -10,
  },
];

// 端のつながる3次スプライン。角度だけでなく、角速度と角加速度まで途切れない
function periodic(xs, ys) {
  const n = xs.length, h = xs.map((x, i) => (i + 1 < n ? xs[i + 1] : xs[0] + 1) - x);
  const rows = xs.map((_, i) => {
    const a = (i + n - 1) % n, b = (i + 1) % n, row = Array(n + 1).fill(0);
    row[a] += h[a]; row[i] += 2 * (h[a] + h[i]); row[b] += h[i];
    row[n] = 6 * ((ys[b] - ys[i]) / h[i] - (ys[i] - ys[a]) / h[a]);
    return row;
  });
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    if (i === j) continue;
    const f = rows[j][i] / rows[i][i];
    for (let k = i; k <= n; k++) rows[j][k] -= f * rows[i][k];
  }
  const m = rows.map((r, i) => r[n] / r[i]);
  return (p) => {
    p -= Math.floor(p);
    let i = n - 1; while (xs[i] > p) i--;
    const j = (i + 1) % n, b = (p - xs[i]) / h[i], a = 1 - b;
    return a * ys[i] + b * ys[j] + h[i] * h[i] / 6 * ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[j]);
  };
}

// 腰まわりの動き。p=0 で右足（side=1）が着地する
function trunk(g, p) {
  const u = tau * p, swing = cos(u - .25);
  const height = g.hip - g.bob * cos(2 * (u - tau * g.low));
  const pelvis = rot(g.lean[0], g.roll * sin(u + .35), -g.pelvis * swing);
  return { u, swing, height, sway: .013 * sin(u + .35), pelvis };
}

function legCurves(g) {
  const keys = [];
  // 接地中は、足が地面の上で止まるように、ひざと股関節を逆算する
  const dense = periodic([...g.contact.map(k => k[0]), ...g.swing.map(k => k[0])], [...g.contact.map(k => k[1]), ...g.swing.map(k => k[2] - k[1] + k[3])]);
  const steps = Math.max(8, Math.round(g.duty * 40));
  for (let i = 0; i <= steps; i++) {
    const p = g.duty * i / steps, lift = dense(p) * rad, t = trunk(g, p);
    const hip = rotate(t.pelvis, HIP);
    // つま先（かかと着地のときは、かかと）を軸に足が回る
    const arm = lift > 0 ? .204 : -.07;
    const forward = g.reach - g.stride * p + .1 * sin(lift) + arm * (1 - cos(lift));
    const ankle = .1 * cos(lift) + arm * sin(lift);
    const down = t.height + hip.z - ankle, ahead = forward + hip.y, side = g.width - hip.x - t.sway;
    const drop = Math.hypot(down, side), reach = Math.min(.8785, Math.hypot(drop, ahead));
    const bend = Math.acos(reach / (2 * LEG)) / rad;
    const thigh = Math.atan2(ahead, drop) / rad + bend;
    keys.push([p, thigh, 2 * bend, lift / rad - (2 * bend - thigh), -Math.atan2(side, down) / rad]);
  }
  for (const [p, thigh, knee, ankle] of g.swing) keys.push([p, thigh, knee, ankle, 1.5]);
  const xs = keys.map(k => k[0]);
  return [1, 2, 3, 4].map(i => periodic(xs, keys.map(k => k[i])));
}
function rotate(q, x) {
  // (x,0,0) を回した位置
  const { x: a, y: b, z: c, w } = q;
  return { x: x * (1 - 2 * (b * b + c * c)), y: x * 2 * (a * b + w * c), z: x * 2 * (a * c - w * b) };
}

export function gaitClip(g) {
  const curves = legCurves(g), times = [], positions = [], samples = new Map();
  const add = (name, q) => {
    if (!samples.has(name)) samples.set(name, []);
    const list = samples.get(name);
    if (list.length && list.at(-1).dot(q) < 0) q.set(-q.x, -q.y, -q.z, -q.w);
    list.push(q);
  };
  const local = (parent, q) => parent.clone().invert().multiply(q);
  for (let f = 0; f <= FRAMES; f++) {
    const p = f / FRAMES, { u, swing, height, sway, pelvis } = trunk(g, p);
    const load = cos(2 * (u - tau * g.low));
    times.push(p);
    positions.push(sway, height, 0);
    // 腰と肩は逆にひねり、頭は前を向いたまま保つ
    const spine = rot(g.lean[1] + .8 * load, -g.roll * .3 * sin(u + .35), mix(-g.pelvis, g.chest, .5) * swing);
    const chest = rot(g.lean[2] + 1.6 * cos(2 * (u - tau * g.low) - .5), -g.roll * .5 * sin(u + .35), g.chest * swing);
    add('Hips', rot(-90).multiply(pelvis));
    add('Spine', local(pelvis, spine));
    add('Chest', local(spine, chest));
    add('Helmet', local(chest, rot(g.head + .8 * load, 0, g.chest * .1 * swing)));
    for (const side of ['L', 'R']) {
      const s = side === 'L' ? -1 : 1, q = p + (s < 0 ? .5 : 0);
      const [thigh, knee, ankle, tilt] = curves.map(c => c(q));
      const hipJoint = rot(0, s * tilt).multiply(rot(-thigh));
      add('Thigh' + side, local(pelvis, hipJoint));
      add('Shin' + side, rot(knee));
      add('Boot' + side, rot(ankle));

      // うでは肩から振り、前で深く、後ろで浅くひじを曲げる
      const back = s * swing, late = s * cos(u - .6);
      const collar = rot(0, -s * 3, s * g.chest * .45 * back);
      const upper = rot(g.arm[0] + g.arm[1] * back, -s * (g.out + 3 * back), s * (-5 + 7 * back));
      add('Clavicle' + side, collar);
      add('Arm' + side, local(chest.clone().multiply(collar), upper));
      add('Elbow' + side, rot(-g.elbow[0] + g.elbow[1] * late, 0, s * 6));
      add('Hand' + side, rot(-4 + 5 * late, 0, s * 6));
      for (let j = 0; j < 4; j++) add('Finger' + side + j, rot(0, s * 41));

      // マフラーは、根もとから先へ波が伝わる
      let parent = chest;
      for (let j = 0; j < 7; j++) {
        const grow = .5 + j * .14;
        const ribbon = rot(g.ribbon + grow * 8 * sin(2 * u - j * .75 + s * .6), 4 * cos(u - j * .6), s * 8 + grow * 7 * sin(u - j * .55));
        add('Silk' + side + j, local(parent, ribbon));
        parent = ribbon;
      }
    }
  }
  const tracks = [new VectorKeyframeTrack('Hips.position', times, positions)];
  for (const [name, list] of samples) tracks.push(new QuaternionKeyframeTrack(name + '.quaternion', times, list.flatMap(q => q.toArray())));
  return new AnimationClip(g.name, 1, tracks);
}

// 速さから、3つの動きの混ぜ具合と、1周期で進む距離を出す
export function gaitMix(speed) {
  const [a, b, c] = GAITS;
  const w = speed <= a.speed ? [1, 0, 0]
    : speed < b.speed ? [(b.speed - speed) / (b.speed - a.speed), (speed - a.speed) / (b.speed - a.speed), 0]
      : speed < c.speed ? [0, (c.speed - speed) / (c.speed - b.speed), (speed - b.speed) / (c.speed - b.speed)] : [0, 0, 1];
  return { w, stride: w.reduce((sum, k, i) => sum + k * GAITS[i].stride, 0) };
}
