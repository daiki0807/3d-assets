# GRAVIS 05

[操作版](https://city-building-assets.vercel.app/gravis/) ｜ [音付き動画](https://city-building-assets.vercel.app/gravis/GRAVIS-05.mp4) ｜ [モデルと動作](Gravis.glb)

ボタンまたは数字キーで動作を切り替えます。ドラッグで回転、ホイールで拡大縮小できます。音は初期状態でオフです。「音 OFF」を押すと効果音が有効になります。

- 1 待機、2 歩く、3 走る、4 ジャンプ、5 空中静止、6 高速飛行
- 7 重力操作、8 衝撃波、9 超高速ダッシュ、0 ヒーロー着地

## 編集

ブラウザの演出と音は操作版に含まれています。GLBにはキャラクターと動作を収録しています。配信ファイルはビルド済みです。編集後はこのディレクトリから次のコマンドで再作成できます。

```sh
cd src
npm install --no-save --package-lock=false three@0.170.0 esbuild@0.28.2
python3 pack.py
```

付属のWAVを作り直す場合のみ、NumPyが使える環境でビルド前に `python3 sounds.py` を実行します。
