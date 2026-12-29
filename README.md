# AIの鬼（ai-oni.jp）

株式会社TOEが運営する、自社の仕事でAIを動かして起きたことの記録サイト。

- 記事は `content/articles/<slug>.ja.md`（front matter ＋ Markdown）が正本。DBは使わない
- `python -m aioni.build` で `dist/` に静的サイトを作る。main に push すると GitHub Actions が作って GitHub Pages に公開し、IndexNow で変わったページを知らせる
- 公開日（`date:`）を先の日付にした記事は、その日の朝 6:05（JST）の定時ビルドで出る
- 2026年12月に ai-oni.com から引っ越した。作業記録で確かめられた記事だけを持ってきて、AIの一般論の記事とニュース要約は持ってきていない

## 記事・実務テストの管理

- 記事は通常どおり本文とメタデータを `content/articles/` に追加する。既存の見出しへのリンクは変更しない。仕事別ラベルは題名と抜粋から仮分類し、必要に応じて `aioni/field.py` の `DETAILS` で指定できる。
- 確認問題を加える場合は `content/practice.json` に記事のスラッグと選択肢、正答の位置（0から）、理由を登録する。実際に測ったこと、編集部の練習問題、架空例を用いた試算を区別する。
- 実務テストの正本は `content/experiments/` のJSON。指示文、編集部の基準、AIから返った値を保存する。採点、結果表と配布用CSVは同じデータを使う。比較に使った例と判定基準は後から書き換えない。
- 請求書の照合だけは、指示の長さの代わりに同じ表を文字と画像で比較する。本試験は全4課題56問、各2条件で2種類のAIに3回ずつ依頼した672判定。請求書の転記も比べた追試6回は別集計。画像、数式による検算用Excel、追試の指示・回答は `static/lab/`。画像はJSONにあるSHA-256と照合する。
- 業務自動化の点検表は `content/pilot.json` から画面と空欄CSVを生成する。先頭の番号は失敗事例の記事の番号。
- 比較結果に含めないものは個人情報、利用者の実データ、CLIの履歴や内部ID、環境変数。検証用の架空データに限る。

## 56問の回答比較

`/lab/results/` は `aioni/results.py` で4つの測定記録をまとめ、問題ごとの回答をHTML、縦持ちのCSV、再検証用のZIPに出力する。`#D12` のように問題番号で共有できる。判定が分かれた3問と件数を公開原稿と照合し、結果の変更を検出した場合は生成を止める。追試を本試験の集計に混ぜない。実務テストのフォームに読者が貼った内容は共有用URLに含めない。

## AI検索のリンク確認表

`/check/#link-check` は、利用者自身がAIで検索して開いた結果を記録する表。会社名を送信する自動診断とは別に動作する。入力はページ内だけで保持する。保存版のHTMLはビルド時の雛形とエスケープしたJSONから組み立て、外部スクリプトや計測タグは含めない。保存時も入力URLには接続しない。CSVは未回答と未検索を分け、表計算で式になる可能性のあるセルを保護する。

`content/link-record.json` は2026年12月29日の同一条件の検索24回答から抽出した記録。外部の回答文、社内の識別子、個人情報は入れない。`aioni/link_check.py` で質問・日時・当サイトのURLを配布用CSVと入力例に変換する。転送前後のURL、当時の404は現在の状態に書き換えない。別の指示で実施した調査は別に集計する。

## 一覧の画像

本文・共有用の原図は `static/img/`。一覧用に軽量版も作るときは、リポジトリ直下で `sh tools/thumbs.sh static/img/記事画像名.jpg` を実行し、`static/thumbs/` の出力を加える。WebPのエンコーダー `cwebp` と `shasum` を使うのは、この任意の作業のみ。原図のハッシュが一致する軽量版がなければ自動で原図に戻る。照合テストの入力画像 `static/lab/ledger.png` は変換しない。

## ローカルでの確認

```sh
python -m pip install -r requirements.txt
python -m aioni.build
python tests/site.py
python tests/field_site.py
python tests/results.py
python tests/indexnow_test.py
node --test tests/*.cjs
```

公開処理は既存のGitHub Pagesを使用。IndexNowの所有確認用の値はActionsの `INDEXNOW_KEY` から生成時と通知時に受け取る。通常のローカル確認には不要。未設定なら確認ファイルを出力しない。`python -m aioni.indexnow --dry` は送信しない。通知の受理と検索結果への掲載は別に確認する。
