import { createGohei } from './gohei.js';
import { createKaguraSuzu } from './kaguraSuzu.js';
import { createKitsuneMask } from './kitsuneMask.js';
import { createHitodama } from './hitodama.js';

/**
 * Registry of all swappable ritual 3D asset parts for Tohoku Itako.
 * Each entry builds an independent THREE.Group anchored at (0, 0, 0) in 1 unit = 1m scale.
 */
export const PART_DEFINITIONS = [
  {
    id: 'gohei',
    label: '御幣',
    subtitle: 'ごへい / Gohei',
    fileName: 'itako_gohei.glb',
    originNote: '持ち手の根元 (0, 0, 0)',
    attachHint: '右手ボーン（握り根元）向け',
    cameraPos: [0.34, 0.28, 0.56],
    cameraTarget: [0.0, 0.22, 0.0],
    build: createGohei,
  },
  {
    id: 'kaguraSuzu',
    label: '神楽鈴',
    subtitle: 'かぐらすず / Kagura Suzu',
    fileName: 'itako_kagura_suzu.glb',
    originNote: '持ち手の中心 (0, 0, 0)',
    attachHint: '右手・左手の手掌中心向け',
    cameraPos: [0.28, 0.16, 0.42],
    cameraTarget: [0.0, 0.08, 0.0],
    build: createKaguraSuzu,
  },
  {
    id: 'kitsuneMask',
    label: '狐面',
    subtitle: 'きつねめん / Kitsune Mask',
    fileName: 'itako_kitsune_mask.glb',
    originNote: '裏面の中心 (0, 0, 0) / +Z正面',
    attachHint: '頭部（額当て・側頭部）または手持ち向け',
    cameraPos: [0.20, 0.08, 0.34],
    cameraTarget: [0.0, 0.02, 0.02],
    build: createKitsuneMask,
  },
  {
    id: 'hitodama',
    label: '霊火',
    subtitle: 'ひとだま / Hitodama',
    fileName: 'itako_hitodama.glb',
    originNote: '発光コア球の中心 (0, 0, 0)',
    attachHint: '肩周辺・追従エフェクト用プロップ',
    cameraPos: [0.24, 0.14, 0.38],
    cameraTarget: [0.0, 0.06, 0.0],
    build: createHitodama,
  },
];
