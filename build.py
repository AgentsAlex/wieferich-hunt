#!/usr/bin/env python3
"""Static site builder. Standard library only.

Reads discoveries.json and status.json, writes the site into _site/.
Run:  python3 build.py
"""
import html
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "_site")
REPO_URL = os.environ.get("SITE_REPO_URL", "https://github.com/AgentsAlex/wieferich-hunt")
TITLE = "The Wieferich Hunt"

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1c1a;--muted:#6b6862;--line:#e3e0d8;--card:#fff;--accent:#8a3b12;--tag:#f1ede3}
@media (prefers-color-scheme:dark){:root{--bg:#161513;--fg:#ece9e2;--muted:#a09c93;--line:#33302b;--card:#1f1d1a;--accent:#e9a36f;--tag:#2a2723}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 Georgia,'Iowan Old Style','Times New Roman',serif}
.wrap{max-width:46rem;margin:0 auto;padding:0 1.1rem}
header{border-bottom:1px solid var(--line);padding:1rem 0}
header .wrap{display:flex;flex-wrap:wrap;gap:.4rem 1.4rem;align-items:baseline;justify-content:space-between}
.brand{font-weight:700;font-size:1.15rem;color:var(--fg);text-decoration:none}
nav a{margin-right:1.1rem;color:var(--muted);text-decoration:none;font:15px/1.4 system-ui,sans-serif}
nav a:hover,nav a.on{color:var(--accent)}
main{padding:2rem 0 3rem}
h1{font-size:2rem;line-height:1.2;margin:.2rem 0 1rem}
h2{font-size:1.3rem;margin:2.2rem 0 .6rem}
a{color:var(--accent)}
.lead{font-size:1.15rem}
.muted,.meta{color:var(--muted);font:14px/1.5 system-ui,sans-serif}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.8rem;margin:1rem 0}
.stat{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.8rem 1rem}
.stat b{display:block;font-size:1.45rem;line-height:1.25;font-variant-numeric:tabular-nums}
.stat span{color:var(--muted);font:14px/1.4 system-ui,sans-serif}
.entry{border-top:1px solid var(--line);padding:1.1rem 0}
.entry h3{margin:.15rem 0 .3rem;font-size:1.15rem}
.entry h3 a{color:var(--fg);text-decoration:none}
.entry h3 a:hover{color:var(--accent)}
.entry p{margin:.3rem 0}
.tag{display:inline-block;background:var(--tag);border-radius:999px;padding:.05rem .6rem;margin-left:.5rem;font:12px/1.6 system-ui,sans-serif;color:var(--muted)}
.year{font:600 14px/1 system-ui,sans-serif;color:var(--muted);letter-spacing:.06em;margin:2rem 0 .4rem}
.pager{display:flex;justify-content:space-between;gap:1rem;margin-top:2.5rem;font:15px/1.4 system-ui,sans-serif}
.note{background:var(--tag);border-radius:8px;padding:.7rem 1rem;font:15px/1.5 system-ui,sans-serif}
footer{border-top:1px solid var(--line);padding:1.2rem 0 2.5rem}
code{font-size:.9em}
"""


def esc(s):
    return html.escape(str(s), quote=True)


def md_inline(s):
    """Escape, then allow [text](url), **bold** and `code`."""
    s = esc(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def paragraphs(text):
    return "".join("<p>%s</p>" % md_inline(p.strip()) for p in str(text).split("\n\n") if p.strip())


def nice_date(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%-d %B %Y")
    except ValueError:
        return d


def commit_for(entry_id):
    """Commit that first added this entry to discoveries.json (needs full git history)."""
    try:
        out = subprocess.run(
            ["git", "log", "--reverse", "--format=%H", "-S", '"id": "%s"' % entry_id, "--", "discoveries.json"],
            cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.split()
        return out[0] if out else None
    except Exception:
        return None


def page(path, title, body, active=""):
    depth = path.count("/")
    up = "../" * depth
    nav = [("", "Home", "home"), ("discoveries/", "Discoveries", "disc"), ("about/", "How it works", "about")]
    links = "".join('<a href="%s"%s>%s</a>' % ((up + href) or "./", ' class="on"' if key == active else "", name)
                    for href, name, key in nav)
    doc = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<link rel="stylesheet" href="%sstyle.css">
<link rel="alternate" type="application/atom+xml" title="Discoveries" href="%sfeed.xml">
</head><body>
<header><div class="wrap"><a class="brand" href="%s">%s</a><nav>%s</nav></div></header>
<main><div class="wrap">%s</div></main>
<footer><div class="wrap muted">Built automatically from <a href="%s">the repository</a>. Last build: %s UTC.</div></footer>
</body></html>
""" % (esc(title if title == TITLE else title + " · " + TITLE), up, up, up or "./", TITLE, links, body, REPO_URL,
       datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"))
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(doc)


def entry_link(e):
    if e.get("link"):
        return e["link"], "source"
    c = commit_for(e["id"])
    if c:
        return "%s/commit/%s" % (REPO_URL, c), "commit " + c[:7]
    return "%s/blob/main/discoveries.json" % REPO_URL, "log file"


def entry_card(e, up):
    return ('<div class="entry"><div class="meta">%s<span class="tag">%s</span></div>'
            '<h3><a href="%sdiscoveries/%s/">%s</a></h3><p>%s</p></div>'
            % (esc(nice_date(e["date"])), esc(e.get("kind", "result")), up, esc(e["id"]), esc(e["title"]),
               md_inline(e["summary"])))


def main():
    with open(os.path.join(ROOT, "discoveries.json"), encoding="utf-8") as f:
        entries = json.load(f)
    with open(os.path.join(ROOT, "status.json"), encoding="utf-8") as f:
        status = json.load(f)

    ids = set()
    for i, e in enumerate(entries):
        for k in ("id", "date", "title", "summary"):
            if k not in e:
                raise SystemExit("discoveries.json entry %d is missing '%s'" % (i, k))
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", e["id"]):
            raise SystemExit("bad id %r: use lower-case letters, digits and dashes" % e["id"])
        if e["id"] in ids:
            raise SystemExit("duplicate id %r" % e["id"])
        ids.add(e["id"])
        e["_n"] = i
    # newest first; within a day, later in the file = newer
    entries.sort(key=lambda e: (e["date"], e["_n"]), reverse=True)

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "style.css"), "w") as f:
        f.write(CSS)
    open(os.path.join(OUT, ".nojekyll"), "w").close()

    # ---- home
    stats = "".join('<div class="stat"><b>%s</b><span>%s</span></div>' % (esc(s["value"]), esc(s["label"]))
                    for s in status.get("stats", []))
    home = """<h1>%s</h1>
<div class="lead">%s</div>
<h2>Where things stand</h2>
<p class="meta">Status as of %s.</p>
<div class="stats">%s</div>
%s
<h2>Latest entries</h2>
%s
<p><a href="discoveries/">All %d entries →</a></p>
""" % (esc(status.get("headline", TITLE)), paragraphs(status.get("intro", "")), esc(status.get("updated", "")), stats,
       ('<p class="note">%s</p>' % md_inline(status["note"])) if status.get("note") else "",
       "".join(entry_card(e, "") for e in entries[:5]), len(entries))
    page("index.html", TITLE, home, "home")

    # ---- discoveries index
    body, last = ["<h1>Discoveries</h1><p class=\"muted\">Every result, however small, newest first. %d entries. "
                  "<a href=\"../feed.xml\">Feed</a></p>" % len(entries)], None
    for e in entries:
        month = datetime.strptime(e["date"], "%Y-%m-%d").strftime("%B %Y").upper()
        if month != last:
            body.append('<div class="year">%s</div>' % month)
            last = month
        body.append(entry_card(e, "../"))
    page("discoveries/index.html", "Discoveries", "".join(body), "disc")

    # ---- one page per entry
    for i, e in enumerate(entries):
        url, label = entry_link(e)
        newer = entries[i - 1] if i > 0 else None
        older = entries[i + 1] if i + 1 < len(entries) else None
        pager = '<div class="pager"><span>%s</span><span>%s</span></div>' % (
            '<a href="../%s/">← Newer: %s</a>' % (newer["id"], esc(newer["title"])) if newer else "",
            '<a href="../%s/">Older: %s →</a>' % (older["id"], esc(older["title"])) if older else "")
        b = """<p class="meta"><a href="../">Discoveries</a> / %s<span class="tag">%s</span></p>
<h1>%s</h1><p class="lead">%s</p>%s
<p class="meta">Recorded in: <a href="%s">%s</a></p>%s""" % (
            esc(nice_date(e["date"])), esc(e.get("kind", "result")), esc(e["title"]), md_inline(e["summary"]),
            paragraphs(e.get("details", "")), esc(url), esc(label), pager)
        page("discoveries/%s/index.html" % e["id"], e["title"], b, "disc")

    # ---- about
    with open(os.path.join(ROOT, "about.md"), encoding="utf-8") as f:
        about = f.read()
    parts = []
    for block in about.split("\n\n"):
        block = block.strip()
        if block.startswith("# "):
            parts.append("<h1>%s</h1>" % esc(block[2:]))
        elif block.startswith("## "):
            parts.append("<h2>%s</h2>" % esc(block[3:]))
        elif block:
            parts.append("<p>%s</p>" % md_inline(" ".join(block.split("\n"))))
    page("about/index.html", "How it works", "".join(parts), "about")

    # ---- feed
    items = "".join(
        "<entry><title>%s</title><id>%s/discoveries/%s/</id><updated>%sT12:00:00Z</updated><summary>%s</summary></entry>"
        % (esc(e["title"]), REPO_URL, esc(e["id"]), esc(e["date"]), esc(e["summary"])) for e in entries[:30])
    with open(os.path.join(OUT, "feed.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>%s</title>'
                "<id>%s</id><updated>%sZ</updated>%s</feed>"
                % (TITLE, REPO_URL, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), items))
    print("built %d entries into %s" % (len(entries), OUT))


if __name__ == "__main__":
    main()
