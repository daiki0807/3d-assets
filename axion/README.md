# AXION

青い装甲に橙の光が走る、二丁拳銃のヒーローです。V字に光る橙の目、後ろへのびる2本の角、白い丸い耳当て、背中の2つの噴射口、右ももの拳銃入れが目印です。設定画をもとに、Blender のスクリプトで形を作っています。

![4方向から](blender/axion_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Axion.glb`（glTF 2.0・約8.5MB） |
| 大きさ | `1 unit = 1 m`、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約219,000 |
| 骨 | 26本。拳銃は、本人の右手（骨の名前は `HandL`）の中の `GunL` と、左手（`HandR`）の中の `GunR` につく。`BarrelL`・`BarrelR`（銃身のつけ根）と `MuzzleL`・`MuzzleR`（銃口）を結ぶと、銃身の向きになる。指の骨はない |

## 動き

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` / `Idle` | 設定画の立ち姿 / 片方の銃を下げ、もう片方を肩の前で上へ向けて待つ。ときどき、下げた銃を指で回す |
| `Run` | 走る。秒速6.2mで進めると足がほぼすべらない |
| `Auto` | 右、左と交互に、0.1秒に1発撃つ。反り身で立ち、銃を横に寝かせて、撃つ方の腕を突き出す。正面→十字→右の銃を頭の上→腰だめ、と0.8秒ごとに構えを変えて3.2秒でひと回り。くり返せる |
| `Pirouette` | 体をたおして一回転しながら約2.7m前へ進み、低い片ひざで決める。0.16〜0.62秒に撃つ |
| `Boost` | 背中の噴射で跳び上がり、0.44〜0.92秒に逆さのまま回りながら真下へ撃ち、もう半回転して片ひざで着地する |
| `Burst` | 腕を胸で十字に組んでため、噴射で浮き、1.30〜2.06秒に両腕を広げて一回転する |
| `Evade` | 床すれすれに低くすべってかわす（進む動きはゲーム側） |
| `Stride0`〜`Stride7` | 撃ちながら走る、みぞおち（`Spine`）から下だけの動き。0が前で、左回りに45度ずつ。腰を進む向きへひねり、上半身は前を向いたまま残す。秒速4mに合わせてあり、`Auto` の上半身に重ねて使う |

- 跳ぶ高さや撃つ速さは、見ばえで決めた値です。計測値ではありません。

## ゲームで使う

[ゾンビのゲーム](../musou/) で、主人公に AXION を選べます（`musou/?hero=axion` で開くと、はじめから選ばれています）。

## 見る

リポジトリの一番上で `python3 -m http.server 8080` を実行し、http://localhost:8080/axion/ を開きます。

## 直す（Blender 5.3 で確認）

リポジトリの一番上で実行します。1つめは、`aether/`・`gravis/`・`kagero/`・`kestrel/` の `blender/` の道具も使います。

```bash
blender -b --factory-startup --python axion/blender/build_axion.py
blender -b --factory-startup --python axion/blender/make_showcase.py
```

- `blender/build_axion.py`：装甲・頭・手・拳銃の形
- `blender/axion_materials.py`：色と質感
- `blender/axion_rig.py`：骨・立ち姿・書き出し
- `blender/twinplay.py`：動き。銃の位置と体の向きを表で決め、腕と足の曲がりは逆算する
- `blender/make_showcase.py`：元ファイル `axion.blend` と紹介画像。`axion.blend` を手で直しても、もう一度実行すると上書きされます
