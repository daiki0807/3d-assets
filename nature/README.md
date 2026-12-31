# nature — 自然・樹木アセット

日本の自然・樹木の3Dアセット7種（`.glb` / `.blend`）と、プレビュー＆ダウンロード用 Web アプリ（Three.js）です。

2026-12-31 に Blender 5.3 で7種すべてを作り直しました。葉や花は、1枚ずつ立体で作ったものを画像にして枝先に付けています。テクスチャは `.glb` に入っているので、Unity / Blender / Three.js へそのまま持ち込めます。

公開ページ: https://city-building-assets.vercel.app/nature/

## 収録アセット（`1 unit = 1 m` / 底面中心原点）

| アセット | ファイル | サイズ | 三角形数 | 特徴 |
| :--- | :--- | ---: | ---: | :--- |
| **1. クスノキ・広葉樹** | `models/nature_broadleaf_tree.glb` | `1.96 MB` | 12,274 | すじの入った太い幹、枝分かれした枝ぶり、房になった葉 |
| **2. 日本の杉（針葉樹）** | `models/nature_cedar_tree.glb` | `2.23 MB` | 16,928 | 縦に裂けた赤茶の樹皮、下がり気味の枝と針葉 |
| **3. 満開の桜** | `models/nature_sakura_tree.glb` | `2.25 MB` | 12,838 | 横すじのある樹皮、横に広がる枝、5弁の花の房 |
| **4. 竹林** | `models/nature_bamboo_grove.glb` | `2.13 MB` | 27,284 | 白い粉をふいた節、しなる竹、細い枝先の笹の葉 |
| **5. 苔むした石** | `models/nature_mossy_boulder.glb` | `0.59 MB` | 9,008 | 角ばった花崗岩と、上の面にだけ付いた苔 |
| **6. 紫陽花** | `models/nature_hydrangea_bush.glb` | `0.85 MB` | 10,364 | 葉脈のある大きな葉と、小花が集まった青〜紫の花 |
| **7. 草の株** | `models/nature_grass_tuft.glb` | `0.02 MB` | 204 | 芝生にたくさん並べる用の軽い草 |
| **6種セット**（草の株を除く） | `models/nature_forest_pack_6.glb` | `10.0 MB` | 88,900 | 6種を並べたもの |

葉の板は表と裏を別々に持っています。読み込んだ側で「両面表示」にすると表裏が重なってちらつくので、片面表示のまま使ってください。

## Blender の元データと作り直し

- `blender/nature_assets_pack.blend` — 元ファイル
- `blender/build_plants.py` — テクスチャと7種のモデルをまとめて作るスクリプト（出力先は自動で決まります）
- `blender/textures/` — `bark_*`・`rock_*`・`spray_*` が今のモデル用。`lawn.jpg`（芝生）と `far_trees.png`（遠くの木）は `town/` で使用

```bash
blender --background --python nature/blender/build_plants.py
```

旧版（Blender 4.0）の `generate_botanical_textures.py`・`build_nature_assets.py`・`nature_cycles_*.png` も残しています。旧版のスクリプトを実行すると今の `.glb` が上書きされるので注意してください。

## ローカル起動方法

```bash
python3 -m http.server 8080
# または
npx serve .
```
