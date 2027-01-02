# KAGERO 無双 ｜ 炎刃の効果音

## 外部音源

以下はすべて 2027-01-01 取得、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。配布物に付属するライセンスを確認。作者の収録・加工方法は未確認のため、実録とは断定せず、既存の音声ファイルと今回のプログラム合成を区別した。

|作品（原配布ページ）|作者|ファイル名・取得先|ライセンス|用途|
|---|---|---|---|---|
|[RPG Audio](https://kenney.nl/assets/rpg-audio)|Kenney Vleugels|[knifeSlice.ogg][r]|[CC0 1.0][rl]|風切り、回転、通常・重い命中|
|[RPG Audio](https://kenney.nl/assets/rpg-audio)|Kenney Vleugels|[knifeSlice2.ogg][r]|[CC0 1.0][rl]|通常・重い命中、ボスの大太刀|
|[RPG Audio](https://kenney.nl/assets/rpg-audio)|Kenney Vleugels|[cloth1.ogg][r]|[CC0 1.0][rl]|回避|
|[Impact Sounds](https://kenney.nl/assets/impact-sounds)|Kenney|[impactMetal_light_000.ogg][i]|[CC0 1.0][il]|回避、被ダメージ、大型の構えと大振り、ボスが崩れ落ちる音|
|[Impact Sounds](https://kenney.nl/assets/impact-sounds)|Kenney|[impactPunch_medium_001.ogg][i]|[CC0 1.0][il]|通常・重い命中|
|[Impact Sounds](https://kenney.nl/assets/impact-sounds)|Kenney|[impactPunch_heavy_000.ogg][i]|[CC0 1.0][il]|重い命中、大型の構えと大振り、ボスが崩れ落ちる音|
|[Impact Sounds](https://kenney.nl/assets/impact-sounds)|Kenney|[impactPlate_heavy_000.ogg][i]|[CC0 1.0][il]|着地、被ダメージ、大型の構えと大振り、ボスが崩れ落ちる音|

[r]: https://github.com/GeorgeQLe/assets-sfx-combat/tree/9662dc1bed3b06ae753045915f9accfac044c7ce/assets/kenney/rpg-audio/Audio
[i]: https://github.com/GeorgeQLe/assets-sfx-combat/tree/9662dc1bed3b06ae753045915f9accfac044c7ce/assets/kenney/impact-sounds/Audio
[rl]: https://github.com/GeorgeQLe/assets-sfx-combat/blob/9662dc1bed3b06ae753045915f9accfac044c7ce/LICENSES/kenney-rpg-audio-license.txt
[il]: https://github.com/GeorgeQLe/assets-sfx-combat/blob/9662dc1bed3b06ae753045915f9accfac044c7ce/LICENSES/kenney-impact-sounds-license.txt

### ボスを倒したあとの曲（felled.mp3・triumph.mp3）

2027-01-02 取得、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。楽器を1音ずつ録音した素材。曲と編集は自作。

|作品（原配布ページ）|作者|取得先|ライセンス|使った楽器|
|---|---|---|---|---|
|[VSCO 2: Community Edition](https://versilian-studios.com/vsco-community/)|Versilian Studios（Sam Gossner）、Ivy Audio（Simon Dalzell）|[固定コミット][v]|[CC0 1.0][vl]|トランペット、ホルン、トロンボーン、チューバ、バイオリン、ビオラ、チェロ、コントラバス、ハープ、ティンパニ、大太鼓、銅鑼、シンバル|

使ったファイルの名前は `make_music.py` の `KIT` と `HITS` にある。

[v]: https://github.com/sgossner/VSCO-2-CE/tree/52ceb8232052f43e60090dbdccc6eff7d0252ac2
[vl]: https://github.com/sgossner/VSCO-2-CE/blob/52ceb8232052f43e60090dbdccc6eff7d0252ac2/LICENSE

## 自作した音

- 風切りと回転では刃の素材に、移動する風の音、炎と低いうなりを合成。
- 命中では刃と打撃の素材に、音程が下がる金属音、低音、短い破裂音、炎と火の粉を合成。hit_1 は試聴で選ばれた改訂版 C と同一。
- ためは炎、共鳴、跳躍をすべて合成。着地は金属板の音を低く加工し、衝撃、火柱、低い残響を合成。
- 回避は布と金属に風を追加。被ダメージは金属に鈍い低音を追加。
- 突進斬り・打ち上げ・空中斬りは刃の素材に、風と炎を合成。道の炎と、敵の飛びかかりのうなりは合成（飛ぶ瞬間だけ布の素材）。この5音はあとから足したもので、先の18音のファイルは変えていない。
- 大型の構え2音・崩し・大振りの地面は金属板、打撃、軽い金属の素材を低く加工し、低音や土と石の音を合成。大振りのうなりはすべて合成。この5音もあとから足した。
- ボス（骸大将）の前ぶれの太鼓と鐘、咆哮、鬼火の波はすべて合成。大太刀の振り2音は刃の素材に風と炎、崩れ落ちる音は金属板・軽い金属・打撃の素材に低音を合成。この6音もあとから足した。
- 達成と力つきたときの太鼓、鐘、下降音はすべて合成。旧合成音はゲームの従来の Web Audio 処理を使用。
- editor/layers.mp3 は試聴画面の素材配分用。上記の音を分けたもので、ゲームは取得しない。各音を3成分に分け、2成分を連結して保存し、残りを完成音との差分で求める。初期値では完成音を直接再生する。

### ゲームで鳴らす音（rich/ の88個）

2027-01-02 に作った。銃の撃つ音（pistol・rifle・shotgun）は、合成の銃声に本物の重機関銃の録音の胴を重ねたもの。ほかに新しい外部音源は使っていない。

| ファイル | 元の録音（1本から必要な所だけ切り出し、左右なしの mp3 にした） |
|:---|:---|
| rec_light.mp3 | AUTOMATIC/GUNAuto_Tommy gun busts; machine gun_CS_USC.wav |
| rec_heavy.mp3 | AUTOMATIC/GUNAuto_Large machine gun_CS_USC.wav |
| rec_pistol.mp3 | PISTOL/GUNPis_Big optical gun shot; close_CS_USC.wav |
| rec_shotgun.mp3 | SHOTGUN/GUNShotg_Gun Shot; very big_CS_USC.wav |

入手元は Internet Archive の [SSE Library: GUNS](https://archive.org/details/SSE_Library_GUNS)（USC Optical Sound Effects Library、南カリフォルニア大学の映画用効果音）、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)、2027-01-02 取得。

- `make_shots.py`: 銃を撃つ音（rifle・pistol・shotgun）。合成の銃声（base/）に、上の rec_heavy.mp3 の胴を重ねた。Codex が作成。ほかの rec_ の3つは、今は使っていない。
- `make_hits.py`: 弾が当たった音（flesh・maul）と、大型の構えにはじかれた音（guard）。すべて合成。Codex が作成。
- `make_fists.py`: 拳と体術の命中（fist）、拳を振る音（punch）、大型の構えが崩れる音（breach）。すべて合成。Codex が作成。
- `make_guns.py`: 刀の命中、爆発、光線、噴射、弓、力つきた音、てき弾の発射、銃の切りかえ。hit・heavy・lose には、このフォルダの同じ名前の音（上の表の CC0 素材が元）を重ねた。
- `make_joys.py`: 当たった音に重ねる爽快感の音（zip・zoom・rush）。すべて合成。Claude が作成。
- `make_field.py`: 刀の振り、敵とボス、技、札、土蜘蛛。合成が中心で、刀・鎧・地面などには、このフォルダの音を遅くして重ねた。Codex が作成。

もとの音（このフォルダと base/ の mp3）は、rich/ を作る素材と試聴ページのために残してある。消すと rich/ を作り直せない。

## 作り直す

rich/ は numpy と FFmpeg だけで作れる。名前を付けると、その音だけ作り直す。

```sh
python3 make_shots.py
python3 make_hits.py
python3 make_fists.py
python3 make_guns.py
python3 make_joys.py
python3 make_field.py
```

下は、もとの音の作り直し方。


Python 3、curl、FFmpeg（libmp3lame 対応）を用意し、このディレクトリで実行。外部音源は上記の固定コミットから一時取得する。

```sh
python3 -m pip install numpy scipy pyloudnorm
python3 make_sounds.py
```

ボスを倒したあとの曲だけは、別に `python3 make_music.py` で作る（録音を約150MB一時取得する）。win.mp3 は、曲を読みこめなかったときに鳴らす。

出力は順に名前、サンプル数、バイト数、末尾に0.2秒の無音を加えたLUFS、−40 dBFSを最初に超える時刻（ms）、4倍補間ピーク（dB）、10msごとの実効値が最大の区間の中央（ms）。完成音34本と試聴用の成分データを生成する。

試聴はリポジトリ直下で `python3 -m http.server 8000 --bind 127.0.0.1` を実行し、[試聴ページ](http://127.0.0.1:8000/musou/sounds/preview.html) を開く。設定はブラウザに保存でき、JSON で移せる。変更前はゲームの初期設定。三連斬りの間隔は hero.js の MOVES に基づき、(chain − from) ÷ rate で計算。命中つきの停止時間はフレーム境界での丸めを除いた近似。

書き出した設定を使う場合は `python3 make_sounds.py kagero.json` で adjusted/ に試聴用の34本を生成する。元のファイルは変更しない。素材配分、音ごとの音量・速度・音色・時間を反映する。再生時のばらつき、全体音量、連打制限、試聴条件は焼き込まない。ブラウザのフィルターとFFmpegの差や長さの調整により試聴結果とわずかに異なる。頭の無音やピークが規格外の設定はエラーにする。
