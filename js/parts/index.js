import * as THREE from 'three';
import { createOfficeTower } from './officeTower.js';
import { createCommercialBuilding } from './commercialBuilding.js';
import { createApartmentBuilding } from './apartmentBuilding.js';
import { createConvenienceStore } from './convenienceStore.js';
import { createTownhouseShop } from './townhouseShop.js';

/**
 * Composes all 5 buildings side-by-side along a street line to inspect relative scale & skyline.
 */
function createStreetPreview(materials) {
  const group = new THREE.Group();
  group.name = 'CityStreetBlock';

  const placements = [
    { build: createOfficeTower, x: -24.5, z: 0 },
    { build: createCommercialBuilding, x: -12.0, z: 0.8 },
    { build: createApartmentBuilding, x: 1.5, z: 0.2 },
    { build: createConvenienceStore, x: 15.8, z: 1.2 },
    { build: createTownhouseShop, x: 26.2, z: 0.8 },
  ];

  placements.forEach(({ build, x, z }) => {
    const b = build(materials);
    b.position.set(x, 0, z);
    group.add(b);
  });

  return group;
}

export const BUILDING_DEFINITIONS = [
  {
    id: 'officeTower',
    label: 'オフィスビル',
    subtitle: 'Office Tower (8F)',
    fileName: 'city_office_tower.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '駅前・ビジネス街のランドマーク向け',
    cameraPos: [20, 22, 32],
    cameraTarget: [0, 14, 0],
    build: createOfficeTower,
  },
  {
    id: 'commercialBuilding',
    label: '雑居ビル',
    subtitle: 'Commercial Building (5F)',
    fileName: 'city_commercial_building.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '繁華街・商店街の中層テナント向け',
    cameraPos: [14, 13, 21],
    cameraTarget: [0, 8.5, 0],
    build: createCommercialBuilding,
  },
  {
    id: 'apartmentBuilding',
    label: 'マンション',
    subtitle: 'Apartment Building (5F)',
    fileName: 'city_apartment_building.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '住宅エリア・沿道の中層集合住宅向け',
    cameraPos: [18, 13, 24],
    cameraTarget: [0, 7.5, 0],
    build: createApartmentBuilding,
  },
  {
    id: 'convenienceStore',
    label: 'コンビニ',
    subtitle: 'Convenience Store (1F)',
    fileName: 'city_convenience_store.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '交差点・ロードサイドの路面店舗向け',
    cameraPos: [10, 6, 13],
    cameraTarget: [0, 2.0, 0],
    build: createConvenienceStore,
  },
  {
    id: 'townhouseShop',
    label: '町家カフェ',
    subtitle: 'Townhouse Shop (2F)',
    fileName: 'city_townhouse_shop.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '路地裏・旧市街・角地の低層店舗向け',
    cameraPos: [10, 7, 13],
    cameraTarget: [0, 3.6, 0],
    build: createTownhouseShop,
  },
  {
    id: 'streetBlock',
    label: '5棟並べ',
    subtitle: 'Street Lineup Preview',
    fileName: 'city_street_block_5.glb',
    originNote: 'ブロック中央底面 (0, 0, 0)',
    usageHint: '5棟のスケール比・スカイライン確認用',
    cameraPos: [26, 22, 46],
    cameraTarget: [0, 10, 0],
    build: createStreetPreview,
  },
];
