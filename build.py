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
:root{--bg:#f6f1e7;--bg2:#efe8da;--fg:#211d18;--muted:#6f685d;--line:#dcd3c2;--card:#fffdf8;--accent:#b4501a;
--gold:#b8860b;--dot:#211d18;--glow:rgba(180,80,26,.35)}
@media (prefers-color-scheme:dark){:root{--bg:#0e1016;--bg2:#141722;--fg:#ece7dc;--muted:#9a958a;--line:#262a38;
--card:#151824;--accent:#f0a35e;--gold:#f3c969;--dot:#cfd6ee;--glow:rgba(240,163,94,.45)}}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 Georgia,'Iowan Old Style','Palatino Linotype',serif}
.wrap{max-width:50rem;margin:0 auto;padding:0 1.2rem}
header{padding:1rem 0;position:sticky;top:0;background:color-mix(in srgb,var(--bg) 88%,transparent);
backdrop-filter:blur(8px);border-bottom:1px solid var(--line);z-index:5}
header .wrap{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;align-items:baseline;justify-content:space-between}
.brand{font-weight:700;font-size:1.1rem;color:var(--fg);text-decoration:none;letter-spacing:.01em}
.brand i{color:var(--accent);font-style:normal}
nav a{margin-left:1.1rem;color:var(--muted);text-decoration:none;font:15px/1.4 system-ui,sans-serif}
nav a:first-child{margin-left:0}
nav a:hover,nav a.on{color:var(--accent)}
main{padding:1.5rem 0 3.5rem}
h1{font-size:clamp(2rem,6vw,3.1rem);line-height:1.12;margin:.2rem 0 1rem;font-weight:700;letter-spacing:-.01em}
h2{font-size:1.35rem;margin:2.6rem 0 .7rem}
h2::before{content:"";display:inline-block;width:.55rem;height:.55rem;border-radius:50%;background:var(--accent);
margin-right:.6rem;vertical-align:middle}
a{color:var(--accent)}
.lead{font-size:1.14rem}
.muted,.meta{color:var(--muted);font:14px/1.5 system-ui,sans-serif}
.sans{font-family:system-ui,sans-serif}

/* hero */
.hero{display:grid;grid-template-columns:1fr;gap:1rem;align-items:center;margin-top:.5rem}
@media (min-width:46rem){.hero{grid-template-columns:1.05fr .95fr;gap:2rem}}
.eyebrow{font:600 12.5px/1 system-ui,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:var(--accent)}
.spiral{width:100%;max-width:26rem;margin:0 auto;display:block}
.spiral .p{fill:var(--dot);opacity:.42}
.spiral .w{fill:var(--gold)}
.spiral .ring{fill:none;stroke:var(--gold);stroke-width:.35;transform-box:fill-box;transform-origin:center;
animation:ping 3.2s ease-out infinite}
.spiral .ring.b{animation-delay:1.6s}
.spiral text{font:600 2.6px system-ui,sans-serif;fill:var(--gold)}
.spiral .q{fill:var(--accent);animation:blink 2.4s ease-in-out infinite}
.spiral .qt{fill:var(--accent);font-size:3.4px}
.spiral .trail{stroke:var(--accent);stroke-width:.25;stroke-dasharray:.8 1.1;opacity:.7;fill:none;
animation:dash 12s linear infinite}
@keyframes ping{0%{transform:scale(.6);opacity:.9}100%{transform:scale(3.4);opacity:0}}
@keyframes blink{0%,100%{opacity:.25}50%{opacity:1}}
@keyframes dash{to{stroke-dashoffset:-19}}
.cap{font:13px/1.45 system-ui,sans-serif;color:var(--muted);text-align:center;margin:.4rem auto 0;max-width:24rem}

/* live counter */
.live{margin:1.4rem 0 .4rem;padding:1.1rem 1.2rem;border:1px solid var(--line);border-radius:14px;
background:linear-gradient(135deg,var(--card),var(--bg2))}
.live .n{font:700 clamp(1.7rem,6.2vw,2.9rem)/1.1 ui-monospace,'SF Mono',Menlo,Consolas,monospace;
font-variant-numeric:tabular-nums;letter-spacing:-.02em;word-break:break-all}
.live .l{font:14px/1.4 system-ui,sans-serif;color:var(--muted);margin-top:.35rem}
.dotlive{display:inline-block;width:.55rem;height:.55rem;border-radius:50%;background:#3fb46b;margin-right:.45rem;
box-shadow:0 0 0 0 rgba(63,180,107,.6);animation:beat 2s infinite}
@keyframes beat{70%{box-shadow:0 0 0 .5rem rgba(63,180,107,0)}100%{box-shadow:0 0 0 0 rgba(63,180,107,0)}}

.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.8rem;margin:1rem 0}
.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:.85rem 1rem;position:relative;overflow:hidden}
.stat::after{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--accent);opacity:.55}
.stat b{display:block;font-size:1.4rem;line-height:1.25;font-variant-numeric:tabular-nums}
.stat span{color:var(--muted);font:14px/1.4 system-ui,sans-serif}
.stat.big b{color:var(--accent)}

/* closeness gauge */
.gauge{margin:1rem 0 .3rem}
.gauge svg{width:100%;height:auto;display:block}
.gauge .ax{stroke:var(--line);stroke-width:1}
.gauge .tk{stroke:var(--muted);stroke-width:1;opacity:.6}
.gauge text{font:11px system-ui,sans-serif;fill:var(--muted)}
.gauge .us{fill:var(--accent)}
.gauge .ust{fill:var(--accent);font-weight:600}
.gauge .hit{fill:var(--gold)}
.gauge .hitt{fill:var(--gold);font-weight:600}
.gauge .bar{stroke:var(--accent);stroke-width:4;stroke-linecap:round;opacity:.85}

/* timeline */
.tl{position:relative;margin:1rem 0 0;padding-left:1.5rem}
.tl::before{content:"";position:absolute;left:.3rem;top:.5rem;bottom:.5rem;width:1px;background:var(--line)}
.entry{position:relative;padding:.75rem 0 1rem}
.entry::before{content:"";position:absolute;left:-1.5rem;top:1.25rem;width:.65rem;height:.65rem;border-radius:50%;
background:var(--bg);border:2px solid var(--muted)}
.entry.k-discovery::before{background:var(--gold);border-color:var(--gold);box-shadow:0 0 .6rem var(--glow)}
.entry.k-near-miss::before{border-color:var(--accent)}
.entry.k-speed-up::before{border-color:#3fb46b}
.entry.k-verification::before{border-color:#5b8def}
.entry h3{margin:.1rem 0 .25rem;font-size:1.16rem;line-height:1.3}
.entry h3 a{color:var(--fg);text-decoration:none}
.entry h3 a:hover{color:var(--accent)}
.entry p{margin:.25rem 0}
.tag{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:0 .6rem;margin-left:.5rem;
font:12px/1.7 system-ui,sans-serif;color:var(--muted)}
.month{font:600 12.5px/1 system-ui,sans-serif;color:var(--muted);letter-spacing:.14em;margin:2rem 0 .2rem -1.5rem}
.pager{display:flex;justify-content:space-between;gap:1rem;margin-top:2.5rem;font:15px/1.4 system-ui,sans-serif}
.note{border-left:3px solid var(--gold);background:var(--bg2);border-radius:0 8px 8px 0;padding:.7rem 1rem;
font:15px/1.5 system-ui,sans-serif}
.eq{font:italic 1.25rem/1.5 Georgia,serif;text-align:center;margin:1.2rem 0;color:var(--fg)}
.eq sup{font-size:.7em}
footer{border-top:1px solid var(--line);padding:1.2rem 0 2.5rem}
code{font-size:.9em}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
/* ---- vibrant layer ---- */
:root{--c1:#ff7a59;--c2:#c44dff;--c3:#2bb3a3;--c4:#f5b82e;--c5:#4d8dff;--accent:#d9480f;--bg:#fbf6ee;--bg2:#f3ebdd;
--grad:linear-gradient(100deg,#ff7a59,#e0479e 45%,#7a5cff)}
@media (prefers-color-scheme:dark){:root{--c1:#ff9a6b;--c2:#d58bff;--c3:#4fe0c8;--c4:#ffd45e;--c5:#7fb0ff;
--accent:#ffa26b;--bg:#0b0d1a;--bg2:#12152a;--card:#141833;--line:#2a2f55;--muted:#a3a7c4;
--grad:linear-gradient(100deg,#ffb36b,#ff6fb1 45%,#9a86ff)}}
body{position:relative;overflow-x:hidden}
#bg{position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none}
.blob{position:fixed;border-radius:50%;filter:blur(70px);opacity:.28;z-index:0;pointer-events:none;animation:drift 26s ease-in-out infinite alternate}
.blob.a{width:34rem;height:34rem;background:var(--c1);top:-12rem;left:-10rem}
.blob.b{width:30rem;height:30rem;background:var(--c2);top:18rem;right:-14rem;animation-duration:32s;animation-delay:-8s}
.blob.c{width:28rem;height:28rem;background:var(--c3);bottom:-12rem;left:20%;animation-duration:38s;animation-delay:-15s}
@media (prefers-color-scheme:dark){.blob{opacity:.2}}
@keyframes drift{to{transform:translate(4rem,3rem) scale(1.15)}}
header,main,footer{position:relative;z-index:1}
h1{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent;padding-bottom:.08em}
.brand i{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.eyebrow{color:var(--c2)}
h2::before{background:var(--grad);width:.7rem;height:.7rem}
.live{border:0;position:relative;background:var(--card);box-shadow:0 10px 40px -18px var(--c2)}
.live::before{content:"";position:absolute;inset:-2px;border-radius:16px;background:var(--grad);z-index:-1}
.live .n{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.stat{transition:transform .2s ease,box-shadow .2s ease;backdrop-filter:blur(6px)}
.stat:hover{transform:translateY(-3px);box-shadow:0 12px 30px -18px var(--c5)}
.stat::after{width:4px;opacity:1}
.stat:nth-child(1)::after{background:var(--c1)}.stat:nth-child(1) b{color:var(--c1)}
.stat:nth-child(2)::after{background:var(--c5)}.stat:nth-child(2) b{color:var(--c5)}
.stat:nth-child(3)::after{background:var(--c2)}.stat:nth-child(3) b{color:var(--c2)}
.stat:nth-child(4)::after{background:var(--c3)}.stat:nth-child(4) b{color:var(--c3)}
.stat:nth-child(5)::after{background:var(--c4)}.stat:nth-child(5) b{color:var(--c4)}
.spiral .p{fill:var(--c5);opacity:.5}
.spiral .w{fill:var(--c4)}.spiral .ring{stroke:var(--c4)}.spiral text{fill:var(--c4)}
.spiral .q,.spiral .qt{fill:var(--c1)}.spiral .trail{stroke:var(--c1)}
.gauge .bar{stroke:url(#gg)}.gauge .us{fill:var(--c2)}.gauge .ust{fill:var(--c2)}.gauge .hit{fill:var(--c4)}.gauge .hitt{fill:var(--c4)}
.tl::before{background:linear-gradient(var(--c1),var(--c2),var(--c5));width:2px;opacity:.6}
.entry.k-discovery::before{background:var(--c4);border-color:var(--c4)}
.entry.k-near-miss::before{border-color:var(--c1);background:var(--c1)}
.entry.k-speed-up::before{border-color:var(--c3);background:var(--c3)}
.entry.k-verification::before{border-color:var(--c5);background:var(--c5)}
.entry.k-milestone::before{border-color:var(--c2);background:var(--c2)}
.tag{border-color:transparent;background:color-mix(in srgb,var(--c2) 14%,transparent);color:var(--fg)}
.note{border-left-color:var(--c4)}
a{text-decoration-color:color-mix(in srgb,var(--accent) 45%,transparent);text-underline-offset:.15em}
.nmgrid{display:grid;grid-template-columns:1fr;gap:1.2rem;margin:.8rem 0}
@media (min-width:46rem){.nmgrid{grid-template-columns:1fr 1fr}}
.nmgrid h3{font:600 13px/1 system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--c2);margin:.2rem 0 .5rem}
table.nm{width:100%;border-collapse:collapse;font:14px/1.45 system-ui,sans-serif;background:var(--card);border-radius:12px;overflow:hidden;
border:1px solid var(--line)}
table.nm th{text-align:left;font-weight:600;color:var(--muted);font-size:12px;padding:.45rem .6rem;border-bottom:1px solid var(--line)}
table.nm td{padding:.38rem .6rem;border-bottom:1px solid color-mix(in srgb,var(--line) 55%,transparent);font-variant-numeric:tabular-nums;white-space:nowrap}
table.nm tr:last-child td{border-bottom:0}
table.nm td.num{font-family:ui-monospace,Menlo,Consolas,monospace;color:var(--c1);font-weight:600}
table.nm tbody tr:first-child td{background:color-mix(in srgb,var(--c4) 12%,transparent)}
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
    '</td><td class="num">'+q(r.q)+'</td><td>'+(rank?ago(r.t)+' \\u00b7 ':'')+r.by+'</td></tr>'; }).join(''); }
  function tick(){ if(!S||!S._primes) return;
    var dt=Math.min(Math.max(Date.now()/1000-S._epoch,0),300);
    el.textContent=fmt(S._primes+(S._rate||0)*dt); }
  function apply(s){ if(!s||!s._epoch||(S&&s._epoch<S._epoch)) return; S=s;
    var c=document.querySelectorAll('.stat b'), l=document.querySelectorAll('.stat span');
    (s.stats||[]).forEach(function(x,i){ if(c[i]) c[i].textContent=x.value; if(l[i]) l[i].textContent=x.label; });
    var u=document.getElementById('upd'); if(u) u.textContent=s.updated;
    var a=document.getElementById('nm-top'), b=document.getElementById('nm-recent');
    if(a) a.innerHTML=rows(s._top,true); if(b) b.innerHTML=rows(s._recent,false);
    var r=document.getElementById('rate'); if(r) r.textContent=fmt(s._rate||0); tick(); }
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
  var P=[2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,127,257,641,1093,3511,65537];
  var cols=['#ff7a59','#c44dff','#2bb3a3','#4d8dff','#f5b82e'], W,H,D=Math.min(window.devicePixelRatio||1,2), N=[];
  function size(){ W=c.width=innerWidth*D; H=c.height=innerHeight*D; }
  function make(y){ var p=P[Math.floor(Math.random()*P.length)], star=(p===1093||p===3511);
    return {p:p,x:Math.random()*W,y:y===undefined?Math.random()*H:y,s:(star?17:10+Math.random()*9)*D,
      v:(.12+Math.random()*.3)*D,w:Math.random()*6.3,star:star,c:star?'#f5b82e':cols[Math.floor(Math.random()*cols.length)],
      a:star?.6:.16+Math.random()*.2}; }
  size(); addEventListener('resize',size);
  for(var i=0;i<Math.min(46,Math.round(innerWidth/22));i++) N.push(make());
  var t0=0;
  function frame(t){ if(t-t0>33){ t0=t; x.clearRect(0,0,W,H);
    for(var i=0;i<N.length;i++){ var n=N[i]; n.y-=n.v; n.w+=.012; var dx=Math.sin(n.w)*14*D;
      if(n.y<-30*D) N[i]=n=make(H+30*D);
      x.globalAlpha=n.a*(n.star?(.7+.3*Math.sin(n.w*3)):1); x.fillStyle=n.c;
      x.font=(n.star?'700 ':'500 ')+n.s+'px Georgia,serif'; x.fillText(n.p,n.x+dx,n.y);
      if(n.star){ x.globalAlpha=.25; x.beginPath(); x.arc(n.x+dx+n.s*1.1,n.y-n.s*.35,n.s*(1.5+.25*Math.sin(n.w*3)),0,6.3); x.strokeStyle=n.c; x.lineWidth=D; x.stroke(); } } }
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
        out.append("<tr><td>%s</td><td>%.2e</td><td class=\"num\">%s</td><td>%s</td></tr>"
                   % (i + 1 if rank else when, r["x"], qq, (when + " · " if rank else "") + esc(r["by"])))
    return "".join(out)


def page(path, title, body, active="", script=""):
    up = "../" * path.count("/")
    nav = [("", "Home", "home"), ("discoveries/", "Discoveries", "disc"), ("about/", "How it works", "about")]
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
<div class="blob a"></div><div class="blob b"></div><div class="blob c"></div><canvas id="bg" aria-hidden="true"></canvas>
<header><div class="wrap"><a class="brand" href="%s">The Wieferich <i>Hunt</i></a><nav>%s</nav></div></header>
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


def entry_card(e, up):
    return ('<div class="entry %s"><div class="meta">%s<span class="tag">%s</span></div>'
            '<h3><a href="%sdiscoveries/%s/">%s</a></h3><p>%s</p></div>'
            % (kind_class(e), esc(nice_date(e["date"])), esc(e.get("kind", "result")), up, esc(e["id"]),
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

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    shutil.copy(os.path.join(ROOT, "status.json"), os.path.join(OUT, "status.json"))

    # ---- home
    stats = "".join('<div class="stat%s"><b>%s</b><span>%s</span></div>' % (" big" if i == 0 else "", esc(s["value"]), esc(s["label"]))
                    for i, s in enumerate(status.get("stats", [])))
    primes = status.get("_primes")
    live = ""
    if primes:
        live = ('<div class="live"><div class="n" id="live-n">{:,}</div><div class="l"><span class="dotlive"></span>'
                'primes above 2<sup>64</sup> tested and checked so far, on every computer in the search. Exact at '
                'each update, about once a minute; in between it advances at the measured pace of checked results.</div></div>').format(primes)
    nm = status.get("_best_nm")
    gauge = ""
    if nm:
        gauge = ('<h2>How close is the closest?</h2><p>Each prime gets a score between 0 and 1. A Wieferich prime scores '
                 'exactly 0. With this many primes tested, chance alone should produce a score about this small, so a '
                 'near miss is a sign the search is working, not a sign that a hit is near.</p>'
                 '<div class="gauge">%s</div>%s' % (gauge_svg(nm), ('<p class="cap">Closest so far: Fermat quotient <b>{:,}</b> on a prime of about 1.8 × 10<sup>19</sup>.</p>'.format(status["_best_q"]) if status.get("_best_q") else "")))
    home = """<div class="hero"><div>
<div class="eyebrow">Two known since 1922</div>
<h1>%s</h1>
<div class="lead">%s</div></div>
<div>%s<p class="cap">The first 3,721 numbers wound into a spiral, primes as dots. Only two of them, 1093 and 3511,
are Wieferich primes. The third, if it exists, lies far beyond this picture.</p></div></div>
<p class="eq">p is a Wieferich prime when&nbsp; p<sup>2</sup> divides 2<sup>p−1</sup> − 1</p>
%s
<h2>Where things stand</h2>
<p class="meta">Status as of <span id="upd">%s</span>. This page refreshes its numbers by itself.</p>
<div class="stats">%s</div>
%s
%s
<h2>Near misses, live</h2>
<p>Every prime gets a Fermat quotient; a Wieferich prime's is exactly 0. These are the smallest seen so far, and the
most recent close calls as results come in. "Closeness" is the quotient's size relative to the prime.</p>
<div class="nmgrid"><div><h3>Ten closest so far</h3>
<table class="nm"><thead><tr><th>#</th><th>closeness</th><th>quotient</th><th>found</th></tr></thead><tbody id="nm-top">%s</tbody></table></div>
<div><h3>Latest close calls</h3>
<table class="nm"><thead><tr><th>when</th><th>closeness</th><th>quotient</th><th>by</th></tr></thead><tbody id="nm-recent">%s</tbody></table></div></div>
<p class="meta">Refreshes about once a minute. Results appear here after they have been checked. Current pace:
about <span id="rate">%s</span> primes per second.</p>
<h2>Latest entries</h2>
<div class="tl">%s</div>
<p><a href="discoveries/">All %d entries →</a></p>
""" % (esc(status.get("headline", TITLE)), paragraphs(status.get("intro", "")), spiral_svg(), live,
       esc(status.get("updated", "")), stats,
       ('<p class="note">%s</p>' % md_inline(status["note"])) if status.get("note") else "", gauge,
       nm_rows(status.get("_top"), True), nm_rows(status.get("_recent"), False), "{:,}".format(int(status.get("_rate", 0))),
       "".join(entry_card(e, "") for e in entries[:5]), len(entries))
    page("index.html", TITLE, home, "home", JS)

    # ---- discoveries index
    body, last = ["<h1>Discoveries</h1><p class=\"muted\">Every result, however small, newest first. %d entries. "
                  "<a href=\"../feed.xml\">Feed</a></p><div class=\"tl\">" % len(entries)], None
    for e in entries:
        month = datetime.strptime(e["date"], "%Y-%m-%d").strftime("%B %Y").upper()
        if month != last:
            body.append('<div class="month">%s</div>' % month)
            last = month
        body.append(entry_card(e, "../"))
    body.append("</div>")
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
