# river/ — 川のアセット（全6種）

Blender 5.3 で作った、渓流と川まわりのアセットです。`1 unit = 1 m`・Y-up で、`.glb` をそのまま Unity / Blender / Three.js へ持ち込めます。[3Dの街](../town/README.md)の「さくら川」にも使っています。

![渓流](preview.jpg)

| ファイル（`models/`） | 内容 | 大きさ（幅 × 奥行 × 高さ） | 三角形 |
| :--- | :--- | :--- | ---: |
| `river_mountain_stream.glb` | 渓流。川底・川原・草の土手・石・水面・ススキ | 18.0 × 26.0 × 5.5 m | 230,878 |
| `river_stones.glb` | 川石5種。`river_stone_1`〜`5` の別々のノード | ならべて 5.4 × 2.5 × 1.2 m | 3,520 |
| `river_susuki.glb` | ススキ1株 | 1.8 × 2.1 × 1.9 m | 2,714 |
| `river_rice.glb` | 稲。1 m に4株の列 | 1.2 × 0.6 × 0.6 m | 192 |
| `river_bridge_road.glb` | 道路の橋。両側に歩道と手すり | 16.1 × 40.2 × 5.9 m | 11,896 |
| `river_bridge_arch.glb` | 朱色の太鼓橋 | 3.9 × 39.2 × 7.8 m | 15,072 |

## 水を流す

水面の動きは `js/water.js` が作ります（Three.js 用）。`.glb` だけを使う場合、水面は止まった状態です。

```js
import { createWater } from './js/water.js';
const water = createWater({ speed: 1 });   // 水面のメッシュの材質にする
water.userData.advance(dt);                // 毎フレーム呼ぶ
```

水面の形には `uv`（横方向 m, 流れる方向 m）と `uv1`（深さ m, 泡の量 0〜1）が必要です。

## 作り直し

```bash
blender --background --factory-startup --python river/blender/build_river.py
```

`models/` の6つと `blender/river_assets_pack.blend`、`blender/textures/` の `river_*` を書き出します。

`blender/build_river_asset.py`・`river_cycles_showcase.png` と、`textures/` の `river_` で始まらない画像は、作り直す前の旧版です。今のページでは使っていません（旧スクリプトを実行すると、渓流が旧版で上書きされます）。
