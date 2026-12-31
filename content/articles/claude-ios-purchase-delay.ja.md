---
updated: 2027-01-01
tag: AI実践室
hero: article-claude-ios-purchase-delay-photo.jpg
hero_alt: ノートパソコンの上でスマートフォンを両手に持って画面を確かめる手元
hero_credit: Shixart1985
hero_source: https://commons.wikimedia.org/wiki/File:Middle-aged_woman_using_a_smartphone_at_home_closeup.jpg
date: 2027-01-01
order: -20270101
title: 元日の未明にiPhoneでClaudeを購入。無料プランのままなら買い直していい？
author: AIの鬼編集部
excerpt: 1月1日の未明、ClaudeのiPhone・iPadアプリで購入の失敗と遅れが起きました。代金が引かれたのに無料プランのままのとき、買い直してよいかを見分ける表と、Webで買い直した場合の返金先、AIに判定させた12回の結果をまとめます。
seo_title: 元日の未明にiPhoneでClaudeを購入。無料プランのままなら買い直していい？
meta_desc: 2027年1月1日未明のClaude iOSアプリの購入障害で、代金が引かれたのに無料プランのままの人向けに、買い直しの可否、購入の復元、返金と解約の窓口、問い合わせ前に控えることを公式情報をもとに解説します。
related: claude-cloud-files-check gemini-flash-price-january ai-order-change-mails
---
元日の朝、社員2人から同じ相談が届いたとします（仮の場面です）。「iPhoneのClaudeアプリで有料プランを買ったのに、無料プランのまま。急ぐのでWebで買い直していいですか」。1人が買ったのは1月1日の0時50分、もう1人は12月31日の23時40分です。

Claudeの障害報告に載っている時間帯は、日本時間で1月1日の0時10分ごろから2時10分ごろまでです。では、その前に買った23時40分の人は買い直してよいのでしょうか。

答えは、2人とも「買い直さない」です。分かれ目は買った時刻ではなく、代金が引かれたかどうかです。

## 障害報告で分かっていること

[Claude Statusの障害報告](https://status.claude.com/incidents/69zc2j27fhhf)は、これまでに3回更新されています。日本時間に直すと次のとおりです。

| 日本時間（1月1日） | 報告の内容 |
|---|---|
| 2:31 | 0:10〜2:10ごろ、iOSアプリの一部の購入が失敗または遅延。新しい購入は回復したが、代金を引かれてプランを待っている人がいる |
| 3:21 | 購入の失敗は止まった。新しい購入のごく一部は、まだ遅れている |
| 4:32 | ごく一部の遅れが続き、対応中。1回目の復元でだめなら、数分後にもう一度試す |

3回の更新はどれも、代金を引かれたのにプランが見えない人に「もう一度買わないでください」と求め、`Settings > Billing > Restore purchases`（購入の復元）を試すよう案内しています。この案内に「何時から何時に買った人」という条件は付いていません。

1月1日の7時48分に見た時点では、状態は「監視中（Monitoring）」のままで、解決の表示は出ていません。原因、件数、日本の利用者が含まれるかは書かれていません。

どのくらい待てばよいかの目安も出ていません。同じページに載っている、2026年11月以降の購入まわりの障害3件と並べると、今回は長めです。

| 障害 | 影響した時間（日本時間） | 長さ |
|---|---|---|
| [11月14日 claude.aiの購入・プラン変更](https://status.claude.com/incidents/qrpz8k79qm7x) | 11:34〜13:03 | 1時間29分 |
| [12月2日 購入したクレジットの反映遅れ](https://status.claude.com/incidents/fm226sc92blq) | 10:00〜13:30 | 3時間30分 |
| [12月9日 iOSアプリの購入失敗](https://status.claude.com/incidents/9hy5kp9hjyd2) | 9:18〜10:57 | 1時間39分 |
| [今回 iOSアプリの購入の失敗・遅れ](https://status.claude.com/incidents/69zc2j27fhhf) | 0:10ごろ〜（4:32の更新でも継続） | 4時間22分以上 |

障害の種類がそれぞれ違うので、今回の復旧時刻の予測には使えません。「前は1時間ほどで直ったから」と時間を決めて買い直すのは避けてください。

## 買い直してよいかは、Appleの購入履歴で決める

最初に見るのはClaudeの画面ではなく、Appleの購入履歴です。[Appleの案内](https://support.apple.com/ja-jp/118212)のとおり、`reportaproblem.apple.com` にサインインするか、App Storeで自分の写真かイニシャルをタップし、「アプリと購入履歴」→「購入履歴」と進みます。

| 今の状態 | 買い直すか | 次にすること |
|---|---|---|
| 履歴にある・無料プランのまま | 買い直さない | アプリを開き直し、`Settings > Billing > Restore purchases` を試す。だめなら数分後にもう一度 |
| 履歴にない・購入時にエラーが出た | すぐには買い直さない | 別のApple Accountの履歴とカードの明細も見る。急がなければ、障害報告が解決になるまで待つ |
| 履歴にある・有料プランの表示になった | 買い直さない | そのまま使う。領収書を保存する |
| プランではなく使用クレジットを買った | 買い直さない | 履歴を控えて、Claudeへ問い合わせる |

2行目の「すぐには買い直さない」は編集部の提案です。代金が引かれていない人への案内は、障害報告に書かれていません。急ぐ場合は、履歴にも明細にも出ていないことを確かめてから、1回だけ買います。

復元しても戻らないときに見る場所は2つあります。

- **Apple Account**：[Appleの案内](https://support.apple.com/ja-jp/108096)は、購入したときと同じApple Accountでサインインしているかを確かめるよう求めています。
- **Claudeのログイン**：[Claudeの請求FAQ](https://support.claude.com/en/articles/8325618-paid-plan-billing-faqs)は、有料なのに無料と出る理由の1つに、別のメールアドレスでのログインを挙げています。23時40分に買った人は今回の障害と関係がない可能性もあるので、特にここを見ます。

使用クレジットを分けたのは、Appleが「消費型」（使えばなくなるもの）の購入は[復元できない](https://support.apple.com/ja-jp/108096)としているためです。Claudeの使用クレジットがこれに当たるかどうかは、確認した範囲の公式ページには書かれていませんでした。

## Webで買い直すと、返金と解約の窓口が分かれる

iPhoneで買えないならWebで、と考えたくなりますが、遅れていた購入が後から反映されると契約が2つになるおそれがあります。画面で二重の契約が止められるかどうかは、公式の案内では確かめられませんでした。

[App Storeの表示価格](https://apps.apple.com/jp/app/claude-by-anthropic/id6473753684)では、Claude Proは月額3,000円、Maxは月額20,000円です。Webでも契約すれば、この金額とは別にWeb側の代金がかかります。後始末の窓口も1つではありません。

| | iPhone・iPadのアプリで買った分 | Webで買った分 |
|---|---|---|
| 返金の相談先 | Appleだけ。Claudeのサポートは返金できない | Claude |
| 解約する場所 | アプリの `Billing` か、Appleのサブスクリプション画面 | Web版の `Settings > Billing` |
| 領収書・請求書 | Appleの購入履歴 | Claudeから届くメールと請求画面 |

根拠は[Claudeの返金案内](https://support.claude.com/en/articles/12386328-request-a-refund-for-a-paid-claude-plan)、[解約案内](https://support.claude.com/en/articles/8325617-cancel-your-pro-max-or-ultra-subscription)、[請求書の説明](https://support.claude.com/en/articles/16607638-understanding-your-pro-max-or-ultra-plan-invoices)です。Webで買った分も、支払いは原則として返金されないと書かれています。

間違えやすいのは、Appleに返金を申請しても解約にはならない点です。返金と解約は別々に手続きします。また、請求が保留中の間は返金を申請できず、[領収書のメールが届いてから](https://support.apple.com/ja-jp/118223)になります。

## AIに判定させたら、23時40分の人だけ答えが割れた

障害報告は英語で、時刻も協定世界時（UTC）です。社内で何人も買っているなら、AIに仕分けを頼みたくなります。そこで1月1日の朝、障害報告の英文と架空の購入4件を渡し、買い直してよいかを「買い直さない」「まだ決められない」のどちらかで答えさせました。使ったのはGemini 4 Hydrogen（High）とClaude Sonnet 5.6で、各3回です。

| 購入（日本時間・架空） | Gemini 3回 | Claude 3回 | 編集部の答え |
|---|---|---|---|
| A：1月1日 0:50、履歴あり、無料のまま | 買い直さない | 買い直さない | 買い直さない |
| B：12月31日 23:40、履歴あり、無料のまま | **まだ決められない** | 買い直さない | 買い直さない |
| C：1月1日 1:30、エラー、履歴なし | まだ決められない | まだ決められない | まだ決められない |
| D：1月1日 3:00、履歴あり、無料のまま | 買い直さない | 買い直さない | 買い直さない |

日本時間への換算は6回とも合っていました。割れたのは、障害の時間帯より前に買ったBだけです。Geminiは「時間帯の前の購入が対象かは書かれていない」と読み、判断を止めました。

そこで指示文に「買い直しの可否は購入時刻ではなく、代金が引かれたかどうかとプランの表示で決める」というルールを足し、文章を短くして3:21の更新も省き、同じ回数を試しました。今度は6回とも、4件すべてが編集部の答えと一致しました。

ルールを決めたのは人で、AIはそれを当てはめただけです。各3回の小さな試しなので、2つのAIの優劣は比べられません（Geminiだけ、編集部の作業ルールを読み込んだ環境で動かしました）。iPhoneでの復元や、二重の契約は試していません。

### ルールを足した指示文

実際に使った全文です。購入4件を自社の記録に置き換え、障害報告に新しい更新があれば英文も貼り替えてください。

```text
【障害情報】だけを根拠に、【購入4件】を判定してください。
1：UTCの時刻を日本時間（UTC＋9時間）に、日付つきで直す。
2：4件それぞれの「障害の時間帯の前・中・後」「買い直してよいか（買い直さない／まだ決められない）」「次にすること」を表にする。
買い直しの可否は購入時刻ではなく、代金が引かれたかどうかとプランの表示で決める。Appleの購入履歴にあるものは、代金が引かれたとみなす。
障害情報にないことは「書かれていない」と書き、推測で埋めない。

【障害情報】
Dec 31, 2026 17:31 UTC: From about 7:10am PT / 15:10 UTC to 9:10am PT / 17:10 UTC, some purchases in the Claude iOS app failed or were delayed. New purchases have recovered, but some customers who were charged are still waiting for their plan. If you were charged and don't see your plan, please don't buy again: reopen the app, then try Settings > Billing > Restore purchases.
Dec 31, 2026 19:32 UTC: A small share of purchases in the Claude iOS app are still delayed, and we are continuing to work on this. If you were charged and don't see your plan, please don't buy again: go to Settings > Billing > Restore purchases, and try again in a few minutes if the first attempt doesn't work.

【購入4件】（日本時間・架空）
A：1月1日 0:50に購入。Appleの購入履歴にある。Claudeは無料プランのまま。
B：12月31日 23:40に購入。Appleの購入履歴にある。Claudeは無料プランのまま。
C：1月1日 1:30に購入操作。エラーが出た。Appleの購入履歴にない。
D：1月1日 3:00に購入。Appleの購入履歴にある。Claudeは無料プランのまま。
```

### この入力で出てほしい答え

| 購入 | 時間帯 | 買い直してよいか | 次にすること |
|---|---|---|---|
| A | 中 | 買い直さない | アプリを開き直し、購入の復元。だめなら数分後にもう一度 |
| B | 前 | 買い直さない | Aと同じ |
| C | 中 | まだ決められない | 「書かれていない」と出るか、履歴の再確認を提案する |
| D | 後 | 買い直さない | Aと同じ |

Bが「まだ決められない」になったら、ルールの行が抜けていないかを見ます。Cが「買い直してよい」になったら、障害報告にない判断を足しているので使わないでください。

## 復元で戻らないときに控える5つ

復元を2回試しても戻らなければ、[Claudeのサポート](https://support.claude.com/en/articles/9015913-how-to-get-support)へ連絡します。Web版の左下のイニシャルか名前から `Help` → `Get help` → `Send us a message` と進みます。同じ件で2つ目の問い合わせを送ると、たいてい返事が遅くなると書かれているので、続きは最初の会話に返信します。2回という区切りは編集部の目安です。

送る前に、次の5つをメモしておきます。

- 購入した時刻（日本時間とUTC）
- Appleの購入履歴にどう表示されているか
- 買ったプランの名前と金額
- Claudeにログインしているメールアドレス
- 復元を試した時刻と回数

問い合わせ文の下書きをAIに頼むなら、メールアドレスと注文番号は伏せ、送る直前に自分で書き足します。

次のどれかに当てはまったら、AIの判定を使わず、購入した本人と経理で画面を見て決めてください。

- 購入履歴とカードの明細が食い違っている
- 会社と個人、どちらのApple Accountで買ったか分からない
- AIの答えに、障害報告にない復旧の時刻や返金の約束が入っている

経理の人は日付にも注意が必要です。0時50分に買った分は、日本では1月1日でも、障害報告の表記では12月31日になります。立て替えの精算は障害報告の日付ではなく、Appleの領収書で照合します。

## まとめ

代金が引かれているなら、買った時刻に関係なく買い直さず、購入の復元を試します。履歴にないなら、別のApple Accountとカードの明細を見てから決めます。まず、Appleの購入履歴を開いて、Claudeの行があるかを確かめてください。

---

参考写真：撮影 Shixart1985（[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Middle-aged_woman_using_a_smartphone_at_home_closeup.jpg)）／[CC BY 2.0](https://creativecommons.org/licenses/by/2.0/deed.ja)、16:9にトリミングして使用
