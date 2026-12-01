# ものラジオ × Keshin2D PoC

myradio の番組形式に、Keshin2D のキャスター（クラゲちゃん）を組み合わせた
情報番組の試作（PoC）です。1 回分がブラウザで再生できます。

## 起動のしかた

```sh
./start.sh            # このフォルダを http://127.0.0.1:8899/ で配る
```

ブラウザで http://127.0.0.1:8899/ を開いて「▶ 再生」を押してください。
（`index.html` をファイルで直接開いても動きません。必ずサーバー経由で。）

## 何が本物で、何が仮か

| 部分 | 状態 |
|---|---|
| 台本（`episodes/2026-12-01-ja.json`） | **本物**。Anthropic の解釈可能性研究（ニューロン基底の話）の解説回。形式は myradio の `monoradio/news-1` |
| 番組の器（字幕・見出し・要点・リンクカードの同期） | 本物。この PoC 用のプレーヤー（`index.html`）が台本の `lines_timed` / `segments` で同期する |
| キャスター | 本物。Keshin2D 同梱モデル `kurage02`（クラゲちゃん、MIT）をそのまま使用 |
| 口パク | 本物（仕組みとして）。再生中の音声から母音（あいうえお）を推定して口の形を動かす。下の「口パクの接合」参照 |
| **音声** | **仮**。この VM には TTS が無いので、台本の文の区間だけ「母音らしい響きのトーン」が鳴る合成音声（`tools/make_placeholder_audio.py` で生成）。人の声ではない |
| タイミング（`lines_timed` / `segments`） | 仮。`say` の文字数から約 7.5 文字/秒で見積もった。本番は声の実測で付け直す |

参考として、本家の myradio プレーヤー一式を `myradio/` に無改造で置いてあります
（この PoC のプレーヤーは、それと同じ台本形式を読む軽量版です）。

## 口パクの接合（この PoC の技術的な核）

Keshin2D の口パク解析（`keshin/js/lipsync.js`）は、もともとマイク入力専用でした
（`startLipSync()` が `getUserMedia` を決め打ち）。中身の解析
（LPC でフォルマント F1/F2 を取り、母音の重みを出す部分）は AnalyserNode を
読んでいるだけなので、入力源だけを差し替えられる形にしました：

- `keshin/js/lipsync.js` に `createLipSyncFromAnalyser(analyser, sampleRate, settings)` を追加。
  既存の `startLipSync`（マイク版）はそのまま残してある
- `keshin/js/avatar.js` は、URL に `extlip=1` があるとき、マイクの代わりに
  親ページが `window.__pocAnalyser` / `window.__pocSampleRate` に置いた
  解析ノードを待って口パクを始めるよう、最小限の分岐を追加
- 親ページ（`index.html`）は myradio 本家と同じ作りで音声を
  `MediaElementSource → AnalyserNode → 出力` と繋ぎ、その AnalyserNode を
  iframe（同一オリジン）越しに Keshin2D へ渡す

マイク許可は不要で、再生した分だけ口が動きます。

## 確かめたこと / 確かめていないこと

確かめたこと：

- 主要ファイル（ページ・台本 JSON・音声・Keshin2D の JS とモデル）が
  サーバーから全部 200 で返ること
- 口パク解析の単体テスト（`node tools/check_lipsync.mjs` → PASS）：
  仮音声を解析に流すと、文の区間で vol が上がり（平均 0.99）、
  無音区間で下がり（0.002）、母音の重みも切り替わること
- 変更した JS 2 本の構文チェック（`node --check`）

確かめていないこと：

- **実際のブラウザでの見た目と口の動き**。この VM の Chromium は
  Hatch の管理下のもので、単独起動に必要なポリシー設定が無く起動できなかった。
  ブラウザでの最終確認は、ふだんの Chrome で上の URL を開いて行ってください
  （ページ右下に「口パク連携：接続済み」と音量メーター、推定母音の読み戻しが出ます）

## 本番までに残っていること

1. **声**：ユーザーの RTX 3080 Ti 機の Irodori-TTS（v4.1-Small）で、
   台本の文ごとに生成 → 連結して 1 本の mp3 にし、`lines_timed` / `segments` を
   実測の長さで付け直す（約 30 秒で崩れる問題は文分割で回避できる想定）
2. **自分のキャスター**：Keshin2D の `partsgen/` で絵 1 枚から作る
   （Windows + Codex CLI 前提。母艦側の作業）
3. プレーヤーを myradio 本家（`index.html`）に寄せるか、この軽量版を育てるかの判断。
   本家に寄せる場合は、本家のキャラ描画を Keshin2D の canvas に差し替える作業になる
4. 公開するなら GitHub Pages などへ。音声は myradio の作法どおり
   リポジトリ本体には入れず、公開時に直近分だけ載せる

## フォルダ構成

```
index.html          PoC プレーヤー（myradio 形式の台本を読み、Keshin2D を埋め込む）
station.json        局の情報（PoC 用に書き換え済み。コメント欄は無し）
episodes.json       回の一覧（1 回分）
episodes/           台本（2026-12-01-ja.json）
audio/              音声（2026-12-01-ja.mp3 = 仮音声）
keshin/             Keshin2D ビューアのコピー（index.html・js・models/kurage02・vendor）
                    ※ js/lipsync.js と js/avatar.js に PoC 用の最小変更あり
myradio/            本家 myradio の無改造コピー（参考・比較用）
tools/
  make_placeholder_audio.py   仮音声の生成（台本の lines_timed に合わせて合成）
  check_lipsync.mjs           口パク解析の単体チェック
start.sh            起動（python3 -m http.server 8899）
```

元のリポジトリ（`../Keshin2D`、`../myradio`）には手を入れていません。
変更はすべてこの `poc/` の中のコピーに対して行っています。
