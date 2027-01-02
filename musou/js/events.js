// 途中の事件。大将が出るまでの間に1回、3つのうち1つが起きる。祟りの柱（壊すまで敵がわく）、深い霧（灯ろうの爆発で晴れる）、賞金首（逃げる前に倒す）
import * as THREE from 'three';

// at: 倒した数が目標のこの割合になったら起きる
export const EVENTS = { at: .6,
  pillar: { name: '祟りの柱', text: '柱を3本とも 壊せ', count: 3, hp: 12, r: .55, tall: 3.1, every: .95 /* 柱1本が敵をよぶ間 */, blast: 5, power: 4 },
  fog: { name: '深い霧', text: '灯ろうを4つ 爆発させろ', count: 4, time: 50, open: 2.6 /* 爆発のあと、まわりが見える秒数 */ },
  bounty: { name: '賞金首', text: '逃げる前に 倒せ', time: 30, hp: 34 },
};
const KEYS = ['pillar', 'fog', 'bounty'];

/** 柱の模様。黒い石に、赤く光るひびと「祟」の字。光る所だけの絵 */
function curse() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 512, 512); g.lineCap = 'round';
  for (let i = 0; i < 15; i++) { let x = Math.random() * 512, y = Math.random() * 512, a = Math.random() * 6.3; g.strokeStyle = `rgba(255,${40 + Math.random() * 50 | 0},24,${.5 + Math.random() * .5})`; for (let j = 0; j < 9; j++) { g.lineWidth = 5.5 * (1 - j / 9) + .8; g.beginPath(); g.moveTo(x, y); a += (Math.random() - .5) * 1.5; x += Math.cos(a) * 26; y += Math.sin(a) * 40; g.lineTo(x, y); g.stroke(); } }
  g.font = "800 92px 'Hiragino Mincho ProN', 'Noto Serif JP', serif"; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = '#ff2a10'; g.shadowBlur = 16; g.fillStyle = '#ff5a34'; for (const x of [64, 192, 320, 448]) { g.save(); g.translate(x, 205); g.scale(.8, 1); g.fillText('祟', 0, 0); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
function stone(tall) {
  const g = new THREE.CylinderGeometry(.36, .52, tall, 8, 12).translate(0, tall / 2, 0), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const a = Math.round(Math.atan2(v.x, v.z) / .7854), y = v.y / tall, k = 1 + .09 * Math.sin(a * 5.1 + y * 11) + .06 * Math.sin(a * 2.3 - y * 23), top = y > .99 ? .22 * Math.sin(a * 2.7) : 0; p.setXYZ(i, v.x * k, v.y + top, v.z * k); } const flat = g.toNonIndexed(); flat.computeVertexNormals(); return flat;
}

/** burnable は horde.js の材質。act は { start(種類), broke(場所, 残り), lit(残り), prey(敵), done(種類, できたか), rest() 終わってひと呼吸おいた, hit(数, 倒した数) }、box は画面の知らせ */
export function createEvents(scene, horde, lanterns, fx, burnable, box, act) {
  const e = { on: '', veil: 0 /* 霧の濃さ 0〜1 */, t: 0, left: 0, done: false, last: '' }, V = new THREE.Vector3(), P = EVENTS.pillar; let open = 0, after = 0, bag = [] /* まだ起きていない事件。3回で3つとも出る */, prey = null, goal = null, shown = '';
  // 遠くからでも場所が分かる、光の柱
  const ray = new THREE.CylinderGeometry(.5, .62, 11, 20, 1, true).translate(0, 5.5, 0), beam = color => { const m = new THREE.Mesh(ray, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { tint: { value: new THREE.Color(color) }, k: { value: 0 } }, vertexShader: 'varying vec2 v; varying float s; void main() { v = uv; vec3 n = normalize(normalMatrix * normal); vec4 c = modelViewMatrix * vec4(position, 1.); s = abs(dot(n, normalize(-c.xyz))); gl_Position = projectionMatrix * c; }', fragmentShader: 'uniform vec3 tint; uniform float k; varying vec2 v; varying float s; void main() { gl_FragColor = vec4(tint * k * pow(1. - v.y, 1.3) * smoothstep(.10, .36, v.y) * s * s * 1.25, 1.); }' })); m.visible = false; m.renderOrder = 5; m.frustumCulled = false; scene.add(m); return m; };
  const gold = beam(0xffb52e), shape = stone(P.tall), glow = curse();
  // 柱は「大将と同じ、ふき飛ばない相手」として群れに入れる。どの主人公の攻撃も、そのまま当たる
  const posts = Array.from({ length: P.count }, (_, i) => {
    const mat = burnable(new THREE.MeshStandardMaterial({ color: 0x24201f, roughness: .8, emissive: 0xffffff, emissiveMap: glow, emissiveIntensity: 1.4 })), root = new THREE.Mesh(shape, mat), u = mat.userData.u; root.castShadow = true; root.frustumCulled = false; root.visible = false; scene.add(root);
    const o = { boss: true, post: true, kind: 'post', k: { r: P.r }, root, u, pos: root.position, yaw: 0, up: 0, vel: new THREE.Vector3(), state: 'off', t: 0, hp: 0, call: 0, beam: beam(0xff2a14), guarded: false, danger: () => 9 /* 見切り（flow.js）が、ボス扱いの相手すべてに聞く。柱は攻撃してこない */ };
    o.update = dt => { if (o.state === 'off') return; o.t += dt; u.flash.value *= Math.exp(-dt * 12); const up = Math.min(1, o.t / .7); root.position.y = o.state === 'dead' ? 0 : -P.tall * (1 - up) ** 2; root.rotation.z = Math.sin(o.t * 70) * .05 * u.flash.value; mat.emissiveIntensity = 1.1 + .5 * Math.sin(o.t * 3 + i) + 3 * (1 - o.hp / P.hp); if (o.state === 'dead') { u.gone.value = Math.min(1, o.t / .7); if (o.t > .75) { o.state = 'off'; root.visible = false; } } };
    o.strike = power => { if (o.state !== 'stalk') return false; o.hp -= power; u.flash.value = 1; if (o.hp > 0) return false; o.hp = 0; o.state = 'dead'; o.t = 0; e.left--; act.broke(o.pos.clone().setY(0), e.left); ripple(o.pos, P.blast, P.power); if (e.left <= 0) finish(true); return true; };
    return o;
  });
  // 霧の中の、光る目
  const MAX = 140, spots = new Float32Array(MAX * 3), eyes = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(spots, 3)), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { k: { value: 0 }, size: { value: 1 } }, vertexShader: 'uniform float size; varying float far; void main() { vec4 c = modelViewMatrix * vec4(position, 1.); c.z += .06; far = -c.z; gl_Position = projectionMatrix * c; gl_PointSize = size * .19 / max(1., far * .55); }', fragmentShader: 'uniform float k; varying float far; void main() { float d = length(gl_PointCoord - .5) * 2.; if (d > 1.) discard; gl_FragColor = vec4((vec3(1., .10, .03) * pow(1. - d, 2.) * 1.5 + vec3(1., .75, .4) * smoothstep(.34, .1, d)) * k * smoothstep(2.5, 4.5, far), 1.); }' })); eyes.frustumCulled = false; eyes.visible = false; eyes.renderOrder = 6; scene.add(eyes);

  /** 柱がくだけた勢いで、まわりの敵をふき飛ばす */
  function ripple(at, r, power) { let n = 0, kill = 0; for (const z of horde.all) { if (z.boss || z.state === 'off' || z.state === 'dead' || Math.hypot(z.pos.x - at.x, z.pos.z - at.z) > r) continue; n++; if (horde.strike(z, at, power, 11, true, 0, 5 + Math.random() * 2, 0, 'pierce')) kill++; } if (n) act.hit(n, kill); }
  function place(hero, limit) {  // 中央をかこむ3か所。灯ろうと主人公に重ねない
    const turn = Math.random() * 6.283; posts.forEach((o, i) => { for (let j = 0; j < 12; j++) { const a = turn + i * 2.094 + j * .22, r = Math.min(limit - 4, 9.5 + Math.sin(i * 7 + turn) * 1.5); V.set(Math.sin(a) * r, 0, Math.cos(a) * r); if (V.distanceTo(hero) > 2.5 && lanterns.list.every(l => Math.hypot(l.at.x - V.x, l.at.z - V.z) > 1.9)) break; } o.pos.copy(V).setY(-P.tall); o.root.rotation.y = a0(V); });
  }
  const a0 = v => Math.atan2(-v.x, -v.z);

  e.start = (kind, hero, limit, yaw = 0) => {
    e.stop(); e.on = e.last = kind; e.done = true; e.t = 0; open = 0; goal = null;
    if (kind === 'pillar') { e.left = P.count; place(hero.pos, limit); for (const o of posts) { o.state = 'stalk'; o.t = 0; o.hp = P.hp; o.held = null; o.call = .8 + Math.random() * .5; o.root.visible = o.beam.visible = true; o.u.gone.value = o.u.flash.value = o.u.ward.value = 0; if (!horde.all.includes(o)) horde.all.push(o); fx.crack(V.copy(o.pos).setY(0), 2.6); } }
    else if (kind === 'fog') e.left = EVENTS.fog.count;
    else { const big = horde.all.filter(z => z.kind === 'brute' && !z.held); prey = big.find(z => z.state === 'off') ?? big.sort((a, b) => b.pos.distanceToSquared(hero.pos) - a.pos.distanceToSquared(hero.pos))[0]; if (!prey) { e.on = ''; return; } horde.spawn(prey, hero.pos, limit, 5, 8); V.set(hero.pos.x - Math.sin(yaw) * 6, 0, hero.pos.z - Math.cos(yaw) * 6); if (V.length() < limit - 1) prey.pos.copy(V);  /* 画面の正面に出す */ prey.hp = EVENTS.bounty.hp; prey.gold = true; prey.u.gold.value = 1; gold.visible = true; act.prey(prey); }
    act.start(kind);
  };
  function finish(won) { const kind = e.on; e.on = ''; after = 1.8; act.done(kind, won); }
  /** 事件の間と、終わってひと呼吸おくまで。大将はこの間、出てこない */
  Object.defineProperty(e, 'busy', { get: () => !!e.on || after > 0 });
  /** 途中でやめて、片づける */
  e.stop = () => { e.on = ''; after = 0; if (prey) { prey.gold = false; prey.u.gold.value = 0; } prey = null; gold.visible = false; for (const o of posts) { o.state = 'off'; o.root.visible = o.beam.visible = false; if (horde.held.includes(o)) horde.held.splice(horde.held.indexOf(o), 1); o.held = null; const i = horde.all.indexOf(o); if (i >= 0) horde.all.splice(i, 1); } };
  /** 柱の描き方を、先に用意するとき（main.js） */
  e.show = on => { posts[0].root.visible = on; };
  e.reset = () => { e.stop(); e.done = false; e.veil = 0; gold.material.uniforms.k.value = 0; for (const o of posts) o.beam.material.uniforms.k.value = 0; };
  /** 灯ろうが爆発した */
  e.blast = () => { if (e.on !== 'fog') return; open = EVENTS.fog.open; e.left--; act.lit(e.left); if (e.left <= 0) finish(true); };

  /** ready: いま始めてよいか。yaw はカメラの向き */
  e.update = (dt, real, hero, ko, total, ready, limit, yaw, high) => {
    if (ready && !e.done && ko >= total * EVENTS.at) { if (!bag.length) { bag = [...KEYS].sort(() => Math.random() - .5); if (bag[0] === e.last) bag.push(bag.shift()); } e.start(bag.shift(), hero, limit, yaw); }
    e.t += dt; open -= dt; if (after > 0 && (after -= real) <= 0) act.rest(); let rate = 1;
    if (e.on === 'pillar') { for (const o of posts) { if (o.state !== 'stalk') continue; if (o.t > .7 && (o.call -= dt) <= 0) { o.call = P.every * (.8 + Math.random() * .4); const off = horde.all.filter(z => z.state === 'off' && !z.boss); if (off.length) { const z = off[Math.random() * off.length | 0]; horde.spawn(z, o.pos, limit, 1, 2.4); z.pos.y = 0; fx.spout(V.copy(z.pos).setY(0), .3, 5, .6); } } } rate = e.left / P.count; }
    else if (e.on === 'fog') { rate = 1 - e.t / EVENTS.fog.time; if (rate <= 0) finish(false); }
    else if (e.on === 'bounty') {
      rate = 1 - e.t / EVENTS.bounty.time; if (prey.state === 'dead' || prey.state === 'off') { act.prey(prey, true); prey = null; finish(true); }
      else if (rate <= 0 && !prey.held) { fx.ring(prey.pos, 4); fx.burst(prey.pos, 60, 2.6); horde.vanish(prey); prey = null; finish(false); }
    }
    // 霧の濃さ、光の柱、光る目
    const thick = e.on === 'fog' ? open > 0 ? .25 : 1 : 0; e.veil += (thick - e.veil) * (1 - Math.exp(-real * (thick < e.veil ? 3.2 : 1.1))); if (e.veil < .003 && !thick) e.veil = 0;
    for (const o of posts) { const u = o.beam.material.uniforms.k, k = o.state === 'stalk' ? .5 + .12 * Math.sin(o.t * 4) : 0; u.value += (k - u.value) * (1 - Math.exp(-real * 5)); o.beam.visible = u.value > .01; o.beam.position.set(o.pos.x, 0, o.pos.z); }
    { const u = gold.material.uniforms.k; u.value += ((prey ? .6 : 0) - u.value) * (1 - Math.exp(-real * 5)); gold.visible = u.value > .01; if (prey) { gold.position.set(prey.pos.x, 0, prey.pos.z); fx.spark(V.copy(prey.pos).setY(prey.pos.y + .4 + Math.random() * 1.6), Math.random() < real * 14 ? 1 : 0); } }
    eyes.visible = e.veil > .02; if (eyes.visible) { let n = 0; for (const z of horde.all) { if (z.boss || z.state === 'off' || z.state === 'dead' || n > MAX - 2) continue; z.head ??= z.root.getObjectByName('Helmet'); for (const s of [-1, 1]) { V.set(s * EYE[0], EYE[1], EYE[2]).applyMatrix4(z.head.matrixWorld); spots.set([V.x, V.y, V.z], n++ * 3); } } eyes.geometry.setDrawRange(0, n); eyes.geometry.attributes.position.needsUpdate = true; eyes.material.uniforms.k.value = e.veil; eyes.material.uniforms.size.value = high; }
    hud(rate, hero, yaw);
  };
  const [title, count, bar, arrow] = ['b', 'span', 'i', 'em'].map(q => box.querySelector(q));
  /** 名前・残り・いちばん近い目あての向き */
  function hud(rate, hero, yaw) {
    if (shown !== e.on) { shown = e.on; box.classList.toggle('on', !!e.on); box.dataset.kind = e.on; if (e.on) title.textContent = EVENTS[e.on].name; } if (!e.on) return; const text = e.on === 'pillar' ? `残り${e.left}本` : e.on === 'fog' ? `灯ろう あと${e.left}つ` : `あと${Math.max(0, Math.ceil(EVENTS.bounty.time - e.t))}秒`; if (count.textContent !== text) count.textContent = text; bar.style.transform = `scaleX(${Math.max(0, rate).toFixed(3)})`;
    let best = 1e9; goal = null; const see = at => { const d = at.distanceToSquared(hero.pos); if (d < best) { best = d; goal = at; } }; if (e.on === 'pillar') for (const o of posts) { if (o.state === 'stalk') see(o.pos); } else if (e.on === 'fog') for (const l of lanterns.list) { if (l.state === 'lit') see(l.at); } else see(prey.pos);
    if (goal) arrow.style.transform = `rotate(${(yaw - Math.atan2(hero.pos.x - goal.x, hero.pos.z - goal.z)).toFixed(2)}rad)`; arrow.style.opacity = goal ? 1 : 0;
  }
  return e;
}
const EYE = [.034, -.10, .135];  // 頭の骨から見た、目の場所（右・うしろ・上）
