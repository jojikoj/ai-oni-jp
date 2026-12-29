"""SEO / AI検索（AEO）向けの出力を組み立てる。

生成物:
  - JSON-LD 構造化データ（schema.org）
  - RSS 2.0 フィード（日英）
  - llms.txt（サイトの案内用テキスト）
  - robots.txt（主要AIクローラを明示許可）
  - sitemap.xml（lastmod + hreflang相互リンク）

方針: 集約したニュースを自作記事のように見せない。
外部記事は ItemList として「リンク集」であることを構造化データ上も明示する。
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

from . import config, field, inbox, link_check, pilot, questions as work, results


# =====================================================================
#  JSON-LD
# =====================================================================
def _org(base: str) -> dict:
    """このメディアを運営する主体。

    「AIの鬼」という名前は先行する同名アカウント（AIイラスト作家）が
    占有しており、指名検索でこちらが1位を取れていない（2026-07-30 実測: 平均6.2位）。
    そこで別名・運営会社・所在地・編集方針の所在を構造化データで明示し、
    検索エンジンとAIが「どちらの AIの鬼 か」を判別できる手がかりを増やす。
    """
    node = {
        "@type": "Organization",
        "@id": f"{base}/#organization",
        "name": config.SITE_NAME,
        "alternateName": config.SITE_NAME_ALT,
        "url": f"{base}/",
        "description": config.SITE_DESCRIPTION["ja"],
        # 2026-08-01 まで static/img/ogp.png を指していたが、そのファイルは
        # 存在せず404だった。構造化データで実在しない画像を申告すると、
        # 検証で弾かれるうえ、AIや検索エンジンに誤った情報を渡すことになる。
        # 実在する識別画像（サイトのシンボル）に差し替えた。
        "logo": {
            "@type": "ImageObject",
            "url": f"{base}/static/img/oni-identity.jpg",
        },
        # 運営元を隠さないのが編集方針。構造化データ上も親会社を明示する。
        "parentOrganization": {
            "@type": "Organization",
            "name": config.COMPANY_NAME,
            "url": config.COMPANY_URL,
        },
        # 編集方針・運営情報の所在。メディアの信頼性評価で参照される。
        "publishingPrinciples": f"{base}/about/",
        "ownershipFundingInfo": f"{base}/about/",
    }
    if config.SITE_SAME_AS:
        node["sameAs"] = config.SITE_SAME_AS
    # 所在地は config.COMPANY_PROFILE の「福岡本社」から拾う（二重管理を避ける）。
    head_office = next(
        (v for k, v in config.COMPANY_PROFILE if k == "福岡本社"), "")
    if head_office:
        node["address"] = {
            "@type": "PostalAddress",
            "addressCountry": "JP",
            "addressRegion": "福岡県",
            "streetAddress": head_office,
        }
    return node


def _website(base: str, lang: str) -> dict:
    return {
        "@type": "WebSite",
        "@id": f"{base}/#website",
        "url": f"{base}/",
        "name": config.SITE_NAME,
        "alternateName": config.SITE_NAME_ALT,
        "description": config.SITE_DESCRIPTION[lang],
        "inLanguage": "ja-JP" if lang == "ja" else "en",
        "publisher": {"@id": f"{base}/#organization"},
    }


def _breadcrumb(base: str, trail: list[tuple[str, str]]) -> dict:
    """trail: [(名前, URL), ...]"""
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": url}
            for i, (name, url) in enumerate(trail, 1)
        ],
    }


def _item_list(name: str, items: list[dict], url_key="url", name_key="title") -> dict:
    """外部記事のリンク集。自作コンテンツと混同させない。"""
    return {
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(items),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "name": it.get(name_key) or "",
                "url": it.get(url_key) or "",
            }
            for i, it in enumerate(items[:30], 1)
            if it.get(url_key)
        ],
    }


def _article(base: str, a: dict, url: str, lang: str) -> dict:
    """自作の解説記事。これは正当に Article として表現できる。"""
    node = {
        "@type": "Article",
        "@id": f"{url}#article",
        "genre": a["evidence"],
        "headline": a.get("title", ""),
        "description": a.get("excerpt", ""),
        "inLanguage": "ja-JP" if lang == "ja" else "en",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "url": url,
        "publisher": {"@id": f"{base}/#organization"},
        "isAccessibleForFree": True,
    }
    node["isPartOf"] = {"@id": f"{base}/#website"}
    if a.get("trial"):
        node["isBasedOn"] = f"{base}/lab/#{a['trial']}"
    links = list(dict.fromkeys(re.findall(r'<a href="(https://[^"]+)"', a["html"])))
    # 運営社、関連サービス、写真のクレジットは本文の根拠資料と分ける。
    sources = [link.replace("&amp;", "&") for link in links
               if not link.startswith((base + "/", "https://gtoe.info/", "https://tent.baby/",
                                       "https://www.pexels.com/"))]
    if sources:
        node["citation"] = sources
    if a.get("editorial"):
        node["author"] = {"@type": "Organization", "name": a["author"], "url": f"{base}/about/"}
    elif a.get("author"):
        # 署名は人（ペンネーム）。紹介は運営者ページ（about/#author）に1か所。
        node["author"] = {"@id": f"{base}/about/#author"}
    # 記事の種別（front matter の tag）を機械にも渡す。
    # 「中の鬼」はエッセイ、「AI解体新書」は解説というように書き方が違うので、
    # これが無いと外から見たとき全部を同じ型（表・まとめ見出しが要る解説記事）
    # として扱うことになる。2026-08-05 の点検で実際にそう誤判定していた。
    if a.get("tag"):
        node["articleSection"] = a["tag"]
    if a.get("date"):
        node["datePublished"] = a["date"]
        # 加筆したら front matter の updated: が入る。無ければ公開日と同じ。
        node["dateModified"] = a.get("updated") or a["date"]
    if a.get("hero"):
        # schema.org の image は絶対URLでないと読まれない。
        # front matter には "article-xxx.jpg" とファイル名だけ書くので、
        # ここで static/img/ を付けた絶対URLに直す。
        hero = a["hero"]
        if not hero.startswith(("http://", "https://")):
            hero = f"{base}/static/img/{hero.lstrip('/')}"
        node["image"] = hero
    return node


def _news_detail(base: str, n: dict, url: str, description: str,
                 lang: str) -> dict:
    """集約ニュースの個別ページ。

    このページの中身は2種類ある。
      A) 編集部が書いた日本語の要約・解釈（body_long）がある
      B) 配信元の紹介文の引用と、出典リンクだけ

    A は「他社の記事を読んで書いた自分たちの文章」なので、
    NewsArticle として申告し、isBasedOn で元記事を指す。何をもとに書いたかが
    機械可読になり、元記事の複製ではないことも同時に示せる。
    B は自分たちの文章がないので Article を名乗らない。WebPage のまま、
    mainEntity で元記事を指すだけにする。

    → seo.py 冒頭の方針「集約したニュースを自作記事のように見せない」を守る。
    """
    src_org = {"@type": "Organization", "name": n.get("source") or ""}
    original = {
        "@type": "NewsArticle",
        "headline": n.get("title") or "",   # 原題（訳す前）
        "url": n.get("url") or "",
        "publisher": src_org,
    }

    body = (n.get("body_long") or "").strip()
    node: dict = {
        "@type": "NewsArticle" if body else "WebPage",
        "@id": url,
        "url": url,
        "headline" if body else "name": n.get("display_title") or "",
        "description": description,
        "inLanguage": "ja-JP" if lang == "ja" else "en",
        "isPartOf": {"@id": f"{base}/#website"},
        "isAccessibleForFree": True,
    }
    if n.get("published"):
        node["datePublished"] = n["published"]

    if body:
        # 書いたのは編集部。発行元はこのメディア。もとにしたのは配信元記事。
        node["author"] = {"@type": "Organization",
                          "name": f"{config.SITE_NAME} 編集部",
                          "url": f"{base}/about/"}
        node["publisher"] = {"@id": f"{base}/#organization"}
        node["isBasedOn"] = original
        node["citation"] = original
        node["mainEntityOfPage"] = {"@type": "WebPage", "@id": url}
        # 画像は自前のもの（イメージ図）だけ載せる。
        # 配信元からホットリンクしている写真は当社の画像ではないため入れない。
        if n.get("stock_image"):
            node["image"] = f"{base}/static/img/{n['stock_image']}"
    else:
        node["mainEntity"] = original
        node["publisher"] = {"@id": f"{base}/#organization"}

    return node


def _paper_reading(base: str, pr: dict, url: str, lang: str) -> dict:
    """arXiv論文の個別ページ。

    ここに載っているのは「編集部が英語要旨を読んで書いた日本語の解説」で、
    論文そのものではない。Article として申告し、isBasedOn で原論文
    （ScholarlyArticle）を指す。原論文を自作物として名乗らない。
    """
    original = {
        "@type": "ScholarlyArticle",
        "headline": pr.get("title_en", ""),
        "url": pr.get("url", ""),
        "publisher": {"@type": "Organization", "name": "arXiv"},
    }
    if pr.get("authors"):
        original["author"] = [{"@type": "Person", "name": a}
                              for a in pr["authors"][:8]]
    node = {
        "@type": "Article",
        "@id": url,
        "url": url,
        "headline": pr.get("title_ja", ""),
        "description": pr.get("one_line", ""),
        "inLanguage": "ja-JP" if lang == "ja" else "en",
        "author": {"@type": "Organization",
                   "name": f"{config.SITE_NAME} 編集部",
                   "url": f"{base}/about/"},
        "publisher": {"@id": f"{base}/#organization"},
        "isBasedOn": original,
        "citation": original,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "isPartOf": {"@id": f"{base}/#website"},
        "isAccessibleForFree": True,
    }
    if pr.get("published"):
        node["datePublished"] = pr["published"]
    return node


def _author(base: str) -> dict:
    return {
        "@type": "Person",
        "@id": f"{base}/about/#author",
        "name": config.ARTICLE_AUTHOR,
        "description": "株式会社TOE代表（小嶋譲司）のペンネーム。自社の仕事でAIを動かした記録を書いている。",
        "url": f"{base}/about/#author",
        "worksFor": {"@id": f"{base}/#organization"},
        "knowsAbout": ["生成AI", "AIエージェント", "業務の自動化", "ホームページ制作", "AI検索対策"],
    }


def _faq_page(faqs: list[dict]) -> dict:
    """FAQPage 構造化データ。

    回答エンジン（AI検索）は質問と回答の対を最も引用しやすいため、
    AEO上もっとも効果が高い構造化データのひとつ。
    """
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            }
            for f in faqs
        ],
    }


def _search_action(base: str, lang: str) -> dict:
    """サイト内検索。検索エンジンのサイトリンク検索ボックスに対応する。"""
    prefix = "" if lang == config.DEFAULT_LANG else f"{lang}/"
    return {
        "@type": "WebSite",
        "@id": f"{base}/#website",
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{base}/{prefix}search/?q={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }


# 記事が扱う主題を Wikidata に紐づける。
# AIや検索エンジンが「何についてのサイトか」を曖昧さなく解釈できるようにする。
TOPIC_ENTITIES = [
    {"@type": "Thing", "name": "Artificial intelligence", "sameAs": "https://www.wikidata.org/wiki/Q11660"},
    {"@type": "Thing", "name": "Machine learning", "sameAs": "https://www.wikidata.org/wiki/Q2539"},
    {"@type": "Thing", "name": "Large language model", "sameAs": "https://www.wikidata.org/wiki/Q115033245"},
    {"@type": "Thing", "name": "Generative artificial intelligence", "sameAs": "https://www.wikidata.org/wiki/Q117222789"},
    {"@type": "Thing", "name": "Deep learning", "sameAs": "https://www.wikidata.org/wiki/Q197536"},
]


def _datasets(base: str, trials: dict) -> list[dict]:
    """照合用ファイルが実在する実務テストだけを、データセットとして記載する。"""
    out = []
    for key, trial in trials.items():
        data, n = trial["data"], trial["count"]
        files = f"{base}/static/lab/{key}"
        modes = "と".join(trial["methods"].values())
        out.append({
            "@type": "Dataset", "@id": f"{base}/lab/#{key}", "url": f"{base}/lab/#{key}",
            "name": f"AIの鬼 実務テスト　{data['heading']}（{n}問）",
            "description": (f"{data['heading']}課題で、編集部が作成した架空の入力{n}件と事前の採点基準、"
                f"判定の理由を掲載。Claude Opus 5.6とGemini Hydrogenに{modes}で"
                f"各3回依頼し、全{n * len(data['runs'])}件の回答を収録しました。"),
            "creator": {"@id": f"{base}/#organization"}, "inLanguage": "ja",
            "datePublished": trial["article"]["date"], "temporalCoverage": data["tested"],
            "isAccessibleForFree": True, "isPartOf": {"@id": f"{base}/#website"},
            "subjectOf": {"@id": f"{base}/articles/{trial['article']['slug']}/#article"},
            "distribution": [
                {"@type": "DataDownload", "encodingFormat": "text/csv",
                 "contentUrl": files + "-answers.csv"},
                {"@type": "DataDownload", "encodingFormat": "application/json",
                 "contentUrl": files + "-results.json"},
            ],
        })
    return out


def build_jsonld(base: str, lang: str, page: str, *, trail=None,
                 news=None, papers=None,
                 articles=None, article=None, page_url="", faqs=None,
                 news_item=None, page_description="", paper=None, trials=None) -> str:
    """ページ種別に応じた JSON-LD を1つの @graph にまとめて返す。"""
    website = _website(base, lang)
    website["about"] = TOPIC_ENTITIES
    # サイト内検索を検索エンジンに知らせる
    website["potentialAction"] = _search_action(base, lang)["potentialAction"]
    graph: list[dict] = [_org(base), website]

    if trail:
        graph.append(_breadcrumb(base, trail))

    if faqs:
        graph.append(_faq_page(faqs))

    label = {"ja": {"news": "AIニュース", "papers": "研究動向", "articles": "AIの鬼の記事"},
             "en": {"news": "AI News", "papers": "Research", "articles": "Features"}}[lang]

    if page == "news" and news:
        graph.append(_item_list(label["news"], news))
    elif page == "papers" and papers:
        graph.append(_item_list(label["papers"], papers))
    elif page == "articles" and articles:
        graph.append({
            "@type": "ItemList",
            "name": label["articles"],
            "numberOfItems": len(articles),
            "itemListElement": [
                {"@type": "ListItem", "position": i, "name": a["title"],
                 "url": f"{base}/{'' if lang == config.DEFAULT_LANG else lang + '/'}articles/{a['slug']}/"}
                for i, a in enumerate(articles, 1)
            ],
        })
    elif page == "article" and article:
        graph.append(_article(base, article, page_url, lang))
        if article["slug"] == inbox.SLUG:
            dataset_url = page_url + "#inbox"
            graph[-1]["isBasedOn"] = [{"@id": dataset_url}]
            graph.append({
                "@type": "Dataset", "@id": dataset_url, "url": dataset_url,
                "name": "架空の受注メール29通の発注総数と受信順を照合した追試",
                "description": (
                    "16件の注文を含むメール29通を2種類のAIに渡し、並び順と業務ルールを変えた4条件で384件を照合。"
                    "差があった注文では指示を1行追加して別に96件を確認。各条件の指示、受信時刻、回答と基準を収録。"
                ),
                "creator": {"@id": f"{base}/#organization"}, "inLanguage": "ja",
                "datePublished": "2026-12-30", "temporalCoverage": "2026-12-30",
                "isAccessibleForFree": True, "subjectOf": {"@id": page_url+"#article"},
                "distribution": [{"@type": "DataDownload", "encodingFormat": mime,
                                  "contentUrl": f"{base}/static/inbox/{name}"}
                                 for name, mime in [(inbox.ARCHIVE, "application/zip"), ("answers.csv", "text/csv"),
                                                    ("receipts.csv", "text/csv"), ("reference.csv", "text/csv")]],
            })
        if article["slug"] == "toe-own-visibility-10":
            dataset_url = page_url + "#by-question"
            routes_url = page_url + "#read-path"
            graph[-1]["isBasedOn"] = [{"@id": dataset_url}, {"@id": routes_url}]
            graph.append({
                "@type": "Dataset", "@id": dataset_url, "url": dataset_url,
                "name": "AI検索で開けた自社サイトのリンク　4問と24回答の記録",
                "description": (
                    "社名のある質問1問と社名のない質問3問を、ClaudeとGeminiのウェブ検索で同日に3回ずつ調査。"
                    "それぞれの質問、時刻、回答に出た当社URLと該当ページまで開けたかを収録。"
                ),
                "creator": {"@id": f"{base}/#organization"}, "inLanguage": "ja",
                "datePublished": "2026-12-29", "temporalCoverage": "2026-12-29",
                "isAccessibleForFree": True, "subjectOf": {"@id": page_url+"#article"},
                "distribution": [{"@type":"DataDownload", "encodingFormat":"text/csv",
                                  "contentUrl": f"{base}/static/{link_check.PUBLIC_CSV}"}],
            })
            graph.append({
                "@type": "Dataset", "@id": routes_url, "url": routes_url,
                "name": "ウェブ検索機能でたどれた37ページの見出しとリンク元",
                "description": (
                    "運営会社の紹介からAIの鬼のリンクをたどり、37ページの本文見出しを公開版と照合。"
                    "うち5ページについて、同じ検索機能にURLを直接指定した結果も収録。AIの回答での引用件数は含まない。"
                ),
                "creator": {"@id": f"{base}/#organization"}, "inLanguage": "ja",
                "datePublished": "2026-12-29", "temporalCoverage": "2026-12-29",
                "isAccessibleForFree": True, "subjectOf": {"@id": page_url+"#article"},
                "distribution": [{"@type":"DataDownload", "encodingFormat":"text/csv",
                                  "contentUrl": f"{base}/static/ai-search-routes-20261229.csv"}],
            })
    elif page == "news_detail" and news_item:
        graph.append(_news_detail(base, news_item, page_url,
                                  page_description, lang))
    elif page == "paper" and paper:
        graph.append(_paper_reading(base, paper, page_url, lang))
    elif page == "about":
        graph.append({"@type": "AboutPage", "@id": f"{base}/about/",
                      "url": f"{base}/about/", "name": "運営者・記事の作り方",
                      "about": {"@id": f"{base}/#organization"},
                      "isPartOf": {"@id": f"{base}/#website"}})
    elif page == "results":
        url = f"{base}/lab/results/"
        graph.append({"@type": "CollectionPage", "@id": url+"#page", "url": url,
                      "name": results.TITLE, "description": results.DESCRIPTION, "inLanguage":"ja-JP",
                      "isPartOf":{"@id":f"{base}/#website"}, "mainEntity":{"@id":url+"#dataset"}})
        graph.append({"@type":"Dataset", "@id":url+"#dataset", "url":url,
                      "name":"AIの鬼　実務56問の判定記録（672件）", "description":results.DESCRIPTION,
                      "creator":{"@id":f"{base}/#organization"}, "datePublished":"2026-12-29",
                      "temporalCoverage":"2026-12-29", "isAccessibleForFree":True, "inLanguage":"ja",
                      "isBasedOn":[f"{base}/lab/#{k}" for k in trials],
                      "distribution":[{"@type":"DataDownload", "encodingFormat":kind,
                                       "contentUrl":f"{base}/static/lab/{filename}"} for kind,filename in
                                      [("text/csv", results.CSV_FILE), ("application/zip", results.ZIP_FILE)]]})
    elif page in ("lab", "check", "pilot"):
        from .i18n import t
        name = field.LAB_TITLE if page == "lab" else t("check.title", lang)
        desc = field.LAB_DESCRIPTION if page == "lab" else t("check.subtitle", lang)
        if page == "pilot":
            name, desc = pilot.TITLE, pilot.DESCRIPTION
        graph.append({"@type": "WebApplication", "@id": f"{base}/{page}/#tool",
                      "url": f"{base}/{page}/", "name": name, "description": desc,
                      "inLanguage": "ja-JP", "applicationCategory": "BusinessApplication",
                      "operatingSystem": "Any", "isAccessibleForFree": True,
                      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                      "isPartOf": {"@id": f"{base}/#website"}})
        if page == "lab" and trials:
            graph += _datasets(base, trials)
            graph.append({
                "@type": "LearningResource", "@id": f"{base}/lab/#paper",
                "name": "AIの回答をどう確かめる？　実務演習12問と答え合わせ",
                "description": "架空の受注、価格改定、請求書、会議メモを各3問。4ページの問題と4ページの解説・応用・記録用紙。",
                "url": f"{base}/lab/#paper", "inLanguage": "ja",
                "isAccessibleForFree": True, "datePublished": "2026-12-30",
                "creator": {"@id": f"{base}/#organization"},
                "learningResourceType": "演習問題と解説",
                "isBasedOn": [f"{base}/lab/#{k}" for k in trials],
                "encoding": {"@type": "MediaObject", "encodingFormat": "application/pdf",
                             "contentUrl": f"{base}/static/ai-oni-workbook-12.pdf"},
            })
    elif page == "roi":
        graph.append({"@type": "WebApplication", "@id": f"{base}/roi/#calculator",
                      "url": f"{base}/roi/", "name": config.ROI_TITLE,
                      "description": config.ROI_DESCRIPTION, "inLanguage": "ja",
                      "applicationCategory": "BusinessApplication", "operatingSystem": "Any",
                      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
                      "isPartOf": {"@id": f"{base}/#website"}})
    elif page == "contact":
        graph.append({"@type": "ContactPage", "@id": f"{base}/contact/",
                      "url": f"{base}/contact/", "name": "お問い合わせ",
                      "isPartOf": {"@id": f"{base}/#website"}})

    # 記事の書き手（ペンネーム）。記事ページと運営者ページで同じ @id を使う。
    if page in ("article", "about"):
        graph.append(_author(base))

    return json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


# =====================================================================
#  RSS フィード
# =====================================================================
def _rfc822(value: str, fallback: datetime) -> str:
    """RSS の pubDate 用に RFC 822 形式へ直す。

    記事は "2026-08-01"、ニュースは ISO 8601 の日時文字列で持っている。
    読めなければビルド時刻に落とす（日付が無いより、おおよそでもある方が
    RSSリーダーは正しく並べられる）。
    """
    v = (value or "").strip()
    if v:
        try:
            dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if dt.tzinfo is None:                 # 日付だけの記事は日本時間の朝として扱う
                dt = dt.replace(hour=9, tzinfo=timezone(timedelta(hours=9)))
            return format_datetime(dt)
        except ValueError:
            pass
    return format_datetime(fallback)


def build_feed(base: str, lang: str, articles: list[dict], news: list[dict],
               build_dt: datetime) -> str:
    """自作記事＋集約ニュース見出しのRSS。ニュースは元記事へリンクする。

    pubDate について（2026-08-01 追加）:
      234件すべてに pubDate が無かった。RSS リーダーは pubDate で
      新着を判定し並べるため、無いと「どれが新しいか」が伝わらない。
      記事は front matter の日付、ニュースは配信日時を入れる。
    """
    prefix = "" if lang == config.DEFAULT_LANG else f"{lang}/"
    self_url = f"{base}/{prefix}feed.xml"
    title = f"{config.SITE_NAME} — {config.SITE_TAGLINE[lang]}"

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">',
        "<channel>",
        f"<title>{escape(title)}</title>",
        f"<link>{base}/{prefix}</link>",
        f"<description>{escape(config.SITE_DESCRIPTION[lang])}</description>",
        f"<language>{'ja' if lang == 'ja' else 'en'}</language>",
        f"<lastBuildDate>{format_datetime(build_dt)}</lastBuildDate>",
        f'<atom:link href="{self_url}" rel="self" type="application/rss+xml"/>',
    ]

    # 自作記事。RSS は新しい順に並べる（サイト内の表示順は order で決めて
    # いるが、フィードの読者が期待するのは「新着が上」であるため）。
    # 並べ替えも pubDate も公開日で揃える。RSS の pubDate は「公開日時」で、
    # 更新日を入れる標準の要素は RSS 2.0 に無い。片方を updated にすると
    # 「日付は7-19なのに位置は8-01のグループ」というちぐはぐな並びになる。
    # 更新日は sitemap の lastmod と JSON-LD の dateModified で伝えている。
    for a in sorted(articles, key=lambda x: x.get("date") or "", reverse=True):
        url = f"{base}/{prefix}articles/{a['slug']}/"
        parts += [
            "<item>",
            f"<title>{escape(a['title'])}</title>",
            f"<link>{url}</link>",
            f"<guid isPermaLink=\"true\">{url}</guid>",
            f"<description>{escape(a.get('excerpt', ''))}</description>",
            f"<pubDate>{_rfc822(a.get('date', ''), build_dt)}</pubDate>",
        ]
        if a.get("author"):
            parts.append(f"<dc:creator>{escape(a['author'])}</dc:creator>")
        parts.append("</item>")

    # 集約ニュース（元記事へのリンク。出典を明記する）
    for n in news[:25]:
        if not n.get("url"):
            continue
        t = n.get(f"title_{lang}") or n.get("title") or ""
        d = n.get(f"summary_{lang}") or n.get("summary") or ""
        parts += [
            "<item>",
            f"<title>{escape(t)}</title>",
            f"<link>{escape(n['url'])}</link>",
            f"<guid isPermaLink=\"true\">{escape(n['url'])}</guid>",
            f"<description>{escape(d)}</description>",
            f"<pubDate>{_rfc822(n.get('published', ''), build_dt)}</pubDate>",
        ]
        if n.get("source"):
            parts.append(f"<source url=\"{escape(n['url'])}\">{escape(n['source'])}</source>")
        parts.append("</item>")

    parts += ["</channel>", "</rss>"]
    return "\n".join(parts)


# =====================================================================
#  llms.txt — AI検索向けのサイト説明
# =====================================================================
def build_llms_txt(base: str, articles_ja: list[dict], articles_en: list[dict]) -> str:
    """HTMLの案内を、記事の種類を保ったままテキストでも読めるようにする。"""
    out = [f"# {config.SITE_NAME}", "", "> " + config.SITE_DESCRIPTION["ja"], "",
           f"公式サイトは {base}/ 。運営元は株式会社TOE（福岡市、{config.COMPANY_URL}）。",
           "自社の記録には関係先の特定を防ぐため細部を変えたものがあります。",
           "比較実測は架空の課題に対する実際の回答です。練習問題・試算は導入実績ではありません。",
           "", "## 調べる・試す", "",
           f"- [仕事の質問から探す]({base}/articles/#work-questions): 受注、経理、議事録、在庫、広告などの16の質問と判断例",
           f"- [実務演習12問と解説]({base}/static/ai-oni-workbook-12.pdf): 56問からの抜粋。A4の配布用に問題と解説を分けた8ページ",
           f"- [実務テスト56問]({base}/lab/): 架空の問題と指示文、採点、2つの回答の比較、判定理由、採点結果の保存",
           f"- [56問の回答比較]({base}/lab/results/): 全672件の判定と、差があった3問。番号ごとに参照できます。",
           f"- [受注メール29通の追試]({base}/{inbox.HERE}): 変更相談の扱いとメールの並びを変え、発注総数と受信順を照合。"
           f"[指示と全回答]({base}/static/inbox/{inbox.ARCHIVE})",
           f"- [請求書の追試]({base}/lab/#trace): 画像から書き写した番号、該当行、判定を分けて採点",
           f"- [業務自動化の点検表]({base}/pilot/): 予定、開始、完了、受取確認を数える稼働記録のExcelと、自社の失敗12件から作った点検表のCSV",
           f"- [AI導入の費用対効果]({base}/roi/): 人が確認する時間を含めた試算",
           f"- [広告費と申し込みの比較]({base}/articles/ad-results-per-cost-not-timing/#ad-compare): 1万円あたりの申込数と申込1件あたりの広告費を比較",
           f"- [AIを使った広告制作の費用対効果]({base}/articles/ad-results-per-cost-not-timing/#marketing-roi): 成約、AI料金、人の制作・確認時間を含めた差額と、同額を残すのに必要な成約件数を試算",
           f"- [HANDOFF.mdの書き方とひな形]({base}/articles/toe-handoff-board/#handoff-test): 校正と請求書の引き継ぎ例、Markdownのひな形",
           f"- [AI検索での見え方]({base}/check/): 会社名を基にした参考調査。社名の有無でリンク先を比べる[記録表]({base}/check/#link-check)",
           f"- [記事一覧]({base}/articles/): 仕事と記事の種類で絞り込み",
           f"- [運営者と編集方針]({base}/about/)", f"- [よくある質問]({base}/faq/)",
           f"- [訂正のご連絡・ご相談]({base}/contact/)", f"- [RSS]({base}/feed.xml)",
           f"- [記事の本文とよくある質問]({base}/llms-full.txt)", ""]
    for evidence in dict.fromkeys(a["evidence"] for a in articles_ja):
        out.extend([f"## {evidence}", ""])
        for a in articles_ja:
            if a["evidence"] == evidence:
                out.append(f"- [{a['title']}]({base}/articles/{a['slug']}/): {a['excerpt']}")
        out.append("")
    return "\n".join(out)


def build_search_index(lang: str, news: list[dict], papers: list[dict],
                       articles: list[dict], faqs: list[dict]) -> str:
    """検索するページでだけ読み込む。本文、仕事の別名、確認問題まで含める。"""
    from .i18n import t
    trials = field.read_trials({a["slug"]:a for a in articles})
    questions = {c["id"]: f'{results.LABELS[key]}　{c["input"]}' for key,tv in trials.items()
                 for c in tv["data"]["cases"]}
    idx = [
        {"t": "自社のAIを試して採点する実務テスト56問", "d": field.LAB_DESCRIPTION, "u": "lab/", "k": "tool",
         "terms": field.LAB_TITLE+" 比較 検証 社内研修 研修資料 結果の採点 練習本 教材 ドリル 問題集 ワークブック 実務演習12問 配布用 印刷 PDF 解説 冊子 価格改定 見積もり メール 会議 端数 指示文 プロンプト 請求書 照合 画像 判定 Excel 二重登録 2つの回答を比べる 練習問題 例題 解答 採点結果を保存"},
        {"t": results.TITLE, "d": results.DESCRIPTION, "u":"lab/results/", "k":"tool", "label":"回答比較", "cases":questions, "terms":" ".join(questions),
         "body":"単価 入力ルール 価格改定 端数 P03 4,648円 P10 8,798円 D12 請求番号 LO-74 L0-74 38,500円 応答 CSV ZIP 追試"},
        {"t": pilot.TITLE, "d": pilot.DESCRIPTION, "u": "pilot/", "k": "tool",
         "terms": "失敗事例 事務 自動化 点検表 確認 チェックリスト 止める条件 稼働記録 無料 Excel エクセル テンプレート ひな形 ひな型 雛形 稼働回数 再実行 稼働ログ 実施状況 記録用紙",
         "body": " ".join(" ".join(item[1:]) for item in pilot.ITEMS)},
        {"t": config.ROI_TITLE, "d": config.ROI_DESCRIPTION, "u": "roi/", "k": "tool",
         "terms": "費用対効果 試算 ROI 人件費 計算機 無料ツール 確認時間 再確認"},
        {"t": "AI検索チェック｜会社名から回答と参照先を調べる", "d": t("check.subtitle",lang), "u": "check/", "k": "tool",
         "terms": t("check.title",lang)+" 社名 AI検索 AEO 引用 診断 指名検索 会社名 公式サイト ホームページ チェック 点数 取引先 顧客 自社の紹介 会社の候補 サービス"},
        {"t": "AI検索での自社の見え方を比べるリンク確認表", "u": "check/#link-check", "k": "tool",
         "d": "社名を入れずに調べる場合と、社名を入れる場合で、AIの回答リンクから自社の該当ページを開けたかを記録するツールです。",
         "terms": "社名なし AEO 引用 会社名 リンク切れ 自動転送 事例 URL 指名検索 記録 リンク先"},
        {"t": "運営者と記事の作り方", "d": config.SITE_DESCRIPTION["ja"], "u": "about/", "k": "guide",
         "terms": "運営会社 著者 編集方針 公式サイト 株式会社TOE " + config.ARTICLE_AUTHOR},
        {"t": "よくある質問", "d": "記事の引用、料金、同名のサービス、旧サイトからの移転について", "u": "faq/", "k": "guide"},
        {"t": "お問い合わせ", "d": "記事の訂正やAI活用のご相談", "u": "contact/", "k": "guide", "terms": "お問い合わせ 問合せ 問い合わせ 訂正依頼 連絡先 連絡フォーム"},
    ]
    faq_terms = {
        "faq-about": "運営元 公式サイト 公式URL",
        "faq-frequency": "毎週 更新頻度 掲載頻度 公開頻度 更新日 新着記事",
        "faq-missing": "古いURL 旧URL 以前の記事 前のサイト 昔の記事 古いサイト 旧サイト 旧ドメイン 移転先 ページ ホームページ 開けない 開けません 開かない 404 リンク切れ",
    }
    for row in faqs:
        idx.append({"terms": faq_terms.get(row["id"], ""), "t": row["q"], "d": row["a"], "u": "faq/#" + row["id"],
                    "k": "faq", "label": "よくある質問"})
    for a in articles:
        q = a.get("practice") or {}
        content = " ".join([a["plain"], q.get("question",""), *q.get("choices",[]), q.get("reason","")])
        # 見出しや表の区切り記号を読み上げたり、検索結果の抜粋に表示したりしない。
        content = re.sub(r"(?m)^#{2,6} +", "", content)
        content = re.sub(r"(?m)^\|(?:\s*:?-+:?\s*\|)+$", "", content)
        content = re.sub(r"(?m)^\| (.*?) \|$", lambda m: m.group(1).replace(" | ", "、")+"。", content)
        idx.append({"t": a["title"], "d": a.get("excerpt", ""), "label": a["evidence"], "topic": a["short"],
                    "u": f"articles/{a['slug']}/", "k": "article", "date": a["date"],
                    "terms": " ".join([a["seo_title"], a["keywords"], a["tag"], a["author"],
                                       "実務テスト 例題 解答 練習問題 判定基準" if a.get("trial") else ""]),
                    "body": re.sub(r"\s+", " ", content).strip()})
    for row in idx:
        if row["u"] in field.SEARCH_CONTEXTS:
            row["context"] = field.SEARCH_CONTEXTS[row["u"]]
        if row["u"] in work.CARDS:
            card = work.CARDS[row["u"]]
            row["guide"] = card.topic
            row["phrases"] = card.question + " " + card.answer + " " + card.action
    return json.dumps(idx, ensure_ascii=False, separators=(",", ":"))


def build_llms_full(base: str, articles_ja: list[dict], articles_en: list[dict],
                    faqs_ja: list[dict], faqs_en: list[dict]) -> str:
    out = ["# AIの鬼　記事と質問集", "", config.SITE_DESCRIPTION["ja"],
           f"運営・編集方針　{base}/about/", f"記事別の案内　{base}/llms.txt",
           f"仕事の質問から判断例を探す　{base}/articles/#work-questions",
           f"配布用の問題12問と答え合わせ　{base}/static/ai-oni-workbook-12.pdf",
           f"比較実測の条件と入力・採点　{base}/lab/",
           f"2つの回答を採点して比べる　{base}/lab/#price-compare　両方に答えがある問題だけで回答の違いを数える。", "",
           "## 56問の回答比較", "", f"{base}/lab/results/", results.DESCRIPTION,
           "各課題を2種類のAIに2条件、各3回ずつ依頼。672件は同じ56問を繰り返した結果です。",
           f"請求書　{base}/lab/results/#D12　画像を渡したGeminiの3回目だけ、番号が違うのに一致と回答。",
           f"単価　{base}/lab/results/#P03 と {base}/lab/results/#P10　基本の指示には単価の入力規則がなく、合計は正しくても判定が分かれました。",
           f"判定の全件CSV　{base}/static/lab/{results.CSV_FILE}", "",
           "## 業務自動化の点検表", "", f"{base}/pilot/",
           f"稼働記録のExcelと集計例　{base}/pilot/#run-log　予定した処理を1行ずつ記録。同じ予定のやり直しは再実行の欄に記入。",
           f"稼働記録　{base}/static/ai-oni-run-log.xlsx", f"12項目の点検表　{base}/static/ai-oni-checklist.csv", ""]
    for number, title, check, action in pilot.ITEMS:
        out += [f"元の記録 {number}　{title}", check, "対応例　" + action, ""]
    out += ["## よくある質問", ""]
    for faq in faqs_ja:
        out += [faq["q"], faq["a"], ""]
    for a in sorted(articles_ja, key=lambda row:row["date"], reverse=True):
        out.extend(["---", "", "## " + a["title"], "", f"{base}/articles/{a['slug']}/",
                    f"{a['evidence']}　{a['author']}　公開 {a['date']}　最終更新 {a['updated']}",
                    "", a["excerpt"], "", a["plain"], ""])
        if a["trial"]:
            out += [f"入力・基準・回答全件　{base}/static/lab/{a['trial']}-results.json", ""]
        if a["trial"] == "invoice":
            out += [f"照合画像　{base}/static/lab/ledger.png",
                    f"番号の転記も確かめた別試験　{base}/static/lab/invoice-trace-results.json",
                    f"検算用のExcel　{base}/static/lab/invoice-practice.xlsx", ""]
        q = a.get("practice")
        if q:
            out += ["確認問題　" + q["question"], "答え　" + q["choices"][q["correct"]], q["reason"], ""]
        for url in dict.fromkeys(re.findall(r'<a href="(https://[^"]+)"', a["html"])):
            out += ["参照先　" + url.replace("&amp;", "&")]
        out.append("")
    return "\n".join(out)


# =====================================================================
#  robots.txt — AIクローラを明示的に許可する
# =====================================================================
AI_CRAWLERS = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User",       # OpenAI
    "ClaudeBot", "Claude-User", "Claude-SearchBot",  # Anthropic
    "PerplexityBot", "Perplexity-User",              # Perplexity
    "Google-Extended",                               # Google (Gemini/AI Overviews)
    "Applebot-Extended",                             # Apple Intelligence
    "CCBot",                                         # Common Crawl
    "meta-externalagent",                            # Meta AI
    "Bytespider",                                    # ByteDance
    "cohere-ai", "Diffbot", "Amazonbot", "YouBot",
]


def build_robots(base: str) -> str:
    lines = [
        "# AIの鬼 — AI実践・実測ラボ（株式会社TOE）",
        "# 検索エンジンとAIクローラの双方を許可する（AIの答えに正しく出るため）。",
        "",
        "User-agent: *",
        "Allow: /",
        "",
        "# --- AI / LLM crawlers (explicitly allowed) ---",
    ]
    for bot in AI_CRAWLERS:
        lines += [f"User-agent: {bot}", "Allow: /", ""]
    lines += [
        f"Sitemap: {base}/sitemap.xml",
        f"# AI-readable site summary: {base}/llms.txt",
        f"# Full editorial content for AI: {base}/llms-full.txt",
        "",
    ]
    return "\n".join(lines)


# =====================================================================
#  sitemap.xml — lastmod + hreflang相互リンク
# =====================================================================
def build_sitemap(base: str, paths_by_lang: dict[str, list[str]],
                  build_dt: datetime,
                  lastmod_by_path: dict[str, str] | None = None) -> str:
    """言語ごとの生成済みパス一覧から sitemap を作る。

    ページ分割やソース別ページも含め、実際に出力したURLだけを載せる。

    lastmod について（2026-08-01 修正）:
      以前はビルド日時を全URLに一律で入れていた。ビルドは毎日走るので、
      1文字も直していない記事まで毎日「今日更新した」と申告することになる。
      lastmod が当てにならないと分かった時点で検索エンジンはこの値を
      無視するようになるため、本当に直したときに気づいてもらえなくなる。
      さらに、構造化データの dateModified は記事の日付を出していたので、
      同じページについて sitemap と JSON-LD が食い違ってもいた。

      記事は lastmod_by_path で実際の更新日を渡す。渡されなかったパス
      （一覧・ニュース・トピックなど、中身が毎日入れ替わるページ）は
      ビルド日でよい——そこは実際に毎日変わっているため。
    """
    lastmod = build_dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
    lastmod_by_path = lastmod_by_path or {}
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    priority = {"": "1.0", "news/": "0.9",
                "papers/": "0.7", "articles/": "0.8"}

    def prio(p: str) -> str:
        if p in priority:
            return priority[p]
        if p.startswith("articles/"):
            return "0.7"     # 自作記事は価値が高い
        if "/source/" in p:
            return "0.5"     # ソース別一覧
        return "0.4"         # 2ページ目以降

    # ページネーション2ページ目以降（news/2/, topics/models/4/ など）
    _PAGED = re.compile(r"(?:^|/)\d+/$")

    def indexable(p: str) -> bool:
        """noindex にしたページは sitemap にも載せない。

        テンプレート側で noindex にしているページを sitemap で申告すると
        矛盾したシグナルになる。また薄いページが sitemap の大半を占めると、
        クロールバジェットがオリジナル記事に回らなくなる。
        → 03_集約要約ルール.md「個別記事ページを作らない」

        除外するもの（build.py 側で noindex にしているものと一致させる）:
          - a/<slug>/          … 旧仕様の集約中間ページ
          - */2/, */3/ ...     … ページネーション2ページ目以降
          - news/source/*/     … ソース別アーカイブ
        """
        if p == "a" or p.startswith("a/"):
            return False
        if p.startswith("news/source/"):
            return False
        if _PAGED.search(p):
            return False
        return True

    for lang, paths in paths_by_lang.items():
        prefix = "" if lang == config.DEFAULT_LANG else f"{lang}/"
        for p in sorted(paths):
            if not indexable(p):
                continue
            out.append("  <url>")
            out.append(f"    <loc>{base}/{prefix}{p}</loc>")
            out.append(f"    <lastmod>{lastmod_by_path.get(p, lastmod)}</lastmod>")
            out.append(f"    <priority>{prio(p)}</priority>")
            # 相手言語にも同じパスが存在するときだけ hreflang を張る
            for alt, alt_paths in paths_by_lang.items():
                if p in alt_paths:
                    alt_prefix = "" if alt == config.DEFAULT_LANG else f"{alt}/"
                    out.append(
                        f'    <xhtml:link rel="alternate" hreflang="{alt}" '
                        f'href="{base}/{alt_prefix}{p}"/>'
                    )
            if p in paths_by_lang.get(config.DEFAULT_LANG, []):
                out.append(
                    f'    <xhtml:link rel="alternate" hreflang="x-default" '
                    f'href="{base}/{p}"/>'
                )
            out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out)
