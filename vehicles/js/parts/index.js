const common = { originNote: '車体中央の接地面 (0, 0, 0) / +Z正面' };

export const VEHICLE_DEFINITIONS = [
  { ...common, id: 'sedan', label: 'セダン', fileName: 'vehicle_sedan.glb', usageHint: '市街地・駐車場・住宅街向け', cameraPos: [4.34, 2.42, 8.24], cameraTarget: [-0.95, 0.60, 0.65] },
  { ...common, id: 'suv', label: 'SUV', fileName: 'vehicle_suv.glb', usageHint: '郊外・大通り・レジャー施設向け', cameraPos: [4.45, 2.64, 8.47], cameraTarget: [-0.95, 0.70, 0.65] },
  { ...common, id: 'kei', label: '軽ハイトワゴン', fileName: 'vehicle_kei.glb', usageHint: '住宅街・路地・コンビニ駐車場向け', cameraPos: [3.65, 2.53, 7.32], cameraTarget: [-0.95, 0.80, 0.65] },
];
