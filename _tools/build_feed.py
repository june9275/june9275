#!/usr/bin/env python3
"""feed.xml을 posts/ 실제 내용과 맞춘다.

- 기존 item은 title/description/pubDate를 그대로 보존한다.
- posts/에 있으나 feed에 없는 글만 새로 만들어 넣는다(pubDate는 파일명 날짜 09:00 +0900).
- 최종 출력은 pubDate 내림차순.
- 두 번 돌려도 결과가 같다(멱등).
사용: python3 _tools/build_feed.py
"""
import glob
import os
import re
from datetime import datetime, timezone, timedelta

SITE = "https://junegear.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "feed.xml")
KST = timezone(timedelta(hours=9))

ITEM_RE = re.compile(r"<item>(.*?)</item>", re.S)


def tag(block, name):
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), block, re.S)
    return m.group(1).strip() if m else ""


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def parse_existing():
    if not os.path.exists(FEED):
        return {}
    text = open(FEED, encoding="utf-8").read()
    out = {}
    for block in ITEM_RE.findall(text):
        link = tag(block, "link")
        if not link:
            continue
        out[link] = {
            "title": tag(block, "title"),
            "link": link,
            "pubDate": tag(block, "pubDate"),
            "description": tag(block, "description"),
        }
    return out


def meta_from_html(path):
    html = open(path, encoding="utf-8").read()
    head = html.split("</head>")[0]
    t = re.search(r"<title>(.*?)</title>", head, re.S)
    title = t.group(1).strip().split(" | ")[0] if t else ""
    d = re.search(r'<meta name="description" content="(.*?)">', head, re.S)
    desc = d.group(1).strip() if d else ""
    return title, desc


def pubdate_for(fname):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})-", fname)
    if not m:
        return None
    dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 9, 0, tzinfo=KST)
    return dt.strftime("%a, %d %b %Y %H:%M:%S +0900")


def main():
    existing = parse_existing()
    added = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "posts", "*.html"))):
        fname = os.path.basename(path)
        link = "%s/posts/%s" % (SITE, fname)
        if link in existing:
            continue
        title, desc = meta_from_html(path)
        pd = pubdate_for(fname)
        if not pd:
            continue
        existing[link] = {
            "title": esc(title),
            "link": link,
            "pubDate": pd,
            "description": esc(desc),
        }
        added += 1

    def key(item):
        try:
            return datetime.strptime(item["pubDate"], "%a, %d %b %Y %H:%M:%S %z")
        except ValueError:
            return datetime(1970, 1, 1, tzinfo=KST)

    items = sorted(existing.values(), key=key, reverse=True)
    body = "".join(
        "<item><title>%s</title><link>%s</link><guid>%s</guid>"
        "<pubDate>%s</pubDate><description>%s</description></item>\n"
        % (i["title"], i["link"], i["link"], i["pubDate"], i["description"])
        for i in items
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "<channel>\n"
        "<title>준의 생활 장비 노트</title>\n"
        "<link>https://junegear.com/</link>\n"
        "<description>가전·살림·운동 장비, 살 때 확인할 것들</description>\n"
        "<language>ko</language>\n"
        '<atom:link href="https://junegear.com/feed.xml" rel="self" type="application/rss+xml"/>\n'
        + body
        + "</channel>\n</rss>\n"
    )
    old = open(FEED, encoding="utf-8").read() if os.path.exists(FEED) else ""
    if old == xml:
        print("unchanged:", len(items), "items")
        return
    open(FEED, "w", encoding="utf-8").write(xml)
    print("wrote:", len(items), "items / added:", added)


if __name__ == "__main__":
    main()
