"""自社の失敗12件を、読者が記録に使える問いに置き換える。"""
from __future__ import annotations
import csv
from pathlib import Path
import json

from . import config

TITLE = "AIによる業務自動化の点検表｜自社の失敗12件から作ったチェックリスト"
DESCRIPTION = ("業務自動化で起きた12件の失敗から、AIに任せる範囲、答えの照合、稼働と成果を点検。"
               "予定と実際の回数を比べ、未確認の点と次にすることを記録できます。空欄のCSVも無料で配布。")
GROUPS = json.loads((config.CONTENT_DIR / "pilot.json").read_text(encoding="utf-8"))
ITEMS = [item for group in GROUPS for item in group["items"]]
if sorted(item[0] for item in ITEMS) != list(range(1, 13)) or any(len(item) != 4 for item in ITEMS):
    raise ValueError("点検表と失敗の記録の番号が対応していません")


def export_sheet(path: Path) -> None:
    """印刷や社内での共有にも使える未記入の表。"""
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["元の記録番号", "段階", "点検すること", "確かめ方", "対応の例",
                         "判定", "根拠の記録", "担当", "再確認日"])
        for group in GROUPS:
            for number, title, check, action in group["items"]:
                writer.writerow([number, group["title"], title, check, action, "未確認", "", "", ""])
