# KAGERO

赤と黒の装甲に、刃が光る刀を持つ剣士のヒーローです。設定画（正面・横・背面・斜め前）をもとに、Blender のスクリプトで形を作っています。

![4方向から](blender/kagero_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Kagero.glb`（glTF 2.0・約6.5MB） |
| 大きさ | `1 unit = 1 m`、身長 約1.9m、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約150,000 |
| 骨 | GRAVIS と同じ名前の骨に、腰布用の `SashL0〜4`・`SashR0〜4` を追加 |
| 刀 | 本人の右手（骨の名前は `HandL`）に固定。`R` の骨は `+X` 側で、本人の左手にあたる |

## 動き（12種）

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` | 設定画の立ち姿（KAGERO 専用） |
| `Slash` | 斬る。右上から斬り下ろし、返す刀で斬り上げて立ち姿に戻る（KAGERO 専用） |
| `Idle` / `Walk` / `Run` / `Jump` / `Hover` / `Flight` | かまえ / 歩く / 走る / ジャンプ / 空中静止 / 飛ぶ |
| `Gravity` / `Shockwave` / `Dash` / `HeroLanding` | 刀をかかげる / 踏みこむ / 突進 / 着地 |

`Stance` と `Slash` のほかは GRAVIS の動きを受けつぎ、刀が急に跳ねないよう上半身の動きをならしています。刀が地面や体に当たるコマは、書き出すときに手首の角度を自動で直します。腰布の揺れも、書き出すときに計算して動きに入れます。

## 見る

リポジトリの一番上で `python3 -m http.server 8080` を実行し、http://localhost:8080/kagero/ を開きます。

## 直す（Blender 5.3 で確認）

リポジトリの一番上で実行します。1つめは `gravis/Gravis.glb` と `gravis/blender/` の道具を使います。

```bash
blender -b --factory-startup --python kagero/blender/build_kagero.py
blender -b --factory-startup --python kagero/blender/make_showcase.py
```

- `blender/build_kagero.py`：装甲・頭・手・刀・腰布の形
- `blender/kagero_materials.py`：色と質感（画像も計算で作成）
- `blender/rig.py`：骨・立ち姿・刀の当たりよけ・腰布の揺れ・書き出し
- `blender/slash.py`：斬る動き。刀の通り道・体重移動・足の運びの表。`TEMPO` を大きくするとゆっくりになる
- `blender/make_showcase.py`：元ファイル `kagero.blend` と紹介画像。`kagero.blend` を手で直しても、もう一度実行すると上書きされます
