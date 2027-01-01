# ゾンビゲーム（KAGERO 無双・HAYATE 無双）の共同開発

このファイルは Claude Code が自動で読む案内です。人が読む説明は [CONTRIBUTING.md](CONTRIBUTING.md)、ゲームの仕様と調整する場所の正本は [musou/README.md](musou/README.md) です。**ゲームを直す前に musou/README.md を必ず読んでください。**

このリポジトリには、ゲームのほかに3Dの素材集と街（`city/`・`town/` など）も入っています。そちらを直すときは、そのフォルダの README.md に従います。

## 相手に合わせる

- 持ち主は `daiki0807`。`gh api user --jq .login` で、いま使っている人を確かめられます。持ち主なら本人の指示を優先し、下の「参加者の進め方」は当てはめません。
- 参加者は、プログラムもGitHubもはじめてのことがあります。日本語で、専門用語には短い説明をつけて話してください。gitの操作は代わりに行い、何をしたかを一言で伝えます。
- 「強くしたい」のようなあいまいな依頼は、どの数字をどう変えるかを具体的に示してから直します。

## 参加者の進め方

参加者には書きこみの権限がありません。自分の写し（フォーク）に送り、プルリクエスト（取り込みのお願い）を出します。

1. **始める前**: 最新にして、ほかの人の作業と重ならないか見ます。元のリポジトリは、フォークを作る前は `origin`、作ったあとは `upstream` です（`git remote -v` で確かめる）。

   ```bash
   git fetch origin
   gh issue list --repo daiki0807/3d-assets
   gh pr list --repo daiki0807/3d-assets
   ```

2. **枝を作る**: 元のリポジトリの最新の main から作ります。`main` では作業しません。例: `git switch -c new-zombie origin/main`（フォークを作ったあとは `upstream/main`。1の `git fetch` も `upstream` にする）
3. **直して、遊んで確かめる**: 下の「確かめ方」を行います。
4. **送る**: 本人に変更の内容を見せ、送ってよいか聞いてから行います。初回だけフォークを作ります。

   ```bash
   gh repo fork --remote
   git push -u origin new-zombie
   gh pr create --repo daiki0807/3d-assets
   ```

   プルリクエストには、変えたこと・その理由・確かめたこと・確かめていないことを書きます。

main に入ると、そのまま https://city-building-assets.vercel.app/musou/ に公開されます。入れるかどうかは持ち主が決めます。

## 動かし方

リポジトリの一番上で動かします。ビルドや `npm install` は不要です。Three.js 0.170.0 をインターネットから読むので、通信が必要です。

```bash
python3 -m http.server 8000
```

`http://localhost:8000/musou/` を開きます。`?hero=hayate` を付けると HAYATE が選ばれます。Windowsで `python3` がなければ `python` を使います。HTMLファイルを直接開いても動きません。

## ファイルの役割

| ファイル | 役割 |
| :--- | :--- |
| `musou/js/main.js` | 進行、当たり判定、カメラ、背景、難しさ（`LEVELS`） |
| `musou/js/heroes.js` | 主人公ごとの技の数値と画面の言葉 |
| `musou/js/hero.js` | 移動・回避・技の進み方 |
| `musou/js/bow.js` | HAYATE の矢 |
| `musou/js/horde.js` | ゾンビの種類（`KINDS`）と動き |
| `musou/js/boss.js` | ボス「骸大将」（`BOSS`・`ACTS`） |
| `musou/js/effects.js` `sound.js` `input.js` | 火花と灰、効果音、入力 |
| `kagero/flame.js` | 刀の炎（ボスの鬼火にも使う） |
| `kagero/` `hayate/` `zombies/` | キャラのモデル（`.glb`）と、Blender で作るスクリプト |

ゲームは `nature/models/` の木・岩・草も使います。`flame.js` やモデルを変えると、キャラを見るページ（`kagero/index.html` など）にも影響します。

## 確かめ方

自動テストはありません。ブラウザで次を確かめ、結果をそのまま伝えます。見ていないものを「確認済み」と書かないでください。

- KAGERO と HAYATE の両方で、始めてから敵を倒すところまで動く。
- ブラウザのコンソールにエラーが出ない。
- ボスに関わる変更なら、骸大将が出てから決着まで見る。
- 画面や操作を変えたら、スマホの幅（375px）でも見る。
- 敵や光を増やしたら、左下の「毎秒○枚」を、変える前と同じ条件で比べる。画面が隠れていると枚数が落ちるので、表示したまま測る。

ブラウザを操作できるときは、読み込みが終わったあとコンソールで `window.__game` を使えます。次は30秒分を一気に進め、止まらずに動くかを見る例です。

```js
const g = window.__game;
g.begin(false);                                   // true なら骸大将から始まる
for (let i = 0; i < 1800; i++) g.update(1 / 60);
({ phase: g.game.phase, ko: g.game.ko, hp: g.hero.hp });
```

何も操作しないので、途中で負けて `phase` が `lose` になることもあります。

## 守ること

- **頼まれた範囲だけ直す。** ついでの整形や書きかえはしません。1行が長いファイルが多く、整形すると他の人の変更とぶつかります。今の書き方に合わせてください。
- **`musou/js/main.js` はぶつかりやすい。** 新しい技・敵・効果は、できるだけ担当のファイルか新しいファイルに書き、main.js の変更は小さくします。
- **`.blend` と `.glb` は合体できない。** 直す前に、ほかの人が触っていないか Issue で確かめます。`.glb` はスクリプトから作り直すものなので、形を変えたらスクリプトも一緒に直します。
- **技や数値、操作を変えたら `musou/README.md` も直す。**
- **素材は、使ってよいと確かめたものだけ。** 音を足したら、入手元・作者・ライセンスを `musou/sounds/CREDITS.md` に書きます。
- **公開リポジトリです。** 本名、学校名、連絡先、顔写真、パスワード、APIキーを、ファイル・コミット・Issue に入れません。コミットのメールアドレスは GitHub の `users.noreply.github.com` のものを使います。
- `git push --force` や、ほかの人の変更を消す操作をしません。ぶつかったら、両方の内容を見せて本人に聞きます。

## 軽い取り方をしている場合

参加者は、ゲームに必要なフォルダだけを取っていることがあります（`git sparse-checkout list` で分かる）。ほかのフォルダがないのは故障ではありません。ゾンビのモデルを作り直すときは `town/blender/` も使うので、`git sparse-checkout add town` で足します。
