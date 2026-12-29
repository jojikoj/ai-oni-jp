"""静的サイトジェネレータ。

data/*.json（収集結果）+ content/articles/*.md（手書き記事）を読み、
日本語の静的サイトを dist/ に生成する。外部通信・AI APIは一切なし。

出力構成:
    dist/index.html            日本語トップ
    dist/news/ papers/ articles/ jissen/ shippai/ weekly/ aeo/ shigoto/
    dist/articles/<slug>/
    dist/static/  sitemap.xml robots.txt 404.html .nojekyll

実行:
    python -m aioni.build
"""
from __future__ import annotations

import hashlib
import html as html_mod
import json
import os
import re
import shutil
import time
import sys
from datetime import timedelta, datetime, timezone
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import business, config, field, inbox, indexnow, link_check, moved, pilot, questions, results, seo
from .i18n import t as _t

neon = None  # 新サイトは DB を使わない。記事の正本は content/articles/*.ja.md


# --- データ読み込み -----------------------------------------------------
#
# ⚠️ 2026-08-24、サイトの読み出し先をファイルからNeon(DB)へ寄せ始めた。
#    正本は今もファイル（data/*.json・content/articles/*.ja.md）——
#    日次の収集・生成・trim_news.py はすべてファイルに書く。DBは「ビルドが
#    読みに行く先」を切り替えただけで、書き込み側の構造は変えていない。
#
#    **DBが読めない・空・件数がおかしいときは、必ずファイルに戻る。**
#    ここで無言に倒れると「ビルドは通ったが中身が古い/空」という、
#    このプロジェクトで何度も踏んだ壊れ方を再現する。フォールバックしたら
#    必ず1行ログに出す。
def _load_json(name: str) -> dict:
    path = config.DATA_DIR / name
    if not path.exists():
        return {"items": [], "generated_at": None}
    return json.loads(path.read_text(encoding="utf-8"))


# ニュース1件が持つべき最低限の件数。DBから拾えた件数がこれを大きく下回るなら
# 「接続はできたが中身がおかしい」可能性が高いのでファイルへフォールバックする。
# ファイル側の件数と比較するのではなく固定値にしているのは、この関数の中で
# ファイルを読まずに判定したいため（DBが正常な限りファイルI/Oを増やさない）。
_NEWS_SANITY_MIN = 100


def load_news() -> list[dict]:
    """新サイトはニュースを集めない。"""
    return []


def _parse_iso(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        s = s.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def fmt_date(iso: str | None, lang: str, with_time: bool = False) -> str | None:
    dt = _parse_iso(iso)
    if dt is None:
        return None
    if lang == "ja":
        base = f"{dt.year}年{dt.month}月{dt.day}日"
        if with_time:
            base += f" {dt.hour:02d}:{dt.minute:02d} UTC"
        return base
    base = f"{_EN_MONTHS[dt.month]} {dt.day}, {dt.year}"
    if with_time:
        base += f" {dt.hour:02d}:{dt.minute:02d} UTC"
    return base


_JA_WDAY = ["月", "火", "水", "木", "金", "土", "日"]
_EN_WDAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def fmt_date_short(iso: str | None, lang: str) -> str | None:
    """一覧用の短い絶対表記。曜日を入れる。

    「2時間前」のような相対表記は使わない。AIは動きが速く、
    いつの発表かを日付で押さえられることが情報価値になるため。
    """
    dt = _parse_iso(iso)
    if dt is None:
        return None
    # メディアで一般的な YYYY.MM.DD 表記。桁が揃い一覧で読みやすい。
    return f"{dt.year}.{dt.month:02d}.{dt.day:02d}"


def countdown_label(iso: str | None, now: datetime, lang: str) -> str | None:
    dt = _parse_iso(iso)
    if dt is None:
        return None
    delta = dt - now
    secs = int(delta.total_seconds())
    if secs <= 0:
        return "T-0" if lang == "en" else "まもなく"
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if lang == "ja":
        if days > 0:
            return f"T-{days}日 {hours}時間"
        if hours > 0:
            return f"T-{hours}時間 {mins}分"
        return f"T-{mins}分"
    if days > 0:
        return f"T-{days}d {hours}h"
    if hours > 0:
        return f"T-{hours}h {mins}m"
    return f"T-{mins}m"


_STATUS_CLASS = {
    "go": "go", "success": "success", "tbd": "tbd", "tbc": "tbd",
    "hold": "hold", "failure": "hold", "partial failure": "hold",
    "in flight": "go",
}


# 画像のない記事に使うイメージ写真。主題に応じて出し分ける。
# 元記事の写真ではないため、テンプレート側で「イメージ」と明示する。
#
# 同じトピックの記事が一覧に並ぶと同じ写真が連続してしまうため、
# トピックごとに3枚用意し、記事URLのハッシュで振り分ける。
# ランダムではなくハッシュにするのは、再ビルドしても同じ記事に
# 同じ写真が付き、差分が無駄に膨らまないようにするため。
_FALLBACK_VARIANTS = ("a", "b", "c")

_FALLBACK_BY_TOPIC = {
    "models": "fallback-model",
    "tools": "fallback-tool",
    "dev": "fallback-dev",
    "business": "fallback-business",
    "policy": "fallback-policy",
    "research": "fallback-research",
    "infra": "fallback-infra",
    "japan": "fallback-japan",
}


# 集約ニュースで画像が無いものに割り当てる図解SVG。
# 収集600件のうち画像を持つのは85件（14%）だけ。残りに Flux 写真24枚を
# 配ると同じ写真が1枚あたり20回以上出て、量産サイトに見える。
# SVGは1枚1.5KBで144枚あるため、同じ絵が並びにくい。
# → tools/gen_news_svg.py で生成。オリジナル記事のヒーローは Flux 写真のまま。
_NEWS_SVG_VARIANTS = 16


def _fallback_image(topics: list[str], seed: str = "") -> str:
    """記事に hero が無いときのイメージ写真（決定的に1枚選ぶ）。"""
    base = "fallback-default"
    for t in topics:
        if t in _FALLBACK_BY_TOPIC:
            base = _FALLBACK_BY_TOPIC[t]
            break
    h = hashlib.sha1(seed.encode("utf-8")).hexdigest()
    return f"{base}-{'abc'[int(h[:8], 16) % 3]}.jpg"


# 記事カテゴリ → ニュース用トピック（イメージ写真の使い回しに使う）
# コーナー一覧の <title>。コーナー名（造語）だけでは検索窓に打たれないので、
# 読者が実際に打つ語を後ろに足す。h1・パンくず・ナビはコーナー名のまま。
_CATEGORY_SEARCH_TITLE = {
    "jissen": "AIによる業務効率化の実例と手順｜AI実践室",
    "aeo": "AI検索対策（AEO）の実務 — AEO対策室",
    "shippai": "AI導入の失敗事例と運用チェックリスト｜失敗の鬼",
    "shigoto": "中小企業のAI活用ガイド — AI仕事術",
    "kaisetsu": "AI研究・調査の解説 — AI解体新書",
    "weekly": "今週のAIニュース — 今週のAI",
    "naka": "検索順位とクリック率の改善を検証｜中の鬼",
}

_ARTICLE_CAT_TO_TOPIC = {
    "jissen": "tools",
    "shippai": "policy",
    "weekly": "models",
    "aeo": "research",
    "shigoto": "tools",
    "kaisetsu": "research",
}


# --- データ整形 ---------------------------------------------------------
def prepare_news(raw: list[dict], lang: str) -> list[dict]:
    """その言語サイトに載せるニュースを選び、表示用に整形する。

    ja: 全ソース。英語ソースは日本語訳（title_ja/summary_ja）があればそれを使う。
    en: 英語ソースのみ。日→英の機械翻訳は品質が低く公開に耐えないため、
        日本語ソースは英語サイトには載せない。
    """
    out = []
    for it in raw:
        if lang == "en" and it.get("lang") != "en":
            continue
        it = dict(it)
        it["published_display"] = fmt_date(it.get("published"), lang)
        it["published_short"] = fmt_date_short(it.get("published"), lang)
        # 自動翻訳で表示しているかどうか（UIバッジ用）
        it["is_translated"] = bool(
            it.get("lang") != lang and it.get(f"title_{lang}")
        )
        # 主題分類（原文で判定する。訳文よりキーワードが安定するため）
        it["topics"] = topics.classify(
            it.get("title", ""), it.get("summary", ""))
        # 一覧に出す主題ラベル（多すぎると読みにくいので1つに絞る）
        it["topic_labels"] = [topics.name(x, lang) for x in it["topics"][:1]]
        # サイト内の記事ページ。外部リンクに直接飛ばすと読者が離脱し、
        # 回遊も問い合わせも起きないため、必ず自サイトを経由させる。
        it["slug"] = news_slug(it)
        it["display_title"] = it.get(f"title_{lang}") or it.get("title") or ""
        it["display_summary"] = it.get(f"summary_{lang}") or it.get("summary") or ""
        # 画像のない記事にはトピックに応じたイメージ写真をあてる。
        # グレーの空欄が並ぶと一覧の見栄えが崩れ、記事も読まれにくくなるため。
        if not it.get("image"):
            it["stock_image"] = _fallback_image(
                it.get("topics", []), it.get("url", "") or it.get("title", ""))
            it["image_is_stock"] = True
        out.append(it)
    return out


# 記事末バナーで「AI検索対策」を出す合図。
# これらに触れている記事の読者は、AIに自社が出てくるかを気にしている。
_AEO_HINTS = (
    "aeo", "ai検索", "ai overview", "aioverview", "chatgpt 検索",
    "perplexity", "生成エンジン最適化", "引用され", "可視性", "被引用",
)


def cta_kind(*texts: str, category: str = "") -> str:
    """記事末に出す相談バナーの種別を決める。

    2商材（AI検索対策 / AI社内導入）のどちらを出すかを記事の内容で選ぶ。
    AEO対策室の記事と、AI検索・AEOを扱った記事は前者。それ以外は
    本命の「AI社内導入」を出す。判定に迷うものは導入側に倒す——
    読者の大半は「自社にAIをどう入れるか」を調べに来ているため。
    """
    if category == "aeo":
        return "aeo"
    hay = " ".join(t or "" for t in texts).lower()
    return "aeo" if any(h in hay for h in _AEO_HINTS) else "dounyu"


def paper_arxiv_id(url: str) -> str:
    """https://arxiv.org/abs/2607.22535v1 → 2607.22535（読み解きの突き合わせ用）"""
    m = re.search(r"/abs/([0-9]+\.[0-9]+)", url or "")
    return m.group(1) if m else ""


def prepare_papers(raw: list[dict], lang: str, readings: dict | None = None) -> list[dict]:
    readings = readings or {}
    out = []
    for it in raw:
        it = dict(it)
        it["published_display"] = fmt_date(it.get("published"), lang)
        # 日本語の読み解きがある論文だけ、一覧から個別ページへ導線を出す。
        aid = paper_arxiv_id(it.get("url", ""))
        if aid and aid in readings:
            it["reading_slug"] = aid
            it["title_ja"] = readings[aid].get("title_ja", "")
        out.append(it)
    return out


# --- 記事(Markdown) ----------------------------------------------------
_FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    m = _FM_RE.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, m.group(2)


_ARTICLES_SANITY_MIN = 20


def _iter_article_sources(lang: str):
    """(slug, meta, body) を返す。Neonが読めればそちら優先、駄目ならファイル。

    Neon側の frontmatter 列は、記事mdの先頭ブロックを丸ごと保存したもの
    （tools/sync_neon.py の article_rows 参照）。ファイルから読んだときと
    同じ (meta, body) の形にして返すので、以降のパース・レンダリングは
    データの出どころを意識しない。
    """
    if lang == "ja" and neon is not None:
        # slug昇順で確定させる。ファイル読みは glob() が返すパスのソート順
        # （＝slugのアルファベット順）なので、DBもそれに合わせないと
        # 関連記事マッチングの並び依存で結果が変わる（2026-08-24 実データで発見。
        # 順序無指定だとPostgresは毎回の実行順を保証しない）。
        rows = neon.fetch_or_none(
            "select slug, frontmatter, body from aioni.articles "
            "where frontmatter is not null order by slug")
        if rows is not None and len(rows) >= _ARTICLES_SANITY_MIN:
            for slug, meta, body in rows:
                yield slug, meta, body or ""
            return
        if rows is not None:
            print(f"⚠️ Neonの記事が{len(rows)}件しかありません"
                  f"（{_ARTICLES_SANITY_MIN}件未満）。ファイルにフォールバックします", file=sys.stderr)

    if not config.ARTICLES_DIR.exists():
        return
    for path in sorted(config.ARTICLES_DIR.glob(f"*.{lang}.md")):
        slug = path.name[: -len(f".{lang}.md")]
        meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        yield slug, meta, body


_MD_LINK = re.compile(r"\[([^\]]+)\]\((?:https?://ai-oni\.(?:com|jp))?(?:/articles/|\.\./)([a-z0-9\-]+)/?[^)]*\)")


def prune_missing_md_links(body: str, published: set[str]) -> str:
    """本文（Markdown）から、サイトに無い記事へのリンクを片付ける。

    - 「（[A](../a/)・[B](../b/)）」のようにリンクだけの括弧は、無い記事を抜き、全部無ければ括弧ごと消す
    - 「- [A](../a/)」だけの行（関連記事の一覧など）は、無い記事なら行ごと消す
    - 文の中のリンクは、build 時に _unlink_missing が文字だけにする
    """
    def _paren(m: re.Match) -> str:
        links = _MD_LINK.findall(m.group(1))
        if not links:
            return m.group(0)
        keep = [f"[{t}](../{slug}/)" for t, slug in links if slug in published]
        return f"（{'・'.join(keep)}）" if keep else ""
    body = re.sub(r"（((?:\s*\[[^\]]+\]\([^)]+\)\s*[・、/／と]?\s*)+)）", _paren, body)
    out = []
    for line in body.split("\n"):
        m = re.match(r"^\s*[-*]\s+" + _MD_LINK.pattern + r"(.*)$", line)
        if m and m.group(2) not in published:
            continue
        out.append(line)
    return "\n".join(out)


def _unlink_missing(html: str, published: set[str]) -> str:
    """サイトに無い記事への <a> をアンカーテキストだけにする（404 への内部リンクを残さない）。"""
    def _sub(m: re.Match) -> str:
        return m.group(0) if m.group(1) in published else m.group(2)
    return re.sub(r'<a\s[^>]*href="(?:https?://ai-oni\.(?:com|jp))?(?:/articles/|\.\./)([a-z0-9\-]+)/?[^"]*"[^>]*>(.*?)</a>',
                  _sub, html, flags=re.S)


def _label_tables(markup: str) -> str:
    """Markdown の表の列見出しを、スマホ向けに各セルの属性にも入れる。"""
    def label_table(match):
        table = match.group()
        headings = re.findall(r"<th\b[^>]*>(.*?)</th>", table, re.S)
        if not headings:
            return table
        labels = [html_mod.escape(html_mod.unescape(re.sub(r"<[^>]*>", "", h))) for h in headings]
        def label_row(row):
            columns = iter(labels)
            return re.sub(r"<td\b", lambda _: f'<td data-label="{next(columns, "")}"', row.group())
        return re.sub(r"<tr\b[^>]*>.*?</tr>", label_row, table, flags=re.S)
    return re.sub(r"<table\b[^>]*>.*?</table>", label_table, markup, flags=re.S)


def load_articles(lang: str) -> list[dict]:
    """記事の一覧を組み立てる。中身は Neon かファイルのどちらか（上を参照）。"""
    md = markdown.Markdown(extensions=["extra", "toc", "sane_lists"])
    articles = []
    # サイトから外した記事（config.RETIRED_TAGS / RETIRED_SLUGS）は作らない。
    # 残す記事の本文からそこへの内部リンクを外すため、slug を先に集める。
    sources = list(_iter_article_sources(lang))
    retired_slugs = {slug for slug, meta, _ in sources
                     if slug in config.RETIRED_SLUGS
                     or (isinstance(meta, dict) and meta.get("tag", "") in config.RETIRED_TAGS)}
    # 公開日と記事内リンクは実行マシンの時差に関係なく同じ日本時間で判定。
    today_iso = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    published = {slug for slug, meta, _ in sources
                 if slug not in retired_slugs and isinstance(meta, dict)
                 and not (meta.get("date") and str(meta.get("date")) > today_iso)}
    for slug, meta, body in sources:
        # frontmatter が閉じていない記事を slug タイトルで公開しない。
        # Neon の古い行を読んだ場合も同じ検査で公開を止める。
        if not isinstance(meta, dict) or not meta.get("title"):
            raise ValueError(f"記事 {slug} ({lang}) の frontmatter/title が不正です")
        if slug in retired_slugs:
            continue
        tag = meta.get("tag", "")
        md.reset()
        html = _unlink_missing(md.convert(prune_missing_md_links(body, published)), published)
        cat = config.CATEGORY_BY_TAG.get(tag)
        # hero 指定が無い記事には、カテゴリに応じたイメージ写真を当てる。
        # 一覧でグレーの矩形が並ぶと、記事そのものが読まれなくなるため。
        hero = meta.get("hero", "")
        # 中の鬼は「とがった実写hero」を必ず持たせる運用。hero未指定でも
        # slugからファイル名を自動導出（画像はgen_flux_images.pyが生成）。
        if not hero and tag == "中の鬼":
            hero = f"article-{slug}.jpg"
        # 指定の写真がまだ無い（週次記事の自動公開で写真の生成に失敗した等）ときは、
        # 壊れた画像を出さずにコーナーのイメージ写真を当てる。
        if hero and not hero.startswith("http") and not (config.STATIC_DIR / "img" / hero).exists():
            hero = ""
        has_specified_hero = bool(hero) and hero == meta.get("hero", "")
        if not hero:
            hero = _fallback_image(
                [_ARTICLE_CAT_TO_TOPIC.get(cat["id"] if cat else "", "")], slug)
        # 本文から読了時間を出す。読む前に「これは長いのか」が分かる方が親切。
        text_len = len(re.sub(r"<[^>]+>", "", html))
        articles.append({
            "slug": slug,
            "related_slugs": meta.get("related", "").split(),
            "title": meta.get("title", slug),
            # <title> と meta description は検索結果で切られる長さが決まって
            # いる。front matter に手で書いてあればそれを使い、無ければ丸める。
            # h1・記事リードは title / excerpt のまま（読者向けの全文）。
            "seo_title": (meta.get("seo_title", "")
                          or article_head_title(meta.get("title", slug))),
            "meta_desc": (meta.get("meta_desc", "")
                          or clip_description(meta.get("excerpt", ""))),
            "excerpt": meta.get("excerpt", ""),
            "tag": tag,
            "category": cat["id"] if cat else "",
            "category_name": cat["name"] if cat else tag,
            "category_eyebrow": cat["eyebrow"] if cat else "",
            # 編集部による例題以外は従来通り config.ARTICLE_AUTHOR を使う。
            "editorial": meta.get("author") == "AIの鬼編集部",
            "author": "AIの鬼編集部" if meta.get("author") == "AIの鬼編集部" else config.ARTICLE_AUTHOR,
            "hero": hero,
            # hero がファイル名だけならサイト内の画像として解決する
            "hero_is_local": bool(hero) and not hero.startswith("http"),
            "hero_alt": meta.get("hero_alt", "") if has_specified_hero else "",
            "hero_credit": meta.get("hero_credit", "") if has_specified_hero else "",
            "hero_source": meta.get("hero_source", "") if has_specified_hero else "",
            "date": meta.get("date", ""),
            # 公開後に加筆したら front matter に updated: を足す。
            # 無ければ公開日と同じ＝一度も直していない、という意味になる。
            "updated": meta.get("updated", "") or meta.get("date", ""),
            "date_display": fmt_date(meta.get("date"), lang) if meta.get("date") else "",
            "updated_display": fmt_date(meta.get("updated"), lang) if meta.get("updated") else "",
            "order": int(meta.get("order", "100") or "100"),
            "chars": text_len,
            "read_min": max(1, round(text_len / 600)),
            "html": _label_tables(html),
        })
    # 公開予定日（front matter の date）が未来の記事は、その日が来るまで出さない。
    # プレイブックの「まとめて生成し、publishedAt で1日N本ずつ出す」運用。
    # GitHub Actions（site.yml）が毎日ビルドし直すので、日付が来た記事が
    # 自動的に一覧・sitemap・feed に現れる。人手の操作は要らない。
    today = today_iso
    scheduled = [a for a in articles if a["date"] and a["date"] > today]
    if scheduled:
        print(f"  公開待ち {len(scheduled)}本（最短 {min(a['date'] for a in scheduled)}）")
    articles = [a for a in articles if not (a["date"] and a["date"] > today)]

    articles.sort(key=lambda a: (a["order"], a["date"]), reverse=False)
    field.enrich(articles)
    return articles


def load_faq(lang: str) -> tuple[dict, list[dict]]:
    """content/faq.<lang>.md を読む。 "Q: ..." / "A: ..." の対を抽出する。"""
    path = config.CONTENT_DIR / f"faq.{lang}.md"
    if not path.exists():
        return {}, []
    meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
    faqs, q = [], None
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("Q:"):
            q = line[2:].strip()
        elif line.startswith("A:") and q:
            slug = re.search(r"\s*\{#([a-z][a-z0-9-]*)\}$", q)
            anchor = "faq-" + (slug.group(1) if slug else str(len(faqs)+1))
            if any(row["id"] == anchor for row in faqs):
                raise ValueError(f"FAQのリンクが重複しています {anchor}")
            faqs.append({"id": anchor, "q": q[:slug.start()] if slug else q,
                         "a": line[2:].strip()})
            q = None
    return meta, faqs


def article_plain_text(html: str) -> str:
    """記事HTMLから素のテキストを取り出す（llms-full.txt 用）。"""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S)
    def table(match):
        # 各セルが別の段落に分断されないよう、列名と1行ずつの値を保つ。
        lines = []
        for elem in re.findall(r"<tr\b[^>]*>(.*?)</tr>", match.group(), re.S):
            cells = re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", elem, re.S)
            if not cells:
                continue
            values = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip().replace("|", r"\|")
                      for c in cells]
            lines.append("| " + " | ".join(values) + " |")
            if len(lines)==1:
                lines.append("| " + " | ".join("---" for _ in cells) + " |")
        return "\n" + "\n".join(lines) + "\n"
    text = re.sub(r"<table\b[^>]*>.*?</table>", table, text, flags=re.S)
    text = re.sub(r"<h([2-4])\b[^>]*>", lambda m: "\n"+"#"*(int(m[1])+1)+" ", text)
    text = re.sub(r"<li\b[^>]*>", "- ", text)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return html_mod.unescape(re.sub(r"\n{3,}", "\n\n", text)).strip()


def _clip(text: str, limit: int) -> str:
    """全角前提で limit 文字に丸める。文の途中で切れないよう句点で寄せる。"""
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    # 句点で終われるならそこまで（文として閉じる）。
    pos = cut.rfind("。")
    if pos >= limit // 2:
        return cut[: pos + 1]
    # 句点が無ければ読点で切り、続きがあることを「…」で示す。
    # 読点をそのまま残すと文が途中でぶら下がって見えるため落とす。
    pos = cut.rfind("、")
    if pos >= limit // 2:
        return cut[:pos] + "…"
    return cut.rstrip() + "…"


# ニュース個別ページのタイトル末尾に付ける識別句。
#
# なぜ付けるか（2026-07-30 実測）:
#   「kimi k3 使い方」で /news/zenn_ai-.../ が平均1.6位まで来ていたのに
#   10表示0クリックだった。このページの <title> が配信元(Zenn)の記事タイトルと
#   一字一句同じで、検索結果に同じ見出しが2つ並び、読者は原典を選んでいた。
#   同一タイトルをやめ、「ここを開くと何が追加で読めるか」を出す。
#
# 嘘は書かない。要約本文があるページと、配信元の紹介文しかないページで
# 書き分ける（後者に「実務への影響」と書くと中身と合わない）。
_NEWS_TAIL_BODY = "｜要点と実務への影響"
_NEWS_TAIL_LINK = "｜出典と、関連する実践記録"

# <title> に出せる長さの上限（全角）。
#
# なぜ要るか（2026-08-05 実測）: ニュース個別ページの <title> は
# 配信元のタイトルをそのまま使っていて、実測25件中5件が61〜114字だった。
# Google の検索結果は日本語で30字前後までしか出さないので、後ろに付けた
# 識別句（_NEWS_TAIL_*）もサイト名も一切表示されず、「原典と同じ見出しが
# 並ぶ」という _NEWS_TAIL_* で直したはずの状態に逆戻りしていた。
#
# 32字に丸めておけば、識別句の先頭までは表示に載る可能性が出る。
# h1（本文の見出し）は元の全文のままにする。長くても読者は困らないし、
# 原典の題を省略せず示す方が誠実なため、丸めるのは <title> だけにする。
_HEAD_TITLE_LIMIT = 32

# タイトルを切ってよい位置。配信元が付けた飾り（「【速報】」「｜◯◯新聞」
# 「 - Qiita」など）の境目で切ると、意味の切れ目で終わりやすい。
_TITLE_BREAKS = "｜│|【】〔〕［］—–-：:、，,。 　"


def head_title(title: str, limit: int = _HEAD_TITLE_LIMIT) -> str:
    """<title> 用にニュースの題を丸める。h1 や OGP には使わない。

    句点で閉じられないタイトル（ニュースの見出しはほぼこれ）を _clip に
    渡すと限界まで詰めて「…」を足すだけになるため、区切り記号を優先して
    意味の切れ目で終わらせる。
    """
    title = re.sub(r"\s+", " ", (title or "")).strip()
    if len(title) <= limit:
        return title
    cut = title[:limit]
    # 予算内で最も後ろの区切りを探す。短くなりすぎる位置は使わない。
    pos = max((cut.rfind(ch) for ch in _TITLE_BREAKS), default=-1)
    if pos >= limit // 2:
        return cut[:pos].rstrip(_TITLE_BREAKS)
    return cut.rstrip() + "…"


# 自社記事のタイトルは「問い？＋実測値の列挙」という型で書いている。
# 読み物としては正しいが、そのまま <title> に出すと実測226本中206本
# （88%）が32字を超え、検索結果では問いの途中で切れてサイト名も出ない。
# h1 は全文のまま残し、<title> だけを「問いの一文」で終わらせる。
#
# front matter に seo_title: があればそれを最優先で使う（手で決めた題）。
_TITLE_SENTENCE_END = "？?！!。"
# 「主題 — 副題」の副題を落とすための区切り。表記ゆれ（ダッシュ4種）と、
# 実測値を添える括弧「〜できるのか（正答率58.54%）」を全部拾う。
_TITLE_SUBTITLE_SEP = ["—", "―", "─", "－", "──", "——", " - ", " – ", "：",
                       "（", "("]
# 読点で切ったとき、末尾がこれだと文が途中に見える（「〜理由と」「〜構成と」）。
# 「か」は問いの終わりなので落とさない（「どう選ぶか」は残したい形）。
_TRAILING_PARTICLES = "とやがはもをにでへ、，・「（【"


def _trim_marks(s: str) -> str:
    """切り口の末尾から、記号と開き括弧だけを落とす。"""
    return s.rstrip().rstrip("、，・「（【 　-–—―:：")


def _trim_tail(s: str) -> str:
    """切り口の末尾から、文を途中に見せる字を落とす。

    数字の途中（「404」→「40」、「1,125回」→「1」）で終わるのが最悪なので、
    末尾が数字・カンマ・小数点のときは数字の並びごと落とす。
    """
    s = _trim_marks(s)
    while s and s[-1] in _TRAILING_PARTICLES:
        s = _trim_marks(s[:-1])
    if s and (s[-1].isdigit() or s[-1] in ",.，"):
        s = _trim_marks(re.sub(r"[\d,.，]+$", "", s))
        while s and s[-1] in _TRAILING_PARTICLES:
            s = _trim_marks(s[:-1])
    return s


def article_head_title(title: str, limit: int = 30) -> str:
    """自社記事の <title> 用に題を丸める。h1・OGP には使わない。

    ニュース用の head_title と分けているのは、切ってよい位置が違うため。
    自社記事の題は「主題 — 副題」か「〜のか？＋実測値」の型で書いてあり、
    副題や数値の列挙を落とせば主題だけが残る。文の途中で切る「…」は、
    どこにも切れ目が無いときの最後の手段。
    """
    title = re.sub(r"\s+", " ", (title or "")).strip()
    if len(title) <= limit:
        return title
    cands = []
    # 1) 副題を落とす（「主題 — 副題」）
    for sep in _TITLE_SUBTITLE_SEP:
        pos = title.find(sep)
        if pos > 0:
            # 副題の前は文として完結しているので、記号だけ落として助詞は残す
            cands.append(_trim_marks(title[:pos]))
    # 2) 問い・言い切りで終わる位置（複数あれば予算内で最も後ろ）
    for ch in _TITLE_SENTENCE_END:
        pos = title.rfind(ch, 0, limit + 1)
        if pos > 0:
            cands.append(title[:pos + 1])
    ok = [c for c in cands if 6 <= len(c) <= limit]
    if ok:
        return max(ok, key=len)
    # 3) 文の切れ目が無い。読点で切る（ここまで来ると主題が削れるので最後）
    pos = title.rfind("、", 0, limit + 1)
    if pos > 0:
        cut = _trim_tail(title[:pos])
        if len(cut) >= 6:
            return cut
    # 4) どこにも切れ目が無い。字数で切って末尾を整える。
    cut = _trim_tail(head_title(title, limit).rstrip("…"))
    return (cut + "…") if cut else title[:limit]


def clip_description(text: str, limit: int = 120) -> str:
    """meta description 用に要約を丸める。

    excerpt はページ本文のリードとしても出すので長さを持たせてある。
    そのまま description に流すと実測226本中174本が120字を超え、検索結果
    でもAIの引用でも末尾（多くの場合そこに但し書きがある）が落ちる。
    文の切れ目で止め、文が1つも収まらないときだけ「…」で丸める。
    """
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    out = ""
    for sentence in re.findall(r"[^。！？]*[。！？]|[^。！？]+$", text):
        if len(out) + len(sentence) > limit:
            break
        out += sentence
    if len(out) >= limit // 2:
        return out.strip()
    return head_title(text, limit).rstrip("…") + "…"

# 解説の2段落目が、生成プロンプトの見出しをそのまま書き出しにしていることがある。
# description に出すときだけ、この定型の前置きを外す（本文はそのまま残す）。
_LEAD_BOILERPLATE = re.compile(
    r"^(?:【?AIの鬼の視点】?(?:から見れば|から見ると|から言えば|では|とし(?:て)?は|は)?、?\s*"
    r"|ここが主役(?:だ|です)。?\s*)+")


def news_meta(item: dict, lang: str) -> tuple[str, str]:
    """ニュース個別ページの (タイトル末尾, meta description) を返す。

    description は以前 display_title の丸写しだった（build.py が
    page_description=display_title を渡していた）。検索結果でタイトルと
    同じ文が2度出るだけで、開く理由を1文字も伝えていなかった。
    自社で書いた要約の冒頭を出す形に変える。
    """
    title = item.get("display_title") or ""
    source = item.get("source") or ""
    body = (item.get("body_long") or "").strip()

    if body:
        # 検索結果に出すのは、1段落目ではなく2段落目。
        #
        # 生成プロンプト(tools/gen_news_summaries.py)は3段落構成を指定していて、
        #   1段落目 … 何が起きたのか（事実の言い直し）
        #   2段落目 … AIの鬼の視点 ← ここが主役
        #   3段落目 … 中小企業の実務にどう効くか
        # となっている。1段落目を description に出すと、通信社原稿と同じ文が
        # 並ぶだけで「このサイトを開く理由」が伝わらない。
        #
        # 2026-08-01 実測: 検索表示の71%(396回)をニュース個別ページが占めるのに
        # CTR は 2.02%。自社記事(4.35%)の半分以下だった。順位2.7位・4.8位でも
        # クリック0のページがあり、そのページの description は
        # 「中国のMoonshot AIが、フラッグシップモデルを発表した。総パラメータ数…」
        # という元記事の要約と区別のつかない文だった。
        # 本文には独自の視点が書かれているのに、検索結果には出ていなかった。
        # 2026-08-02 追記: 上の修正は3割に効いていなかった。
        # 解説445件の段落数を数えたところ、131件(29.4%)が「1段落」と判定され、
        # paras[1] が存在せず1段落目に落ちていた。内訳を切り分けると
        #   20件 … 段落の区切りが \n\n ではなく \n 単独だっただけ（中身は3段落）
        #  111件 … 本当に改行が1つも無い（生成が2〜4段落の指示に従っていない）
        # 前者はここで拾える。\n\n で割って1つしか出ないときだけ \n で割り直す
        # （最初から \n で割ると、1文の途中の改行まで段落扱いしてしまう）。
        paras = [x.strip() for x in body.split("\n\n") if x.strip()]
        if len(paras) < 2:
            paras = [x.strip() for x in body.split("\n") if x.strip()]
        lead = paras[1] if len(paras) >= 2 else (paras[0] if paras else body)
        # 生成プロンプトの見出し（「2. AIの鬼の視点」）を、そのまま本文の書き
        # 出しに持ち込んでいるものが8件あった。検索結果に
        # 「AIの鬼の視点では、ここが重要です。…」と出ると、読者に伝わるのは
        # 媒体の自称だけで、肝心の中身が110字の枠から押し出される。
        # 定型の前置きだけを外す（後続は普通の文になっている）。
        lead = _LEAD_BOILERPLATE.sub("", lead).lstrip("　 ")
        return _NEWS_TAIL_BODY, _clip(lead, 110)

    summary = (item.get("display_summary") or "").strip()
    if summary:
        return _NEWS_TAIL_LINK, _clip(f"{source}の記事より：{summary}", 110)

    return _NEWS_TAIL_LINK, _clip(
        f"{source}が配信した「{title}」の出典リンクと、"
        f"この話題に関連する株式会社TOEの実践・実測記録をまとめています。", 110)


# --- ニュースと自社記事の関連付け -------------------------------------
# ニュース個別ページの「この話題に関連する、TOEの実践・観測記録」は、
# 以前は related_pool を (idx*3) で機械的に輪切りしただけで、実際には
# 話題と無関係な記事が並んでいた（見出しの主張と中身が合っていない）。
# キーワードの重なりで実際に関連する記事を先に出す。AI APIは使わない。
#
# 日本語は形態素解析なしで扱うため、2文字の連続（バイグラム）で照合する。
# 「AIエージェント」と「エージェント」のような部分一致も拾える。
# 関連ありと見なす下限。実測で決めた値（relevance_ranked の docstring）。
_RELEVANCE_MIN = 10

_TOKEN_ASCII = re.compile(r"[A-Za-z][A-Za-z0-9.+#-]{2,}")
# どの記事にも出るため、一致しても関連性の証拠にならない語
_STOPWORDS = {"ai", "the", "and", "for", "with", "から", "する", "した", "して",
              "ある", "いる", "こと", "ため", "よう", "れる", "られ", "です",
              "ます", "この", "その", "とい", "いう", "もの", "なる", "って"}


def _keyset(*texts: str) -> set[str]:
    """照合用のキー集合。ASCII語＋日本語バイグラム。"""
    keys: set[str] = set()
    for text in texts:
        if not text:
            continue
        low = text.lower()
        keys.update(m.group(0) for m in _TOKEN_ASCII.finditer(low))
        # 日本語部分のバイグラム（英数記号と空白は切れ目として扱う）
        for chunk in re.split(r"[\sA-Za-z0-9_.,;:!?()\[\]{}'\"/\\|<>+*=~`@#$%^&—–―…、。「」『』（）〈〉]+", text):
            if len(chunk) < 2:
                continue
            keys.update(chunk[i:i + 2] for i in range(len(chunk) - 1))
    return {k for k in keys if k not in _STOPWORDS and len(k) >= 2}


def prepare_match_keys(pool: list[dict]) -> None:
    """照合用のキーを記事ごとに1回だけ作る。

    題のキーと本文のキーを分けて持つ。判定の主役は題どうしの重なりで、
    本文は僅差を分けるためだけに使う（理由は relevance_ranked を参照）。
    """
    for a in pool:
        a["_tkeys"] = _keyset(a.get("title", ""))
        a["_akeys"] = {k for k in a["_tkeys"] if k.isascii()}
        a["_keys"] = _keyset(a.get("title", ""), a.get("excerpt", ""))


def relevance_ranked(news_item: dict, pool: list[dict], limit: int = 3,
                     min_score: int = _RELEVANCE_MIN) -> list[dict]:
    """ニュース1件に対して、本当に関連する自社記事だけを limit 本返す。

    足りなければ足りないまま返す。呼び出し側が水増しするのは構わないが、
    その分は「関連記事」として見せてはいけない（news_article.html）。

    2026-08-26 に採点方法を入れ替えた。それまでは

        score = len(ニュースのキー集合 & 記事のキー集合)

    という素の共通数で、キーはどちらも「題＋本文600字」から作った日本語
    バイグラムだった。バイグラムは1文字ずらしの総当たりなので600字から
    500個以上できる。集合が大きいほど偶然の一致が増えるため、無関係でも
    重なりが閾値を超える。実測（本文ありニュース1,669件×記事262本）:

        min_score=10 … 1,669件すべてが「関連あり」判定（100%）
        min_score=24 … 1,668件が「関連あり」判定（99.9%）

    閾値をどう上げても全件が通る＝実質ふるいになっていなかった。実際の
    組み合わせも「World humanoid robot games」に承認フローの記事、
    「Stability AI」にLLM比較の記事が付いており、ニュース側の
    「この話題に関連する、TOEの実践・観測記録」は名ばかりだった。

    直した採点:
      ・主役は**題どうし**の重なり。本文は最大2点の僅差調整に落とす
      ・題に含まれる英数語（製品名・モデル名）の一致は3倍で数える。
        kimi / sakana / jetson のような語は、一致すれば同じ話題である
        可能性が高い（日本語バイグラムと違い偶然では重ならない）
      ・閾値10。実測（無作為400件）で「関連あり」は4%まで下がり、
        残ったのは「生成AI開発会社の選び方」↔「AI開発会社の選び方」
        「マルチエージェント設計の実践書」↔「マルチエージェントは単独AIを
        90.2%上回るか」のように、題を並べて納得できるものだけになった。

    262本の記事に対してニュースの96%が「該当なし」になるのは正しい。
    自社記事が無い話題のほうが多い、というのが実態であるため。
    """
    ntkeys = _keyset(news_item.get("display_title", ""),
                     news_item.get("title", ""))
    if not ntkeys:
        return []
    nakeys = {k for k in ntkeys if k.isascii()}
    nbkeys = _keyset((news_item.get("body_long") or "")[:600])
    scored = []
    for a in pool:
        # 題どうしの重なり＋英数語の一致（3倍）＋本文の重なり（最大2点）
        score = (len(ntkeys & a.get("_tkeys", set()))
                 + len(nakeys & a.get("_akeys", set())) * 3
                 + min(len(nbkeys & a.get("_keys", set())), 30) / 15.0)
        if score >= min_score:
            scored.append((score, a))
    # 同点は order の小さい（＝上位に置きたい）記事を優先
    scored.sort(key=lambda x: (-x[0], x[1].get("order", 100)))
    return [a for _, a in scored[:limit]]


def related_articles(article: dict, pool: list[dict], limit: int = 3,
                     min_score: int = 10) -> list[dict]:
    """記事1本に対して、関連度の高い他の記事を limit 本返す。

    2026-08-01 実測: 記事207本のうち204本が本文に他記事へのリンクを
    1本も持たず、記事詳細に関連記事の欄も無かった。ニュース側には
    関連記事があるのに記事側には無く、読み終えた人が次に読むものへ
    移動できない状態だった（週次レポートの「孤立132本」もこれが原因）。

    関連度の測り方はニュース側(relevance_ranked)と同じ。ただし
    足りないぶんを無関係な記事で埋めることはしない。関連していない
    ものを「関連記事」として並べると、読者の信頼と回遊の両方を失う。
    同じカテゴリの記事はわずかに優先する（読者の関心が続きやすい）。

    min_score=10 は実測で決めた。4 と 10 はどちらも 207本すべてに
    3本ずつ付き、12 まで上げると 11本が3本に届かなくなる。上位3本を
    採る設計なので閾値を上げても選ばれる記事は変わらないが、
    弱い関連しか無い記事で無理に3本並べるのを防げる分だけ 10 が良い。
    """
    keys = _keyset(article.get("title", ""), article.get("excerpt", ""))
    if not keys:
        return []
    scored = []
    for a in pool:
        if a["slug"] == article["slug"]:
            continue
        score = len(keys & a["_keys"])
        if a.get("category") and a.get("category") == article.get("category"):
            score += 1
        if score >= min_score:
            scored.append((score, a))
    scored.sort(key=lambda x: (-x[0], x[1].get("order", 100)))
    return [a for _, a in scored[:limit]]


def news_slug(item: dict) -> str:
    """ニュース1件の安定したURLスラッグ。

    元記事URLのハッシュを使う。タイトルは翻訳で変わりうるが
    URLは変わらないため、再ビルドしてもスラッグが安定する。
    """
    src = item.get("source_id") or "news"
    h = hashlib.sha1((item.get("url") or "").encode("utf-8")).hexdigest()[:10]
    return f"{src}-{h}"


# ヒーローのメインに向かない記事の特徴。
# 口語的な見出し、スポーツ・エンタメ寄りの話題、株価の値動きなど、
# 製造業向けB2Bメディアの「顔」として弱いものを後ろに回す。
_WEAK_TITLE = [
    "…", "!?", "！？", "ずりずり", "やばい", "すごい", "だった件", "してみた",
    "アニメ", "映画", "ドラマ", "ゲーム", "グッズ", "回顧", "振り返",
    "株価", "急落", "暴落", "ランキング",
]
# 逆に主役に据えたい主題（産業・技術・国内）
_STRONG_TOPIC = ("rocket", "satellite", "japan", "business")


def _featured_score(item: dict) -> int:
    """ヒーローのメイン適性を点数化する。高いほど主役向き。"""
    title = (item.get("display_title") or item.get("title") or "")
    score = 0
    if any(w in title for w in _WEAK_TITLE):
        score -= 5
    if len(title) < 14:            # 短すぎる見出しは大きく出すと間が持たない
        score -= 2
    for t in item.get("topics", []):
        if t in _STRONG_TOPIC:
            score += 2
    if item.get("lang") == "ja":   # 日本語ソースは訳のぎこちなさがない
        score += 2
    # 本文要約があるページは読み応えがある。
    # 2026-07-30 修正: item.get("body_ja") を見ていたが news.json のフィールドは
    # body_long で、この加点は一度も入っていなかった（445/600件が対象外扱い）。
    if item.get("body_long"):
        score += 3
    return score


def _order_featured(items: list[dict]) -> list[dict]:
    """新しさを保ちつつ、主役に向くものを先頭へ寄せる。

    直近の記事だけを対象に並べ替える。全体を点数順にすると
    古い記事が主役になり、媒体が更新されていないように見えるため。
    """
    head = items[:12]
    rest = items[12:]
    head.sort(key=lambda x: -_featured_score(x))
    return head + rest


# --- ページ分割 ---------------------------------------------------------
def _paginate(items: list, size: int) -> list[list]:
    """items を size 件ずつに分割する。空でも1ページは返す（空表示のため）。"""
    if not items:
        return [[]]
    return [items[i:i + size] for i in range(0, len(items), size)]


def _pagination_ctx(current: int, total: int) -> dict:
    """テンプレートに渡すページャ情報。リンクは現在ページからの相対パス。

    1ページ目は <base>/、2ページ目以降は <base>/<n>/ に出力される。
    したがって base のセグメント数に関係なく、
    1ページ目から見た n ページ目は "n/"、2ページ目以降から見た 1 ページ目は "../"。
    """
    if total <= 1:
        return {"total": 1}

    up = "" if current == 1 else "../"

    def href(p: int) -> str:
        return up if p == 1 else f"{up}{p}/"

    # 表示するページ番号（現在の前後2つ＋先頭・末尾）
    window = {1, total, current}
    for d in (-2, -1, 1, 2):
        if 1 <= current + d <= total:
            window.add(current + d)
    nums = sorted(window)
    entries = []
    prev = 0
    for n in nums:
        if prev and n - prev > 1:
            entries.append({"gap": True})
        entries.append({"num": n, "href": href(n), "current": n == current})
        prev = n
    return {
        "total": total, "current": current, "entries": entries,
        "prev": href(current - 1) if current > 1 else None,
        "next": href(current + 1) if current < total else None,
    }


# --- レンダリング -------------------------------------------------------
class Builder:
    @staticmethod
    def _asset_version() -> str:
        """CSS/JSの内容から短いハッシュを作る。

        ブラウザはCSSを長期キャッシュするため、更新してもURLが同じだと
        古いCSSが使われ続ける。内容が変わったときだけURLが変わるようにする。
        """
        import hashlib
        h = hashlib.sha256()
        for pattern in ("css/*.css", "js/*.js"):
            for p in sorted(config.STATIC_DIR.glob(pattern)):
                h.update(p.read_bytes())
        return h.hexdigest()[:8]

    def __init__(self):
        self.env = Environment(
            loader=FileSystemLoader(str(config.TEMPLATES_DIR)),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True, lstrip_blocks=True,
        )
        # ニュースのタイルが個別ページへ飛ぶか配信元へ飛ぶか（macros.news_tile）
        self.env.globals["news_detail_pages"] = config.NEWS_DETAIL_PAGES
        self.now = datetime.now(timezone.utc)
        self.build_time = (self.now + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M JST")
        self.asset_ver = self._asset_version()
        self.year = self.now.year
        self.base_url = os.environ.get("SITE_BASE_URL", config.SITE_BASE_URL).rstrip("/")
        self.news_raw = []
        self.papers_raw = []
        self.articles_cache: dict[str, list[dict]] = {}
        self.active_categories = list(config.ARTICLE_CATEGORIES)
        # 注目論文の日本語読み解き（tools/gen_paper_readings.py が生成）。
        # 無ければ個別ページを作らないだけで、ビルドは通る。
        # _load_json は未作成時に items=[] を返すので dict だけ受ける。
        self.paper_readings = {}
        # 言語ごとに実際に出力したパスを記録（sitemap生成に使う）
        self.paths_by_lang: dict[str, list[str]] = {l: [] for l in config.LANGS}
        # canonical を他ページに向けたパス。sitemap には載せない
        # （正本でないURLを申告すると矛盾したシグナルになる）
        self.noncanonical: dict[str, set[str]] = {l: set() for l in config.LANGS}
        # noindex にしたページ。sitemap からも外す。
        # 入るのは2種類——自社の要約(body_long)がまだ無いニュース個別ページと、
        # 記事が1本も無いカテゴリページ。どちらも「中身が無いものは
        # 検索結果に出さない、中身が入れば自動で戻る」という同じ扱い。
        self.noindex_paths: dict[str, set[str]] = {l: set() for l in config.LANGS}
        # ニュース個別ページの実公開日（sitemap の lastmod 用）。
        # ビルド日を入れると毎日全ニュースを「今日更新した」と申告する嘘になり、
        # lastmod が信用されず新着の発見が遅れる（2026-09-04 修正）。
        self.news_lastmod: dict[str, str] = {}
        # 記事ページ以外（トップ・一覧・ニュース）がSNSに貼られたときの画像。
        # 2026-08-01 まで static/img/ogp.png を指していたが、そのファイルは
        # 存在せず404だった（配信元にもリポジトリにも無い）。つまり X や
        # Slack に貼っても画像が出ていなかった。
        # サイトを象徴する識別画像を使う。記事ごとの写真は記事側で上書きする。
        _sym = config.STATIC_DIR / "img" / "oni-identity.jpg"
        self.og_fallback_image = (
            f"{self.base_url}/static/img/oni-identity.jpg" if _sym.exists() else "")

    # 相対パス prefix（dist直下=ルート、ページ深さに応じて ../ を積む）
    @staticmethod
    def _rel(depth: int) -> str:
        return "../" * depth if depth else ""

    def _lang_root(self, lang: str) -> str:
        """その言語のルート出力ディレクトリ（ja=dist, en=dist/en）。"""
        return config.DIST_DIR if lang == config.DEFAULT_LANG else config.DIST_DIR / lang

    def _url_for(self, lang: str, path: str) -> str:
        """絶対URL。path は 'news/' など（末尾スラッシュ）。"""
        prefix = "" if lang == config.DEFAULT_LANG else f"{lang}/"
        return f"{self.base_url}/{prefix}{path}"

    def _alternates(self, path: str) -> dict:
        return {l: self._url_for(l, path) for l in config.LANGS}

    def _ctx(self, lang: str, *, depth: int, active: str, path: str,
             page_description: str = "", title_suffix: str | None = None,
             noindex: bool = False, canonical_path: str | None = None) -> dict:
        rel = self._rel(depth)  # 言語ルート基準（ナビ用）
        # アセット(css/js/img)はサイトルート(dist/)基準。en配下は1階層深いので補正。
        asset = rel + ("../" if lang != config.DEFAULT_LANG else "")
        return {
            "lang": lang,
            "t": lambda k: _t(k, lang),
            "site_name": config.SITE_NAME,
            "site_tagline": config.SITE_TAGLINE[lang],
            "site_description": config.SITE_DESCRIPTION[lang],
            "page_description": page_description,
            # <title> の末尾に付く " · AIの鬼"。トップだけ空にして、
            # ブロック側でブランド名を先頭に置いた完全形を組む。
            "title_suffix": (f" · {config.SITE_NAME}"
                             if title_suffix is None else title_suffix),
            "home_title": config.HOME_TITLE,
            "hero_brand": config.HERO_BRAND,
            "hero_brand_sub": config.HERO_BRAND_SUB,
            # True なら noindex, follow を出す（ページネーション2以降・ソース別一覧）
            "noindex": noindex,
            # GA4。空なら base.html 側で計測タグを出力しない
            "ga4_id": config.GA4_MEASUREMENT_ID,
            "rel": rel,
            "asset": asset,
            "asset_ver": self.asset_ver,
            "home_url": rel or "./",
            "active": active,
            "year": self.year,
            "build_time": self.build_time,
            # canonical_path を渡すと、そのURLを正本として申告する。
            # 同一記事が複数の配信元から入って中身が同じページが2枚できたときに
            # 片方へ統合するために使う（2026-07-30、Qiita×Zennの相互投稿で4組）。
            "canonical": self._url_for(lang, canonical_path
                                       if canonical_path is not None else path),
            "site_base_url": self.base_url,
            # 記事カテゴリはナビ・カテゴリチップの両方で使うので常に渡す
            "article_categories": self.active_categories,
            "og_type": "article" if path.startswith("articles/") and path != "articles/" else "website",
            "alternates": self._alternates(path),
            # SNSに貼られたときの画像。記事ページは呼び出し側が share_image を
            # 上書きする。それ以外はここで決めた共通の1枚を使う。
            "og_fallback_image": self.og_fallback_image,
            "share_image": None,
            "share_size": field.dimensions("oni-identity.jpg"),
            # フィルタに出すソース。英語サイトには英語ソースのみ
            # （日本語ソースの記事は英語サイトに載せないため）。
            "news_sources": [
                s for s in config.NEWS_SOURCES
                if lang != "en" or s["lang"] == "en"
            ],
            # AI可視性チェッカー（home.html のウィジェット）用。
            # 別ホスト(Vercel)の絶対URLと Turnstile サイトキーを渡す。
            "diagnose_endpoint": config.DIAGNOSE_ENDPOINT,
            "turnstile_site_key": config.TURNSTILE_SITE_KEY,
            "google_site_verification": config.GOOGLE_SITE_VERIFICATION,
            "bing_msvalidate": config.BING_MSVALIDATE,
        }

    def _source_chips(self, lang: str, up: int, current: str | None) -> list[dict]:
        """ニュースのソース別絞り込みチップ。

        up はそのページから news/ まで戻る階層数。
        ページ分割後も絞り込みが機能するよう、実ページへのリンクとして出す。
        """
        back = "../" * up
        chips = [{"id": None, "name": _t("news.filter_all", lang),
                  "href": back or "./", "current": current is None}]
        for s in config.NEWS_SOURCES:
            if lang == "en" and s["lang"] != "en":
                continue
            chips.append({"id": s["id"], "name": s["name"],
                          "href": f"{back}source/{s['id']}/",
                          "current": current == s["id"]})
        return chips

    def _write(self, lang: str, path: str, html: str) -> None:
        out_dir = self._lang_root(lang) / path
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html, encoding="utf-8")
        self.paths_by_lang[lang].append(path.rstrip("/") + "/")

    def _write_root(self, lang: str, html: str) -> None:
        out_dir = self._lang_root(lang)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(html, encoding="utf-8")
        self.paths_by_lang[lang].append("")

    def build_lang(self, lang: str) -> None:
        articles = load_articles(lang)
        self.articles_cache[lang] = articles
        home_label = _t("nav.home", lang)
        # 記事が1本も無いコーナーはページを作らず、メニューにも出さない。
        # 中身の無いページを索引させるとサイト全体の評価を下げる。
        used = {a.get("category") for a in articles}
        self.active_categories = [c for c in config.ARTICLE_CATEGORIES if c["id"] in used]
        self.env.globals["article_categories"] = self.active_categories

        # --- トップ ---------------------------------------------------------
        self.env.globals["case_links"] = results.PROMINENT
        ctx = self._ctx(lang, depth=0, active="home", path="", title_suffix="",
                        page_description=config.HOME_META_DESCRIPTION.get(
                            lang, config.SITE_DESCRIPTION[lang]))
        newest = sorted(articles, key=lambda a: a.get("date", ""), reverse=True)
        practice = [a for a in newest
                    if a.get("category") in ("jissen", "shippai", "shigoto")]
        observation = [a for a in newest if a.get("category") == "aeo"]
        naka = [a for a in newest if a.get("category") == "naka"]
        by_slug = {a["slug"]: a for a in articles}
        trials = field.read_trials(by_slug)
        topics = field.topic_index(newest)
        # 最新の比較実測も1本掲載。ほかの実測は下の分野別一覧から読める。
        lead_trial = next((a for a in newest if a["trial"]), None)
        recent = [a for a in newest if not a["trial"] or a is lead_trial][:3]
        # 同日に複数あるときは、読者が追試できる記事を先頭にする。
        recent.sort(key=lambda a:(a["date"], bool(a["trial"])), reverse=True)
        ctx.update(by_slug=by_slug, trials=trials, topics=topics, recent=recent,
                   failures=[a for a in newest if a["category"] == "shippai" and a not in recent][:3])
        ctx.update(articles=newest, hero_copy=config.HERO_COPY,
                   hero_sub=config.HERO_SUB, hero_sub_sp=config.HERO_SUB_SP,
                   practice=practice, observation=observation, naka=naka,
                   latest=[], explainer=[], sister=None, topic_nav=[],
                   proof_stats=[])
        ctx["jsonld"] = seo.build_jsonld(
            self.base_url, lang, "home",
            trail=[(home_label, self._url_for(lang, ""))],
            articles=newest)
        self._write_root(lang, self.env.get_template("home.html").render(**ctx))

        # --- 記事一覧 ---------------------------------------------------------
        # 仕事と記事の種類を掛け合わせて絞り込む。一覧の全リンクはHTMLに残す。
        list_desc = "見積・受注、事務・会議、製造・在庫、サイト・集客、業務の自動化から、AIの比較実測、失敗事例、練習問題を探せます。"
        ctx = self._ctx(lang, depth=1, active="articles", path="articles/", page_description=list_desc)
        ctx.update(articles=newest, topics=topics, category=None, pagination=None, work_questions=questions.GROUPS,
                   evidence=list(dict.fromkeys(a["evidence"] for a in newest)))
        ctx["jsonld"] = seo.build_jsonld(
            self.base_url, lang, "articles",
            trail=[(home_label, self._url_for(lang, "")),
                   (_t("nav.articles", lang), self._url_for(lang, "articles/"))],
            articles=newest)
        self._write(lang, "articles", self.env.get_template("articles.html").render(**ctx))

        ctx = self._ctx(lang, depth=1, active="lab", path="lab/", page_description=field.LAB_DESCRIPTION)
        ctx.update(trials=trials, title=field.LAB_TITLE,
                   trace=field.read_trace(trials["invoice"]["data"]) if "invoice" in trials else None,
                   count=sum(t["count"] for t in trials.values()))
        ctx["jsonld"] = seo.build_jsonld(self.base_url, lang, "lab", trials=trials,
            trail=[(home_label, self._url_for(lang, "")), ("実務テスト", self._url_for(lang, "lab/"))])
        self._write(lang, "lab", self.env.get_template("lab.html").render(**ctx))

        ctx = self._ctx(lang, depth=2, active="results", path="lab/results/", page_description=results.DESCRIPTION)
        ctx.update(board=results.compare(trials), trials=trials, title=results.TITLE)
        ctx["jsonld"] = seo.build_jsonld(self.base_url, lang, "results", trials=trials,
            trail=[(home_label, self._url_for(lang, "")), ("実務テスト", self._url_for(lang, "lab/")),
                   ("56問の回答比較", self._url_for(lang, "lab/results/"))])
        self._write(lang, "lab/results", self.env.get_template("results.html").render(**ctx))

        ctx = self._ctx(lang, depth=1, active="pilot", path="pilot/", page_description=pilot.DESCRIPTION)
        ctx.update(groups=pilot.GROUPS, title=pilot.TITLE)
        ctx["jsonld"] = seo.build_jsonld(self.base_url, lang, "pilot",
            trail=[(home_label, self._url_for(lang, "")), ("業務自動化の点検表", self._url_for(lang, "pilot/"))])
        self._write(lang, "pilot", self.env.get_template("pilot.html").render(**ctx))

        # --- コーナー ---------------------------------------------------------
        for cat in self.active_categories:
            items = [a for a in newest if a.get("category") == cat["id"]]
            path = f"{cat['id']}/"
            ctx = self._ctx(lang, depth=1, active=cat["id"], path=path,
                            page_description=cat["desc"])
            ctx.update(articles=items, topics=field.topic_index(items),
                       evidence=list(dict.fromkeys(a["evidence"] for a in items)))
            ctx["category"] = cat
            heading, guides = config.CATEGORY_HUB.get(cat["id"], ("", []))
            ctx["guide_heading"] = heading
            ctx["guides"] = [g for g in guides if g[0] in by_slug]
            if lang == "ja" and cat["id"] in _CATEGORY_SEARCH_TITLE:
                ctx["page_title"] = _CATEGORY_SEARCH_TITLE[cat["id"]]
            ctx["pagination"] = None
            ctx["jsonld"] = seo.build_jsonld(
                self.base_url, lang, "articles",
                trail=[(home_label, self._url_for(lang, "")),
                       (cat["name"], self._url_for(lang, path))],
                articles=items)
            self._write(lang, path.rstrip("/"), self.env.get_template("articles.html").render(**ctx))

        # --- 記事詳細 ---------------------------------------------------------
        prepare_match_keys(articles)
        for a in articles:
            path = f"articles/{a['slug']}/"
            page_url = self._url_for(lang, path)
            ctx = self._ctx(lang, depth=2, active="articles", path=path,
                            page_description=a.get("meta_desc") or a.get("excerpt", ""))
            ctx["article"] = a
            if a["slug"] == inbox.SLUG:
                ctx.update(inbox.context())
            ctx["share_size"] = a["size"]
            if a.get("hero"):
                ctx["share_image"] = (f"{self.base_url}/static/img/{a['hero']}"
                                      if a.get("hero_is_local") else a["hero"])
            curated = [by_slug[s] for s in a["related_slugs"] if s in by_slug and s != a["slug"]]
            ctx["related"] = curated or related_articles(a, articles)
            ctx["show_roi"] = a["slug"] in {"ai-failure-cases-own", "batch-414-failure", "ad-results-per-cost-not-timing"}
            kind = cta_kind(a.get("title"), a.get("excerpt"), category=a.get("category", ""))
            ctx["cta"] = business.cta_banner(kind, lang)
            ctx["cta_kind"] = kind
            cat = config.CATEGORY_BY_TAG.get(a.get("tag", ""))
            trail = [(home_label, self._url_for(lang, ""))]
            if cat and cat in self.active_categories:
                trail.append((cat["name"], self._url_for(lang, f"{cat['id']}/")))
            else:
                trail.append((_t("nav.articles", lang), self._url_for(lang, "articles/")))
            trail.append((a["title"], page_url))
            ctx["jsonld"] = seo.build_jsonld(self.base_url, lang, "article",
                                             article=a, page_url=page_url, trail=trail)
            self._write(lang, f"articles/{a['slug']}",
                        self.env.get_template("article.html").render(**ctx))

        # --- よくある質問 -------------------------------------------------------
        faq_meta, faqs = load_faq(lang)
        if faqs:
            ctx = self._ctx(lang, depth=1, active="faq", path="faq/",
                            page_description=faq_meta.get("excerpt", ""))
            ctx["faqs"] = faqs
            ctx["directory"] = moved.directory(articles)
            ctx["faq_title"] = faq_meta.get("title", _t("faq.title", lang))
            ctx["faq_excerpt"] = faq_meta.get("excerpt", "")
            ctx["jsonld"] = seo.build_jsonld(
                self.base_url, lang, "faq", faqs=faqs,
                trail=[(home_label, self._url_for(lang, "")),
                       (_t("nav.faq", lang), self._url_for(lang, "faq/"))])
            self._write(lang, "faq", self.env.get_template("faq.html").render(**ctx))

        # --- サイト内検索（検索結果ページは索引させない） --------------------------
        ctx = self._ctx(lang, depth=1, active="search", path="search/", noindex=True,
                        page_description=_t("search.subtitle", lang))
        self.noindex_paths[lang].add("search/")
        for a in articles:
            text = article_plain_text(a["html"])
            for slug, marker, title, anchor in [
                ("ai-inspection-recheck-time", "CALCULATOR", "再確認にかかる時間の計算機", "recheck-calc"),
                ("ad-results-per-cost-not-timing", "ADCOMPARE", "広告費1万円あたりの申込数と1件の広告費の計算機", "ad-compare"),
                (inbox.SLUG, "INBOX", "受注メール29通の追試と発注総数・受信順の採点", "mailbox"),
                ("ad-results-per-cost-not-timing", "MARKETING", "マーケティングでAIの費用対効果を試算する計算機", "marketing-roi"),
            ]:
                if a["slug"] == slug:
                    if a["html"].count(f"<p>[{marker}]</p>") != 1:
                        raise ValueError(f"{slug} の段落 [{marker}] が1件ではありません")
                    text = text.replace(f"[{marker}]", title + " " + self._url_for(lang, f"articles/{slug}/#{anchor}"))
            a["plain"] = text
        ctx["work_questions"] = questions.GROUPS
        self.search_json = seo.build_search_index(lang, [], [], newest, faqs)
        ctx["search_version"] = hashlib.sha256(self.search_json.encode()).hexdigest()[:12]
        self._write(lang, "search", self.env.get_template("search.html").render(**ctx))

        ctx = self._ctx(lang, depth=1, active="roi", path="roi/",
                        page_description=config.ROI_DESCRIPTION)
        ctx["title"] = config.ROI_TITLE
        ctx["jsonld"] = seo.build_jsonld(self.base_url, lang, "roi",
            trail=[(home_label, self._url_for(lang, "")),
                   (config.ROI_TITLE, self._url_for(lang, "roi/"))])
        self._write(lang, "roi", self.env.get_template("roi.html").render(**ctx))

        # --- AI可視性チェッカー ----------------------------------------------------
        ctx = self._ctx(lang, depth=1, active="check", path="check/",
                        page_description=_t("check.subtitle", lang))
        ctx["jsonld"] = seo.build_jsonld(
            self.base_url, lang, "check",
            trail=[(home_label, self._url_for(lang, "")),
                   (_t("check.title", lang), self._url_for(lang, "check/"))])
        ctx.update(link_check.context(self.env))
        self._write(lang, "check", self.env.get_template("check.html").render(**ctx))

        # --- 問い合わせ -----------------------------------------------------------
        ctx = self._ctx(lang, depth=1, active="contact", path="contact/",
                        page_description=_t("contact.subtitle", lang))
        ctx["contact_kinds"] = business.contact_kinds(lang)
        ctx["contact_email"] = config.CONTACT_EMAIL
        ctx["google_form_url"] = config.GOOGLE_FORM_URL
        ctx["google_form_height"] = config.GOOGLE_FORM_HEIGHT
        ctx["form_kinds"] = [k["label"] for k in business.contact_kinds(lang)]
        ctx["form_endpoint"] = config.FORM_ENDPOINT
        ctx["form_access_key"] = ""
        ctx["company_name"] = config.COMPANY_NAME
        ctx["company_url"] = config.COMPANY_URL
        ctx["jsonld"] = seo.build_jsonld(
            self.base_url, lang, "contact",
            trail=[(home_label, self._url_for(lang, "")),
                   (_t("contact.title", lang), self._url_for(lang, "contact/"))])
        self._write(lang, "contact", self.env.get_template("contact.html").render(**ctx))

        # --- 運営者 ---------------------------------------------------------------
        ctx = self._ctx(lang, depth=1, active="about", path="about/",
                        page_description=_t("about.subtitle", lang))
        ctx["about_identity"] = business.ABOUT_IDENTITY.get(lang, business.ABOUT_IDENTITY["ja"])
        ctx["about_why"] = business.ABOUT_WHY.get(lang, business.ABOUT_WHY["ja"])
        ctx["about_policy"] = business.EDITORIAL_POLICY.get(lang, business.EDITORIAL_POLICY["ja"])
        ctx["about_howmade"] = business.HOW_WE_WRITE.get(lang, business.HOW_WE_WRITE["ja"])
        ctx["company_profile"] = config.COMPANY_PROFILE
        ctx["jsonld"] = seo.build_jsonld(
            self.base_url, lang, "about",
            trail=[(home_label, self._url_for(lang, "")),
                   (_t("about.title", lang), self._url_for(lang, "about/"))])
        self._write(lang, "about", self.env.get_template("about.html").render(**ctx))

        # --- RSS ------------------------------------------------------------------
        feed = seo.build_feed(self.base_url, lang, newest, [], self.now)
        (self._lang_root(lang) / "feed.xml").write_text(feed, encoding="utf-8")
        print(f"  [{lang}] 記事 {len(articles)}本・コーナー {len(self.active_categories)}"
              f"（{', '.join(c['name'] for c in self.active_categories)}）")

    # --- 付随ファイル ---
    def write_extras(self) -> None:
        dest = config.DIST_DIR / "static"
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(config.STATIC_DIR, dest)
        (config.DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")
        if config.SITE_DOMAIN:
            (config.DIST_DIR / "CNAME").write_text(config.SITE_DOMAIN + "\n", encoding="utf-8")
        (config.DIST_DIR / "robots.txt").write_text(seo.build_robots(self.base_url), encoding="utf-8")

        articles_ja = self.articles_cache.get(config.DEFAULT_LANG) or load_articles(config.DEFAULT_LANG)
        pilot.export_sheet(dest / "ai-oni-checklist.csv")
        link_check.dataset(dest)
        inbox.export(dest / 'inbox', self.base_url)
        trials = field.read_trials({a["slug"]:a for a in articles_ja})
        field.export_trials(trials, dest / "lab")
        results.export(trials, dest / "lab", self.base_url)
        (dest / "search-ja.json").write_text(self.search_json, encoding="utf-8")
        sitemap_paths = {l: [p for p in paths if p not in self.noindex_paths.get(l, set())]
                         for l, paths in self.paths_by_lang.items()}
        # lastmod は記事の実際の更新日。一覧・トップは「いちばん新しい記事の日」にする
        # （ビルドのたびに今日の日付を付けると、毎日更新したという嘘の申告になる）。
        art_lastmod = {f"articles/{a['slug']}/": (a.get("updated") or a["date"])
                       for a in articles_ja if a.get("date")}
        newest_date = max(art_lastmod.values(), default=self.now.date().isoformat())
        # 固定ページは内容を更新した日を使う。日次の新しい記事には連動させない。
        art_lastmod.update({"roi/": "2026-12-30", "contact/": "2026-12-29",
                            "lab/": "2026-12-30", "lab/results/": "2026-12-30", "pilot/": "2026-12-29", "about/": "2026-12-29",
                            "faq/": "2026-12-30", "check/": "2026-12-29"})
        for l, paths in sitemap_paths.items():
            for p in paths:
                if p not in art_lastmod:
                    cat_dates = [art_lastmod[f"articles/{a['slug']}/"] for a in articles_ja
                                 if a.get("date") and p.strip("/") == a.get("category")]
                    art_lastmod[p] = max(cat_dates) if cat_dates else newest_date
        (config.DIST_DIR / "sitemap.xml").write_text(
            seo.build_sitemap(self.base_url, sitemap_paths, self.now, art_lastmod), encoding="utf-8")
        if indexnow.KEY:
            (config.DIST_DIR / indexnow.key_filename()).write_text(indexnow.KEY, encoding="utf-8")

        (config.DIST_DIR / "llms.txt").write_text(
            seo.build_llms_txt(self.base_url, articles_ja, []), encoding="utf-8")
        (config.DIST_DIR / "llms-full.txt").write_text(
            seo.build_llms_full(self.base_url, articles_ja, [], load_faq("ja")[1], []),
            encoding="utf-8")

        # 検索の回答に実在した誤リンクだけを救済。正規URLのみを索引に含める。
        for alias, slug in config.REDIRECTS.items():
            target = next((a for a in articles_ja if a["slug"] == slug), None)
            if not target:
                continue
            path = config.DIST_DIR / alias
            path.mkdir(parents=True, exist_ok=True)
            (path / "index.html").write_text(self.env.from_string(_MOVE).render(
                url=f"{self.base_url}/articles/{slug}/", path=f"/articles/{slug}/", title=target["title"]), encoding="utf-8")

        # 404（任意の深さのURLで返るので、読み込み・リンクはサイト絶対パス）
        ctx = self._ctx(config.DEFAULT_LANG, depth=0, active="", path="404", noindex=True)
        ctx.update(rel="/", asset="/", home_url="/")
        (config.DIST_DIR / "404.html").write_text(
            self.env.from_string(_FOUR04_TPL).render(**ctx), encoding="utf-8")
        print(f"  extras: static/, robots.txt, sitemap.xml({sum(len(v) for v in sitemap_paths.values())}URL), "
              f"llms.txt, llms-full.txt, 404.html, CNAME({config.SITE_DOMAIN})")

    def run(self) -> None:
        print(f"=== AIの鬼 (ai-oni.jp) build @ {self.build_time} ===")
        if config.DIST_DIR.exists():
            shutil.rmtree(config.DIST_DIR)
        config.DIST_DIR.mkdir(parents=True)
        for lang in config.LANGS:
            self.build_lang(lang)
        self.write_extras()
        print(f"=== done → {config.DIST_DIR} ===")


_MOVE = """<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} · AIの鬼</title><link rel="canonical" href="{{ url }}">
<meta http-equiv="refresh" content="0;url={{ path }}"></head>
<body><p>記事を開きます。<a href="{{ path }}">{{ title }}</a></p></body></html>"""


_FOUR04_TPL = """{% extends "base.html" %}
{% block title %}ページが見つかりません{% endblock %}
{% block content %}
<section class="section" style="padding:8vh 0">
  <div class="wrap" style="max-width:640px">
    <h1 style="font-size:clamp(2rem,7vw,3rem);margin:0 0 .5em">
      お探しのページは見つかりませんでした</h1>
    <p class="page-sub">URLが変わったか、掲載を終えた可能性があります。下から探せます。</p>
    <form class="side-search" action="/search/" method="get" role="search">
      <input name="q" type="search" placeholder="記事のキーワードを入力" aria-label="キーワード">
      <button type="submit">検索</button>
    </form>
    <ul style="line-height:2.2;margin:1.5em 0">
      <li><a href="/articles/">記事一覧</a> — 仕事別の事例と練習問題</li>
      <li><a href="/lab/">実務テスト</a> — 56問で手元のAIを試す</li>
      <li><a href="/search/">サイト内検索</a> — キーワードで探す</li>
      <li><a href="/about/">運営者について</a> — 誰が、どうやって書いているか</li>
    </ul>
    <a class="btn btn-primary" href="/">トップへ戻る</a>
  </div>
</section>
{% endblock %}"""


def main() -> int:
    Builder().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
