#!/usr/bin/env python3
"""Static site builder. Standard library only.

Reads discoveries.json, status.json and about.md, writes the site into _site/.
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
:root{--bg:#fdfcf8;--paper:#ffffff;--fg:#1a1a1a;--muted:#5d5d5d;--rule:#1a1a1a;--line:#d9d6cc;--accent:#7a1f2b;--blue:#1f3a5f;
--grid:rgba(31,58,95,.055)}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--paper:#191c21;--fg:#e8e6df;--muted:#a09d94;--rule:#e8e6df;--line:#34383f;
--accent:#e08a93;--blue:#9db8dc;--grid:rgba(157,184,220,.05)}}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--fg);font:17px/1.62 'STIX Two Text','Latin Modern Roman','CMU Serif',Cambria,'Palatino Linotype',Georgia,serif;
background:var(--bg);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);
background-size:28px 28px}
.wrap{max-width:47rem;margin:0 auto;padding:0 1.25rem}
header{background:var(--bg);border-bottom:3px double var(--rule);padding:1.1rem 0 .8rem}
header .wrap{display:flex;flex-wrap:wrap;gap:.3rem 1.5rem;align-items:baseline;justify-content:space-between}
.brand{font-variant:small-caps;letter-spacing:.09em;font-size:1.3rem;font-weight:600;color:var(--fg);text-decoration:none}
nav a{margin-left:1.3rem;color:var(--fg);text-decoration:none;font-variant:small-caps;letter-spacing:.06em;font-size:1rem}
nav a:first-child{margin-left:0}
nav a:hover{color:var(--accent)}
nav a.on{border-bottom:1px solid var(--accent);color:var(--accent)}
main{padding:1.6rem 0 3rem}
main .wrap{background:var(--paper);border:1px solid var(--line);padding-top:1.6rem;padding-bottom:2.2rem;counter-reset:sec}
h1{font-size:clamp(1.75rem,5vw,2.35rem);line-height:1.18;margin:.2rem 0 .7rem;font-weight:600;letter-spacing:-.005em}
h2{font-size:1.22rem;margin:2.4rem 0 .6rem;font-weight:600;padding-bottom:.25rem;border-bottom:1px solid var(--rule);counter-increment:sec}
h2::before{content:"\\A7" counter(sec) "\\2002";color:var(--accent);font-weight:400}
h3{font-size:1rem;margin:1rem 0 .4rem}
a{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.16em}
a:hover{color:var(--accent)}
.lead{font-size:1.06rem}
.muted,.meta{color:var(--muted);font-size:.86rem}
.eyebrow{font-variant:small-caps;letter-spacing:.1em;color:var(--accent);font-size:.98rem}
sup{font-size:.68em}

.hero{display:grid;grid-template-columns:1fr;gap:1rem;align-items:start}
@media (min-width:46rem){.hero{grid-template-columns:1.15fr .85fr;gap:2rem}}
figure{margin:0}
.spiral{width:100%;max-width:21rem;margin:0 auto;display:block;border:1px solid var(--line);background:var(--paper)}
.spiral .p{fill:var(--fg);opacity:.5}
.spiral .w{fill:var(--accent)}
.spiral .ring{fill:none;stroke:var(--accent);stroke-width:.3;transform-box:fill-box;transform-origin:center;animation:ping 4s ease-out infinite}
.spiral .ring.b{animation-delay:2s}
.spiral text{font:italic 2.7px 'STIX Two Text',Georgia,serif;fill:var(--accent)}
.spiral .q{fill:var(--blue)}
.spiral .qt{fill:var(--blue);font-size:3.4px}
.spiral .trail{stroke:var(--blue);stroke-width:.22;stroke-dasharray:.8 1.1;fill:none}
@keyframes ping{0%{transform:scale(.7);opacity:.8}100%{transform:scale(3);opacity:0}}
.cap{font-size:.84rem;color:var(--muted);margin:.5rem auto 0;max-width:21rem;line-height:1.45}
.cap b{font-weight:600;color:var(--fg)}

.defn{border-left:3px solid var(--accent);padding:.5rem 0 .5rem 1rem;margin:1.4rem 0}
.defn b{font-variant:small-caps;letter-spacing:.04em}
.eq{font-style:italic;font-size:1.3rem;text-align:center;margin:.7rem 0 .2rem;white-space:nowrap;overflow-x:auto}
.eq span{font-style:normal}

.live{margin:1.4rem 0 .3rem;padding:.9rem 0;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);text-align:center}
.live .n{font:600 clamp(1.6rem,6vw,2.6rem)/1.15 'STIX Two Text','Latin Modern Roman',Cambria,Georgia,serif;font-variant-numeric:tabular-nums lining-nums;
letter-spacing:.01em;word-break:break-all}
.live .l{font-size:.86rem;color:var(--muted);margin-top:.3rem}
.dotlive{display:inline-block;width:.45rem;height:.45rem;border-radius:50%;background:#2e7d4f;margin-right:.4rem;vertical-align:middle;animation:beat 2.4s infinite}
@keyframes beat{50%{opacity:.25}}

table{border-collapse:collapse;width:100%}
table.stats,table.nm{margin:.6rem 0;border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);font-size:.95rem}
table.stats td,table.nm td,table.nm th{padding:.42rem .5rem;border-bottom:1px solid var(--line);vertical-align:baseline}
table.stats tr:last-child td,table.nm tbody tr:last-child td{border-bottom:0}
table.stats td:last-child{text-align:right;white-space:nowrap}
table.stats b{font-weight:600;font-variant-numeric:tabular-nums lining-nums}
table.stats span{color:var(--fg)}
table.nm th{text-align:left;font-weight:400;font-style:italic;border-bottom:1px solid var(--rule)}
table.nm td{font-variant-numeric:tabular-nums lining-nums;white-space:nowrap}
table.srch td{white-space:normal;vertical-align:top}
table.srch th:nth-child(3){text-align:left;padding-right:.5rem}
table.srch tbody tr:first-child td{font-weight:400}
table.srch b{font-weight:600}
table.nm td.num{text-align:right;padding-right:1rem}
table.nm th:nth-child(3){text-align:right;padding-right:1rem}
.nmgrid table.nm tbody tr:first-child td{font-weight:600}
.nmgrid{display:grid;grid-template-columns:1fr;gap:1.4rem;margin:.6rem 0}
@media (min-width:46rem){.nmgrid{grid-template-columns:1fr 1fr}}
h3.sub{font-variant:small-caps;letter-spacing:.06em;font-weight:600;margin:1.4rem 0 .2rem}
.nmgrid h3{font-variant:small-caps;letter-spacing:.06em;font-weight:600;margin:.2rem 0 .1rem}

.gauge{margin:.8rem 0 .2rem}
.gauge svg{width:100%;height:auto;display:block}
.gauge .ax{stroke:var(--fg);stroke-width:1}
.gauge .tk{stroke:var(--fg);stroke-width:1}
.gauge text{font:11px 'STIX Two Text',Georgia,serif;fill:var(--fg)}
.gauge .bar{stroke:var(--accent);stroke-width:3;stroke-linecap:butt}
.gauge .us{fill:var(--accent)}.gauge .ust{fill:var(--accent);font-style:italic}
.gauge .hit{fill:var(--blue)}.gauge .hitt{fill:var(--blue);font-style:italic}

.tl{margin:.6rem 0 0}
.entry{display:grid;grid-template-columns:1fr;gap:.1rem .9rem;padding:.75rem 0;border-bottom:1px solid var(--line)}
@media (min-width:40rem){.entry{grid-template-columns:8.2rem 1fr}.entry .meta{grid-row:1 / span 2}}
.entry:last-child{border-bottom:0}
.entry .meta{font-size:.86rem;color:var(--muted);line-height:1.4}
.entry h3{margin:0;font-size:1.04rem;line-height:1.35;font-weight:600}
.entry h3 a{color:var(--fg);text-decoration:none}
.entry h3 a:hover{color:var(--accent);text-decoration:underline}
.entry p{margin:.15rem 0 0;font-size:.97rem}
.tag{display:block;font-variant:small-caps;letter-spacing:.05em;color:var(--accent)}
.entry.k-speed-up .tag,.entry.k-verification .tag,.entry.k-coverage .tag,.entry.k-milestone .tag{color:var(--blue)}
.month{font-variant:small-caps;letter-spacing:.1em;color:var(--muted);margin:1.6rem 0 0;border-bottom:1px solid var(--rule);padding-bottom:.2rem}
.pager{display:flex;justify-content:space-between;gap:1rem;margin-top:2rem;font-size:.92rem;border-top:1px solid var(--line);padding-top:.8rem}
.note{border:1px solid var(--line);border-left:3px solid var(--blue);padding:.55rem .9rem;font-size:.92rem;margin:1rem 0}
footer{padding:0 0 2.5rem;text-align:center}
code{font-size:.88em}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
#bg{position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none}
header,main,footer{position:relative;z-index:1}
header{background:color-mix(in srgb,var(--bg) 86%,transparent)}
main .wrap{background:color-mix(in srgb,var(--paper) 90%,transparent)}
"""

JS = """
(function(){
  var el=document.getElementById('live-n'); if(!el) return;
  var S=null, LIVE='https://api.github.com/repos/AgentsAlex/wieferich-hunt/contents/live.json?ref=live';
  function fmt(n){return Math.floor(n).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
  function q(n){return (n<0?'\\u2212':'')+fmt(Math.abs(n));}
  function ago(t){var d=Math.max(0,Date.now()/1000-t); if(d<90) return 'just now'; if(d<5400) return Math.round(d/60)+' min ago';
    if(d<129600) return Math.round(d/3600)+' h ago'; return Math.round(d/86400)+' days ago';}
  function rows(list,rank){ return (list||[]).map(function(r,i){ return '<tr><td>'+(rank?i+1:ago(r.t))+'</td><td>'+r.x.toExponential(2)+
    '</td><td class="num">'+q(r.q)+'</td>'+(rank?'<td>'+ago(r.t)+'</td>':'')+'</tr>'; }).join(''); }
  function big(n){ return n>=1e12?(n/1e12).toFixed(2)+' trillion':n>=1e9?(n/1e9).toFixed(1)+' billion':fmt(n); }
  function nextLine(){ var n=document.getElementById('next'); if(!n||!S) return; var out='', now=Date.now()/1000;
    if(S._last_unit) out+='Last unit of results: '+big(S._last_unit.primes)+' primes, checked '+ago(S._last_unit.t)+'. ';
    if(S._next&&S._next.length){ var d=S._next[0]-now;
      out+='Next unit expected '+(d>90?'in about '+Math.round(d/60)+' min':d>-600?'any moment now':'(overdue; the search may be paused)')+'.'; }
    n.textContent=out; }
  setInterval(nextLine,15000);
  var shown=0;
  function tick(){ if(!S||!S._primes) return;
    var dt=Math.min(Math.max(Date.now()/1000-S._epoch,0),300);
    var v=S._primes+(S._inflight||0)+(S._rate||0)*dt;
    if(v<shown && v>shown*0.97) v=shown;      /* never tick backwards for small corrections */
    shown=v; el.textContent=fmt(v); }
  function apply(s){ if(!s||!s._epoch||(S&&s._epoch<S._epoch)) return; S=s;
    var c=document.querySelectorAll('.stat b'), l=document.querySelectorAll('.stat span');
    (s.stats||[]).forEach(function(x,i){ if(c[i]) c[i].textContent=x.value; if(l[i]) l[i].textContent=x.label; });
    var u=document.getElementById('upd'); if(u) u.textContent=s.updated;
    var a=document.getElementById('nm-top'), b=document.getElementById('nm-recent');
    if(a) a.innerHTML=rows(s._top,true); if(b) b.innerHTML=rows(s._recent,false);
    var bt=document.getElementById('nm-batch'); if(bt&&s._batches) bt.innerHTML=s._batches.map(function(r){
      return '<tr><td>'+ago(r.t)+'</td><td>'+(r.primes/1e12).toFixed(2)+' trillion</td><td>'+(r.x?r.x.toExponential(2):'-')+
        '</td><td class="num">'+(r.q===null?'':q(r.q))+'</td></tr>'; }).join('');
    var r=document.getElementById('rate'); if(r) r.textContent=fmt(s._rate||0);
    nextLine();
    var t=document.getElementById('searches'); if(t&&s._searches) t.innerHTML=s._searches.map(function(x){
      return '<tr><td><b>'+x.name+'</b><br><span class="meta">'+x.where+'</span></td><td>'+x.done+'</td><td>'+x.pace+(x.eta?'<br><span class="meta">'+x.eta+'</span>':'')+'</td><td>'+x.found+'</td></tr>'; }).join('');
    tick(); }
  function load(){ fetch(LIVE,{headers:{Accept:'application/vnd.github.raw+json'},cache:'no-store'})
      .then(function(r){ if(!r.ok) throw 0; return r.json(); })
      .catch(function(){ return fetch('status.json?t='+Date.now()).then(function(r){return r.json();}); })
      .then(apply).catch(function(){}); }
  load(); setInterval(load,70000); setInterval(tick,90);
})();
"""


BG = """
(function(){
  if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var c=document.getElementById('bg'); if(!c||!c.getContext) return; var x=c.getContext('2d');
  var cs=getComputedStyle(document.documentElement), INK=cs.getPropertyValue('--fg').trim()||'#1a1a1a',
      RED=cs.getPropertyValue('--accent').trim()||'#7a1f2b', BLUE=cs.getPropertyValue('--blue').trim()||'#1f3a5f';
  /* small primes drift upward; each is "tested" as it crosses a line: almost all fail, 1093 and 3511 pass */
  var P=[3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109,113,127,131,137,139,149,
         151,157,163,167,173,179,181,191,193,197,199,211,223,227,229,233,239,241,251,257,263,269,271,277,281,283,293,
         307,311,313,317,331,337,347,349,353,359,367,373,379,383,389,397,401,409,419,421,431,433,439,443,449,457,461];
  var W,H,D=Math.min(window.devicePixelRatio||1,2),N=[],spawn=0;
  function size(){ W=c.width=innerWidth*D; H=c.height=innerHeight*D; }
  function make(y){ spawn++; var w=(spawn%23===7)?1093:(spawn%23===17)?3511:0;
    return {p:w||P[Math.floor(Math.random()*P.length)],w:!!w,x:(.04+.92*Math.random())*W,y:y===undefined?Math.random()*H:y,
      s:(w?15:11+Math.random()*4)*D,v:(.10+Math.random()*.16)*D,ph:Math.random()*6.3,line:(.30+.4*Math.random())*H,t:0}; }
  size(); addEventListener('resize',size);
  for(var i=0;i<Math.min(34,Math.round(innerWidth/30));i++) N.push(make());
  var t0=0;
  function frame(t){ if(t-t0>40){ t0=t; x.clearRect(0,0,W,H); x.textBaseline='middle';
    for(var i=0;i<N.length;i++){ var n=N[i]; n.y-=n.v; n.ph+=.01; var px=n.x+Math.sin(n.ph)*10*D;
      if(n.y<-40*D){ N[i]=n=make(H+40*D); continue; }
      var tested=n.y<n.line; if(tested) n.t=Math.min(1,n.t+.04);
      x.font=(n.w?'600 ':'400 ')+n.s+"px 'STIX Two Text',Georgia,serif";
      x.globalAlpha=n.w?(tested?.55:.3):(tested?.20-.10*n.t:.20); x.fillStyle=(n.w&&tested)?RED:INK;
      x.fillText(n.p,px,n.y);
      if(tested){ var mx=px+x.measureText(String(n.p)).width+5*D, r=3.2*D;
        x.lineWidth=1.2*D; x.globalAlpha=(n.w?.7:.28)*n.t*(n.w?1:1-.5*n.t); x.strokeStyle=n.w?RED:BLUE; x.beginPath();
        if(n.w){ x.moveTo(mx-r,n.y); x.lineTo(mx-r*.3,n.y+r*.8); x.lineTo(mx+r,n.y-r); x.stroke();
          x.globalAlpha=.22*(1-((n.ph*40)%60)/60); x.beginPath(); x.arc(px+x.measureText(String(n.p)).width/2,n.y,n.s*(.9+((n.ph*40)%60)/60),0,6.3); x.stroke(); }
        else { x.moveTo(mx-r,n.y-r); x.lineTo(mx+r,n.y+r); x.moveTo(mx+r,n.y-r); x.lineTo(mx-r,n.y+r); x.stroke(); } } } }
    requestAnimationFrame(frame); }
  requestAnimationFrame(frame);
})();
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


def spiral_svg(n=61):
    """Ulam spiral of 1..n*n: primes as dots, the two known Wieferich primes highlighted."""
    N = n * n
    sieve = bytearray([1]) * (N + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, int(N ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    x = y = 0
    dx, dy = 1, 0
    seg, done, turns = 1, 0, 0
    pos = {}
    dots = []
    for k in range(1, N + 1):
        if sieve[k]:
            pos[k] = (x, y)
            if k not in (1093, 3511):
                dots.append('<circle cx="%d" cy="%d" r=".33"/>' % (x, -y))
        x += dx
        y += dy
        done += 1
        if done == seg:
            done = 0
            dx, dy = -dy, dx
            turns += 1
            if turns % 2 == 0:
                seg += 1
    h = n // 2
    parts = ['<svg class="spiral" viewBox="%d %d %d %d" role="img" aria-label="A spiral of the numbers 1 to %d with '
             'primes marked as dots. The two known Wieferich primes, 1093 and 3511, are highlighted.">'
             % (-h - 3, -h - 3, n + 13, n + 6, N), '<g class="p">', "".join(dots), "</g>"]
    for k, cls, ax in ((1093, "", 1), (3511, " b", -1)):
        px, py = pos[k]
        py = -py
        parts.append('<circle class="ring%s" cx="%d" cy="%d" r="1"/><circle class="w" cx="%d" cy="%d" r=".85"/>'
                     % (cls, px, py, px, py))
        parts.append('<text x="%.1f" y="%.1f" text-anchor="%s">%d</text>'
                     % (px + 1.8 * ax, py - 1.4, "start" if ax > 0 else "end", k))
    # the open question, out beyond the edge of the picture
    parts.append('<path class="trail" d="M %d %d C %d %d, %d %d, %d %d"/>' % (h, -6, h + 3, -9, h + 5, -13, h + 6.5, -16))
    parts.append('<circle class="q" cx="%.1f" cy="%d" r="1.1"/><text class="qt" x="%.1f" y="%d" text-anchor="middle">?</text>'
                 % (h + 6.5, -18, h + 6.5, -21))
    parts.append("</svg>")
    return "".join(parts)


def gauge_svg(x):
    """Log scale from 1 down to 1/p: where the closest near miss sits."""
    import math
    lo, hi = 0.0, 19.3          # -log10: 1 ... about 1/p for p near 2^64
    v = -math.log10(x) if x else 0
    W, L, R = 420, 16, 404
    px = lambda t: L + (R - L) * t / hi
    out = ['<svg viewBox="0 0 %d 78" role="img" aria-label="Scale of closeness. Our closest near miss is at %.1e. '
           'A true hit is exactly zero, below the smallest non-zero value of about 5e-20.">' % (W, x),
           '<defs><linearGradient id="gg" gradientUnits="userSpaceOnUse" x1="%d" y1="0" x2="%d" y2="0"><stop offset="0" stop-color="#ff7a59"/><stop offset="1" stop-color="#7a5cff"/></linearGradient></defs>' % (L, R),
           '<line class="ax" x1="%d" y1="40" x2="%d" y2="40"/>' % (L, R),
           '<line class="bar" x1="%d" y1="40" x2="%.1f" y2="40"/>' % (L, px(v))]
    for t in range(0, 20, 6):
        out.append('<line class="tk" x1="%.1f" y1="35" x2="%.1f" y2="45"/><text x="%.1f" y="62" text-anchor="middle">%s</text>'
                   % (px(t), px(t), px(t), "1" if t == 0 else "10⁻" + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] for c in str(t))))
    out.append('<circle class="us" cx="%.1f" cy="40" r="6"/><text class="ust" x="%.1f" y="22" text-anchor="middle">closest so far</text>'
               % (px(v), px(v)))
    out.append('<circle class="hit" cx="%d" cy="40" r="5"/><text class="hitt" x="%d" y="22" text-anchor="end">a hit: exactly 0</text>'
               % (R, R))
    out.append("</svg>")
    return "".join(out)


def nm_rows(lst, rank):
    out = []
    for i, r in enumerate(lst or []):
        when = datetime.fromtimestamp(r["t"]).strftime("%-d %b %H:%M")
        qq = ("−" if r["q"] < 0 else "") + "{:,}".format(abs(r["q"]))
        out.append("<tr><td>%s</td><td>%.2e</td><td class=\"num\">%s</td>%s</tr>"
                   % (i + 1 if rank else when, r["x"], qq, ("<td>%s</td>" % when) if rank else ""))
    return "".join(out)


def search_rows(lst):
    return "".join("<tr><td><b>%s</b><br><span class=\"meta\">%s</span></td><td>%s</td><td>%s%s</td><td>%s</td></tr>"
                   % (esc(x["name"]), esc(x["where"]), esc(x["done"]), esc(x["pace"]),
                      ("<br><span class=\"meta\">%s</span>" % esc(x["eta"])) if x.get("eta") else "", esc(x["found"]))
                   for x in lst or [])


def batch_rows(lst):
    out = []
    for r in lst or []:
        when = datetime.fromtimestamp(r["t"]).strftime("%-d %b %H:%M")
        qq = "" if r["q"] is None else ("−" if r["q"] < 0 else "") + "{:,}".format(abs(r["q"]))
        out.append("<tr><td>%s</td><td>%.2f trillion</td><td>%s</td><td class=\"num\">%s</td></tr>"
                   % (when, r["primes"] / 1e12, "%.2e" % r["x"] if r["x"] else "-", qq))
    return "".join(out)


def page(path, title, body, active="", script=""):
    up = "../" * path.count("/")
    nav = [("", "Home", "home"), ("discoveries/", "Discoveries", "disc"), ("primes/", "New primes", "pr"),
           ("coverage/", "Coverage", "cov"),
           ("about/", "How it works", "about")]
    links = "".join('<a href="%s"%s>%s</a>' % ((up + href) or "./", ' class="on"' if key == active else "", name)
                    for href, name, key in nav)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    doc = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="A search for the third Wieferich prime, and a log of everything found along the way.">
<title>%s</title>
<link rel="stylesheet" href="%sstyle.css">
<link rel="alternate" type="application/atom+xml" title="Discoveries" href="%sfeed.xml">
</head><body>
<canvas id="bg" aria-hidden="true"></canvas>
<header><div class="wrap"><a class="brand" href="%s">The Wieferich Hunt</a><nav>%s</nav></div></header>
<main><div class="wrap">%s</div></main>
<footer><div class="wrap muted">Built automatically from <a href="%s">the repository</a>. Last build: %s UTC.</div></footer>
%s</body></html>
""" % (esc(title if title == TITLE else title + " · " + TITLE), up, up, up or "./", links, body, REPO_URL, now,
       "<script>%s</script>" % (BG + script))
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


def kind_class(e):
    return "k-" + re.sub(r"[^a-z]+", "-", e.get("kind", "result").lower())


def section(e):
    return "coverage" if e.get("kind") == "coverage" else "discoveries"


def entry_card(e, up):
    return ('<div class="entry %s"><div class="meta">%s<span class="tag">%s</span></div>'
            '<h3><a href="%s%s/%s/">%s</a></h3><p>%s</p></div>'
            % (kind_class(e), esc(nice_date(e["date"])), esc(e.get("kind", "result")), up, section(e), esc(e["id"]),
               esc(e["title"]), md_inline(e["summary"])))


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
    entries.sort(key=lambda e: (e["date"], e["_n"]), reverse=True)   # newest first; later in the file = newer

    disc = [e for e in entries if section(e) == "discoveries"]
    cov = [e for e in entries if section(e) == "coverage"]

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    shutil.copy(os.path.join(ROOT, "status.json"), os.path.join(OUT, "status.json"))

    # ---- home
    stats = "".join('<tr class="stat"><td><span>%s</span></td><td><b>%s</b></td></tr>' % (esc(s["label"]), esc(s["value"]))
                    for i, s in enumerate(status.get("stats", [])))
    primes = status.get("_primes")
    live = ""
    if primes:
        live = ('<div class="live"><div class="n" id="live-n">{:,}</div><div class="l"><span class="dotlive"></span>'
                'primes above 2<sup>64</sup> tested so far: every checked result, plus an estimate of the unit each '
                'contributor is working on now, at its measured pace. The estimate is replaced by the exact count as each unit is checked.</div>'
                '<div class="l" id="next"></div></div>').format(primes + int(status.get('_inflight', 0)))
    nm = status.get("_best_nm")
    gauge = ""
    if nm:
        gauge = ('<h2>Closest approach</h2><p>Each prime gets a score between 0 and 1. A Wieferich prime scores '
                 'exactly 0. With this many primes tested, chance alone should produce a score about this small, so a '
                 'near miss is a sign the search is working, not a sign that a hit is near.</p>'
                 '<div class="gauge">%s</div>%s' % (gauge_svg(nm), ('<p class="meta"><b>Figure 2.</b> Closeness |<i>q</i>|/<i>p</i> on a logarithmic scale. Closest so far: Fermat quotient {:,} on a prime near 1.8 × 10<sup>19</sup>.</p>'.format(status["_best_q"]) if status.get("_best_q") else "")))
    home = """<div class="hero"><div>
<div class="eyebrow">A computational search · begun 30 November 2026</div>
<h1>%s</h1>
<div class="lead">%s</div></div>
<figure>%s<figcaption class="cap"><b>Figure 1.</b> The integers 1 to 3721 on an Ulam spiral, primes marked. Exactly two of
them, 1093 and 3511, are Wieferich primes. A third, if one exists, exceeds 2<sup>64</sup>.</figcaption></figure></div>
<div class="defn"><b>Definition.</b> A prime <i>p</i> is a <i>Wieferich prime</i> if
<div class="eq">2<sup><span>&thinsp;</span>p<span>&minus;1</span></sup> <span>&equiv; 1 &nbsp;(mod </span>p<sup><span>2</span></sup><span>).</span></div>
Equivalently, its Fermat quotient <i>q<sub>p</sub></i>(2) = (2<sup><i>p</i>&minus;1</sup> &minus; 1)/<i>p</i> is divisible by <i>p</i>.</div>
%s
<h2>Status</h2>
<p class="meta">Status as of <span id="upd">%s</span>. This page refreshes its numbers by itself.</p>
<table class="stats"><tbody>%s</tbody></table>
<h2>Searches</h2>
<table class="nm srch"><thead><tr><th>search</th><th>covered</th><th>pace</th><th>found</th></tr></thead><tbody id="searches">%s</tbody></table>
%s
%s
<h2>Near misses</h2>
<p>Every prime gets a Fermat quotient; a Wieferich prime's is exactly 0. These are the smallest seen so far, and the
most recent close calls as results come in. "Closeness" is the quotient's size relative to the prime.</p>
<div class="nmgrid"><div><h3>Ten closest so far</h3>
<table class="nm"><thead><tr><th>#</th><th>closeness</th><th>quotient</th><th>found</th></tr></thead><tbody id="nm-top">%s</tbody></table></div>
<div><h3>Latest close calls (quotient within 15,000,000)</h3>
<table class="nm"><thead><tr><th>when</th><th>closeness</th><th>quotient</th></tr></thead><tbody id="nm-recent">%s</tbody></table></div></div>
<h3 class="sub">Closest approach in each batch</h3>
<p>Results arrive in batches. This is the nearest miss found in each of the latest ones.</p>
<table class="nm"><thead><tr><th>batch checked</th><th>primes tested</th><th>closeness</th><th>quotient</th></tr></thead><tbody id="nm-batch">%s</tbody></table>
<p class="meta">Refreshes about once a minute. Results appear here after they have been checked. Current pace:
about <span id="rate">%s</span> primes per second.</p>
<h2>Recent discoveries</h2>
<div class="tl">%s</div>
<p><a href="discoveries/">All %d discoveries →</a> &nbsp;·&nbsp; <a href="coverage/">Coverage log →</a></p>
""" % (esc(status.get("headline", TITLE)), paragraphs(status.get("intro", "")), spiral_svg(), live,
       esc(status.get("updated", "")), stats, search_rows(status.get("_searches")),
       ('<p class="note">%s</p>' % md_inline(status["note"])) if status.get("note") else "", gauge,
       nm_rows(status.get("_top"), True), nm_rows(status.get("_recent"), False), batch_rows(status.get("_batches")),
       "{:,}".format(int(status.get("_rate", 0))),
       "".join(entry_card(e, "") for e in disc[:5]), len(disc))
    page("index.html", TITLE, home, "home", JS)

    # ---- discoveries index (results) and coverage index (how far each search has reached)
    def index_page(lst, path, title, intro, key):
        body, last = ["<h1>%s</h1><p class=\"muted\">%s</p>" % (title, intro)], None
        if key == "cov":
            body.append('<table class="nm srch"><thead><tr><th>search</th><th>covered</th><th>pace</th><th>found</th></tr></thead>'
                        '<tbody>%s</tbody></table><h2>Milestones</h2>' % search_rows(status.get("_searches")))
        body.append('<div class="tl">')
        for e in lst:
            month = datetime.strptime(e["date"], "%Y-%m-%d").strftime("%B %Y").upper()
            if month != last:
                body.append('<div class="month">%s</div>' % month)
                last = month
            body.append(entry_card(e, "../"))
        body.append("</div>")
        page(path, title, "".join(body), key)

    index_page(disc, "discoveries/index.html", "Discoveries",
               "New primes, near misses, verifications and other results, newest first. %d entries. "
               "<a href=\"../feed.xml\">Feed</a>" % len(disc), "disc")
    index_page(cov, "coverage/index.html", "Coverage",
               "How far each search has reached. Coverage milestones are recorded here, separately from discoveries.", "cov")

    # ---- one page per entry, with newer/older links inside its own section
    for lst, sec, name, key in ((disc, "discoveries", "Discoveries", "disc"), (cov, "coverage", "Coverage", "cov")):
        for i, e in enumerate(lst):
            url, label = entry_link(e)
            newer = lst[i - 1] if i > 0 else None
            older = lst[i + 1] if i + 1 < len(lst) else None
            pager = '<div class="pager"><span>%s</span><span>%s</span></div>' % (
                '<a href="../%s/">← Newer: %s</a>' % (newer["id"], esc(newer["title"])) if newer else "",
                '<a href="../%s/">Older: %s →</a>' % (older["id"], esc(older["title"])) if older else "")
            b = """<p class="meta"><a href="../">%s</a> / %s<span class="tag">%s</span></p>
<h1>%s</h1><p class="lead">%s</p>%s
<p class="meta">Recorded in: <a href="%s">%s</a></p>%s""" % (
                name, esc(nice_date(e["date"])), esc(e.get("kind", "result")), esc(e["title"]), md_inline(e["summary"]),
                paragraphs(e.get("details", "")), esc(url), esc(label), pager)
            page("%s/%s/index.html" % (sec, e["id"]), e["title"], b, key)

    # ---- new primes: one row per find, with its date and rough size only
    fd = status.get("_finds") or {}

    def when(t):
        return datetime.fromtimestamp(t, timezone.utc).strftime("%-d %b %Y, %H:%M UTC")

    gw_rows = "".join("<tr><td>%d</td><td>%s</td><td>about %s</td></tr>" % (r["n"], when(r["t"]), esc(r["size"]))
                      for r in reversed(fd.get("gw", [])))
    kw_rows = "".join("<tr><td>%d</td><td>%s</td><td>between %s and 10 times that</td><td>%s</td></tr>"
                      % (r["n"], when(r["t"]), esc(r["size"]), "certified smallest" if r["smallest"] else "smallest so far; re-scan under way")
                      for r in reversed(fd.get("kw", [])))
    pr = """<h1>New primes</h1>
<p class="lead">Every individual prime the searches have found, as it is found. A third Wieferich prime would head this page.</p>
<p class="note">Each prime here has been verified independently with exact arithmetic. The primes themselves, and the
bases or sequences they belong to, are withheld until they have been reported; this page records when each was found
and roughly how large it is.</p>
<h2>Wieferich primes, base 2</h2>
<p>None yet. Known: 1093 and 3511.</p>
<h2>Generalised Wieferich primes</h2>
<p>Primes <i>p</i> with <i>b</i><sup><i>p</i>&minus;1</sup> &equiv; 1 (mod <i>p</i><sup>2</sup>) for some base <i>b</i> from 1053 to 10125, beyond the limit of the
published tables. %d found.</p>
<table class="nm"><thead><tr><th>#</th><th>found</th><th>size of the prime</th></tr></thead><tbody>%s</tbody></table>
<h2>k-Wall-Sun-Sun primes</h2>
<p>The analogue of a Wieferich prime for a family of Fibonacci-like sequences. Each of these settles a value of
<i>k</i> for which no such prime was known. %d found.</p>
<table class="nm"><thead><tr><th>#</th><th>found</th><th>size of the prime</th><th>status</th></tr></thead><tbody>%s</tbody></table>
""" % (len(fd.get("gw", [])), gw_rows, len(fd.get("kw", [])), kw_rows)
    page("primes/index.html", "New primes", pr, "pr")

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
        % (esc(e["title"]), REPO_URL, esc(e["id"]), esc(e["date"]), esc(e["summary"])) for e in disc[:30])
    with open(os.path.join(OUT, "feed.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>%s</title>'
                "<id>%s</id><updated>%sZ</updated>%s</feed>"
                % (TITLE, REPO_URL, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), items))
    print("built %d entries into %s" % (len(entries), OUT))


if __name__ == "__main__":
    main()
