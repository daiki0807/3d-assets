# GRAVIS 05

[操作版](https://city-building-assets.vercel.app/gravis/) ｜ [音付き動画](https://city-building-assets.vercel.app/gravis/GRAVIS-05.mp4) ｜ [モデルと動作](Gravis.glb)

ボタンまたは数字キーで動作を切り替えます。ドラッグで回転、ホイールで拡大縮小できます。音は初期状態でオフです。「音 OFF」を押すと効果音が有効になります。

- 1 待機、2 歩く、3 走る、4 ジャンプ、5 空中静止、6 高速飛行
- 7 重力操作、8 衝撃波、9 超高速ダッシュ、0 ヒーロー着地

[ゾンビと戦うゲーム](../musou/?hero=gravis)でも操作できます。戦う動き（構え・走り・パンチ・蹴り・必殺・回避）は `Fight.glb` に分けてあり、形は入っていません。

## 編集

ブラウザの演出と音は操作版に含まれています。GLBにはキャラクターと動作を収録しています。配信ファイルはビルド済みです。編集後はこのディレクトリから次のコマンドで再作成できます。

```sh
cd src
npm install --no-save --package-lock=false three@0.170.0 esbuild@0.28.2
python3 pack.py
```

装甲の形・色・質感は `gravis/blender/` にあります。直したあとは、リポジトリの一番上のフォルダで次を実行し、続けて上の `pack.py` で操作版を作り直します。骨組みと動きは今の `Gravis.glb` から引きつぎます。

```sh
blender -b --factory-startup --python gravis/blender/build_gravis.py
```

- `build_gravis.py`：各部位の形
- `fight.py`：ゲームで使う戦う動き。体・足・両手の通り道を表で決めて `Fight.glb` に書き出す（上のコマンドの `build_gravis.py` を `fight.py` に変えて実行。`pack.py` は不要）。体と足の一部は `kagero/blender/` の動きをもとにしているので、そちらを直したら作り直す
- `armor_kit.py`：曲面に沿った装甲板を作る道具
- `armor_textures.py`：塗装・金属・カーボン・布の質感（画像も計算で作成）
- `src/finish.js`：装甲に映りこむ空・街並み・照明（操作版と街で共通）

付属のWAVを作り直す場合のみ、NumPyが使える環境でビルド前に `python3 sounds.py` を実行します。
