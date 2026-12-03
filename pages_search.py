"""Search pages: a hub at searches/ and one page per search at searches/<id>/.

build.py calls  pages_search.build(status, api)  at the end of main() and appends  pages_search.css()  to style.css.
`api` holds build.py's helpers: page, esc, sup, md_inline, table, OUT.

Data: status["searches"] (schema in AGENTS_BRIEF.md / DATA.md). Without it the pages are built from the static
descriptions below, filled in from the older status keys where they exist, so every page still exists.
Only counts, times, rough sizes, closeness x and quotients q are ever printed: never values of found primes.
"""
import json
import re
from datetime import datetime, timezone

ORDER = ["wieferich2", "allbases", "kwss-open", "kwss-known", "kwss-high", "lucas-q1", "kwss-small", "lucas-41"]
STATE_RANK = {"running": 0, "paused": 1, "finished": 2, "planned": 3}
FAMILIES = [("Wieferich", "Wieferich-type searches"), ("Lucas", "Lucas-sequence searches")]

# Definition boxes (static mathematics, keyed by search id).
_KW = ('<div class="eq"><span>p</span><sup><span>2</span></sup> <span>divides</span> U<sub><span>p&minus;(D/p)</span></sub>'
       '<span>(k,&thinsp;&minus;1),&ensp;D = k</span><sup><span>2</span></sup><span>+4</span></div>')
_KW_TXT = ('Here U<sub>0</sub> = 0, U<sub>1</sub> = 1, U<sub><i>n</i>+1</sub> = <i>k</i>U<sub><i>n</i></sub> + U<sub><i>n</i>&minus;1</sub> '
           '(for <i>k</i> = 1, the Fibonacci numbers) and (<i>D</i>/<i>p</i>) is the Legendre symbol. '
           'The quotient recorded for a near miss is U<sub><i>p</i>&minus;(<i>D</i>/<i>p</i>)</sub>/<i>p</i> mod <i>p</i>, '
           'the analogue of the Fermat quotient.')
_Q1 = ('<div class="eq"><span>p</span><sup><span>2</span></sup> <span>divides</span> U<sub><span>p&minus;(D/p)</span></sub>'
       '<span>(%s,&thinsp;1),&ensp;D = %s</span></div>')
_Q1_TXT = ('Here U<sub>0</sub> = 0, U<sub>1</sub> = 1, U<sub><i>n</i>+1</sub> = <i>P</i>U<sub><i>n</i></sub> &minus; U<sub><i>n</i>&minus;1</sub> '
           'and (<i>D</i>/<i>p</i>) is the Legendre symbol. The quotient recorded for a near miss is '
           'U<sub><i>p</i>&minus;(<i>D</i>/<i>p</i>)</sub>/<i>p</i> mod <i>p</i>.')
DEFN = {
    "wieferich2": ("Wieferich prime, base 2",
                   '<div class="eq">2<sup><span>&thinsp;</span>p<span>&minus;1</span></sup> <span>&equiv; 1 &nbsp;(mod </span>p<sup><span>2</span></sup><span>)</span></div>',
                   'Tested for every prime <i>p</i> = 2<sup>64</sup> + <i>d</i> in turn. The Fermat quotient '
                   '<i>q<sub>p</sub></i>(2) = (2<sup><i>p</i>&minus;1</sup> &minus; 1)/<i>p</i> mod <i>p</i> is recorded as a signed '
                   'number; it is 0 exactly for a Wieferich prime.'),
    "allbases": ("Generalised Wieferich prime",
                 '<div class="eq">b<sup><span>&thinsp;</span>p<span>&minus;1</span></sup> <span>&equiv; 1 &nbsp;(mod </span>p<sup><span>2</span></sup><span>)</span></div>',
                 'Tested for each prime <i>p</i> against all 7,522 bases <i>b</i> from 1053 to 10125 whose prime factors are all '
                 'at most 2003. Because <i>b</i> = <i>uv</i> gives <i>q<sub>p</sub></i>(<i>b</i>) = <i>q<sub>p</sub></i>(<i>u</i>) + '
                 '<i>q<sub>p</sub></i>(<i>v</i>), one pass over the prime bases covers them all.'),
    "kwss-open": ("k-Wall-Sun-Sun prime", _KW, _KW_TXT + ' Tested for each of the 34 values of <i>k</i> &le; 1024 still without one.'),
    "kwss-known": ("k-Wall-Sun-Sun prime", _KW, _KW_TXT + ' Tested for <i>k</i> = 2, 34 and 42.'),
    "kwss-high": ("k-Wall-Sun-Sun prime", _KW, _KW_TXT + ' Tested for the 193 open values of <i>k</i> from 1025 to 4096.'),
    "kwss-small": ("k-Wall-Sun-Sun prime", _KW, _KW_TXT + ' Tested for <i>k</i> = 3, 5, 6 and 10.'),
    "lucas-q1": ("Lucas&ndash;Wieferich prime, <i>Q</i> = +1", _Q1 % ("P", "P</span><sup><span>2</span></sup><span>&minus;4"),
                 _Q1_TXT + ' Tested for the 91 values of <i>P</i> &le; 1024 with no known prime.'),
    "lucas-41": ("Lucas&ndash;Wieferich prime, (<i>P</i>,&thinsp;<i>Q</i>) = (4,&thinsp;1)", _Q1 % ("4", "12"),
                 _Q1_TXT + ' Two such primes are known for (4,&thinsp;1); this search looks for a third.'),
}

# Static fallback: what the brief says about each search. "expect" is only shown for planned searches.
STATIC = [
    dict(id="wieferich2", name="Wieferich primes, base 2", family="Wieferich", state="running",
         blurb="The main search: every prime above 2^64 in order, looking for the third Wieferich prime.",
         tests="whether 2^(p-1) = 1 (mod p^2)", range="primes 2^64 + d", covered="",
         expect=""),
    dict(id="allbases", name="Generalised Wieferich primes, bases 1053 to 10125", family="Wieferich", state="paused",
         blurb="Wieferich primes to 7,522 other bases at once, beyond the limit of the published tables.",
         tests="whether b^(p-1) = 1 (mod p^2) for 7,522 bases b", range="primes above 4.8 × 10^12",
         covered="every prime to 5.0 × 10^12, plus small later stretches", pace_text="paused while it is being optimised",
         expect=""),
    dict(id="kwss-open", name="k-Wall-Sun-Sun primes, open k up to 1024", family="Lucas", state="finished",
         blurb="First primes for the 55 values of k up to 1024 that had none: complete to 10^12, to be continued for the 34 still open.",
         tests="whether p^2 divides U_(p-(D/p))(k, -1) for each open k", range="primes below 10^12, continuing above 10^12",
         covered="complete to 10^12", found_text="21 cases solved, 19 certified smallest",
         expect="The continuation will take the 34 values of k still open above 10^12. Any prime found settles its k; "
                "the 21 already solved stay listed below."),
    dict(id="kwss-known", name="k-Wall-Sun-Sun primes, k = 2, 34, 42", family="Lucas", state="planned",
         blurb="Further terms for the three values of k whose first primes are already known.",
         tests="whether p^2 divides U_(p-(D/p))(k, -1) for k = 2, 34, 42", range="primes above 10^12",
         covered="", expect="A find would be a further known term for that k."),
    dict(id="kwss-high", name="k-Wall-Sun-Sun primes, k = 1025 to 4096", family="Lucas", state="planned",
         blurb="First primes for the 193 values of k from 1025 to 4096 that have none.",
         tests="whether p^2 divides U_(p-(D/p))(k, -1) for 193 open k", range="primes from 2^22 to about 10^10",
         covered="", expect="Each find settles a k and, because the search runs upward, is the smallest prime for it."),
    dict(id="lucas-q1", name="Lucas sequences U_n(P, 1), open P up to 1024", family="Lucas", state="planned",
         blurb="First primes for the 91 values of P up to 1024 in the Q = +1 family that have none.",
         tests="whether p^2 divides U_(p-(D/p))(P, 1) for 91 open P", range="primes from 10^8 to about 2.5 × 10^10",
         covered="", expect="Each find settles one of the 91 open P, as the smallest prime for it."),
    dict(id="kwss-small", name="k-Wall-Sun-Sun primes, k = 3, 5, 6, 10", family="Lucas", state="planned",
         blurb="All primes up to 10^12 for four small values of k: about 65% was done earlier, with nothing new.",
         tests="whether p^2 divides U_(p-(D/p))(k, -1) for k = 3, 5, 6, 10", range="primes below 10^12",
         covered="about 65% done earlier, nothing new", expect="The remaining third or so of the primes below 10^12; a find would be a new term for one of these k."),
    dict(id="lucas-41", name="Lucas sequence (P, Q) = (4, 1): a third term", family="Lucas", state="planned",
         blurb="A third prime for the sequence U_n(4, 1), which has two known.",
         tests="whether p^2 divides U_(p-(12/p))(4, 1)", range="primes from 2.5 × 10^10 to 10^15",
         covered="", expect="A find would be the third known prime for (4, 1)."),
]
_STATIC = {s["id"]: s for s in STATIC}


# ---------------------------------------------------------------- data
def _num(v, default=0):
    try:
        f = float(v)
        return f if f == f else default
    except (TypeError, ValueError):
        return default


def _legacy(status):
    """Static descriptions, filled in from the older status keys (base-2 frontier and finds)."""
    out = [dict(s) for s in STATIC]
    by = {s["id"]: s for s in out}
    w = by["wieferich2"]
    old = {x.get("name", ""): x for x in status.get("_searches") or [] if isinstance(x, dict)}

    def fill(s, name_start):
        for n, x in old.items():
            if n.startswith(name_start):
                s["covered"] = x.get("done") or s.get("covered", "")
                if x.get("eta"):
                    s["eta_text"] = x["eta"]
                if s["state"] == "running":
                    s["pace_text"] = x.get("pace", "")
    fill(w, "Wieferich primes, base 2")
    fill(by["allbases"], "Generalised")
    fill(by["kwss-open"], "k-Wall")
    w["primes"] = int(_num(status.get("_primes")))
    w["pace"] = _num(status.get("_rate"))
    if status.get("_best_nm"):
        w["best"] = {"x": status["_best_nm"], "q": status.get("_best_q")}
    w["top"] = status.get("_top") or []
    w["recent"] = status.get("_recent") or []
    w["batches"] = status.get("_batches") or []
    w["batch_count"] = status.get("_batch_count") or len(w["batches"])
    w["last_unit"] = status.get("_last_unit")
    nx = status.get("_next")
    w["next_due"] = nx[0] if isinstance(nx, list) and nx else None
    w["found"], w["found_text"] = 0, "none yet; known: 1093 and 3511"
    fd = status.get("_finds") or {}
    gw, kw = fd.get("gw") or [], fd.get("kw") or []
    by["allbases"]["finds"] = gw
    by["allbases"]["found"] = len(gw)
    by["allbases"].setdefault("found_text", "%d new primes" % len(gw))
    by["kwss-open"]["finds"] = [dict(r, status=r.get("status") or ("certified smallest" if r.get("smallest") else
                                                                     "smallest so far; re-scan under way")) for r in kw]
    by["kwss-open"]["found"] = len(kw)
    return out


def searches(status):
    """The list of searches to show, in the brief's order, each with the static extras merged in."""
    raw = status.get("searches") if isinstance(status, dict) else None
    if not isinstance(raw, list) or not raw:
        lst = _legacy(status if isinstance(status, dict) else {})
    else:
        lst = [dict(x) for x in raw if isinstance(x, dict) and x.get("id")]
        ids = {x["id"] for x in lst}
        lst += [dict(s) for s in STATIC if s["id"] not in ids and False]   # never invent searches the data dropped
    for x in lst:
        st = _STATIC.get(x["id"], {})
        for k, v in st.items():
            if not x.get(k):
                x[k] = v
        x.setdefault("family", "Wieferich")
        x["state"] = x.get("state") if x.get("state") in STATE_RANK else "planned"
    lst.sort(key=lambda x: ORDER.index(x["id"]) if x["id"] in ORDER else len(ORDER))
    return lst


# ---------------------------------------------------------------- formatting
def _utc(t, fmt="%-d %b %H:%M"):
    try:
        return datetime.fromtimestamp(float(t), timezone.utc).strftime(fmt)
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _q(v):
    if v is None:
        return ""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return ""
    return ("−" if v < 0 else "") + "{:,}".format(abs(v))


def _x(v):
    v = _num(v, None)
    if not v:
        return "–"
    m, e = ("%.2e" % v).split("e")
    return '<span style="white-space:nowrap">%s × 10<sup>%s</sup></span>' % (m, str(int(e)).replace("-", "\u2212"))


EXPECT = [(3600, "hour"), (43200, "12 hours"), (86400, "day"), (604800, "week")]


def _big(n):
    n = _num(n)
    if n >= 1e15:
        return "%.2f quadrillion" % (n / 1e15)
    if n >= 1e12:
        return "%.2f trillion" % (n / 1e12)
    if n >= 1e9:
        return "%.1f billion" % (n / 1e9)
    if n >= 1e6:
        return "%.1f million" % (n / 1e6)
    return "{:,}".format(int(n))


def _size(sup, s):
    s = str(s or "")
    m = re.fullmatch(r"10\^(\d+)", s.strip())
    if m:
        return "%s to %s" % (sup(s), sup("10^%d" % (int(m.group(1)) + 1)))
    return sup(s) if s.startswith("about") else ("about " + sup(s) if s else "")


def _state(st):
    return '<span class="sx-st sx-%s">%s</span>' % (st, st)


def _tbl(head, tid, rows, cls="nm", attrs=""):
    th = "".join('<th%s>%s</th>' % (' class="num"' if h.startswith("=") else "", h.lstrip("=")) for h in head)
    return ('<div class="tw"><table class="%s"><thead><tr>%s</tr></thead><tbody id="%s"%s>%s</tbody></table></div>'
            % (cls, th, tid, attrs, rows))


def _by(m):
    """Contributor name for a table cell (a dash when the batch predates names)."""
    return _e(str(m)) if m else "&mdash;"


def _top_rows(lst):
    return "".join('<tr><td>%d</td><td>%s</td><td class="num">%s</td><td>%s</td><td>%s</td></tr>' % (i + 1, _x(r.get("x")), _q(r.get("q")),
                   _utc(r.get("t")), _by(r.get("m"))) for i, r in enumerate(lst or []) if isinstance(r, dict))


def _recent_rows(lst):
    return "".join('<tr><td>%s</td><td>%s</td><td class="num">%s</td><td>%s</td></tr>' % (_utc(r.get("t")), _x(r.get("x")), _q(r.get("q")),
                   _by(r.get("m"))) for r in lst or [] if isinstance(r, dict))


def _batch_rows(lst, hits, nm=True):
    return "".join('<tr><td>%s</td><td>%s</td>%s%s<td>%s</td></tr>'
                   % (_utc(r.get("t")), _big(r.get("primes")),
                      ('<td>%s</td><td class="num">%s</td>' % (_x(r.get("x")), _q(r.get("q")))) if nm else "",
                      ('<td class="num">%d</td>' % int(_num(r.get("hits")))) if hits else "", _by(r.get("m")))
                   for r in lst or [] if isinstance(r, dict))


def _find_rows(lst, sup, esc):
    return "".join('<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (int(_num(r.get("n"), i + 1)), _utc(r.get("t"), "%Y-%m-%d %H:%M UTC"), _size(sup, r.get("size")),
                      esc(r.get("status") or ""))
                   for i, r in reversed(list(enumerate(x for x in lst or [] if isinstance(x, dict)))))


# ---------------------------------------------------------------- pages
def _rich(sup):
    """api sup plus ^(expr) -> superscript and U_(expr) / U_n -> subscript."""
    def f(t):
        h = sup(t)
        h = re.sub(r"\^\(([^()]*)\)", r"<sup>\1</sup>", h)
        h = re.sub(r"_\(((?:[^()]|\([^()]*\))*)\)", r"<sub>\1</sub>", h)
        return re.sub(r"(?<=[A-Za-z])_([a-z0-9])\b", r"<sub>\1</sub>", h)
    return f


def build(status, api):
    api = dict(api, sup=_rich(api["sup"]))
    page, esc, sup = api["page"], api["esc"], api["sup"]
    lst = searches(status or {})
    # hub ------------------------------------------------------------
    tot = (status or {}).get("totals") if isinstance((status or {}).get("totals"), dict) else {}
    tot_p = sum(int(_num(x.get("primes"))) for x in lst)
    tot_f = sum(int(_num(x.get("found"))) for x in lst)
    n_run = sum(1 for x in lst if x["state"] == "running")
    head = ["search", "state", "range", "covered", "pace", "=primes tested", "=found"]
    labels = [h.lstrip("=") for h in head]
    groups, cards = [], []
    for fam, ftitle in FAMILIES:
        fl = sorted([x for x in lst if x.get("family") == fam], key=lambda x: STATE_RANK[x["state"]])
        if not fl:
            continue
        rows = []
        for x in fl:
            cells = ['<a href="%s/"><b>%s</b></a>' % (esc(x["id"]), sup(x["name"])), _state(x["state"]),
                     sup(x.get("range", "")), sup(x.get("covered") or "–"), sup(x.get("pace_text") or "–"),
                     "{:,}".format(int(_num(x.get("primes")))) if _num(x.get("primes")) else "–",
                     str(int(_num(x.get("found"))))]
            keys = ["name", "state", "range", "covered", "pace", "primes", "found"]
            rows.append('<tr data-sid="%s">%s</tr>' % (esc(x["id"]), "".join(
                '<td class="sx-c-%s%s" data-label="%s">%s</td>' % (k, " num" if k in ("primes", "found") else "", lab, c)
                for k, lab, c in zip(keys, labels, cells))))
        groups.append('<h3 class="sx-fam">%s</h3>%s' % (ftitle, _tbl(head, "sx-sum-" + fam.lower(), "".join(rows), "nm sx-sum")))
    for x in lst:
        cards.append('<div class="sx-card"><p class="sx-card-h"><a href="%s/">%s</a> %s</p><p>%s</p>'
                     '<p class="sx-tests"><i>Tested per prime:</i> %s</p>%s<p class="sx-more"><a href="%s/">Data for this search &rarr;</a></p></div>'
                     % (esc(x["id"]), sup(x["name"]), _state(x["state"]), sup(x.get("blurb", "")), sup(x.get("tests", "")),
                        "" if x["id"] == "wieferich2" else '<p class="sx-tests"><i>Scanner:</i> Argus%s</p>' % (" (planned)" if x["state"] == "planned" else ""),
                        esc(x["id"])))
    if tot:
        tot_p, tot_f, n_run = int(_num(tot.get("primes"), tot_p)), int(_num(tot.get("finds"), tot_f)), int(_num(tot.get("searches_running"), n_run))
    hub = """<h1>Searches</h1>
<p class="lead prose">The project runs {n} separate searches. The base-2 frontier is the main one; the others look for primes
of related kinds. All of them can run through one shared scanner, Argus. Each search keeps its own data, below and on its own page.</p>
<div class="sx-totals" id="sx-totals"><div><b id="sx-t-primes">{tp}</b><span>primes tested across all searches</span></div>
<div><b id="sx-t-found">{tf}</b><span>new primes found</span></div>
<div><b id="sx-t-run">{nr}</b><span>of {n} searches running now</span></div></div>
<p class="meta">As of <span id="sx-upd">{upd}</span>. Numbers on this page refresh by themselves about once a minute.</p>
<h2 id="summary">Summary</h2>
{groups}
<h2 id="each">The searches</h2>
<div class="sx-cards">{cards}</div>
""".format(n=len(lst), tp="{:,}".format(tot_p), tf=tot_f, nr=n_run, upd=esc(status.get("updated", "") if status else ""),
           groups="".join(groups), cards="".join(cards))
    page("searches/index.html", "Searches", hub, "srch", script=_js(""),
         desc="The searches of the Wieferich Hunt, each with its range, coverage, pace and finds.")

    # one page per search -------------------------------------------
    for i, x in enumerate(lst):
        page("searches/%s/index.html" % x["id"], re.sub(r"\^", "", x["name"]), _detail(x, lst, i, api), "srch",
             script=_js(x["id"]), desc=re.sub(r"\^", "", x.get("blurb", ""))[:200])


def _detail(x, lst, i, api):
    esc, sup = api["esc"], api["sup"]
    st = x["state"]
    dname, deq, dtxt = DEFN.get(x["id"], ("What is tested", "", esc(x.get("tests", ""))))
    primes = int(_num(x.get("primes")))
    lu = x.get("last_unit") if isinstance(x.get("last_unit"), dict) else None
    facts = [("range", "Where it searches", sup(x.get("range", ""))),
             ("covered", "Complete", sup(x.get("covered") or "–")),
             ("eta", "To finish", sup(x.get("eta_text") or "–")),
             ] + ([("exp%d" % sec, "Expected in the next %s, at this pace" % lab,
                    (_big(_num(x.get("pace")) * sec) + " primes") if _num(x.get("pace")) > 0 else "–")
                   for sec, lab in EXPECT] if x["id"] == "wieferich2" else []) + [
             ("found", "Found", sup(x.get("found_text") or str(int(_num(x.get("found")))))),
             ("batches", "Batches", "{:,}".format(int(_num(x.get("batch_count")))) if x.get("batch_count") else "–")]
    if st == "planned":
        facts = [f for f in facts if f[0] not in ("eta", "batches", "range")]
    if x["id"] != "wieferich2" and st != "planned":
        facts.append(("scanner", "Scanner", "Argus" + (" (planned)" if st == "planned" else "")))
    ftab = '<div class="tw"><table class="stats sx-facts"><tbody>%s</tbody></table></div>' % "".join(
        '<tr><td><span>%s</span></td><td><b id="sx-f-%s">%s</b></td></tr>' % (lab, k, v) for k, lab, v in facts)
    nxt = ""
    if st in ("running", "paused") or lu:
        nxt = '<p class="meta" id="sx-next">%s</p>' % (
            ("Last unit of results: %s primes, checked %s UTC." % (_big(lu.get("primes")), _utc(lu.get("t")))) if lu else "")
    plan = ""
    if st == "planned":
        plan = ('<div class="sx-plan"><p class="sx-plan-h">Planned: not started</p><p><b>What will be searched.</b> %s.</p>'
                '<p><b>What is expected.</b> %s</p><p class="meta">Planned for Argus, the shared scanner. '
                'Its near misses, batches and finds will appear on this page once it starts.</p></div>'
                % (sup(x.get("range", "")).rstrip("."), sup(x.get("expect") or x.get("blurb", ""))))
    body = ['<p class="meta crumb"><a href="../">Searches</a> / %s-type / %d of %d</p>' % (
        "Wieferich" if x.get("family") == "Wieferich" else "Lucas-sequence", i + 1, len(lst)),
        '<h1>%s</h1>' % sup(x["name"]),
        '<p class="lead prose">%s</p>' % sup(x.get("blurb", "")), _hero(x, lu),
        '<div class="sx-head"><div class="defn"><b>%s.</b> A prime <i>p</i> is a hit if %s%s</div>'
        '<div>%s%s%s</div></div>' % (dname, deq, dtxt, ftab, nxt, plan)]

    hits = x["id"] == "allbases" or any(isinstance(b, dict) and _num(b.get("hits")) > 0 for b in x.get("batches") or [])
    nm = bool(x.get("best") or x.get("top") or x.get("recent") or
              any(isinstance(b, dict) and b.get("x") for b in x.get("batches") or []))
    if st != "planned":
        if st == "finished" and x.get("expect"):
            body.append('<div class="sx-plan sx-cont"><p class="sx-plan-h">Continuation planned</p><p>%s</p></div>' % sup(x["expect"]))
        best = x.get("best") if isinstance(x.get("best"), dict) else None
        body.append('<h2 id="closest">Closest approach</h2>')
        if best and best.get("x"):
            body.append('<p class="sx-best" id="sx-best">Closeness <b id="sx-best-x">%s</b> &ensp;&middot;&ensp; quotient '
                        '<b id="sx-best-q">%s</b></p><p class="prose">Closeness is |<i>q</i>|/<i>p</i>: the quotient\'s size '
                        'relative to the prime. A hit has quotient exactly 0.</p>' % (_x(best["x"]), _q(best.get("q"))))
        else:
            body.append('<p class="prose" id="sx-best">This search records no near misses yet. Only its finds are logged.</p>')
        body.append('<div id="sx-nm-wrap"%s><h2 id="near">%s</h2><div class="nmgrid%s">' % (
            "" if (x.get("top") or x.get("recent") or x.get("batches")) else " hidden",
            "Near misses" if nm else "Batches", "" if nm else " sx-solo"))
        for sid, h3, cap, head, rows, attrs in (
                ("sx-top", "Ten closest so far", "Ranked by closeness.", ["#", "closeness", "=quotient", "found", "contributor"],
                 _top_rows(x.get("top")), ""),
                ("sx-recent", "Latest close calls", "Quotient within 15,000,000.", ["when", "closeness", "=quotient", "contributor"],
                 _recent_rows(x.get("recent")), ""),
                ("sx-batch", "Closest in each batch" if nm else "Latest batches",
                 ("Nearest miss in each of the latest batches%s." if nm else "The latest checked batches%s.") % (
                    ", and new primes found in it" if hits else ""),
                 ["checked", "primes"] + (["closeness", "=quotient"] if nm else []) + (["=finds"] if hits else []) + ["contributor"],
                 _batch_rows(x.get("batches"), hits, nm), (' data-hits="1"' if hits else "") + ('' if nm else ' data-nonm="1"'))):
            body.append('<div class="cell%s" id="%s-s"%s><h3>%s</h3><p class="cap">%s Times UTC.</p>%s</div>' % (
                " wide" if sid == "sx-batch" else "", sid, "" if rows else " hidden", h3, cap,
                _tbl(head, sid, rows, "nm rank" if sid == "sx-top" else "nm", attrs)))
        body.append('</div></div>')
    frows = _find_rows(x.get("finds"), sup, esc)
    body.append('<div id="sx-finds-s"%s><h2 id="finds">Finds</h2><p class="prose">One row per new prime, newest first. '
                'The primes themselves, and the base or sequence each belongs to, are withheld until they have been reported.</p>%s</div>'
                % ("" if frows else " hidden", _tbl(["#", "found", "rough size", "status"], "sx-finds", frows, "nm wrap")))
    if not frows and st != "planned":
        body.append('<p class="meta">No new primes found by this search yet.</p>')
    prev = lst[i - 1] if i > 0 else None
    nx = lst[i + 1] if i + 1 < len(lst) else None
    body.append('<nav class="pager" aria-label="Other searches"><span>%s</span><span>%s</span></nav>' % (
        '<a href="../%s/">&larr; %s</a>' % (esc(prev["id"]), sup(prev["name"])) if prev else '<a href="../">&larr; All searches</a>',
        '<a href="../%s/">%s &rarr;</a>' % (esc(nx["id"]), sup(nx["name"])) if nx else '<a href="../">All searches &rarr;</a>'))
    return "".join(body)


def _hero(x, lu):
    """The centrepiece: the one number that matters for this search, with a row of supporting facts."""
    sup = _rich(lambda t: re.sub(r"\^(-?\d+)", r"<sup>\1</sup>", _e(t)))
    st, primes, found = x["state"], int(_num(x.get("primes"))), int(_num(x.get("found")))
    if primes:
        big, lab = "{:,}".format(primes), "primes tested"
    elif found:
        big, lab = str(found), "found"
    elif st == "planned":
        big, lab = "Not started", "planned search"
    else:
        big, lab = "\u2013", "primes tested"
    sm = [("State", _state(st), "state")]
    if st == "planned":
        sm += [("Scanner", "Argus<small>planned</small>", "scanner"), ("Tested per prime", sup(x.get("tests", "")), "tests")]
    else:
        sm += [("Pace", sup(x.get("pace_text") or "\u2013"), "pace"),
               ("Found", "%d<small>%s</small>" % (found, sup(x.get("found_text") or "")), "found"),
               ("Last batch", ("%s<small>%s primes</small>" % (_utc(lu.get("t")) + " UTC", _big(lu.get("primes")))) if lu else "\u2013", "last")]
    return ('<section class="sx-hero" aria-label="At a glance"><div class="sx-big"><div class="sx-k">%s</div><div class="sx-n" id="sx-h-big">%s</div></div>'
            '<dl class="sx-row">%s</dl></section>' % (lab, big, "".join(
                '<div><dt>%s</dt><dd id="sx-h-%s">%s</dd></div>' % (a, k, b) for a, b, k in sm)))


def _e(t):
    import html
    return html.escape(str(t if t is not None else ""), quote=True)


# ---------------------------------------------------------------- live script
_JS = r"""(function(){
var SID=__SID__,S=null,X=null,LIVE='https://api.github.com/repos/AgentsAlex/wieferich-hunt/contents/live.json?ref=live';
function $(i){return document.getElementById(i);}
function esc(t){return String(t==null?'':t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function sup(t){return esc(t).replace(/\^(-?\d+)/g,'<sup>$1</sup>').replace(/\^\(([^()]*)\)/g,'<sup>$1</sup>').replace(/_\(((?:[^()]|\([^()]*\))*)\)/g,'<sub>$1</sub>').replace(/([A-Za-z])_([a-z0-9])\b/g,'$1<sub>$2</sub>');}
function N(v){v=Number(v);return isFinite(v)?v:0;}
function fmt(n){return Math.floor(N(n)).toString().replace(/\B(?=(\d{3})+(?!\d))/g,',');}
function q(n){return (n===null||n===undefined||!isFinite(n))?'':(n<0?'−':'')+fmt(Math.abs(n));}
function cx(x){if(!(typeof x==='number'&&x>0))return '–';var e=x.toExponential(2).split('e');return '<span style="white-space:nowrap">'+e[0]+' \u00d7 10<sup>'+String(parseInt(e[1],10)).replace('-','\u2212')+'</sup></span>';}
function big(n){n=N(n);return n>=1e15?(n/1e15).toFixed(2)+' quadrillion':n>=1e12?(n/1e12).toFixed(2)+' trillion':n>=1e9?(n/1e9).toFixed(1)+' billion':n>=1e6?(n/1e6).toFixed(1)+' million':fmt(n);}
function ago(t){t=Number(t);if(!t||!isFinite(t))return '';var d=Math.max(0,Date.now()/1000-t);if(d<90)return 'just now';if(d<5400)return Math.round(d/60)+' min ago';
 if(d<129600)return Math.round(d/3600)+' h ago';return Math.round(d/86400)+' days ago';}
function day(t){try{return new Date(t*1000).toISOString().slice(0,16).replace('T',' ')+' UTC';}catch(e){return '';}}
function size(s){s=String(s||'');var m=/^10\^(\d+)$/.exec(s);return m?sup(s)+' to '+sup('10^'+(+m[1]+1)):/^about/.test(s)?sup(s):s?'about '+sup(s):'';}
function st(s){if(!s)return '';s=esc(s);return '<span class="sx-st sx-'+s+'">'+s+'</span>';}
function set(id,h){var e=$(id);if(e&&h!==undefined&&h!==null&&h!=='')e.innerHTML=h;}
function by(m){return m?esc(m):'\u2014';}
function fill(id,rows){var e=$(id);if(!e)return;e.innerHTML=rows;var w=$(id+'-s');if(w)w.hidden=!rows;return !!rows;}
function A(a){return Array.isArray(a)?a.filter(function(r){return r&&typeof r==='object';}):[];}
function nextLine(){var n=$('sx-next');if(!n||!X)return;var o='',now=Date.now()/1000,u=X.last_unit;
 if(u&&u.t)o+='Last unit of results: '+big(u.primes)+' primes, checked '+ago(u.t)+'. ';
 if(X.next_due){var d=X.next_due-now;o+='Next batch expected '+(d>90?'in about '+Math.round(d/60)+' min':d>-600?'any moment now':'(overdue; the search may be paused)')+'.';}
 if(o)n.textContent=o;}
function detail(x){X=x;
 set('sx-f-state',st(x.state));set('sx-f-range',sup(x.range));set('sx-f-covered',sup(x.covered));
 if(N(x.primes))set('sx-f-primes',fmt(x.primes));set('sx-f-pace',sup(x.pace_text));set('sx-f-eta',sup(x.eta_text));
 [3600,43200,86400,604800].forEach(function(t){if(document.getElementById('sx-f-exp'+t))set('sx-f-exp'+t,N(x.pace)>0?big(N(x.pace)*t)+' primes':'\u2013');});
 set('sx-f-found',sup(x.found_text||(x.found!==undefined?String(N(x.found)):'')));if(N(x.batch_count))set('sx-f-batches',fmt(x.batch_count));
 if(N(x.primes))set('sx-h-big',fmt(x.primes));set('sx-h-state',st(x.state));set('sx-h-pace',sup(x.pace_text));
 if(x.found!==undefined&&x.found_text!==undefined)set('sx-h-found',N(x.found)+'<small>'+sup(x.found_text)+'</small>');
 var u=x.last_unit;if(u&&u.t)set('sx-h-last',ago(u.t)+'<small>'+big(u.primes)+' primes</small>');
 if(x.best&&x.best.x){set('sx-best-x',cx(x.best.x));set('sx-best-q',q(x.best.q));}
 var a=fill('sx-top',A(x.top).map(function(r,i){return '<tr><td>'+(i+1)+'</td><td>'+cx(r.x)+'</td><td class="num">'+q(r.q)+'</td><td>'+ago(r.t)+'</td><td>'+by(r.m)+'</td></tr>';}).join(''));
 var b=fill('sx-recent',A(x.recent).map(function(r){return '<tr><td>'+ago(r.t)+'</td><td>'+cx(r.x)+'</td><td class="num">'+q(r.q)+'</td><td>'+by(r.m)+'</td></tr>';}).join(''));
 var bt=$('sx-batch'),h=bt&&bt.getAttribute('data-hits'),nn=bt&&bt.getAttribute('data-nonm');
 var c=fill('sx-batch',A(x.batches).map(function(r){return '<tr><td>'+ago(r.t)+'</td><td>'+big(r.primes)+'</td>'+(nn?'':'<td>'+cx(r.x)+'</td><td class="num">'+q(r.q)+'</td>')+(h?'<td class="num">'+N(r.hits)+'</td>':'')+'<td>'+by(r.m)+'</td></tr>';}).join(''));
 var w=$('sx-nm-wrap');if(w&&(a||b||c))w.hidden=false;
 var f=A(x.finds).slice().reverse();
 fill('sx-finds',f.map(function(r){return '<tr><td>'+N(r.n)+'</td><td>'+day(r.t)+'</td><td>'+size(r.size)+'</td><td>'+esc(r.status||'')+'</td></tr>';}).join(''));
 nextLine();}
function hub(a){var tp=0,tf=0,nr=0;
 a.forEach(function(x){tp+=N(x.primes);tf+=N(x.found);if(x.state==='running')nr++;
  var r=document.querySelector('tr[data-sid="'+String(x.id).replace(/[^a-z0-9-]/gi,'')+'"]');if(!r)return;
  function c(k,h){var e=r.querySelector('.sx-c-'+k);if(e&&h!==undefined&&h!==null&&h!=='')e.innerHTML=h;}
  c('state',st(x.state));c('covered',sup(x.covered));c('pace',sup(x.pace_text));if(N(x.primes))c('primes',fmt(x.primes));if(x.found!==undefined)c('found',String(N(x.found)));});
 if(tp)set('sx-t-primes',fmt(tp));if(tp)set('sx-t-found',String(tf));if(tp)set('sx-t-run',String(nr));}
function apply(s){if(!s||typeof s!=='object')return;if(S&&s._epoch&&S._epoch&&s._epoch<S._epoch)return;
 var a=A(s.searches);if(!a.length)return;S=s;if(s.updated)set('sx-upd',esc(s.updated));
 if(!SID&&s.totals){var t=s.totals;if(N(t.primes))set('sx-t-primes',fmt(t.primes));}
 if(!SID){hub(a);return;}for(var i=0;i<a.length;i++)if(a[i].id===SID){detail(a[i]);break;}}
function load(){fetch('https://raw.githubusercontent.com/AgentsAlex/wieferich-hunt/live/live.json?t='+Date.now(),{cache:'no-store'})
 .then(function(r){if(!r.ok)throw 0;return r.json();})
 .catch(function(){return fetch(LIVE,{headers:{Accept:'application/vnd.github.raw+json'},cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();});})
 .catch(function(){return fetch(__ROOT__+'status.json?t='+Date.now()).then(function(r){return r.json();});})
 .then(function(s){try{apply(s);}catch(e){}}).catch(function(){});}
load();setInterval(load,30000);setInterval(function(){try{if(X)detail(X);}catch(e){}},30000);
})();"""


def _js(sid):
    return _JS.replace("__SID__", json.dumps(sid)).replace("__ROOT__", json.dumps("../../" if sid else "../"))


# ---------------------------------------------------------------- css (appended to style.css by build.py)
_CSS = r"""
/* search pages (pages_search.py) */
.sx-st{font-variant:small-caps;letter-spacing:.08em;font-size:.92em;white-space:nowrap;color:var(--muted)}
.sx-st::before{content:"";display:inline-block;width:.45rem;height:.45rem;border-radius:50%;border:1px solid currentColor;margin-right:.4rem;vertical-align:.08em}
.sx-running{color:var(--ok)}.sx-running::before{background:currentColor;animation:beat 2.4s infinite}
.sx-paused{color:var(--accent)}.sx-paused::before{border-radius:0;width:.4rem;border-width:0 .14rem}
.sx-finished{color:var(--blue)}.sx-finished::before{background:currentColor}
.sx-totals{display:grid;grid-template-columns:auto minmax(0,1fr) minmax(0,1fr);border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);margin:var(--s5) 0 var(--s2)}
.sx-totals>div{padding:var(--s3) var(--s4);border-left:1px solid var(--line)}
.sx-totals>div:first-child{border-left:0;padding-left:0;padding-right:var(--s6)}
@media (min-width:44rem){.sx-totals b{white-space:nowrap}}
.sx-totals b{display:block;font:600 clamp(1.3rem,3.2vw,2.1rem)/1.15 var(--serif);font-variant-numeric:tabular-nums lining-nums;overflow-wrap:anywhere}
.sx-totals span{display:block;color:var(--muted);font-size:.86rem;line-height:1.35}
@media (max-width:43.99rem){.sx-totals{grid-template-columns:1fr}.sx-totals>div{border-left:0;border-top:1px solid var(--line);padding:var(--s2) 0}.sx-totals>div:first-child{border-top:0}}
h3.sx-fam{font-variant:small-caps;letter-spacing:.07em;color:var(--muted);margin:var(--s5) 0 0}
table.sx-sum{font-size:.93rem}
table.sx-sum td{white-space:normal;vertical-align:top}
table.sx-sum td.sx-c-name{min-width:11rem}table.sx-sum td.sx-c-name a{color:var(--fg);text-decoration:none}
table.sx-sum td.sx-c-name a:hover{color:var(--accent);text-decoration:underline}
table.sx-sum td.sx-c-range,table.sx-sum td.sx-c-covered{min-width:7.5rem}
table.sx-sum td.sx-c-pace{min-width:6rem}
table.sx-sum td.sx-c-primes{white-space:nowrap}
@media (max-width:52rem){table.sx-sum thead{position:absolute;left:-9999px}table.sx-sum tr{display:block;padding:.6rem 0;border-bottom:1px solid var(--line)}
table.sx-sum tbody tr:last-child{border-bottom:0}table.sx-sum td{display:block;border:0;padding:.08rem 0!important;min-width:0!important;text-align:left!important}
table.sx-sum td:not(.sx-c-name)::before{content:attr(data-label);font-style:italic;color:var(--muted);margin-right:.45rem}
table.sx-sum td.sx-c-name{font-size:1rem;margin-bottom:.15rem}}
.sx-cards{display:grid;grid-template-columns:minmax(0,1fr);gap:0 var(--s6);border-top:1px solid var(--rule)}
@media (min-width:56rem){.sx-cards{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
@media (min-width:69rem){.sx-cards{column-gap:4rem}}
.sx-card{padding:var(--s4) 0;border-bottom:1px solid var(--line)}
.sx-card p{margin:0 0 var(--s2);font-size:.96rem}
.sx-card .sx-card-h{font-weight:600;font-size:1.05rem;margin-bottom:var(--s1)}
.sx-card .sx-card-h .sx-st{display:block;margin-top:.1rem}
.sx-card .sx-card-h a{color:var(--fg);text-decoration:none}.sx-card .sx-card-h a:hover{color:var(--accent);text-decoration:underline}
.sx-card .sx-card-h .sx-st{font-weight:400}
.sx-tests{color:var(--muted)}.sx-tests i{color:var(--fg)}
.sx-card .sx-more{margin:0;font-variant:small-caps;letter-spacing:.05em}
.sx-hero{margin:var(--s5) 0 0;border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);padding:var(--s4) 0;display:grid;gap:var(--s3) var(--s6);grid-template-columns:minmax(0,1fr);align-items:center}
.sx-k{font-variant:small-caps;letter-spacing:.09em;color:var(--accent);font-size:.95rem}
.sx-n{font:600 clamp(1.6rem,6vw,3rem)/1.1 var(--serif);font-variant-numeric:tabular-nums lining-nums;overflow-wrap:anywhere}
.sx-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--s3) var(--s4);margin:0}
.sx-row>div{min-width:0;border-left:1px solid var(--line);padding-left:var(--s3)}
.sx-row dt{font-variant:small-caps;letter-spacing:.07em;color:var(--muted);font-size:.8rem}
.sx-row dd{margin:0;font-size:.93rem;font-weight:600;font-variant-numeric:tabular-nums lining-nums;line-height:1.35}
.sx-row dd small{display:block;font-weight:400;color:var(--muted);font-size:.78rem}
.sx-row dd .sx-st{font-weight:400}
.sx-big{text-align:center}
@media (min-width:44rem){.sx-row{grid-template-columns:repeat(4,minmax(0,1fr))}.sx-row:has(>div:nth-child(3):last-child){grid-template-columns:auto minmax(0,1fr) minmax(0,1.4fr)}
.sx-row{border-top:1px solid var(--line);padding-top:var(--s3)}.sx-row>div:first-child{border-left:0;padding-left:0}}
.nmgrid.sx-solo{grid-template-columns:minmax(0,1fr)}
.nmgrid.sx-solo .tw{max-width:40rem}
.sx-head{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s5);align-items:stretch;margin-top:var(--s5)}
.sx-head .defn{margin:0}
.sx-head .eq{font-size:1.25rem}
@media (max-width:30rem){.sx-head .eq{font-size:1.08rem;white-space:normal}.sx-row>div:nth-child(3):last-child{grid-column:1 / -1;border-left:0;padding-left:0}}
@media (min-width:56rem){.sx-head{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:var(--s6)}}
@media (min-width:69rem){.sx-head{gap:4rem}}
.sx-head .tw{margin-top:0}
table.sx-facts td:first-child{white-space:nowrap}
table.sx-facts td:last-child{white-space:normal;text-align:right}
@media (max-width:30rem){table.sx-facts td:first-child{white-space:normal}table.sx-facts td:last-child{text-align:left}}
table.sx-facts b{font-size:.98rem}
table.sx-facts tr:first-child b{color:inherit}
.sx-best{font-size:1.1rem}.sx-best b{font-weight:600;font-variant-numeric:tabular-nums lining-nums;color:var(--accent)}
.sx-plan{border:1px solid var(--line);border-top:3px double var(--rule);background:var(--soft);padding:var(--s4) var(--s5);margin:var(--s6) 0 0;max-width:48rem}
.sx-plan p{margin:0 0 var(--s2)}.sx-plan p:last-child{margin:0}
.sx-plan-h{font-variant:small-caps;letter-spacing:.1em;color:var(--accent);font-size:1.05rem}
.sx-plan.sx-cont{margin-top:var(--s5)}
.sx-head .sx-plan{margin-top:var(--s4);max-width:none}
"""


def css():
    return _CSS
