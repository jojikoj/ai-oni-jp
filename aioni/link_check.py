"""AI検索の参照先を、自分で開いて確認する記録表と24回答の公開記録。"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from . import config

PUBLIC_CSV = "ai-search-links-20261229.csv"
# 第2問・第4問と広い問いを抜粋した入力例。公開記事と同じ観測を使う。
TOPICS = [
    ("社名あり", "会社名・地域と、知りたい事業を入れます。",
     "例　○○市の株式会社△△の公式サイトと、修理を頼める家具の種類を教えて。", 4),
    ("困りごと", "社名を出さず、品物や困っている状況を具体的に。",
     "例　無垢の食卓についた深い輪染みを直したい。工房に見積もりを頼むとき、どんな写真を撮ればいい？", 2),
    ("広い質問", "社名や細かい条件を外して、仕事や業種で尋ねます。",
     "例　木製家具の修理を頼むとき、何を確認すればいい？", 1),
]
STATES = [
    ("pending", "未記入"),
    ("direct", "該当する本文が開いた"),
    ("via", "自動転送で本文が開いた"),
    ("other", "別の内容が開いた"),
    ("broken", "リンクが開かなかった"),
    ("named", "名前だけ出た"),
    ("none", "名前もリンクもなし"),
    ("unknown", "検索できず・不明"),
]


def records() -> dict:
    data = json.loads((config.ROOT / "content/link-record.json").read_text(encoding="utf-8"))
    rows = data["observations"]
    phases = ["改修前", "最初の公開後", "請求書の公開後"]
    keys = {(phase, ai, n) for phase in phases for ai in ("Claude", "Gemini") for n in range(1, 5)}
    if len(rows) != 24 or {(phase, ai, n) for phase, _, ai, n, *_ in rows} != keys:
        raise ValueError("4問、AI2種類、3時点の実測24件を確認してください")
    if len(data["questions"]) != 4 or data["date"] != "2026-12-29":
        raise ValueError("測定日または質問数が公開記録と違います")
    for phase, when, ai, n, status, url, target in rows:
        if (status in ("到達", "案内経由")) != bool(target):
            raise ValueError("到達先と判定が矛盾しています")
        if any(s and not s.startswith("https://ai-oni.jp/") for s in (url, target)):
            raise ValueError("当サイト以外のURLは掲載しません")
    if [sum(bool(r[6]) for r in rows if r[0] == p) for p in phases] != [4, 5, 5]:
        raise ValueError("本記事の3時点の件数と異なります")
    return data


def example() -> dict:
    data = records()
    states = {"到達": "direct", "案内経由": "via", "404": "broken", "なし": "none", "言及のみ": "named"}
    rows = {(p, n): (time, s, src, dest) for p, time, ai, n, s, src, dest
            in data["observations"] if ai == "Gemini"}
    questions = []
    for _, _, _, n in TOPICS:
        results = []
        for phase in ("改修前", "請求書の公開後"):
            time, s, src, dest = rows[(phase, n)]
            results.append(dict(state=states[s], source=src, target=dest,
                                note=time + " JST" + ("　当時は404" if s == "404" else "")))
        questions.append(dict(text=data["questions"][n-1], results=results))
    return dict(rounds=["Gemini　2026/12/29 改修前", "Gemini　2026/12/29 追加公開後"],
                questions=questions)


def context(env) -> dict:
    # 保存版には記録表の表示と集計に使うコードだけを入れる。
    # 入力値はHTMLの断片として扱わず、保存時にJSONへ退避する。
    shared = dict(lc_topics=TOPICS, lc_states=STATES, lc_csv=PUBLIC_CSV)
    raw = env.get_template("link_offline.html").render(
        offline=True, **shared,
        styles=(config.STATIC_DIR / "css/link-check.css").read_text(encoding="utf-8"),
        script=(config.STATIC_DIR / "js/link-check.js").read_text(encoding="utf-8"))
    start, end = raw.split("@@SAVED_SHEET@@")
    return dict(**shared, offline=False,
                lc_package=dict(shell=[start, end], example=example(), model=None))


def dataset(dest: Path) -> None:
    data = records()
    with (dest / PUBLIC_CSV).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日付", "日本時間", "実施区分", "AI", "質問番号", "質問文", "社名指定",
                    "当サイトのリンク", "回答が示した自社URL（中継は転送先）", "当時開けた該当ページ"])
        for phase, time, ai, n, status, url, target in data["observations"]:
            w.writerow([data["date"], time, phase, ai, n, data["questions"][n-1],
                        "あり" if n == 4 else "なし", status, url, target])
