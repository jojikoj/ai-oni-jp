# AIの鬼（ai-oni.jp）

株式会社TOEが運営する、自社の仕事でAIを動かして起きたことの記録サイト。

- 記事は `content/articles/<slug>.ja.md`（front matter ＋ Markdown）が正本。DBは使わない
- `python -m aioni.build` で `dist/` に静的サイトを作る。main に push すると GitHub Actions が作って GitHub Pages に公開し、IndexNow で変わったページを知らせる
- 公開日（`date:`）を先の日付にした記事は、その日の朝 6:05（JST）の定時ビルドで出る
- 2026年12月に ai-oni.com から引っ越した。作業記録で確かめられた記事だけを持ってきて、AIの一般論の記事とニュース要約は持ってきていない
