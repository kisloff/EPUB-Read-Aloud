#!/usr/bin/env python3
"""Rebuild docs/ (the GitHub Pages site) from the RoboReader site mockups.

Usage: python3 tools/build_site.py [path/to/RoboReader]
Default RoboReader path: ../RoboReader (next to this repo).

Inputs : RoboReader/site/mockups/{epub.html,epub-privacy.html,shared.css}
         RoboReader/site/assets/...
         policy/privacy-policy.html  (the policy text lives in THIS repo)
Outputs: docs/index.html, docs/privacy/, docs/en-us/privacy/, docs/shared.css,
         docs/assets/.  docs/CNAME, docs/he/ and docs/en-us/support/ are not touched.
"""
import hashlib, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent.parent
RR = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "RoboReader"
SITE, DOCS = RR / "site", HERE / "docs"
MAIN = "https://agents1440.com/"
SITE_URL = "https://epub-read-aloud.agents1440.com"
DESC = ("Listen to your own EPUB books read aloud on Mac and Android. "
        "It follows along word by word, remembers where you stopped, and reads in about 50 languages.")

VER = hashlib.md5((SITE / "mockups" / "shared.css").read_bytes()).hexdigest()[:8]  # cache-bust the CSS

def fix(h):
    h = h.replace("../assets/", "/assets/").replace('href="shared.css"', f'href="/shared.css?v={VER}"')
    h = (h.replace('href="epub-privacy.html"', 'href="/privacy/"')
          .replace('href="epub.html"', 'href="/"')
          .replace('href="index.html"', f'href="{MAIN}"'))
    h = h.replace(f'<a href="{MAIN}">All apps</a>', "")      # "Apps" tab hidden for now
    h = h.replace(' · </span>', "</span>")
    return h

# assets
need = ["agents1440.png", "epub-icon.png", "mac-reader.png", "badges/appstore-en.svg", "badges/googleplay-en.png"]
shutil.rmtree(DOCS / "assets", ignore_errors=True)
for n in need:
    (DOCS / "assets" / n).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(SITE / "assets" / n, DOCS / "assets" / n)
shutil.copy(SITE / "mockups" / "shared.css", DOCS / "shared.css")

# landing
land = fix((SITE / "mockups" / "epub.html").read_text())
land = land.replace("<title>EPUB Read Aloud — mockup</title>", "<title>EPUB Read Aloud — Agents1440</title>")
import json
ld = json.dumps({
    "@context": "https://schema.org", "@type": "SoftwareApplication",
    "name": "EPUB Read Aloud", "description": DESC,
    "applicationCategory": "BookApplication", "operatingSystem": "macOS, Android",
    "image": SITE_URL + "/assets/epub-icon.png", "url": SITE_URL + "/",
    "publisher": {"@type": "Organization", "name": "Agents1440", "url": MAIN}}, ensure_ascii=False)
land = land.replace("</head>", f'''<meta name="description" content="{DESC}">
<link rel="canonical" href="{SITE_URL}/">
<meta property="og:type" content="website"><meta property="og:site_name" content="Agents1440">
<meta property="og:title" content="EPUB Read Aloud — your books, read aloud">
<meta property="og:description" content="{DESC}">
<meta property="og:url" content="{SITE_URL}/">
<meta property="og:image" content="{SITE_URL}/assets/mac-reader.png">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
</head>''', 1)
(DOCS / "index.html").write_text(land)

# privacy: frame from the mockup, text from policy/privacy-policy.html
policy = (HERE / "policy" / "privacy-policy.html").read_text().strip()
frame = fix((SITE / "mockups" / "epub-privacy.html").read_text())
page = re.sub(r"<main.*?</main>", lambda _: f'<main class="wrap doc">{policy}</main>', frame, flags=re.S)
PDESC = "Privacy Policy for EPUB Read Aloud: what stays on your device and what analytics are collected."
for d in ("privacy", "en-us/privacy"):
    (DOCS / d).mkdir(parents=True, exist_ok=True)
    head = (f'<meta name="description" content="{PDESC}">\n'
            f'<link rel="canonical" href="{SITE_URL}/privacy/">\n</head>')
    (DOCS / d / "index.html").write_text(page.replace("</head>", head, 1))

# crawler files
(DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
(DOCS / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{SITE_URL}{u}</loc></url>\n" for u in ("/", "/privacy/"))
    + "</urlset>\n")
print("built", DOCS)
