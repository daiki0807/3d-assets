// 神社の部品を積む道具。箱・柱・回した形・反った板を1つの形にまとめ、石・木・朱ぬり・屋根の肌を計算で付ける（画像は読み込まない）
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// 肌の種類: 石、木（縦の木目）、木（横の木目）、朱ぬり、檜皮（ひわだ）の屋根、そのままの色
export const STONE = 0, WOOD = 1, BEAM = 2, VERMILION = 3, ROOF = 4, PLAIN = 5;
export const seeded = i => () => { i = i * 16807 % 2147483647; return i / 2147483647; };

const NOISE = `
  float sh(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float sn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(sh(i), sh(i + vec3(1, 0, 0)), f.x), mix(sh(i + vec3(0, 1, 0)), sh(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(sh(i + vec3(0, 0, 1)), sh(i + vec3(1, 0, 1)), f.x), mix(sh(i + vec3(0, 1, 1)), sh(i + 1.), f.x), f.y), f.z); }`;

/** 肌の材質。glow は光る所（灯ろうの火袋など）の強さ */
export function skin(glow = { value: 0 }, flame = { value: new THREE.Color(1, .5, .16) }, moss = { value: 1 } /* こけの量 */) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .93, envMapIntensity: .55 });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uGlow: glow, uFlame: flame, uMoss: moss });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float kind; varying float vKind; varying vec3 vAt, vUp;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vKind = kind; vec4 w0 = vec4(position, 1.); vec3 n0 = normal;
      #ifdef USE_INSTANCING
        w0 = instanceMatrix * w0; n0 = mat3(instanceMatrix) * n0;
      #endif
      vAt = (modelMatrix * w0).xyz; vUp = normalize(mat3(modelMatrix) * n0);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying float vKind; varying vec3 vAt, vUp; uniform float uGlow, uMoss; uniform vec3 uFlame; float bumpy;${NOISE}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        float near = length(vViewPosition); if (near < 3.2 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > smoothstep(1.3, 3.2, near)) discard;  // カメラのすぐ手前は透かす
        int k = int(vKind + .5); float fine = 1. - smoothstep(9., 30., near), big = sn(vAt * 1.3 + 7.), foot = smoothstep(-.05, .7, vAt.y); bumpy = 0.;
        if (k == 0) {
          float g = sn(vAt * 7.) * .55 + sn(vAt * 29.) * .45 * fine + .22 * (1. - fine), moss = smoothstep(.50, .72, big * .62 + sn(vAt * 5.) * .22 + max(vUp.y, 0.) * .20 + (1. - foot) * .16);
          diffuseColor.rgb *= (.50 + .95 * g) * mix(.50, 1., foot); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.060, .082, .030) * (.5 + 1.2 * g), moss * .85 * uMoss); bumpy = g * .022;
        } else if (k == 1 || k == 2 || k == 3) {
          vec3 q = k == 2 ? vAt.yxz : vAt; float g = sn(q * vec3(23., 1.1, 23.)) * .6 + sn(q * vec3(61., 2.7, 61.)) * .4 * fine + .2 * (1. - fine); vec3 wood = vec3(.155, .118, .088) * (.45 + 1.1 * g);
          if (k == 3) { float peel = smoothstep(.56, .66, sn(vAt * vec3(5.5, 2.1, 5.5)) * .6 + big * .3 + sn(vAt * 21.) * .16 + (1. - smoothstep(0., 2.2, vAt.y)) * .14); diffuseColor.rgb = mix(diffuseColor.rgb * (.62 + .55 * g), wood, peel); bumpy = g * .004 - peel * .006; }
          else { diffuseColor.rgb *= .42 + 1.15 * g; bumpy = g * .012; }
          diffuseColor.rgb *= mix(.62, 1., foot);
        } else if (k == 4) {
          float g = sn(vAt * vec3(9., 3., 9.)) * .5 + sn(vAt * vec3(31., 9., 31.)) * .5 * fine + .25 * (1. - fine), row = fract(vAt.y * 9. + big * .6), moss = smoothstep(.44, .66, big * .7 + sn(vAt * 3.7) * .32);
          diffuseColor.rgb *= (.45 + 1.0 * g) * (.72 + .36 * row); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.050, .070, .030) * (.5 + 1.3 * g), moss * .8); bumpy = g * .02 + row * .012;
        }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition), a = cross(dy, normal), b = cross(normal, dx); float det = dot(dx, a); vec3 g = sign(det) * (dFdx(bumpy) * a + dFdy(bumpy) * b); normal = normalize(max(abs(det), 1e-9) * normal - g * fine); }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif (vKind > 5.5) { totalEmissiveRadiance += uFlame * uGlow * (.75 + .5 * sn(vAt * 9.)); }');
  };
  m.customProgramCacheKey = () => 'shrine-skin'; return m;
}

/** 部品をためて、最後に1つの形にする。place は置く場所の行列（ためる間の土台） */
export function masonry() {
  const bag = { position: [], normal: [], color: [], kind: [] }, at = new THREE.Matrix4(), local = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), n = new THREE.Vector3(), c = new THREE.Color(), nm = new THREE.Matrix3(), one = new THREE.Vector3(1, 1, 1);
  const api = {
    /** これから足す部品の土台を動かす */
    base(x = 0, y = 0, z = 0, yaw = 0, pitch = 0, roll = 0, k = 1) { at.compose(v.set(x, y, z), q.setFromEuler(e.set(pitch, yaw, roll, 'YXZ')), new THREE.Vector3(k, k, k)); return api; },
    add(g, color, kind, x = 0, y = 0, z = 0, [rx, ry, rz] = [0, 0, 0]) {
      g = g.index ? g.toNonIndexed() : g; local.compose(v.set(x, y, z), q.setFromEuler(e.set(rx, ry, rz, 'YXZ')), one).premultiply(at); nm.getNormalMatrix(local); c.set(color); const p = g.attributes.position, m = g.attributes.normal;
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(local); n.fromBufferAttribute(m, i).applyMatrix3(nm).normalize(); bag.position.push(v.x, v.y, v.z); bag.normal.push(n.x, n.y, n.z); bag.color.push(c.r, c.g, c.b); bag.kind.push(kind); } return api;
    },
    /** 角を丸めた箱。y は箱の下の面 */
    box(w, h, d, color, kind, x = 0, y = 0, z = 0, turn, r = .02) { return api.add(new RoundedBoxGeometry(w, h, d, 1, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), color, kind, x, y + h / 2, z, turn); },
    /** 柱。下の半径 a、上の半径 b */
    post(a, b, h, color, kind, x = 0, y = 0, z = 0, turn, sides = 14) { return api.add(new THREE.CylinderGeometry(b, a, h, sides), color, kind, x, y + h / 2, z, turn); },
    /** 横の丸太。x の向きに長さ len */
    log(r, len, color, kind, x, y, z, turn = [0, 0, 0]) { return api.add(new THREE.CylinderGeometry(r, r, len, 12).rotateZ(Math.PI / 2), color, kind, x, y, z, turn); },
    /** 断面 [[半径, 高さ], ...] を回した形。sides が少ないと角ばる */
    turned(profile, sides, color, kind, x = 0, y = 0, z = 0) { const g = new THREE.LatheGeometry(profile.map(([a, b]) => new THREE.Vector2(a, b)), sides); const f = g.toNonIndexed(); if (sides < 9) f.computeVertexNormals(); return api.add(f, color, kind, x, y, z); },
    /** 反った厚い板。f(u, v) は上の面の点、t は厚み（下へ）。u・v は 0〜1 */
    sheet(f, nu, nv, t, color, kind) {
      const P = [], tri = (a, b, d) => P.push(...a, ...b, ...d), quad = (a, b, d, g) => { tri(a, b, d); tri(a, d, g); }, down = p => [p[0], p[1] - t, p[2]], G = Array.from({ length: nu + 1 }, (_, i) => Array.from({ length: nv + 1 }, (_, j) => f(i / nu, j / nv)));
      for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const [a, b, d, g] = [G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]]; quad(a, b, d, g); quad(down(a), down(g), down(d), down(b)); }
      for (let i = 0; i < nu; i++) { quad(G[i + 1][0], down(G[i + 1][0]), down(G[i][0]), G[i][0]); quad(G[i][nv], down(G[i][nv]), down(G[i + 1][nv]), G[i + 1][nv]); } for (let j = 0; j < nv; j++) { quad(G[0][j], down(G[0][j]), down(G[0][j + 1]), G[0][j + 1]); quad(G[nu][j + 1], down(G[nu][j + 1]), down(G[nu][j]), G[nu][j]); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.computeVertexNormals(); return api.add(g, color, kind);
    },
    /** 太いしめ縄。a から b へ、sag だけたれる */
    rope(a, b, sag, r, color = 0xb9a06a) {
      const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), P = Array.from({ length: 13 }, (_, i) => { const t = i / 12; return A.clone().lerp(B, t).add(new THREE.Vector3(0, -sag * 4 * t * (1 - t), 0)); }), path = new THREE.CatmullRomCurve3(P), g = new THREE.TubeGeometry(path, 48, r, 10), p = g.attributes.position, uv = g.attributes.uv;
      for (let i = 0; i < p.count; i++) { const t = uv.getX(i), w = uv.getY(i) * 6.283, o = path.getPointAt(t), k = (1 + .22 * Math.cos(w * 3 + t * 70)) * (.55 + .45 * Math.sin(Math.PI * Math.min(1, Math.max(0, t * .9 + .05)))); v.fromBufferAttribute(p, i).sub(o).multiplyScalar(k).add(o); p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); return api.add(g, color, PLAIN);
    },
    /** しめ縄に下げる紙垂（しで） */
    shide(x, y, z, k = 1, yaw = 0) { for (let i = 0; i < 4; i++) api.add(new THREE.BoxGeometry(.13 * k, .17 * k, .006), 0xd9d6c8, PLAIN, x + (i % 2 ? .055 : -.055) * k * Math.cos(yaw), y - (.09 + i * .135) * k, z, [.06 * i, yaw, (i % 2 ? .16 : -.16)]); return api; },
    done() { const g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['color', 3], ['kind', 1]]) g.setAttribute(k, new THREE.Float32BufferAttribute(bag[k], n)); return mergeVertices(g); },  // 同じ点をまとめて、描く手間を減らす,
  };
  return api.base();
}
