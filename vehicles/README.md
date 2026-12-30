# vehicles — 車アセット（全3種）

日本の街並みに合わせたリアル系の車3台です。実在の車種やメーカーを再現したものではない、オリジナルのデザインです。ナンバープレートの地名も架空の「見本」にしています。

公開ページ: https://city-building-assets.vercel.app/vehicles/

![前から](blender/vehicles_showcase.png)
![後ろから](blender/vehicles_showcase_rear.png)

## 収録アセット（`1 unit = 1 m` / 接地面が `Y = 0`・`+Z` 正面・原点は車体中央の接地面）

| アセット | ファイル名（`models/`） | 実寸 `W × H × D` (m) | 三角形数 |
| :--- | :--- | :--- | ---: |
| **セダン** | `vehicle_sedan.glb` | `1.98 × 1.47 × 4.75` | 136,957 |
| **SUV** | `vehicle_suv.glb` | `2.06 × 1.70 × 4.60` | 147,056 |
| **軽ハイトワゴン** | `vehicle_kei.glb` | `1.82 × 1.83 × 3.42` | 125,223 |

幅はドアミラー、高さはアンテナなどを含みます。

- 車輪は `*_Wheel_FL / FR / RL / RR` の別ノードで、中心が原点です。X軸まわりに回すと転がります。
- 座席・ハンドルなどの簡易な室内が付いています。ドアは開きません。
- 近くで見せる用途向けの細かさです。大量に並べる場合は軽量化してください。

## モデルの再生成（Blender 5.3 で確認）

リポジトリのルートで実行します。出力先はスクリプトの場所から自動で決まります。寸法や色は `blender/vehicle_specs.py` で変えられます。

```bash
blender --background --python vehicles/blender/build_vehicles.py
```
