# 大津線 撮り鉄ゲーム

京阪大津線（石山坂本線・京津線）の撮影ゲーム。最初の撮影地は石山駅前踏切（京阪石山〜唐橋前）。

## 公開方法（GitHub Pages）
Settings → Pages → Branch を `main` / `(root)` にして保存すると、`index.html` が公開されます。

## 構成
- `index.html` … ゲーム本体（ダイヤは中に埋め込み済み）
- `data/timetable_full.json` … oud（大津線ダイヤ20221219）から変換した全駅の時刻
- `data/unyo.csv` … 運用番号と編成の対応表（「編成」列を自分で埋める）
- `textures/` … 編成ごとの塗装画像（今後追加）
- `map/` … Overpass Turbo で書き出した GeoJSON（今後追加）

## 仮置きの値
`index.html` 内の `const LAT=...,LON=...,BRG=...,CROSS=...` が、太陽の位置・線路の方位・踏切の位置です。実地図を読み込んだら直します。
