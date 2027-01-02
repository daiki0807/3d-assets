# ゾンビゲーム（KAGERO 無双・HAYATE 無双）の共同開発

このファイルは Claude Code が自動で読む案内です。人が読む説明は [CONTRIBUTING.md](CONTRIBUTING.md)、ゲームの仕様と調整する場所の正本は [musou/README.md](musou/README.md) です。**ゲームを直す前に musou/README.md を必ず読んでください。**

このリポジトリには、ゲームのほかに3Dの素材集と街（`city/`・`town/` など）も入っています。そちらを直すときは、そのフォルダの README.md に従います。

## 相手に合わせる

- 持ち主は `daiki0807`。`gh api user --jq .login` で、いま使っている人を確かめられます。持ち主なら本人の指示を優先し、下の「参加者の進め方」は当てはめません。
- 参加者は、プログラムもGitHubもはじめてのことがあります。日本語で、専門用語には短い説明をつけて話してください。gitの操作は代わりに行い、何をしたかを一言で伝えます。
- 「強くしたい」のようなあいまいな依頼は、どの数字をどう変えるかを具体的に示してから直します。

## 参加者の進め方

まず、書きこみの権限があるかを確かめます。`true` なら「招待された人」、`false` なら「招待されていない人」の進め方にします。招待されたはずなのに `false` のときは、届いた招待をまだ承認していないことがあります（https://github.com/daiki0807/3d-assets/invitations で承認できる）。

```bash
gh api repos/daiki0807/3d-assets --jq .permissions.push
```

### 招待された人（main に直接入れてよい）

1. **始める前**: 最新にして、ほかの人の作業と重ならないか見ます。

   ```bash
   git switch main
   git pull --no-rebase origin main
   git log --oneline -10
   gh issue list --repo daiki0807/3d-assets
   ```

2. **直して、遊んで確かめる**: 下の「確かめ方」を行います。**持ち主の確認なしで公開されるので、ここを省きません。**
3. **送る**: 本人に変更の内容を見せ、「公開中のゲームに反映してよいか」を聞いてから行います。`git add` には、直したファイルだけを指定します。

   ```bash
   git add 直したファイル
   git commit
   git pull --no-rebase origin main
   git push origin main
   ```

   取りこみで新しい変更が入ったら、送る前にもう一度ゲームを動かして確かめます。送るのを断られたら、もう一度 `git pull --no-rebase origin main` をしてから送ります。**ぶつかったら（conflict）、どちらも消さずに止まり、両方の内容を見せて本人に聞きます。**
4. **公開を確かめる**: 1〜2分待ってから、公開中のゲームを開いて動くか見ます。動かなくなっていたら、本人に伝え、`git revert` で前の状態に戻す変更を作って送ります。

大きな変更や、自信がない変更は、枝を作って `git push -u origin 枝の名前` で送り、`gh pr create` で持ち主に見てもらうこともできます。

### 招待されていない人（提案を送る）

自分の写し（フォーク）に送り、プルリクエスト（取り込みのお願い）を出します。入れるかどうかは持ち主が決めます。

1. 最新の main から枝を作ります。例: `git fetch origin` のあと `git switch -c new-zombie origin/main`（フォークを作ったあとは、どちらも `origin` を `upstream` にする）
2. 直して、遊んで確かめます。
3. 本人に変更の内容を見せ、送ってよいか聞いてから送ります。初回だけフォークを作ります。

   ```bash
   gh repo fork --remote
   git push -u origin new-zombie
   gh pr create --repo daiki0807/3d-assets
   ```

プルリクエストには、変えたこと・その理由・確かめたこと・確かめていないことを書きます。

**main に入ると、そのまま https://city-building-assets.vercel.app/musou/ に公開されます。**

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
| `musou/js/boss.js` `fury.js` | ボス「骸大将」（`BOSS`・`ACTS`）と、怒ったあとの「骸鬼」だけの技（`FURY`） |
| `musou/js/shrine.js` `masonry.js` `lanterns.js` | 戦う場所の神社、その部品と石・木の質感、壊すと爆発する灯ろう（`LANTERN`） |
| `musou/js/boons.js` | 強化の札（`BOONS`） |
| `musou/js/weaver.js` `jorogumo.js` `silk.js` | ステージ2のボス「絡新婦・土蜘蛛」の技・形・糸 |
| `musou/js/cavern.js` `brood.js` | ステージ2の場所「地の底の古寺」と、子蜘蛛 |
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
