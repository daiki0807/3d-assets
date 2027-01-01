# HAYATE

白と青緑の装甲に片マントをかけた、光る弦の弓を使う斥候のヒーローです。V字に光る目、耳から後ろへのびる羽根、フード付きのえり、左肩の片マント、腰のポーチが目印です。設定画（正面・横・背面・斜め前）をもとに、Blender のスクリプトで形を作っています。

![4方向から](blender/hayate_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Hayate.glb`（glTF 2.0・約8.6MB） |
| 大きさ | `1 unit = 1 m`、身長 約1.9m、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約201,000 |
| 骨 | GRAVIS と同じ名前の骨に、弓（`BowU`・`BowD`・`BowString`）、矢（`Arrow`）、片マント（`Cape00`〜`Cape63`）、右の肩当て（`PadL`）、右手の指の節（`FingerL0b` など・`ThumbL`）を追加。全部で70本 |
| 弓 | 本人の左手（骨の名前は `HandR`）に固定。`R` の骨は `+X` 側で、本人の左手にあたる |

設定画は、正面・背面・斜め前では弓を左手に、横からの絵だけ右手に持っています。数の多い左手に合わせました。

## 動き（15種）

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` | 設定画の立ち姿（HAYATE 専用） |
| `Shoot` | 弓を射る。つがえる → 引きしぼる → 1.45秒で放つ → 残心 → 立ち姿（HAYATE 専用） |
| `Leap` | 跳び上がる。沈んで、弓を振り上げながら約2.1m跳び、1.08秒で着地（HAYATE 専用） |
| `AirShot` | 空中から射る。`Leap` の0.6秒の高さから始まり、ななめ下へ0.34秒で放って、0.72秒で着地（HAYATE 専用） |
| `SkyShot` | 天へ射る。のけぞって高く引きしぼり、1.40秒で放つ（HAYATE 専用） |
| `Run` | 走る。秒速6.2mで進めると足がすべらない。体と足の動きは KAGERO の走りと同じ |
| `Idle` / `Walk` / `Jump` / `Hover` / `Flight` | かまえ / 歩く / ジャンプ / 空中静止 / 飛ぶ |
| `Gravity` / `Shockwave` / `Dash` / `HeroLanding` | 弓をかかげる / 踏みこむ / 突進 / 着地 |

最後の2行は GRAVIS の動きを受けついでいます。弓が体や地面に当たるコマは、書き出すときに手首の角度を自動で直します（`Shoot`・`AirShot`・`SkyShot` は、矢の向きがずれるので直しません。`SkyShot` と `Leap` には、弓が体を2cmほどかすめるコマが3つずつあります）。片マントの揺れも、書き出すときに計算して動きに入れます。

### 弓と矢

- 弓のしなり、弦の伸び、光の矢は `Shoot`・`AirShot`・`SkyShot` の中に入っているので、GLB だけで再生できます。
- 矢は `Arrow` の骨の大きさで出し入れします。ふだんは 0.001 倍で見えず、つがえるときに現れ、放つと秒速42mで正面へ飛び、0.36秒後に消えます。
- ゲームで矢を別に飛ばすときは、1.45秒に `Arrow` の位置と向きを読み取り、`Arrow` の動き（`translation`・`rotation`・`scale`）を外してください。
- 見るページで矢のあとに引く光のすじは、GLB には入っていません（`index.html` が描きます）。

弓を引く秒数や矢の速さは、見ばえで決めた値です。計測値ではありません。

## ゲームで使う

[ゾンビのゲーム](../musou/) で、主人公に HAYATE を選べます（`musou/?hero=hayate` で開くと、はじめから選ばれています）。

## 見る

リポジトリの一番上で `python3 -m http.server 8080` を実行し、http://localhost:8080/hayate/ を開きます。

## 直す（Blender 5.3 で確認）

リポジトリの一番上で実行します。1つめは `gravis/Gravis.glb` と、`gravis/blender/`・`kagero/blender/` の道具を使います。

```bash
blender -b --factory-startup --python hayate/blender/build_hayate.py
blender -b --factory-startup --python hayate/blender/make_showcase.py
```

- `blender/build_hayate.py`：装甲・頭・手・弓・えり・片マントの形
- `blender/hayate_materials.py`：色と質感
- `blender/hayate_rig.py`：骨・立ち姿・弓の当たりよけ・片マントの揺れ・書き出し
- `blender/shoot.py`：弓を射る動き
- `blender/game_moves.py`：ゲームで使う動き（跳び上がる・空中から射る・天へ射る・走る）
- `blender/make_showcase.py`：元ファイル `hayate.blend` と紹介画像。`hayate.blend` を手で直しても、もう一度実行すると上書きされます
