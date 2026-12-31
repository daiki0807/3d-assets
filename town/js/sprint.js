import { AnimationClip, Euler, Quaternion, QuaternionKeyframeTrack, VectorKeyframeTrack } from 'three';

// One cycle spans two steps. Work in the rig's Z-up frame until the root.
export const STRIDE = 2.55;
const rad = Math.PI / 180, tau = 2 * Math.PI;
const { cos, sin } = Math;
function rot(x, y = 0, z = 0) {
  return new Quaternion().setFromEuler(new Euler(x * rad, y * rad, z * rad, 'ZYX'));
}
function smooth(a, b, v) {
  const t = Math.max(0, Math.min(1, (v - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

export function sprintClip() {
  const times = [], samples = new Map();
  const add = (name, q) => {
    if (!samples.has(name)) samples.set(name, []);
    const values = samples.get(name);
    if (values.length && values.at(-1).dot(q) < 0) q.set(-q.x, -q.y, -q.z, -q.w);
    values.push(q);
  };
  const positions = [];
  for (let frame = 0; frame <= 128; frame++) {
    const phase = frame / 128, u = tau * phase;
    times.push(phase);
    const load = cos(2 * u - 1.76), swing = cos(u - .32);
    const height = .871 - .043 * load;
    const sway = .016 * sin(u + .54);
    positions.push(sway, height, 0);
    const pelvis = rot(0, 0, -9 * swing);
    const spine = rot(18 + 1.8 * load, -2 * sin(u), 3 * swing);
    const chest = rot(28 + 2.4 * cos(2 * u - 2), -3 * sin(u), 13 * swing);
    add('Hips', rot(-90).multiply(pelvis));
    add('Spine', pelvis.clone().invert().multiply(spine));
    add('Chest', spine.clone().invert().multiply(chest));
    add('Helmet', chest.clone().invert().multiply(rot(9 + 1.4 * load, 0, 2 * swing)));
    for (const side of ['L', 'R']) {
      const s = side === 'L' ? -1 : 1;
      const p = (phase + (s < 0 ? .5 : 0)) % 1;
      // Hold the sole, roll over the toe, then bring the heel under the hip.
      const t = Math.max(0, (p - .32) / .68);
      const pitch = 65 * rad * smooth(.1, .45, p) * (1 - smooth(.61, .96, p));
      const sweep = t ** 3 * (10 - 15 * t + 6 * t * t);
      const back = STRIDE * (p - .12 - sweep) -
        (.1 * sin(pitch) + .204 * (1 - cos(pitch))) * (1 - smooth(0, .46, t));
      const ankle = .1 * cos(pitch) + .204 * sin(pitch) +
        .215 * sin(Math.PI * t) ** 2 * (1 + .25 * cos(Math.PI * t)) +
        .080 * sin(Math.PI * smooth(.795, 1, p));
      const yaw = -9 * rad * swing;
      const dy = back - s * .109 * sin(yaw);
      const dx = s * .109 * (1 - cos(yaw)) - sway;
      const down = height - ankle, h = Math.hypot(down, dx);
      const bend = Math.acos(Math.min(1, Math.hypot(h, dy) / .88));
      const thigh = rot(0, -Math.atan2(dx, down) / rad).multiply(rot((Math.atan2(dy, h) - bend) / rad));
      const shin = rot(2 * bend / rad);
      add('Thigh' + side, pelvis.clone().invert().multiply(thigh));
      add('Shin' + side, shin);
      add('Boot' + side, thigh.clone().multiply(shin).invert().multiply(rot(pitch / rad)));

      // Shoulders counter the pelvis. The forearm follows the upper arm.
      const arm = s * cos(u - .32);
      const collar = rot(0, -s * (4 - 2 * arm), s * 9 * arm);
      add('Clavicle' + side, collar);
      const upper = rot(9 + 58 * arm, -s * (12 + 2 * sin(tau * p)), s * (-3 + 6 * arm));
      add('Arm' + side, chest.clone().multiply(collar).invert().multiply(upper));
      add('Elbow' + side, rot(-79 + 19 * s * cos(u - .67)));
      add('Hand' + side, rot(-6, 0, s * 9));
      for (let j = 0; j < 4; j++) add('Finger' + side + j, rot(0, s * 41));
      let parent = chest;
      for (let j = 0; j < 7; j++) {
        const ribbon = rot(-12 + 7 * sin(2 * u - j * .72 + s), 4 * cos(u - j * .6), s * 9 + 7 * sin(u - j * .47));
        add('Silk' + side + j, parent.clone().invert().multiply(ribbon));
        parent = ribbon;
      }
    }
  }
  const tracks = [new VectorKeyframeTrack('Hips.position', times, positions)];
  for (const [name, values] of samples) {
    tracks.push(new QuaternionKeyframeTrack(name + '.quaternion', times, values.flatMap(q => q.toArray())));
  }
  return new AnimationClip('TownSprint', 1, tracks);
}
