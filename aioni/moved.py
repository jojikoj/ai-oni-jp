"""移転時に残した記事と、現在読める別の資料を分けて案内する。"""

# 2026-12-14 に点検して採用した11記事（9c208e7）。新着は自動で追加しない。
MOVED = (
    "ai-failure-cases-own", "batch-414-failure", "jissen-mitsumori-agent",
    "ad-results-per-cost-not-timing", "toe-handoff-board", "ai-left-windows-open",
    "php-emergency-closed-wrong-way", "sns-crosspost-only-one-published",
    "toe-own-visibility-10", "toe-ctr-zero-clicks", "toe-fix-worked-70percent",
)

# 関連資料は話題が具体的に重なるものに限る。旧記事の本文や出典の代わりには使わない。
FAILURES = "/articles/ai-failure-cases-own/"
RELATED = (
    (FAILURES + "#1", "どの仕事を最初に自動化するか",
     "自社で自動化した27本の内訳から、入力と出力が決まっている仕事と、人に戻す例外を分けます。",
     ("ai-first-step-smb", "ai-agent-backoffice", "ai-agent-soumu-measured", "toe-not-everything-automatable")),
    (FAILURES + "#3", "AIが書いた記事と翻訳をどう検品したか",
     "記事17本を検品した記録と、公開を見送った翻訳の例を読めます。",
     ("ai-hallucination-check", "toe-ai-output-check", "toe-mass-production-errors", "ai-translation-workflow")),
    (FAILURES + "#4", "自動処理が止まったことをどう見つけるか",
     "定時処理の起動回数、時間切れ後も残った処理、通知を出さずに止まった箇所を比べます。",
     ("toe-automation-stops-silently", "toe-cron-firing-audit", "ai-automation-silent-failure", "toe-media-watchdog")),
    (FAILURES + "#5", "メール1通に変えても、決裁が使われなかった理由を考える",
     "決裁方法を変えても利用が0通だった記録から、利用の有無をどう確かめるか考えます。",
     ("ai-tool-not-adopted",)),
    ("/pilot/", "業務自動化の点検表",
     "予定、開始、完了、受取確認の件数を入力し、どこで処理が止まったかを点検できます。",
     ("ai-workflow-automation", "ai-agent-workflow-build", "toe-agent-dashboard", "toe-drive-mirror-uptime", "toe-media-summary-skipped")),
    ("/roi/", "AI導入の費用対効果を試算する",
     "作業件数、人による再確認の時間、導入費、月額利用料を入れて、回収期間を計算できます。",
     ("ai-cost-structure", "ai-effect-measurement")),
    ("/lab/", "自社のAIで実務テストを試す",
     "価格改定、受注、請求書、議事録の56問から選び、編集部で定めた基準との違いを確認できます。",
     ("ai-own-evaluation-criteria",)),
    ("/articles/ai-invoice-duplicate-check/", "請求書の転記と台帳の照合を試す",
     "架空の請求書と台帳で、英字のOと数字の0の読み違いを確認できます。教材は表の画像とテキストです。",
     ("ai-accounting-tasks", "jissen-ai-pdf-to-table")),
    ("/lab/results/", "同じテストで2つのAIの回答を比較する",
     "生成AIを選ぶときの参考に、同じ実務テストの結果と採点基準を見られます。自社の仕事での成績は別に確かめてください。",
     ("ai-model-selection",)),
    ("/articles/hermes-stock-check/", "在庫から補充を判断するときに確かめること",
     "架空の在庫表で、取り置きと更新日を確認して補充の判断を止める練習ができます。需要予測は扱いません。",
     ("ai-inventory-demand",)),
    ("/lab/#trace", "判定が合っていても、書き写した番号を確かめる",
     "英字のOと数字の0を取り違えても、最終判定だけが合う場合があります。判定と転記を別々に照合できます。",
     ("ai-answer-vs-reasoning-quality",)),
    ("/articles/ai-meeting-decisions/", "議事録で決定と保留を分ける",
     "架空の会議の発言を使って、決定、見送り、保留の違いを確認できます。",
     ("ai-meeting-minutes",)),
    ("/articles/jissen-mitsumori-agent/", "見積依頼への返信案をAIで作る",
     "見積依頼の模擬メール10件で、返信できる範囲と人に戻す判断を確認できます。",
     ("jissen-ai-reply-draft",)),
    ("/articles/toe-own-visibility-10/#by-question", "AI検索でどの質問から当サイトに届いたか",
     "4問を2種類のAIで3回ずつ検索し、回答が示したURLを実際に開いた結果を読めます。",
     ("aeo-what-is", "ai-search-measurement")),
    ("/articles/toe-own-visibility-10/#_4", "AI検索で同名のサービスと混ざり、FAQを直した記録",
     "当時の診断結果から、公開中のFAQを点検して説明を書き直した経緯を追えます。",
     ("aeo-faq-format", "ai-accident-examples-measured")),
)


def directory(articles):
    by_slug = {row["slug"]: row for row in articles}
    exact = {slug: {"path": f"/articles/{slug}/", "title": by_slug[slug]["title"]}
             for slug in MOVED if slug in by_slug}
    related, guides = {}, []
    for path, title, description, sources in RELATED:
        if path.startswith("/articles/") and path.split("/")[2] not in by_slug:
            continue
        for slug in sources:
            if slug in MOVED or slug in related:
                raise ValueError(f"移転記事の案内が重複しています {slug}")
            related[slug] = len(guides)
        guides.append({"path": path, "title": title, "description": description})
    return {"exact": exact, "related": related, "guides": guides}
