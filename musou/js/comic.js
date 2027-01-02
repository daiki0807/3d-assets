// 見た目の勢い。大きく当てたときの書き文字、主人公の残像、敵の目の光
import { ghostly } from './lite.js';
import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

// 武器ごとの書き文字。hit 強い一撃、pop 見切りのあとにはじけるとき
export const WORDS = {
  blade: { hit: ['ズバッ', 'ザンッ'], pop: ['斬', 'ズバッ', 'ザンッ'], ink: ['#fff3d6', '#c8201a'] },
  glaive: { hit: ['ザシュッ', 'ブォン'], pop: ['閃', 'ザシュッ', 'ズガッ'], ink: ['#f4ecff', '#5a24c0'] },
  bow: { hit: ['ヒュドッ', 'ズドッ'], pop: ['射', 'ズドッ', 'ドシュッ'], ink: ['#eaffff', '#0b7f9c'] },
  fist: { hit: ['ドゴッ', 'バキッ'], pop: ['砕', 'ドゴォ', 'バキッ'], ink: ['#eef6ff', '#1748b8'] },
  gun: { hit: ['ズドン', 'ドガッ'], pop: ['撃', 'ズドン', 'ドガッ'], ink: ['#eefaff', '#0f62a8'] },
  twin: { hit: ['ズダダッ', 'ドガッ'], pop: ['撃', 'ズドン', 'ズダダッ'], ink: ['#fff1dc', '#b8480a'] },
};
const FACE = "900 120px 'Hiragino Sans', 'Yu Gothic', 'Noto Sans JP', sans-serif";

export function createComic(scene, max = 9) {
  const made = new Map(), pool = Array.from({ length: max }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fog: false })); s.visible = false; s.renderOrder = 12; scene.add(s); return { s, t: 9, life: 1, size: 1, x: 0, y: 0 }; }); let next = 0;
  /** ふちの太い文字を1枚の絵にする。同じ文字は使い回す */
  function paper(text, [fill, edge]) {
    const key = text + edge; if (made.has(key)) return made.get(key); const c = document.createElement('canvas'), g = c.getContext('2d'); g.font = FACE; const w = Math.ceil(g.measureText(text).width) + 90; c.width = w; c.height = 200; g.font = FACE; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.translate(w / 2, 104); g.transform(1, -.08, -.16, 1, 0, 0);
    g.lineWidth = 40; g.strokeStyle = '#0b0d16'; g.strokeText(text, 0, 0); g.lineWidth = 24; g.strokeStyle = edge; g.strokeText(text, 0, 0); g.fillStyle = fill; g.fillText(text, 0, 0);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; made.set(key, { t, ratio: w / 200 }); return made.get(key);
  }
  const a = { prime(set) { for (const w of new Set([...set.hit, ...set.pop])) { const { t } = paper(w, set.ink); for (const o of pool) o.s.material.map ??= t; /* 絵なしから絵ありに変わると、描き方の作り直しで一瞬止まる */ } },
    /** at の上に文字を出す */
    say(text, ink, at, size = 1, life = .5) { const o = pool[next = (next + 1) % max], p = paper(text, ink); o.s.material.map = p.t; o.s.material.rotation = (Math.random() - .5) * .5; o.ratio = p.ratio; o.size = size; o.life = life; o.t = 0; o.s.position.set(at.x + (Math.random() - .5) * .7, at.y + 1.9 + Math.random() * .5, at.z + (Math.random() - .5) * .7); for (let i = 0; i < 4; i++) for (const q of pool) if (q !== o && q.s.visible && Math.abs(q.s.position.y - o.s.position.y) < .75 && Math.hypot(q.s.position.x - o.s.position.x, q.s.position.z - o.s.position.z) < 2.6) o.s.position.y = q.s.position.y + .85;  // ほかの文字と重ねない
      o.s.visible = true; },
    clear() { for (const o of pool) { o.t = 9; o.s.visible = false; } },
    /** 出た瞬間に大きく、すぐ縮んで止まり、消える */
    update(dt, camera) { for (const o of pool) { if (!o.s.visible) continue; o.t += dt; const k = o.t / o.life; if (k >= 1) { o.s.visible = false; continue; } const far = o.s.position.distanceTo(camera.position), s = o.size * Math.min(1, far / 7.5) * Math.min(1, .45 + camera.aspect * .5) /* 手前の文字と、縦長の画面では小さく */ * (far < 1.5 ? 0 : 1) * (k < .16 ? .5 + 1.0 * k / .16 : 1 + .5 * Math.exp(-(k - .16) * 22)); o.s.scale.set(s * o.ratio, s, 1); o.s.material.opacity = Math.min(1, (1 - k) * 3.2); o.s.position.y += dt * .5; } } };
  return a;
}

/** 主人公の残像。姿勢を写しとった影を、少しの間だけ光らせる */
export function createEcho(scene, root, color, n = 4) {
  const src = []; root.traverse(o => src.push(o)); let next = 0, wait = 0; const last = new THREE.Vector3();
  const light = ghostly(root) /* 粗い形。元のままだと、残像だけで主人公4人分の重さになる */, list = Array.from({ length: n }, () => { const copy = clone(root), dst = [], m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false }); copy.traverse(o => { dst.push(o); if (o.isMesh) { o.material = m; o.castShadow = o.receiveShadow = false; o.frustumCulled = false; o.renderOrder = 3; } }); if (light) light.at.forEach((k, i) => { if (i) dst[k].visible = false; else dst[k].geometry = light.geometry; }); copy.visible = false; scene.add(copy); return { copy, dst, m, t: 9 }; });
  return {
    clear() { for (const e of list) { e.copy.visible = false; e.t = 9; } },
    /** on の間、動いた分だけ残像を置く */
    update(dt, on, life = .34) {
      wait -= dt; if (on && wait <= 0 && root.position.distanceToSquared(last) > .01) { wait = .055; last.copy(root.position); const e = list[next = (next + 1) % n]; for (let i = 0; i < src.length; i++) { const a = src[i], b = e.dst[i]; if (!b) break; b.position.copy(a.position); b.quaternion.copy(a.quaternion); b.scale.copy(a.scale); } e.t = 0; e.copy.visible = true; }
      for (const e of list) if (e.copy.visible) { e.t += dt; const k = 1 - e.t / life; if (k <= 0) e.copy.visible = false; else e.m.opacity = .42 * k * k; }
    },
  };
}
