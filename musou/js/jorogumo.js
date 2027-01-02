// 地の底のボスの体。人の姿「絡新婦（じょろうぐも）」と、変身した姿「土蜘蛛（つちぐも）」の形・うで・8本の脚の動き。形も模様も計算で作る（画像やモデルは読み込まない）
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { cloth, strands, sheet, flutter, picture, spin } from './silk.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), mix = THREE.MathUtils.lerp, clamp = THREE.MathUtils.clamp, smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const place = (g, x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = sx, sz = sx) => g.applyMatrix4(new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), V(sx, sy, sz)));
const join = list => mergeGeometries(list.map(g => { const o = g.index ? g.toNonIndexed() : g; for (const n of Object.keys(o.attributes)) if (!['position', 'normal', 'uv'].includes(n)) o.deleteAttribute(n); return o; }));
const facet = g => { const f = g.index ? g.toNonIndexed() : g; f.computeVertexNormals(); return f; };
/** 曲がった角・牙・爪。点の列にそって、だんだん細くなる */
function horn(points, r, sides = 8, steps = 12) {
  const path = new THREE.CatmullRomCurve3(points.map(p => V(...p))), g = new THREE.TubeGeometry(path, steps, 1, sides), p = g.attributes.position, uv = g.attributes.uv, v = V();
  for (let i = 0; i < p.count; i++) { const t = uv.getX(i), o = path.getPointAt(t); v.fromBufferAttribute(p, i).sub(o).multiplyScalar(r * (1 - t) ** .75 + .002).add(o); p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); return g;
}
/** 結んだひも。輪2つと、たれる房2本 */
function bow(k = 1) {
  const parts = [], R = .0135 * k, tube = pts => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => V(...p).multiplyScalar(k))), 22, R, 7); for (const s of [-1, 1]) { parts.push(tube([[0, 0, 0], [s * .10, .09, .03], [s * .20, .05, .02], [s * .17, -.05, .02], [s * .06, -.02, .03], [0, 0, 0]])); parts.push(tube([[0, 0, 0], [s * .05, .10, .02], [s * .10, .16, .01], [s * .13, .10, .01], [s * .05, .03, .03], [0, 0, 0]]));
    const l = s > 0 ? .62 : .44; parts.push(tube([[0, 0, .02], [s * .04, -l * .4, .04], [s * .045, -l, .03]])); parts.push(place(new THREE.CylinderGeometry(.022, .045, .17, 9), s * .045 * k, (-l - .08) * k, .03 * k, 0, 0, 0, k)); parts.push(place(new THREE.SphereGeometry(.035, 9, 7), s * .045 * k, -l * k, .03 * k, 0, 0, 0, k)); }
  parts.push(place(new THREE.SphereGeometry(.05, 10, 8), 0, 0, .03 * k, 0, 0, 0, k)); return join(parts);
}
/** 編み笠。cut を書くと、そこから先が欠ける（0〜1） */
function hat(r, h, cut = 1) { const g = sheet((u, v) => { const a = u * cut * 6.283, k = v * (1 + (cut < 1 ? .10 * Math.sin(u * 91) * v : .012 * Math.sin(u * 150) * v)); return [Math.sin(a) * r * k, h * (1 - v ** 1.12) - .02 * v ** 6, Math.cos(a) * r * k]; }, 64, 9, () => 0, [14 * cut, 5]); return g; }
function wicker(rnd) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#1b120d'; g.fillRect(0, 0, 128, 128); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const on = (i + j) % 2, v = .7 + rnd() * .5; for (let k = 0; k < 4; k++) { g.fillStyle = `rgb(${116 * v + k * 7 | 0},${78 * v + k * 5 | 0},${50 * v + k * 3 | 0})`; on ? g.fillRect(i * 32 + 2, j * 32 + 3 + k * 7, 28, 5) : g.fillRect(i * 32 + 3 + k * 7, j * 32 + 2, 5, 28); } } const t = picture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }

/** 土蜘蛛の腹の絵。殻の地肌と、鬼の面のような白い模様。光るひびは別の絵にする */
function shell(rnd) {
  const make = f => { const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'); g.fillStyle = f; g.fillRect(0, 0, 1024, 1024); return [c, g]; }, [c, g] = make('#1a141f'), [h, e] = make('#000');
  for (let i = 0; i < 2600; i++) { g.fillStyle = rnd() < .6 ? `rgba(5,4,8,${rnd() * .4})` : `rgba(110,80,130,${rnd() * .16})`; g.beginPath(); g.ellipse(rnd() * 1024, rnd() * 1024, 3 + rnd() * 26, 2 + rnd() * 9, rnd() * .6 - .3, 0, 7); g.fill(); }
  for (let i = 0; i < 22; i++) { let a = rnd() * 6.283, x = 512 + Math.cos(a) * (330 + rnd() * 120), y = 512 + Math.sin(a) * (330 + rnd() * 120); for (let j = 0; j < 9; j++) { const u = x + Math.cos(a) * 34, w = y + Math.sin(a) * 34; for (const [q, ink, k] of [[g, 'rgba(4,2,4,.9)', 9], [e, `rgba(255,${40 + rnd() * 40 | 0},20,.95)`, 4]]) { q.strokeStyle = ink; q.lineWidth = k * (1 - j / 10); q.beginPath(); q.moveTo(x, y); q.lineTo(u, w); q.stroke(); } x = u; y = w; a += (rnd() - .5) * 1.3; } }
  // 面: 左右の形を同じ道筋でなぞる
  const bone = '#d6d0cf'; const both = draw => { for (const s of [1, -1]) { g.save(); g.translate(512, 520); g.scale(s, 1); draw(); g.restore(); } }, shape = (pts, fill = bone) => { g.fillStyle = fill; g.beginPath(); g.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) { const p = pts[i]; p.length === 2 ? g.lineTo(...p) : g.quadraticCurveTo(...p); } g.closePath(); g.fill(); };
  both(() => { shape([[22, -150], [90, -235, 128, -330], [150, -250, 104, -160], [200, -170, 250, -250], [268, -150, 186, -92], [120, -66, 22, -84]]);  // 角と額
    shape([[14, -70], [90, -56, 176, -76], [214, -60, 196, -18], [120, -40, 60, -14], [30, -22, 14, -40]]);  // まゆ
    shape([[196, -40], [262, -10, 252, 96], [236, 170, 170, 214], [206, 130, 186, 54], [150, 70, 112, 48], [170, 20, 196, -40]]);  // ほお
    shape([[40, 2], [96, 34, 150, 2], [120, 46, 78, 46], [52, 36, 40, 2]], '#100a12'); g.fillStyle = bone; g.beginPath(); g.arc(94, 22, 11, 0, 7); g.fill();  // 目
    shape([[0, -40], [26, 10, 34, 62], [62, 78, 54, 100], [30, 112, 0, 100]]);  // 鼻
    shape([[0, 128], [70, 116, 150, 132], [170, 190, 120, 236], [60, 262, 0, 258]]); shape([[0, 146], [66, 138, 122, 152], [126, 190, 92, 214], [50, 232, 0, 232]], '#100a12');  // 口
    for (let i = 0; i < 4; i++) { shape([[6 + i * 27, 145], [28 + i * 27, 145], [18 + i * 26, 174]]); shape([[6 + i * 22, 232], [26 + i * 22, 230 - i * 4], [16 + i * 22, 206]]); } shape([[96, 146], [126, 150], [128, 250, 104, 268], [104, 210, 96, 146]]); });  // 歯と牙
  g.globalCompositeOperation = 'destination-over'; g.globalCompositeOperation = 'source-over'; for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(26,20,31,${.2 + rnd() * .6})`; g.beginPath(); g.ellipse(200 + rnd() * 624, 180 + rnd() * 620, 1 + rnd() * 7, 1 + rnd() * 3, rnd() * 3, 0, 7); g.fill(); }  // すり切れ
  return [picture(c), picture(h)];
}
/** 割れた白い面の絵 */
function mask(rnd) { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); g.fillStyle = '#a79c88'; g.fillRect(0, 0, 512, 512); for (let i = 0; i < 700; i++) { g.fillStyle = `rgba(${rnd() < .5 ? '92,72,56' : '190,178,154'},${rnd() * .2})`; g.beginPath(); g.ellipse(rnd() * 512, rnd() * 512, 2 + rnd() * 22, 2 + rnd() * 12, rnd() * 3, 0, 7); g.fill(); } for (let i = 0; i < 13; i++) { let x = rnd() * 512, y = rnd() * 512, a = rnd() * 6.3; g.strokeStyle = 'rgba(24,14,14,.9)'; for (let j = 0; j < 8; j++) { g.lineWidth = 4 * (1 - j / 8) + .6; g.beginPath(); g.moveTo(x, y); x += Math.cos(a) * 24; y += Math.sin(a) * 24; a += (rnd() - .5) * 1.5; g.lineTo(x, y); g.stroke(); } } return picture(c); }

const Q = new THREE.Quaternion(), M = new THREE.Matrix4(), A = V(), B = V(), C = V(), D = V(), E = V(), S = V();
/** a から b へ、長さ1の部品（Y の向き）をのばして置く行列 */
const span = (a, b, w, out) => { D.subVectors(b, a); const l = D.length() || 1e-4; return out.compose(a, Q.setFromUnitVectors(UP, D.divideScalar(l)), S.set(w, l, w)); };
/** a から at へ、長さ l1・l2 の2本でとどくときの、曲がる所。bend の側へ曲げる */
function elbow(a, at, l1, l2, bend, out) { D.subVectors(at, a); const d = clamp(D.length(), .05, (l1 + l2) * .999); D.normalize(); E.copy(bend).addScaledVector(D, -bend.dot(D)).normalize(); const c = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1); return out.copy(a).addScaledVector(D, c * l1).addScaledVector(E, Math.sqrt(1 - c * c) * l1); }

/** 人の姿。体の前は +Z。身の丈は笠をふくめて約2.3m */
function createLady(mat, wind, rnd) {
  const root = new THREE.Group(), body = new THREE.Group(), size = 1.22; root.scale.setScalar(size); root.add(body);
  const fabric = [cloth(rnd, { web: 5, tear: .42 }), cloth(rnd, { web: 4, tear: .62, tint: ['#17111f', '#371d48'] })], dark = mat({ color: 0x17131d, roughness: .95, side: THREE.DoubleSide }), rag = fabric.map(map => flutter(mat({ map, roughness: .9, alphaTest: .5, side: THREE.DoubleSide }), wind)), hairM = flutter(mat({ map: strands(rnd), roughness: .48, alphaTest: .35, side: THREE.DoubleSide }), wind), skin = mat({ color: 0x8c879c, roughness: .6 }), red = mat({ color: 0xa01c26, roughness: .62 }), white = mat({ color: 0xaaa193, roughness: .95 }), straw = mat({ map: wicker(rnd), roughness: .85, side: THREE.DoubleSide });
  const add = (g, m, to = body) => { const o = new THREE.Mesh(g, m); o.castShadow = true; o.frustumCulled = false; to.add(o); return o; };
  // 着物の断面: [高さ, 横の半径, 前後の半径, うしろへのずれ]
  const cut = [[1.60, .062, .062, .01], [1.555, .085, .078, .01], [1.52, .165, .098, .01], [1.46, .212, .118, .01], [1.34, .196, .128, 0], [1.20, .160, .122, 0], [1.10, .138, .112, 0], [1.0, .150, .122, -.01], [.88, .190, .158, -.02], [.62, .236, .215, -.04], [.34, .300, .290, -.08], [.10, .395, .400, -.15], [.01, .470, .480, -.20]];
  const ring = (y, a, out = 0, fold = 1) => { let i = 0; while (i < cut.length - 2 && cut[i + 1][0] > y) i++; const [p, q] = [cut[i], cut[i + 1]], t = smooth((p[0] - y) / (p[0] - q[0])), low = clamp((1.05 - y) / 1.05, 0, 1), f = 1 + fold * low * (.085 * Math.sin(a * 11 + 1) + .05 * Math.sin(a * 17)); return [Math.sin(a) * (mix(p[1], q[1], t) + out) * f, y, Math.cos(a) * (mix(p[2], q[2], t) + out) * f + mix(p[3], q[3], t)]; };
  const robe = (y0, y1, out0, out1, a0, a1, nu = 56, nv = 14, uv) => sheet((u, v) => ring(mix(y0, y1, v), mix(a0, a1, u), mix(out0, out1, v)), nu, nv, (u, v) => clamp((1.05 - mix(y0, y1, v)) * .8, 0, 1) * (.35 + .65 * v), uv);
  add(robe(1.60, .02, 0, -.03, 0, 6.2832, 60, 34), dark);
  add(robe(1.50, .74, .010, .050, .42, 5.86, 60, 16, [2, 1]), rag[0]); add(robe(1.05, .40, .018, .060, .25, 6.03, 64, 12, [2, 1, .3]), rag[1]); add(robe(.86, .17, .040, .075, -.5, 5.3, 64, 14, [2, 1, .6]), rag[0]); add(robe(.58, .005, .050, .15, 0, 6.2832, 72, 14, [3, 1, .1]), rag[1]);
  add(sheet((u, v) => { const a = mix(2.2, 4.08, u), y = mix(.5, .012, smooth(v)), b = ring(y, a, .07), t = v * v * .55; return [b[0] * (1 + t * .5), b[1], b[2] - t]; }, 26, 16, (u, v) => v * .8, [1, 1, .45]), rag[0]);  // うしろに引きずる裾
  // えり、帯、赤い組みひも
  for (const s of [-1, 1]) add(sheet((u, v) => { const y = mix(1.585, 1.13, v), a = s * mix(.95, -.12, v ** .8) + (u - .5) * mix(.5, .34, v); return ring(y, a, .016 + (s > 0 ? .004 : 0) + .008 * Math.sin(u * Math.PI)); }, 6, 14), mat({ color: s > 0 ? 0x3b1f4c : 0x271634, roughness: .9, side: THREE.DoubleSide }));
  add(robe(1.20, .985, .030, .028, 0, 6.2832, 48, 5), mat({ color: 0x100c14, roughness: .7, side: THREE.DoubleSide })); for (const y of [1.175, 1.095, 1.01]) { const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: 24 }, (_, i) => V(...ring(y, i / 24 * 6.283, .038, 0))), true), 70, .009, 6, true); add(g, red); } add(place(bow(.78), 0, 1.09, .176), red); add(place(bow(.9), 0, 1.15, -.17, 0, Math.PI), red);
  // 頭。目かくしの布で目元をかくす
  const head = new THREE.Group(); head.position.set(0, 1.60, .012); body.add(head); add(new THREE.CylinderGeometry(.040, .050, .14, 12).translate(0, .0, -.005), skin, head);
  { const g = new THREE.SphereGeometry(.105, 28, 22), p = g.attributes.position; for (let i = 0; i < p.count; i++) { let x = p.getX(i) / .105, y = p.getY(i) / .105, z = p.getZ(i) / .105; const jaw = clamp(-y, 0, 1), face = clamp(z, 0, 1); x *= .80 - .36 * jaw * jaw; z *= .98 - .22 * jaw * jaw; y *= 1.18; z += face * .05 * Math.exp(-((y + .12) ** 2) * 26 - x * x * 90) * 3.2 + face * jaw * .05; p.setXYZ(i, x * .105, y * .105 + .150, z * .105 + .012); } g.computeVertexNormals(); add(g, skin, head); }
  add(place(new THREE.SphereGeometry(.017, 12, 8), 0, .094, .091, 0, 0, 0, 1.05, .34, .45), mat({ color: 0x2c1440, roughness: .35 }), head);  // くちびる
  add(sheet((u, v) => { const a = u * 6.2832, w = v - .5; return [Math.sin(a) * .0935, .178 - w * .068 + .004 * Math.sin(a * 3), Math.cos(a) * .111 + .012 + .003 * Math.cos(w * 20)]; }, 30, 5), white, head); add(sheet((u, v) => [(u - .5) * .05 + .03, .17 - v * .36, -.112 - .05 * Math.sin(v * 2.4)], 3, 8, (u, v) => v * .6), flutter(mat({ color: 0xaaa193, roughness: .9, side: THREE.DoubleSide }), wind), head);
  const top = new THREE.Group(); top.position.set(0, .225, 0); head.add(top); add(hat(.44, .17), straw, top); { const g = [1, .66, .33].map(k => new THREE.TorusGeometry(.44 * k, .008, 6, 56).rotateX(Math.PI / 2).translate(0, .17 * (1 - k ** 1.12) - .012 * k, 0)); g.push(new THREE.CylinderGeometry(.03, .045, .03, 12).translate(0, .175, 0)); add(join(g), mat({ color: 0x5a3b26, roughness: .8 }), top); }
  // 髪: 背中へ流れる束と、顔の両わきの束
  const locks = []; for (let i = 0; i < 17; i++) { const a = mix(1.15, 5.13, i / 16), r = .108 + (i % 3) * .012, len = .86 + .12 * Math.sin(i * 2.3), w = .30; locks.push(sheet((u, v) => { const b = a + (u - .5) * w * (1 - .35 * v), k = r + .03 * Math.sin(Math.min(1, v * 2.2) * 1.57) + .03 * v; return [Math.sin(b) * k * (1 + .35 * v), .245 - v * len, Math.cos(b) * (k + .01) * (1 + .15 * v) - .035 * v]; }, 3, 14, (u, v) => v * .7, [.34, 1, i * .17])); }
  for (const s of [-1, 1]) for (const j of [0, 1]) locks.push(sheet((u, v) => { const a = s * (.86 + j * .24) + (u - .5) * .36, k = .112 + .02 * v + j * .006; return [Math.sin(a) * k * (1 + .5 * v), .245 - v * (.66 - j * .06), Math.cos(a) * k + .045 * Math.sin(v * 2.6)]; }, 3, 14, (u, v) => v * .5, [.3, 1, .2 + j * .4 + s * .1]));
  const hair = mergeGeometries(locks); add(hair, hairM, head);
  // うで。肩・ひじ・手をつなぐ。袖は手首で広がり、布が真下にたれる
  const arms = [-1, 1].map(s => {
    const o = { s, hand: V(s * .42, .98, .16), now: V(s * .42, .98, .16), elbow: V(), turn: 0 }, upper = add(place(new THREE.CylinderGeometry(.075, .070, 1, 14, 3, true), 0, .5, 0), dark), cap = add(new THREE.SphereGeometry(.074, 14, 10), dark), fore = add(sheet((u, v) => { const a = u * 6.283, r = mix(.070, .150, v ** 1.5); return [Math.sin(a) * r * .8, v, Math.cos(a) * r]; }, 18, 6, () => 0, [1, .5]), rag[0]);
    const fall = add(sheet((u, v) => { const a = (u - .5) * 2, r = .16 * (1 - v * .15); return [Math.sin(a * 1.57) * .035 * (1 + v), -v * .74, a * r + .02 * Math.sin(v * 5 + a * 3) - .04 * v]; }, 10, 12, (u, v) => v * .9, [.5, 1, s > 0 ? .1 : .6]), rag[s > 0 ? 0 : 1]);
    const palm = new THREE.Group(), fingers = []; body.add(palm); add(place(new THREE.SphereGeometry(.034, 12, 10), 0, .035, 0, 0, 0, 0, .85, 1.35, .42), skin, palm); for (let i = 0; i < 5; i++) { const thumb = i === 4, x = thumb ? .028 : (i - 1.5) * .0165, l = thumb ? .075 : [.098, .112, .106, .086][i]; fingers.push(horn([[x, thumb ? .03 : .07, 0], [x * 1.35 + (thumb ? .02 : 0), .07 + l * .5, .008], [x * 1.55 + (thumb ? .03 : 0), .07 + l, .030]], .0095, 6, 7)); } add(mergeGeometries(fingers), skin, palm);
    return Object.assign(o, { upper, cap, fore, fall, palm, tips: [0, 1, 2, 3].map(i => V((i - 1.5) * .026, .17, .03)) });
  });
  const sh = V(), el = V(), ha = V(), dirv = V(), o = { root, body, head, arms, lean: 0, twist: 0, lift: 0, nod: 0 };
  o.reset = () => { for (const a of arms) a.now.copy(a.hand.set(a.s * .42, .98, .16)); };
  /** 手を hand（体から見た場所）へ動かす。quick は速さ */
  o.update = (dt, clock, quick = 8) => {
    body.position.y = .03 * Math.sin(clock * 1.6) + o.lift; body.rotation.set(o.lean, o.twist, .02 * Math.sin(clock * 1.1)); head.rotation.set(o.nod - o.lean * .6, -o.twist * .5, .03 * Math.sin(clock * .9));
    for (const a of arms) {
      a.now.lerp(a.hand, 1 - Math.exp(-dt * quick)); sh.set(a.s * .185, 1.455, .005); dirv.subVectors(a.now, sh).clampLength(.12, .60); ha.copy(sh).add(dirv); elbow(sh, ha, .31, .31, A.set(a.s * 1, -.75, -.5), el); a.cap.position.copy(sh); M.identity(); span(sh, el, 1, a.upper.matrix); a.upper.matrixAutoUpdate = false; B.subVectors(ha, el).multiplyScalar(.97).add(el); span(el, B, 1, a.fore.matrix); a.fore.matrixAutoUpdate = false;
      a.fall.position.lerpVectors(el, ha, .72).y -= .02; a.fall.rotation.y = Math.atan2(ha.x - el.x, ha.z - el.z); a.palm.position.copy(ha); a.palm.quaternion.setFromUnitVectors(UP, C.subVectors(ha, el).normalize().addScaledVector(UP, -.15).normalize());
    }
  };
  /** 指先の場所（世界）。i は 0〜3 */
  o.tip = (arm, i, out) => out.copy(arms[arm].tips[i]).applyMatrix4(arms[arm].palm.matrixWorld);
  return o;
}

/** 脚の付け根の向き（前が0、ラジアン）と、ふだん足をつく遠さ */
const LEGS = [[.50, 2.55], [1.12, 2.75], [1.92, 2.75], [2.62, 2.85]].flatMap(([a, r], i) => [-1, 1].map(s => ({ a: a * s, r, s, pair: i })));
const FEMUR = 1.42, TIBIA = 1.34, CLAW = 1.16;
/** 脚の1節。角ばった殻で、両はしが太い */
function plate(w0, w1, w2, sides = 6) { const g = new THREE.CylinderGeometry(1, 1, 1, sides, 7).translate(0, .5, 0), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = y < .5 ? mix(w0, w1, smooth(y * 2)) : mix(w1, w2, smooth(y * 2 - 1)), ridge = p.getZ(i) > .5 ? 1.22 : 1; p.setXYZ(i, p.getX(i) * k * .84, y, p.getZ(i) * k * ridge); } return facet(g); }

/** 変身した姿。体の高さは約1.5m、脚を広げて幅は約5.5m */
function createSpider(mat, wind, rnd, scene) {
  const root = new THREE.Group(), body = new THREE.Group(), limbs = new THREE.Group(); root.add(body); scene.add(limbs); const [hide, glow] = shell(rnd), black = mat({ color: 0x1d1723, roughness: .46, metalness: .25, flatShading: true }), claw = mat({ color: 0x0c0a0f, roughness: .30, metalness: .35, flatShading: true }), hot = mat({ color: 0x2a0606, emissive: 0xff1404, emissiveIntensity: .85, roughness: .5 }), bone = mat({ map: mask(rnd), roughness: .66 }), ivory = mat({ color: 0xcdbb98, roughness: .48 }), red = mat({ color: 0xa01c26, roughness: .62 }), eyeM = mat({ color: 0x300000, emissive: 0xff0802, emissiveIntensity: 1.1, roughness: .15 }), rag = flutter(mat({ map: cloth(rnd, { web: 6, tear: .55 }), roughness: .9, alphaTest: .5, side: THREE.DoubleSide }), wind), rag2 = flutter(mat({ map: cloth(rnd, { web: 3, tear: .7, tint: ['#17111f', '#371d48'] }), roughness: .9, alphaTest: .5, side: THREE.DoubleSide }), wind), hairM = flutter(mat({ map: strands(rnd), roughness: .5, alphaTest: .35, side: THREE.DoubleSide }), wind), belly = mat({ map: hide, emissive: 0xffffff, emissiveMap: glow, emissiveIntensity: 1.1, roughness: .42, metalness: .15 });
  const add = (g, m, to = body) => { const o = new THREE.Mesh(g, m); o.castShadow = true; o.frustumCulled = false; to.add(o); return o; };
  // 胸: 角ばった殻を重ねる
  const chest = new THREE.IcosahedronGeometry(1, 3); { const p = chest.attributes.position, v = V(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = 1 + .07 * Math.sin(Math.round(v.x * 3) * 4.1 + Math.round(v.z * 3) * 2.7); p.setXYZ(i, v.x * .80 * k, v.y * .46 * k, v.z * .98 * k); } } const plates = [facet(chest)];
  for (let i = 0; i < 5; i++) { const z = .78 - i * .36, w = .54 + .16 * Math.sin((i + 1) / 6 * Math.PI), h = .36 + .12 * Math.sin((i + 1) / 6 * Math.PI); plates.push(facet(sheet((u, v) => { const a = (u - .5) * 2.5, peak = Math.max(0, 1 - Math.abs(a) * 1.5) * .17; return [Math.sin(a) * w * (1 + v * .12), Math.cos(a) * (h + peak * v) + v * .05, z - v * .46]; }, 8, 2))); } add(join(plates), mat({ color: 0x221a29, roughness: .44, metalness: .25, flatShading: true, side: THREE.DoubleSide }));
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) add(place(new THREE.IcosahedronGeometry(.20, 1), s * (.56 + (i % 3 ? .08 : 0)), -.10, .62 - i * .42), black);
  // 腹: 面の模様は、うしろ上を向く
  const tail = new THREE.Group(); tail.position.set(0, .22, -.78); body.add(tail); const C0 = V(0, .62, -1.22), R = V(1.28, 1.12, 1.52), look = V(0, .74, -.67).normalize(), sideV = V(-1, 0, 0), upV = V().crossVectors(look, sideV).normalize();
  { const g = new THREE.SphereGeometry(1, 48, 36), p = g.attributes.position, uv = g.attributes.uv, v = V(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const back = clamp(-v.z, 0, 1), seg = 1 + .018 * Math.sin(v.z * 16); const t = v.dot(look), x = v.dot(sideV), y = -v.dot(upV), far = t > 0 ? 1 : 1 / Math.max(.3, Math.hypot(x, y)); uv.setXY(i, .5 + x * far * .62, .5 - y * far * .62); p.setXYZ(i, C0.x + v.x * R.x * seg * (1 - .12 * back), C0.y + v.y * R.y * seg + back * .10, C0.z + v.z * R.z * (1 + .10 * back * (1 - Math.abs(v.y)))); } g.computeVertexNormals(); add(g, belly, tail); } add(horn([[0, .30, -2.72], [0, .16, -3.0], [0, .22, -3.28]], .20, 7), claw, tail);
  // 着物: 腹の横から脚の間へたれる。赤い組みひもでしばる
  const waist = (a, k, out) => V(C0.x + Math.sin(a) * Math.sin(k) * (R.x + out), C0.y + Math.cos(k) * (R.y + out), C0.z + .12 + Math.cos(a) * Math.sin(k) * (R.z + out)); add(sheet((u, v) => { const a = u * 6.2832, k0 = mix(1.42, .80, smooth(Math.cos(a) * .5 + .5)), p = waist(a, mix(k0, 1.62, Math.min(1, v * 2)), .035 + .03 * Math.sin(a * 13) * v), f = clamp(v * 2 - 1, 0, 1); return [p.x * (1 + .10 * f), p.y - f * (.92 + .16 * Math.sin(a * 5)), C0.z + (p.z - C0.z) * (1 + .07 * f)]; }, 84, 18, (u, v) => clamp(v * 1.5 - .5, 0, 1), [4, 1]), rag, tail);
  const cord = Array.from({ length: 40 }, (_, i) => { const a = i / 40 * 6.283; return waist(a, mix(1.42, .80, smooth(Math.cos(a) * .5 + .5)) + .05, .07); }); add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(cord, true), 120, .035, 7, true), red, tail); { const p = waist(0, .86, .12); add(place(bow(2.1), p.x, p.y, p.z, -.55), red, tail); const q = waist(Math.PI, 1.48, .10); add(place(bow(1.9), q.x, q.y, q.z, .1, Math.PI), red, tail); }
  // 頭: 角の生えた割れた面、8つの目、牙、髪、かたむいた笠
  const head = new THREE.Group(); head.position.set(0, .02, 1.02); body.add(head);
  const skull = (x, y, z, out) => { const f = clamp(z, 0, 1), brow = Math.exp(-((y - .46 - Math.abs(x) * .22) ** 2) * 34) * f, cheek = Math.exp(-((y + .28) ** 2) * 18 - (Math.abs(x) - .62) ** 2 * 16) * f, jaw = clamp(-y - .2, 0, 1); x *= 1 - .48 * jaw; z = z * .74 + brow * .13 + cheek * .10 - f * .07 * Math.exp(-((y - .1) ** 2) * 20); return out.set(x * .43, y * .44 + .03, z * .42 + .16); }, sv = V();
  { const g = new THREE.SphereGeometry(1, 40, 32), p = g.attributes.position; for (let i = 0; i < p.count; i++) { skull(p.getX(i), p.getY(i), p.getZ(i), sv); p.setXYZ(i, sv.x, sv.y, sv.z); } g.computeVertexNormals(); add(g, bone, head); }
  const eyes = [], holes = []; for (const s of [-1, 1]) for (const [x, y, r] of [[.20, -.02, .060], [.50, .06, .050], [.17, .27, .038], [.44, .33, .032]]) { skull(s * x, y, Math.sqrt(1 - x * x - y * y), sv); eyes.push(place(new THREE.SphereGeometry(r, 14, 10), sv.x, sv.y, sv.z + .004)); holes.push(place(new THREE.SphereGeometry(r * 1.42, 14, 10), sv.x + s * x * .01, sv.y, sv.z - .012, 0, s * x * .9, 0, 1, 1, .42)); } add(join(eyes), eyeM, head); add(join(holes), mat({ color: 0x120708, roughness: .9 }), head);
  for (const [n, y] of [[5, -.60], [5, -.70]]) for (let i = 0; i < n; i++) { const x = (i / (n - 1) - .5) * .5; skull(x, y, Math.sqrt(Math.max(0, 1 - x * x - y * y)), sv); add(place(new THREE.ConeGeometry(.022, .085, 5), sv.x, sv.y, sv.z + .01, y < -.65 ? .2 : Math.PI - .2), ivory, head); }  // 食いしばった歯
  add(join([horn([[.20, .34, .20], [.30, .56, .22], [.27, .80, .10], [.16, .94, -.04]], .085), horn([[-.20, .34, .20], [-.29, .50, .22]], .085, 8, 5)]), ivory, head); add(place(new THREE.CylinderGeometry(.045, .066, .12, 7), -.262, .465, .215, .1, 0, .5), ivory, head);
  const fangs = [-1, 1].map(s => { const k = new THREE.Group(); k.position.set(s * .17, -.20, .34); head.add(k); add(horn([[0, .04, 0], [s * .07, -.14, .16], [s * .06, -.38, .17], [-s * .02, -.60, .03]], .085, 9), ivory, k); add(new THREE.IcosahedronGeometry(.11, 1), black, k); return k; }); for (const s of [-1, 1]) add(horn([[s * .30, -.16, .22], [s * .52, -.10, .46], [s * .50, -.36, .62], [s * .40, -.56, .56]], .062, 7), black, head);
  const locks = []; for (let i = 0; i < 15; i++) { const a = mix(.95, 5.33, i / 14), len = .95 + .25 * Math.sin(i * 2.1); locks.push(sheet((u, v) => { const b = a + (u - .5) * .42, k = .40 + .10 * Math.sin(Math.min(1, v * 2) * 1.57) + .10 * v; return [Math.sin(b) * k * 1.05, .34 - v * len + .06 * Math.sin(v * 3), Math.cos(b) * k * .8 + .06 - .16 * v]; }, 3, 12, (u, v) => v * 1.1, [.34, 1, i * .17])); } add(mergeGeometries(locks), hairM, head);
  { const k = new THREE.Group(); k.position.set(-.10, .42, .02); k.rotation.set(-.20, .6, .34, 'YXZ'); head.add(k); const straw = mat({ map: wicker(rnd), roughness: .85, side: THREE.DoubleSide }); add(hat(.66, .24, .74), straw, k); for (let i = 0; i < 9; i++) { const a = (.75 + i * .027) * 6.283; add(place(new THREE.BoxGeometry(.018, .018, .30 + .18 * Math.sin(i * 4)), Math.sin(a) * .30, .10, Math.cos(a) * .30, .3, a), straw, k); } }

  // 脚。同じ形を8つまとめて描く
  const inst = (g, m, n = 8) => { const o = new THREE.InstancedMesh(g, m, n); o.castShadow = true; o.frustumCulled = false; limbs.add(o); return o; }, femur = inst(plate(.20, .15, .19), black), tibia = inst(plate(.18, .12, .15), black), tip = inst(plate(.14, .085, .008), claw), joint = inst(new THREE.IcosahedronGeometry(.150, 1), hot, 16), band = inst(join([0, .07, .13].map(y => new THREE.TorusGeometry(.155, .022, 5, 12).rotateX(Math.PI / 2).translate(0, y, 0))), red), scrap = inst(sheet((u, v) => [(u - .5) * .50 * (1 - .2 * v), -v * 1.05, .05 * Math.sin(u * 6) * v + .16], 6, 8, (u, v) => v, [.35, 1]), rag2);
  const legs = LEGS.map((l, i) => ({ ...l, i, foot: V(), from: V(), to: V(), t: 1, group: (l.pair + (l.s > 0 ? 1 : 0)) % 2, hook: V(Math.sin(l.a) * .60, -.05, Math.cos(l.a) * .78), grab: V(), w: 0, lag: V() }));
  const o = { at: V() /* 体の場所（世界） */, root, body, head, limbs, legs, tail, rise: 1.5, pitch: 0, roll: 0, curl: 0, size: 1, sink: 0, jaw: 0, onStep: null, eyeM, hot }, home = V(), a = V(), knee = V(), ankle = V(), foot = V(), bend = V(), was = V(), go = V(), T = V(); let fresh = true;
  const stand = (l, yaw, out, k = 1) => out.set(o.at.x + Math.sin(yaw + l.a) * l.r * k * o.size, 0, o.at.z + Math.cos(yaw + l.a) * l.r * k * o.size);
  o.reset = () => { fresh = true; Object.assign(o, { rise: 1.5, pitch: 0, roll: 0, curl: 0, size: 1, sink: 0, jaw: 0 }); for (const l of legs) { l.w = 0; l.t = 1; } };
  /** 体の高さ・かたむきと、8本の足の運び。grab（世界の場所）と w（強さ）を書いた脚は、そこへのびる */
  o.update = (dt, clock, yaw, at) => {
    o.at.copy(at);
    if (fresh) { was.copy(o.at); for (const l of legs) { stand(l, yaw, l.foot); l.t = 1; } } if (dt > 0) go.lerp(a.subVectors(o.at, was).divideScalar(dt).clampLength(0, 9), 1 - Math.exp(-dt * 12)); was.copy(o.at);
    const air = o.at.y > .05, k = o.size; body.scale.setScalar(k); body.position.set(0, (o.rise + .05 * Math.sin(clock * 1.9) - o.sink) * k, 0); body.rotation.set(o.pitch, 0, o.roll + .015 * Math.sin(clock * 1.3)); tail.rotation.x = .04 * Math.sin(clock * 1.4 + 1) - o.pitch * .35; head.rotation.set(.06 * Math.sin(clock * 1.7) - o.pitch * .55, .10 * Math.sin(clock * .8), 0); fangs.forEach((f, i) => { f.rotation.x = -.15 - o.jaw * .65 + .07 * Math.sin(clock * 3 + i); f.rotation.z = (i ? -1 : 1) * -o.jaw * .28; }); root.updateMatrixWorld(true);
    for (const l of legs) { // 足の運び: 離れすぎた足から、半分ずつふみかえる
      stand(l, yaw, home).addScaledVector(go, .16).setY(0); if (fresh || air) { l.foot.copy(home); l.t = 1; } else if (l.t < 1) { l.t = Math.min(1, l.t + dt / .17); l.foot.lerpVectors(l.from, home, smooth(l.t)); l.foot.y = Math.sin(l.t * Math.PI) * .55 * k; if (l.t === 1) o.onStep?.(l.foot); } else if (l.w < .3 && home.distanceTo(l.foot) > .62 * k && !legs.some(x => x.t < 1 && x.group !== l.group)) { l.t = 0; l.from.copy(l.foot); }
    }
    fresh = false; const h = .5;
    for (const l of legs) {
      a.copy(l.hook).applyMatrix4(body.matrixWorld); foot.copy(l.foot); if (air || o.curl > 0) { const c = Math.max(o.curl, air ? .55 : 0), out = mix(l.r, .95, c); T.set(Math.sin(l.a) * out, mix(-o.rise, o.curl > 0 ? .25 + o.curl : -1.05, c), Math.cos(l.a) * out * .9).multiplyScalar(k); T.applyAxisAngle(UP, yaw); T.add(C.setFromMatrixPosition(body.matrixWorld)); foot.lerp(T, air ? 1 : smooth(o.curl)); } if (l.w > .001) foot.lerp(l.grab, l.w);
      bend.set(a.x - C.setFromMatrixPosition(body.matrixWorld).x, 0, a.z - C.z).normalize(); const reach = a.distanceTo(foot), tall = CLAW * k, long = Math.max(1, reach / ((FEMUR + TIBIA + CLAW) * k * .90)); ankle.copy(foot).addScaledVector(UP, tall * mix(.93, .55, Math.max(o.curl, l.w * .55))).addScaledVector(bend, -tall * (l.w > .3 ? .42 * l.w : -.10) ); if (l.w > .3) { D.subVectors(a, foot).normalize(); ankle.lerp(T.copy(foot).addScaledVector(D, tall * .9).addScaledVector(UP, tall * .35), l.w); } elbow(a, ankle, FEMUR * k * long, TIBIA * k * long, T.copy(bend).multiplyScalar(.55).addScaledVector(UP, o.curl > .5 ? .2 : 1.25), knee);
      const i = l.i; femur.setMatrixAt(i, span(a, knee, k, M)); tibia.setMatrixAt(i, span(knee, ankle, k, M)); tip.setMatrixAt(i, span(ankle, foot, k, M)); joint.setMatrixAt(i * 2, M.compose(knee, Q.identity(), S.setScalar(k))); joint.setMatrixAt(i * 2 + 1, M.compose(ankle, Q, S.setScalar(k * .82)));
      B.lerpVectors(knee, ankle, .16); D.subVectors(ankle, knee).normalize(); band.setMatrixAt(i, M.compose(B, Q.setFromUnitVectors(UP, D), S.setScalar(k))); scrap.setMatrixAt(i, M.compose(B, Q.setFromAxisAngle(UP, Math.atan2(bend.x, bend.z)), S.setScalar(k * (l.pair === 1 || l.pair === 3 ? 1 : .62))));
    }
    for (const m of [femur, tibia, tip, joint, band, scrap]) m.instanceMatrix.needsUpdate = true;
  };
  return o;
}

/** 人の姿と土蜘蛛を1つの体にまとめる。burnable は horde.js の、光る・燃えて消える材質 */
export function createBody(scene, burnable, rnd) {
  let u; const wind = { time: { value: 0 }, drag: { value: V() } }, mat = p => { const m = burnable(new THREE.MeshStandardMaterial({ envMapIntensity: 1.7, ...p }), u); u = m.userData.u; return m; }, lady = createLady(mat, wind, rnd), spider = createSpider(mat, wind, rnd, scene), root = new THREE.Group(); root.add(lady.root, spider.root); scene.add(root);
  // 人の姿の背中から突き出る脚（変身のはじまり）
  const sprout = new THREE.Group(), thorn = mat({ color: 0x1d1723, roughness: .4, metalness: .25, flatShading: true }), spikes = [-1, 1].flatMap(s => [0, 1, 2, 3].map(i => { const g = new THREE.Mesh(horn([[0, 0, 0], [s * .45, .38 - i * .16, -.14], [s * .92, .18 - i * .26, -.02], [s * 1.18, -.34 - i * .30, .28]], .055, 6, 12), thorn); g.castShadow = true; g.position.set(s * .05, 1.38 - i * .09, -.10); sprout.add(g); return g; })); lady.body.add(sprout); sprout.visible = false;
  const o = { root, u, lady, spider, beast: false, clock: 0, drag: wind.drag.value }, was = V(), d = V();
  o.wear = beast => { o.beast = beast; lady.root.visible = !beast; spider.root.visible = beast; spider.limbs.visible = beast && root.visible; };
  o.reset = () => { u.gone.value = u.flash.value = u.warn.value = u.ward.value = 0; lady.reset(); spider.reset(); o.sprout(0); o.wear(false); was.copy(root.position); o.drag.set(0, 0, 0); };
  o.show = on => { root.visible = on; spider.limbs.visible = on && o.beast; };
  /** 背中の脚。k は 0〜1 */
  o.sprout = k => { sprout.visible = k > .01; spikes.forEach((g, i) => g.scale.setScalar(Math.max(.001, smooth(k * 1.5 - (i % 4) * .15)))); };
  /** コンパイル用に、いちど両方を見せる */
  o.both = on => { root.visible = on; lady.root.visible = spider.root.visible = spider.limbs.visible = sprout.visible = on; if (!on) o.reset(); };
  o.update = (dt, yaw, quick) => {
    o.clock += dt; wind.time.value = o.clock; if (dt > 0) { d.subVectors(root.position, was).divideScalar(dt).clampLength(0, 8).applyAxisAngle(UP, -yaw).multiplyScalar(-.085); d.y = clamp(-d.y, -.1, .5); o.drag.lerp(d, 1 - Math.exp(-dt * 7)); was.copy(root.position); }
    root.rotation.y = yaw; if (o.beast) { root.updateMatrixWorld(true); spider.update(dt, o.clock, yaw, root.position); } else { lady.update(dt, o.clock, quick); root.updateMatrixWorld(true); }
  };
  return o;
}
