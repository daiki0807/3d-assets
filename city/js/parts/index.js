import * as THREE from 'three';
import { createOfficeTower } from './officeTower.js';
import { createCommercialBuilding } from './commercialBuilding.js';
import { createApartmentBuilding } from './apartmentBuilding.js';
import { createConvenienceStore } from './convenienceStore.js';
import { createTownhouseShop } from './townhouseShop.js';
import { createPoliceBox } from './policeBox.js';
import { createRamenShop } from './ramenShop.js';
import { createParkingTower } from './parkingTower.js';
import { createUtilityPole } from './utilityPole.js';
import { createTrafficLight } from './trafficLight.js';
import { createBusStopCorner } from './busStopCorner.js';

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

function createExpansionPreview(materials) {
  const group = new THREE.Group();
  group.name = 'CityExpansionPack6';

  const placements = [
    { build: createParkingTower, x: -14.5, z: -0.5 },
    { build: createRamenShop, x: -4.2, z: 0.5 },
    { build: createPoliceBox, x: 3.2, z: 0.8 },
    { build: createBusStopCorner, x: 10.6, z: 2.2 },
    { build: createUtilityPole, x: 15.5, z: 3.2 },
    { build: createTrafficLight, x: 19.2, z: 3.2 },
  ];

  placements.forEach(({ build, x, z }) => {
    const item = build(materials);
    item.position.set(x, 0, z);
    group.add(item);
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
    id: 'policeBox',
    label: '交番',
    subtitle: 'Police Box / Koban',
    fileName: 'city_police_box.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '駅前広場・大通り交差点の公共施設向け',
    cameraPos: [6.5, 4.2, 8.2],
    cameraTarget: [0, 2.0, 0],
    build: createPoliceBox,
  },
  {
    id: 'ramenShop',
    label: 'ラーメン屋',
    subtitle: 'Ramen / Izakaya Shop',
    fileName: 'city_ramen_shop.glb',
    originNote: '底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '商店街・駅前飲食街の路面店向け',
    cameraPos: [7.5, 4.8, 9.2],
    cameraTarget: [0, 2.2, 0],
    build: createRamenShop,
  },
  {
    id: 'parkingTower',
    label: '立体駐車場',
    subtitle: 'Parking Deck (3F)',
    fileName: 'city_parking_tower.glb',
    originNote: '底面中心 (0, 0, 0) / +Z出入口',
    usageHint: '繁華街・商業地裏の都市型パーキング向け',
    cameraPos: [14, 11, 18],
    cameraTarget: [0, 5.2, 0],
    build: createParkingTower,
  },
  {
    id: 'publicBath',
    label: '銭湯「松の湯」',
    subtitle: 'Public Bath House',
    fileName: 'city_public_bath.glb',
    originNote: '建物本体の底面中心付近 (0, 0, 0) / +Z道路側',
    usageHint: '商店街・下町のランドマーク向け',
    cameraPos: [13, 6.5, 21],
    cameraTarget: [0, 5.4, 0],
    blender: '5.3',
  },
  {
    id: 'elementarySchool',
    label: '木造の小学校',
    subtitle: 'Wooden Elementary School (2F)',
    fileName: 'city_elementary_school.glb',
    originNote: '校舎の正面の壁の中央 (0, 0, 0) / +Z道路側（前庭つき）',
    usageHint: '住宅街・里山の町のシンボル向け',
    cameraPos: [22, 11, 38],
    cameraTarget: [0, 5, 0],
    blender: '5.3',
  },
  {
    id: 'fireStation',
    label: '消防署',
    subtitle: 'Fire Station (2F + Tower)',
    fileName: 'city_fire_station.glb',
    originNote: '正面の壁の中央 (0, 0, 0) / +Z道路側（出動口つき）',
    usageHint: '大通り・交差点の角向け。消防車入り',
    cameraPos: [-14, 8, 34],
    cameraTarget: [0, 7.5, 0],
    blender: '5.3',
  },
  {
    id: 'utilityPole',
    label: '電柱＆街灯',
    subtitle: 'Utility Pole & Streetlamp',
    fileName: 'city_utility_pole.glb',
    originNote: 'ポール根元中心 (0, 0, 0) / +Z道路側',
    usageHint: '歩道沿い・住宅街の電線＆夜間照明向け',
    cameraPos: [5.5, 6.2, 9.5],
    cameraTarget: [0, 4.6, 0.5],
    build: createUtilityPole,
  },
  {
    id: 'trafficLight',
    label: '信号機',
    subtitle: 'Intersection Traffic Light',
    fileName: 'city_traffic_light.glb',
    originNote: '支柱根元中心 (0, 0, 0) / +Z正面',
    usageHint: '交差点・横断歩道の交通インフラ向け',
    cameraPos: [5.2, 4.5, 8.0],
    cameraTarget: [1.2, 3.0, 0],
    build: createTrafficLight,
  },
  {
    id: 'busStopCorner',
    label: 'バス停＆自販機',
    subtitle: 'Bus Stop & Vending Machine',
    fileName: 'city_bus_stop_corner.glb',
    originNote: '歩道底面中心 (0, 0, 0) / +Z道路側',
    usageHint: '大通り沿いのバス乗り場・街角プロップ向け',
    cameraPos: [5.8, 3.2, 7.2],
    cameraTarget: [0, 1.3, 0],
    build: createBusStopCorner,
  },
  {
    id: 'streetBlock',
    label: '初期5棟並べ',
    subtitle: 'Street Lineup (Initial 5)',
    fileName: 'city_street_block_5.glb',
    originNote: 'ブロック中央底面 (0, 0, 0)',
    usageHint: '初期5棟のスケール比・スカイライン確認用',
    cameraPos: [26, 22, 46],
    cameraTarget: [0, 10, 0],
    build: createStreetPreview,
  },
  {
    id: 'expansionPack6',
    label: '追加6種並べ',
    subtitle: 'City Expansion Pack (New 6)',
    fileName: 'city_expansion_pack_6.glb',
    originNote: 'ブロック中央底面 (0, 0, 0)',
    usageHint: '追加6種（交番・ラーメン屋・駐車場・インフラ）確認用',
    cameraPos: [16, 13, 30],
    cameraTarget: [2, 4.2, 0.5],
    build: createExpansionPreview,
  },
];
