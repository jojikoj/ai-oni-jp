"""AIの鬼（ai-oni.jp）の設定。

2026-12-13 に ai-oni.com から引っ越した新しいサイト。
旧サイトとの違い（理由は README.md に書いた）:
  - 記事は「株式会社TOE が実際にやったこと」が元で、記録で確かめられたものだけ。
    AIが書いた一般論・ニュースの要約・論文の写しは持ってこない。
  - 記事の正本は content/articles/*.ja.md（git で管理）。DB は使わない。
  - 3媒体（補助金の鬼・UCHU など）への相互リンクは置かない。
見た目（CSS・テンプレート・画像）は旧サイトのまま。
"""
from __future__ import annotations

import os
from pathlib import Path

# --- パス ---------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONTENT_DIR = ROOT / "content"
ARTICLES_DIR = CONTENT_DIR / "articles"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

# --- サイト情報 ---------------------------------------------------------
SITE_NAME = "AIの鬼"
SITE_TAGLINE = {"ja": "AI実践・実測ラボ"}
# 英字表記。同名の別アカウント（AIイラストの制作者名義など）と区別する手がかり。
SITE_NAME_ALT = ["AIoni", "AI-ONI"]

# トップの <title>。ブランド名を先頭に、業種語と運営会社まで入れる。
HOME_TITLE = "AIの鬼 公式｜中小企業のAI活用・失敗事例と実務テスト56問｜株式会社TOE"
HERO_BRAND = ""
HERO_BRAND_SUB = "中小企業のAI実践・実測ラボ"

# 公式アカウント（同じ主体であることを確かめたものだけ）。
# 旧サイトは gtoe.info と note を入れていたが、sameAs は「同じもの」を指す欄。
# 運営会社は publisher / parentOrganization で示し、ここには入れない。
SITE_SAME_AS: list[str] = []

SITE_DESCRIPTION = {
    "ja": "AIの鬼は福岡市の株式会社TOEが運営する、中小企業のためのAI実践・実測ラボです。"
          "自社で起きた失敗と改善、架空のデータを使った比較実測、読者が試せる練習問題を掲載します。",
}
HOME_META_DESCRIPTION = {
    "ja": "請求書の照合、見積依頼の仕分け、受注メールの訂正、議事録の決定事項。株式会社TOEの失敗と改善の記録に加え、"
          "自分のAIを試せる実務テスト56問と全回答、費用対効果の計算機を公開しています。",
}

# --- アクセス解析 -------------------------------------------------------
# GA4 プロパティ「AIの鬼」（546115235）のウェブストリームをそのまま使う。
# 引っ越し前後を同じプロパティで比べられる。新旧はホスト名（ai-oni.jp / ai-oni.com）で分ける。
GA4_MEASUREMENT_ID = os.environ.get("GA4_ID", "G-SNQPGVMWWW")

# Search Console（URL プレフィックスの所有権確認・メタタグ方式）と Bing の確認コード。
GOOGLE_SITE_VERIFICATION = "h0Paaf1WjmHW_tDwv0ZYd1hMywtDLD_mAqgkQCzOpSs"
BING_MSVALIDATE = "718C5ECC89904D3E06AE85EA7FBA31D6"

# ヒーロー帯のコピー（旧サイトと同じ）
HERO_COPY = ["AIに任せた仕事", "どこまでできた？"]
HERO_SUB = ("見積メールの仕分けからSNSの自動投稿まで。"
            "人が直したところまで記録しました。")
HERO_SUB_SP = "見積メールやSNS投稿で試した結果と直し方。"

# 独自ドメイン。dist/CNAME に書き出され、GitHub Pages がこのドメインで配信する。
SITE_DOMAIN = "ai-oni.jp"
SITE_BASE_URL = "https://ai-oni.jp"

# --- AI可視性チェッカー -------------------------------------------------
# 会社名からAIの答えを実測するAPI（Vercel・旧サイトと共用。CORS は ai-oni.jp も通る）
DIAGNOSE_ENDPOINT = os.environ.get(
    "DIAGNOSE_ENDPOINT", "https://a-ioni-rho.vercel.app/api/diagnose")
TURNSTILE_SITE_KEY = os.environ.get("TURNSTILE_SITE_KEY", "")

# --- 問い合わせ ---------------------------------------------------------
# サイト上にメールアドレスは出さない。フォームは Google Apps Script（旧サイトと共用）で受ける。
CONTACT_EMAIL = ""
GOOGLE_FORM_URL = ""
FORM_ENDPOINT = "https://script.google.com/macros/s/AKfycbxRrZrhqiFlm3g0EcJl2pBVFowFrOMglLSWw_9FvalF532vj6xBTtnVALDQOcM2jl5NRg/exec"
GOOGLE_FORM_HEIGHT = 1200

COMPANY_NAME = "株式会社TOE"
COMPANY_URL = "https://gtoe.info/"
COMPANY_PROFILE = [
    ("社号", "株式会社TOE（ティーオーイー）"),
    ("代表取締役社長", "小嶋 譲司"),
    ("福岡本社", "〒810-0004 福岡県福岡市中央区渡辺通1丁目9-3 1丁目ビル203号"),
    ("東京オフィス", "〒114-0001 東京都北区東十条1丁目12-7 303号"),
    ("大阪出張所", "〒537-0012 大阪市東成区大今里2丁目9-5-615"),
    ("事業内容", "Web制作／AI開発"),
    ("公式サイト", "https://gtoe.info/"),
]

# --- 記事のコーナー -----------------------------------------------------
# 記事が1本も無いコーナーはページを作らず、メニューにも出さない（build.py）。
ARTICLE_CATEGORIES = [
    {
        "id": "jissen",
        "tag": "AI実践室",
        "name": "AI実践室",
        "desc": "見積もり、請求書、受注、議事録、製造現場の仕事から、人に戻すべき判断を探ります。AIに同じ問題を出した比較実測と、手元で試せる練習問題を掲載します。",
        "eyebrow": "実践",
    },
    {
        "id": "shippai",
        "tag": "失敗の鬼",
        "name": "失敗の鬼",
        "desc": "AIの一括処理やSNS投稿が止まったとき、どこを調べればよいのか。株式会社TOEの失敗事例から、導入前と運用中の確認項目をまとめました。",
        "eyebrow": "失敗",
    },
    {
        "id": "aeo",
        "tag": "AEO対策室",
        "name": "AEO対策室",
        "desc": "ChatGPT・Perplexity・Google の AI による概要に、自社がどう出るかを実際に測った記録。",
        "eyebrow": "対策",
    },
    {
        "id": "shigoto",
        "tag": "AI仕事術",
        "name": "AI仕事術",
        "desc": "公的な調査など、出どころを確かめられる資料をもとに、中小企業がAIを仕事に入れるときの考え方を書く。",
        "eyebrow": "実務",
    },
    {
        "id": "naka",
        "tag": "中の鬼",
        "name": "中の鬼",
        "desc": "株式会社TOEが運営するサイトの検索データを追います。AIが同名の媒体を取り違えた例、検索結果のクリック数、説明文の修正漏れを確認できます。",
        "eyebrow": "中身",
    },
]
CATEGORY_BY_TAG = {c["tag"]: c for c in ARTICLE_CATEGORIES}

# 旧サイトの取り下げの仕組み。新サイトでは記事ファイルを消せば済むので空のまま。
RETIRED_TAGS: set[str] = set()
RETIRED_SLUGS: set[str] = set()
GOOGLE_NOINDEX_SLUGS: set[str] = set()

# 署名省略時は株式会社TOE代表のペンネーム。比較実測や演習には原稿ごとに編集部署名を明記。
ARTICLE_AUTHOR = "中島高次"

NEWS_DETAIL_PAGES = False
PAPERS_NOINDEX = True

# コーナーで最初に読む記事と、そこで確かめられること。
CATEGORY_HUB = {
    "jissen": ("どこまでAIに任せるか", [
        ("jissen-mitsumori-agent", "見積依頼への返信を速くしたい", "模擬10件で返信案は7件。受注可否は設備表に照らし、情報が足りないときは人に回します。"),
        ("toe-handoff-board", "Claude Codeの作業を別の端末で続けたい", "HANDOFF.mdのひな形を使って、次の人が迷わず作業を再開できるか試します。"),
        ("ai-invoice-duplicate-check", "請求書と台帳を照合したい", "英字のOと数字の0で判定が分かれた例。手元のAIと表計算で同じ16件を確かめます。"),
    ]),
    "shippai": ("AI導入前のチェックリスト", [
        ("ai-failure-cases-own", "人に戻す条件を決めたか", "担当者が迷う場面まで任せる前に、実際に起きた12件を点検。対象業務の選び方から見直します。"),
        ("batch-414-failure", "少量で試し、止める条件を決めたか", "553件中414件が失敗した一括処理。使うモデルと処理件数を、開始時に確認します。"),
        ("sns-crosspost-only-one-published", "完了報告を別の方法で確認できるか", "SNSなら管理画面の「投稿済み」に加え、読者が見る公開ページを媒体ごとに確認します。"),
        ("ad-results-per-cost-not-timing", "比較する条件をそろえたか", "広告費と申込数を計算機に入れて、同じ金額で何件獲得できたか比べます。"),
    ]),
    "naka": ("検索と表示を点検する3つの視点", [
        ("toe-ctr-zero-clicks", "1　表示とクリックをページの種類別に比べる", "10位以内の155ページを集計。掲載順位に加え、一覧と個別ページのクリック率を比べました。"),
        ("toe-fix-worked-70percent", "2　修正が届いた件数を数え直す", "説明文を変えても、2段落目を取り出せない131件は以前のまま。反映漏れをどう見つけたかを追います。"),
        ("toe-own-visibility-10", "3　同名の別サイトと混ざっていないか", "サービス名に会社名を添え、参照先のURLと、回答に書かれた運営元を見比べます。"),
    ]),
}

# 3媒体・姉妹サイトへのリンクは置かない（同じ運営の量産サイト群の印になるため）
SISTER_MEDIA = None
PROOF_STATS: list[dict] = []
REDIRECTS = {"mitsumori-mail-ai": "jissen-mitsumori-agent"}

LANGS = ["ja"]
DEFAULT_LANG = "ja"
NEWS_SOURCES: list[dict] = []
NEWS_LIST_LIMIT = 0
PAGE_SIZE = 24
HTTP_TIMEOUT = 20
USER_AGENT = "AIoni/1.0 (+https://ai-oni.jp/about/)"

ROI_TITLE = "AI導入の費用対効果シミュレーター｜無料で回収期間を計算"
ROI_DESCRIPTION = "人の再確認や修正に何分までかけられるかを逆算。月の損益分岐件数、初期費用の回収期間、1年目のROIを計算し、確認が長引いた場合と比較できます。無料・登録不要でCSV保存にも対応。"
