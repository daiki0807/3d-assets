# ゾンビゲームを一緒に作る人へ

「KAGERO 無双・HAYATE 無双」を一緒に作るための説明です。プログラムやGitHubがはじめての人向けに書いています。

まず遊んでみてください: https://city-building-assets.vercel.app/musou/ （流血の表現があります）

直したものの入り方は、招待されているかどうかで変わります。

- **招待された人**: 直したものを、自分で本物のゲームに入れられます。入れるとすぐ公開されるので、先に自分で遊んで確かめてください。もし動かなくなっても、履歴から前の状態に戻せます。
- **招待されていない人**: 直したものは、いったん「提案」として届きます。持ち主（daiki0807）が確かめてから、本物のゲームに入ります。

招待された人は、はじめに[招待のページ](https://github.com/daiki0807/3d-assets/invitations)を開いて承認してください。

## 参加のしかたは3段階

| 段階 | すること | 必要なもの |
| :--- | :--- | :--- |
| 1. アイデアを送る | 遊んで、気づいたことやほしい技を書く | GitHubのアカウント |
| 2. 数字を変える | 敵の体力や速さを、ブラウザだけで直す | 同じ |
| 3. Claude Codeと作る | AIに頼みながら、新しい技や敵を作る | アカウントと、Claude Code |

Claude Codeを使う人は、遊んでみたあと3から始めてかまいません。GitHubのアカウントは https://github.com/signup で作れます（無料・13歳以上）。アカウント名は公開されるので、本名は使わないでください。

## 1. アイデアを送る

1. [Issue（アイデアや不具合の掲示板）](https://github.com/daiki0807/3d-assets/issues/new)を開きます。
2. 題名の最初に「無双:」と付けて、内容を書きます。

不具合のときは、次の3つがあると直しやすくなります。

- 何をしたら起きたか（例: HAYATEで跳んだ直後に回避を押した）
- どうなったか
- 使った機械（例: iPad、WindowsのChrome）

## 2. 数字を変えてみる

これは、提案として送る方法です。招待された人の画面では「Fork this repository」が出ず、「Commit changes」で `main` を選ぶとすぐ公開されます。提案にしたいときは「Create a new branch」を選んでください。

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

## 3. Claude Codeと作る

AIの Claude Code に日本語で頼みながら作る方法です。このリポジトリには Claude Code 用の案内（[CLAUDE.md](CLAUDE.md)）が入っていて、ゲームのしくみ・確かめ方・約束を自動で読みます。

### はじめの1回

1. [Claude Code](https://code.claude.com/docs/ja/overview) を使えるようにします。有料プランなどが必要です。
2. 空のフォルダで Claude Code を開き、次の文をそのまま貼ります。

   ```text
   https://github.com/daiki0807/3d-assets のゾンビゲームを一緒に作ります。私はGitHubもプログラムもはじめてです。次の準備を、1つずつ説明しながら進めてください。
   1. git、GitHub CLI（gh）、Python 3 が入っているか確かめ、なければ入れ方を教える。
   2. gh のログインを手伝う（パスワードは私が自分で入れます）。
   3. コミット用のメールアドレスを、GitHubの users.noreply.github.com のものにする。
   4. 次の2つで、ゲームに必要な分だけを取ってくる。
      git clone --filter=blob:none --sparse https://github.com/daiki0807/3d-assets.git
      cd 3d-assets && git sparse-checkout set musou kagero hayate aether gravis kestrel axion zombies nature
   5. CLAUDE.md と musou/README.md を読み、ゲームをブラウザで動かして見せる。
   ```

3. 準備ができたら、**できた `3d-assets` フォルダで Claude Code を開き直します。** ここで開かないと、案内が自動で読まれません。

取ってくる量は約200MBです。街などの素材も全部取ると1GB以上になります。

### 2回目から

`3d-assets` フォルダで Claude Code を開いて、やりたいことを話します。

- 「最新にして、ほかの人が今なにを作っているか教えて」
- 「歩くゾンビを少し速くして、遊べるように動かして」
- 「できたので、先に変更を見せてから、本物のゲームに入れて」（招待されていない人は「提案を送って」）

Claude Code が「できました」と言っても、**送る前に自分で遊んで確かめてください。**

ファイルごとの役割は [musou/README.md](musou/README.md) にあります。キャラの形や動きを直すときだけ、[Blender](https://www.blender.org/) も使います。

## みんなの約束

- **作り始める前に、Issueで「これをやります」と書く。** 同じ所を2人で直すと、あとで合わせるのが大変です。とくに `musou/js/main.js` はぶつかりやすいので、必ず書いてください。
- **`.blend` ファイルは1人ずつ直す。** Blenderのファイルは、2人の変更を1つに合わせられません。
- **1回に送るのは、1つのことだけにする。** 困ったときに、そこだけ戻せます。
- **送る前に遊ぶ。** KAGEROとHAYATEの両方で、始めてから敵を倒すところまで確かめます（2の方法なら、確認用のリンクで見ます）。
- **人の作品を勝手に入れない。** 音・絵・モデルは、自分で作ったものか、使ってよいと確かめたものだけにします。もらった場所とライセンスを、送るときの説明に書いてください。
- **個人情報を書かない。** ここに書いたことは、世界中の人が見られます。本名、学校名、連絡先、顔写真は入れないでください。

困ったら、途中のままでもIssueで聞いてください。
