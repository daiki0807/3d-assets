# AETHER

銀と紺の装甲に長いコートをまとい、刃が紫に光る槍（グレイブ）を使うヒーローです。V字に光る目、耳から後ろへのびる羽根、二重の肩当て、背中の2枚の翼、後ろが割れたコートが目印です。設定画（正面・横・背面・斜め前）をもとに、Blender のスクリプトで形を作っています。

![4方向から](blender/aether_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Aether.glb`（glTF 2.0・約9.4MB） |
| 大きさ | `1 unit = 1 m`、身長 約1.9m、槍の長さ 約2.0m、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約223,000 |
| 骨 | GRAVIS と同じ名前の骨に、槍（`Glaive`）、コート（`CoatR00`〜`CoatL43`）、肩当て（`PadL`・`PadR`）、左手の指の節（`FingerR0b` など・`ThumbR`）を追加。全部で76本 |
| 槍 | 本人の右手（骨の名前は `HandL`）の中の骨 `Glaive` につく。手の中ですべったり回ったりする。`R` の骨は `+X` 側で、本人の左手にあたる |

## 動き（11種）

すべて AETHER 専用です。走りの体と足、回転・突進・打ち上げ・空中・必殺の体と足は、KAGERO の動きをもとにしています。

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` / `Idle` | 設定画の立ち姿 / 槍を低くかまえる |
| `Run` | 走る。秒速6.2mで進めると足がほぼすべらない |
| `Sweep` / `Return` | 右上から左下へ払う / 刃を返して払いもどす |
| `Whirl` | ふみこみながら一回転してなぎ払う |
| `Lunge` | 飛びこんで突く（約5.6m進む） |
| `Vault` / `Dive` | 跳びながら払い上げる / 空中で一回転し、0.62秒で地面へ突き下ろす |
| `Skyfall` | 頭上で槍を回し、跳んで、1.50秒で突き下ろす |
| `Evade` | 低く沈んでかわす（進む動きはゲーム側） |

- 槍が体や地面に当たるコマは、書き出すときに槍の向きを自動で逃がします。払い始めや、構えにもどるところには、当たりよけの範囲に入るコマが数コマずつ残ることがあります。
- コートの揺れも、書き出すときに計算して動きに入れます。
- 跳ぶ高さや振る速さは、見ばえで決めた値です。計測値ではありません。

## ゲームで使う

[ゾンビのゲーム](../musou/) で、主人公に AETHER を選べます（`musou/?hero=aether` で開くと、はじめから選ばれています）。

## 見る

リポジトリの一番上で `python3 -m http.server 8080` を実行し、http://localhost:8080/aether/ を開きます。

## 直す（Blender 5.3 で確認）

リポジトリの一番上で実行します。1つめは `gravis/Gravis.glb` と、`gravis/blender/`・`kagero/blender/` の道具を使います。

```bash
blender -b --factory-startup --python aether/blender/build_aether.py
blender -b --factory-startup --python aether/blender/make_showcase.py
```

- `blender/build_aether.py`：装甲・頭・手・槍・コートの形
- `blender/aether_materials.py`：色と質感
- `blender/aether_rig.py`：骨・立ち姿・コートの揺れ・書き出し
- `blender/glaive.py`：槍の動き。通り道と体の向きを表で決め、腕と足の曲がりは逆算する
- `blender/make_showcase.py`：元ファイル `aether.blend` と紹介画像。`aether.blend` を手で直しても、もう一度実行すると上書きされます
