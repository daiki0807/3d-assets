# street — 道ばたの小物アセット（全14種）

日本の街角に置く、自転車・標識・看板などの小物です。店名やロゴは実在のものではありません。

公開ページ: https://city-building-assets.vercel.app/street/

![一覧](street_preview.jpg)

## 収録アセット（`1 unit = 1 m` / 接地面が `Y = 0`・`+Z` 正面）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **自転車** | `street_bicycle.glb` | `0.59 × 1.00 × 1.78` | 10,656 |
| **駐輪場**（6台用） | `street_cycle_shelter.glb` | `4.02 × 2.43 × 1.87` | 5,520 |
| **郵便ポスト** | `street_postbox.glb` | `0.45 × 1.31 × 0.42` | 1,232 |
| **標識**（止まれ） | `street_sign_stop.glb` | `0.75 × 2.73 × 0.17` | 658 |
| **標識**（最高速度30） | `street_sign_speed30.glb` | `0.60 × 2.73 × 0.17` | 792 |
| **標識**（横断歩道） | `street_sign_crosswalk.glb` | `0.70 × 2.81 × 0.17` | 734 |
| **カーブミラー** | `street_curve_mirror.glb` | `1.67 × 3.08 × 0.48` | 3,750 |
| **ガードレール**（約4m） | `street_guardrail.glb` | `3.95 × 0.82 × 0.28` | 1,556 |
| **立て看板** | `street_shop_board.glb` | `0.60 × 1.06 × 0.52` | 392 |
| **のぼり旗**（ラーメン／いらっしゃいませ／営業中） | `street_nobori_ramen.glb` / `_welcome` / `_open` | `0.80 × 2.43 × 0.38` | 各1,952 |
| **三角コーン** | `street_traffic_cone.glb` | `0.38 × 0.70 × 0.38` | 580 |
| **段ボール箱** | `street_cardboard_box.glb` | `0.46 × 0.30 × 0.34` | 356 |

- 自転車の色は、材質 `Street_Frame` の基本色で変えられます。
- のぼり旗の原点は竿の根元です。ガードレールは `+Z` が車道側です。
- カーブミラーは、まわりの景色の画像（環境マップ）を映します。近くの物は映りません。

## モデルの再生成（Blender 5.3 で確認）

リポジトリのルートで実行します。塗装や金属の画像は `city/blender/textures/` のものを使います。

```bash
blender --background --factory-startup --python street/blender/build_street.py
```

標識・看板・のぼりの絵は `blender/signs.html` に書いてあります。変えたときは、ブラウザで等倍（1024×1024）で開いて撮った画像を `blender/textures/street_signs.png` に保存してから、上のコマンドを実行します。街（`town/`）にも反映するときは、続けて `town/blender/build_town_models.py` を実行します。
