# river/ — 渓流・清流 3Dアセット（全1セット）

Blender 4.0 で制作した、水の流れがひと目でわかる日本風の渓流・清流ジオラマセットです。  
`1 unit = 1 m`・Y-up 基準で、Unity / Blender / Three.js へ `.glb` としてそのまま持ち込めます。

## 特徴
- **S字蛇行・高低差のある川床（約 W 14m × L 24m・高低差 0.85m）**: 上流から下流へ緩やかに下る地形と2箇所の浅瀬（瀬）を造形。
- **1024px 川底＆濡れ岸 PBR マップ**: 水中の玉石・砂礫、水際の濡れた暗色帯（低ラフネス）、岸辺の苔むした草地を連続表現。
- **流下方向統一 UV の水面＋岩裏の白波（ウェイク泡）**: `UV.y` が流下方向に揃っているため、Three.js や Unity で `UV.y` をスクロールするだけでリアルタイムに水が流れます。
- **渓流の岩 26 個＋岸辺の水草**: 実劈開カットの岩が川中に配置され、岩の下流側へ白波の筋が尾を引く構造です。

## 同梱ファイル
- `models/river_mountain_stream.glb`: 統合 glTF 2.0 バイナリ
- `blender/river_assets_pack.blend`: テクスチャパック済み Blender 4.0 原データ
- `blender/build_river_asset.py`: 地形・PBRテクスチャ・水面・白波・岩・水草生成スクリプト
- `blender/river_cycles_showcase.png`: Cycles 屈折水レイトレース画像
- `index.html` / `js/app.js` / `style.css`: リアルタイム水流アニメーション付き Three.js ビューア
