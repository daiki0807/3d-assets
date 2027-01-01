# KESTREL

黒鉄と銅色の装甲をまとい、銃を使うヒーローです。V字に光る青い目、本人の右耳の後ろのアンテナ、左肩に差した短い刃、腰の小物入れ、右ももの拳銃入れ、照準器のついた銃が目印です。設定画をもとに、Blender のスクリプトで形を作っています。

![4方向から](blender/kestrel_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Kestrel.glb`（glTF 2.0・約8.3MB） |
| 大きさ | `1 unit = 1 m`、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約209,000 |
| 骨 | 38本。銃は本人の右手（骨の名前は `HandL`）の中の骨 `Gun` につく。`Barrel`（銃身のつけ根）と `Muzzle`（銃口）を結ぶと、銃身の向きになる。`R` の骨は `+X` 側で、本人の左手にあたる |
| 銃の光 | 材質 `Mode`。ゲームでは、連写で青、ショットガンで橙に変える |

## 動き

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` / `Idle` | 設定画の立ち姿 / 銃を低くかまえる |
| `Run` | 走る。秒速6.2mで進めると足がほぼすべらない |
| `Auto` | 連写。0.4秒で4発、くり返せる |
| `Shell` | ショットガン。撃ってから、先台を引いてもどす |
| `Grenade` | 腰だめで、てき弾を撃つ |
| `Slide` | すべりこみながら撃つ |
| `Burst` | 跳び上がり、1.30〜2.02秒に一回転しながら光線を放つ |
| `Evade` | 低く沈んでかわす（進む動きはゲーム側） |
| `Stride0`〜`Stride7` | 撃ちながら歩く足だけの動き。0が前で、左回りに45度ずつ。秒速3.2mに合わせてあり、`Auto`・`Shell` の上半身に重ねて使う |

- 跳ぶ高さや撃つ速さは、見ばえで決めた値です。計測値ではありません。

## ゲームで使う

[ゾンビのゲーム](../musou/) で、主人公に KESTREL を選べます（`musou/?hero=kestrel` で開くと、はじめから選ばれています）。

## 見る

リポジトリの一番上で `python3 -m http.server 8080` を実行し、http://localhost:8080/kestrel/ を開きます。

## 直す（Blender 5.3 で確認）

リポジトリの一番上で実行します。1つめは、`aether/`・`gravis/`・`kagero/` の `blender/` の道具も使います。

```bash
blender -b --factory-startup --python kestrel/blender/build_kestrel.py
blender -b --factory-startup --python kestrel/blender/make_showcase.py
```

- `blender/build_kestrel.py`：装甲・頭・手・銃の形
- `blender/kestrel_materials.py`：色と質感
- `blender/kestrel_rig.py`：骨・立ち姿・書き出し
- `blender/gunplay.py`：動き。銃の位置と体の向きを表で決め、腕と足の曲がりは逆算する
- `blender/make_showcase.py`：元ファイル `kestrel.blend` と紹介画像。`kestrel.blend` を手で直しても、もう一度実行すると上書きされます
