#!/usr/bin/env python3
"""Refresh status.json (and live.json) and add log entries from the search project's own result files.

Runs on the coordinating computer (not in GitHub Actions):
    python3 tools/update.py /path/to/project            # rewrite status.json + live.json, append new log entries
    python3 tools/update.py /path/to/project --push     # ... then commit and push main if anything changed

Only counts, coverage, closeness values and Fermat quotients are written. Prime values, bases and k values are never
copied to this repository.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = sys.argv[1]
TWO64 = 2 ** 64
CACHE = os.path.join(HERE, ".cache.json")
WINDOW = 1200          # seconds: window for the measured rate of the CPU swarm
RECENT_X = 1e-10       # a "close call" for the live feed
SOURCES = [            # (directory, file-name pattern, label, counts toward the windowed rate)
    ("frontier/out", r"chunk_(\d+)\.txt$", "laptop", False),
    ("dist/data/results/frontier", r"chunk(\d+)_a\d+\.txt$", "Swarm", True),
    ("frontier/forge", r"chunk_(\d+)\.txt$", "Forge", False),
]


def lines(pattern):
    out = set()
    for fn in glob.glob(os.path.join(P, pattern)):
        with open(fn) as f:
            for ln in f:
                ln = ln.strip()
                if ln and not ln.startswith(("DONE", "#")):
                    out.add(ln)
    return out


def sci(x):
    m, e = ("%.1e" % x).split("e")
    return "%s × 10^%d" % (m, int(e))


# ---- incremental scan of every checked result file (new files only)
try:
    C = json.load(open(CACHE))
    assert C.get("v") == 2
except Exception:
    C = {"v": 2, "files": {}, "chunks": [], "primes": 0, "hits": 0, "top": [], "recent": [], "arrivals": []}
seen_files = C["files"]
chunks = set(C["chunks"])
now = time.time()
for d, rx, label, windowed in SOURCES:
    full = os.path.join(P, d)
    if not os.path.isdir(full):
        continue
    done_names = seen_files.setdefault(d, {})
    with os.scandir(full) as it:
        for ent in it:
            m = re.search(rx, ent.name)
            if not m or ent.name in done_names:
                continue
            k = int(m.group(1))
            prp, nms, hits, ok = 0, [], 0, False
            with open(ent.path) as f:
                for ln in f:
                    if ln.startswith("NM"):
                        _, dd, a = ln.split()[:3]
                        nms.append((2 * abs(int(a)) / (TWO64 + int(dd)), int(a)))
                    elif ln.startswith("HIT"):
                        hits += 1
                    elif ln.startswith("DONE"):
                        prp = int(ln.split()[6])
                        ok = True
            if not ok:
                continue                      # unfinished file: look again next time
            done_names[ent.name] = 1
            if k in chunks:
                continue                      # the same chunk from a second source: count once
            chunks.add(k)
            mt = int(ent.stat().st_mtime)
            C["primes"] += prp
            C["hits"] += hits
            if windowed:
                C["arrivals"].append([mt, prp])
            for x, a in nms:
                if x < RECENT_X:
                    C["recent"].append([mt, x, a, label])
                if len(C["top"]) < 40 or x < C["top"][-1][0]:
                    C["top"].append([x, a, label, mt])
                    C["top"].sort()
                    del C["top"][40:]
C["chunks"] = sorted(chunks)
C["recent"] = sorted(C["recent"], reverse=True)[:60]
C["arrivals"] = [a for a in C["arrivals"] if now - a[0] < 3 * WINDOW]
json.dump(C, open(CACHE + ".tmp", "w"))
os.replace(CACHE + ".tmp", CACHE)

# ---- Forge units: one index line per checked unit (a range of chunks)
units, unit_primes, unit_chunks = [], 0, 0
top = [list(t) for t in C["top"]]
recent = [list(r) for r in C["recent"]]
ulist = []
try:
    for ln in open(os.path.join(P, "frontier/forge_units/index.jsonl")):
        u = json.loads(ln)
        ulist.append(u)
        units.append((u["first"], u["last"]))
        unit_primes += u["prp"]
        unit_chunks += u["last"] - u["first"] + 1
        for x, a in u["close"]:
            recent.append([u["t"], x, a, u.get("by", "Forge")])
            top.append([x, a, u.get("by", "Forge"), u["t"]])
except OSError:
    pass
# streams: a unit continues a stream when it starts where an earlier unit ended. For each live stream: its pace
# (last unit's primes over the time between its last two units) and an estimate of the work done since its last unit.
ends, unit_rate, inflight, chunk_rate = {}, 0.0, 0.0, 0.0
next_due, last_unit = [], None
for u in sorted(ulist, key=lambda u: u["t"]):
    prev = ends.pop(u["first"] - 1, None)
    ends[u["last"]] = (u, prev[0] if prev else None)
for last, (u, pu) in ends.items():
    if pu is None:
        gap = 900.0 if now - u["t"] < 1200 else None      # first unit of a stream: assume about 15 minutes
    else:
        gap = float(u["t"] - pu["t"])
    if gap and gap > 0 and now - u["t"] < 3 * gap:
        r = u["prp"] / gap
        unit_rate += r
        chunk_rate += (u["last"] - u["first"] + 1) / gap
        inflight += r * min(now - u["t"], 1.5 * gap)
        next_due.append(int(u["t"] + gap))
if ulist:
    lu = max(ulist, key=lambda u: u["t"])
    last_unit = {"t": lu["t"], "primes": lu["prp"], "n": lu["last"] - lu["first"] + 1}
top.sort()
top = top[:40]
recent = sorted(recent, reverse=True)[:60]

# latest close calls: quotient within 15,000,000 (from the best-ever list of the older results and from every batch)
QMAX = 15000000
close15 = {}
for x, a, lab, t in [tuple(v) for v in C["top"]]:
    if abs(a) <= QMAX:
        close15[(t, a)] = [t, x, a, lab]
for u in ulist:
    for x, a in u["close"]:
        if abs(a) <= QMAX:
            close15[(u["t"], a)] = [u["t"], x, a, "x"]
close15 = sorted(close15.values(), reverse=True)

# contiguous coverage from chunk 0 (single chunks, then unit ranges)
cont = 0
while cont in chunks:
    cont += 1
moved = True
while moved:
    moved = False
    for a, b in units:
        if a <= cont <= b:
            cont = b + 1
            moved = True
    while cont in chunks:
        cont += 1
        moved = True
frontier_d = cont * 2 ** 32

# ---- rate: CPU swarm arrivals in the window + Forge units that arrived in the last 30 minutes
rate = sum(p for t, p in C["arrivals"] if now - t < WINDOW) / float(WINDOW) + unit_rate

gw = len(lines("multibase/run3/mb3_*.txt"))
# all-bases coverage: blocks [k e9, (k+1) e9) with a finished file, contiguous from 4.8e12; pace from the unit ledger
ab_done = set()
for fn in glob.glob(os.path.join(P, "multibase/run3/mb3_*_L2003.txt")):
    m = re.search(r"mb3_(\d+)_(\d+)_L2003\.txt$", fn)
    if m and int(m.group(2)) - int(m.group(1)) == 10 ** 9:
        ab_done.add(int(m.group(1)) // 10 ** 9)
ab_cont = 4800
while ab_cont in ab_done:
    ab_cont += 1
ab_rate, ab_next = 0.0, []
try:
    for ln in open(os.path.join(P, "multibase/allbases_units.jsonl")):
        u = json.loads(ln)
        if now - u["t"] < 1800:
            ab_rate += u["primes"] / 1800.0
except OSError:
    pass
kw_solved = len({ln.split()[0] for ln in lines("kwss/out/chunk_*.txt") if ln.split()[0].isdigit()})
cert = set()
try:
    for ln in open(os.path.join(P, "kwss/pass2/CERTIFIED.md")):
        m = re.match(r"\|\s*(\d+)\s*\|", ln)
        if m and "CERTIFIED SMALLEST" in ln:
            cert.add(m.group(1))
except OSError:
    pass
# ---- individual finds for the "New primes" page: when, and the rough size only (no values)
import math
finds_gw, finds_kw = [], []
for fn in glob.glob(os.path.join(P, "multibase/run3/mb3_*.txt")):
    mt = int(os.path.getmtime(fn))
    with open(fn) as f:
        for ln in f:
            pr = ln.split()
            if len(pr) == 2 and pr[0].isdigit() and pr[1].isdigit():
                finds_gw.append((int(pr[1]), mt))
finds_gw.sort()
kbest = {}
for fn in glob.glob(os.path.join(P, "kwss/out/chunk_*.txt")):
    mt = int(os.path.getmtime(fn))
    with open(fn) as f:
        for ln in f:
            pr = ln.split()
            if len(pr) == 2 and pr[0].isdigit() and pr[1].isdigit():
                k, pp = int(pr[0]), int(pr[1])
                if k not in kbest or pp < kbest[k][0]:
                    kbest[k] = (pp, mt)
for k, (pp, mt) in sorted(kbest.items(), key=lambda kv: kv[1][0]):
    finds_kw.append((pp, mt, str(k) in cert))


def size2(n):
    e = int(math.floor(math.log10(n)))
    return "%.1f × 10^%d" % (n / 10.0 ** e, e)


nm, nm_q = (top[0][0], top[0][1]) if top else (None, None)
today = datetime.now().strftime("%Y-%m-%d")

status = {
    "updated": datetime.now().strftime("%-d %B %Y, %H:%M") + " (Pacific time)",
    "headline": "Looking for the third Wieferich prime",
    "intro": "Only two Wieferich primes are known: **1093** and **3511**, both found over a century ago. Every prime up "
             "to about 2^64 has been checked by earlier searches without finding another.\n\nThis project searches "
             "beyond that point, and logs everything it finds along the way, including near misses and new primes "
             "of closely related kinds.",
    "stats": [
        {"value": "No" if C["hits"] == 0 else "YES", "label": "third Wieferich prime found yet"},
        {"value": "2^64 + " + sci(frontier_d), "label": "every prime tested up to here, without a gap"},
        {"value": sci(nm) if nm else "-",
         "label": "closest near miss, quotient {:,} (0 would be a hit)".format(nm_q) if nm_q else "closest near miss"},
        {"value": str(kw_solved), "label": "open k-Wall-Sun-Sun cases solved (%d certified smallest)" % len(cert)},
        {"value": str(gw), "label": "new generalised Wieferich primes"},
    ],
    "note": "New primes are listed by count only. Their values are withheld until they have been reported.",
    "_best_nm": nm, "_best_q": nm_q,
    "_primes": C["primes"] + unit_primes, "_inflight": int(inflight), "_rate": round(rate, 1), "_epoch": int(now), "_pieces": len(chunks) + unit_chunks,
    "_next": sorted(next_due), "_last_unit": last_unit,
    "_finds": {
        "gw": [{"n": i + 1, "t": mt, "size": size2(pp)} for i, (pp, mt) in enumerate(finds_gw)],
        "kw": [{"n": i + 1, "t": mt, "size": "10^%d" % int(math.floor(math.log10(pp))), "smallest": c}
               for i, (pp, mt, c) in enumerate(finds_kw)],
    },
    "_batches": [{"t": u["t"], "primes": u["prp"], "x": u["close"][0][0] if u["close"] else None,
                  "q": u["close"][0][1] if u["close"] else None}
                 for u in sorted(ulist, key=lambda u: -u["t"])[:12]],
    "_batch_count": len(ulist),
    "_searches": [
        {"name": "Wieferich primes, base 2", "where": "primes 2^64 + d",
         "done": "every prime to 2^64 + %s" % sci(frontier_d),
         "pace": ("%.2f billion primes per second" % (unit_rate / 1e9)) if chunk_rate else "between units",
         "eta": ("about %.0f days to reach 2^64 + 2^57 at this pace" % ((2 ** 25 - cont) / chunk_rate / 86400)) if chunk_rate else "",
         "found": "none; closest quotient {:,}".format(nm_q) if nm_q else "none"},
        {"name": "Generalised Wieferich primes, bases 1053 to 10125", "where": "primes above 4.8 × 10^12",
         "done": "every prime to %.3f × 10^12 (bases with all prime factors ≤ 2003)" % (ab_cont / 1000.0),
         "pace": ("%.2f million primes per second, each tested against 7,522 bases" % (ab_rate / 1e6)) if ab_rate else "between units",
         "eta": "", "found": "%d new primes" % gw},
        {"name": "k-Wall-Sun-Sun primes, 55 open k up to 1024", "where": "primes below 10^12",
         "done": "complete to 10^12", "pace": "finished", "eta": "",
         "found": "%d cases solved, %d certified smallest" % (kw_solved, len(cert))},
    ],
    "_top": [{"x": x, "q": a, "t": t} for x, a, lab, t in top[:10]],
    "_recent": [{"t": t, "x": x, "q": a} for t, x, a, lab in close15[:10]],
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


if C["hits"]:
    add("wieferich-hit-%d" % C["hits"], "discovery", "A candidate third Wieferich prime",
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
    add("nm-" + ("%.2e" % nm).replace(".", "p"), "near miss", "New closest near miss: %s" % sci(nm),
        "A prime above 2^64 came within %s of being a Wieferich prime, relative to its size. Its Fermat quotient is "
        "**%s**; a Wieferich prime has quotient 0. The previous best was %s." % (sci(nm), "{:,}".format(nm_q), sci(prev)))

for name in ("status.json", "live.json"):
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        json.dump(status, f, indent=1, ensure_ascii=False)
        f.write("\n")
if added:
    with open(os.path.join(HERE, "discoveries.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1, ensure_ascii=False)
        f.write("\n")
print("status written; new entries:", added or "none")
if added:
    open(os.path.join(HERE, ".push_now"), "w").close()

if "--push" in sys.argv:
    run = lambda *a: subprocess.run(a, cwd=HERE, check=True)
    if subprocess.run(["git", "status", "--porcelain", "status.json", "discoveries.json"], cwd=HERE,
                      capture_output=True, text=True).stdout.strip():
        run("git", "add", "status.json", "discoveries.json")
        run("git", "commit", "-q", "-m", "update: " + (", ".join(added) if added else "status"))
        run("git", "pull", "-q", "--rebase", "--autostash")
        run("git", "push", "-q")
        print("pushed")
