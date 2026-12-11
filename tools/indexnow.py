#!/usr/bin/env python3
"""Tell Bing, Yandex, Naver, Seznam and other IndexNow engines which pages changed.

Run after the push is live on GitHub Pages:
  python3 tools/indexnow.py              every page in docs/sitemap.xml changed on its newest date
  python3 tools/indexnow.py --all        every page in the sitemap (first time, or a site-wide change)
  python3 tools/indexnow.py URL [URL…]   only these pages (also for deleted ones)

The key is public by design: docs/<key>.txt proves that we own the site.
"""
import json, pathlib, re, sys, urllib.request
import xml.etree.ElementTree as ET

DOCS = pathlib.Path(__file__).resolve().parent.parent / "docs"
HOST = (DOCS / "CNAME").read_text().strip()
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

def fetch(url, data=None):
    req = urllib.request.Request(url, data, {"User-Agent": "indexnow-submit",
                                             "Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode()

def sitemap_urls(everything):
    pages = [(u.findtext(NS + "loc"), u.findtext(NS + "lastmod") or "")
             for u in ET.parse(DOCS / "sitemap.xml").getroot()]
    newest = max(date for _, date in pages)
    return list(dict.fromkeys(loc for loc, date in pages if everything or date == newest))

def main(args):
    key = next(p.stem for p in DOCS.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem))
    key_url = f"https://{HOST}/{key}.txt"
    if fetch(key_url)[1].strip() != key:
        sys.exit(f"{key_url} does not serve the key; is the site published?")
    urls = [a for a in args if a != "--all"] or sitemap_urls("--all" in args)
    body = {"host": HOST, "key": key, "keyLocation": key_url, "urlList": urls}
    status, _ = fetch("https://api.indexnow.org/indexnow", json.dumps(body).encode())
    print(f"IndexNow: HTTP {status}, {len(urls)} URLs")

if __name__ == "__main__":
    main(sys.argv[1:])
