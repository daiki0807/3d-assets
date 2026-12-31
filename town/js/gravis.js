import * as THREE from 'three';
import { sprintClip, STRIDE } from './sprint.js';
import { powers } from '../../gravis/src/effects.js';
import { loadGLB } from './world.js';

const names = ['Idle', 'Walk', 'Run', 'Jump', 'Hover', 'Flight', 'Gravity', 'Shockwave', 'Dash', 'HeroLanding'];

export async function createGravis() {
  const { scene: body, animations } = await loadGLB('../gravis/Gravis.glb');
  const avatar = new THREE.Group(), fx = new THREE.Group();
  avatar.name = 'GRAVIS 05';
  avatar.add(body, fx);
  body.traverse(o => {
    if (!o.isMesh) return;
    o.frustumCulled = false;
    o.castShadow = o.receiveShadow = true;
    o.material.side = THREE.DoubleSide;
  });
  const hips = body.getObjectByName('Hips');
  // Let the town supply vertical movement, including curbs and stair landings.
  const jump = THREE.AnimationClip.findByName(animations, 'Jump');
  const root = jump.tracks.find(track => track.name === 'Hips.position');
  for (let i = 1; i < root.values.length; i += 3) root.values[i] = Math.min(.96, root.values[i]);
  const mixer = new THREE.AnimationMixer(body);
  const actions = names.map((name, i) => {
    const action = mixer.clipAction(i === 2 ? sprintClip() : THREE.AnimationClip.findByName(animations, name));
    if (i >= 6 || i === 3) {
      action.setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
    }
    return action;
  });
  const effects = powers(fx, body);
  fx.visible = false;
  const sounds = names.slice(6).map(name => new Audio('../gravis/src/' + name + '.wav'));
  let mode = 0, flying = false, sound = false, dash = 0, jumpTime = 0;
  let stridePhase = 0;
  const weights = actions.map((a, i) => i === 0 ? 1 : 0);
  let from = weights.slice(), fade = 1;
  actions[0].play();

  function switchTo(next, instant = false) {
    if (next === mode && !instant) return;
    if (mode >= 6) sounds[mode - 6].pause();
    const previous = mode;
    mode = next;
    from = weights.slice();
    fade = instant || (previous === 0 && mode >= 6) ? 1 : 0;
    actions[mode].reset().play();
    if (mode === 3) jumpTime = 0;
    if (mode >= 6) {
      const audio = sounds[mode - 6];
      audio.currentTime = 0;
      if (sound) audio.play().catch(() => {});
    }
  }

  function reset() {
    flying = false;
    stridePhase = 0;
    switchTo(0, true);
    body.position.set(0, 0, 0);
    dash = 0;
    effects(0, 0, 0, 0);
    fx.visible = false;
  }

  return {
    avatar, body, reset,
    get mode() { return mode; },
    get busy() { return mode >= 6; },
    get flying() { return flying; },
    get sound() { return sound; },
    get lift() { return mode === 9 ? Math.max(0, hips.position.y - .9) : flying ? .62 : 0; },
    get shake() {
      const impact = [1.59, .55, .525, 266 / 240][mode - 6];
      const t = actions[mode].time - impact;
      return t >= 0 ? Math.sin(t * 55) * Math.exp(-t * 13) * (mode === 9 ? .075 : .034) : 0;
    },
    fly() { if (!this.busy) flying = !flying; },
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
    advance(dt, speed, air, moveDash) {
      if (this.busy && actions[mode].paused) reset();
      if (!this.busy) {
        // Separate entry and exit speeds to avoid retriggering a clip at the threshold.
        const running = speed > (mode === 2 ? 2.05 : 2.44);
        const next = flying ? (speed > .12 ? 5 : 4) : air ? 3 : speed < .11 ? 0 : running ? 2 : 1;
        switchTo(next);
      }
      fade = Math.min(1, fade + dt / (mode >= 6 ? .115 : .17));
      const k = fade * fade * (3 - 2 * fade);
      actions.forEach((action, i) => {
        weights[i] = from[i] * (1 - k) + (i === mode ? k : 0);
        action.setEffectiveWeight(weights[i]);
        if (!weights[i] && i !== mode && action.isScheduled()) action.stop();
      });
      // Sample both gaits at the same foot phase, driven by distance on the map.
      if (mode === 1 || mode === 2) {
        const stride = 1.14 + (STRIDE - 1.14) * (weights[2] / (weights[1] + weights[2] || 1));
        stridePhase = (stridePhase + dt * Math.min(2.12, speed / stride)) % 1;
      }
      for (const i of [1, 2]) {
        actions[i].timeScale = 0;
        actions[i].time = stridePhase * actions[i].getClip().duration;
      }
      if (mode === 3) {
        // The town already integrates jump height. Sample just the airborne poses.
        jumpTime += dt;
        actions[3].time = Math.min(.77, .18 + .59 * jumpTime / .736) * actions[3].getClip().duration;
        actions[3].timeScale = 0;
      }
      mixer.update(dt);
      if (mode === 8) {
        // Transfer root motion to the collision controller only once.
        const next = THREE.MathUtils.clamp(hips.position.z + .01, dash, 2.9);
        if (next > dash) moveDash(next - dash);
        dash = next;
      }
      body.position.z = -dash;
    },
    renderEffects() {
      if (!this.busy) return;
      const action = actions[mode];
      fx.visible = true;
      avatar.updateMatrixWorld(true);
      effects(mode, action.time / action.getClip().duration, hips.position.z - dash, dash);
      const a = sounds[mode - 6];
      if (sound && !a.paused && Math.abs(a.currentTime - action.time) > .085) a.currentTime = action.time;
    }
  };
}
