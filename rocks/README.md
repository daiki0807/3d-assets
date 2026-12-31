# rocks/ — 岩・岩壁 3Dアセット（全5種）

Blender 4.0 で制作した、日本の自然・渓谷・山麓・海岸シーン向けの岩 3D アセットパックです。  
全モデルが **`1 unit = 1 m`**・Y-up・底面中央 `(0, 0, 0)` 原点基準で、512px PBR テクスチャ（Albedo / Roughness / Normal）を同梱しています。

## 収録モデル一覧（`models/`）
| ファイル名 | 名称 | 特徴 |
| --- | --- | --- |
| `rock_granite_boulder.glb` | 花崗岩の巨石 | 劈開面と亀裂、石英斑点・地衣類を含む風化花崗岩 |
| `rock_mossy_river.glb` | 苔むした川石群 | 水流で丸い濡れ艶川石＋上面の深緑ベルベット苔（5石構成） |
| `rock_layered_cliff.glb` | 断層・地層の岩壁 | 水平堆積地層と鉄分筋、足元の崩落転石を含む岩壁パーツ |
| `rock_basalt_columns.glb` | 玄武岩の柱状節理 | 六角柱が段差状に並ぶ火山岩クラスター（13柱構成） |
| `rock_scree_cluster.glb` | ガレ場・砕石クラスター | 登山道・崖下の馴染ませ用 14石セット |
| `rocks_pack_5.glb` | 全5種まとめパック | 5種を一覧配置したショーケース用 `.glb` |

## 同梱データ
- `blender/rocks_assets_pack.blend`: テクスチャパック済み Blender 4.0 原データ
- `blender/build_rock_assets.py`: PBR テクスチャ生成・岩スカルプト・GLB 書き出し・Cycles レンダリングスクリプト
- `blender/rocks_cycles_showcase.png`: Cycles レイトレーシングプレビュー画像
- `index.html` / `js/app.js` / `style.css`: Three.js Web ビューア
