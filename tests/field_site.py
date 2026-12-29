"""公開前に python -m aioni.build && python tests/field_site.py 。標準ライブラリだけで点検。"""
import csv
import hashlib
from zipfile import ZipFile
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

root = Path("dist")
origin = "https://ai-oni.jp"
site = ET.parse(root / "sitemap.xml")
pages = {urlsplit(n.findtext("{*}loc")).path: n.findtext("{*}lastmod")
         for n in site.findall("{*}url")}
articles = [u for u in pages if u.startswith("/articles/") and u != "/articles/"]
idx = json.loads((root / "static/search-ja.json").read_text())
by_url = {"/" + el["u"]: el for el in idx}
assert "/lab/" in pages and "/lab/" in by_url
assert "/search/" not in pages
ad = (root / "articles/ad-results-per-cost-not-timing/index.html").read_text()
handoff = (root / "articles/toe-handoff-board/index.html").read_text()
assert ad.count('id="ad-compare"') == 1 and 'href="#ad-compare"' in ad
assert all(f'id="cost-{s}"' in ad for s in ("a-count", "a-spend", "b-count", "b-spend", "net", "raw"))
assert all(f'ad-compare.{ext}?v=' in ad and f'ad-compare.{ext}?v=' not in handoff for ext in ("css", "js"))
for name in ("ADCOMPARE", "MARKETING"):
    assert f'[{name}]' not in ad and f'[{name}]' not in json.dumps(idx) and f'[{name}]' not in (root / 'llms-full.txt').read_text()
assert 'id="marketing-roi"' in ad and 'href="#campaign"' in ad and ad.count('id="campaign"') == 1
assert '9,000円' in ad and '6,000円' in ad and '360分' in ad
assert 'marketing-roi' in (root / "roi/index.html").read_text()
assert all(f'marketing.{ext}?v=' in ad and f'marketing.{ext}?v=' not in handoff for ext in ("css", "js"))
assert 'id="handoff-invoice"' in handoff and 'LO-74' in handoff and 'L0-74' in handoff
assert 'id="trace"' in (root / 'lab/index.html').read_text()
assert 'download="HANDOFF-template.md"' in handoff and 'href="/static/HANDOFF-template.md"' in handoff
assert "#handoff-test" in (root / "static/HANDOFF-template.md").read_text()
assert "ひな形" in str(by_url["/articles/toe-handoff-board/"])
assert "計算機" in str(by_url["/articles/ad-results-per-cost-not-timing/"])
assert "/pilot/" in pages and "/pilot/" in by_url
faq_page = (root/"faq/index.html").read_text()
faq_hits = [hit for hit in idx if hit["k"] == "faq"]
assert len(faq_hits) == faq_page.count('class="faq-item"') >= 1
assert len({hit["u"] for hit in faq_hits}) == len(faq_hits)
assert all('id="' + hit["u"].split("#")[1] + '"' in faq_page and "{#" not in hit["t"] for hit in faq_hits)
assert "/check/#link-check" in by_url and "/faq/#faq-visibility" in by_url
directory = json.loads(faq_page.split('<script id="move-data" type="application/json">')[1].split('</script>')[0])
assert len(directory["exact"]) == 11
assert sorted(set(directory["related"].values())) == list(range(len(directory["guides"])))
assert not (directory["exact"].keys() & directory["related"].keys())
for key, row in directory["exact"].items():
    assert row["path"] == f"/articles/{key}/" and f'href="{row["path"]}"' in faq_page
for row in [*directory["exact"].values(), *directory["guides"]]:
    path, _, anchor = row["path"].partition("#")
    assert path in pages
    if anchor:
        assert f'id="{anchor}"' in (root/path.lstrip("/")/"index.html").read_text()
assert "/faq/#faq-missing" in by_url and 'id="faq-missing"' in faq_page
assert 'data-from-old' in (root/'index.html').read_text()
assert "ai-oni.com/" not in json.dumps(directory)
assert 'href="https://ai-oni.com' not in faq_page
assert "{#visibility}" not in (root/"llms-full.txt").read_text()
assert not any("### " in row.get("body","") or "| --- |" in row.get("body","") for row in idx)
check = (root / "check/index.html").read_text()
src = (root / "articles/toe-own-visibility-10/index.html").read_text()
data = json.loads(check.split('<script id="lc-package" type="application/json">')[1].split('</script>')[0])
shell = "".join(data['shell'])
assert 'googletagmanager' not in shell and 'connect-src \'none\'' in shell
assert "fetch(" not in shell and 'data-lc-source' in shell
assert 'id="link-check"' in check and '#link-check' in src
assert [r['state'] for r in data['example']['questions'][1]['results']]==['broken','via']
with (root / "static/ai-search-links-20261229.csv").open(encoding="utf-8-sig") as f:
    observations = list(csv.reader(f))[1:]
assert len(observations)==24 and all(len(r)==10 for r in observations)
assert [sum(r[4]==str(n) and bool(r[-1]) for r in observations) for n in range(1,5)]==[0,5,3,6]
assert [sum(r[7]=='案内経由' for r in observations), sum(r[7]=='404' for r in observations)]==[1,1]
graph = json.loads(src.split('<script type="application/ld+json">')[1].split('</script>')[0])['@graph']
links, routes = [n for n in graph if n['@type']=='Dataset']
assert links['url'].endswith('/#by-question') and links['distribution'][0]['contentUrl'].endswith('/ai-search-links-20261229.csv')
assert 'download="ai-search-links-20261229.csv"' in src
assert 'download="ai-search-routes-20261229.csv"' in src
assert routes['url'].endswith('/#read-path') and 'id="read-path"' in src
assert routes['distribution'][0]['contentUrl'].endswith('/ai-search-routes-20261229.csv')
article = next(n for n in graph if n['@type']=='Article')
assert [x['@id'] for x in article['isBasedOn']] == [links['url'],routes['url']]
with (root/'static/ai-search-routes-20261229.csv').open(encoding='utf-8-sig') as f:
    history = list(csv.reader(f))[1:]
assert len(history) == len({r[4] for r in history}) == 37
assert all(len(r)==8 and r[5]=='見出しが一致' and r[6].strip() for r in history)
assert sum(r[3]=='https://ai-oni.jp/articles/' for r in history)==24
assert sum(r[7]=='取得できず' for r in history)==5 and sum(r[7]=='未実施' for r in history)==32
pilot = (root/'pilot/index.html').read_text()
worklog = root/'static/ai-oni-run-log.xlsx'
assert 'id="run-log"' in pilot and 'static/ai-oni-run-log.xlsx" download' in pilot
assert '予定5回、開始4回、完了4回、受取確認3回' in pilot
assert worklog.read_bytes()==Path('static/ai-oni-run-log.xlsx').read_bytes()
assert '稼働記録' in str(by_url['/pilot/'])
with (root/'static/ai-oni-checklist.csv').open(encoding='utf-8-sig') as stream:
    checklist = list(csv.reader(stream))
assert len(checklist)==13 and pilot.count('class="pilot-row"')==12
for row in checklist[1:]:
    assert len(row)==9 and f'id="item-{row[0]}"' in pilot and row[2] in pilot
assert not re.search(r'\bdata-(?:case|filter)="[^"]*None',pilot)
alias = (root/'mitsumori-mail-ai/index.html').read_text()
assert 'content="0;url=/articles/jissen-mitsumori-agent/"' in alias
assert 'https://ai-oni.jp/articles/jissen-mitsumori-agent/' in alias
assert '/mitsumori-mail-ai/' not in pages
assert set(articles) == {u for u in by_url if u.startswith("/articles/")}
catalog = (root / "articles/index.html").read_text()
lab = (root / "lab/index.html").read_text()
full = (root / "llms-full.txt").read_text()
assert "[CALCULATOR]" not in full and "外部の研究・調査の解説ほか" not in full
assert "Ti-6Al-4V" in by_url['/articles/jissen-mitsumori-agent/']['body']
assert "HANDOFF.md" in by_url['/articles/toe-handoff-board/']['body']
lab_graph = json.loads(lab.split('<script type="application/ld+json">')[1].split('</script>')[0])['@graph']
datasets = [item for item in lab_graph if item['@type'] == "Dataset"]
assert len(datasets)==4
assert '実務テスト56問' in lab and '672件の判定' in lab
assert '練習問題です' not in (root/'articles/ai-check-after-domain-move/index.html').read_text().split('class="read-note"')[1].split('</aside>')[0]
for item in datasets:
    assert 50 <= len(item["description"]) <= 5000 and item["datePublished"]
    assert 'id="' + urlsplit(item["url"]).fragment + '"' in lab
    for link in item["distribution"]:
        path = urlsplit(link["contentUrl"]).path[1:]
        assert (root / path).is_file() and path in lab
assert "| 確認したこと | 受付の応答 | さらに確認したこと |" in full
assert "### 診断の受付に、移転前の設定が残っていた" in full
assert "data-filter" in catalog
# 一覧はWebPがない記事でも原図を読める。読み込まれる各WebPの存在と形式を検証。
previews = re.findall(r'<source type="image/webp" srcset="[^"]*(static/thumbs/[^"]+)"', catalog)
assert previews
for preview in previews:
    header = (root/preview).read_bytes()[:12]
    assert header[:4] == b"RIFF" and header[8:] == b"WEBP", preview
assert 'class="catalog-controls" data-enhance>' in catalog and 'data-enhance hidden' not in pilot
for url in articles:
    assert url[1:] in catalog, url
    assert origin + url in full
    html = (root / url[1:] / "index.html").read_text()
    article = html.split('<article class="article"')[1].split('</article>')[0]
    assert 'class="reading-toc"' in article and 'class="reading-path"' in article, url
    assert 'data-evidence' in article
    if pages[url]=="2026-12-29":
        assert 'data-quiz=' in article, url
    assert '<h2 id=' in article and not re.search(r'<h[23][^>]*>\s*</h[23]>',article), url
    graph = json.loads(html.split('<script type="application/ld+json">')[1].split('</script>')[0])['@graph']
    node, = [item for item in graph if item['@type']=='Article']
    assert node['dateModified'] == pages[url] and node['url']==origin+url
    assert node['image'] in html and node['articleSection']
    assert node.get('description') and node.get('author')
    ids = re.findall(r'\bid="([^"]+)"',html)
    assert len(ids) == len(set(ids)), (url, "duplicate id")
    assert all(frag in ids for frag in re.findall('href="#([^"]+)"',html)),url
    assert not re.search(r'\[(?:CALCULATOR|LAB)\]|Undefined|None分',html)
for test,amount in [('price',12),('order',16),('meeting',12),('invoice',16)]:
    assert f'id="{test}"' in lab
    folder = root/'static'/'lab'
    with (folder/f'{test}-answers.csv').open(encoding='utf-8-sig') as src:
        answers = list(csv.reader(src))
    assert len(answers) == amount+1
    rows = json.loads((folder/f'{test}-results.json').read_text())
    assert len(rows['cases'])==amount and len(rows['runs'])==12
    assert all(len(r['out'])==amount for r in rows['runs'])
    assert f'id="{test}-compare"' in lab and f'id="{test}-second"' in lab
    chunk = lab.split(f'data-experiment="{test}"')[1].split('data-experiment="')[0]
    pair = json.loads(chunk.split('data-pair>')[1].split('</script>')[0])
    ai, seq = ('gemini',3) if test == "invoice" else ('claude',1)
    for i, variant in enumerate(rows.get('methods', ('short','rules'))):
        trial, = [r for r in rows['runs'] if (r['ai'],r['n'],r['mode']) == (ai,seq,variant)]
        assert len(pair)==2 and pair[i]==trial['out'], (test,variant)

    assert all(key not in str(rows) for key in ('session_id','conversation_id','api_key','total_cost_usd','/Users/'))
    for variant in rows.get('methods', ('short','rules')):
        s = (folder/f'{test}-{variant}.txt').read_text()
        if variant == 'image':
            source = folder / rows['image']
            assert source.name in s and hashlib.sha256(source.read_bytes()).hexdigest() == rows['image_sha256']
            assert (folder/'invoice-practice.xlsx').is_file() and 'invoice-practice.xlsx' in lab
        else:
            assert all(c['input'] in s for c in rows['cases'])
    for c,answer in zip(rows['cases'],answers[1:]):
        assert c['id']==answer[0] and str(c['answer'])==answer[2]

# メール追試は記事、採点画面、ダウンロードで同一の問題と判定を使う。
box = root / "static/inbox"
archive = "ai-oni-inbox-29.zip"
trial = json.loads(Path('content/inbox.json').read_text())
mail = (root / 'articles/ai-order-change-mails/index.html').read_text()
assert mail.count('id="inbox"') == mail.count('id="mailbox"') == 1
assert 'href="#mailbox"' in mail and 'href="#inbox"' in mail
assert all(f'inbox.{ext}?v=' in mail and f'inbox.{ext}?v=' not in ad for ext in ("css", "js"))
for source in (mail, json.dumps(idx), (root / 'llms-full.txt').read_text()):
    assert '[INBOX]' not in source
payload = json.loads(mail.split('<script id="mb-data" type="application/json">')[1].split('</script>')[0])
assert payload["expected"] == trial["expected"]
assert len(payload["prompts"]) == 5 and len(payload["sample"]) == 10
for key, text in payload["prompts"].items():
    assert text.encode() == (box / (key + ".txt")).read_bytes()
    assert hashlib.sha256(text.encode()).hexdigest() == trial["conditions"][key]["sha"]
    assert text.count("受信 ") >= 29 and text.count("\n> ") == 14
assert payload["prompts"]["inbox-short"] == payload["prompts"]["inbox-single"].replace(trial["extra"] + "\n", "", 1)
for row in trial["runs"]:
    if row["n"] == 1:
        assert row["answers"] == payload["sample"][row["method"] + "-" + row["ai"]]
with ZipFile(box / archive) as bundle:
    assert bundle.testzip() is None and len(bundle.namelist()) == 9
    assert set(bundle.namelist()) == {f.name for f in box.iterdir() if f.suffix != ".zip"} | {"README.txt"}
    for name in bundle.namelist():
        data = bundle.read(name)
        if name != "README.txt":
            assert (box / name).read_bytes() == data and f"static/inbox/{name}" in mail
        for word in ("/Users/", "session_id", "conversation_id", "api_key", "total_cost_usd"):
            assert word not in data.decode()


def read_inbox(name):
    with (box / name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.reader(src))[1:]


mails = read_inbox("receipts.csv")
baseline = read_inbox("reference.csv")
measurements = read_inbox("answers.csv")
assert (len(mails), len(baseline), len(measurements)) == (29, 16, 480)
assert sum(len(m[4].split()) for m in mails) == 14
correct = {k: (q, seq) for k, q, seq, why in baseline}
for k, (q, seq) in correct.items():
    assert seq == " ".join(row[1] for row in sorted(mails) if row[2] == k)
assert len({tuple(x[:5]) for x in measurements}) == 480
for _, _, _, _, k, q, ans, hit, seq, got, ordered in measurements:
    assert (q, seq) == correct[k]
    assert int(hit) == (q == ans) and int(ordered) == (seq == got) == 1
main = [r for r in measurements if r[0] == '4条件の比較']
extra = [r for r in measurements if r[0] == '追加確認']
assert (len(main), sum(x[5] == "保留" for x in main), len(extra)) == (384, 120, 96)
wrong = [r for r in main if r[7] == "0"]
assert len(wrong) == 6 and all(x[2] == "Claude Opus 5.6" and x[4:7] == ["O03", "保留", "40"] for x in wrong)
assert all(r[7] == "1" for r in extra) and '384件中378件' in mail and '96件' in mail
schema = json.loads(mail.split('<script type="application/ld+json">')[1].split('</script>')[0])["@graph"]
dataset, = [n for n in schema if n["@type"] == "Dataset"]
assert dataset["@id"] == origin + "/articles/ai-order-change-mails/#inbox"
assert any({"@id": dataset["@id"]} in n.get("isBasedOn", []) for n in schema)
assert {d["contentUrl"] for d in dataset["distribution"]} == {
    origin + "/static/inbox/" + name for name in [archive, "answers.csv", "reference.csv", "receipts.csv"]
}

# 記事一覧の16回答はJavaScriptを待たずに質問、本文、根拠の順に読める。
guide_page = (root / 'articles/index.html').read_text()
finder = (root / 'search/index.html').read_text()
assert 'href="#work-questions"' in guide_page and 'href="#article-filters"' in guide_page
guesses = [d for d in idx if d.get("guide")]
assert len(guesses) == len({d["guide"] for d in guesses}) == 16
for htm in (guide_page, finder):
    assert 'questions.css?v=' in htm and htm.count('class="wq"') == 16
    for row in guesses:
        assert row.get("context")
        card = htm.split('id="ask-' + row['guide'] + '">')[1].split('</details>')[0]
        title = card.split('<summary>')[1].split('</summary>')[0]
        line = card.split('<p>')[1].split('</p>')[0]
        assert title in row['phrases'] and line in row['phrases']
        action = card.split('<a href="../')[1].split('"')[0]
        page, _, part = action.partition('#')
        assert '/' + page in pages
        if part:
            assert 'id="' + part + '"' in (root / page / 'index.html').read_text()
# 画像で判定だけを返す本試験と、転記も求めた追試の採点を混ぜない。
trace_page = (root / 'articles/ai-invoice-duplicate-check/index.html').read_text()
trace_rows = trace_page.split('id="trace-scores"')[1].split('</table>')[0].split('<tbody>')[1]
trace = json.loads((root / 'static/lab/invoice-trace-results.json').read_text())
lines = [re.sub('<[^>]+>', '', row).strip().splitlines() for row in re.findall(r'<tr>(.*?)</tr>', trace_rows, re.S)]
assert len(lines) == len(trace["runs"]) == 6
for record in trace["runs"]:
    ai = "Claude Opus 5.6" if record["ai"] == "claude" else "Gemini Hydrogen"
    out = record["out"]
    totals = [sum(out[k][i] == val for i, val in trace["expected"][k].items()) for k in ("decision", "invoice")]
    assert [ai, str(record["n"]) + "回目", str(totals[0]) + "/16問", str(totals[1]) + "/32行"] in lines
assert 'id="mail-visibility"' in (root / 'articles/toe-own-visibility-10/index.html').read_text()
paper = (root / 'static/ai-oni-workbook-12.pdf').read_bytes()
assert paper.startswith(b'%PDF-') and paper.rstrip().endswith(b'%%EOF') and len(paper) > 100_000
assert lab.count('id="paper"') == 1 and 'download="ai-oni-workbook-12.pdf"' in lab
nodes = json.loads(lab.split('<script type="application/ld+json">')[1].split('</script>')[0])["@graph"]
material, = [n for n in nodes if n["@type"] == "LearningResource"]
assert material["encoding"]["contentUrl"] == origin + '/static/ai-oni-workbook-12.pdf'
assert material["url"] == origin + '/lab/#paper'
print('OK', len(articles), '記事、実務テスト56問と回答、受信29通の追試、質問16件と演習冊子、目次、記事一覧、検索データ')
