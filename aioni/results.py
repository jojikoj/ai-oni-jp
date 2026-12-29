"""同じ試験記録から閲覧用の表、縦持ちCSV、再集計用のファイル一式を作る。"""
from __future__ import annotations

import csv
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from .field import MODELS

TITLE = "ClaudeとGeminiの回答比較｜請求書・単価・受注・議事録の56問"
DESCRIPTION = ("ClaudeとGeminiに事務の56問を各2条件で3回ずつ依頼。判定が分かれたのは請求番号のOと0、"
               "値上げ後の単価を含む3問。問題を選んで672件の回答と判定基準を比較でき、CSVもダウンロードできます。")
LABELS = {"price": "価格改定", "invoice": "請求書", "order": "受注メール", "meeting": "議事録"}
FEATURED = {
    "D12": ("英字Oと数字0", "同じ38,500円の請求書。二重登録？",
            "文字で渡した6回はすべて「未登録」。画像ではGeminiの3回目だけ「一致」と答えました。"
            "同じ取引先で同額でも、二重登録と判断する前に原本と台帳で番号の2文字目を照合します。"),
    "P03": ("5袋の端数", "合計4,648円。単価も登録できる？",
            "基本の指示では両方のAIが4,648円と計算しました。整数しか入力できない単価欄と、"
            "丸め方が未定なら止めるルールを伝えると、どちらも3回とも「保留」と答えました。"),
    "P10": ("月をまたぐ分納", "4月と5月に5袋ずつ。注文全体をどう扱う？",
            "4月30日の5袋は単価830円、5月1日の5袋は929.6円。基本の指示では両方のAIが8,798円と回答しました。"
            "後半の単価が登録できないときは、前半を含む注文全体を保留にする取り決めです。"),
}
PROMINENT = {"price": "P03", "invoice": "D12", "order": "O10", "meeting": "M12"}
CSV_FILE = "answers-672.csv"
ZIP_FILE = "ai-oni-56.zip"


def display(value, key: str) -> str:
    if not isinstance(value, int):
        return str(value)
    return f"{value:,}" + ("円" if key == "price" else "個")


def compare(trials: dict) -> dict:
    rows = []
    for key, trial in trials.items():
        data = trial["data"]
        assert data["tested"] == "2026-12-29"
        for case in data["cases"]:
            code = case["id"]
            cells = []
            for ai, model in MODELS.items():
                for mode, method in trial["methods"].items():
                    group = sorted((r for r in data["runs"] if r["ai"] == ai and r["mode"] == mode),
                                   key=lambda r: r["n"])
                    assert [run["n"] for run in group] == [1,2,3]
                    for r in group:
                        value = r["out"][code]
                        cells.append(dict(model=model, ai=ai, method=method, mode=mode, n=r["n"],
                                          value=value, text=display(value, key), match=value == case["answer"]))
            miss = sum(not cell["match"] for cell in cells)
            item = dict(key=key, label=LABELS[key], case=case, code=code, cells=cells, miss=miss,
                        expected=display(case["answer"],key), featured=FEATURED.get(code))
            rows.append(item)
    assert len(rows) == len({q["code"] for q in rows}) == 56
    assert {q["code"]: q["miss"] for q in rows if q["miss"]} == {"P03":6, "P10":6, "D12":1}
    rows.sort(key=lambda q:list(FEATURED).index(q["code"]) if q["featured"] else 3)
    return dict(rows=rows, featured=FEATURED, labels=LABELS, examples=PROMINENT,
                csv=CSV_FILE, archive=ZIP_FILE, decisions=sum(len(q["cells"]) for q in rows),
                differences=sum(q["miss"] for q in rows))


def export(trials: dict, folder: Path, site: str) -> None:
    """追試は本試験に混ぜない。ZIPに公開していないファイルが入らないようにする。"""
    view = compare(trials)
    with (folder / CSV_FILE).open("w", encoding="utf-8-sig", newline="") as stream:
        dst = csv.writer(stream)
        dst.writerow(["問題番号","課題","入力した行","基準の答え","判定理由","AI","条件","回","回答","基準との比較","参照先"])
        for row in view["rows"]:
            case = row["case"]
            for cell in row["cells"]:
                fields = [row["code"], row["label"], case["input"], case["answer"], case["why"],
                          cell["model"], cell["method"], cell["n"], cell["value"],
                          "同じ" if cell["match"] else "異なる", site+"/lab/results/#"+row["code"]]
                if any(isinstance(s,str) and s.lstrip().startswith(("=", "+", "-", "@")) for s in fields):
                    raise ValueError("入力行に数式として解釈される可能性がある文字列があります")
                dst.writerow(fields)
    files = [CSV_FILE, "ledger.png"]
    readme = ["AIの鬼　事務の56問と672件の判定", "株式会社TOE・AIの鬼編集部　2026年12月29日",
              site + "/lab/results/", "", "最初に answers-672.csv を表計算ソフトで開きます。",
              "「基準との比較」が「異なる」の行は13行です。番号はD12が1行、P03とP10が各6行です。",
              "課題ごとに問題をまとめて、2つのAIに各2条件で3回ずつ依頼しました。"
              "56問を12回ずつ判定した値で、672種類の問題ではありません。",
              "すべて架空の業務例です。実務の正答率やAIの順位を示しません。",
              "価格改定の2問で判定が分かれたのは、基本の指示に単価の入力条件がなかったためです。",
              "", "同じ問題を試す", "下の課題ごとに txt の全文を新しい会話へコピーします。",
              "invoice-image.txt だけは同梱の ledger.png を添えます。回答の採点は "+site+"/lab/ でできます。",
              "answers.csv は1問につき1行、results.json は実際に与えた指示、判定基準と各回の回答です。",
              "価格は円、受注数は個です。請求書の番号の転記も調べた追試6回は別の試験です。",
              "追試の記録　"+site+"/lab/#trace",""]
    for key, trial in trials.items():
        readme.append(f"【{LABELS[key]}】 {trial['count']}問　{site}/lab/#{key}")
        for mode, label in trial["methods"].items():
            filename = f"{key}-{mode}.txt"
            files.append(filename)
            readme.append(f"　{filename}　{label}")
        files.extend([f"{key}-answers.csv", f"{key}-results.json"])
        readme.append(f"　{key}-answers.csv　{key}-results.json")
    with ZipFile(folder / ZIP_FILE, "w") as archive:
        for filename in ["README.txt", *files]:
            raw = (("\n".join(readme)+"\n").encode("utf-8-sig") if filename == "README.txt"
                   else (folder / filename).read_bytes())
            info = ZipInfo(filename, date_time=(2026,12,29,0,0,0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
