"""ビルド後に python3 tests/site.py でサイトマップ掲載ページを点検。"""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


base = "https://ai-oni.jp/"
dist = Path("dist")
urls = [loc.text for loc in ET.parse(dist / "sitemap.xml").findall(".//{*}loc")]
assert base + "roi/" in urls and len(set(urls)) == len(urls)
titles, descriptions = set(), set()
for url in urls:
    html = (dist / urlsplit(url).path.strip("/") / "index.html").read_text()
    page = Page(html)
    tags = page.tags
    assert sum(tag == "h1" for tag, _ in tags) == 1, url
    assert [a["href"] for _, a in tags if a.get("rel") == "canonical"] == [url], url
    assert not any("noindex" in a.get("content", "") for _, a in tags if a.get("name") == "robots"), url
    title = html.split("<title>")[1].split("</title>")[0]
    description, = [a["content"] for _, a in tags if a.get("name") == "description"]
    assert title and title not in titles and description and description not in descriptions, url
    titles.add(title)
    descriptions.add(description)
    for data in html.split('<script type="application/ld+json">')[1:]:
        json.loads(data.split("</script>")[0])
    for tag, attrs in tags:
        link = attrs.get("href") or attrs.get("src")
        if not link:
            continue
        dest = urlsplit(urljoin(url, link))
        if dest.hostname == "ai-oni.jp":
            path = dist / dest.path.strip("/")
            if path.is_dir():
                path /= "index.html"
            assert path.is_file(), (url, link)
            if dest.fragment and path.suffix == ".html":
                assert f'id="{dest.fragment}"' in path.read_text(), (url, link)
print(f"OK: {len(urls)} pages")
