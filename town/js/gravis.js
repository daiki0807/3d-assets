import * as THREE from 'three';
import { GAITS, gaitClip, gaitMix } from './gait.js';
import { powers } from '../../gravis/src/effects.js';
import { heroEnvironment, polish } from '../../gravis/src/finish.js';
import { smoothPose, spring } from './smooth.js';
import { loadGLB } from './world.js';

const FLOW = 58, LAG = 2 / FLOW; // 姿勢が目標に追いつく強さと、それによる遅れ（秒）

const names = ['Idle', 'Walk', 'Run', 'Jump', 'Hover', 'Flight', 'Gravity', 'Shockwave', 'Dash', 'HeroLanding'];

export async function createGravis(renderer) {
  const { scene: body, animations } = await loadGLB('../gravis/Gravis.glb');
  const avatar = new THREE.Group(), fx = new THREE.Group();
  avatar.name = 'GRAVIS 05';
  avatar.add(body, fx);
  body.traverse(o => {
    if (!o.isMesh) return;
    o.frustumCulled = false;
    o.castShadow = o.receiveShadow = true;
  });
  // Glossy armor mirrors its own sky and skyline, one set per time of day.
  const reflections = {};
  function setMood(name) {
    reflections[name] ??= heroEnvironment(renderer, name).texture;
    polish(body, reflections[name], { day: .9, golden: .8, night: .75 }[name]);
  }
  const hips = body.getObjectByName('Hips');
  // Let the town supply vertical movement, including curbs and stair landings.
  const jump = THREE.AnimationClip.findByName(animations, 'Jump');
  const root = jump.tracks.find(track => track.name === 'Hips.position');
  for (let i = 1; i < root.values.length; i += 3) root.values[i] = Math.min(.96, root.values[i]);
  const pose = smoothPose(body, hips);
  const mixer = new THREE.AnimationMixer(body);
  const actions = names.map((name, i) => {
    const action = mixer.clipAction(THREE.AnimationClip.findByName(animations, name));
    if (i >= 6 || i === 3) {
      action.setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
    }
    return action;
  });
  // Walk, jog and sprint share one foot phase and are mixed by speed.
  const gaits = GAITS.map(g => mixer.clipAction(gaitClip(g)));
  gaits.forEach(a => { a.timeScale = 0; });
  const effects = powers(fx, body);
  fx.visible = false;
  const sounds = names.slice(6).map(name => new Audio('../gravis/src/' + name + '.wav'));
  let mode = 0, flying = false, sound = false, dash = 0, jumpTime = 0;
  let stridePhase = 0, pace = 0, bank = 0, pitch = 0, soar = 0, flow = FLOW;
  const PIVOT = new THREE.Vector3(0, 1.55, 0), tip = new THREE.Vector3();
  // 撃つときに腕を的へのばす。アニメーションの上から重ね、次のコマの前にもとへ戻す
  const joint = n => body.getObjectByName(n);
  const arms = ['R', 'L'].map(k => ({ chain: [[joint('Arm' + k), joint('Elbow' + k)], [joint('Elbow' + k), joint('Hand' + k)]], time: 0, up: { x: 0, v: 0 }, kick: { x: 0, v: 0 } }));
  const target = new THREE.Vector3(), pa = new THREE.Vector3(), pb = new THREE.Vector3(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), still = new THREE.Quaternion();
  function point(dt) {
    for (const arm of arms) {
      arm.time -= dt;
      const w = Math.min(1, Math.max(0, spring(arm.up, arm.time > 0 ? 1 : 0, arm.time > 0 ? 34 : 9, dt)));
      spring(arm.kick, 0, 24, dt);
      if (w < .004) continue;
      avatar.updateMatrixWorld(true);
      for (const [bone, tip] of arm.chain) {
        bone.getWorldPosition(pa); tip.getWorldPosition(pb).sub(pa).normalize(); pa.subVectors(target, pa).normalize();
        pa.y += arm.kick.x * .5; pa.normalize();
        qa.setFromUnitVectors(pb, pa); qb.copy(still).slerp(qa, w).multiply(bone.getWorldQuaternion(qa));
        bone.quaternion.copy(bone.parent.getWorldQuaternion(qa).invert().multiply(qb)); bone.updateMatrixWorld(true);
      }
    }
  }
  // Modes 1 and 2 are the same moving state, so crossing the speed line never restarts a fade.
  const weights = actions.map((a, i) => i === 0 ? 1 : 0);
  let from = weights.slice(), fade = 1;
  actions[0].play();

  const moving = m => m === 1 || m === 2;
  function switchTo(next, instant = false) {
    if (next === mode && !instant) return;
    if (mode >= 6) sounds[mode - 6].pause();
    const previous = mode;
    mode = next;
    if (!instant && moving(previous) && moving(next)) return;
    from = weights.slice();
    fade = instant || (previous === 0 && mode >= 6) ? 1 : 0;
    if (!moving(mode)) actions[mode].reset().play();
    if (mode === 3) jumpTime = 0;
    if (mode >= 6) {
      const audio = sounds[mode - 6];
      audio.currentTime = 0;
      if (sound) audio.play().catch(() => {});
    }
  }

  function reset() {
    for (const arm of arms) { arm.time = 0; arm.up = { x: 0, v: 0 }; arm.kick = { x: 0, v: 0 }; }
    pose.restore(); pose.snap();
    flying = false;
    stridePhase = pace = bank = pitch = soar = 0;
    body.rotation.set(0, 0, 0);
    switchTo(0, true);
    body.position.set(0, 0, 0);
    dash = 0;
    effects(0, 0, 0, 0);
    fx.visible = false;
  }

  return {
    avatar, body, reset, setMood,
    get mode() { return mode; },
    get busy() { return mode >= 6; },
    get flying() { return flying; },
    get sound() { return sound; },
    get lift() { return mode === 9 ? Math.max(0, hips.position.y - .9) : flying ? .62 : 0; },
    // 技が決まってからの秒数。まだなら負の数
    get landed() { return mode < 6 ? -1 : actions[mode].time - LAG - [1.59, .55, .525, 266 / 240][mode - 6]; },
    get shake() {
      const t = this.landed;
      return t >= 0 ? Math.sin(t * 46) * Math.exp(-t * 11) * (mode === 9 ? .075 : .034) : 0;
    },
    fly() { if (!this.busy) flying = !flying; },
    // 撃つ腕を的へ向け、弾の出る場所を out に入れて返す。side は 0 が右手、1 が左手、2 が両手
    raise(at, side) {
      target.copy(at);
      arms.forEach((arm, i) => { if (side === 2 || side === i) arm.time = Math.max(arm.time, .4); });
    },
    raised(side) { return side === 2 ? Math.min(arms[0].up.x, arms[1].up.x) : arms[side].up.x; },
    shoot(at, side, out) {
      this.raise(at, side);
      arms.forEach((arm, i) => { if (side === 2 || side === i) arm.kick.v += 22; });
      if (side === 2) arms[0].chain[0][0].getWorldPosition(out).add(arms[1].chain[0][0].getWorldPosition(pa)).multiplyScalar(.5);
      else arms[side].chain[0][0].getWorldPosition(out);
      return out.addScaledVector(pa.subVectors(at, out).normalize(), .8);
    },
    // 急降下で地面が近づいたら、着く時刻に合わせてヒーロー着地の姿勢へ入る。left は着くまでの秒数
    brace(left) {
      if (mode === 9) return;
      switchTo(9);
      actions[9].time = 266 / 240 - left; sounds[3].currentTime = actions[9].time;
    },
    slam() { this.brace(0); flying = false; actions[9].time = Math.max(actions[9].time, 266 / 240); },
    audio() {
      sound = !sound;
      if (!sound) sounds.forEach(a => a.pause());
      else if (this.busy) {
        const a = sounds[mode - 6];
        a.currentTime = actions[mode].time;
        a.play().catch(() => {});
      }
    },
    cast(next) {
      if (this.busy || flying) return;
      switchTo(next);
    },
    advance(dt, speed, air, moveDash, turn = 0, thrust = 0, { climb = 0, turbo = 0, time = 0, dive = false } = {}) {
      pose.restore();
      if (this.busy && actions[mode].paused) {
        // 技の終わりは、最後の姿勢から立ち姿へそのままつなぐ
        // ダッシュは体が前へ出た姿勢で終わるので、重ねずに切りかえて、進んだ分を地図の位置へ移す
        const rooted = mode === 8;
        if (rooted) { pose.shift(dash); dash = 0; }
        switchTo(0, rooted);
        effects(0, 0, 0, 0); fx.visible = false;
      }
      if (!this.busy) {
        // Separate entry and exit speeds to avoid retriggering a clip at the threshold.
        const running = speed > (mode === 2 ? 2.6 : 3.1);
        const next = flying ? (speed > .12 ? 5 : 4) : air ? 3 : speed < (moving(mode) ? .25 : .11) ? 0 : running ? 2 : 1;
        switchTo(next);
      }
      fade = Math.min(1, fade + dt / (mode >= 6 && from[1] < .1 ? .115 : .2));
      const k = fade * fade * (3 - 2 * fade);
      const state = moving(mode) ? 1 : mode;
      actions.forEach((action, i) => {
        weights[i] = from[i] * (1 - k) + (i === state ? k : 0);
        if (moving(i)) return;
        action.setEffectiveWeight(weights[i]);
        if (!weights[i] && i !== mode && !(i === 0 && weights[1]) && action.isScheduled()) action.stop();
      });
      // The feet follow the distance covered on the map. Keep stepping while fading out.
      pace = THREE.MathUtils.damp(pace, moving(mode) ? speed : Math.min(pace, speed), 14, dt);
      const { w, stride } = gaitMix(pace);
      // Creeping uses shorter steps, not slow-motion ones: ease the walk toward the standing pose.
      const step = Math.min(1, .5 + .5 * pace / GAITS[0].speed);
      if (weights[1] && step < 1) {
        if (!actions[0].isScheduled()) actions[0].play();
        actions[0].setEffectiveWeight(weights[0] + weights[1] * (1 - step));
      }
      if (weights[1]) stridePhase = (stridePhase + dt * speed / (stride * step)) % 1;
      else stridePhase = 0;
      gaits.forEach((action, i) => {
        const weight = weights[1] * w[i] * step;
        if (weight && !action.isScheduled()) action.play();
        action.setEffectiveWeight(weight);
        action.time = stridePhase;
        if (!weight && action.isScheduled()) action.stop();
      });
      // Lean into curves and into acceleration, pivoting at the feet.
      const lively = this.busy || air ? 0 : 1;
      bank = THREE.MathUtils.damp(bank, lively * THREE.MathUtils.clamp(-turn * (flying ? 4 + speed * .5 : speed) * (flying ? .034 : .011), flying ? -.85 : -.24, flying ? .85 : .24), this.busy ? 14 : flying ? 5 : 7, dt);
      pitch = THREE.MathUtils.damp(pitch, lively * (flying ? THREE.MathUtils.clamp(-climb * (speed > 2 ? .035 : .006) + turbo * .1 + thrust * .003, -.6, dive ? 1.05 : .5) : THREE.MathUtils.clamp(thrust * .008, -.1, .13)), this.busy ? 14 : dive ? 13 : flying ? 5 : 8, dt);
      // ターボのときは、風を受けて体が細かくゆれる
      const buzz = turbo * .012;
      body.rotation.set(pitch + buzz * Math.sin(time * 71), 0, bank + buzz * Math.sin(time * 53));
      actions[5].timeScale = 1 + turbo * 1.6;
      if (mode === 3) {
        // The town already integrates jump height. Sample just the airborne poses.
        jumpTime += dt;
        actions[3].time = Math.min(.77, .18 + .59 * jumpTime / .736) * actions[3].getClip().duration;
        actions[3].timeScale = 0;
      }
      mixer.update(dt);
      if (flying || arms[0].up.x > .004 || arms[1].up.x > .004) point(dt);
      // 歩き・走りが続いている間は強く追いつかせ、足が地面をすべらないようにする
      flow = moving(mode) && fade === 1 ? THREE.MathUtils.damp(flow, 170, 6, dt) : Math.min(flow, FLOW);
      pose.apply(flow, dt);
      if (mode === 8) {
        // Transfer root motion to the collision controller only once.
        const next = THREE.MathUtils.clamp(hips.position.z + .01, dash, 2.9);
        if (next > dash) moveDash(next - dash);
        dash = next;
      }
      // 飛んでいるときは、足もとではなく体の真ん中を軸に傾ける
      soar = THREE.MathUtils.damp(soar, flying ? 1 : 0, 6, dt);
      tip.copy(PIVOT).applyEuler(body.rotation).sub(PIVOT).multiplyScalar(-soar);
      body.position.set(tip.x, tip.y, tip.z - dash);
    },
    renderEffects() {
      if (!this.busy) return;
      const action = actions[mode];
      fx.visible = true;
      avatar.updateMatrixWorld(true);
      effects(mode, Math.max(0, action.time - LAG) / action.getClip().duration, hips.position.z - dash, dash);
      const a = sounds[mode - 6];
      if (sound && !a.paused && Math.abs(a.currentTime - action.time) > .085) a.currentTime = action.time;
    }
  };
}
