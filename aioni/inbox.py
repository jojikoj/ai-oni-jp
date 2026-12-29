"""架空の受信メール29通を使った追試。本試験の56問とは別に集計する。"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo

from . import config

SLUG = "ai-order-change-mails"
HERE = "articles/" + SLUG + "/#inbox"
ARCHIVE = "ai-oni-inbox-29.zip"
MODES = ("grouped-short", "inbox-short", "grouped-rules", "inbox-rules", "inbox-single")
MODELS = {"claude": "Claude Opus 5.6", "gemini": "Gemini Hydrogen（High）"}


def _unique(pairs):
    output = dict(pairs)
    if len(output) != len(pairs):
        raise ValueError("受注の記録でキーが重複しています")
    return output


def _read() -> dict:
    return json.loads((config.CONTENT_DIR / "inbox.json").read_text(encoding="utf-8"),
                      object_pairs_hook=_unique)


def prompt(record: dict, key: str) -> str:
    additions = [record["company"]] if key.endswith("-rules") else (
        [record["extra"]] if key == "inbox-single" else [])
    start = "\n".join([record["common"], *additions, record["format"]])
    by_id = {e["id"]: e for e in record["letters"]}
    text = []
    for receipt in record["conditions"][key]["sequence"]:
        mail = by_id[receipt]
        body = [f'受信 {mail["time"]}　{receipt}　注文 {mail["order"]}', mail["text"]]
        for prior in mail["quote"]:
            quoted = by_id[prior]
            body.append(f'> {quoted["time"]}　{prior}　{quoted["text"]}')
        text.append("\n".join(body))
    return start + "\n\n" + "\n\n".join(text) + "\n"


def load() -> dict:
    source = _read()
    docs = source["letters"]
    standards = {row["order"]: row for row in source["expected"]}
    first = json.loads((config.CONTENT_DIR / "experiments/order.json").read_text(encoding="utf-8"))
    if {k: x["qty"] for k, x in standards.items()} != {x["id"]: x["answer"] for x in first["cases"]}:
        raise ValueError("本試験で先に定めた注文数と追試の基準が異なります")
    if (len(standards) != 16 or len(source["expected"]) != 16 or len(docs) != 29 or
            len({d["time"] for d in docs}) != 29 or len({d["id"] for d in docs}) != 29 or
            any(not re.fullmatch(r'R[0-9]{3}', d["id"]) or d["order"] not in standards for d in docs)):
        raise ValueError("注文またはメールの件数・ID・時刻に誤りがあります")
    for k, task in standards.items():
        received = [d for d in sorted(docs, key=lambda e: e["time"]) if d["order"] == k]
        if [d["id"] for d in received] != task["ids"] or not task["ids"]:
            raise ValueError(f"{k} の受信順が異なります")
        for i, doc in enumerate(received):
            if doc["quote"] != task["ids"][:i][::-1]:
                raise ValueError(f"{k} の引用元が異なります")
    groups = [e["id"] for e in sorted(docs, key=lambda d: (d["order"], d["time"]))]
    inbox = [e["id"] for e in sorted(docs, key=lambda d: d["time"], reverse=True)]
    method = source["conditions"]
    keys = {(key, model, n) for key in MODES for model in MODELS for n in (1, 2, 3)}
    got = {(r["method"], r["ai"], r["n"]) for r in source["runs"]}
    if keys != got or len(keys) != len(source["runs"]) or set(method) != set(MODES):
        raise ValueError("追試の実施条件・回数を確認してください")
    for key in MODES:
        task = method[key]
        code = prompt(source, key)
        if (task["sequence"] != (groups if key.startswith("grouped") else inbox) or
                hashlib.sha256(code.encode()).hexdigest() != task["sha"] or len(code) != task["size"]):
            raise ValueError(f"{key} の指示か入力が測定前の記録から変わっています")
    for run in source["runs"]:
        if set(run["answers"]) != set(standards):
            raise ValueError("回答に過不足があります")
        for payload in run["answers"].values():
            qty, ids = payload
            if not ((type(qty) is int and qty >= 0) or qty == "保留") or type(ids) is not list or any(
                    not re.fullmatch(r'R[0-9]{3}', i) for i in ids):
                raise ValueError("想定外の返答形式。原本を再確認してください")
    return source


def context() -> dict:
    data = load()
    prompts = {k: prompt(data, k) for k in MODES}
    samples = {r["method"] + "-" + r["ai"]: r["answers"] for r in data["runs"] if r["n"] == 1}
    return {"inbox_data": {"expected": data["expected"], "prompts": prompts, "sample": samples},
            "inbox_modes": [(k, data["conditions"][k]["name"]) for k in MODES],
            "inbox_archive": ARCHIVE}


def _csv(rows) -> bytes:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\r\n")
    for row in rows:
        if any(str(x).lstrip().startswith(("=", "@", "-", "+")) for x in row):
            raise ValueError("セル先頭を確認してください")
        writer.writerow(row)
    return buf.getvalue().encode("utf-8-sig")


def export(folder: Path, base: str) -> None:
    """5本の指示、全回答、メールと基準表を同じ記録から生成する。"""
    folder.mkdir(exist_ok=True, parents=True)
    data = load()
    answers = [["集計", "並び・指示", "AI", "回", "注文ID", "編集部の個数", "回答の個数", "個数一致",
                "古い順の受信ID", "回答の受信ID", "受信IDと順序の一致"]]
    guide = [["注文ID", "発注総数", "受信ID（古い順）", "判断の根拠"]]
    messages = [["受信時刻", "受信ID", "注文ID", "今回の本文", "過去の引用元（新しい順）"]]
    for e in sorted(data["letters"], key=lambda x: x["time"]):
        messages.append([e["time"], e["id"], e["order"], e["text"], " ".join(e["quote"])])
    for row in data["expected"]:
        guide.append([row["order"], row["qty"], " ".join(row["ids"]), row["why"]])
    for run in data["runs"]:
        mode = run["method"]
        for row in data["expected"]:
            k = row["order"]
            qty, ids = run["answers"][k]
            answers.append(["追加確認" if mode == "inbox-single" else "4条件の比較",
                            data["conditions"][mode]["name"], MODELS[run["ai"]], run["n"], k,
                            row["qty"], qty, int(row["qty"] == qty), " ".join(row["ids"]),
                            " ".join(ids), int(ids == row["ids"])])
    files = {k + ".txt": prompt(data, k).encode() for k in MODES}
    files.update({"receipts.csv": _csv(messages), "answers.csv": _csv(answers),
                  "reference.csv": _csv(guide)})
    for name, payload in files.items():
        (folder / name).write_bytes(payload)
    info = [
        "AIの鬼　受信メール29通と過去の引用14か所から16注文を読み直す",
        base.rstrip("/") + "/" + HERE, "実施日　" + data["date"] + "（日本時間）", "",
        "すべて架空の注文です。注文IDは教材用に付けました。実際の取引先・メールは使っていません。",
        "最初は5本の指示のうち1本だけを選び、新規の会話に本文を丸ごと貼り付けます。",
        "別の条件を試す場合は会話を新しくしてください。答えや基準表は渡しません。",
        "受信IDは古い順に確認し、引用は再度数えません。発注総数と受信IDの列は別々に比較します。",
        "", "各ファイルの内容", "receipts.csv　受信29通、本文、引用元",
        "reference.csv　16注文の採点基準。本試験で確定済みの発注総数を採用。",
        "answers.csv　2種類のAI、各条件3回、全30回分のJSONの値を1注文1行で記録。一致は1、不一致は0。",
        "受信IDを半角空白で区切っています。1回の依頼で16注文すべてを答えてもらいました。",
        "最初の4条件384件と、その後1行だけ足した追加確認96件は別に集計してください。",
        "前者で見つかった差を調べるため、後者は同じ教材で再確認しました。未知のメールへの効果は未検証です。",
        "入力には元の短文と異なる文章や形式を使用。本文の長さだけの影響は特定できません。", "",
    ]
    for key in MODES:
        info.append(f"{key}.txt　{data['conditions'][key]['name']}")
    info += ["", "指示とメールを含む各テキストのSHA-256（改行LF、UTF-8）"]
    info += [f"{data['conditions'][k]['sha']}  {k}.txt" for k in MODES]
    files["README.txt"] = ("\n".join(info) + "\n").encode()
    # 再ビルドのたびにファイル内時刻が変わらないよう、実施日で固定する。
    with ZipFile(folder / ARCHIVE, "w") as zipfile:
        for name, payload in sorted(files.items()):
            entry = ZipInfo(name, (2026, 12, 30, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            zipfile.writestr(entry, payload)
