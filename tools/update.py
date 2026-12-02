#!/usr/bin/env python3
"""Refresh status.json and add log entries from the search project's own result files.

Runs on the coordinating computer (not in GitHub Actions):
    python3 tools/update.py /path/to/project            # rewrite status.json, append new entries
    python3 tools/update.py /path/to/project --push     # ... then commit and push if anything changed

Only COUNTS and coverage are written. Prime values, bases and k values are never copied to this repository.
"""
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = sys.argv[1]
TWO64 = 2 ** 64


def lines(pattern):
    out = set()
    for fn in glob.glob(os.path.join(P, pattern)):
        with open(fn) as f:
            for ln in f:
                ln = ln.strip()
                if ln and not ln.startswith(("DONE", "#")):
                    out.add(ln)
    return out


def contiguous(pattern, unit):
    """Number of finished chunks 0..n-1 (files containing a DONE line), times unit."""
    n = 0
    while True:
        fn = os.path.join(P, pattern % n)
        try:
            with open(fn) as f:
                if "DONE" not in f.read():
                    break
        except OSError:
            break
        n += 1
    return n * unit


def primes_in(pattern, field):
    t = 0
    for fn in glob.glob(os.path.join(P, pattern)):
        with open(fn) as f:
            for ln in f:
                if ln.startswith("DONE"):
                    p = ln.split()
                    try:
                        t += int(p[field])
                    except (IndexError, ValueError):
                        pass
    return t


def sci(x):
    m, e = ("%.1e" % x).split("e")
    return "%s × 10^%d" % (m, int(e))


def best_near_miss():
    """(closeness, quotient) of the closest near miss in every checked result held here."""
    best = None
    for pat in ("frontier/out/chunk_*.txt", "dist/data/results/frontier/chunk*_a*.txt", "frontier/forge/chunk_*.txt"):
        for fn in glob.glob(os.path.join(P, pat)):
            with open(fn) as f:
                for ln in f:
                    if ln.startswith("NM"):
                        _, d, a = ln.split()[:3]
                        x = 2 * abs(int(a)) / (TWO64 + int(d))
                        if best is None or x < best[0]:
                            best = (x, int(a))
    return best if best else (None, None)


frontier_d = contiguous("frontier/out/chunk_%d.txt", 2 ** 32)
wss_d = contiguous("wss/out/wss_%d.txt", 2 ** 32)
frontier_primes = primes_in("frontier/out/chunk_*.txt", 6)
frontier_hits = sum(1 for ln in lines("frontier/out/chunk_*.txt") if ln.startswith("HIT"))
gw = len(lines("multibase/run3/mb3_*.txt"))
kw_solved = len({ln.split()[0] for ln in lines("kwss/out/chunk_*.txt") if ln.split()[0].isdigit()})
cert = set()
try:
    for ln in open(os.path.join(P, "kwss/pass2/CERTIFIED.md")):
        m = re.match(r"\|\s*(\d+)\s*\|", ln)
        if m and "CERTIFIED SMALLEST" in ln:
            cert.add(m.group(1))
except OSError:
    pass
nm, nm_q = best_near_miss()
today = datetime.now().strftime("%Y-%m-%d")

status = {
    "updated": datetime.now().strftime("%-d %B %Y, %H:%M") + " (Pacific time)",
    "headline": "Looking for the third Wieferich prime",
    "intro": "Only two Wieferich primes are known: **1093** and **3511**, both found over a century ago. Every prime up "
             "to about 2^64 has been checked by earlier searches without finding another.\n\nThis project searches "
             "beyond that point, and logs everything it finds along the way, including near misses and new primes "
             "of closely related kinds.",
    "stats": [
        {"value": "No" if frontier_hits == 0 else "YES", "label": "third Wieferich prime found yet"},
                {"value": "2^64 + " + sci(frontier_d), "label": "every prime tested up to here"},
        {"value": sci(nm) if nm else "-", "label": "closest near miss, quotient {:,} (0 would be a hit)".format(nm_q) if nm_q else "closest near miss"},
        {"value": str(kw_solved), "label": "open k-Wall-Sun-Sun cases solved (%d certified smallest)" % len(cert)},
        {"value": str(gw), "label": "new generalised Wieferich primes"},
    ],
    "note": "New primes are listed by count only. Their values are withheld until they have been reported.",
}

with open(os.path.join(HERE, "discoveries.json"), encoding="utf-8") as f:
    entries = json.load(f)
ids = {e["id"] for e in entries}
added = []


def add(id_, kind, title, summary):
    if id_ not in ids:
        entries.append({"id": id_, "date": today, "kind": kind, "title": title, "summary": summary})
        ids.add(id_)
        added.append(id_)


if frontier_hits:
    add("wieferich-hit-%d" % frontier_hits, "discovery", "A candidate third Wieferich prime",
        "The scanner has reported a hit. It is being verified independently before anything more is said.")
have_gw = max([int(i.split("-")[-1]) for i in ids if i.startswith("gw-total-")] or [0])
if gw > have_gw:
    add("gw-total-%d" % gw, "discovery", "New generalised Wieferich prime: %d in total" % gw,
        "The all-bases search found %d more, bringing the total to %d." % (gw - have_gw, gw))
have_kw = max([int(i.split("-")[-1]) for i in ids if i.startswith("kwss-total-")] or [0])
if kw_solved > have_kw:
    add("kwss-total-%d" % kw_solved, "discovery", "k-Wall-Sun-Sun: %d open cases solved" % kw_solved,
        "%d more previously open values of k now have a known prime." % (kw_solved - have_kw))
have_c = max([int(i.split("-")[-1]) for i in ids if i.startswith("kwss-certified-")] or [0])
if len(cert) > have_c:
    add("kwss-certified-%d" % len(cert), "verification", "%d new primes now certified smallest" % len(cert),
        "An independent re-scan of the range below each prime found nothing smaller.")
step = int(frontier_d // 10 ** 13)
if step >= 1:
    add("frontier-%de13" % step, "coverage", "Every prime up to 2^64 + %d × 10^13 tested" % step,
        "The main search has now covered every prime from 2^64 to 2^64 + %d × 10^13 with no Wieferich prime." % step)
prev = None
try:
    prev = json.load(open(os.path.join(HERE, "status.json"))).get("_best_nm")
except (OSError, ValueError):
    pass
if nm and prev and nm < prev * 0.999:
    add("nm-" + ("%.2e" % nm).replace(".", "p").replace("e-", "e-"), "near miss",
        "New closest near miss: %s" % sci(nm),
        "A prime above 2^64 came within %s of being a Wieferich prime, relative to its size. Its Fermat quotient is "
        "**%s**; a Wieferich prime has quotient 0. The previous best was %s." % (sci(nm), "{:,}".format(nm_q), sci(prev)))
status["_best_nm"] = nm
status["_best_q"] = nm_q
# live counter: every chunk whose result has been received and checked, from this computer and from the others.
# Rate = primes in results that arrived in the last 20 minutes, per second.
import time
WINDOW = 1200
seen, total, recent = set(), 0, 0
sources = [("frontier/out/chunk_*.txt", r"chunk_(\d+)\.txt$"), ("dist/data/results/frontier/chunk*_a*.txt", r"chunk(\d+)_a\d+\.txt$"),
           ("frontier/forge/chunk_*.txt", r"chunk_(\d+)\.txt$")]
for pat, rx in sources:
    for fn in glob.glob(os.path.join(P, pat)):
        m = re.search(rx, fn)
        if not m or int(m.group(1)) in seen:
            continue
        with open(fn) as f:
            for ln in f:
                if ln.startswith("DONE"):
                    n = int(ln.split()[6])
                    seen.add(int(m.group(1)))
                    total += n
                    if time.time() - os.path.getmtime(fn) < WINDOW:
                        recent += n
status["_primes"] = total
status["_rate"] = round(recent / float(WINDOW), 1)
status["_epoch"] = int(time.time())
status["_chunks"] = len(seen)

with open(os.path.join(HERE, "status.json"), "w", encoding="utf-8") as f:
    json.dump(status, f, indent=1, ensure_ascii=False)
    f.write("\n")
if added:
    with open(os.path.join(HERE, "discoveries.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1, ensure_ascii=False)
        f.write("\n")
print("status written; new entries:", added or "none")

if "--push" in sys.argv:
    run = lambda *a: subprocess.run(a, cwd=HERE, check=True)
    if subprocess.run(["git", "status", "--porcelain", "status.json", "discoveries.json"], cwd=HERE,
                      capture_output=True, text=True).stdout.strip():
        run("git", "add", "status.json", "discoveries.json")
        run("git", "commit", "-q", "-m", "update: " + (", ".join(added) if added else "status"))
        run("git", "pull", "-q", "--rebase")
        run("git", "push", "-q")
        print("pushed")
