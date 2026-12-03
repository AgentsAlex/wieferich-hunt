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
    ("frontier/out", r"chunk_(\d+)\.txt$", "Polaris", False),
    ("dist/data/results/frontier", r"chunk(\d+)_a\d+\.txt$", "Pleiades", True),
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
    assert C.get("v") == 3
except Exception:
    C = {"v": 3, "files": {}, "chunks": [], "primes": 0, "hits": 0, "top": [], "recent": [], "arrivals": [], "by": {}}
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
            if label == "Forge":              # results delivered range by range before batches existed
                lab_ = "Altair" if 6000 <= k <= 16383 else "Vega"
            else:
                lab_ = label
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
            e_ = C["by"].setdefault(lab_, [0, 0, 0])
            e_[0] += 1
            e_[1] += prp
            e_[2] = max(e_[2], mt)
            if windowed:
                C["arrivals"].append([mt, prp])
            for x, a in nms:
                if x < RECENT_X:
                    C["recent"].append([mt, x, a, lab_])
                if len(C["top"]) < 40 or x < C["top"][-1][0]:
                    C["top"].append([x, a, lab_, mt])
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
            recent.append([u["t"], x, a, u.get("by") or ""])
            top.append([x, a, u.get("by") or "", u["t"]])
except OSError:
    pass


# ---- unified scanner ledgers: unified/<id>/units.jsonl, one JSON line per checked batch (see DATA.md)
def read_unified(sid):
    out, seen = [], set()
    try:
        f = open(os.path.join(P, "unified", sid, "units.jsonl"))
    except OSError:
        return out
    with f:
        for ln in f:
            try:
                u = json.loads(ln)
                u["t"] = int(u["t"])
                u["primes"] = int(u.get("primes") or 0)
                u["hits"] = int(u.get("hits") or 0)
                close = []
                for c in u.get("close") or []:
                    close.append([float(c[0]), int(c[1])])
                close.sort()
                u["close"] = close
                u["finds"] = [fd for fd in (u.get("finds") or []) if isinstance(fd, dict)]
            except (ValueError, KeyError, TypeError, IndexError):
                continue                      # partial or malformed line
            key = (u.get("lo"), u.get("hi"))
            if key != (None, None):
                if key in seen:
                    continue
                seen.add(key)
            out.append(u)
    return out


def range_covered(lo, hi, size, singles, ranges):
    """True when every block [k*size, (k+1)*size) meeting [lo, hi) is in singles or inside one of ranges."""
    try:
        c, end = int(lo) // size, (int(hi) - 1) // size
    except (TypeError, ValueError):
        return False
    while c <= end:
        if c in singles:
            c += 1
            continue
        for a, b in ranges:
            if a <= c <= b:
                c = b + 1
                break
        else:
            return False
    return True


uni = {}
uni_w2 = []
for u in read_unified("wieferich2"):
    if range_covered(u.get("lo"), u.get("hi"), 2 ** 32, chunks, units):
        continue                              # already counted from the older result files
    uni_w2.append(u)
for u in uni_w2:
    if u.get("lo") is not None and u.get("hi") is not None:
        units.append((int(u["lo"]) // 2 ** 32, (int(u["hi"]) - 1) // 2 ** 32))
uni["wieferich2"] = uni_w2
# streams: a unit continues a stream when it starts where an earlier unit ended. For each live stream: its pace
# (last unit's primes over the time between its last two units) and an estimate of the work done since its last unit.
ends, unit_rate, inflight, chunk_rate = {}, 0.0, 0.0, 0.0
next_due, last_unit = [], None
back = {}                                             # id(unit) -> the unit it continues
for u in sorted(ulist, key=lambda u: u["t"]):
    prev = ends.pop(u["first"] - 1, None)
    ends[u["last"]] = (u, prev[0] if prev else None)
    back[id(u)] = prev[0] if prev else None
for last, (u, pu) in ends.items():
    if pu is None:
        gap = 900.0 if now - u["t"] < 1200 else None      # first unit of a stream: assume about 15 minutes
        r_, c_ = (u["prp"] / gap, (u["last"] - u["first"] + 1) / gap) if gap else (0.0, 0.0)
    else:
        gap = float(u["t"] - pu["t"])
        # pace over the stream's last half hour or so (up to 12 units), not over one gap: checks can land in bursts
        w, pr_, ch_ = u, 0, 0
        while back.get(id(w)) is not None and u["t"] - w["t"] < 1800 and ch_ < 12 * (u["last"] - u["first"] + 1):
            pr_ += w["prp"]; ch_ += w["last"] - w["first"] + 1
            w = back[id(w)]
        span = float(u["t"] - w["t"])
        r_, c_ = (pr_ / span, ch_ / span) if span > 0 else (0.0, 0.0)
        gap = max(gap, span * (u["last"] - u["first"] + 1) / ch_) if ch_ else gap
    if gap and gap > 0 and now - u["t"] < 3 * gap:
        r = r_
        unit_rate += r
        chunk_rate += c_
        inflight += r * min(now - u["t"], 1.5 * gap)
        next_due.append(int(u["t"] + gap))
if ulist:
    lu = max(ulist, key=lambda u: u["t"])
    last_unit = {"t": lu["t"], "primes": lu["prp"], "n": lu["last"] - lu["first"] + 1}
top.sort()
top100 = top[:100]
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
            close15[(u["t"], a)] = [u["t"], x, a, u.get("by") or ""]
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
                  "q": u["close"][0][1] if u["close"] else None, "m": u.get("by") or ""}
                 for u in sorted(ulist, key=lambda u: -u["t"])[:10]],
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
    "_top": [{"x": x, "q": a, "t": t, "m": lab} for x, a, lab, t in top[:10]],
    "_recent": [{"t": t, "x": x, "q": a, "m": lab} for t, x, a, lab in close15[:10]],
}

# ================= "searches": one clearly separated record per search (schema in DATA.md)
LIVE = 2700        # a batch in the last 45 minutes: running
PACE_WIN = 1800    # pace from batches in the last 30 minutes


def fmt_rate(r):
    if r >= 1e9:
        return "%.2f billion primes per second" % (r / 1e9)
    if r >= 1e6:
        return "%.2f million primes per second" % (r / 1e6)
    return "{:,.0f} primes per second".format(r)


def due_from(blist):
    """Expected next arrival from the last two batches (t-sorted), if the stream still looks alive."""
    if len(blist) < 2:
        return None
    gap = blist[-1]["t"] - blist[-2]["t"]
    if gap > 0 and now - blist[-1]["t"] < 3 * gap:
        return int(blist[-1]["t"] + gap)
    return None


def num_txt(x, ref=0):
    """A bound in plain text: 2^22, 10^12, 6.5 × 10^11; more digits when it would otherwise equal ref."""
    x = int(x)
    if x == 4194304:
        return "2^22"
    for digits in (1, 2, 3, 5, 8):
        m, e = ("%.*e" % (digits, x)).split("e")
        m = m.rstrip("0").rstrip(".") if "." in m else m
        t = "10^%d" % int(e) if m == "1" else "%s × 10^%d" % (m, int(e))
        if not ref or abs(float("%.*e" % (digits, x)) - ref) > 0 or x == ref:
            return t
    return t


# planned range of each search that runs only on Argus: start, end, number of open cases (first-prime searches), text
UNI_PLAN = {
    "kwss-known": (10 ** 12, 10 ** 13, None, "every prime from 10^12 to %s"),
    "kwss-high": (4194304, 10 ** 10, 193, "every prime from 2^22 to %s"),
    "lucas-q1": (10 ** 8, 25 * 10 ** 9, 91, "every prime from 10^8 to %s"),
    "kwss-small": (65 * 10 ** 10, 10 ** 12, None, "every prime up to %s"),
    "lucas-41": (25 * 10 ** 9, 10 ** 15, None, "every prime from 2.5 × 10^10 to %s"),
    "kwss-open": (10 ** 12, 10 ** 13, None,
                  "complete to 10^12 for all 55 k (21 solved); above that, every prime to %s for the 34 open k"),
}


def uni_parts(us):
    """batches / top / recent / finds contributed by unified ledger lines."""
    b, tp, rc, fd = [], [], [], []
    for u in us:
        c0 = u["close"][0] if u["close"] else [None, None]
        m = str(u.get("by") or "")
        b.append({"t": u["t"], "primes": u["primes"], "x": c0[0], "q": c0[1], "hits": u["hits"], "m": m})
        for x, q in u["close"]:
            tp.append([x, q, u["t"], m])
            if abs(q) <= QMAX:
                rc.append([u["t"], x, q, m])
        for f_ in u["finds"]:
            it = {"t": u["t"], "size": str(f_.get("size", ""))}
            if f_.get("status"):
                it["status"] = str(f_["status"])
            fd.append(it)
    return b, tp, rc, fd


def make(sid, name, family, blurb, tests, rng, covered, state, batches, primes, found, found_text,
         top_=(), recent_=(), finds_=(), pace=0.0, pace_text=None, eta_text="", next_due_=None):
    us = uni.get(sid)
    if us is None:
        us = read_unified(sid)
    ub, utp, urc, ufd = uni_parts(us)
    batches = sorted(list(batches) + ub, key=lambda b: b["t"])
    primes += sum(u["primes"] for u in us)
    finds_ = list(finds_) + sorted(ufd, key=lambda f_: f_["t"])
    found += len(ufd)
    upace = sum(u["primes"] for u in us if now - u["t"] < PACE_WIN) / float(PACE_WIN)
    newest = batches[-1]["t"] if batches else None
    if us:
        if newest is not None and now - newest < LIVE:
            state = "running"
        elif state == "planned":
            state = "paused"
        if state == "running":
            pace = pace + upace
            if next_due_ is None:
                next_due_ = due_from(sorted(ub, key=lambda b: b["t"]))
    if state != "running":
        pace, next_due_ = 0.0, None
    if pace_text is None or (us and state == "running" and upace):
        pace_text = fmt_rate(pace) if pace else {"running": "between batches", "paused": "paused",
                                                  "planned": "not started", "finished": "finished"}[state]
    tp = sorted([(list(t) + [""])[:4] for t in top_] + utp)[:10]
    rc = sorted([(list(r) + [""])[:4] for r in recent_] + urc, reverse=True)[:10]
    for i, f_ in enumerate(finds_):
        f_["n"] = i + 1
    plan = UNI_PLAN.get(sid)
    rs = sorted((int(u["lo"]), int(u["hi"])) for u in us
                if isinstance(u.get("lo"), (int, float)) and isinstance(u.get("hi"), (int, float)))
    if us and plan and rs:
        start, end, npar, lead = plan
        b0 = start                                  # contiguous coverage from the planned start
        for a_, b_ in rs:
            if a_ <= b0:
                b0 = max(b0, b_)
        more = any(a_ > b0 for a_, b_ in rs)
        if b0 > start:
            covered = lead % num_txt(min(b0, end), start)
            if b0 >= end:
                covered += " (the planned range is complete)"
                if state != "running":
                    state, pace_text = "finished", "finished"
            elif more:
                covered += ", plus later stretches"
        else:
            covered = "%d batches checked" % len(us)
        if ufd and npar:
            # count distinct cases, not primes: one case can have two primes (private list, only the count is used)
            try:
                with open(os.path.join(P, "unified", sid, "hits.txt")) as hf_:
                    ncase = len({l.split()[1] for l in hf_ if len(l.split()) > 2})
            except (OSError, IOError):
                ncase = len(ufd)
            found_text = "a first prime found for %d of the %d open cases" % (min(ncase, npar), npar)
        elif ufd:
            found_text = ("%s (%d from Argus)" % (found_text, len(ufd)) if found > len(ufd)
                          else "%d find%s" % (found, "" if found == 1 else "s"))
    elif us:
        if covered == "not started":
            covered = "%d batches checked" % len(us)
        if ufd and sid == "allbases":
            found_text = "%d new primes" % found
        elif ufd:
            found_text = ("%s (%d from Argus)" % (found_text, len(ufd)) if found > len(ufd)
                          else "%d find%s" % (found, "" if found == 1 else "s"))
    return {
        "id": sid, "name": name, "family": family, "state": state, "blurb": blurb, "tests": tests,
        "range": rng, "covered": covered, "primes": int(primes), "pace": round(float(pace), 1),
        "pace_text": pace_text, "eta_text": eta_text, "found": int(found),
        "found_text": found_text,
        "best": {"x": tp[0][0], "q": tp[0][1]} if tp else None,
        "top": [{"x": x, "q": q, "t": t, "m": m} for x, q, t, m in tp],
        "recent": [{"t": t, "x": x, "q": q, "m": m} for t, x, q, m in rc],
        "batches": [dict(b) for b in reversed(batches[-10:])],
        "batch_count": len(batches),
        "last_unit": {"t": batches[-1]["t"], "primes": batches[-1]["primes"]} if batches else None,
        "next_due": next_due_,
        "finds": [dict(f_, n=f_["n"]) for f_ in finds_],
    }


searches = []

# 1. base 2 frontier
w2_batches = [{"t": u["t"], "primes": u["prp"], "x": u["close"][0][0] if u["close"] else None,
               "q": u["close"][0][1] if u["close"] else None, "hits": int(u.get("hits", 0)), "m": u.get("by") or ""}
              for u in ulist]
w2_newest = max([b["t"] for b in w2_batches] + [a[0] for a in C["arrivals"]] + [0])
w2_state = "running" if now - w2_newest < LIVE else "paused"
searches.append(make(
    "wieferich2", "Wieferich primes, base 2", "Wieferich",
    "Searches for a third Wieferich prime among the primes just above 2^64, where earlier searches stopped.",
    "whether 2^(p-1) ≡ 1 (mod p^2); the Fermat quotient of every prime is computed and near misses are kept",
    "primes 2^64 + d, from d = 0 up to d = 2^57",
    "every prime to 2^64 + %s" % sci(frontier_d), w2_state, w2_batches, C["primes"] + unit_primes,
    C["hits"], "none; closest quotient {:,}".format(nm_q) if (nm_q and not C["hits"]) else
    ("%d candidate(s) under verification" % C["hits"] if C["hits"] else "none"),
    top_=[[x, a, t, lab or ""] for x, a, lab, t in top[:10]], recent_=[[t, x, a, lab or ""] for t, x, a, lab in close15[:10]],
    pace=rate, pace_text=fmt_rate(rate) if (rate and w2_state == "running") else None,
    eta_text=status["_searches"][0]["eta"], next_due_=min(next_due) if next_due else None))

# 2. all bases: per-file results (1e9 blocks) + the unit ledger
ab_files = {}                                  # block -> (mtime, primes, hits, finished)
for fn in glob.glob(os.path.join(P, "multibase/run3/mb3_*_L2003.txt")):
    m = re.search(r"mb3_(\d+)_(\d+)_L2003\.txt$", fn)
    if not m:
        continue
    pr_, hi_, ok_ = 0, 0, False
    try:
        with open(fn) as f:
            for ln in f:
                p_ = ln.split()
                if len(p_) >= 4 and p_[0] == "DONE" and p_[3].isdigit():
                    pr_, ok_ = int(p_[3]), True
                elif len(p_) == 2 and p_[0].isdigit() and p_[1].isdigit():
                    hi_ += 1
        ab_files[int(m.group(1)) // 10 ** 9] = (int(os.path.getmtime(fn)), pr_, hi_, ok_)
    except OSError:
        pass
ab_ledger, ab_by = [], {}
try:
    for ln in open(os.path.join(P, "multibase/allbases_units.jsonl")):
        try:
            u = json.loads(ln)
            ab_ledger.append((int(u["first"]), int(u["last"]), int(u["t"]), int(u["primes"]), int(u.get("hits", 0))))
            ab_by[(int(u["first"]), int(u["last"]))] = u.get("by") or ""
        except (ValueError, KeyError, TypeError):
            pass
except OSError:
    pass
ab_batches = [{"t": t, "primes": pr, "x": None, "q": None, "hits": h} for a, b, t, pr, h in ab_ledger]
in_ledger = lambda k: any(a <= k <= b for a, b, t, pr, h in ab_ledger)
ab_primes = sum(pr for a, b, t, pr, h in ab_ledger)
for k, (mt, pr, h, ok) in ab_files.items():
    if ok and not in_ledger(k):
        ab_batches.append({"t": mt, "primes": pr, "x": None, "q": None, "hits": h})
        ab_primes += pr
ab_blocks = {k for k, v in ab_files.items() if v[3]}
uni_ab = [u for u in read_unified("allbases")
          if not range_covered(u.get("lo"), u.get("hi"), 10 ** 9, ab_blocks, [(a, b) for a, b, t, pr, h in ab_ledger])]
uni["allbases"] = uni_ab
for u in uni_ab:
    try:
        ab_blocks.update(range(int(u["lo"]) // 10 ** 9, (int(u["hi"]) - 1) // 10 ** 9 + 1))
    except (KeyError, TypeError, ValueError):
        pass
stretches = []                      # contiguous stretches of finished blocks
for k in sorted(ab_blocks):
    if stretches and k == stretches[-1][1] + 1:
        stretches[-1][1] = k
    else:
        stretches.append([k, k])
ab_cov = "nothing yet"
if stretches:
    s0 = stretches[0]
    ab_cov = "every prime from %.3f to %.3f × 10^12" % (s0[0] / 1000.0, (s0[1] + 1) / 1000.0)
    if s0[0] <= 4800 <= s0[1] + 1:
        ab_cov = "every prime to %.3f × 10^12" % ((s0[1] + 1) / 1000.0)
    if len(stretches) > 1:
        ab_cov += ", plus " + ", ".join("%.3f to %.3f × 10^12" % (a / 1000.0, (b + 1) / 1000.0) for a, b in stretches[1:])
ab_newest = max([b["t"] for b in ab_batches] + [0])
ab_state = "running" if now - ab_newest < LIVE else "paused"
ab_pace = sum(pr for a, b, t, pr, h in ab_ledger if now - t < PACE_WIN) / float(PACE_WIN)
ab_led_sorted = sorted([{"t": t, "primes": pr} for a, b, t, pr, h in ab_ledger], key=lambda b: b["t"])
searches.append(make(
    "allbases", "Generalised Wieferich primes, bases 1053 to 10125", "Wieferich",
    "Tests every prime above 4.8 × 10^12 against 7,522 bases at once, looking for new generalised Wieferich primes.",
    "whether b^(p-1) ≡ 1 (mod p^2) for each of the 7,522 bases b from 1053 to 10125 whose prime factors are all ≤ 2003",
    "primes above 4.8 × 10^12", ab_cov, ab_state, ab_batches, ab_primes, gw,
    "%d new prime%s" % (gw, "" if gw == 1 else "s"),
    finds_=[{"t": mt, "size": size2(pp)} for pp, mt in finds_gw],
    pace=ab_pace, pace_text=(fmt_rate(ab_pace) + ", each tested against 7,522 bases") if (ab_pace and ab_state == "running") else None,
    eta_text="" if ab_state == "running" else "paused while the search is being optimised",
    next_due_=due_from(ab_led_sorted) if ab_state == "running" else None))

# 3. k-Wall-Sun-Sun, 55 open k: finished to 10^12
kw_batches, kw_primes = [], 0
for fn in glob.glob(os.path.join(P, "kwss/out/chunk_*.txt")):
    pr_, hi_, ok_ = 0, 0, False
    try:
        with open(fn) as f:
            for ln in f:
                p_ = ln.split()
                if len(p_) >= 4 and p_[0] == "DONE" and p_[3].isdigit():
                    pr_, ok_ = int(p_[3]), True
                elif len(p_) == 2 and p_[0].isdigit() and p_[1].isdigit():
                    hi_ += 1
        if ok_:
            kw_batches.append({"t": int(os.path.getmtime(fn)), "primes": pr_, "x": None, "q": None, "hits": hi_})
            kw_primes += pr_
    except OSError:
        pass
searches.append(make(
    "kwss-open", "k-Wall-Sun-Sun primes, 55 open k up to 1024", "Lucas",
    "Looks for the first prime of each of the 55 values of k up to 1024 for which no such prime was known.",
    "whether p^2 divides the Lucas number U_(p-(D/p))(k, -1), D = k^2 + 4",
    "primes below 10^12, then above",
    "complete to 10^12 for all 55 k (%d solved, %d certified smallest); %d still open above 10^12, continuation planned"
    % (kw_solved, len(cert), 55 - kw_solved), "finished", kw_batches, kw_primes, kw_solved,
    "%d of 55 solved, %d certified smallest" % (kw_solved, len(cert)),
    finds_=[{"t": mt, "size": "10^%d" % int(math.floor(math.log10(pp))),
             "status": "certified smallest" if c else "smallest so far"} for pp, mt, c in finds_kw],
    eta_text="continuation above 10^12 planned"))

# 4-8. planned searches (no results yet; picked up from unified/<id>/units.jsonl when they appear)
PLANNED = [
    ("kwss-known", "k-Wall-Sun-Sun primes, k = 2, 34, 42", "Lucas",
     "Extends the search for further k-Wall-Sun-Sun primes for k = 2, 34 and 42, which already have known terms.",
     "whether p^2 divides U_(p-(D/p))(k, -1), D = k^2 + 4", "primes above 10^12", "not started"),
    ("kwss-high", "k-Wall-Sun-Sun primes, k = 1025 to 4096", "Lucas",
     "Looks for the first prime of each of the 193 open values of k from 1025 to 4096.",
     "whether p^2 divides U_(p-(D/p))(k, -1), D = k^2 + 4", "primes from 2^22 to about 10^10", "not started"),
    ("lucas-q1", "Lucas sequences U_n(P, 1), 91 open P up to 1024", "Lucas",
     "Looks for the first Wall-Sun-Sun-type prime of each of the 91 open sequences U_n(P, 1) with P up to 1024.",
     "whether p^2 divides U_(p-(D/p))(P, 1), D = P^2 - 4", "primes from 10^8 to about 2.5 × 10^10", "not started"),
    ("kwss-small", "k-Wall-Sun-Sun primes, k = 3, 5, 6, 10", "Lucas",
     "Completes a full scan to 10^12 for k = 3, 5, 6 and 10 (65% was done earlier, with nothing new).",
     "whether p^2 divides U_(p-(D/p))(k, -1), D = k^2 + 4", "all primes up to 10^12",
     "about 65% of the range was scanned earlier, with nothing new; the remainder is planned"),
    ("lucas-41", "Lucas sequence (P, Q) = (4, 1)", "Lucas",
     "Looks for a third prime of this kind for the sequence with P = 4, Q = 1.",
     "whether p^2 divides U_(p-(D/p))(4, 1), D = 12", "primes from 2.5 × 10^10 to 10^15", "not started"),
]
for sid, name, fam, blurb, tests, rng, cov in PLANNED:
    searches.append(make(sid, name, fam, blurb, tests, rng, cov, "planned", [], 0, 0, "none yet"))

status["searches"] = searches
status["totals"] = {"primes": sum(s["primes"] for s in searches), "finds": sum(s["found"] for s in searches),
                    "searches_running": sum(1 for s in searches if s["state"] == "running")}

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
# Argus: one entry when its first checked results arrive, and one entry per day for the finds it brings
uni_now = [x for x in searches if x["id"] != "wieferich2" and read_unified(x["id"])]
if uni_now:
    add("argus-first-results", "milestone", "A speed-up: several searches now run together",
        "A new scanner, Argus, has delivered its first checked results. It runs the related searches side by side "
        "and much faster than before, so searches that were only planned now have results.")
    nf = sum(len(u["finds"]) for x in uni_now for u in read_unified(x["id"])
             if time.strftime("%Y-%m-%d", time.localtime(u["t"])) == today)
    if nf:
        eid = "argus-finds-" + today
        title = "%d new prime%s from the related searches today" % (nf, "" if nf == 1 else "s")
        summ = ("Argus found and the coordinator verified %d new prime%s of Wieferich-like kinds today "
                "(k-Wall-Sun-Sun and related Lucas sequences). Values are withheld for now; the New primes page "
                "lists dates and rough sizes." % (nf, "" if nf == 1 else "s"))
        old = [e for e in entries if e["id"] == eid]
        if not old:
            add(eid, "discovery", title, summ)
        elif old[0]["title"] != title:
            old[0]["title"], old[0]["summary"] = title, summ
            added.append(eid + " (updated)")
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

# the long lists for the "All near misses" page: closest 100, latest 100 close calls, every batch (up to 1000)
# ---- every batch from every search, newest first (the "Batches" page): what it covered and what it contained
def big_txt(x):
    """A bound with up to five significant digits: 10^12, 6.5 × 10^11, 1.5894 × 10^15, 2^22."""
    x = int(x)
    if x == 4194304:
        return "2^22"
    if x < 100000:
        return str(x)
    m, e = ("%.4e" % x).split("e")
    m = m.rstrip("0").rstrip(".")
    return "10^%d" % int(e) if m == "1" else "%s × 10^%d" % (m, int(e))


allb = []
for u in ulist:
    c0 = u["close"][0] if u["close"] else [None, None]
    allb.append({"t": u["t"], "s": "wieferich2", "primes": u["prp"], "hits": 0, "x": c0[0], "q": c0[1], "m": u.get("by") or "",
                 "r": "2^64 + d, d from %s to %s" % (big_txt(u["first"] * 2 ** 32), big_txt((u["last"] + 1) * 2 ** 32))})
for a_, b_, t_, pr_, h_ in ab_ledger:
    allb.append({"t": t_, "s": "allbases", "primes": pr_, "hits": h_, "x": None, "q": None, "m": ab_by.get((a_, b_), ""),
                 "r": "%s to %s" % (big_txt(a_ * 10 ** 9), big_txt((b_ + 1) * 10 ** 9))})
for x_ in searches:
    if x_["id"] == "wieferich2":
        continue
    us_ = uni.get(x_["id"])
    if us_ is None:
        us_ = read_unified(x_["id"])
    for u in us_:
        c0 = u["close"][0] if u["close"] else [None, None]
        r_ = ("%s to %s" % (big_txt(u["lo"]), big_txt(u["hi"]))
              if isinstance(u.get("lo"), (int, float)) and isinstance(u.get("hi"), (int, float)) else "")
        allb.append({"t": u["t"], "s": x_["id"], "primes": u["primes"], "hits": u["hits"], "x": c0[0], "q": c0[1], "r": r_,
                     "m": u.get("by") or ""})
allb.sort(key=lambda b: -b["t"])
# per machine: batches delivered, primes tested (all searches), new primes, its closest base-2 near miss, last delivery.
# "early" = base-2 primes delivered range by range before results came in batches.
mach = {}
for lab_, (n_, pr_, t_) in C.get("by", {}).items():
    mach[lab_] = {"name": lab_, "batches": 0, "primes": 0, "early": pr_, "finds": 0, "x": None, "q": None, "t": t_}
for b_ in allb:
    if not b_["m"]:
        continue
    e_ = mach.setdefault(b_["m"], {"name": b_["m"], "batches": 0, "primes": 0, "early": 0, "finds": 0, "x": None, "q": None, "t": 0})
    e_["batches"] += 1
    e_["primes"] += b_["primes"]
    e_["finds"] += b_["hits"]
    e_["t"] = max(e_["t"], b_["t"])
for x, a, lab, t in top:
    e_ = mach.get(lab)
    if e_ is not None and (e_["x"] is None or x < e_["x"]):
        e_["x"], e_["q"] = x, a
for u in ulist:                               # a machine's best may lie outside the overall top list
    e_ = mach.get(u.get("by") or "")
    if e_ is not None and u["close"] and (e_["x"] is None or u["close"][0][0] < e_["x"]):
        e_["x"], e_["q"] = u["close"][0]
machines = sorted(mach.values(), key=lambda e: -(e["primes"] + e["early"]))
with open(os.path.join(HERE, "batches.json"), "w", encoding="utf-8") as f:
    json.dump({"epoch": int(now), "count": len(allb),
               "names": {x_["id"]: x_["name"] for x_ in searches},
               "machines": machines,
               "batches": allb[:1000]}, f, ensure_ascii=False)
    f.write("\n")

with open(os.path.join(HERE, "nearmiss.json"), "w", encoding="utf-8") as f:
    json.dump({"epoch": int(now),
               "top": [{"x": x, "q": a, "t": t, "m": lab} for x, a, lab, t in top100],
               "recent": [{"t": t, "x": x, "q": a, "m": lab} for t, x, a, lab in close15[:100]],
               "batches": [{"t": u["t"], "primes": u["prp"], "x": u["close"][0][0] if u["close"] else None,
                            "q": u["close"][0][1] if u["close"] else None, "m": u.get("by") or ""}
                           for u in sorted(ulist, key=lambda u: -u["t"])[:1000]],
               "batch_count": len(ulist)}, f, ensure_ascii=False)
    f.write("\n")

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
    if subprocess.run(["git", "status", "--porcelain", "status.json", "discoveries.json", "nearmiss.json", "batches.json"], cwd=HERE,
                      capture_output=True, text=True).stdout.strip():
        run("git", "add", "status.json", "discoveries.json", "nearmiss.json", "batches.json")
        run("git", "commit", "-q", "-m", "update: " + (", ".join(added) if added else "status"))
        run("git", "pull", "-q", "--rebase", "--autostash")
        run("git", "push", "-q")
        print("pushed")
