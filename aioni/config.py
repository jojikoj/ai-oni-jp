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
HOME_TITLE = "AIの鬼 | 中小企業のAI実践・実測ラボ（株式会社TOE）"
HERO_BRAND = ""
HERO_BRAND_SUB = "中小企業のAI実践・実測ラボ"

# 公式アカウント（同じ主体であることを確かめたものだけ）。
# 旧サイトは gtoe.info と note を入れていたが、sameAs は「同じもの」を指す欄。
# 運営会社は publisher / parentOrganization で示し、ここには入れない。
SITE_SAME_AS: list[str] = []

SITE_DESCRIPTION = {
    "ja": "株式会社TOE（福岡市・Web制作／AI開発）が、自社の業務でAIを動かして実際に起きたことを"
          "記録するメディア。うまくいった話も失敗も、作業記録をもとに書いています。"
          "記録で確かめられない記事は載せません。",
}
HOME_META_DESCRIPTION = {
    "ja": "中小企業がAIを仕事に入れると実際どうなるか。株式会社TOEが自社で動かして"
          "起きたこと・失敗・直し方を、作業記録をもとに公開しています。",
}

# --- アクセス解析 -------------------------------------------------------
# GA4 プロパティ「AIの鬼」（546115235）のウェブストリームをそのまま使う。
# 引っ越し前後を同じプロパティで比べられる。新旧はホスト名（ai-oni.jp / ai-oni.com）で分ける。
GA4_MEASUREMENT_ID = os.environ.get("GA4_ID", "G-SNQPGVMWWW")

# Search Console（URL プレフィックスの所有権確認・メタタグ方式）と Bing の確認コード。
GOOGLE_SITE_VERIFICATION = "h0Paaf1WjmHW_tDwv0ZYd1hMywtDLD_mAqgkQCzOpSs"
BING_MSVALIDATE = "718C5ECC89904D3E06AE85EA7FBA31D6"

# ヒーロー帯のコピー（旧サイトと同じ）
HERO_COPY = ["これがAIのリアル", "鬼の仕事、隠さず報告"]
HERO_SUB = ("自社の業務でAIを実際に動かして起きたこと。"
            "成果も失敗も、そのまま出す。")
HERO_SUB_SP = "AIを実際に使って、成果も失敗も、そのままのリアル情報をお届け。"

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
        "desc": "株式会社TOEが自社の業務でAIを動かした記録。何をさせて、どうなったかを作業記録をもとに書く。",
        "eyebrow": "実践",
    },
    {
        "id": "shippai",
        "tag": "失敗の鬼",
        "name": "失敗の鬼",
        "desc": "AIに仕事を任せて実際に起きた失敗。原因と、次から何を決めておくかまで書く。",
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
        "desc": "AIと毎日仕事をしている中の人が、数えてみて分かったことの記録。",
        "eyebrow": "中身",
    },
]
CATEGORY_BY_TAG = {c["tag"]: c for c in ARTICLE_CATEGORIES}

# 旧サイトの取り下げの仕組み。新サイトでは記事ファイルを消せば済むので空のまま。
RETIRED_TAGS: set[str] = set()
RETIRED_SLUGS: set[str] = set()
GOOGLE_NOINDEX_SLUGS: set[str] = set()

# 署名は全記事これ（運営者＝株式会社TOE代表のペンネーム。運営者ページに明記）
ARTICLE_AUTHOR = "中島高次"

NEWS_DETAIL_PAGES = False
PAPERS_NOINDEX = True

# コーナー入口の「読み方」と「まず読む記事」。featured に無い分は新しい順で補う。
CATEGORY_HUB = {
    "jissen": {
        "howto": (
            "AI実践室は、株式会社TOEが自社の業務でAIを動かした記録です。"
            "何をAIに任せ、どこで人が手を入れたかを、作業記録をもとに書いています。"
            "うまくいかなかった件は「失敗の鬼」に分けて置いています。"
        ),
        "featured_label": "まず読む記事",
        "featured": [],
    },
    "shippai": {
        "howto": (
            "失敗の鬼は、AIに仕事を任せて当社で実際に起きた失敗の記録です。"
            "原因・気づいたきっかけ・直し方まで書き、"
            "「AIを入れるとき、先に何を決めておくか」に落としています。"
        ),
        "featured_label": "まず読む記事",
        "featured": [],
    },
    "aeo": {
        "howto": (
            "AEO対策室は、ChatGPT や Google の AI による概要に自社がどう出るかを、"
            "当社サイトで実際に測った記録です。測れていないことは「測れていない」と書きます。"
        ),
        "featured_label": "まず読む記事",
        "featured": [],
    },
    "shigoto": {
        "howto": (
            "AI仕事術は、公的な調査など出どころを確かめられる資料をもとに、"
            "中小企業がAIを仕事に入れるときの考え方をまとめたコーナーです。"
        ),
        "featured_label": "まず読む記事",
        "featured": [],
    },
    "naka": {
        "howto": "中の鬼は、AIと毎日仕事をしている中の人が、数えてみて分かったことの記録です。",
        "featured_label": "まず読む記事",
        "featured": [],
    },
}

# 3媒体・姉妹サイトへのリンクは置かない（同じ運営の量産サイト群の印になるため）
SISTER_MEDIA = None
PROOF_STATS: list[dict] = []
REDIRECTS: dict[str, str] = {}

LANGS = ["ja"]
DEFAULT_LANG = "ja"
NEWS_SOURCES: list[dict] = []
NEWS_LIST_LIMIT = 0
PAGE_SIZE = 24
HTTP_TIMEOUT = 20
USER_AGENT = "AIoni/1.0 (+https://ai-oni.jp/about/)"
