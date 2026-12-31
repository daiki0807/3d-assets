# city — 街並み・建物アセット

街並みづくりに使える日本都市の3Dアセット（建物・街角パーツ 全14種）と、そのプレビューおよび `.glb`（glTFバイナリ）ダウンロード用 Web アプリ（Three.js）。  
モデルは Blender 4.0 で制作（2026-12-31 に Blender 5.3 で修正・書き出し）し、法線マップ（`normalMap`）・ラフネスマップ（`roughnessMap`）・発光マップ（`emissiveMap`）などを使った PBR マテリアルで構成しています。`.glb` は Unity / Blender などへ持ち込めます。

公開ページ: https://city-building-assets.vercel.app/city/

## 収録アセット（`1 unit = 1 m` / 底面が `Y = 0`・`+Z` 正面）

銭湯・小学校・消防署は 2026-12-31 に Blender 5.3 で追加したもので、ほかの建物より細かく作ってあります（宮造りの屋根・唐破風の玄関・のれん・下足箱・煙突つき／小学校は下見板の壁・時計・鐘の塔・校門と前庭つき／消防署は火の見の塔・消防車・中まで作った車庫つき。学校名と消防署名は架空です）。

原点は、建物とバス停が底面中心（銭湯は建物本体の中心付近、小学校と消防署は正面の壁の中央）、電柱と信号機が支柱の根元中心です。

### 建物（11種）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **オフィスビル（8F）** | `city_office_tower.glb` | `12.5 × 32.0 × 11.5` | 1,888 |
| **雑居ビル（5F）** | `city_commercial_building.glb` | `9.3 × 18.3 × 9.1` | 1,312 |
| **マンション（5F）** | `city_apartment_building.glb` | `14.2 × 17.4 × 10.5` | 2,784 |
| **コンビニ（1F）** | `city_convenience_store.glb` | `10.4 × 4.4 × 7.9` | 1,176 |
| **町家カフェ（2F）** | `city_townhouse_shop.glb` | `7.2 × 8.1 × 9.5` | 1,580 |
| **交番** | `city_police_box.glb` | `5.3 × 4.4 × 4.9` | 964 |
| **ラーメン屋** | `city_ramen_shop.glb` | `6.2 × 5.5 × 7.1` | 1,652 |
| **立体駐車場（3F）** | `city_parking_tower.glb` | `11.5 × 11.1 × 9.4` | 1,880 |
| **銭湯「松の湯」** | `city_public_bath.glb` | `12.5 × 20.8 × 16.0` | 43,926 |
| **木造校舎「さくら小学校」** | `city_elementary_school.glb` | `27.8 × 15.0 × 16.0` | 71,924 |
| **消防署「さくら消防署」** | `city_fire_station.glb` | `16.6 × 20.2 × 16.7` | 117,968 |

### 街角パーツ（3種）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **電柱＆街灯** | `city_utility_pole.glb` | `2.0 × 9.5 × 2.3` | 732 |
| **信号機** | `city_traffic_light.glb` | `3.7 × 5.8 × 0.6` | 556 |
| **バス停＆自販機** | `city_bus_stop_corner.glb` | `5.4 × 2.7 × 2.2` | 808 |

### 並べたセット（2種）

| セット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **初期5棟並べ**（オフィスビル・雑居ビル・マンション・コンビニ・町家カフェ） | `city_street_block_5.glb` | `60.6 × 32.0 × 11.5` | 8,740 |
| **追加6種並べ**（立体駐車場・ラーメン屋・交番・バス停＆自販機・電柱＆街灯・信号機） | `city_expansion_pack_6.glb` | `42.6 × 11.1 × 10.4` | 6,592 |

## 主な機能
- アセット14種＋並べたセット2種のプレビュー切り替え
- ライティング・影プリセット切り替え（夕方 / 昼 / 夜景）
- ワイヤーフレーム・グリッド/軸ヘルパー表示トグル
- 選択中アセットの実寸・メッシュ数・三角形数の表示
- 選択中アセットの `.glb` ダウンロード（`models/` 内の Blender 書き出し済みファイル）

## フォルダ構成（`city/` 内）

| パス | 内容 |
| :--- | :--- |
| `models/` | 書き出し済みの `.glb`（14種＋セット2種） |
| `blender/city_assets_pack.blend` | Blender の元ファイル |
| `blender/public_bath.blend` / `blender/build_sento.py` | 銭湯の元ファイルと、作り直し用スクリプト（テクスチャもここで作成） |
| `blender/elementary_school.blend` / `blender/build_school.py` | 小学校の元ファイルと、作り直し用スクリプト（道具とテクスチャの一部は `build_sento.py` と共用） |
| `blender/fire_station.blend` / `blender/build_fire_station.py` | 消防署の元ファイルと、作り直し用スクリプト（道具とテクスチャの一部は `build_sento.py` と共用） |
| `blender/realism.py` | 実物に近い質感を出す道具（つや・汚れ・角の面取り・かげりの焼きこみ）。消防署で使用 |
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

出力先は自動で決まるため、パスの書き換えは不要です。リポジトリのルートで、テクスチャ、モデルの順に実行してください。テクスチャ生成には NumPy と Pillow が必要です。

```bash
python3 city/blender/generate_city_textures.py
blender --background --python city/blender/build_city_assets.py

# 銭湯だけを作り直す（NumPy・Pillow の準備は不要）
blender --background --python city/blender/build_sento.py

# 小学校だけを作り直す
blender --background --python city/blender/build_school.py

# 消防署だけを作り直す
blender --background --python city/blender/build_fire_station.py
```
