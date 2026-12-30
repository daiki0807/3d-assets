# city-building-assets

街並みづくりに使える日本都市の建物3Dアセット（全5棟）のプレビューおよび `.glb`（glTFバイナリ）書き出し用 Web アプリ（Three.js）。  
法線マップ（`normalMap`）・ラフネスマップ（`roughnessMap`）・ウェザリング・発光マップ（`emissiveMap`）付きの PBR マテリアルで構成しており、Unity / Blender へそのまま持ち込めます。

## 収録建物（`1 unit = 1 m` / 底面中心原点・`+Z` 正面）

| 建物 | 書き出しファイル名 | 実寸 `W × H × D` (m) |
| :--- | :--- | :--- |
| **オフィスビル（8F）** | `city_office_tower.glb` | `12.5 × 32.0 × 11.4` |
| **雑居ビル（5F）** | `city_commercial_building.glb` | `9.3 × 18.3 × 9.1` |
| **マンション（5F）** | `city_apartment_building.glb` | `14.2 × 17.4 × 10.5` |
| **コンビニ（1F）** | `city_convenience_store.glb` | `10.5 × 4.4 × 7.8` |
| **町家カフェ（2F）** | `city_townhouse_shop.glb` | `7.2 × 8.1 × 9.5` |
| **5棟並べプレビュー** | `city_street_block_5.glb` | `60.5 × 32.0 × 11.5` |

## 主な機能
- 建物5棟＋5棟並べプレビュー切り替え
- ライティング・影プリセット切り替え（夕方 / 昼 / 夜景）
- ワイヤーフレーム・グリッド/軸ヘルパー表示トグル
- 選択中パーツの `.glb` バイナリ書き出し（`GLTFExporter`）

## ローカル起動方法

```bash
python3 -m http.server 8080
# または
npx serve .
```
