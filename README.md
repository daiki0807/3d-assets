# 3d-assets

Blender + Three.js で制作した **3Dアセット統合コレクション（全59種）**。
すべてのアセットが **`1 unit = 1 m`** 基準・PBR マテリアルで構成されており、Unity / Blender / Three.js へ `.glb`（glTF 2.0 バイナリ）としてそのまま持ち込めます。

公開ページ: https://city-building-assets.vercel.app

**歩いて探索できる3Dの街**（[`town/`](town/README.md)）もあります: https://city-building-assets.vercel.app/town/

## フォルダ構成

```text
3d-assets/
├── index.html          # 統合ポータル（9カテゴリのビューア、GRAVIS、3Dの街へ移動）
├── gravis/             # GRAVIS 05（操作版・GLB・音付き動画）
├── kagero/             # KAGERO（刀を持つヒーロー・GLB・.blend）
├── hayate/             # HAYATE（弓を使うヒーロー・GLB・.blend）
├── aether/             # AETHER（槍を使うヒーロー・GLB・.blend）
├── kestrel/            # KESTREL（銃を使うヒーロー・GLB・.blend）
├── axion/              # AXION（二丁拳銃のヒーロー・GLB・.blend）
├── zombies/            # ゾンビ（KAGERO の敵・全4種とボス・動き付き GLB・.blend）
├── musou/              # KAGERO 無双（KAGERO・HAYATE・AETHER・GRAVIS・KESTREL・AXION でゾンビの群れと戦うゲームの試作）
├── city/               # 1. 街並み・建物アセット（全14種・.glb / .blend）
├── nature/             # 2. 自然・樹木アセット（全7種・Blender 5.3 .glb / .blend）
├── mountain/           # 3. 山岳・自然ジオラマ（全1セット・Blender 4.0 .glb / .blend）
├── rocks/              # 4. 岩・岩壁アセット（全5種・Blender 4.0 .glb / .blend）
├── river/              # 5. 川のアセット（全6種・Blender 5.3 .glb / .blend）
├── itako-ritual/       # 6. 東北イタコ 祭具アセット（全4種・Three.js GLB Exporter）
├── people/             # 7. 一般人・通行人アセット（全4体・Blender 4.0 .glb / .blend）
├── vehicles/           # 8. 車アセット（全3種・Blender 5.3 .glb / .blend）
├── street/             # 9. 道ばたの小物アセット（全14種・Blender 5.3 .glb / .blend）
└── town/               # 上のアセットを並べた、歩いて探索できる3Dの街
```

**[GRAVIS 05 を操作する](https://city-building-assets.vercel.app/gravis/)** ｜ [音付き動画](https://city-building-assets.vercel.app/gravis/GRAVIS-05.mp4) ｜ [GLB](gravis/Gravis.glb) ｜ [操作と編集方法](gravis/README.md)

**[KAGERO を見る](kagero/)** ｜ [GLB](kagero/Kagero.glb) ｜ [中身と編集方法](kagero/README.md)

**[HAYATE を見る](hayate/)** ｜ [GLB](hayate/Hayate.glb) ｜ [中身と編集方法](hayate/README.md)

**[AETHER を見る](aether/)** ｜ [GLB](aether/Aether.glb) ｜ [中身と編集方法](aether/README.md)

**[KESTREL を見る](kestrel/)** ｜ [GLB](kestrel/Kestrel.glb) ｜ [中身と編集方法](kestrel/README.md)

**[AXION を見る](axion/)** ｜ [GLB](axion/Axion.glb) ｜ [中身と編集方法](axion/README.md)

**[ゾンビを見る](zombies/)** ｜ [中身と編集方法](zombies/README.md)

**[KAGERO 無双（試作）で遊ぶ](musou/)** ｜ [操作と中身](musou/README.md)

## 編集用データ（`.blend`）の置き場所

`.blend` と `.blend1` は、このリポジトリの各フォルダの `blender/` にあります。公開サイトの容量を減らすため、サイトには載せていません（`.vercelignore`）。サイトの前のURLを開くと、GitHub の同じファイルへ移ります（`vercel.json`）。

## 収録パック一覧

ファイル名や寸法などの詳細は、各フォルダの README（[city](city/README.md) / [nature](nature/README.md) / [mountain](mountain/README.md) / [rocks](rocks/README.md) / [river](river/README.md) / [itako-ritual](itako-ritual/README.md) / [vehicles](vehicles/README.md) / [street](street/README.md)）にあります。

### 1. `city/` — 街並み・建物アセット（全14種・Blender 4.0 製、銭湯・小学校・消防署は 5.3 製）
- オフィスビル（8F）、雑居ビル（5F）、マンション（5F）、コンビニ（1F）、町家カフェ（2F）
- 交番、ラーメン屋、立体駐車場（3F）、銭湯、木造の小学校、消防署、電柱＆街灯、交差点信号機、バス停＆自販機
- 建築用 512px PBR テクスチャ（打ちっぱなしコンクリート・雨だれタイル・波型瓦・反射ガラス・各種看板）＋ベベル面取り＋`.blend` 原データ同梱

### 2. `nature/` — 自然・樹木アセット（全7種・Blender 5.3 製）
- クスノキ・広葉樹、日本の杉（針葉樹）、満開の桜、竹林、苔むした石、紫陽花、草の株
- 立体で作った葉や花を画像にして枝先に付けた樹木。樹皮・岩は法線マップ付き＋`.blend` 原データ同梱

### 3. `mountain/` — 山岳・自然ジオラマ（全1セット・Blender 4.0 製）
- 日本アルプス風の冠雪岩峰セット（`mountain_japanese_peak.glb` / 約 60m × 60m × H 28m）
- 標高・傾斜角連動の 1024px 地質 PBR マップ（森林帯・亜高山帯・地層岩壁・冠雪・谷筋AO）＋法線/ラフネスマップ＋麓の針葉樹林 210 本＋花崗岩転石 32 個＋`.blend` 原データ同梱

### 4. `rocks/` — 岩・岩壁アセット（全5種・Blender 4.0 製）
- 花崗岩の巨石、苔むした川石群、断層・地層の岩壁、玄武岩の柱状節理、ガレ場・砕石クラスター
- 1024px 地質 PBR テクスチャ（Albedo / Roughness / Normal）＋`.blend` 原データ同梱

### 5. `river/` — 川のアセット（全6種・Blender 5.3 製）
- 渓流（18m × 26m）、川石5種、ススキ、稲、道路の橋（40m）、朱色の太鼓橋
- すきとおって流れる水面と、石のまわりの白い泡（Three.js 用の `js/water.js`）＋`.blend` 原データ同梱

### 6. `itako-ritual/` — 東北イタコ 祭具アセット（全4種）
- 御幣（持ち手根元原点）、神楽鈴（持ち手中心原点）、狐面（裏面中心原点）、浮遊する霊火（ゆらぎアニメーション付き）

### 7. `people/` — 一般人・通行人アセット（全4体・Blender 4.0 製）
- スーツ会社員（男性）、カジュアル女性、パーカー若者（男性）、トレンチコート女性

### 8. `vehicles/` — 車アセット（全3種・Blender 5.3 製）
- セダン、SUV、軽ハイトワゴン（実在の車種ではないオリジナルデザイン）
- ライト内部・ホイール・簡易な室内付き。4輪は別ノードで回転可能＋`.blend` 原データ同梱

### 9. `street/` — 道ばたの小物アセット（全14種・Blender 5.3 製）
- 自転車、駐輪場、郵便ポスト、標識（止まれ・最高速度30・横断歩道）、カーブミラー、ガードレール
- 立て看板、のぼり旗3種、三角コーン、段ボール箱。塗装・金属の質感画像とかげり付き＋`.blend` 原データ同梱

## ローカル起動方法

```bash
git clone https://github.com/daiki0807/3d-assets.git
cd 3d-assets
python3 -m http.server 8080
```

## モデルの再生成（`city/`・`nature/`）

リポジトリのルートで、テクスチャ、モデルの順に実行してください。出力先は自動で決まります。`city/` のテクスチャ生成には NumPy と Pillow が必要です。

```bash
# 街並み
python3 city/blender/generate_city_textures.py
blender --background --python city/blender/build_city_assets.py

# 銭湯
blender --background --python city/blender/build_sento.py

# 小学校
blender --background --python city/blender/build_school.py

# 消防署
blender --background --python city/blender/build_fire_station.py

# 自然（テクスチャも一緒に作成）
blender --background --python nature/blender/build_plants.py
```

`vehicles/` と `street/` は出力先が自動で決まるため、パスの書き換えは不要です。

```bash
blender --background --python vehicles/blender/build_vehicles.py
blender --background --factory-startup --python street/blender/build_street.py
```

`itako-ritual/` は Three.js のコードで形を作っているため、この手順は不要です。
