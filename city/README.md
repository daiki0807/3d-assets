# city — 街並み・建物アセット

街並みづくりに使える日本都市の3Dアセット（建物・街角パーツ 全11種）と、そのプレビューおよび `.glb`（glTFバイナリ）ダウンロード用 Web アプリ（Three.js）。  
モデルは Blender 4.0 で制作し、法線マップ（`normalMap`）・ラフネスマップ（`roughnessMap`）・発光マップ（`emissiveMap`）などを使った PBR マテリアルで構成しています。`.glb` は Unity / Blender などへ持ち込めます。

公開ページ: https://city-building-assets.vercel.app/city/

## 収録アセット（`1 unit = 1 m` / 底面が `Y = 0`・`+Z` 正面）

原点は、建物とバス停が底面中心、電柱と信号機が支柱の根元中心です。

### 建物（8種）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **オフィスビル（8F）** | `city_office_tower.glb` | `12.5 × 32.0 × 11.5` | 1,888 |
| **雑居ビル（5F）** | `city_commercial_building.glb` | `9.3 × 18.3 × 9.1` | 1,264 |
| **マンション（5F）** | `city_apartment_building.glb` | `14.2 × 17.4 × 10.5` | 2,592 |
| **コンビニ（1F）** | `city_convenience_store.glb` | `10.4 × 4.4 × 7.9` | 1,176 |
| **町家カフェ（2F）** | `city_townhouse_shop.glb` | `7.2 × 8.1 × 9.5` | 1,560 |
| **交番** | `city_police_box.glb` | `5.3 × 4.5 × 4.9` | 952 |
| **ラーメン屋** | `city_ramen_shop.glb` | `6.2 × 5.5 × 7.1` | 1,612 |
| **立体駐車場（3F）** | `city_parking_tower.glb` | `11.5 × 11.1 × 9.4` | 1,548 |

### 街角パーツ（3種）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **電柱＆街灯** | `city_utility_pole.glb` | `2.0 × 9.5 × 2.3` | 732 |
| **信号機** | `city_traffic_light.glb` | `3.7 × 5.8 × 0.6` | 556 |
| **バス停＆自販機** | `city_bus_stop_corner.glb` | `5.4 × 2.7 × 2.2` | 736 |

### 並べたセット（2種）

| セット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **初期5棟並べ**（オフィスビル・雑居ビル・マンション・コンビニ・町家カフェ） | `city_street_block_5.glb` | `60.6 × 32.0 × 11.5` | 8,480 |
| **追加6種並べ**（立体駐車場・ラーメン屋・交番・バス停＆自販機・電柱＆街灯・信号機） | `city_expansion_pack_6.glb` | `42.6 × 11.1 × 10.4` | 6,136 |

## 主な機能
- アセット11種＋並べたセット2種のプレビュー切り替え
- ライティング・影プリセット切り替え（夕方 / 昼 / 夜景）
- ワイヤーフレーム・グリッド/軸ヘルパー表示トグル
- 選択中アセットの実寸・メッシュ数・三角形数の表示
- 選択中アセットの `.glb` ダウンロード（`models/` 内の Blender 書き出し済みファイル）

## フォルダ構成（`city/` 内）

| パス | 内容 |
| :--- | :--- |
| `models/` | 書き出し済みの `.glb`（11種＋セット2種） |
| `blender/city_assets_pack.blend` | Blender の元ファイル |
| `blender/build_city_assets.py` | モデル生成・`.glb` 書き出し・レンダリング用スクリプト |
| `blender/generate_city_textures.py` | テクスチャ生成用スクリプト |
| `blender/textures/` | テクスチャ画像 |
| `index.html` / `style.css` / `js/` | プレビュー用 Web アプリ |

## ローカル起動方法

リポジトリのルートで次を実行し、http://localhost:8080/city/ を開きます。

```bash
python3 -m http.server 8080
```

## モデルの再生成

`build_city_assets.py` の `OUT_DIR` と `generate_city_textures.py` の `TEX_DIR` は制作環境の絶対パスになっています。それぞれ自分の環境の `city/` と `city/blender/textures/` のパスに書き換えてから、リポジトリのルートで、テクスチャ、モデルの順に実行してください。テクスチャ生成には NumPy と Pillow が必要です。

```bash
python3 city/blender/generate_city_textures.py
blender --background --python city/blender/build_city_assets.py
```
