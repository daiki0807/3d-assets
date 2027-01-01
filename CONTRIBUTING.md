# ゾンビゲームを一緒に作る人へ

「KAGERO 無双・HAYATE 無双」を一緒に作るための説明です。プログラムやGitHubがはじめての人向けに書いています。

まず遊んでみてください: https://city-building-assets.vercel.app/musou/ （流血の表現があります）

**こわす心配はいりません。** あなたが直したものは、いったん「提案」として届きます。持ち主（daiki0807）が遊んで確かめてから、本物のゲームに入ります。

## 参加のしかたは3段階

| 段階 | すること | 必要なもの |
| :--- | :--- | :--- |
| 1. アイデアを送る | 遊んで、気づいたことやほしい技を書く | GitHubのアカウント |
| 2. 数字を変える | 敵の体力や速さを、ブラウザだけで直す | 同じ |
| 3. パソコンで作る | 新しい技や敵を作る | アカウントと、パソコンの準備 |

1から始めて、慣れたら次へ進むのがおすすめです。GitHubのアカウントは https://github.com/signup で作れます（無料・13歳以上）。アカウント名は公開されるので、本名は使わないでください。

## 1. アイデアを送る

1. [Issue（アイデアや不具合の掲示板）](https://github.com/daiki0807/3d-assets/issues/new)を開きます。
2. 題名の最初に「無双:」と付けて、内容を書きます。

不具合のときは、次の3つがあると直しやすくなります。

- 何をしたら起きたか（例: HAYATEで跳んだ直後に回避を押した）
- どうなったか
- 使った機械（例: iPad、WindowsのChrome）

## 2. 数字を変えてみる

例として、歩くゾンビの体力を2から4にします。

1. [musou/js/horde.js](https://github.com/daiki0807/3d-assets/blob/main/musou/js/horde.js) を開きます。
2. 右上のえんぴつのマークを押します。「Fork this repository」と出たら押します。自分用の写しが作られるだけで、本物は変わりません。
3. `walker: { hp: 2,` の `2` を `4` に変えます。**変えるのは数字だけ**です。`,` や `:` を消すと動かなくなります。
4. 「Commit changes...」を押し、何を変えたかを書きます（例: 歩くゾンビの体力を4にする）。「Propose changes」を押します。
5. 「Create pull request」を押し、**なぜ変えたか**も書いて、もう一度「Create pull request」を押します。

これで提案（プルリクエスト）が届きます。持ち主が許可すると、変えたあとのゲームで遊べる確認用のリンクが、提案のページに出ます。

### 変えやすい数字

| 変えたいもの | ファイル | 探す言葉 | 意味 |
| :--- | :--- | :--- | :--- |
| ゾンビの強さ | `musou/js/horde.js` | `KINDS` | `hp` 体力、`speed` 速さ、`power` 攻撃力、`share` 出てくる割合 |
| 主人公の技 | `musou/js/heroes.js` | `KAGERO` `HAYATE` | `power` 威力、`reach` 届く距離、`push` ふき飛ばし |
| ボスの強さ | `musou/js/boss.js` | `BOSS` | `hp` 体力、`poise` 体勢、`down` ひざをつく秒数 |
| 難しさ | `musou/js/main.js` | `LEVELS` | `hurt` 受ける傷の倍率、`most` いちどに襲ってくる数 |

ゾンビの種類は、`walker` が歩く、`runner` が走る、`drifter` がふらつく、`brute` が大型です。

## 3. パソコンで作る

準備するもの

- [GitHub Desktop](https://desktop.github.com/)（ファイルを取ってきて、送る道具）
- [Visual Studio Code](https://code.visualstudio.com/)（プログラムを書く道具）
- [Python 3](https://www.python.org/downloads/)（自分のパソコンでゲームを動かすため）
- [Blender](https://www.blender.org/)（キャラの形や動きを直すときだけ）

手順

1. GitHub Desktop で `daiki0807/3d-assets` を Clone します。3Dの素材が入っていて容量が大きい（1GB以上）ので、Wi-Fiで行ってください。
2. 「Branch」→「New branch」で、作業用の枝を作ります。名前は英語で短く（例: `new-zombie`）。
3. 取ってきたフォルダでターミナルを開き、次を実行します。Windowsで動かないときは `python3` を `python` に変えます。

   ```bash
   python3 -m http.server 8000
   ```

4. ブラウザで http://localhost:8000/musou/ を開きます。ファイルを直したら、ページを読み込み直すと反映されます。
5. できたら Commit → Publish branch（または Push）→ Create Pull Request の順に押します。写しを作るか聞かれたら「Fork this repository」を選びます。

ファイルごとの役割は [musou/README.md](musou/README.md) にあります。

## みんなの約束

- **作り始める前に、Issueで「これをやります」と書く。** 同じ所を2人で直すと、あとで合わせるのが大変です。とくに `musou/js/main.js` はぶつかりやすいので、必ず書いてください。
- **`.blend` ファイルは1人ずつ直す。** Blenderのファイルは、2人の変更を1つに合わせられません。
- **1つの提案では、1つのことだけ変える。**
- **送る前に遊ぶ。** KAGEROとHAYATEの両方で、始めてから敵を倒すところまで確かめます（2の方法なら、確認用のリンクで見ます）。
- **人の作品を勝手に入れない。** 音・絵・モデルは、自分で作ったものか、使ってよいと確かめたものだけにします。もらった場所とライセンスを提案に書いてください。
- **個人情報を書かない。** ここに書いたことは、世界中の人が見られます。本名、学校名、連絡先、顔写真は入れないでください。

困ったら、途中のままでもIssueで聞いてください。
