// 強化の札。大将が出るまでに2回、3枚の札から1枚を選ぶ。札の中身、選ぶ画面、札の効き目（狐火・雷・爆発など）を受け持つ
import * as THREE from 'three';

export const EVERY = .45;  // 札が出る間かく。大将が出る数（100体・200体）にかける。.45 なら45体・90体（90体・180体）の2回
export const TOUGH = .08;  // 札1枚ごとに、骸大将の体力を増やす割合
// 札: mark 大きな文字、most 重ねられる枚数、text(枚数) 説明。効き目の数字は、下の create の中で使う
export const BOONS = {
  might: { mark: '力', name: '剛力の札', most: 3, text: n => `与える傷が ${n * 25}％ 増える` },
  swift: { mark: '速', name: '韋駄天の札', most: 2, text: n => `走る速さが ${n * 14}％ 上がる` },
  heal: { mark: '癒', name: '癒やしの札', most: 2, text: n => `敵を1体倒すごとに、体力が ${n} もどる` },
  guard: { mark: '守', name: '鉄壁の札', most: 2, text: n => `受ける傷が ${n * 25}％ 減る` },
  spirit: { mark: '気', name: '気合の札', most: 2, text: n => `必殺のゲージが ${n * 40}％ 早くたまる` },
  keen: { mark: '閃', name: '閃きの札', most: 3, text: n => `${n * 15}％ の確率で、傷が2.5倍になる` },
  chain: { mark: '爆', name: '連鎖の札', most: 3, text: n => `倒した敵が ${n * 18}％ の確率で爆発し、まわりを巻きこむ` },
  dodge: { mark: '跳', name: '火遁の札', most: 2, text: n => `回避すると、いた場所が爆発する（広さ ${(2.2 + n * .8).toFixed(1)}m）` },
  ring: { mark: '輪', name: '炎輪の札', most: 3, text: n => `${[0, 16, 12, 8][n]}回当てるごとに、まわりへ炎の輪が広がる` },
  fox: { mark: '狐', name: '狐火の札', most: 3, text: n => `${n * 2}つの狐火がまわりを回り、ふれた敵を焼く` },
  bolt: { mark: '雷', name: '雷神の札', most: 3, text: n => `${[0, 4, 2.8, 1.9][n]}秒ごとに、近くの敵へ雷が落ちる` },
  spare: { mark: '代', name: '身代わりの札', most: 1, text: () => '力つきたとき、一度だけ体力50でよみがえる' },
};
const RINGS = [0, 16, 12, 8], BOLTS = [0, 4, 2.8, 1.9], FOXES = 6;

/** box は札の画面、row は持っている札の列。act は { hit(当たった数, 倒した数), shake(強さ), boom(場所, 広さ), thunder(場所) } */
export function createBoons(scene, horde, fx, box, row, act) {
  const have = {}, api = { have, goal: 100, count: 0, owed: 0, open: false, onPick: null }, v = new THREE.Vector3(), a = new THREE.Vector3(), blasts = [], n = k => have[k] || 0; let passed = 0, hits = 0, boltT = 0, gauge = 0, spin = 0, wait = 0, dodging = false, keys = null, seen = 0;
  const alive = z => !z.away && z.state !== 'off' && z.state !== 'dead' && !(z.state === 'rise' && z.t < .5);
  // 狐火
  const fire = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 } }, vertexShader: 'varying vec2 p; varying float s; void main() { p = uv * 2. - 1.; s = instanceMatrix[3].x + instanceMatrix[3].z; vec4 c = modelViewMatrix * instanceMatrix * vec4(0., 0., 0., 1.); c.xy += position.xy * vec2(.75, 1.1) * length(instanceMatrix[0].xyz); gl_Position = projectionMatrix * c; }', fragmentShader: 'uniform float time; varying vec2 p; varying float s; float h(vec2 q) { return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5); } float n(vec2 q) { vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); } void main() { vec2 q = p; q.y += .35; q.x += (n(vec2(p.y * 2.2 - time * 6., s)) - .5) * .55 * (p.y + 1.); float d = length(q * vec2(1.25, q.y > 0. ? .72 : 1.5)), c = smoothstep(.85, .0, d); gl_FragColor = vec4(mix(vec3(.05, .25, 1.), vec3(.75, 1., 1.), smoothstep(.45, .95, c)) * c * 1.5, 1.); }' }), FOXES), M = new THREE.Matrix4(), q = new THREE.Quaternion(), S = new THREE.Vector3(), burnt = new WeakMap(); fire.frustumCulled = false; fire.renderOrder = 6; fire.count = 0; scene.add(fire);
  // 雷。折れ線の帯を3本まで
  const bolts = [0, 1, 2].map(() => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(14 * 6), 3)); const ix = []; for (let i = 0; i < 13; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setIndex(ix); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0xbfe4ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false, fog: false })); m.visible = false; m.frustumCulled = false; m.renderOrder = 8; scene.add(m); return { m, t: 9 }; });
  function strikeAt(at, r, power, push, lift, way = 'pierce') { let c = 0, kill = 0; for (const z of horde.all) { if (!alive(z) || Math.hypot(z.pos.x - at.x, z.pos.z - at.z) > r + z.k.r) continue; c++; if (horde.strike(z, at, z.boss ? power * .4 : power, push, true, 0, lift, 0, way)) kill++; fx.hit(z, a.subVectors(z.pos, at).setY(0).normalize(), true); } if (c) act.hit(c, kill); }
  function thunder(z, eye) { const b = bolts.find(x => x.t > .2) ?? bolts[0], p = b.m.geometry.attributes.position, side = a.set(eye.z - z.pos.z, 0, z.pos.x - eye.x).normalize(); let x = 0, w = 0; for (let i = 0; i < 14; i++) { const y = 13 * (1 - i / 13); if (i && i < 13) { x += (Math.random() - .5) * 1.1; w += (Math.random() - .5) * 1.1; } else if (i) x = w = 0; const k = .035 + .05 * (1 - i / 13); p.setXYZ(i * 2, z.pos.x + x - side.x * k, y, z.pos.z + w - side.z * k); p.setXYZ(i * 2 + 1, z.pos.x + x + side.x * k, y, z.pos.z + w + side.z * k); } p.needsUpdate = true; b.t = 0; b.m.visible = true; v.copy(z.pos).setY(0); act.thunder(v); strikeAt(v.clone(), 1.7, 3, 4, 4); }

  /** horde.strike の前に通す。与える傷を変える */
  horde.boost = power => { let k = 1 + .25 * n('might'); if (n('keen') && Math.random() < .15 * n('keen')) { k *= 2.5; api.flash = true; } return power * k; };
  /** 倒した直後に呼ばれる */
  horde.onKill = z => { if (z.boss) return; if (n('heal')) api.healed = (api.healed || 0) + n('heal'); if (n('chain') && blasts.length < 8 && Math.random() < .18 * n('chain')) blasts.push({ at: z.pos.clone().setY(0), t: .16 + Math.random() * .12 }); };

  api.clear = (ko = 0) => { for (const k in have) delete have[k]; api.count = 0; api.rewind(ko); };
  /** 今の札をおぼえておく・おぼえた札にもどす（ステージ2からのやり直し） */
  api.save = () => ({ ...have }); api.load = o => { api.clear(); Object.assign(have, o); if (have.spare === 0) have.spare = 1; api.count = Object.values(have).reduce((a, c) => a + c, 0); list(); };
  /** 決着がついた。狐火・雷・待っている爆発を消す */
  api.rest = () => { blasts.length = 0; fire.count = 0; for (const b of bolts) { b.t = 9; b.m.visible = false; } };
  /** 札は持ったまま、途中の数えだけを始めにもどす */
  api.rewind = (ko = 0, spent = false /* 使った身代わりを、そのままにする */) => { const every = Math.round(api.goal * EVERY); passed = Math.floor(ko / every) * every; hits = api.owed = api.healed = 0; boltT = 2; gauge = 100; wait = 0; dodging = false; api.rest(); close(); if (!spent && have.spare === 0) have.spare = 1; list(); };
  /** 受ける傷・走る速さの倍率 */
  api.soft = () => 1 - .25 * n('guard'); api.swift = () => 1 + .14 * n('swift');
  /** 力つきたとき、身代わりの札があれば使う */
  api.saved = () => { if (!n('spare')) return false; have.spare = 0; list(); return true; };

  function list() { row.replaceChildren(...Object.entries(have).filter(([, c]) => c).map(([k, c]) => { const e = document.createElement('span'); e.textContent = BOONS[k].mark; e.title = BOONS[k].name; if (c > 1) { const s = document.createElement('small'); s.textContent = c; e.append(s); } return e; })); }
  function close() { api.open = false; box.hidden = true; if (keys) { removeEventListener('keydown', keys, true); keys = null; } }
  /** 3枚を並べる。選ぶまで、ゲームは止まる */
  function offer() {
    const pool = Object.keys(BOONS).filter(k => n(k) < BOONS[k].most && !(k === 'spare' && have.spare === 0)), pick = []; while (pick.length < 3 && pool.length) pick.push(pool.splice(Math.random() * pool.length | 0, 1)[0]); api.owed--; if (!pick.length) return;
    api.open = true; seen = performance.now(); const choose = k => { if (!api.open || performance.now() - seen < 550) return; have[k] = n(k) + 1; api.count++; list(); close(); api.onPick?.(BOONS[k]); };  // 連打で、見る前に選んでしまわないように、少しのあいだ受けつけない
    box.querySelector('div').replaceChildren(...pick.map((k, i) => { const b = BOONS[k], c = n(k) + 1, e = document.createElement('button'); e.type = 'button'; e.style.setProperty('--i', i); const add = (tag, text, cls) => { const s = document.createElement(tag); s.textContent = text; if (cls) s.className = cls; e.append(s); }; add('i', b.mark); add('b', b.name); add('span', b.text(c)); add('small', c > 1 ? `${c}枚目` : '新しい札'); add('kbd', i + 1, 'mouse'); e.addEventListener('click', () => choose(k)); return e; }));
    keys = e => { const i = ['Digit1', 'Digit2', 'Digit3'].indexOf(e.code), j = ['Numpad1', 'Numpad2', 'Numpad3'].indexOf(e.code), all = [...box.querySelectorAll('button')], step = { ArrowRight: 1, KeyD: 1, ArrowLeft: -1, KeyA: -1 }[e.code]; if (e.code === 'Tab') return; e.stopPropagation(); if (Math.max(i, j) >= 0) { e.preventDefault(); all[Math.max(i, j)]?.click(); } else if (step && !e.repeat) { e.preventDefault(); const at = all.indexOf(document.activeElement); all[at < 0 ? step > 0 ? 0 : all.length - 1 : (at + step + all.length) % all.length].focus(); } else if (e.code === 'Space' || e.code === 'Enter') { if (e.repeat || performance.now() - seen < 550) e.preventDefault(); } };
    addEventListener('keydown', keys, true); box.hidden = false; act.show?.();
  }

  /** ko は倒した数、calm はいま札を出してよいか（必殺や、つかまれている間は待つ） */
  api.update = (dt, hero, ko, calm, eye) => {
    const every = Math.round(api.goal * EVERY); while (ko >= passed + every && passed + every <= api.goal) { passed += every; api.owed++; wait = .45; } if (api.owed > 0 && calm && (wait -= dt) <= 0) { offer(); return; }
    if (api.healed) { hero.hp = Math.min(hero.max, hero.hp + api.healed); api.healed = 0; }
    if (n('spirit') && hero.gauge > gauge) hero.gauge = Math.min(100, hero.gauge + (hero.gauge - gauge) * .4 * n('spirit')); gauge = hero.gauge;
    if (n('dodge') && hero.dodge > 0 && !dodging) blasts.push({ at: hero.pos.clone().setY(0), t: .12, r: 2.2 + .8 * n('dodge'), power: 2 }); dodging = hero.dodge > 0;
    for (let i = blasts.length - 1; i >= 0; i--) { const b = blasts[i]; if ((b.t -= dt) > 0) continue; blasts.splice(i, 1); act.boom(b.at, b.r ?? 2.3); strikeAt(b.at, b.r ?? 2.3, b.power ?? 2, 6, 5); }
    if (n('ring') && hits >= RINGS[n('ring')]) { hits = 0; v.copy(hero.pos).setY(0); act.boom(v, 3.8, true); strikeAt(v.clone(), 3.8, 2, 7, 2.5); }
    if (n('bolt') && (boltT -= dt) <= 0) { const near = horde.all.filter(z => alive(z) && z.pos.distanceTo(hero.pos) < 9); boltT = near.length ? BOLTS[n('bolt')] : .3; if (near.length) thunder(near[Math.random() * near.length | 0], eye); }
    for (const b of bolts) if (b.m.visible) { b.t += dt; b.m.material.opacity = Math.max(0, 1 - b.t / .2) * (Math.random() * .5 + .5); if (b.t > .2) b.m.visible = false; }
    const c = n('fox') * 2; spin += dt * 2.6; fire.material.uniforms.time.value += dt; let got = 0, kill = 0;
    for (let i = 0; i < c; i++) { const w = spin + i / c * 6.283; v.set(hero.pos.x + Math.sin(w) * 2.1, .95 + .15 * Math.sin(spin * 2 + i), hero.pos.z + Math.cos(w) * 2.1); fire.setMatrixAt(i, M.compose(v, q, S.setScalar(.62))); for (const z of horde.all) { if (!alive(z) || (burnt.get(z) ?? -9) > spin - 1.7 || Math.hypot(z.pos.x - v.x, z.pos.z - v.z) > z.k.r + .34) continue; burnt.set(z, spin); got++; if (horde.strike(z, hero.pos, z.boss ? .5 : 1, 3.5, false, 0, 0, 0, 'pierce')) kill++; fx.hit(z, a.subVectors(z.pos, hero.pos).setY(0).normalize(), false); } }
    fire.count = c; fire.instanceMatrix.needsUpdate = true; if (got) act.hit(got, kill, true);
  };
  /** 自分の技が当たった数を数える（炎の輪のため） */
  api.landed = k => { hits += k; };
  api.clear(); return api;
}
