// 流れる水。渓流のビューアと街の川で同じものを使う。
// 形に必要なもの：uv = (横の位置 m, 下流への距離 m)、uv1 = (水の深さ m, 泡の量 0〜1)
import * as THREE from 'three';

const NOISE = 'textures/river_ripple.png';
let ripple;
export function rippleTexture(base = new URL('../blender/', import.meta.url).href) {
  if (ripple) return ripple;
  ripple = new THREE.TextureLoader().load(base + NOISE);
  ripple.wrapS = ripple.wrapT = THREE.RepeatWrapping;
  ripple.anisotropy = 8;
  return ripple;
}

export function createWater({ speed = 1, shallow = 0x4f7a68, deep = 0x123f42, clear = 2.6, wave = .5 } = {}) {
  const time = { value: 0 };
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .07, metalness: 0, transparent: true, depthWrite: false, normalMap: rippleTexture() });
  mat.name = 'River_Flow';
  const u = { uTime: time, uShallow: { value: new THREE.Color(shallow) }, uDeep: { value: new THREE.Color(deep) }, uClear: { value: clear }, uWave: { value: wave } };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vFlow; varying vec2 vWet;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFlow = uv; vWet = uv1;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec2 vFlow; varying vec2 vWet;
      uniform float uTime, uClear, uWave; uniform vec3 uShallow, uDeep;
      float foamy; vec3 rippleN;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      {
        // 同じ模様を2つの速さで重ねる。流れは下流（+v）へ進む
        vec3 a = texture2D(normalMap, vec2(vFlow.x / 1.9, (vFlow.y - uTime) / 3.1));
        vec3 b = texture2D(normalMap, vec2(vFlow.x / .83 + .37, (vFlow.y - uTime * 1.35) / 1.37));
        vec3 c = texture2D(normalMap, vec2(vFlow.x / 5.3 + .11, (vFlow.y - uTime * .8) / 9.));
        rippleN = vec3((a.xy + b.xy + c.xy) * 2. / 3. - 1., 1.);
        float shore = 1. - smoothstep(.0, .055, vWet.x);
        float f = clamp(vWet.y, 0., 1.);
        // 泡は、流れとほぼ同じ速さの、丸みのある細かい粒
        float p = texture2D(normalMap, vec2(vFlow.x / 1.1 + .2, (vFlow.y - uTime * .9) / 1.25)).z, q = texture2D(normalMap, vec2(vFlow.y - uTime * .55, vFlow.x) / .62).z;
        float grain = p * .5 + q * .5;
        foamy = smoothstep(.98 - f * .8, 1.3 - f * .7, grain) * step(.02, f) + shore * smoothstep(.55, .8, grain) * .35;
        foamy = clamp(foamy, 0., 1.);
        float body = 1. - exp(-max(vWet.x, 0.) * uClear);
        diffuseColor.rgb = mix(uShallow, uDeep, smoothstep(0., .8, body));
        diffuseColor.a = body * .86 * smoothstep(0., .03, vWet.x);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .97, .98), foamy);
        diffuseColor.a = max(diffuseColor.a, foamy * .9 * smoothstep(-.02, .02, vWet.x));
      }`.replace(/= texture2D\((.*)\);/g, '= texture2D($1).xyz;'))
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .85, foamy);')
      .replace('#include <normal_fragment_maps>', 'normal = normalize(tbn * normalize(vec3(rippleN.xy * uWave * (1. + 1.4 * vWet.y), 1.)));')
      .replace('#include <opaque_fragment>', `
      { // ななめから見るほど、空の映りこみが強くなる
        float fr = pow(1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.), 4.);
        diffuseColor.a = max(diffuseColor.a, fr * .9 * smoothstep(0., .05, vWet.x));
      }
      #include <opaque_fragment>`);
  };
  mat.customProgramCacheKey = () => 'riverflow';
  mat.userData.advance = (dt) => { time.value += dt * mat.userData.speed; };
  mat.userData.speed = speed;
  return mat;
}
