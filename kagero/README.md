# KAGERO

深い赤と黒の装甲に金の縁どりを合わせた、刃が光る刀を持つ鎧武者のヒーローです。金の前立て、三段の肩当てとしころ、胸の光る核、草ずり、腰のさやが目印です。設定画（正面・横・背面・斜め前）を出発点に、体格と鎧を強くし、Blender のスクリプトで形を作っています。

![4方向から](blender/kagero_showcase.png)

| 項目 | 内容 |
| :--- | :--- |
| モデル | `Kagero.glb`（glTF 2.0・約8.2MB） |
| 大きさ | `1 unit = 1 m`、身長 約1.9m、足元が `Y = 0`、`+Z` が正面 |
| 三角形数 | 約194,000 |
| 骨 | GRAVIS と同じ名前の骨に、腰布用の `SashL0〜4`・`SashR0〜4` と、左手で柄をにぎるための指の節（`FingerR0b` など・`ThumbR`）を追加 |
| 刀 | 本人の右手（骨の名前は `HandL`）に固定。`R` の骨は `+X` 側で、本人の左手にあたる |

## 動き（17種）

| GLBの中の名前 | 内容 |
| :--- | :--- |
| `Stance` | 設定画の立ち姿（KAGERO 専用） |
| `Slash` | 斬る。両手で右の袈裟斬り → 左の袈裟斬り → 残心 → 立ち姿（KAGERO 専用） |
| `SpinSlash` | 回転斬り。脇構えで沈み、ふみこみながら左へ1回転してなぎ払う。`Slash` の2太刀目の終わりから始まる（KAGERO 専用） |
| `DashSlash` | 突進斬り。脇構えで低く沈み、横一文字に斬りながら5.6m駆けぬける。0.40秒で着地してすべる（KAGERO 専用） |
| `RisingSlash` | 打ち上げ斬り。深く沈み、下から上へ斬り上げながら約1.8m跳ぶ。1.14秒で着地（KAGERO 専用） |
| `AirSlash` | 空中斬り。打ち上げの頂点から始まり、空中で1回転して横に斬り、縦に斬り下ろして0.62秒で着地する（KAGERO 専用） |
| `HelmSplit` | 必殺技「業火・兜割り」。上段でためて跳び上がり、落ちる勢いで地面へたたきつける。1.50秒で着地（KAGERO 専用） |
| `Run` | 走る。深く前に倒れ、刀を右うしろへ流す。秒速6.2mで進めると足がすべらない（KAGERO 専用） |
| `Idle` / `Walk` / `Jump` / `Hover` / `Flight` | かまえ / 歩く / ジャンプ / 空中静止 / 飛ぶ |
| `Gravity` / `Shockwave` / `Dash` / `HeroLanding` | 刀をかかげる / 踏みこむ / 突進 / 着地 |

`Stance`・`Slash`・`SpinSlash`・`DashSlash`・`RisingSlash`・`AirSlash`・`HelmSplit`・`Run` のほかは GRAVIS の動きを受けつぎ、刀が急に跳ねないよう上半身の動きをならしています。刀が地面や体に当たるコマは、書き出すときに手首の角度を自動で直します。腰布の揺れも、書き出すときに計算して動きに入れます。

## 刀の炎

見るページでは、`斬る` ・`回転斬り`・`突進斬り`・`打ち上げ斬り`・`空中斬り`・`必殺技` のあいだ刀が燃えます。「炎」ボタンを押すと、ほかの動きでも燃え続けます。炎は GLB には入っておらず、[`flame.js`](flame.js)（three.js 用）がその場で描きます。

```js
import { createFlame } from './flame.js';
const flame = createFlame(scene, hero);   // hero は Kagero.glb の gltf.scene
flame.burn = true;                        // 火をつける（false で消える）
flame.update(dt, camera);                 // 毎フレーム、動きを進めたあとに呼ぶ
```

刀先の速さを見て、速く振ったときだけ、軌道の炎・前へ飛ぶ斬撃・地面を走る火柱・火の粉が自動で出ます。

`flame.ring = true` のあいだに斬り終わると、斬撃が前ではなく四方へ輪になって広がります。`flame.cut = false` にすると、刀が速く動いても斬撃を出しません（ゲームで、技を出していないとき用）。`flame.erupt(中心, 半径, 本数)` は、地面から輪の形に火柱を噴き上げます。`flame.charge`（0〜1。もっと大きくもできる）で刀の炎をふくらませられます。`flame.shock` は斬った直後に1になり、すぐ0へ減るので、画面のゆれなどに使えます。見るページでは、端末の「視差効果を減らす」設定がオンのとき、画面をゆらしません。

## 斬る動きの手本

`Slash` は、次の資料にある体の使い方と数字を目標にして作っています。映像から写し取ったものではありません。

| 手本 | この動き |
| :--- | :--- |
| 熟練者は手が最高で秒速およそ8〜10m、重心が秒速およそ2mで動く。序破急で速くなる [1] | 手 秒速約9.5m、腰 秒速約2.3m |
| 刀の進む向きと刃の向きをそろえる（刃筋）[2][3] | 斬り下ろす間、刀を1枚の平面の中で回す |
| 当てて止めず、斬り下ろす [2] | 腰の横まで斬り抜く |
| 肩と腰をそろえる [3] | 腰と胸をほぼ同じ向きに回す |
| 一流選手は、振りかぶりで左手首を素早くたたみ、斬る場面で両肩と右手首を素早く伸ばす [4] | 手が先に下り、刀が遅れて走る。肩の骨も前へ伸ばす |
| 小指側を軽く締めると、剣先が速く、鋭く動く [5] | 斬り終わりを短い時間で止める |

1. Choi ほか「Motion Analysis of Iaido Skill by Using Motion Data」 https://ojs.ub.uni-konstanz.de/cpa/article/view/2008
2. 吉村・松田・松田「日本刀と剣道」（東海大学） https://www.u-tokai.ac.jp/uploads/sites/18/2023/04/36a965839e51d70faa5a2c31136a2c53.pdf
3. Rakushinkan「Hasuji」 https://sites.google.com/site/rakushinkan/blog/article-on-hasuji
4. 三宅・加賀「剣道一流競技者の面打撃動作分析」（要旨のみ参照） https://www.jstage.jst.go.jp/article/budo1968/36/2/36_51/_article/-char/ja
5. Kasamura Koji「Tenouchi and sharpness of strikes」（公開部分のみ参照） https://kendojidai.com/2022/08/29/tenouchi-and-sharpness-of-strikeskasamura-koji/

力は、後ろ足の蹴り → 腰 → 胸 → 腕 → 刀の順に少しずつ遅らせています。この順番と秒数は計測値ではなく、作り手が決めたものです。[4][5] は剣道（竹刀）の話です。

[1] は、まっすぐ斬り下ろす動きを木刀で測った値です。袈裟斬りの実測値は見つからなかったため、目安として使っています。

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
- `blender/spin.py`：回転斬り。体の回転・刀・軸足の移りかわりの表。姿勢は作り手が決めたもので、計測値ではない
- `blender/dash.py`：突進斬りの表。組み立ては `spin.py` と共通
- `blender/rise.py`：打ち上げ斬りと空中斬りの表。足は腰から見た位置で書く。組み立ては `spin.py` と共通
- `blender/helmsplit.py`：必殺技の表。組み立ては `spin.py` と共通
- `blender/run.py`：走る。足の運びと左手の表、前への倒れ方
- `blender/make_showcase.py`：元ファイル `kagero.blend` と紹介画像。`kagero.blend` を手で直しても、もう一度実行すると上書きされます
