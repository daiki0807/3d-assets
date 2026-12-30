# itako-ritual-assets

東北イタコ向け「手持ち・祭具系3Dアセットパーツ」のプレビューおよび `.glb`（glTFバイナリ）書き出し用 Web アプリ（Three.js）。  
Unity / Blender へそのまま持ち込める `1 unit = 1 m` スケール・PBR マテリアル（`MeshStandardMaterial`）構成で作成しています。

## 収録パーツ（`1 unit = 1 m`）

| パーツ | ファイル名 | 原点 `(0, 0, 0)` | 実寸 `W × H × D` (m) |
| :--- | :--- | :--- | :--- |
| **御幣（ごへい）** | `itako_gohei.glb` | 持ち手の根元（下端） | `0.156 × 0.450 × 0.033` |
| **神楽鈴（簡易版）** | `itako_kagura_suzu.glb` | 持ち手の中心 | `0.126 × 0.334 × 0.129` |
| **狐面（きつねめん）** | `itako_kitsune_mask.glb` | 裏面の中心（`+Z` 正面） | `0.180 × 0.236 × 0.128` |
| **浮遊する霊火** | `itako_hitodama.glb` | 発光コア球の中心 | `0.138 × 0.271 × 0.150` |

## ファイル構成

```text
itako-ritual-assets/
├── index.html
├── style.css
└── js/
    ├── app.js             # Three.js ビューア・OrbitControls・グリッド/軸・GLTFExporter
    ├── materials.js       # 共通 PBR マテリアル & プロシージャルテクスチャ
    └── parts/
        ├── index.js       # パーツ定義レジストリ
        ├── gohei.js       # 御幣
        ├── kaguraSuzu.js  # 神楽鈴
        ├── kitsuneMask.js # 狐面
        └── hitodama.js    # 浮遊する霊火
```

## 起動方法

ビルド不要です。ローカル HTTP サーバで配信してブラウザで開いてください。

```bash
# Python 3
python3 -m http.server 8080

# または Node.js
npx serve .
```
