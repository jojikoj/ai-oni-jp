"""問い合わせ導線と広告メニューの定義。

このサイトの目的は「製造業からの広告掲載・相談を獲得すること」。
コンテンツをいくら積んでも受け皿がなければ成果はゼロなので、
用件別の問い合わせ導線と、広告主向けの媒体情報をここで一元管理する。

静的サイトのためサーバー側でフォームを受けられない。
mailto: に件名と本文を事前入力し、送信のハードルを下げる方式をとる。
"""
from __future__ import annotations

import urllib.parse

from . import config


def mailto(subject: str, body: str = "") -> str:
    """かつてmailto導線を出していた名残。

    サイト上にメールアドレスを出さない方針にしたため、
    問い合わせページへのリンクを返す。
    """
    return "../contact/"


# --- 用件別の問い合わせ ------------------------------------------------
_BODY_COMMON = "\n\n――――――――――\n貴社名：\nご担当者名：\nご連絡先：\n\nご用件：\n"

# 並び順は問い合わせフォームの「ご用件」の選択肢の順になる（先頭が初期選択）。
# 2026-11-29: 先頭が「広告掲載について」で、サイトの目的である TOE への依頼
# （AIエージェント開発・ホームページ制作）の選択肢が無かった。依頼の2つを先頭に足し、
# 広告掲載は最後に回した。記事末バナー（?service=aeo|dounyu）が選ぶ
# 「AI導入のご相談」「AI検索対策（AEO）のご相談」の文言は contact.html と一致させたまま変えない。
CONTACT_KINDS = {
    "ja": [
        {
            "label": "AIエージェント開発のご相談",
            "desc": "業務を自動で進めるAIエージェント・社内ツールの開発のご相談。",
            "subject": "[AIの鬼] AIエージェント開発について",
            "body": "AIエージェントの開発を検討しています。"
                    "\n\n自動化したい業務：\n現在お使いのツール：\n" + _BODY_COMMON,
        },
        {
            "label": "ホームページ制作のご相談",
            "desc": "ホームページの新規制作・リニューアルのご相談。",
            "subject": "[AIの鬼] ホームページ制作について",
            "body": "ホームページの制作を検討しています。"
                    "\n\n現在のサイトURL（あれば）：\n" + _BODY_COMMON,
        },
        {
            "label": "AI導入のご相談",
            "desc": "社内のどの業務からAIを入れるか、何が現実的かのご相談。",
            "subject": "[AIの鬼] AI導入について",
            "body": "社内へのAI導入を検討しています。"
                    "\n\n従業員数：\n検討中の業務（例：問い合わせ対応、書類作成）：\n"
                    "現在お使いのツール：\n" + _BODY_COMMON,
        },
        {
            "label": "AI検索対策（AEO）のご相談",
            "desc": "ChatGPT や AI Overviews に自社が出てくるかの調査と対策。",
            "subject": "[AIの鬼] AI検索対策について",
            "body": "AI検索での見え方を調べたいです。"
                    "\n\n自社サイトURL：\n調べたい検索語（例：業種＋地域）：\n"
                    + _BODY_COMMON,
        },
        {
            "label": "取材・情報提供",
            "desc": "記事化のご提案、プレスリリース、掲載内容の訂正依頼。",
            "subject": "[AIの鬼] 取材・情報提供",
            "body": "情報提供・取材のご連絡です。" + _BODY_COMMON,
        },
    ],
    "en": [
        {
            "label": "Advertising",
            "desc": "Sponsored articles and PR placement.",
            "subject": "[AIoni] Advertising inquiry",
            "body": "I would like to discuss advertising on AIoni.\n\nCompany:\nName:\nContact:\n",
        },
        {
            "label": "AI adoption",
            "desc": "Where to start with AI in your own operations.",
            "subject": "[AIoni] AI adoption",
            "body": "We are considering adopting AI.\n\nCompany:\nName:\nContact:\n",
        },
        {
            "label": "Press & tips",
            "desc": "Story suggestions, press releases, and corrections.",
            "subject": "[AIoni] Press / tip",
            "body": "I have information to share.\n\nCompany:\nName:\nContact:\n",
        },
    ],
}


def contact_kinds(lang: str) -> list[dict]:
    out = []
    for k in CONTACT_KINDS.get(lang, CONTACT_KINDS["ja"]):
        item = dict(k)
        item["href"] = mailto(k["subject"], k["body"])
        out.append(item)
    return out


# --- 媒体情報（広告主向け）--------------------------------------------
# 読者数ではなく読者の質で構成する。
# PVを誇示できる段階ではないため、誇張せず現状を正確に示す。
AD_AUDIENCE = {
    "ja": [
        "社内のAI活用をどこから始めるか検討している中小企業の経営者",
        "AIツールの選定・導入を任されている情報システム担当",
        "業務効率化の手段としてAIを調べている管理部門・現場責任者",
        "顧客にAIを提案する立場の士業・コンサルタント・SIer",
    ],
    "en": [
        "Executives at small and mid-sized companies deciding where to start with AI",
        "IT staff responsible for selecting and deploying AI tools",
        "Managers researching AI as a way to improve operations",
        "Consultants and integrators who propose AI to their own clients",
    ],
}


AD_MENU = {
    "ja": [
        {
            "name": "タイアップ記事",
            "price": "20万円〜／本",
            "desc": "貴社のツール・サービスを、導入を検討する読者の視点で解説する記事を"
                    "編集部が制作します。広告然としたPRではなく、読み物として成立する"
                    "内容にすることで読了率を確保します。"
                    "記事は掲載後も資産として残り、検索経由で継続的に読まれます。",
        },
        {
            "name": "一覧ページ PR枠",
            "price": "月額1万円〜",
            "desc": "ニュース一覧の上部に固定表示し、ロゴ・説明文・問い合わせ導線を付与します。"
                    "AIツールを比較検討している読者に、優先的に露出します。",
        },
        {
            "name": "レポート・調査の共同制作",
            "price": "個別見積",
            "desc": "AI導入の実態に関する調査レポートを共同で制作し、貴社名義で公開します。"
                    "リード獲得を目的とする場合に適します。",
        },
    ],
    "en": [
        {
            "name": "Sponsored article",
            "price": "From \u00a5200,000",
            "desc": "Our editorial team writes an article explaining your product "
                    "from the perspective of a reader evaluating adoption.",
        },
        {
            "name": "PR placement",
            "price": "From \u00a510,000/month",
            "desc": "Featured placement at the top of the news index with logo "
                    "and inquiry link.",
        },
        {
            "name": "Co-produced research",
            "price": "On request",
            "desc": "We co-produce and publish research reports under your name.",
        },
    ],
}


def ad_mailto() -> str:
    return mailto(
        "[AIの鬼] 広告掲載について",
        "AIの鬼への広告掲載を検討しています。"
        "\n\n希望メニュー（タイアップ記事／PR枠／レポート共同制作）：\n"
        "ご検討中の時期：\n" + _BODY_COMMON,
    )


# --- 運営会社ページ ---------------------------------------------------
# 「誰が何のために書いているか」を明示する。
# 匿名のまとめサイトと同じ扱いを受けないための、実務上の必須要素。

# 同名の別アカウントとの取り違えを、読者・検索エンジン・AIの三者に対して解く。
# 「AIの鬼」はAIイラスト作家の名義としても先行して使われており、
# 2026-07-30 の実測では指名検索「AIの鬼」でこのサイトは平均6.2位、
# 「AIの鬼 閉鎖」という検索まで届いていた（=別アカウントを探している人）。
# ここで名乗りを固定するのが、構造化データ以前にまず効く手。
ABOUT_IDENTITY = {
    "ja": [
        "このサイト「AIの鬼」（AIoni／ai-oni.jp）は、"
        "株式会社TOE（福岡市・Web制作／AI開発）が運営するAI実践・実測メディアです。"
        "2026年12月14日に ai-oni.com から移転し、旧サイトは公開を終了しました。現在の公式サイトは ai-oni.jp です。",
        "同じ「AIの鬼」という名前は、当サイト以外でも使われています。"
        "AIイラストの制作者名義として使われているほか、"
        "「AI鬼管理」という名称のサービスを別の会社が提供しています。"
        "当サイトはそれらとは一切関係がありません。",
        "記事の署名「中島高次」は、運営者である株式会社TOE代表（小嶋譲司）のペンネームです。"
        "比較実測、練習問題、サイト運営上の検証は「AIの鬼編集部」名義でも公開しています。",
    ],
}

ABOUT_WHY = {
    "ja": [
        "株式会社TOEは福岡を拠点に、Web制作とAI開発を手がけています。"
        "中小企業のお客様から「AIを使いたいが、実際に何が起きるのか分からない」という声を"
        "繰り返し聞いてきました。",
        "AIの使い方の一般論は、すでにたくさん書かれています。"
        "足りないのは、AIに仕事を任せたとき実際に何が起きたか、"
        "どこで失敗して、どう直したかという記録です。",
        "AIの鬼では、当社の記録と、読者が同じ条件で試せる架空の例を分けて紹介します。"
        "うまくいったことも、失敗したことも書きます。",
    ],
}

# 記事の作り方（AIをどう使っているか）。誰が・どうやって・なぜ書いたかを隠さない。
HOW_WE_WRITE = {
    "ja": [
        "比較実測は、先に判定の基準を決め、架空の例を実際にAIに渡した結果です。指示文と回答の値、試行回数を公開し、再計算できるようにしています。下書きと検算にもAIを使います。",
        "AIの鬼編集部の練習問題は、公式発表をもとにAIを活用して作成しています。例題のデータは架空で、実際の利用結果とは区別しています。",
        "中島高次の実践記録は、当社の作業記録で確認できる出来事を扱います。"
        "作業記録に無い出来事や結末は書きません。",
        "実践記録の下書きにはAIを使っています。下書きは公開の前に3つの点検を通します。"
        "①名前・地名・日付・金額が残っていないかの機械の点検、"
        "②記事だけを読んで関係先を特定できてしまわないかの点検、"
        "③元の出来事と照らして、元に無いことを足していないかの点検です。"
        "1つでも通らなければ公開しません。",
        "お客さんや関係先が特定されないよう、業種・時期・数字・やり取りの細部は変えています。"
        "起きたことの流れと、技術の説明は変えません。",
        "外部の調査や料金を書くときは、出どころ（公式の資料）を記事の中に示します。",
        "2026年12月の引っ越しのとき、旧サイトの記事を1本ずつ作業記録と照らし、"
        "確かめられなかった記事と、AIが一般論を書いた記事は持ってこずに削除しました。",
    ],
}

EDITORIAL_POLICY = {
    "ja": [
        "事実と推測を分けて書きます。断定できないことは断定しません。",
        "誇張しません。うまくいかなかったことも、そのまま書きます。",
        "確認を終えた記事から掲載し、公開日と内容を改訂した日を記事に表示します。",
        "誤りの指摘は歓迎します。確認のうえ訂正し、記事に更新日を残します。",
        "運営元を隠しません。AIの鬼は株式会社TOEが運営し、"
        "AIエージェント開発・ホームページ制作・AI活用支援を事業としています。"
        "中立の第三者ではなく、利害のある当事者が書いているメディアです。"
        "そのうえで、受注に有利だからという理由で記事の結論を変えることはしません。",
    ],
}


# --- 記事末の相談バナー --------------------------------------------------
#
# 2026-08-01 実測: 記事213本・ニュース619本のすべてに問い合わせ導線が
# 一つも無かった。読んだ人が次に取れる行動が「戻る」しかない状態で、
# 記事をいくら増やしても相談は発生しない。
#
# 入口は2商材に分け、受け皿(/contact/)は共通にする。どちらを出すかは
# 記事の内容で決める（build.py の cta_kind）。文面は診断オファー型
# ——「相談してください」ではなく「まず現状を測りましょう」——にする。
# 検討の初期段階にいる読者にとって、そちらの方が敷居が低い。
#
# 書けることしか書かない。無料の実測・相談は実際に提供している範囲に限る。
CTA_BANNERS = {
    "ja": {
        # AI検索(AEO)対策。観測所の記事や、AI検索・AEOを扱った記事に出す。
        "aeo": {
            "eyebrow": "AI検索対策",
            "title": "ChatGPT に自社の名前は出てきますか",
            "body": "お客様が AI に質問したとき、自社が答えに出るかどうかを"
                    "実際に測ります。出ない場合は、どの記述が足りないのかまで"
                    "お伝えします。",
            "action": "無料でAI検索の見え方を調べる",
        },
        # AI社内導入。本命。上記に当てはまらない記事すべてに出す。
        "dounyu": {
            "eyebrow": "AI導入相談",
            "title": "自社のどの業務からAIを入れるべきか",
            "body": "株式会社TOEが自社で実際に動かしている仕組みをもとに、"
                    "御社の業務のどこから始めるのが現実的かをご相談いただけます。"
                    "売り込みはしません。",
            "action": "無料で相談する",
        },
    },
}


def cta_banner(kind: str, lang: str = "ja") -> dict | None:
    """記事末に出す相談バナーの文面。未定義の言語・種別なら None。"""
    return CTA_BANNERS.get(lang, CTA_BANNERS["ja"]).get(kind)
