// KAGERO 無双・HAYATE 無双・AETHER 無双・GRAVIS 無双・KESTREL 無双・AXION 無双（試作）。斬る手ごたえと、大勢を出したときの重さを確かめるためのもの
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createHero } from './hero.js';
import { HEROES } from './heroes.js';
import { createBow, createGlow } from './bow.js';
import { createGravity } from './gravity.js';
import { createGun, GUNS } from './gun.js';
import { createTwin } from './twin.js';
import { createHorde, burnable, KINDS, SMASH } from './horde.js';
import { createBoss, BLADE } from './boss.js';
import { STRUGGLE } from './fury.js';
import { createShrine, FIELD } from './shrine.js';
import { createLanterns } from './lanterns.js';
import { createBoons, TOUGH } from './boons.js';
import { createEvents, EVENTS } from './events.js';
import { createFlow } from './flow.js';
import { createWeaver } from './weaver.js';
import { createBrood } from './brood.js';
import { createCavern } from './cavern.js';
import { createComic, createEcho, WORDS } from './comic.js';
import { createEffects } from './effects.js';
import { createSound } from './sound.js';
import { createInput } from './input.js';
import { createLamps, shade, slim } from './lite.js';
import { createPause } from './pause.js';

const BASE = new URL(document.documentElement.dataset.assets, document.baseURI).href, LIMIT = FIELD.limit, $ = q => document.querySelector(q), calm = matchMedia('(prefers-reduced-motion: reduce)'), PHONE = matchMedia('(pointer: coarse)').matches;
const canvas = $('#view'), renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); renderer.toneMapping = THREE.NeutralToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(), haze = new THREE.Color(0x26304a); scene.background = haze; scene.fog = new THREE.Fog(haze, 14, 46); scene.environmentIntensity = .42; const surround = () => { scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; }; surround();
const camera = new THREE.PerspectiveCamera(50, 1, .1, 120), moon = new THREE.DirectionalLight(0xc9d8ff, 2.5); moon.position.set(-7, 12, -5); moon.castShadow = true; moon.shadow.mapSize.setScalar(PHONE ? 1024 : 1536); moon.shadow.normalBias = .03; Object.assign(moon.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 34 }); scene.add(moon, moon.target);
const warm = new THREE.DirectionalLight(0xffb98a, .9); warm.position.set(5, 4, 8); const sky = new THREE.HemisphereLight(0x8fa6dd, 0x2b2a22, .9), ABYSS = new THREE.Color(0x0b0d18); scene.add(warm, sky);

// 画面のきめ細かさ。遅い端末では、自動で少しずつ軽くする
const QUALITY = [{ px: PHONE ? 1.6 : 2, shadow: true }, { px: 1.4, shadow: true }, { px: 1, shadow: true }, { px: 1, shadow: false }]; let quality = 0;
function resize() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, QUALITY[quality].px)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 62 : 50; camera.updateProjectionMatrix(); } addEventListener('resize', resize); resize();
function lighter() { if (quality >= QUALITY.length - 1) return; quality++; if (!QUALITY[quality].shadow) { moon.shadow.intensity = 0; moon.shadow.autoUpdate = false; } /* castShadow を切ると、描き方を全部作り直して止まる */ resize(); }
/** はじめて映るものを1回だけ先に描いて、戦いの途中で止まらないようにする */
function rehearse(roots) { const was = roots.map(o => o.visible); for (const o of roots) o.visible = true; renderer.render(scene, camera); roots.forEach((o, i) => { o.visible = was[i]; }); }

const sizes = new Map(), loader = new GLTFLoader(); loader.register(p => { p.textureLoader = new THREE.TextureLoader(p.options.manager); return { name: 'plain-images' }; });
const load = path => loader.loadAsync(BASE + path, e => { sizes.set(path, [e.loaded, e.total || 0]); let a = 0; for (const [n] of sizes.values()) a += n; $('#load').textContent = `読み込み中… ${(a / 1e6).toFixed(1)} MB`; });

// 難しさ: hurt 受ける傷の倍率、most いちどに襲ってくる数、pace 大技と大技の間、boss 骸大将の体力・技の速さ・技の間
const LEVELS = {
  easy: { name: 'やさしい', hurt: .4, most: 3, pace: 1.6, boss: { life: .8, tempo: .84, pause: 1.6 } },
  normal: { name: 'ふつう', hurt: 1, most: 5, pace: 1, boss: { life: 1, tempo: 1, pause: 1 } },
};
const sound = createSound(), input = createInput(canvas, $('#stick'), $('#knob'), document.querySelectorAll('[data-act]')), game = { phase: 'load', ko: 0, combo: 0, best: 0, comboT: 0, time: 0, stop: 0, shake: 0, crowd: 30, goal: 100, level: LEVELS.normal, wide: 0, dark: 0, low: 0, flash: 0, zoom: 0, said: 0, rush: 0, rushT: 0, feat: 0, cheer: 0, now: 0, gather: 0, quake: null, paths: [], burst: false, spawnT: 0, boss: '', bossT: 0, watch: 0, slow: 0, drag: 0, yaw: 0, stage: 1, base: 0 /* この場に来るまでに倒した数 */, cards: null, drop: false };
let hero, horde, fx, flame, bow, scenery, lanterns, boons, boss /* いまのボス */, lord /* 骸大将 */, yard /* 神社 */, den /* 地の底の古寺 */, models, ghost, flow, events, comic, echo, createFlame; const dir = new THREE.Vector3(), look = new THREE.Vector3(), eye = new THREE.Vector3(), jolt = new THREE.Vector3(), spot = new THREE.Vector3(), angleTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));

/** 前にいる近い敵へ、斬る向きを合わせる */
/** 見切りの間は、まだ止めていない敵を先にねらう */
const fresh = (z, far) => flow.on && z.held && !z.boss ? far : 0;
function aim(yaw) { if (bow) return sight(yaw); let best = 9, to = yaw; for (const z of horde.all) { if (z.away || z.state === 'off' || z.state === 'dead') continue; const d = z.pos.distanceTo(hero.pos) - (z.boss ? .5 : 0), a = Math.atan2(z.pos.x - hero.pos.x, z.pos.z - hero.pos.z), off = Math.abs(angleTo(yaw, a)), s = d + off * 1.1 + fresh(z, 1.6); if (d < hero.kit.aim.near && off < hero.kit.aim.off && s < best) { best = s; to = a; } } return to; }
/** 弓: 向いている先の敵へ。遠くより近く、ななめより正面を選ぶ。正面にいなければ、そばまで来た敵へふり向く */
function sight(yaw) {
  const { near, off: wide } = hero.kit.aim; let best = 99, to = yaw; game.prey = null;
  for (const z of horde.all) { if (z.away || z.state === 'off' || z.state === 'dead' || z.state === 'rise' && z.t < .6 || bow.lying(z)) continue; const d = z.pos.distanceTo(hero.pos); if (d > near) continue; const a = Math.atan2(z.pos.x - hero.pos.x, z.pos.z - hero.pos.z), off = Math.abs(angleTo(yaw, a)), s = (off < wide ? d * .4 + off * 5 : d < 4.5 ? 20 + d : 99) + fresh(z, 4); if (s < best) { best = s; to = a; game.prey = z; } }
  return to;
}
/** 矢を放った瞬間 */
function loose() {
  if (hero.kit.gun) return bow.loose(hero.moves[hero.loosed].shot, hero.yaw, hero.pos, game.prey); const { shot } = hero.moves[hero.loosed]; dir.set(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)); bow.loose(shot, hero.yaw, hero.pos, game.prey);
  if (shot.rain) { sound.storm(); game.flash = .7; game.shake = .9; game.stop = .08; fx.ring(hero.pos, 5); } else { sound.shot(shot.count > 1); game.shake = Math.max(game.shake, shot.count > 1 ? .35 : .12); fx.spark(bow.nock().addScaledVector(dir, .7), shot.count > 1 ? 8 : 3); }
}
/** 矢が当たった。降る矢（必殺技）では、ゲージはたまらない */
function pierced(n, kill, strong, gain) { tally(n, kill); hero.gauge = Math.min(100, hero.gauge + gain); sound.hit(n, strong ? 'spin' : 'cut1', strong ? 'maul' : 'flesh'); if (hero.kit.gun) { game.shake = Math.min(.6, game.shake + (.03 + n * .01) * (hero.kit.twin ? .5 : 1)); if (strong && !hero.moves[hero.move]?.kata) game.stop = Math.max(game.stop, .02); return; } game.stop = Math.max(game.stop, strong ? .03 : .018); game.shake = Math.min(.8, game.shake + (strong ? .16 : .08) + n * .02); }
/** KESTREL の銃から画面へ。blast はてき弾と光線が当たったとき（光線ではゲージをためない） */
const gunAct = { hit: pierced, blast(n, kill, gain) { tally(n, kill); if (gain) hero.gauge = Math.min(100, hero.gauge + n * 1.5 + kill * 2); sound.hit(n, gain ? 'dash' : 'special', 'maul'); game.stop = Math.max(game.stop, gain ? .05 : .02); }, shake(k, add) { game.shake = add ? Math.min(.35, game.shake + k) : Math.max(game.shake, k); }, touch(at, r) { lanterns.hit(at, r); } };
/** 灯ろうと札の爆発。光の色は主人公によらない */
const yardAct = {
  fuse(at) { sound.blaze(); fx.burst(at, 10, 1.2); },
  boom(at, blue, n, kill) { const far = at.distanceTo(hero.pos), near = Math.max(.3, 1 - far / 16); fx.crack(at, 3.2); fx.ring(at, 5.4, true); fx.burst(at, 70, 4.2); if (blue) ghost.erupt(at, .8, 30, 1.2); sound.thud(true); game.shake = Math.max(game.shake, 1.5 * near); game.stop = Math.max(game.stop, .05 * near); game.flash = Math.max(game.flash, .5 * near); if (n) tally(n, kill, true); events.blast(); },
};
const boonAct = {
  hit(n, kill, soft) { tally(n, kill, true); hero.gauge = Math.min(100, hero.gauge + kill); sound.hit(n, soft ? 'cut1' : 'dash'); },
  boom(at, r, own) { fx.ring(at, r + .8, !own); if (own) flame.erupt(at, r * .6, 22, .7); else fx.burst(at, 34, r); if (own) sound.gust(); else { sound.thud(true); lanterns.hit(at, r * .7); } game.shake = Math.max(game.shake, .5); },
  thunder(at) { fx.crack(at, 1.5); fx.burst(at, 14, 1.4); sound.thunder(); game.shake = Math.max(game.shake, .35); game.flash = Math.max(game.flash, .25); lanterns.hit(at, 1.2); },
  show() { input.on = false; input.clear(); document.body.classList.add('picking'); sound.deal(); },
};
function chosen(card) { if (game.stage === 2 && !game.cards && boons.count === 2) game.cards = boons.save();  /* はじめに選んだ2枚は、やり直しても持っている */
  document.body.classList.remove('picking'); input.on = game.phase === 'play'; canvas.focus(); hero.safe = Math.max(hero.safe, .6); fx.ring(hero.pos, 4); flame.erupt(hero.pos.clone().setY(0), .8, 20, .9); sound.take(); banner(card.name, ''); }
/** 見切り（flow.js）の光・音・文字 */
const words = () => WORDS[hero.kit.twin ? 'twin' : hero.kit.gun ? 'gun' : hero.kit.fist ? 'fist' : bow ? 'bow' : hero.kit.weapon ? 'glaive' : 'blade'], oneOf = a => a[Math.random() * a.length | 0];
const flowAct = {
  enter(big) { sound.still(); fx.ring(hero.pos, big ? 8 : 6); game.stop = .09; game.flash = Math.max(game.flash, .5); game.zoom = -9; hero.cool = 0; hero.safe = Math.max(hero.safe, .5); hero.gauge = Math.min(100, hero.gauge + (big ? 15 : 8)); banner('見切り', '止まっているうちに 攻めろ'); },
  snap() { sound.snap(); game.zoom = -13; $('#banner').classList.remove('on'); },
  pop(z, i, all, dead) { const w = words(); tally(1, dead ? 1 : 0, true); hero.gauge = Math.min(100, hero.gauge + 1.5); fx.hit(z, dir.subVectors(z.pos, hero.pos).setY(0).normalize(), true); fx.burst(z.pos, 8, 2.4); if (i === 1 || i % 2 || z.boss) comic.say(w.pop[i === 1 ? 0 : 1 + i % (w.pop.length - 1)], w.ink, z.pos, z.boss ? 1.9 : i === 1 ? 1.35 : .95, .55); sound.pop(all > 1 ? (i - 1) / (all - 1) : .5); game.shake = Math.max(game.shake, .55 + .5 * i / all); if (z.boss) game.stop = Math.max(game.stop, .08); if (i === 1) { game.zoom = 7; game.flash = 1; game.stop = Math.max(game.stop, .05); flame.erupt(hero.pos.clone().setY(0), 1.2, 30, 1); fx.ring(hero.pos, 9); } },
  end(n, kill) { if (kill >= 3) feat(kill); eventAct.rest(); },
  glint(z, big, s) { fx.glint(z, big); sound.glint(big); game.now = s + .02 /* 回避のボタンが光る長さ。当たる寸前まで */; },
};
/** 途中の事件（events.js）の光・音・文字 */
const eventAct = {
  start(kind) { const v = EVENTS[kind]; sound.knell(); game.shake = Math.max(game.shake, 1); banner(v.name, v.text); },
  broke(at, left) { fx.crack(at, 4, true); fx.ring(at, 6.5, true); fx.burst(at, 90, 4); fx.spout(at, .6, 40, 1.4); sound.breach(); sound.thud(); game.stop = Math.max(game.stop, .1); game.shake = 1.4; game.flash = Math.max(game.flash, .6); if (left) banner(`あと${left}本`, ''); },
  lit(left) { if (left) banner(`あと${left}つ`, '霧が うすれた'); },
  prey(z, dead) { if (dead) { fx.ring(z.pos, 7); fx.burst(z.pos, 80, 3); } },
  hit(n, kill) { tally(n, kill, true); sound.hit(n, 'special'); },
  done(kind, won) { if (won) { hero.gauge = kind === 'bounty' ? 100 : Math.min(100, hero.gauge + 50); hero.hp = kind === 'bounty' ? hero.max : Math.min(hero.max, hero.hp + 30); fx.ring(hero.pos, 8); flame.erupt(hero.pos.clone().setY(0), 1, 30, 1); sound.take(); game.slow = Math.max(game.slow, .5); game.flash = Math.max(game.flash, .7); } banner(...{ pillar: ['祟り 祓い', '体力と必殺が 回復'], fog: won ? ['霧 晴れる', '体力と必殺が 回復'] : ['霧が 引いていく', ''], bounty: won ? ['賞金首 討ち取り', '体力と必殺が 満タン'] : ['逃げられた', ''] }[kind]); },
  rest() { if (game.phase === 'play' && game.ko - game.base >= game.goal && !game.boss && !events.busy && !flow.state) summon(); },
};
/** まとめて倒したときの、大きな見出し */
function feat(n) { const e = $('#feat'); e.querySelector('b').textContent = n >= 12 ? '天下無双' : n >= 8 ? '一網打尽' : '一掃'; e.querySelector('span').textContent = `${n}体`; e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); game.feat = 3; }
/** ふき飛んだ敵が、ほかの敵をはね飛ばした */
function bump(a, b, dead) { tally(1, dead ? 1 : 0, true); fx.hit(b, dir.subVectors(b.pos, a.pos).setY(0).normalize(), true); sound.bump(); game.shake = Math.min(.7, game.shake + .12); }
function showGun() { const g = GUNS[hero.gun]; $('#gun b').textContent = g.name; $('[data-act=swap]').setAttribute('aria-label', `銃を切りかえる（今は${g.name}）`); }
function swing(name) {
  const m = hero.moves[name]; let n = 0, kill = 0, stopped = 0; dir.set(Math.sin(hero.yaw), 0, Math.cos(hero.yaw));
  for (const z of horde.all) {
    if (z.away || z.state === 'off' || z.state === 'dead' || hero.struck.has(z) || z.state === 'rise' && z.t < .5) continue; if (m.aloft && z.pos.y < .5 && !flow.on) continue; const x = z.pos.x - hero.pos.x, w = z.pos.z - hero.pos.z, d = Math.hypot(x, w); if (d > m.reach + z.k.r || m.arc < 3 && d > .6 && Math.abs(angleTo(hero.yaw, Math.atan2(x, w))) > m.arc) continue;
    if (m.sweep) { const past = angleTo(Math.atan2(x, w), hero.blade), turned = Math.max(hero.swept, 0); if (past < -.06 || past > turned + .1) continue; }  // 刀が今のコマで通ったところだけ
    hero.struck.add(z); const away = new THREE.Vector3(x, 0, w).normalize(); if (horde.strike(z, hero.pos, m.power, m.push, m.blow, m.sweep ? .55 : 0, (m.lift || 0) * (.94 + Math.random() * .12), name === 'rise' ? .6 : 0, name === 'rise' ? 'break' : '')) kill++; if (z.guarded) { stopped++; if (m.through) game.paths.at(-1)?.hit.add(z); continue; } n++; if (name === 'rise') z.vel.set(hero.pos.x + dir.x * 1.5 - z.pos.x + (Math.random() - .5) * 1.6, 0, hero.pos.z + dir.z * 1.5 - z.pos.z + (Math.random() - .5) * 1.6).multiplyScalar(1.7); fx.hit(z, away, m.blow); if (m.through) game.paths.at(-1)?.hit.add(z);
  }
  if (stopped) { if (!m.through && !m.sweep) hero.pos.addScaledVector(dir, -.3); game.stop = Math.max(game.stop, .05); game.shake = Math.min(1, game.shake + .3); }  // はじかれて、少し押しもどされる
  if (!n) return; tally(n, kill); hero.gauge = Math.min(100, hero.gauge + n * 2.5 + kill * 2); sound.hit(n, hero.move, (hero.kit.fist || hero.kit.gun) && 'fist'); if (m.blow && hero.move !== 'rise' && !(game.said > 0)) { const w = words(), z = [...hero.struck].at(-1); game.said = .35; comic.say(oneOf(w.hit), w.ink, z.pos, .8 + Math.min(.6, n * .1)); game.zoom = Math.max(game.zoom, 3); }
  if (m.kata) { if (m.blow && hero.eased !== hero.swingId) { hero.eased = hero.swingId; game.ease = .24; } game.shake = Math.min(.5, game.shake + (m.blow ? .2 : .08)); return; }  // 体術は止めず、蹴りが入った瞬間だけ、なめらかに時間をゆるめる
  const more = m.sweep && hero.struck.size > n; game.stop = Math.max(game.stop, m.through || more ? .022 : Math.min(.11, .045 + n * .008 + (m.blow ? .02 : 0))); game.shake = Math.min(1, game.shake + .25 + n * .05);
}
/** own: 札や灯ろうの爆発。炎の輪の札では数えない */
function tally(n, kill, own) { if (game.phase !== 'play') return; const was = game.rushT > 0 ? game.rush : 0; if (!own) boons.landed(n * (hero.kit.gun ? .5 : 1)); game.combo += n; game.comboT = 2.6; game.best = Math.max(game.best, game.combo); game.ko += kill; if (kill && !flow.state) { game.rush = game.rushT > 0 ? game.rush + kill : kill; game.rushT = .55; if (game.rush >= 6 && !(game.feat > 0)) game.cheer = .3; } if (kill || !own) sound.joy(kill, kill >= 4 || kill && was < 6 && game.rush >= 6, hero.kit.gun ? .6 : .12); if (game.ko - game.base >= game.goal && game.phase === 'play' && !game.boss && !events.busy && !flow.state) summon(); }
/** 決まった数を倒した。残りを燃やし、ひと呼吸おいて骸大将を出す */
function summon() { flow.stop(); game.boss = 'wait'; game.bossT = 0; boss.life = game.level.boss.life * (1 + TOUGH * boons.count); horde.clear(hero.pos); fx.ring(hero.pos, 9); game.stop = .12; game.shake = 1; sound.knell(); hero.hp = Math.min(hero.max, hero.hp + 60); banner('残るは大将のみ', ''); }
const banner = (big, small, name) => { const e = $('#banner'); e.classList.toggle('name', !!name); e.querySelector('b').textContent = big; e.querySelector('span').textContent = small; e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); };
/** 骸大将の登場から決着までの進行 */
function duel(dt) {
  if (!game.boss) return; if (game.boss === 'won' && game.stage === 1 && game.phase === 'play' && game.bossT > 3.8) { sink(); return; } if (game.boss === 'sink') { game.shake = Math.max(game.shake, .9); if (game.bossT > 1.1) { arrive(); return; } } game.bossT += dt; if (game.boss !== 'fight') hero.safe = Math.max(hero.safe, .2);
  if (game.boss === 'wait' && game.bossT > 1.5) { game.boss = 'enter'; game.bossT = 0; const at = new THREE.Vector3(-Math.sin(input.yaw), 0, -Math.cos(input.yaw)).multiplyScalar(6.5).add(hero.pos); if (Math.hypot(at.x, at.z) > LIMIT - 3) { at.copy(hero.pos).setLength(Math.max(0, hero.pos.length() - 6.5)); if (at.distanceTo(hero.pos) < 4) at.set(hero.pos.x - 6.5, 0, hero.pos.z); } boss.rise(at, hero.pos); }
  else if (game.boss === 'enter' && boss.state === 'stalk') { game.boss = 'fight'; game.spawnT = 3; }
}
/** 骸大将に起きたこと。音・火花・ゆれをつける */
function bossCue(what, at, more) {
  const far = at.at ? 0 : at.distanceTo(hero.pos), near = Math.max(.25, 1 - far / 14);
  if (what === 'pierce') { fx.burst(at, 50, 2.2); fx.crack(at, 2.6); sound.pound(far); game.shake = Math.max(game.shake, .7); }
  else if (what === 'climb') { fx.burst(at, 90, 3.2); fx.crack(at, 4.6); fx.ring(at, 5, true); ghost.erupt(at, .9, 26, .9); sound.howl(far); game.shake = 1.2; title(); }
  else if (what === 'swing' || what === 'fall') sound.gale();
  else if (what === 'jump') { fx.burst(at, 26, 2); sound.leap(far); }
  else if (what === 'pound') { const wide = more === 'Vault' || more === 'Drop'; fx.crack(at, wide ? 4 : 2.8); fx.ring(at, wide ? 4.6 : 3.2, true); fx.burst(at, 50, wide ? 3.4 : 2.4); if (game.stage === 1) ghost.erupt(at, .5, boss.rage ? 26 : 14, boss.rage ? 1.1 : .7); sound.pound(far); if (more === 'Cleave') sound.ghost(far); game.shake = Math.max(game.shake, 1.6 * near); game.stop = Math.max(game.stop, .04); toss(at, wide ? 3.2 : 2.2); lanterns.hit(at, wide ? 3.2 : 2.2); }
  else if (what === 'wave') { for (let s = Math.ceil(more / .45) * .45; s < at.d; s += .45) ghost.erupt(dir.set(at.at.x + Math.sin(at.yaw) * s, 0, at.at.z + Math.cos(at.yaw) * s), .2, 4, .62); }
  else if (what === 'slam') { fx.crack(at, 2.1); fx.ring(at, 2.4, true); fx.burst(at, 26, 2); ghost.erupt(at, .3, 12, .8); sound.pound(far); game.shake = Math.max(game.shake, 1.1 * near); game.stop = Math.max(game.stop, .025); toss(at, 1.5); lanterns.hit(at, 1.5); }
  else if (what === 'catch') { hero.seize(); sound.breach(); game.shake = 1.1; game.stop = .1; }
  else if (what === 'squeeze') { game.stage === 1 ? sound.ghost(far) : sound.silk(); game.shake = Math.max(game.shake, .6); }
  else if (what === 'free') hero.fall = .01;
  else if (what === 'escape') { hero.safe = 1; fx.clang(boss, hero.pos, true); sound.guard(); game.shake = .8; }
  else if (what === 'break') { fx.ring(at, 4); fx.clang(boss, hero.pos, true); fx.burst(at, 30, 2); sound.breach(); game.stop = Math.max(game.stop, .14); game.shake = Math.min(1.5, game.shake + .9); banner('体勢 崩れ', hero.kit.press); }
  else if (what === 'howl') { fx.ring(at, 9, true); fx.burst(at, 60, 4); if (game.stage === 1) ghost.erupt(at, 1.3, 60, 1.3); else sound.screech(); sound.howl(far); game.shake = 1.6; game.flash = .7; title(true); const d = dir.subVectors(hero.pos, at).setY(0), l = d.length() || 1; if (l < 5.5 && hero.move !== 'special') game.shove.copy(d).multiplyScalar(9 * (1.3 - l / 5.5) / l); game.spawnT = 0; game.pack = game.crowd > 30 ? 8 : 5; }
  else if (what === 'dead') { flow.stop(); game.boss = 'won'; game.bossT = 0; game.slow = 1.3; game.stop = .2; game.shake = 1.8; game.flash = 1; horde.clear(at); fx.ring(at, 9); if (game.stage === 1) ghost.erupt(at, .8, 50, 1.4); else sound.screech(); sound.breach(); sound.felled(); if (game.stage === 2) setTimeout(() => game.boss === 'won' && game.phase === 'play' && finish(true), 3600); }
  else if (what === 'kneel') { fx.burst(at, 36, 2); sound.fall(); game.shake = Math.max(game.shake, .6); }
  else if (what === 'ash') { for (let i = 0; i < 3; i++) fx.ash(boss, more * 2); if (game.stage === 1 && Math.random() < more * 20) ghost.erupt(at, .3, 1, .5); }
  else weave(what, at, more, far, near);
}
/** ボスの名乗り。wild は変化したあと */
function title(wild) { const k = boss.spec; $('#boss span').textContent = wild ? k.wild : k.name; banner(wild ? `変化　${k.wild}` : k.name, wild ? k.wildKana : k.kana, true); }
/** 地の底のボス（weaver.js）だけに起きること */
function weave(what, at, more, far, near) {
  if (what === 'thread') sound.silk(); else if (what === 'appear') { sound.screech(.5); title(); } else if (what === 'land') { fx.ring(at, 4, true); fx.dust(at, boss.yaw, 1); sound.silk(); }
  else if (what === 'cast') { sound.silk(); fx.spark(at, 4); } else if (what === 'splat') { fx.ring(at, 1.9, true); sound.splat(); }
  else if (what === 'dash') { sound.gale(); if (boss.rage) sound.screech(.5); fx.ring(at, 3, true); } else if (what === 'trail') { if (Math.random() < more * 30) fx.dust(at, boss.yaw + Math.PI, .7); } else if (what === 'trample') { if (Math.random() < more * 26) { fx.dust(at, boss.yaw + Math.PI, 1); fx.burst(at, 5, 1.6); } game.shake = Math.max(game.shake, .5 * near); toss(at, 2); }
  else if (what === 'stab') { fx.crack(at, 1.7); fx.ring(at, 2, true); fx.burst(at, 18, 1.7); sound.stab(near); game.shake = Math.max(game.shake, .8 * near); toss(at, 1.3); lanterns.hit(at, 1.2); }
  else if (what === 'stir') { sound.breach(); sound.silk(); game.stop = Math.max(game.stop, .12); game.slow = Math.max(game.slow, .5); game.shake = 1; fx.ring(at, 5); } else if (what === 'crackle') { sound.screech(.6); fx.burst(at, 40, 2); game.shake = 1; }
  else if (what === 'call') { sound.screech(.9); sound.skitter(); game.shake = Math.max(game.shake, .8); game.pack = more + (game.crowd > 30 ? 3 : 0); game.spawnT = 0; } else if (what === 'step') { if (far < 9 && Math.random() < .5) sound.skitter(.4 * near); }
}
/** 骸大将を倒したあと。地面が割れて、地の底へ落ちる */
function sink() { game.boss = 'sink'; game.bossT = 0; flow.stop(); sound.sink(); fx.crack(hero.pos, 6); fx.ring(hero.pos, 9, true); fx.burst(hero.pos, 90, 4); game.shake = 1.6; document.body.classList.add('dark'); banner('地面が 割れる', ''); }
/** 地の底の古寺と、そこにだけ出るものを作る（はじめて行くときに1回だけ） */
function dig() {
  const cavern = createCavern(scene, { haze, moon, sky }), weaver = createWeaver(scene, burnable); models.spider = createBrood(); Object.assign(weaver, { on: bossCue, onBite: bite, onGrab: lord.onGrab }); den = { cavern, weaver };
}
/** 場所を切りかえる。1 神社、2 地の底の古寺 */
function place(n) {
  const fresh = n === 2 && !den; if (fresh) dig(); lord.hide(); den?.weaver.hide(); game.stage = n; boss = n === 2 ? den.weaver : lord; scenery = n === 2 ? den.cavern : yard.scenery; scenery.calm(); for (const o of yard.parts) o.visible = n === 1; if (den) den.cavern.group.visible = n === 2; scene.onBeforeRender = n === 1 ? yard.sight : () => {}; lanterns.arrange(n === 2); document.body.classList.toggle('deep', n === 2);
  if (fresh) { horde.fill(game.crowd, true); const seen = horde.all.filter(z => z.kind === 'spider').slice(0, 1); for (const z of seen) z.root.visible = true; boss.oni.both(true); renderer.compile(scene, camera); rehearse([boss.root]); boss.oni.both(false); for (const z of seen) z.root.visible = false; }
}
const goal = () => (game.crowd > 30 ? 2 : 1) * (game.stage === 2 ? 60 : 100);
/** 地の底に着く。札・体力・必殺は持ちこす */
function arrive() {
  const { hp, gauge } = hero; place(2); reached(); flow.reset(); events.reset(); comic.clear(); echo.clear(); fx.clear(); bow?.clear(); lanterns.reset(); hero.reset(); hero.hp = Math.min(hero.max, hp + 40); hero.gauge = gauge; hero.pos.y = 10; hero.safe = 3; lastSwing = hero.swingId;
  Object.assign(game, { quake: null, paths: [], burst: false, boss: '', bossT: 0, base: game.ko, goal: goal(), spawnT: 1.5, pack: 0, rush: 0, rushT: 0, now: 0, slow: 0, stop: 0, dashId: -1, drop: true }); game.shove.set(0, 0, 0); boons.goal = game.goal; boons.rewind(0, true); game.cards = boons.save(); Object.assign(boss, game.level.boss); horde.fill(game.crowd, true); horde.all.push(boss); crowdIn(); input.yaw = 0; input.pitch = .28; document.body.classList.remove('dark'); banner('地の底の古寺', '奥に なにかが ひそんでいる');
}
const crowdIn = () => horde.all.filter(z => !z.boss).sort(() => Math.random() - .5).slice(0, Math.ceil(game.crowd * .6)).forEach(z => horde.spawn(z, hero.pos, LIMIT, 5, 12));
/** 地の底まで行ったことをおぼえて、始めの画面で選べるようにする */
function reached() { try { localStorage.setItem('musou-stage', '2'); } catch {} $('#stage').hidden = false; }
/** ボスの一撃に巻きこまれたゾンビは吹き飛ぶ */
function toss(at, r) { for (const z of horde.all) if (!z.boss && z.state !== 'off' && z.state !== 'dead' && z.state !== 'rise' && Math.hypot(z.pos.x - at.x, z.pos.z - at.z) < r) horde.strike(z, at, .5, 7, true, 0, 5, 0, 'pierce'); }
/** 必殺技の着地。火柱の輪が広がり、とどいた順に敵を打ち上げる */
function slam() { const at = new THREE.Vector3(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)).multiplyScalar(1.1).add(hero.pos).setY(0); game.quake = { at, r: 0, owed: 0, k: 1, m: hero.moves.special, hit: new Set() }; fx.crack(at, 5.2, true); fx.ring(at, 8.5); flame.erupt(at, .3, 34, 1.25); sound.slam(); game.stop = .15; game.shake = 1.7; game.flash = 1; }
/** 空中斬りの着地。必殺技の輪を小さくしたもの。浮いている敵は地面へたたき落とす */
function thud() { const at = new THREE.Vector3(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)).multiplyScalar(1).add(hero.pos).setY(0); game.quake = { at, r: 0, owed: 0, k: .45, m: { reach: 3.4, power: 2, push: 6 }, hit: new Set() }; horde.smash(at, 4); fx.crack(at, 2.3, true); fx.ring(at, 3.8); flame.erupt(at, .2, 12, .8); game.stop = .09; game.shake = 1;
  sound.thud(); }
function quake(dt) {
  const q = game.quake, m = q?.m; if (!q) return; q.r += dt * 17; q.owed += dt * (150 + q.r * 26) * q.k; const n = Math.floor(q.owed); q.owed -= n; flame.erupt(q.at, q.r, n, (1.1 - q.r / m.reach * .55) * (.4 + .6 * q.k)); let hits = 0, kill = 0;
  for (const z of horde.all) { if (z.away || z.state === 'off' || z.state === 'dead' || q.hit.has(z)) continue; const d = Math.hypot(z.pos.x - q.at.x, z.pos.z - q.at.z); if (d > q.r) continue; q.hit.add(z); hits++; const near = 1 - d / m.reach; if (horde.strike(z, q.at, m.power, m.push * (.55 + near * .6), true, 0, q.k < 1 ? z.pos.y > .5 ? -11 : 1.5 + near * 1.5 : 4.2 + near * 4.5 + Math.random() * 1.5, 0, 'pierce')) kill++; fx.hit(z, dir.subVectors(z.pos, q.at).setY(0).normalize(), true); }
  if (hits) { tally(hits, kill); sound.hit(hits, 'special', hero.kit.fist && 'fist'); } if (q.r >= m.reach) game.quake = null;
}
const PASS = () => hero.moves.dash.hit[1] + .04;  // 突進で駆けぬけ終わる時刻
/** 突進斬りが駆けぬけた道。ひと呼吸おいて、手前から順に火を噴いて敵を打ち上げる */
function blaze(dt) {
  if (hero.move === 'dash' && game.dashId !== hero.swingId) { game.dashId = hero.swingId; game.paths.push({ from: hero.pos.clone(), dir: new THREE.Vector3(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)), len: 0, lit: 0, wait: .16, open: true, id: hero.swingId, hit: new Set() }); }
  for (const q of game.paths) burnPath(q, dt); game.paths = game.paths.filter(q => q.lit < q.len);
}
function burnPath(q, dt) {
  if (q.open) { q.len = Math.max(.1, hero.pos.distanceTo(q.from)); fx.streak(q.from, q.dir, q.len); if (hero.move === 'dash' && hero.swingId === q.id && hero.clock < PASS()) return; q.open = false; }
  if ((q.wait -= dt) > 0) return; const was = q.lit; if (!was) bow || hero.kit.fist ? sound.gust() : sound.blaze(); q.lit = Math.min(q.len, was + dt * 26); for (let s = Math.ceil(was / .32) * .32; s < q.lit; s += .32) flame.erupt(dir.copy(q.from).addScaledVector(q.dir, s), .1, 3, .72); let hits = 0, kill = 0;
  for (const z of horde.all) { if (z.away || z.state === 'off' || z.state === 'dead') continue; const x = z.pos.x - q.from.x, w = z.pos.z - q.from.z, s = x * q.dir.x + w * q.dir.z, side = Math.abs(x * q.dir.z - w * q.dir.x); if (s > q.lit || s <= was && was > 0 || s < -.8 || side > (q.hit.has(z) ? 3.2 : .7) + z.k.r) continue; hits++; eye.copy(q.from).addScaledVector(q.dir, s - .5); if (horde.strike(z, eye, q.hit.has(z) ? 2 : 1, 5.5, true, 0, 4 + Math.random() * 1.6, 0, 'pierce')) kill++; fx.hit(z, dir.subVectors(z.pos, eye).setY(0).normalize(), true); }
  if (hits) { tally(hits, kill); hero.gauge = Math.min(100, hero.gauge + hits * 1.5 + kill * 2); game.shake = Math.min(1, game.shake + .3); game.stop = Math.max(game.stop, .03);
    sound.hit(hits, 'dash', hero.kit.fist && 'fist'); }
}
/** 飛びかかり: ためる・飛ぶ・落ちる */
function lunge(z, step) { if (step === 'ready' && game.phase === 'play') sound.leap(z.pos.distanceTo(hero.pos)); if (step !== 'ready') fx.dust(z.pos, z.yaw, step === 'land' ? 1 : .6); }
/** 大型: 構える・はじく・崩れる・大振りをためる・地面をたたく */
function brute(z, step) {
  const far = z.pos.distanceTo(hero.pos); if (game.phase !== 'play') return;
  if (step === 'block') { fx.clang(z, hero.pos); sound.guard(); }
  else if (step === 'break') { fx.ring(z.pos, 2.6); fx.clang(z, hero.pos, true); sound.breach(); game.stop = Math.max(game.stop, .1); game.shake = Math.min(1.2, game.shake + .6); }
  else if (step === 'smash') sound.roar(far);
  else if (step === 'pound') { fx.crack(z.aim, 2.6); fx.ring(z.aim, 3.2, true); for (const a of [0, 1.57, 3.14, 4.71]) fx.dust(z.aim, a + z.yaw, 1); sound.pound(far); game.shake = Math.max(game.shake, 1.3 * Math.max(.25, 1 - far / 12)); }
}
/** 傷を受ける。受けたら true。sure: つかまれていて、よけられない傷 */
function bite(z, sure) { if (game.phase !== 'play' || game.boss && game.boss !== 'fight' || boss.hold && !sure || flow.on && !sure) return false; if (sure) hero.safe = 0; if (hero.hurt(Math.max(1, Math.round(z.power * game.level.hurt * boons.soft())))) { game.combo = 0; game.shake = Math.min(1, game.shake + .5); sound.hurt(); $('#hurt').classList.remove('on'); void $('#hurt').offsetWidth; $('#hurt').classList.add('on'); if (hero.hp <= 0) { if (boons.saved()) { hero.hp = 50; hero.safe = 2; fx.ring(hero.pos, 7); horde.repel(hero.pos, 5, 17); game.flash = 1; sound.take(); banner('身代わりの札', '札がくだけて、よみがえった'); if (boss.hold) boss.hold.struggle = STRUGGLE; return false; } else finish(false); } return true; } return false; }

const clock = t => `${Math.floor(t / 60)}分${String(Math.floor(t % 60)).padStart(2, '0')}秒`;
function finish(win) { flow.stop(); events.stop(); game.phase = win ? 'win' : 'lose'; boons.rest(); boss.calm = true; input.on = false; input.clear(); sound.end(win); if (!win) bow?.clear(); const duelled = game.boss === 'fight'; setTimeout(() => { const gentler = game.level === LEVELS.easy ? '' : '難しさは「やさしい」も選べる。'; $('#title').textContent = win ? `${boss.spec.wild}、討ち取ったり` : '力つきた'; $('#lead').textContent = win ? `${game.level.name}で、${game.ko}体と${game.full ? '骸大将、' : ''}${boss.spec.wild}を${clock(game.time)}で撃破。最大${game.best}連続ヒット。${boons.count ? `選んだ札は${boons.count}枚。` : ''}` : duelled ? `${boss.rage ? boss.spec.wild : boss.spec.name}の体力は残り${Math.max(1, Math.round(boss.hp / boss.max * 100))}％。${boss.spec.hint ?? `大きく振りかぶったら回避、地面に刺さった刀が抜けるまでが${hero.kit.tip}。`}${gentler}` : `${game.ko}体を${clock(game.time)}で撃破。最大${game.best}連続ヒット。${gentler}`; const again = !win && (duelled || game.stage === 2); game.retry = { duel: duelled, stage: game.stage }; $('#again').hidden = !again; $('#again').textContent = duelled ? `${boss.spec.name}からやり直す` : '地の底からやり直す'; $('#go').textContent = again ? 'はじめから' : 'もう一度'; $('#home').hidden = $('#menu').hidden = false; document.body.classList.remove('playing'); $($('#again').hidden ? '#go' : '#again').focus(); }, win ? 1600 : 900); }
/** 始めの画面に戻る。戦いの途中でも、決着のあとでも使う */
function home() {
  game.phase = 'title'; input.on = false; input.clear(); sound.hush(); sound.stop(); place(1); flow.reset(); events.reset(); comic.clear(); lanterns.reset(); boons.clear(); boss.hide(); document.body.classList.remove('playing', 'picking', 'dark'); $('#banner').classList.remove('on');
  Object.assign(game, { ko: 0, combo: 0, comboT: 0, base: 0, boss: '', bossT: 0, cards: null, stop: 0, slow: 0, shake: 0, flash: 0, zoom: 0, said: 0, rush: 0, rushT: 0, feat: 0, cheer: 0, now: 0, burst: false }); game.shove.set(0, 0, 0);
  $('#again').hidden = $('#home').hidden = true; take(document.body.dataset.hero); horde.fill(30); horde.all.slice(0, 14).forEach(z => horde.spawn(z, hero.pos, LIMIT, 5, 10)); input.yaw = 0; input.pitch = .36; $('#menu').hidden = false; $('#menu').scrollTop = 0; $('#go').focus({ preventScroll: true });
}
// 止められるのは、遊んでいる間だけ。札を選ぶ間と、最後のボスを倒して終わりの画面を待つ間は開かない
const halt = createPause($('#pause'), $('#halt'), { can: () => game.phase === 'play' && !boons.open && !(game.boss === 'won' && game.stage === 2), hold() { input.on = false; input.clear(); }, resume() { input.on = true; canvas.focus(); }, home }); $('#home').addEventListener('click', home);
/** duelling なら、群れをとばしてボスから始める。keep なら、選んだ札を持ったまま始める。stage は場所（1 神社、2 地の底の古寺） */
function begin(duelling, keep, stage = 1) { place(stage); game.full = stage === 1; game.goal = boons.goal = goal(); if (keep && duelling) boons.rewind(game.goal); else if (keep && game.cards) boons.load(game.cards); else { boons.clear(duelling ? game.goal : 0); game.cards = null; if (stage === 2 && !duelling) boons.owed = 2; /* 地の底から始めるときは、先に札を2枚選べる */ } document.body.classList.remove('dark'); flow.reset(); events.reset(); comic.clear(); echo.clear(); lanterns.reset(); document.body.classList.remove('picking'); horde.most = game.level.most; horde.pace = game.level.pace; Object.assign(boss, game.level.boss); sound.start(); sound.hush(); bow?.clear(); fx.clear(); game.dashId = -1; Object.assign(game, { phase: 'play', ko: 0, combo: 0, best: 0, comboT: 0, time: 0, stop: 0, shake: 0, quake: null, paths: [], burst: false, spawnT: 0, boss: '', bossT: 0, base: 0, drop: false, watch: 0, slow: 0, pack: 0, zoom: 0, said: 0, rush: 0, rushT: 0, feat: 0, cheer: 0, now: 0 }); game.shove.set(0, 0, 0); boss.hide(); hero.reset(); horde.fill(game.crowd, stage === 2); horde.all.push(boss); if (duelling) { game.ko = game.goal; hero.gauge = 50; } else if (stage === 2) crowdIn(); else horde.all.slice(0, Math.ceil(game.crowd * .6)).forEach(z => horde.spawn(z, hero.pos, LIMIT, 4, 10)); input.yaw = 0; input.pitch = .28; input.clear(); input.on = true; $('#menu').hidden = true; document.body.classList.add('playing'); canvas.focus(); if (duelling) summon(); }

let last = {}; const put = (q, v) => { if (last[q] !== v) { last[q] = v; $(q).textContent = v; } }, bar = (q, v) => { v = Math.round(v); if (last[q] !== v) { last[q] = v; $(q).style.transform = `scaleX(${v / 100})`; } };
/** 連続ヒットの位 */
const RANKS = [[10, '凄'], [25, '烈'], [50, '極'], [100, '無双']];
function hud() { put('#ko', game.ko - game.base); put('#goal', game.goal); put('#combo b', game.combo); const rank = RANKS.findLast(r => game.combo >= r[0])?.[1] ?? ''; if (rank !== game.rank) { game.rank = rank; put('#combo em', rank); if (rank) { const e = $('#combo em'); e.classList.remove('up'); void e.offsetWidth; e.classList.add('up'); } } $('#combo').classList.toggle('on', game.combo > 1); bar('#hp i', hero.hp); bar('#gauge i', hero.gauge); document.body.classList.toggle('full', hero.gauge >= 100); const up = game.boss === 'fight' || game.boss === 'won' || game.boss === 'enter' && boss.t > 1.5; document.body.classList.toggle('duel', up); if (up) { bar('#bosshp i', boss.hp / boss.max * 100); bar('#poise i', boss.poise / boss.spec.poise * 100); $('#boss').classList.toggle('down', boss.state === 'down'); } document.body.classList.toggle('flow', flow.on); document.body.classList.toggle('now', game.now > 0); if (flow.state === 'slow') $('#flow i').style.transform = `scaleX(${flow.left.toFixed(3)})`; document.body.classList.toggle('held', !!boss.hold); if (boss.hold) put('#grip span', boss.hold.text ?? 'つかまれた！ 連打で ふりほどけ'); if (boss.hold) bar('#grip i', Math.min(1, boss.hold.struggle / STRUGGLE) * 100); }

let time = 0, lastSwing = 0;
/** つかまれている間は、にぎられた場所へ体を運ぶ。はなされたら落ちる */
function dangle(dt) { const o = boss.hold; if (o) { hero.pos.copy(o.at).y -= .9; hero.pos.y = Math.max(0, hero.pos.y); hero.yaw = boss.yaw + Math.PI; hero.root.rotation.set(Math.sin(time * 9) * .16, hero.yaw, Math.sin(time * 13) * .22, 'YXZ'); hero.fall = 0; } else if (hero.pos.y > 0) { hero.fall += 24 * dt; hero.pos.y = Math.max(0, hero.pos.y - hero.fall * dt); if (!hero.pos.y && game.drop) { game.drop = false; fx.crack(hero.pos, 3.4); fx.ring(hero.pos, 5, true); fx.burst(hero.pos, 60, 3); sound.thud(); game.shake = 1.5; game.stop = .08; } } }
/** dt 秒だけ進める */
function update(dt) {
  if (boons.open) return;  // 札を選ぶ間は止まる
  time += dt; game.stop -= dt; const real = dt; if ((game.slow -= real) > 0) dt *= .3; if (game.stop > 0) dt *= .06; if (game.ease > 0) { dt *= 1 - .6 * Math.sin(Math.PI * game.ease / .24); game.ease -= real; } const want = input.poll(real); if (game.phase === 'play') { game.time += dt; game.comboT -= dt * flow.world(); if (game.comboT <= 0) game.combo = 0; }
  if (game.stop > 0) { held.attack ||= want.attack; held.special ||= want.special; held.dodge ||= want.dodge; held.rise ||= want.rise; held.swap ||= want.swap; want.attack = want.special = want.dodge = want.rise = want.swap = false; } else for (const k in held) { want[k] ||= held[k]; held[k] = false; }
  const press = [want.tap, want.dodge, want.special, want.rise].filter(Boolean).length; if (boss.hold) { boss.hold.struggle += press; Object.assign(want, { x: 0, z: 0, attack: false, tap: false, special: false, dodge: false, rise: false, swap: false }); } else { const k = boons.swift() * (boss.mire ?? 1); want.x *= k; want.z *= k; if (game.drop) Object.assign(want, { x: 0, z: 0, attack: false, tap: false, special: false, dodge: false, rise: false, swap: false }); }
  spot.copy(hero.pos); if (game.shove.lengthSq() > .05) { hero.pos.addScaledVector(game.shove, dt); game.shove.multiplyScalar(Math.exp(-dt * 5)); }
  if (game.phase !== 'play') Object.assign(want, { x: 0, z: 0, attack: false, special: false, dodge: false, rise: false }); const rolled = Math.max(0, hero.dodge), live = hero.update(dt * flow.hero(), want, aim, LIMIT); dangle(dt); lanterns.update(dt, time, hero, bow?.list ?? [], boss, game.quake, scenery.omen); if (want.swap && bow?.swap && game.phase === 'play') { bow.swap(); showGun(); } if (hero.dodge > 0 && hero.dodge > rolled) { sound.dodge(); if (game.phase === 'play' && flow.dodge(spot) === 'spark') { fx.ring(hero.pos, 3); hero.gauge = Math.min(100, hero.gauge + 5); } }
  if (hero.swingId !== lastSwing) { lastSwing = hero.swingId; if (hero.move === 'special') { bow ? sound.draw() : sound.charge(); if (!hero.kit.fist) horde.repel(hero.pos, 3.6, 17); fx.ring(hero.pos, 4); game.shake = .5; } else { if (hero.move === 'rise' && !hero.kit.gun) game.burst = true; if (hero.kit.fist) sound.punch(); else if (!bow) sound.swing(hero.move); else if (hero.move === 'rise' && !hero.kit.gun || hero.move === 'dash') sound.gust(); } } if (live) swing(live); if (hero.loosed) loose(); else if (hero.landed && !bow) { if (hero.move === 'air') thud(); else slam(); } quake(dt); bow?.update(dt);
  if (game.burst && hero.clock >= hero.moves.rise.hit[0]) { game.burst = false; if (hero.move === 'rise') { const at = dir.set(Math.sin(hero.yaw), 0, Math.cos(hero.yaw)).multiplyScalar(.9).add(hero.pos).setY(0).clone(); flame.erupt(at, .15, 14, 1.25); fx.ring(at, 3); game.shake = Math.max(game.shake, .45); } }
  blaze(dt); fx.marks(game.phase === 'play' ? horde.all.filter(z => z.state === 'smash' && z.t < SMASH.hit) : [], SMASH);
  const big = hero.move === 'special' ? hero.clock : -1, tense = big >= 0 && big < hero.moves.special.impact;  // ためから着地まで
  if (tense && big > .1 && big < .95) { game.gather += dt * 90; const n = Math.floor(game.gather); game.gather -= n; fx.gather(flame.tip(), n); }
  horde.pass = hero.move === 'dash' && hero.clock < PASS();  // 駆けぬけている間は、大型も押さずにすり抜ける
  flow.update(dt, real, hero.pos, game.phase === 'play' && !boss.hold && hero.move !== 'special' && !hero.aloft()); horde.update(dt * flow.world() * (tense ? (big < .22 ? 1 : .22) : 1), hero.pos, LIMIT, bite, fx.ash); duel(dt); events.update(dt * flow.world(), real, hero, game.ko, game.goal, game.phase === 'play' && game.stage === 1 && !game.boss && !flow.state && hero.move !== 'special', LIMIT, input.yaw, renderer.domElement.height); scenery.veil = events.veil; { const [a, b] = scenery.fog ?? [14, 46]; scene.fog.near = a - 8.2 * events.veil; scene.fog.far = b - 35.2 * events.veil; } if (game.phase === 'play' && game.boss) reinforce(dt); else if (game.phase === 'play') { game.spawnT -= dt * flow.world(); if (game.spawnT <= 0) { const off = horde.all.filter(z => z.state === 'off' && !z.boss); if (off.length) horde.spawn(off[Math.random() * off.length | 0], hero.pos, LIMIT); game.spawnT = off.length > game.crowd * .5 ? .12 : .32; } }
  flame.burn = game.phase === 'play' || !!hero.move; flame.cut = !!hero.move; flame.ring = hero.move === 'spin'; flame.charge = tense ? .6 + 2.2 * Math.min(1, big / .8) : big >= 0 || ['dash', 'rise', 'air'].includes(hero.move) ? 1 : hero.gauge >= 100 ? .45 : 0; fx.update(dt, renderer.domElement.height); comic.update(real, camera); echo.update(real, flow.on || hero.dodge > 0 || hero.move === 'dash'); game.said -= real; game.rushT -= real; game.feat -= real; game.now -= real; if (game.cheer > 0 && (game.cheer -= real) <= 0 && game.phase === 'play') feat(game.rush); scenery.update(real, time, hero.pos, boss.rage && boss.state !== 'off' && boss.state !== 'dead' && !(boss.state === 'howl' && boss.t < .66), camera.position);
  if (game.phase === 'play') boons.update(dt, hero, game.ko - game.base, !game.drop && hero.move !== 'special' && !boss.hold && (!game.boss || game.boss === 'wait' || game.boss === 'fight' && boss.state !== 'howl' && boss.state !== 'act'), camera.position);
  const wild = boss === lord && boss.state !== 'off' && boss.state !== 'dead'; ghost.burn = wild && (boss.state === 'act' || boss.state === 'howl' || boss.rage || boss.state === 'rise' && boss.t > 1.4); ghost.charge = boss.rage ? .7 : 0;
  // ボス戦では、ボスが画面の外へ出ないように、ゆっくり回りこむ。指やマウスで見回した直後は動かさない
  if (Math.abs(input.yaw - game.yaw) > 1e-4) game.drag = 1.6; game.drag -= real; const show = game.boss === 'enter' || game.boss === 'won'; if (game.boss && boss.state !== 'off' && (game.drag <= 0 || show)) { const e = angleTo(input.yaw, Math.atan2(hero.pos.x - boss.pos.x, hero.pos.z - boss.pos.z) + (show ? .55 : 0)), give = show ? .1 : .42; if (Math.abs(e) > give) input.yaw += (e - Math.sign(e) * give) * (1 - Math.exp(-real * (show ? 2.4 : 2))); }
  game.watch += ((show && boss.state !== 'off' ? .55 : game.boss === 'fight' ? .2 : 0) - game.watch) * (1 - Math.exp(-real * 2.2));
  // 視点。動く向きへゆっくり回りこむ
  if (game.phase === 'play' && !game.boss && Math.abs(want.side) > .2 && !hero.move) input.yaw -= want.side * .55 * real; game.low += ((!calm.matches && (tense || show) ? 1 : 0) - game.low) * (1 - Math.exp(-real * 5)); const p = input.pitch + (Math.min(input.pitch, .13) - input.pitch) * game.low, far = (camera.aspect < 1 ? 8.2 : 6.8) + (game.crowd > 30 ? .8 : 0) + hero.kit.back + game.wide + (boss.wide ?? 0); const back = calm.matches ? 0 : !bow && hero.move === 'spin' && hero.clock < .7 || hero.move === 'dash' ? 1.1 : hero.move === 'rise' || hero.move === 'air' ? .7 : big < 0 ? 0 : big < .85 ? -2 : big < 1.42 ? .4 : 2.4; game.wide += (back - game.wide) * (1 - Math.exp(-real * (big > 1.42 ? 12 : 6))); game.yaw = input.yaw; look.lerp(dir.set(hero.pos.x + THREE.MathUtils.clamp(boss.pos.x - hero.pos.x, -7, 7) * game.watch, 1.15 + game.watch * (show ? 1.1 : .9) + (big > .9 && big < 1.42 ? .7 : (hero.aloft() || boss.hold) && !calm.matches ? 1 : 0), hero.pos.z + THREE.MathUtils.clamp(boss.pos.z - hero.pos.z, -7, 7) * game.watch), 1 - Math.exp(-real * 9)); eye.set(Math.sin(input.yaw) * Math.cos(p), Math.sin(p), Math.cos(input.yaw) * Math.cos(p)).multiplyScalar(far).add(look); { const r = Math.hypot(eye.x, eye.z); if (r > FIELD.camera) { eye.x *= FIELD.camera / r; eye.z *= FIELD.camera / r; } } game.shake *= Math.exp(-real * 7); const s = calm.matches ? 0 : game.shake * .13; jolt.set(Math.sin(time * 91) * s, Math.sin(time * 117 + 1) * s, 0);
  camera.position.copy(eye).add(jolt); camera.lookAt(look.x + jolt.x, look.y + .25 + jolt.y, look.z); camera.updateMatrixWorld(); flame.update(dt, camera); ghost.update(dt, camera); game.dark += ((tense ? 1 : flow.on ? .72 : 0) - game.dark) * (1 - Math.exp(-real * (tense ? 5 : 9))); lens(real); game.flash *= Math.exp(-real * 6); { const [a, b, c] = scenery.tone ?? [2.5, .42, .9], k = 1 - .6 * game.dark; moon.intensity = a * k; scene.environmentIntensity = b * k; sky.intensity = c * k; } haze.lerpColors(scenery.night, ABYSS, game.dark); scene.fog.color.copy(haze); warm.intensity = .9 + (calm.matches ? 2 : 7) * game.flash;
  moon.position.set(hero.pos.x - 7, 12, hero.pos.z - 5); moon.target.position.copy(hero.pos); hud();
}
/** 画角を一瞬だけ寄せる・引く */
function lens(real) { game.zoom *= Math.exp(-real * (flow.state === 'slow' ? 1.6 : 7)); const fov = (camera.aspect < 1 ? 62 : 50) + (calm.matches ? 0 : game.zoom); if (Math.abs(camera.fov - fov) > .02) { camera.fov = fov; camera.updateProjectionMatrix(); } }
/** ボス戦の手下。歩く型だけを、数をしぼって出す（必殺ゲージをためる相手になる） */
function reinforce(dt) { if (game.boss !== 'fight' || (game.spawnT -= dt * flow.world()) > 0) return; const small = horde.all.filter(z => !z.boss && (game.stage === 2 ? z.kind === 'spider' : !z.k.leap && !z.k.smash)), alive = small.filter(z => z.state !== 'off').length, off = small.filter(z => z.state === 'off'), most = game.crowd > 30 ? 9 : 5; if (off.length && (alive < most || game.pack > 0)) { horde.spawn(off[Math.random() * off.length | 0], hero.pos, LIMIT, 6, 11); game.pack--; } game.spawnT = game.pack > 0 ? .12 : 2.2; }
const held = { attack: false, special: false, dodge: false, rise: false, swap: false };

let prev = 0, frames = 0, since = 0, slow = 0, broken = 0, lost = false; const notice = text => { $('#trouble').textContent = text; $('#trouble').hidden = !text; };
// スマホのメモリが足りないと、ブラウザが画面を取り上げることがある。もどってきたら、そのまま続ける
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; input.clear(); notice('画面を立て直しています…'); }); canvas.addEventListener('webglcontextrestored', () => { surround(); /* まわりの光は絵のファイルがないので、作り直す */ lost = false; since = 0; frames = 0; notice(''); if (quality < 1) lighter(); });
/** 1コマ進める。どこかでエラーが出ても、画面ごと止めない（three.js は、ここからエラーが出ると二度と呼んでくれない） */
function advance(dt, still) { try { if (!still) update(dt); renderer.render(scene, camera); if (broken) { broken = 0; notice(''); } } catch (e) { if (!broken++) console.error(e); if (broken === 90) notice('うまく動かなくなりました。ページを開き直してください。'); } }
function frame(now) {
  const raw = (now - prev) / 1000; prev = now; if (game.phase === 'load' || lost) return; if (document.hidden || raw > .5) { since = now; frames = 0; return; } if (halt.on) { since = now; frames = 0; advance(0, true); return; } advance(Math.min(raw, .05)); frames++;
  if (now - since > 1000) { const fps = frames * 1000 / (now - since); put('#fps', `毎秒 ${Math.round(fps)} 枚 ・ 敵 ${horde.alive} 体${quality ? ` ・ 軽量化 ${quality}` : ''}`); since = now; frames = 0; slow = fps < 40 && game.phase === 'play' ? slow + 1 : 0; if (slow >= 3) { slow = 0; lighter(); } }
}

// 主人公。選ばれたときに読み込み、2回目からは使い回す
const cast = {}, fetchHero = async kit => { const [gltf, moves] = await Promise.all([load(kit.model), kit.motions && load(kit.motions)]); if (moves) gltf.animations = moves.animations; return gltf; }; let picked = 0;  // motions: 動きだけを別のファイルに分けた主人公
const lamps = createLamps(scene), enlist = (id, gltf) => lamps.gather(id, () => { const made = recruit(id, gltf); shade(made.hero.root); return made; });
function recruit(id, gltf) { const kit = HEROES[id], h = createHero(scene, gltf, kit), b = kit.gun ? (kit.twin ? createTwin : createGun)(scene, h, horde, fx, sound, gunAct) : kit.blade ? null : createBow(scene, gltf.scene, horde, fx, pierced); h.reset(); return { echo: createEcho(scene, gltf.scene, [0xff6a2a, 0x3fd0ff, 0x9a62ff][kit.cool]), hero: h, bow: b, flame: kit.fist ? createGravity(scene, h, horde, fx, createFlame(scene, gltf.scene, { ghost: true, wave: false })) : b ? createGlow(b, fx) : createFlame(scene, gltf.scene, kit.weapon && { ...kit.weapon, grip: new THREE.Vector3(...kit.weapon.grip), blade: new THREE.Vector3(...kit.weapon.blade).normalize() }) }; }
function take(id) {
  const kit = HEROES[id]; lamps.only(id); for (const c of Object.values(cast)) { c.hero.root.visible = false; c.flame.burn = false; c.echo.clear(); c.flame.rest?.(); c.bow?.clear(); } ({ hero, bow, flame, echo } = cast[id]); comic.prime(words()); hero.root.visible = true; hero.reset(); if (kit.gun) { bow.select(0); showGun(); } lastSwing = hero.swingId; game.prey = null; game.quake = null; game.paths = []; game.dashId = -1; fx.clear();
  fx.cool = kit.cool; horde.cool.value = kit.cool; document.body.dataset.hero = id; document.title = `${kit.name} 無双（試作）`; $('#title').textContent = `${kit.name} 無双`; $('#lead').textContent = kit.lead; $('#help').innerHTML = kit.help; for (const e of document.querySelectorAll('[data-key]')) e.textContent = kit.keys[e.dataset.key]; $('[data-act=attack]').textContent = kit.act; $('[data-act=rise]').textContent = kit.rise; $('#go').textContent = $('#again').hidden ? 'はじめる' : 'はじめから'; $(`[name=hero][value=${id}]`).checked = true;
}
async function choose(id) {
  const mine = ++picked; if (!cast[id]) { $('#go').disabled = $('#again').disabled = true; $('#load').textContent = '読み込んでいます…'; $('#load').hidden = false; try { const gltf = await fetchHero(HEROES[id]); if (!cast[id]) { cast[id] = enlist(id, gltf); cast[id].hero.root.visible = false; } } catch (e) { console.error(e); if (mine === picked) { $('#load').textContent = '読み込めませんでした。もう一度選んでください。'; $(`[name=hero][value=${document.body.dataset.hero}]`).checked = true; $('#go').disabled = $('#again').disabled = false; } return; } }
  if (mine !== picked) return; take(id); renderer.compile(scene, camera); $('#load').hidden = true; $('#go').disabled = $('#again').disabled = false;
}
document.querySelectorAll('[name=hero]').forEach(e => e.addEventListener('change', () => { if (game.phase !== 'load' && game.phase !== 'play') choose(e.value); else $(`[name=hero][value=${document.body.dataset.hero || 'kagero'}]`).checked = true; }));
document.querySelectorAll('[name=crowd]').forEach(e => e.addEventListener('change', () => { game.crowd = +e.value; })); {
  const pick = e => { game.level = LEVELS[e.value]; }, all = [...document.querySelectorAll('[name=level]')]; let kept = ''; try { kept = localStorage.getItem('musou-level'); } catch {}
  for (const e of all) { if (LEVELS[kept]) e.checked = e.value === kept; if (e.checked) pick(e); e.addEventListener('change', () => { pick(e); try { localStorage.setItem('musou-level', e.value); } catch {} }); }  // 前に選んだ難しさをおぼえておく
}
{ // 操作キーの表示（PC）。ボタンか H で切りかえ、次に開いたときもおぼえておく
  const show = on => { document.body.classList.toggle('keys', on); const b = $('#guide'); b.textContent = on ? '操作 ON' : '操作 OFF'; b.setAttribute('aria-pressed', on); }, flip = () => { const on = !document.body.classList.contains('keys'); show(on); try { localStorage.setItem('musou-keys', on ? 'on' : 'off'); } catch {} canvas.focus(); };
  let on = true; try { on = localStorage.getItem('musou-keys') !== 'off'; } catch {} show(on); $('#guide').addEventListener('click', flip);
  addEventListener('keydown', e => { if (e.code === 'KeyH' && !e.repeat && !e.metaKey && !e.ctrlKey && !e.altKey && document.body.classList.contains('playing')) flip(); });
}
const from = () => $('#stage').hidden ? 1 : +$('[name=stage]:checked').value; $('#go').addEventListener('click', () => begin(false, false, from())); $('#again').addEventListener('click', () => begin(game.retry.duel, true, game.retry.stage)); try { $('#stage').hidden = localStorage.getItem('musou-stage') !== '2'; } catch {} $('#mute').addEventListener('click', e => { sound.on = !sound.on; e.target.textContent = sound.on ? '音 ON' : '音 OFF'; e.target.setAttribute('aria-pressed', !sound.on); canvas.focus(); });
try {
  const asked = new URLSearchParams(location.search).get('hero'), first = Object.hasOwn(HEROES, asked) ? asked : 'kagero', names = Object.keys(KINDS).filter(n => KINDS[n].share), [flames, model, zombies, warlord, nature] = await Promise.all([import(BASE + 'kagero/flame.js'), fetchHero(HEROES[first]), Promise.all(names.map(n => load(`zombies/models/zombie_${n}_far.glb`))), load('zombies/models/zombie_boss_far.glb'), Promise.all(['sakura_tree', 'cedar_tree', 'mossy_boulder', 'grass_tuft'].map(n => load(`nature/models/nature_${n}.glb`)))]);
  if (PHONE) for (const m of [...zombies, warlord]) slim(m); createFlame = flames.createFlame; models = Object.fromEntries(names.map((n, i) => [n, zombies[i]])); horde = createHorde(scene, models); fx = createEffects(scene); horde.onLeap = lunge; horde.onBrute = brute; boss = lord = createBoss(scene, warlord, burnable); boss.on = bossCue; boss.onBite = bite; boss.onGrab = z => bite(z) && hero.hp > 0 && game.phase === 'play'; ghost = createFlame(scene, warlord.scene, BLADE); const before = new Set(scene.children); scenery = createShrine(scene, renderer, Object.fromEntries(['tree', 'cedar', 'rock', 'grass'].map((k, i) => [k, nature[i]])), { haze, moon, sky }); yard = { scenery, parts: scene.children.filter(o => !before.has(o)), sight: scene.onBeforeRender }; lanterns = createLanterns(scene, horde, fx, yardAct); boons = createBoons(scene, horde, fx, $('#cards'), $('#have'), boonAct); boons.onPick = chosen; flow = createFlow(horde, () => boss, flowAct); comic = createComic(scene); horde.onBump = bump; events = createEvents(scene, horde, lanterns, fx, burnable, $('#event'), eventAct); cast[first] = enlist(first, model); take(first); horde.fill(30); game.shove = new THREE.Vector3(); horde.all.slice(0, 14).forEach(z => horde.spawn(z, hero.pos, LIMIT, 5, 10)); look.set(0, 1.15, 0); update(.01); boss.root.visible = true; boss.oni.both(true); events.show(true); renderer.compile(scene, camera); rehearse([]); events.show(false); boss.oni.both(false); boss.root.visible = false; game.phase = 'title'; $('#load').hidden = true; $('#go').hidden = false; $('#go').focus();
  window.__game = { THREE, scene, camera, game, get hero() { return hero; }, get bow() { return bow; }, get boss() { return boss; }, get scenery() { return scenery; }, get den() { return den; }, horde, boons, flow, events, comic, lanterns, begin, arrive, place, input, update, renderer, render: () => renderer.render(scene, camera) };  // 自動チェック用
} catch (e) { console.error(e); $('#load').textContent = '読み込めませんでした。ページを開き直してください。'; }
renderer.setAnimationLoop(frame);
