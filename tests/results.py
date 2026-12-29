"""比較ページに載せた56問の個々の値を、保存された回答と突き合わせる。"""
from pathlib import Path
import csv
import json
import re
from zipfile import ZipFile

root = Path("dist")
folder = root/"static"/"lab"
board = (root/"lab"/"results"/"index.html").read_text()
assert len(re.findall(r'<article class="case-sheet"', board)) == 56
assert "672件" in board and "13件" in board
table = (folder/"answers-672.csv").open(encoding="utf-8-sig", newline="")
with table:
    records = list(csv.DictReader(table))
assert len(records) == 672
assert sum(r["基準との比較"]=="異なる" for r in records)==13
assert set(r["問題番号"] for r in records if r["基準との比較"]=="異なる")=={"D12","P03","P10"}
count = 0
for key in ["price","invoice","order","meeting"]:
    data = json.loads((Path("content/experiments")/f"{key}.json").read_text())
    methods = data.get("methods",{"short":"基本の指示","rules":"業務ルール付き"})
    for item in data["cases"]:
        key_id = item["id"]
        section = board.split(f'<article class="case-sheet" id="{key_id}"')[1].split("</article>")[0]
        assert section.count("data-run=")==12
        for run in data["runs"]:
            tag = f'data-run="{run["ai"]}-{run["mode"]}-{run["n"]}"'
            cell = section.split(tag)[1].split("</td>")[0]
            value = run["out"][key_id]
            unit = "円" if key=="price" else "個"
            expected = f"{value:,}"+unit if isinstance(value,int) else value
            assert cell.endswith(">"+expected), (key_id, tag, value)
            match = value==item["answer"]
            assert ('class="different"' in cell) != match
            entry, = [r for r in records if r["問題番号"]==key_id and r["AI"].lower().startswith(run["ai"])
                      and r["条件"]==methods[run["mode"]] and int(r["回"])==run["n"]]
            assert (entry["基準との比較"]=="同じ")==match and entry["回答"]==str(value)
            assert entry["基準の答え"]==str(item["answer"]) and entry["入力した行"]==item["input"]
            assert entry["判定理由"]==item["why"] and entry["参照先"]=="https://ai-oni.jp/lab/results/#"+key_id
            count+=1
assert count==672
with ZipFile(folder/"ai-oni-56.zip") as bundle:
    assert bundle.testzip() is None and len(bundle.namelist())==19
    for name in bundle.namelist():
        assert name==Path(name).name and not name.startswith(".")
        if name == "README.txt":
            assert "672" in bundle.read(name).decode("utf-8-sig")
        else:
            assert bundle.read(name)==(folder/name).read_bytes()
print("OK 56問、672判定、13件の差、同梱19ファイル")
