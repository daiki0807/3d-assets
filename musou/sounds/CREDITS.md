# KAGERO 無双　命中音の試作

取得日 2027-01-01。以下はすべて [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。配布先のライセンス文書を確認。原作者の収音方法は未確認のため、外部音源と自作合成を区別して記載する。

| 使用ファイル | 作品・作者 | 取得先・許諾 | 使用案 |
|---|---|---|---|
| knifeSlice.ogg | [RPG Audio](https://kenney.nl/assets/rpg-audio) / Kenney Vleugels | [配布][r]・[CC0][rl] | ABC |
| knifeSlice2.ogg | RPG Audio / Kenney Vleugels | [配布][r]・[CC0][rl] | ABC |
| impactMetal_light_000.ogg | [Impact Sounds](https://kenney.nl/assets/impact-sounds) / Kenney | [配布][i]・[CC0][il] | ABC |
| impactPunch_medium_001.ogg | Impact Sounds / Kenney | [配布][i]・[CC0][il] | ABC |
| impactPunch_heavy_000.ogg | Impact Sounds / Kenney | [配布][i]・[CC0][il] | B |

[r]: https://github.com/GeorgeQLe/assets-sfx-combat/tree/9662dc1bed3b06ae753045915f9accfac044c7ce/assets/kenney/rpg-audio/Audio
[i]: https://github.com/GeorgeQLe/assets-sfx-combat/tree/9662dc1bed3b06ae753045915f9accfac044c7ce/assets/kenney/impact-sounds/Audio
[rl]: https://github.com/GeorgeQLe/assets-sfx-combat/blob/9662dc1bed3b06ae753045915f9accfac044c7ce/LICENSES/kenney-rpg-audio-license.txt
[il]: https://github.com/GeorgeQLe/assets-sfx-combat/blob/9662dc1bed3b06ae753045915f9accfac044c7ce/LICENSES/kenney-impact-sounds-license.txt

改訂版では全案に刃が抜ける音を追加。knifeSlice2 は初版では B・C のみ、impactMetal_light_000 は改訂版では A・B のみ。first_a〜c は初版（再生成には ce9b718 の make_hits.py を使用）。hit_a〜c は改訂版。

合成部分は全案の下降する低音と短い破裂音、Aの金属の余韻、Cの炎と火の粉。試聴ページの「現行」はゲームの sound.js の合成音。

## 再生成

Python 3、curl、FFmpeg（libmp3lame 対応）を用意し、このディレクトリで以下を実行。外部素材を指定コミットから一時取得し、試作3ファイルを再生成する。

```sh
python3 -m pip install numpy scipy pyloudnorm
python3 make_hits.py
```

表示は案名、サンプル数、バイト数、末尾に0.2秒の無音を加えたLUFS、−40 dBFSを最初に超える時刻（ms）、4倍補間ピーク（dB）。試作品はゲームに未接続。

試聴はリポジトリ直下で python3 -m http.server 8000 --bind 127.0.0.1 を実行し、http://127.0.0.1:8000/musou/sounds/trial.html を開く。WebKitで発生する約12msの先頭の空白は、試作MP3をデコードした後に補正する。
