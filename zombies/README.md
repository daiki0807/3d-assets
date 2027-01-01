# ゾンビ（全4種）

KAGERO が大勢の敵を倒すゲームのための、敵キャラクターです。Blender のスクリプトで形・色・動きを計算して作っています（外部の素材は使っていません）。傷や血のあとなど、流血の表現があります。

![4種類](blender/zombies_showcase.jpg)

`1 unit = 1 m`、足元が `Y = 0`、`+Z` が正面です。

| 種類 | ファイル（`models/`） | 身長 | 三角形数（近く用 / 大勢用） | 歩く / 走る速さ |
| :--- | :--- | ---: | ---: | ---: |
| 会社員（基本の型） | `zombie_walker.glb` | 約1.8m | 19,429 / 4,980 | 秒速 0.44 / 2.5 m |
| パーカー（速い型） | `zombie_runner.glb` | 約1.7m | 19,744 / 5,133 | 秒速 0.71 / 3.5 m |
| 長い髪（ふらつく型） | `zombie_drifter.glb` | 約1.7m | 19,831 / 4,739 | 秒速 0.25 / 2.4 m |
| 大型（重い型） | `zombie_brute.glb` | 約2.2m | 19,306 / 5,069 | 秒速 0.54 / 2.5 m |

速さは、足が地面ですべって見えない移動の速さです。ゲームで動かすときの目安にしてください。

- **近く用** `zombie_*.glb`（約2MB）: 1体につき描画6〜8回。
- **大勢用** `zombie_*_far.glb`（約0.6MB）: 材質を1つにまとめ、1体につき描画1回。骨と動きは近く用と同じなので、距離で差しかえられます。

## 動き（10種・全種類で同じ名前）

| 名前 | 内容 | くり返し |
| :--- | :--- | :---: |
| `Idle` / `Walk` / `Run` | 立つ / 歩く / 走る | ○ |
| `Attack` | つかみかかって、かみつく（大型は両手でたたきつける） | |
| `Hit` | 斬られてのけぞる（約0.5秒） | |
| `Blow` | 吹き飛んで、あおむけに落ちる | |
| `DeathBack` / `DeathFront` | 後ろに / ひざをついて前に倒れる | |
| `GetUp` | あおむけから起き上がる（`Blow`・`DeathBack` の続き） | |
| `Rise` | 地面の下から出てくる | |

- キャラクターの移動は入っていません。`Blow` も上下の動きだけなので、後ろへ飛ばす分はゲームの側で動かします。
- `Rise` は体が `Y = 0` より下にある所から始まります。地面が透けない場所で使ってください。

## 骨

GRAVIS・KAGERO・街の人と同じ名前と向き（`Hips`・`Spine`・`Chest`・`Helmet`・`ArmL` など）に、口を動かす `Jaw` を足した17本です。`R` は `+X` 側です。指の骨はありません。

## 作り直し方（Blender 5.3 で確認）

形の道具に `town/blender/body_kit.py` を使うため、リポジトリのルートで実行してください。

```bash
blender -b --factory-startup --python zombies/blender/build_zombies.py
blender -b --factory-startup --python zombies/blender/make_showcase.py   # 紹介画像と zombies.blend
```

| ファイル（`blender/`） | 変えられるもの |
| :--- | :--- |
| `zombie_looks.py` | 体つき・服・肌の色・血のしみ・猫背や歩はばの個性 |
| `zombie_body.py` | 顔・手・髪の形 |
| `zombie_motion.py` | 動き |
