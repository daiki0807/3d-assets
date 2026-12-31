# mountain/ — 山岳・自然ジオラマ 3Dアセット（全1セット）

Blender 4.0 で制作した、日本アルプス風の冠雪岩峰 3D アセットセットです。  
`1 unit = 1 m`・Y-up・底面中央 `(0, 0, 0)` 原点基準で、Unity / Blender / Three.js へ `.glb` としてそのまま持ち込めます。

## 収録ファイル
- `models/mountain_japanese_peak.glb`: 山体＋針葉樹林（210本）＋花崗岩転石（32個）の統合 glTF 2.0 バイナリ
- `blender/mountain_assets_pack.blend`: テクスチャパック済み Blender 4.0 原データ
- `blender/build_mountain_asset.py`: 地形生成・1024px 地質 PBR テクスチャ生成・植生配置・GLB書き出し・Cyclesレンダリングスクリプト
- `blender/mountain_cycles_showcase.png`: Cycles レイトレーシングプレビュー画像
- `index.html` / `js/app.js` / `style.css`: Three.js Web ビューア（夕暮れ・朝もや・晴天プリセット / `.glb` ダウンロード対応）

## 仕様
| 項目 | 内容 |
| --- | --- |
| 実寸サイズ | 約 W 60m × D 60m × H 28m（円形フットプリント） |
| 原点 | 底面中央 `(0, 0, 0)` |
| 地形メッシュ | 160 × 160 グリッド（Ridged Multifractal 浸食尾根・谷筋・主峰＋副峰） |
| 山体 PBR テクスチャ | 1024px `albedo` / `roughness` / `normal`（森林帯・亜高山帯・地層岩壁・冠雪・谷筋AO） |
| 植生・岩塊 | 麓〜中腹の針葉樹 210 本（512px アルファ抜き針葉＆樹皮）＋花崗岩転石 32 個 |
