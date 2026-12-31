# 3d-assets

Blender + Three.js で制作した **3Dアセット統合コレクション（全29種）**。  
すべてのアセットが **`1 unit = 1 m`** 基準・PBR マテリアルで構成されており、Unity / Blender / Three.js へ `.glb`（glTF 2.0 バイナリ）としてそのまま持ち込めます。

公開ページ: https://city-building-assets.vercel.app

**歩いて探索できる3Dの街**（[`town/`](town/README.md)）もあります: https://city-building-assets.vercel.app/town/

## フォルダ構成

```text
3d-assets/
├── index.html          # 統合ポータル（6カテゴリのビューアと3Dの街へ移動）
├── city/               # 1. 街並み・建物アセット（全11種・Blender 4.0 .glb / .blend）
├── nature/             # 2. 自然・樹木アセット（全6種・Blender 4.0 .glb / .blend）
├── mountain/           # 3. 山岳・自然ジオラマ（全1セット・Blender 4.0 .glb / .blend）
├── itako-ritual/       # 4. 東北イタコ 祭具アセット（全4種・Three.js GLB Exporter）
├── people/             # 5. 一般人・通行人アセット（全4体・Blender 4.0 .glb / .blend）
├── vehicles/           # 6. 車アセット（全3種・Blender 5.3 .glb / .blend）
└── town/               # 上のアセットを並べた、歩いて探索できる3Dの街
```

## 収録パック一覧

ファイル名や寸法などの詳細は、各フォルダの README（[city](city/README.md) / [nature](nature/README.md) / [mountain](mountain/README.md) / [itako-ritual](itako-ritual/README.md) / [vehicles](vehicles/README.md)）にあります。

### 1. `city/` — 街並み・建物アセット（全11種・Blender 4.0 製）
- オフィスビル（8F）、雑居ビル（5F）、マンション（5F）、コンビニ（1F）、町家カフェ（2F）
- 交番、ラーメン屋、立体駐車場（3F）、電柱＆街灯、交差点信号機、バス停＆自販機
- 建築用 512px PBR テクスチャ（打ちっぱなしコンクリート・雨だれタイル・波型瓦・反射ガラス・各種看板）＋ベベル面取り＋`.blend` 原データ同梱

### 2. `nature/` — 自然・樹木アセット（全6種・Blender 4.0 製）
- クスノキ・広葉樹、日本の杉（針葉樹）、満開の桜、竹林クラスター、苔むした巨石群、紫陽花と草むら
- 512px アルファ抜き植物葉/花びら・樹皮・青竹・花崗岩＆苔テクスチャ＆法線マップ＋`.blend` 原データ同梱

### 3. `mountain/` — 山岳・自然ジオラマ（全1セット・Blender 4.0 製）
- 日本アルプス風の冠雪岩峰セット（`mountain_japanese_peak.glb` / 約 60m × 60m × H 28m）
- 標高・傾斜角連動の 1024px 地質 PBR マップ（森林帯・亜高山帯・地層岩壁・冠雪・谷筋AO）＋法線/ラフネスマップ＋麓の針葉樹林 210 本＋花崗岩転石 32 個＋`.blend` 原データ同梱

### 4. `itako-ritual/` — 東北イタコ 祭具アセット（全4種）
- 御幣（持ち手根元原点）、神楽鈴（持ち手中心原点）、狐面（裏面中心原点）、浮遊する霊火（ゆらぎアニメーション付き）

### 5. `people/` — 一般人・通行人アセット（全4体・Blender 4.0 製）
- スーツ会社員（男性）、カジュアル女性、パーカー若者（男性）、トレンチコート女性

### 6. `vehicles/` — 車アセット（全3種・Blender 5.3 製）
- セダン、SUV、軽ハイトワゴン（実在の車種ではないオリジナルデザイン）
- ライト内部・ホイール・簡易な室内付き。4輪は別ノードで回転可能＋`.blend` 原データ同梱

## ローカル起動方法

```bash
git clone https://github.com/daiki0807/3d-assets.git
cd 3d-assets
python3 -m http.server 8080
```

## モデルの再生成（`city/`・`nature/`）

リポジトリのルートで、テクスチャ、モデルの順に実行してください。`city/` は出力先が自動で決まります。`nature/` はスクリプト内の出力先が制作環境の絶対パスになっているため、`OUT_DIR` を自分の環境の `nature/`、`TEX_DIR` をその中の `blender/textures/` のパスに書き換えてから実行してください。テクスチャ生成には NumPy と Pillow が必要です。

```bash
# 街並み
python3 city/blender/generate_city_textures.py
blender --background --python city/blender/build_city_assets.py

# 自然
python3 nature/blender/generate_botanical_textures.py
blender --background --python nature/blender/build_nature_assets.py
```

`vehicles/` は出力先が自動で決まるため、パスの書き換えは不要です。

```bash
blender --background --python vehicles/blender/build_vehicles.py
```

`itako-ritual/` は Three.js のコードで形を作っているため、この手順は不要です。
