"""仕事別の索引、読者が試せる実測資料、比較結果の集計。"""
from __future__ import annotations

import csv
import json
import hashlib
from collections import Counter
from pathlib import Path
import re

from . import config


def dimensions(name: str) -> tuple[int, int] | None:
    """OGPと本文に元の縦横比を入れる。JPEG/PNGの先頭だけを読む。"""
    if not name or name.startswith("http"):
        return None
    path = config.STATIC_DIR / "img" / name
    if not path.is_file():
        return None
    with path.open("rb") as src:
        head = src.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        if head[:2] != b"\xff\xd8":
            return None
        src.seek(2)
        while (block := src.read(4)) and len(block) == 4 and block[0] == 255:
            if block[1] in (192, 193, 194, 195):
                size = src.read(5)
                return int.from_bytes(size[3:5], "big"), int.from_bytes(size[1:3], "big")
            length = int.from_bytes(block[2:4], "big")
            if length < 2:
                break
            src.seek(length - 2, 1)
    return None



def thumbnail(name: str) -> str | None:
    """原図を差し替えた場合に前のサムネイルを表示しない。未作成時は原図を使う。"""
    if not name or Path(name).name != name:
        return None
    source = config.STATIC_DIR / "img" / name
    if not source.is_file():
        return None
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    target = f"{source.stem}-{digest}.webp"
    return target if (config.STATIC_DIR / "thumbs" / target).is_file() else None


TOPICS = {
    "sales": "見積・受注",
    "office": "事務・会議",
    "factory": "製造・在庫",
    "web": "サイト・集客",
    "work": "業務の自動化",
}
LAB_TITLE = "生成AIの実務テスト56問｜請求書・単価・受注・議事録を自分のAIで採点"
LAB_DESCRIPTION = ("請求書の照合16問、訂正メール16問、価格改定12問、議事録12問を無料で試せます。"
                   "架空の問題と指示をコピーし、AIの答えを採点。2つの回答を並べて、違う箇所を調べられます。"
                   "判定理由と、Claude・Geminiに各3回ずつ尋ねた全回答も公開します。")
TRIALS = {
    "price": "ai-price-change-rounding",
    "invoice": "ai-invoice-duplicate-check",
    "order": "ai-order-change-mails",
    "meeting": "ai-meeting-decisions",
}
MODELS = {"claude": "Claude Opus 5.6", "gemini": "Gemini Hydrogen（High）"}
METHODS = {"short": "基本の指示", "rules": "業務ルール付き"}
DETAILS = {
    # 複数の職種に関係する記事は両方の入口に置き、URLはひとつのままにする。
    "ai-invoice-duplicate-check": ("office sales", "請求書の照合", "二重登録 二重計上 二重入力 重複チェック 照合 経理 台帳 請求書 OCR AI-OCR 画像 Excel 検算 エクセル 表記ゆれ 請求番号 伝票番号 データ化 転記 読み取り 誤り 間違い"),
    "ai-check-after-domain-move": ("web work", "移転後の診断エラー", "AI検索チェック AI診断 ホームページ 移転 ドメイン 送信 403"),
    "ai-price-change-rounding": ("sales office", "価格改定の端数処理", "単価 値上げ 商品単価 見積もり 受注 丸め 端数処理 出荷日"),
    "ai-order-change-mails": ("sales office", "訂正メールの注文数", "受注 発注 メール 見積もり 分納 取り消し 注文数 再送 訂正 キャンセル メールの仕分け 連絡メール 再送メール 時系列 取引先 増量 相談中 メール文例 文例 メール作成 件名 引用 受信箱 受信順 発注総数 受注数 相談 29通"),
    "ai-meeting-decisions": ("office work", "議事録の決定事項", "会議 議事録 要約 承認 保留 決定事項 提案 区別 見送り ミーティング 会議メモ 議事録の作成"),
    "jissen-mitsumori-agent": ("sales factory", "見積依頼の仕分け", "見積もり 見積り メール 発注 仕分け 整理法 回答 チタン アルミ 板金 自動仕分け 自動的に分類 AIエージェント 誤判定 失敗"),
    "dot-invoice-difference": ("sales office", "請求書の差額", "見積もり 見積り 照合 検算 経理 突き合わせ"),
    "ai-inspection-recheck-time": ("factory", "外観検査の人手", "費用対効果 製造業 検査 工場 作業量 見積もり 誤報 損益分岐点 人件費 計算機"),
    "hermes-stock-check": ("factory office work", "補充の判断", "在庫管理 発注 エージェント 定期実行"),
    "deepseek-drawer-handle-search": ("factory", "交換部品の選定", "画像検索 部品 調達 取手 ピッチ"),
    "chatgpt-mac-chart-check": ("office", "グラフの検算", "グラフ 集計 Excel 棒グラフ チャットGPT"),
    "astra-video-error-log": ("web office", "不具合の報告", "フォーム 動画 エラー チャットGPT"),
    "claude-cloud-files-check": ("office work", "障害後のファイル確認", "クロード Claude Cowork 障害 不具合 ファイル 破損 欠け 消えた セッション 12月27日 納品予定 照合 控え"),
    "devin-reject-file-edits": ("web work", "修正の取り消し", "原稿 編集 変更 差分 比較"),
    "ad-results-per-cost-not-timing": ("web", "広告の費用対効果", "申込 広告 営業 集客 CPA 提案書 マーケティング 計算機 獲得単価 成約率 AI料金 手直し 人件費"),
    "sns-crosspost-only-one-published": ("web work", "SNS投稿の確認", "広報 自動投稿 予約投稿"),
    "php-emergency-closed-wrong-way": ("web work", "サイトの緊急停止", "WordPress ホームページ 保守 停止"),
    "toe-ctr-zero-clicks": ("web", "検索順位とクリック", "SEO サーチコンソール アクセス解析 表示回数"),
    "toe-fix-worked-70percent": ("web work", "修正漏れの発見", "SEO 説明文 AI記事 要約"),
    "toe-own-visibility-10": ("web", "AI検索での同名混同", "AEO AI検索対策 引用 社名 自社 診断"),
    "ai-failure-cases-own": ("work office", "失敗例の点検", "生成AI 導入 失敗事例 失敗例 事務作業 業務自動化 失敗した例 実録 失敗談 つまずき"),
    "batch-414-failure": ("work", "一括処理の失敗", "Claude 一括処理 バッチ エラー 失敗事例 クロード"),
    "toe-handoff-board": ("work office", "作業の引き継ぎ", "引継ぎ 引き継ぎ クロード コード 端末 共有 handoff.md README.md テンプレート ひな形 校正 経理"),
    "ai-left-windows-open": ("work", "残った画面の確認", "AIエージェント ブラウザ 自動操作 後片付け"),
    "monitoring-old-browser": ("work web", "自動点検の見直し", "ブラウザ 通知 監視 エラー"),
    "gemini-flash-price-january": ("office work", "API料金の値上げ", "Gemini API 料金 値上げ 2027年1月1日 Flash gemini-2.5-pro gemini-3.8-flash トークン 単価 自動化 Batch Flex 月額 上限 ジェミニ"),
    "claude-ios-purchase-delay": ("office work", "アプリ課金の確認", "Claude クロード iPhone iPad iOS App Store Apple 購入 課金 復元 Restore purchases 無料プランのまま 二重 返金 解約 領収書 立て替え 障害 2027年1月1日"),
    "claude-chat-titles-sift": ("office work", "チャット題名の外部送信", "Claude クロード Sift チャット タイトル 題名 プロジェクト アーティファクト 位置情報 ページアドレス 共有 漏えい 書き出し Export data 削除 改名 個人情報保護委員会 2027年1月1日"),
}
# 事例や検証で単位と母数を落とさない。今後の日次記事には原稿の題名を使う。
def enrich(articles: list[dict]) -> None:
    prompts = json.loads((config.CONTENT_DIR / "practice.json").read_text(encoding="utf-8"))
    keys = {slug: key for key, slug in TRIALS.items()}
    for a in articles:
        slug = a["slug"]
        grouped, short, aliases = DETAILS.get(slug, ("", a["title"], ""))
        if not grouped:
            text = a["title"] + a["excerpt"]
            tags = {"sales": "見積|受注|請求", "office": "会議|事務|集計|経理|グラフ|メール",
                    "factory": "製造|検査|在庫|部品|工場", "web": "サイト|集客|検索|広告|SNS"}
            grouped = " ".join(k for k, pat in tags.items() if re.search(pat, text)) or "work"
        topics = grouped.split()
        if slug in keys:
            evidence = "比較実測"
        elif slug == "ai-inspection-recheck-time":
            evidence = "試算例"
        elif slug == "ai-check-after-domain-move":
            evidence = "失敗事例"
        elif a["editorial"]:
            evidence = "練習問題"
        elif slug == "jissen-mitsumori-agent":
            evidence = "模擬実験"
        elif a["category"] == "naka":
            evidence = "自社調査"
        elif a["category"] == "shippai":
            evidence = "失敗事例"
        else:
            evidence = "実践記録"
        a.update(size=dimensions(a["hero"]), thumbnail=thumbnail(a["hero"]),
                 trial=keys.get(slug), evidence=evidence, topics=topics,
                 subject=TOPICS[topics[0]], short=short,
                 # 「事務・会議」に含まれる全記事を議事録の検索候補にはしない。
                 keywords=aliases,
                 practice=prompts.get(slug))
        if a["practice"]:
            p = a["practice"]
            if p["correct"] not in range(len(p["choices"])) or not p["reason"]:
                raise ValueError(slug + ": 確認問題の正答か理由が不正です")
        # 既存の見出しIDは維持する。旧版の斜体・リンクは目次に複製しない。
        from html import unescape
        a["toc"] = [(anchor, unescape(re.sub("<[^>]*>", "", label)).strip())
                    for anchor, label in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', a["html"], re.S)]


def topic_index(articles: list[dict]) -> list[dict]:
    counts = Counter(topic for a in articles for topic in a["topics"])
    return [dict(id=k, name=v, count=counts[k]) for k, v in TOPICS.items() if counts[k]]


def read_trials(by_slug: dict[str,dict]) -> dict[str,dict]:
    result = {}
    for key, slug in TRIALS.items():
        if slug not in by_slug:
            continue
        src = config.CONTENT_DIR / "experiments" / (key + ".json")
        data = json.loads(src.read_text(encoding="utf-8"))
        cases = data["cases"]
        answers = {item["id"]: item["answer"] for item in cases}
        assert len(cases) == len(answers) and data["id"] == key
        methods = data.get("methods", METHODS)
        assert len(methods) == 2
        for mode in methods:
            prompt = data[mode + "_text"]
            if mode == "image":
                source = config.STATIC_DIR / "lab" / data["image"]
                assert source.name in prompt and hashlib.sha256(source.read_bytes()).hexdigest() == data["image_sha256"]
                assert data["rules"] in prompt and data["rules"] in data["text_text"]
            else:
                assert all(item["input"] in prompt for item in cases)
        if key == "invoice":
            assert [r[0] for r in data["sheets"][1]["rows"]] == list(answers)
            for sheet in data["sheets"]:
                assert all(" ｜ ".join(row) in data["text_text"] for row in sheet["rows"])
        count = len(cases)
        summary = []
        assert len(data["runs"]) == 12
        for ai,name in MODELS.items():
            for mode,method in methods.items():
                trials = [run for run in data["runs"] if run["ai"] == ai and run["mode"] == mode]
                assert sorted(row["n"] for row in trials) == [1,2,3]
                for row in trials:
                    assert set(row["out"]) == set(answers)
                scores = [sum(row["out"][i] == correct for i,correct in answers.items())
                          for row in trials]
                summary.append(dict(name=name, method=method, scores=scores))
        sample = next(row for row in data["runs"] if (
            (row["ai"], row["mode"], row["n"]) ==
            (("gemini", "image", 3) if key == "invoice" else ("claude", "short", 1))))
        # 比べる回答例は同じモデル・同じ回の2条件を順序通りに取り出す。
        pair = [next(run["out"] for run in data["runs"] if
                     (run["ai"], run["n"], run["mode"]) == (sample["ai"], sample["n"], mode))
                for mode in methods]
        result[key] = dict(data=data, article=by_slug[slug], count=count, summary=summary,
                           methods=methods, sample=sample["out"], pair=pair,
                           pair_label=f'{MODELS[sample["ai"]]}・{sample["n"]}回目',
                           sample_label=f'{MODELS[sample["ai"]]}・{methods[sample["mode"]]}・{sample["n"]}回目')
    return result


def read_trace(invoice: dict) -> dict:
    """判定だけを求めた本試験とは別の、転記と該当行も確認した追試。"""
    folder = config.STATIC_DIR / "lab"
    record = json.loads((folder / "invoice-trace-results.json").read_text(encoding="utf-8"))
    assert record["image_sha256"] == invoice["image_sha256"]
    assert record["prompt"] == (folder / "invoice-trace.txt").read_text(encoding="utf-8").strip()
    expected = record["expected"]
    assert expected["invoice"] == {r[0]: r[2] for s in invoice["sheets"] for r in s["rows"]}
    assert expected["decision"] == {c["id"]:c["answer"] for c in invoice["cases"]}
    runs = record["runs"]
    assert sorted((r["ai"], r["n"]) for r in runs) == [(m,n) for m in MODELS for n in (1,2,3)]
    sample, = [r for r in runs if r["ai"] == "gemini" and r["n"] == 2]
    return dict(prompt=record["prompt"], expected=expected, example=sample["out"])


def export_trials(trials: dict, folder: Path):
    """公開用に記録した回答の値から、検算用のCSVとプレーンテキストを生成する。"""
    folder.mkdir(exist_ok=True, parents=True)
    for key, trial in trials.items():
        data = trial["data"]
        (folder / f"{key}-results.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        methods = trial["methods"]
        for mode in methods:
            (folder / f"{key}-{mode}.txt").write_text(data[mode + "_text"] + "\n", encoding="utf-8")
        labels = [f'{MODELS[r["ai"]]}／{methods[r["mode"]]}／{r["n"]}回目' for r in data["runs"]]
        with (folder / f"{key}-answers.csv").open("w", encoding="utf-8-sig", newline="") as dst:
            writer = csv.writer(dst)
            writer.writerow(["番号", "架空の入力", "基準の答え", "判定理由", *labels])
            for case in data["cases"]:
                writer.writerow([case["id"],case["input"],case["answer"],case["why"],
                                 *(row["out"][case["id"]] for row in data["runs"])])

# 名前が分からない読者のための言い換え。各組を「業務」「困りごと」などに分け、
# すべての組がそろったときだけ、本文との語句一致とは区別して表示する。
SEARCH_CONTEXTS = {
    "articles/jissen-mitsumori-agent/": (
        "見積依頼の仕分け", "見積 見つもり", "メール 依頼 返信 返事 引き合い 問い合わせ 仕分 振り分 整理"),
    "articles/ai-meeting-decisions/": (
        "会議での決定と保留", "会議 議事 メモ 打合せ 打ち合わせ 打合わせ 打ち合せ 商談 ミーティング",
        "決ま 決め 決定 確定 検討 保留 見送 承認 決議 宿題 持ち帰り 提案 提案中 合意"),
    "articles/ai-invoice-duplicate-check/": (
        "請求書の重複と転記", "請求 伝票 インボイス",
        "重複 二重 二回 同じ ダブり ダブっ 重ねて すでに 登録済 読み違 誤読 転記 読み間違 読取 番号 照合 ocr"),
    "articles/ai-price-change-rounding/": (
        "単価の端数処理", "単価 価格 値上 見積 改定 代金", "小数 小数点 端数 丸め 四捨五入 切り捨 切捨 切り上 切上 整数 半端 円未満"),
    "articles/ai-order-change-mails/": (
        "受注メールの変更と再送", "受注 発注 注文",
        "変更 追加 訂正 修正 取消 取り消 キャンセル 再送 二重 同じ 重複 数量 個数 相談 確定 増や 増量 減ら 保留 順番 時系列 引用"),
    "pilot/": (
        "自動化した仕事の稼働記録", "自動 稼働 バッチ 定時 定期 定期的 日次 毎日 毎朝 毎週 毎月 週次 月次", "動い 動か 起動 処理 実行 実施 失敗 稼働 止ま 停止 完了 漏れ 走っ",
        "記録 記録表 ログ 台帳 点検 確認 一覧 雛形 ひな形 テンプレ 書式 チェック チェック表 管理表 用紙 残し 残せ"),
    "roi/": (
        "人の手間を含む費用対効果", "ai 導入 自動 投資 人件費", "見直 手間 手作業 確認 やり直 直す 人件費 手直 時間 作業費 チェック 修正",
        "費用 経費 節約 節減 得か 効果 お得 損 いくら 採算 元は取 元が取 元を取 回収 コスト プラス 割に合 黒字"),
    "check/": (
        "AIが自社を紹介するか", "ai", "うちの会社 会社 企業 うちの店 自社 社名 弊社 自分の店 自分のサイト",
        "紹介 表示 引用 候補 出て 出る 出ます 出ない 検索 取り上げ 認識 触れ 見え 名前を挙"),
    "faq/#faq-missing": (
        "以前の記事・URLを探す", "古い 古く 旧 昔 以前 前の 前に 過去 移転 移った 移り 移動先 引っ越 引越 リンク切れ 開けな 飛べな 見つから なくなっ",
        "記事 リンク url アドレス ブックマーク ページ サイト"),
    "lab/": (
        "2つの回答の採点と比較", "ai 生成ai", "答え 回答 プロンプト 指示 頼み 聞き 質問 出力 命令 返答 返事 言い方 聞く 依頼文",
        "比較 比べ 見比べ 点数 採点 評価 どちら どっち 差を 違い"),
    "articles/ad-results-per-cost-not-timing/": (
        "広告費と成約の比較", "広告 宣伝 マーケティング", "比べ 比較 費用 効果 効率 申し込 申込 集客 獲得 成果 成約 手直し 人件費"),
    "articles/ai-failure-cases-own/": (
        "自社で起きた事務自動化の失敗", "ai 自動化", "業務 仕事 事務 作業 自動化",
        "失敗 つまず 躓 うまくいか 上手くいか 上手く行か うまく行か 失敗談 しくじ"),
    "articles/sns-crosspost-only-one-published/": (
        "SNSごとの公開確認", "sns", "自動 一斉 同時 まとめて 複数 連携 一部 反映 失敗 漏れ 載って 載ら",
        "投稿 公開 配信 予約 アップ"),
    "articles/toe-handoff-board/": (
        "作業を引き継ぐ", "引き継 引きつ 引継 引き渡 申し送 再開 続き 続けら 書いて渡 handoff",
        "作業 仕事 業務 会話 メモ ファイル 記録 端末 パソコン 担当者 社員 明日 翌日"),
    "articles/hermes-stock-check/": (
        "在庫の補充判断", "在庫 残り 残数", "仕入 補充 注文 買い足 発注 出庫"),
    "articles/ai-inspection-recheck-time/": (
        "外観検査の再確認", "外観 不良品 検品 検査 傷や汚れ キズ", "人手 手間 時間 確認 再検査 作業量 見直 見逃 誤検 出費 人件費 コスト 費用"),
}
