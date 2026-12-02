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

CSS = r"""
/* The Wieferich Hunt: paper, ink, one red, one navy. */
:root{--bg:#fbfaf5;--paper:#ffffff;--fg:#1a1a1a;--muted:#5a5852;--rule:#1a1a1a;--line:#dcd8cc;--soft:#f4f2ea;
--accent:#7a1f2b;--blue:#1f3a5f;--ok:#2e7d4f;--grid:rgba(31,58,95,.05);--grid2:rgba(31,58,95,.085);
--s1:.25rem;--s2:.5rem;--s3:.75rem;--s4:1rem;--s5:1.5rem;--s6:2rem;--s7:3rem;--s8:4.5rem;
--serif:'STIX Two Text','Latin Modern Roman','CMU Serif',Cambria,'Palatino Linotype','Book Antiqua',Georgia,serif;
--mono:'Latin Modern Mono','CMU Typewriter Text',Consolas,'DejaVu Sans Mono',Menlo,monospace;
--maxw:72rem;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--paper:#1a1d22;--fg:#e8e6df;--muted:#a4a198;--rule:#e8e6df;--line:#353941;
--soft:#20242a;--accent:#e08a93;--blue:#9db8dc;--ok:#6cc08f;--grid:rgba(157,184,220,.045);--grid2:rgba(157,184,220,.075);color-scheme:dark}}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{margin:0;color:var(--fg);font:17px/1.62 var(--serif);font-kerning:normal;background-color:var(--bg);
background-image:linear-gradient(var(--grid2) 1px,transparent 1px),linear-gradient(90deg,var(--grid2) 1px,transparent 1px),
linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);
background-size:140px 140px,140px 140px,28px 28px,28px 28px}
@media (min-width:69rem){body{font-size:17.5px}}
::selection{background:var(--accent);color:var(--paper)}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 var(--s4)}
@media (min-width:44rem){.wrap{padding:0 var(--s6)}}
@media (min-width:69rem){.wrap{padding:0 var(--s7)}}
#bg{position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none}
.skip{position:absolute;left:-9999px;top:0;z-index:20;background:var(--paper);color:var(--fg);padding:var(--s2) var(--s3);border:1px solid var(--rule)}
.skip:focus{left:var(--s4);top:var(--s2)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
a{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.17em}
a:hover{color:var(--accent);text-decoration-thickness:2px}
sup,sub{font-size:.68em;line-height:0}
code,pre,kbd{font-family:var(--mono);font-size:.86em}
code{background:var(--soft);border:1px solid var(--line);padding:0 .25em;border-radius:2px}
pre{background:var(--soft);border:1px solid var(--line);border-left:3px solid var(--blue);padding:var(--s3) var(--s4);overflow-x:auto;line-height:1.5;margin:var(--s4) 0}
pre code{background:none;border:0;padding:0;font-size:1em}
.muted,.meta{color:var(--muted);font-size:.86rem}
.sc{font-variant:small-caps;letter-spacing:.07em}
.eyebrow{font-variant:small-caps;letter-spacing:.1em;color:var(--accent);font-size:.98rem;margin:0 0 var(--s2)}
.num,.tab{font-variant-numeric:tabular-nums lining-nums}

/* masthead */
.mast,main,.foot{position:relative;z-index:1}
.mast{background:var(--bg);border-bottom:3px double var(--rule)}
.mast-top{display:flex;justify-content:space-between;gap:var(--s4);font-size:.8rem;color:var(--muted);font-variant:small-caps;
letter-spacing:.09em;padding:.4rem 0;border-bottom:1px solid var(--line)}
.mast-top .dots{color:var(--accent)}
.mast-main{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:var(--s3) var(--s6);padding:var(--s4) 0 var(--s3)}
.brand{color:var(--fg);text-decoration:none;display:block}
.brand:hover{color:var(--fg)}
.brand-name{display:block;font-variant:small-caps;letter-spacing:.08em;font-size:clamp(1.5rem,3.3vw,2.2rem);font-weight:600;line-height:1.1}
.tagline{display:block;color:var(--muted);font-style:italic;font-size:.94rem;margin-top:.2rem}
nav.site{display:flex;flex-wrap:wrap;gap:var(--s1) var(--s5)}
nav.site a{color:var(--fg);text-decoration:none;font-variant:small-caps;letter-spacing:.07em;font-size:1.04rem;padding:.1rem 0;border-bottom:1px solid transparent}
nav.site a:hover{color:var(--accent);border-bottom-color:var(--line)}
nav.site a.on{color:var(--accent);border-bottom-color:var(--accent)}
@media (max-width:43.99rem){.mast-top .r{display:none}nav.site{gap:.1rem var(--s4)}nav.site a{font-size:1rem}.mast-main{padding-top:var(--s3)}}

/* the sheet of paper that holds the content */
main{padding:var(--s5) 0 var(--s7)}
.sheet{background:var(--paper);background:color-mix(in srgb,var(--paper) 93%,transparent);border:1px solid var(--line);
padding:var(--s5) var(--s4) var(--s6);counter-reset:sec;box-shadow:0 1px 0 var(--line),0 6px 24px -14px rgba(0,0,0,.18)}
@media (max-width:43.99rem){main .wrap{padding:0 var(--s2)}.sheet{background:var(--paper)}}
@media (min-width:44rem){.sheet{padding:var(--s6) var(--s6) var(--s7)}}
@media (min-width:69rem){.sheet{padding:3.25rem 3rem var(--s8)}}

h1{font-size:clamp(1.85rem,4.3vw,2.8rem);line-height:1.13;margin:0 0 var(--s4);font-weight:600;letter-spacing:-.01em}
h2{font-size:1.26rem;line-height:1.3;margin:var(--s7) 0 var(--s3);font-weight:600;padding-bottom:.3rem;border-bottom:1px solid var(--rule);counter-increment:sec}
h2::before{content:"\A7" counter(sec) "\2002";color:var(--accent);font-weight:400}
h3{font-size:1.05rem;line-height:1.35;margin:var(--s5) 0 var(--s2);font-weight:600}
h3.sub,.cell h3{font-variant:small-caps;letter-spacing:.06em;font-weight:600;margin:0 0 var(--s1)}
.cell{min-width:0}
.cell>h2:first-child{margin-top:0}
p{margin:0 0 var(--s4)}
.lead{font-size:1.1rem;line-height:1.58}
.lead p:last-child{margin-bottom:0}
.prose{max-width:44rem}
.prose ul,.prose ol{padding-left:1.4rem;margin:0 0 var(--s4)}
.prose li{margin:0 0 var(--s2)}
.prose ol li::marker{color:var(--accent);font-variant-numeric:lining-nums}
.prose ul li::marker{color:var(--accent)}
.prose h3{font-style:italic;font-weight:600}
.note{border:1px solid var(--line);border-left:3px solid var(--blue);background:var(--soft);padding:var(--s3) var(--s4);font-size:.93rem;margin:var(--s4) 0}
.note p:last-child{margin:0}

/* hero */
.hero{display:grid;gap:var(--s5);align-items:start;grid-template-columns:minmax(0,1fr)}
@media (min-width:44rem){.hero{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:var(--s6)}}
@media (min-width:69rem){.hero{grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:4rem}}
figure{margin:0}
.fig{border:1px solid var(--line);background:var(--paper);padding:var(--s3)}
@media (min-width:44rem){.hero{align-items:stretch}.hero .fig{display:flex;flex-direction:column}.hero .fig .spiral{margin:auto 0}}
.spiral{width:100%;display:block}
.spiral .p{fill:var(--fg);opacity:.5}
.spiral .w{fill:var(--accent)}
.spiral .ring{fill:none;stroke:var(--accent);stroke-width:.3;transform-box:fill-box;transform-origin:center;animation:ping 4s ease-out infinite}
.spiral .ring.b{animation-delay:2s}
.spiral text{font:italic 2.7px var(--serif);fill:var(--accent)}
.spiral .q{fill:var(--blue)}
.spiral .qt{fill:var(--blue);font-size:3.4px}
.spiral .trail{stroke:var(--blue);stroke-width:.22;stroke-dasharray:.8 1.1;fill:none}
@keyframes ping{0%{transform:scale(.7);opacity:.8}100%{transform:scale(3);opacity:0}}
.cap,figcaption{font-size:.84rem;color:var(--muted);margin:var(--s2) 0 0;line-height:1.45}
.cap b,figcaption b{font-weight:600;color:var(--fg);font-variant:small-caps;letter-spacing:.04em}
@media (max-width:43.99rem){.hero figure{max-width:24rem;margin:0 auto}}

.defn{border:1px solid var(--line);border-left:3px solid var(--accent);background:var(--soft);padding:var(--s4) var(--s5);margin:var(--s5) 0 0}
.defn>b:first-child{font-variant:small-caps;letter-spacing:.05em;color:var(--accent)}
.eq{font-style:italic;font-size:1.38rem;text-align:center;margin:var(--s3) 0;white-space:nowrap;overflow-x:auto;overflow-y:hidden}
.eq span{font-style:normal}

/* live counter */
.live{margin:var(--s6) 0 0;border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);padding:var(--s5) 0 var(--s4);text-align:center}
.live .k{font-variant:small-caps;letter-spacing:.09em;color:var(--accent);font-size:1rem}
.live .n{font:600 clamp(1.5rem,7vw,3.6rem)/1.15 var(--serif);overflow-wrap:anywhere;font-variant-numeric:tabular-nums lining-nums;letter-spacing:.01em;margin:.15rem 0 0}
.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--s3) var(--s4);margin:var(--s4) 0 0;padding:var(--s3) 0 0;border-top:1px solid var(--line)}
@media (min-width:44rem){.facts{grid-template-columns:repeat(4,minmax(0,1fr))}.facts>div+div{border-left:1px solid var(--line)}}
.facts dt{font-variant:small-caps;letter-spacing:.08em;color:var(--muted);font-size:.86rem;line-height:1.3}
.facts dd{margin:.1rem 0 0;font-size:1rem;font-weight:600;font-variant-numeric:tabular-nums lining-nums;line-height:1.35}
.live .l{font-size:.84rem;color:var(--muted);margin:var(--s3) auto 0;max-width:42rem;line-height:1.45}
.dotlive{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;background:var(--ok);margin-right:.4rem;vertical-align:.1em;animation:beat 2.4s infinite}
@keyframes beat{50%{opacity:.35}}

/* dashboard */
.dash{display:grid;gap:0 var(--s6);grid-template-columns:minmax(0,1fr);grid-template-areas:"status" "closest" "searches"}
.dash .cell>p:not(.meta){font-size:.97rem}
.dash .a-status{grid-area:status}.dash .a-closest{grid-area:closest}.dash .a-searches{grid-area:searches}
@media (min-width:56rem){.dash{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);grid-template-areas:"status closest" "searches searches"}}
@media (min-width:69rem){.dash{column-gap:4rem}}

table{border-collapse:collapse;width:100%}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:var(--s3) 0 var(--s4)}
table.stats,table.nm{border-top:2px solid var(--rule);border-bottom:2px solid var(--rule);font-size:.93rem;margin:0}
table.stats td,table.nm td,table.nm th{padding:.5rem .6rem;border-bottom:1px solid var(--line);vertical-align:baseline}
table.stats td:first-child,table.nm td:first-child,table.nm th:first-child{padding-left:0}
table.stats td:last-child,table.nm td:last-child,table.nm th:last-child{padding-right:0}
table.stats tr:last-child td,table.nm tbody tr:last-child td{border-bottom:0}
table.stats td:last-child{text-align:right;white-space:nowrap;padding-left:var(--s4)}
table.stats b{font-weight:600;font-variant-numeric:tabular-nums lining-nums;font-size:1.04rem}
table.stats td:first-child span{display:block;color:var(--fg)}tr.stat td:first-child span::first-letter{text-transform:uppercase}
table.stats small{display:block;color:var(--muted);font-size:.84rem;line-height:1.35;margin-top:.05rem}
table.stats tr:first-child b{color:var(--accent)}
@media (max-width:30rem){table.stats td{display:block;border-bottom:0;padding:0}table.stats tr{display:block;padding:.5rem 0;border-bottom:1px solid var(--line)}
table.stats tr:last-child{border-bottom:0}table.stats td:last-child{text-align:left;padding:.1rem 0 0;white-space:normal}}
table.nm th{text-align:left;font-weight:400;font-style:italic;border-bottom:1px solid var(--rule);white-space:nowrap}
table.nm td{font-variant-numeric:tabular-nums lining-nums;white-space:nowrap}
table.nm td.num,table.nm th.num{text-align:right}
table.srch td{white-space:normal;vertical-align:top}
table.srch b{font-weight:600}
table.srch td:first-child{min-width:11rem}
table.srch td:not(:first-child){min-width:8.5rem}
table.srch td:nth-child(3){min-width:12rem}
.st{display:inline-block;font-variant:small-caps;letter-spacing:.07em;font-size:.86rem;color:var(--muted);margin-left:.35rem;font-weight:400}
.st-running{color:var(--ok)}.st-paused{color:var(--accent)}
table.srch .meta{display:inline-block;margin-top:.1rem}
table.wrap td{white-space:normal}
@media (max-width:43.99rem){table.srch thead{position:absolute;left:-9999px}table.srch tr{display:block;padding:.6rem 0;border-bottom:1px solid var(--line)}
table.srch tbody tr:last-child{border-bottom:0}table.srch td{display:block;border:0;padding:.1rem 0;min-width:0!important}
table.srch td:not(:first-child)::before{font-style:italic;color:var(--muted);margin-right:.4rem}
table.srch td:nth-child(2)::before{content:"covered"}table.srch td:nth-child(3)::before{content:"pace"}table.srch td:nth-child(4)::before{content:"found"}}
.nmgrid table.rank tbody tr:first-child td{font-weight:600;color:var(--accent)}

/* closeness gauge */
.gauge{margin:var(--s4) 0 var(--s1)}
.gauge svg{width:100%;height:auto;display:block}
.gauge .ax{stroke:var(--fg);stroke-width:1}
.gauge .tk{stroke:var(--fg);stroke-width:1}
.gauge text{font:13px var(--serif);fill:var(--fg)}
.gauge .bar{stroke:var(--accent);stroke-width:3;stroke-linecap:butt}
.gauge .us{fill:var(--accent)}.gauge .ust{fill:var(--accent);font-style:italic}
.gauge .hit{fill:var(--blue)}.gauge .hitt{fill:var(--blue);font-style:italic}

/* near misses */
.nmgrid{display:grid;gap:var(--s5) var(--s6);margin:var(--s4) 0 0;grid-template-columns:minmax(0,1fr)}
.nmgrid table.nm{font-size:.88rem}
.nmgrid table.nm td,.nmgrid table.nm th{padding-left:.4rem;padding-right:.4rem}
@media (max-width:30rem){.nmgrid table.nm{font-size:.8rem}.nmgrid table.nm td,.nmgrid table.nm th{padding-left:.25rem;padding-right:.25rem}}
@media (min-width:56rem){.nmgrid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.nmgrid .wide{grid-column:1 / -1}}
/* three near-miss tables: two side by side, the per-batch table full width beneath (it is the widest) */
.cell .cap{margin:0 0 var(--s2)}

/* entries */
.tl{margin:var(--s3) 0 0;border-top:1px solid var(--rule)}
.entry{display:grid;grid-template-columns:1fr;gap:.1rem var(--s4);padding:var(--s4) 0;border-bottom:1px solid var(--line)}
@media (min-width:40rem){.entry{grid-template-columns:8.4rem minmax(0,1fr);grid-template-rows:auto 1fr}.entry .meta{grid-row:1 / span 2}}
.entry .meta{font-size:.86rem;color:var(--muted);line-height:1.4}
.doc.right h1{font-size:clamp(1.8rem,3.2vw,2.35rem)}
.entry h3{margin:0;font-size:1.06rem;line-height:1.35;font-weight:600}
.entry h3 a{color:var(--fg);text-decoration:none}
.entry h3 a:hover{color:var(--accent);text-decoration:underline}
.entry p{margin:.2rem 0 0;font-size:.97rem;max-width:44rem}
@media (min-width:69rem){.tl.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:4rem}
.tl.two .entry{grid-template-columns:7.4rem minmax(0,1fr)}}
.tag{display:block;font-variant:small-caps;letter-spacing:.05em;color:var(--accent)}
.entry.k-speed-up .tag,.entry.k-verification .tag,.entry.k-coverage .tag,.entry.k-milestone .tag{color:var(--blue)}
.month{font-variant:small-caps;letter-spacing:.1em;color:var(--muted);margin:var(--s6) 0 0;border-bottom:1px solid var(--rule);padding-bottom:.2rem;scroll-margin-top:var(--s4)}
.tl>.month:first-child{margin-top:var(--s2)}
.tl:has(>.month){border-top:0}
.more{margin:var(--s5) 0 0;font-variant:small-caps;letter-spacing:.06em}
.pager{display:grid;grid-template-columns:1fr;gap:var(--s3);margin-top:var(--s6);font-size:.93rem;border-top:1px solid var(--rule);padding-top:var(--s3)}
@media (min-width:44rem){.pager{grid-template-columns:1fr 1fr}.pager span:last-child{text-align:right}}

/* pages with a side rail */
.doc{display:grid;gap:var(--s5);grid-template-columns:minmax(0,1fr)}
@media (min-width:69rem){.doc{grid-template-columns:13.5rem minmax(0,1fr);column-gap:4rem}
.doc.right{grid-template-columns:minmax(0,1fr) 15rem}
.rail{position:sticky;top:var(--s5);align-self:start;max-height:calc(100vh - 3rem);overflow:auto}}
@media (max-width:68.99rem){.rail.wide-only{display:none}}
.rail{font-size:.9rem;border-top:2px solid var(--rule);padding-top:var(--s2)}
.rail h4{margin:0 0 var(--s2);font-variant:small-caps;letter-spacing:.09em;font-weight:600;color:var(--muted);font-size:.9rem}
.rail ol,.rail ul{list-style:none;margin:0 0 var(--s5);padding:0}
.rail li{padding:.28rem 0;border-bottom:1px solid var(--line);line-height:1.35}
.rail li a{text-decoration:none;color:var(--fg)}
.rail li a:hover{color:var(--accent);text-decoration:underline}
.rail .n{color:var(--accent);margin-right:.4rem;font-variant-numeric:tabular-nums lining-nums}
.rail dl{margin:0 0 var(--s5)}
.rail dt{font-variant:small-caps;letter-spacing:.06em;color:var(--muted)}
.rail dd{margin:0 0 var(--s3)}
.rail .count{font-size:1.9rem;font-weight:600;line-height:1.1;font-variant-numeric:lining-nums}
.crumb{margin:0 0 var(--s3)}
.cols2{display:grid;gap:0 var(--s6);grid-template-columns:minmax(0,1fr)}
@media (min-width:69rem){.cols2{grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:4rem}.cols2>.cell>h2{margin-top:var(--s5)}}

/* footer */
.foot{background:var(--bg);border-top:3px double var(--rule);font-size:.92rem}
.foot .cols{display:grid;gap:var(--s5);padding:var(--s6) 0 var(--s5)}
@media (min-width:44rem){.foot .cols{grid-template-columns:1fr 1fr}}
@media (min-width:69rem){.foot .cols{grid-template-columns:2.2fr 1fr 1fr 1fr;gap:var(--s6)}}
.foot h4{margin:0 0 var(--s2);font-variant:small-caps;letter-spacing:.09em;font-weight:600;font-size:.95rem}
.foot ul{list-style:none;margin:0;padding:0}
.foot li{margin:0 0 .3rem}
.foot a{color:var(--fg);text-decoration-color:var(--line)}
.foot a:hover{color:var(--accent);text-decoration-color:var(--accent)}
.foot .brand-name{font-size:1.25rem}
.foot p{color:var(--muted);margin:var(--s2) 0 0;max-width:30rem}
.foot .base{border-top:1px solid var(--line);padding:var(--s3) 0 var(--s5);display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--s2) var(--s5);color:var(--muted);font-size:.82rem}
.foot .base .dots b{color:var(--accent);font-weight:600}

@media (prefers-reduced-motion:reduce){*{animation:none!important;scroll-behavior:auto!important}}
@media print{
:root{--bg:#fff;--paper:#fff;--fg:#000;--muted:#444;--rule:#000;--line:#bbb;--soft:#fff;--accent:#7a1f2b;--blue:#1f3a5f}
#bg,nav.site,.mast-top,.skip,.foot .cols,.rail.wide-only{display:none!important}
body{background:#fff;font-size:10.5pt}
.mast,.foot{background:#fff}
main{padding:var(--s3) 0}
.sheet{border:0;padding:0;background:#fff;box-shadow:none}
.wrap{max-width:none;padding:0}
.hero,.dash,.nmgrid,.doc,.cols2,.tl.two{display:block}
.rail{position:static;max-height:none}
h2,h3{break-after:avoid}
tr,.entry,figure,.defn{break-inside:avoid}
.prose a[href^="http"]::after{content:" <" attr(href) ">";font-size:.8em;color:#444}
.tw{overflow:visible}}
.nw{white-space:nowrap}
"""

JS = """
(function(){
  var el=document.getElementById('live-n'); if(!el) return;
  var S=null, LIVE='https://api.github.com/repos/AgentsAlex/wieferich-hunt/contents/live.json?ref=live';
  function sup(t){ return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\\^(-?\\d+)/g,function(m,a){return '<sup>'+a.replace('-','\\u2212')+'</sup>';}).replace(/U_n/g,'U<sub>n</sub>'); }
  function xs(x){ var e=x.toExponential(2).split('e'); return '<span class="nw">'+e[0]+' \\u00d7 10<sup>'+String(parseInt(e[1],10)).replace('-','\\u2212')+'</sup></span>'; }
  function fmt(n){return Math.floor(n).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
  function q(n){return (n<0?'\\u2212':'')+fmt(Math.abs(n));}
  function ago(t){var d=Math.max(0,Date.now()/1000-t); if(d<90) return 'just now'; if(d<5400) return Math.round(d/60)+' min ago';
    if(d<129600) return Math.round(d/3600)+' h ago'; return Math.round(d/86400)+' days ago';}
  function rows(list,rank){ return (list||[]).map(function(r,i){ return '<tr><td>'+(rank?i+1:ago(r.t))+'</td><td>'+xs(r.x)+
    '</td><td class="num">'+q(r.q)+'</td>'+(rank?'<td>'+ago(r.t)+'</td>':'')+'<td>'+(r.m||'')+'</td></tr>'; }).join(''); }
  function big(n){ return n>=1e12?(n/1e12).toFixed(2)+' trillion':n>=1e9?(n/1e9).toFixed(2)+' billion':n>=1e6?(n/1e6).toFixed(1)+' million':fmt(n); }
  function nextLine(){ var n=document.getElementById('next'), l=document.getElementById('last'); if(!S) return; var now=Date.now()/1000;
    if(l&&S._last_unit) l.textContent=big(S._last_unit.primes)+', '+ago(S._last_unit.t);
    if(n&&S._next&&S._next.length){ var d=S._next[0]-now;
      n.textContent=d>90?'in about '+Math.round(d/60)+' min':d>-600?'any moment now':'overdue; may be paused'; } }
  function lab(t){ t=String(t); var m=t.search(/, | \\(/); if(m<0) return '<span>'+sup(t)+'</span>';
    var a=t.slice(0,m), b=t.slice(m).replace(/^, /,'').replace(/^ \\((.*)\\)$/,'$1'); return '<span>'+sup(a)+'</span><small>'+sup(b)+'</small>'; }
  var SP=document.getElementById('searches'), SL=SP&&SP.getAttribute('data-links')==='1', SU=SP?SP.getAttribute('data-up')||'':'';
  function srow(x){ var nm=sup(x.name); if(SL) nm='<a href="'+SU+'searches/'+x.id+'/">'+nm+'</a>';
    return '<tr><td><b>'+nm+'</b><span class="st st-'+x.state+'">'+x.state+'</span><br><span class="meta">'+sup(x.range||'')+'</span></td><td>'+sup(x.covered||'')+
      '</td><td>'+sup(x.pace_text||'')+(x.eta_text&&x.eta_text!==x.pace_text?'<br><span class="meta">'+sup(x.eta_text)+'</span>':'')+'</td><td>'+sup(x.found_text||'')+'</td></tr>'; }
  setInterval(nextLine,15000);
  var shown=0;
  function tick(){ if(!S||!S._primes) return;
    var dt=Math.min(Math.max(Date.now()/1000-S._epoch,0),300);
    var v=S._primes+(S._inflight||0)+(S._rate||0)*dt;
    if(v<shown && v>shown*0.97) v=shown;      /* never tick backwards for small corrections */
    shown=v; el.textContent=fmt(v); }
  function apply(s){ if(!s||!s._epoch||(S&&s._epoch<S._epoch)) return; S=s;
    var c=document.querySelectorAll('.stat b'), l=document.querySelectorAll('.stat td:first-child');
    (s.stats||[]).forEach(function(x,i){ if(c[i]) c[i].innerHTML=sup(x.value); if(l[i]) l[i].innerHTML=lab(x.label); });
    var u=document.getElementById('upd'); if(u) u.textContent=s.updated;
    var a=document.getElementById('nm-top'), b=document.getElementById('nm-recent');
    if(a) a.innerHTML=rows(s._top,true); if(b) b.innerHTML=rows(s._recent,false);
    var bt=document.getElementById('nm-batch'); if(bt&&s._batches) bt.innerHTML=s._batches.map(function(r){
      return '<tr><td>'+ago(r.t)+'</td><td>'+(r.primes/1e12).toFixed(2)+' trillion</td><td>'+(r.x?xs(r.x):'-')+
        '</td><td class="num">'+(r.q===null?'':q(r.q))+'</td><td>'+(r.m||'')+'</td></tr>'; }).join('');
    var r=document.getElementById('rate'); if(r) r.textContent=big(s._rate||0);
    var nr=document.getElementById('nrun'); if(nr&&s.searches&&s.searches.length) nr.textContent=s.searches.filter(function(x){return x.state==='running';}).length+' of '+s.searches.length;
    nextLine();
    if(SP&&s.searches&&s.searches.length) SP.innerHTML=s.searches.map(srow).join('');
    else if(SP&&s._searches) SP.innerHTML=s._searches.map(function(x){
      return '<tr><td><b>'+sup(x.name)+'</b><br><span class="meta">'+sup(x.where)+'</span></td><td>'+sup(x.done)+'</td><td>'+sup(x.pace)+(x.eta?'<br><span class="meta">'+sup(x.eta)+'</span>':'')+'</td><td>'+sup(x.found)+'</td></tr>'; }).join('');
    tick(); }
  function load(){ fetch('https://raw.githubusercontent.com/AgentsAlex/wieferich-hunt/live/live.json?t='+Date.now(),{cache:'no-store'})
      .then(function(r){ if(!r.ok) throw 0; return r.json(); })
      .catch(function(){ return fetch(LIVE,{headers:{Accept:'application/vnd.github.raw+json'},cache:'no-store'}).then(function(r){ if(!r.ok) throw 0; return r.json(); }); })
      .catch(function(){ return fetch('status.json?t='+Date.now()).then(function(r){return r.json();}); })
      .then(apply).catch(function(){}); }
  load(); setInterval(load,30000); setInterval(tick,90);
})();
"""


def esc(s):
    return html.escape(str(s), quote=True)


def sup(t):
    """Escape, then show exponents written with ^ as superscripts (2^64, 10^-14)."""
    t = re.sub(r"\^(-?\d+)", lambda m: "<sup>%s</sup>" % m.group(1).replace("-", "\u2212"), esc(t))
    t = re.sub(r"(\d(?:\.\d+)?) × (10<sup>[^<]*</sup>)", r'<span class="nw">\1 × \2</span>', t)
    return t.replace("U_n", "U<sub>n</sub>")


def xsci(x):
    """A closeness such as 3.86e-14 as 3.86 × 10^-14 (HTML)."""
    m, e = ("%.2e" % x).split("e")
    return '<span class="nw">%s × 10<sup>%s</sup></span>' % (m, str(int(e)).replace("-", "\u2212"))


def uni_exp(t):
    """Plain-text exponents for <title>: 2^64 -> 2⁶⁴."""
    tr = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    return re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(tr), t)


def md_inline(s, up=""):
    """Escape, then allow [text](url), **bold**, *italic* and `code`. Relative links get the page prefix."""
    s = sup(s)
    codes = []
    s = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or "\x00%d\x00" % (len(codes) - 1), s)

    def link(m):
        href = m.group(2)
        if not re.match(r"(https?:|mailto:|#|/)", href):
            href = up + href
        return '<a href="%s">%s</a>' % (href, m.group(1))
    s = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:)[^)\s]+|[A-Za-z0-9_.#/-]+)\)", link, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![*\w])\*([^*\s][^*]*)\*(?![*\w])", r"<i>\1</i>", s)
    s = re.sub("\x00(\\d+)\x00", lambda m: "<code>%s</code>" % codes[int(m.group(1))], s)
    return s


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "s"


def md_render(text, up=""):
    """Small markdown subset: # ## ### headings, paragraphs, - and 1. lists, ``` fences.
    Returns (html, [(id, h2 text)])."""
    lines = text.replace("\r", "").split("\n")
    out, toc, para, items, kind = [], [], [], [], None
    used = set()

    def flush():
        nonlocal para, items, kind
        if para:
            out.append("<p>%s</p>" % md_inline(" ".join(para), up))
            para = []
        if items:
            out.append("<%s>%s</%s>" % (kind, "".join("<li>%s</li>" % md_inline(" ".join(it), up) for it in items), kind))
            items, kind = [], None

    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if s.startswith("```"):
            flush()
            j, code = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                code.append(lines[j])
                j += 1
            out.append("<pre><code>%s</code></pre>" % esc("\n".join(code)))
            i = j + 1
            continue
        m = re.match(r"(#{1,3}) +(.*)", s)
        ml = re.match(r"[-*] +(.*)", s)
        mo = re.match(r"\d+[.)] +(.*)", s)
        if m:
            flush()
            lv, t = len(m.group(1)), m.group(2).strip()
            if lv == 1:
                out.append("<h1>%s</h1>" % md_inline(t, up))
            else:
                sid = slug(t)
                while sid in used:
                    sid += "-2"
                used.add(sid)
                if lv == 2:
                    toc.append((sid, t))
                out.append('<h%d id="%s">%s</h%d>' % (lv, sid, md_inline(t, up), lv))
        elif ml or mo:
            k = "ul" if ml else "ol"
            if para or (kind and kind != k):
                flush()
            kind = k
            items.append([(ml or mo).group(1)])
        elif not s:
            flush()
        elif items and raw[:1] in " \t":
            items[-1].append(s)
        else:
            if items:
                flush()
            para.append(s)
        i += 1
    flush()
    return "".join(out), toc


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
    out = ['<svg viewBox="0 0 %d 90" role="img" aria-label="Scale of closeness. Our closest near miss is at %.1e. '
           'A true hit is exactly zero, below the smallest non-zero value of about 5e-20.">' % (W, x),
           '<line class="ax" x1="%d" y1="40" x2="%d" y2="40"/>' % (L, R),
           '<line class="bar" x1="%d" y1="40" x2="%.1f" y2="40"/>' % (L, px(v))]
    for t in range(0, 20, 6):
        out.append('<line class="tk" x1="%.1f" y1="35" x2="%.1f" y2="45"/><text x="%.1f" y="62" text-anchor="middle">%s</text>'
                   % (px(t), px(t), px(t), "1" if t == 0 else "10⁻" + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] for c in str(t))))
    out.append('<circle class="us" cx="%.1f" cy="40" r="6"/><text class="ust" x="%.1f" y="24" text-anchor="%s">closest so far</text>'
               % (px(v), px(v), "end" if px(v) > R - 50 else "middle"))
    out.append('<circle class="hit" cx="%d" cy="40" r="5"/><text class="hitt" x="%d" y="82" text-anchor="end">a hit: exactly 0</text>'
               % (R, R + 4))
    out.append("</svg>")
    return "".join(out)


def nm_rows(lst, rank):
    out = []
    for i, r in enumerate(lst or []):
        when = datetime.fromtimestamp(r["t"]).strftime("%-d %b %H:%M")
        qq = ("−" if r["q"] < 0 else "") + "{:,}".format(abs(r["q"]))
        out.append("<tr><td>%s</td><td>%s</td><td class=\"num\">%s</td>%s<td>%s</td></tr>"
                   % (i + 1 if rank else when, xsci(r["x"]), qq, ("<td>%s</td>" % when) if rank else "", esc(r.get("m") or "")))
    return "".join(out)


def stat_label(t):
    """Split a status label into a short main label and a small secondary line."""
    t = str(t)
    m = re.search(r", | \(", t)
    if not m:
        return "<span>%s</span>" % sup(t)
    a, b = t[:m.start()], t[m.start():]
    b = re.sub(r"^, ", "", b)
    b = re.sub(r"^ \((.*)\)$", r"\1", b)
    return "<span>%s</span><small>%s</small>" % (sup(a), sup(b))


def search_rows_new(lst, up=""):
    out = []
    for x in lst:
        nm = sup(x.get("name", ""))
        if HAS_SRCH:
            nm = '<a href="%ssearches/%s/">%s</a>' % (up, esc(x["id"]), nm)
        eta = x.get("eta_text") or ""
        out.append('<tr><td><b>%s</b><span class="st st-%s">%s</span><br><span class="meta">%s</span></td><td>%s</td><td>%s%s</td><td>%s</td></tr>'
                   % (nm, esc(x.get("state", "")), esc(x.get("state", "")), sup(x.get("range", "")), sup(x.get("covered", "")),
                      sup(x.get("pace_text", "")), ('<br><span class="meta">%s</span>' % sup(eta)) if eta and eta != x.get("pace_text") else "",
                      sup(x.get("found_text", ""))))
    return "".join(out)


def search_rows(lst, up="", status=None):
    if status and status.get("searches"):
        return search_rows_new(status["searches"], up)
    return "".join("<tr><td><b>%s</b><br><span class=\"meta\">%s</span></td><td>%s</td><td>%s%s</td><td>%s</td></tr>"
                   % (sup(x["name"]), sup(x["where"]), sup(x["done"]), sup(x["pace"]),
                      ("<br><span class=\"meta\">%s</span>" % sup(x["eta"])) if x.get("eta") else "", sup(x["found"]))
                   for x in lst or [])


def batch_rows(lst):
    out = []
    for r in lst or []:
        when = datetime.fromtimestamp(r["t"]).strftime("%-d %b %H:%M")
        qq = "" if r["q"] is None else ("−" if r["q"] < 0 else "") + "{:,}".format(abs(r["q"]))
        out.append("<tr><td>%s</td><td>%.2f trillion</td><td>%s</td><td class=\"num\">%s</td><td>%s</td></tr>"
                   % (when, r["primes"] / 1e12, xsci(r["x"]) if r["x"] else "-", qq, esc(r.get("m") or "")))
    return "".join(out)


DESC = "A computational search for the third Wieferich prime, a prime p with 2^(p-1) = 1 (mod p^2), and a log of everything found along the way."
FAVICON = ("data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect width='32' height='32' rx='3' fill='%23fbfaf5'/%3E"
           "%3Crect x='.5' y='.5' width='31' height='31' rx='3' fill='none' stroke='%231a1a1a'/%3E"
           "%3Ctext x='4' y='24' font-family='Georgia,serif' font-style='italic' font-size='21' fill='%231a1a1a'%3Ep%3C/text%3E"
           "%3Ctext x='17' y='14' font-family='Georgia,serif' font-size='12' fill='%237a1f2b'%3E2%3C/text%3E"
           "%3Ccircle cx='24' cy='25' r='2.2' fill='%237a1f2b'/%3E%3C/svg%3E")
HAS_JOIN = False      # set in main()
HAS_BG = False
HAS_SRCH = False


def table(head, body_id, rows, cls="nm"):
    """A ruled table inside a horizontally scrollable wrapper."""
    th = "".join('<th%s>%s</th>' % (' class="num"' if h.startswith("=") else "", h.lstrip("=")) for h in head)
    return ('<div class="tw"><table class="%s"><thead><tr>%s</tr></thead><tbody%s>%s</tbody></table></div>'
            % (cls, th, (' id="%s"' % body_id) if body_id else "", rows))


SEARCH_HEAD = ["search", "covered", "pace", "found"]
HAS_BATCH = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batches.json"))


def page(path, title, body, active="", script="", desc=DESC):
    up = "../" * path.count("/")
    nav = [("", "Home", "home"), ("discoveries/", "Discoveries", "disc"), ("primes/", "New primes", "pr")]
    if HAS_SRCH:
        nav.append(("searches/", "Searches", "srch"))
    if HAS_BATCH:
        nav.append(("batches/", "Batches", "bat"))
    nav += [("coverage/", "Coverage", "cov"), ("about/", "How it works", "about")]
    if HAS_JOIN:
        nav.append(("join/", "Join", "join"))
    links = "".join('<a href="%s"%s>%s</a>' % ((up + href) or "./", ' class="on" aria-current="page"' if key == active else "", name)
                    for href, name, key in nav)
    flinks = "".join('<li><a href="%s">%s</a></li>' % ((up + href) or "./", name) for href, name, key in nav)
    data = ['<li><a href="%sfeed.xml">Atom feed</a></li>' % up, '<li><a href="%sstatus.json">Current numbers (JSON)</a></li>' % up]
    if HAS_JOIN and os.path.exists(os.path.join(ROOT, "join.txt")):
        data.append('<li><a href="%sjoin.txt">Join instructions (text)</a></li>' % up)
    data.append('<li><a href="%s">Source repository</a></li>' % esc(REPO_URL))
    now = datetime.now(timezone.utc).strftime("%-d %B %Y, %H:%M")
    title = uni_exp(title)
    full_title = title if title == TITLE else title + " · " + TITLE
    doc = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#fbfaf5" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#14161a" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/svg+xml" href="{fav}">
<link rel="stylesheet" href="{up}style.css">
<link rel="alternate" type="application/atom+xml" title="Discoveries" href="{up}feed.xml">
{bg}</head><body>
<a class="skip" href="#main">Skip to content</a>
<canvas id="bg" aria-hidden="true"></canvas>
<header class="mast"><div class="wrap">
<div class="mast-top"><span>A computational search in number theory</span><span class="r">Known Wieferich primes: 1093 <span class="dots">&middot;</span> 3511 <span class="dots">&middot;</span> ?</span></div>
<div class="mast-main"><a class="brand" href="{home}"><span class="brand-name">The Wieferich Hunt</span>
<span class="tagline">In search of a prime <i>p</i> with 2<sup><i>p</i>&minus;1</sup> &equiv; 1 (mod <i>p</i><sup>2</sup>)</span></a>
<nav class="site" aria-label="Main">{links}</nav></div>
</div></header>
<main id="main"><div class="wrap"><div class="sheet">{body}</div></div></main>
<footer class="foot"><div class="wrap">
<div class="cols">
<div><a class="brand" href="{home}"><span class="brand-name">The Wieferich Hunt</span></a>
<p>A public log of a search for the third Wieferich prime beyond 2<sup>64</sup>: coverage, near misses, and new primes of related kinds. New primes are listed by count, date and rough size until they have been reported.</p></div>
<div><h4>Pages</h4><ul>{flinks}</ul></div>
<div><h4>Data</h4><ul>{data}</ul></div>
<div><h4>Reading</h4><ul><li><a href="https://en.wikipedia.org/wiki/Wieferich_prime">Wieferich prime</a></li>
<li><a href="https://en.wikipedia.org/wiki/Fermat_quotient">Fermat quotient</a></li>
<li><a href="https://en.wikipedia.org/wiki/Wall%E2%80%93Sun%E2%80%93Sun_prime">Wall&ndash;Sun&ndash;Sun prime</a></li>
<li><a href="https://oeis.org/A001220">OEIS A001220</a></li></ul></div>
</div>
<div class="base"><span>Built automatically from <a href="{repo}">the repository</a>. Last build: {now} UTC.</span>
<span class="dots">2<sup>1092</sup> &equiv; 1 (mod 1093<sup>2</sup>) <b>&middot;</b> 2<sup>3510</sup> &equiv; 1 (mod 3511<sup>2</sup>)</span></div>
</div></footer>
{script}</body></html>
""".format(title=esc(full_title), desc=esc(desc), site=TITLE, fav=FAVICON, up=up,
           bg=('<script src="%sassets/bg.js" defer></script>\n' % up) if HAS_BG else "",
           home=up or "./", links=links, body=body, flinks=flinks, data="".join(data), repo=esc(REPO_URL), now=now,
           script=("<script>%s</script>\n" % script) if script else "")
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
               sup(e["title"]), md_inline(e["summary"], up)))


def toc_rail(toc, title="Contents", extra=""):
    if not toc:
        return ""
    return ('<aside class="rail" aria-label="%s"><h4>%s</h4><ol>%s</ol>%s</aside>'
            % (title, title, "".join('<li><a href="#%s"><span class="n">&sect;%d</span>%s</a></li>' % (i, n + 1, md_inline(t))
                                     for n, (i, t) in enumerate(toc)), extra))


def doc_page(src, path, title, key, desc=DESC):
    with open(os.path.join(ROOT, src), encoding="utf-8") as f:
        body, toc = md_render(f.read(), "../")
    h1 = ""
    m = re.match(r"<h1>.*?</h1>", body)
    if m:
        h1, body = m.group(0), body[m.end():]
    page(path, title, '%s<div class="doc">%s<article class="prose">%s</article></div>' % (h1, toc_rail(toc), body), key, desc=desc)


def main():
    global HAS_JOIN, HAS_BG
    with open(os.path.join(ROOT, "discoveries.json"), encoding="utf-8") as f:
        entries = json.load(f)
    with open(os.path.join(ROOT, "status.json"), encoding="utf-8") as f:
        status = json.load(f)
    HAS_JOIN = os.path.exists(os.path.join(ROOT, "join.md"))
    HAS_BG = os.path.exists(os.path.join(ROOT, "assets", "bg.js"))
    global HAS_SRCH
    ps = None
    if os.path.exists(os.path.join(ROOT, "pages_search.py")):
        try:
            import importlib
            import sys
            sys.path.insert(0, ROOT)
            ps = importlib.import_module("pages_search")
            HAS_SRCH = hasattr(ps, "build")
        except Exception as ex:
            print("warning: pages_search.py did not import (%s); building without search pages" % ex)
            ps, HAS_SRCH = None, False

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
    css = CSS
    if HAS_SRCH:
        try:
            ps.build(status, {"page": page, "esc": esc, "sup": sup, "md_inline": md_inline, "table": table, "OUT": OUT})
            if hasattr(ps, "css"):
                css += "\n" + ps.css()
        except Exception as ex:
            print("warning: pages_search.build failed (%s); building without search pages" % ex)
            HAS_SRCH = False
            shutil.rmtree(os.path.join(OUT, "searches"), ignore_errors=True)
    with open(os.path.join(OUT, "style.css"), "w", encoding="utf-8") as f:
        f.write(css)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    shutil.copy(os.path.join(ROOT, "status.json"), os.path.join(OUT, "status.json"))
    if os.path.isdir(os.path.join(ROOT, "assets")):
        shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    if HAS_JOIN and os.path.exists(os.path.join(ROOT, "join.txt")):
        shutil.copy(os.path.join(ROOT, "join.txt"), os.path.join(OUT, "join.txt"))

    # ---- home
    stats = "".join('<tr class="stat"><td>%s</td><td><b>%s</b></td></tr>' % (stat_label(s["label"]), sup(s["value"]))
                    for s in status.get("stats", []))
    primes = status.get("_primes")
    live = ""
    if primes:
        rate = float(status.get("_rate", 0) or 0)
        lu = status.get("_last_unit") or {}
        srs = status.get("searches") or []
        live = ('<section class="live" aria-label="Live count"><div class="k">Primes above 2<sup>64</sup> tested</div>'
                '<div class="n" id="live-n">{n:,}</div>'
                '<dl class="facts"><div><dt><span class="dotlive"></span>Current pace</dt><dd><span id="rate">{rate}</span> per second</dd></div>'
                '<div><dt>Last batch checked</dt><dd id="last">{last}</dd></div>'
                '<div><dt>Next batch expected</dt><dd id="next">soon</dd></div>'
                '<div><dt>Searches running</dt><dd id="nrun">{nrun}</dd></div></dl>'
                '<p class="l">The count is every checked result plus an estimate of the batch each contributor is working on now, '
                'at its measured pace; the estimate is replaced by the exact count as each batch is checked.</p></section>').format(
                    n=primes + int(status.get('_inflight', 0)),
                    rate=("%.2f billion" % (rate / 1e9)) if rate >= 1e9 else "{:,}".format(int(rate)),
                    last=("%.2f trillion" % (lu["primes"] / 1e12)) if lu.get("primes") else "&ndash;",
                    nrun=("%d of %d" % (sum(1 for x in srs if x.get("state") == "running"), len(srs))) if srs else "1")
    nm = status.get("_best_nm")
    gauge = ""
    if nm:
        gauge = ('<div class="cell a-closest"><h2 id="closest">Closest approach</h2><p>Each prime gets a score between 0 and 1. '
                 'A Wieferich prime scores exactly 0. With this many primes tested, chance alone should produce a score about '
                 'this small, so a near miss is a sign the search is working, not a sign that a hit is near.</p>'
                 '<figure class="gauge">%s%s</figure></div>'
                 % (gauge_svg(nm), ('<figcaption><b>Figure 2.</b> Closeness |<i>q</i>|/<i>p</i> on a logarithmic scale. Closest '
                                    'so far: Fermat quotient {:,} on a prime near 1.8 × 10<sup>19</sup>.</figcaption>'
                                    .format(status["_best_q"]) if status.get("_best_q") else "")))
    note = ('<div class="note">%s</div>' % md_inline(status["note"])) if status.get("note") else ""
    home = """<div class="hero"><div>
<p class="eyebrow">A computational search &middot; begun 30 November 2026</p>
<h1>{headline}</h1>
<div class="lead">{intro}</div>
<div class="defn"><b>Definition.</b> A prime <i>p</i> is a <i>Wieferich prime</i> if
<div class="eq">2<sup><span>&thinsp;</span>p<span>&minus;1</span></sup> <span>&equiv; 1 &nbsp;(mod </span>p<sup><span>2</span></sup><span>).</span></div>
Equivalently, its Fermat quotient <i>q<sub>p</sub></i>(2) = (2<sup><i>p</i>&minus;1</sup> &minus; 1)/<i>p</i> is divisible by <i>p</i>.</div>
</div>
<figure class="fig">{spiral}<figcaption><b>Figure 1.</b> The integers 1 to 3721 on an Ulam spiral, primes marked. Exactly two of
them, 1093 and 3511, are Wieferich primes. A third, if one exists, exceeds 2<sup>64</sup>.</figcaption></figure></div>
{live}
<div class="dash">
<div class="cell a-status"><h2 id="status">Status</h2>
<p class="meta">Status as of <span id="upd">{upd}</span>. This page refreshes its numbers by itself.</p>
<div class="tw"><table class="stats"><tbody>{stats}</tbody></table></div>{note}</div>
{gauge}
<div class="cell a-searches"><h2 id="searches-h">Searches</h2>
{searches}</div>
</div>
<h2 id="near">Near misses</h2>
<p class="prose">Every prime gets a Fermat quotient; a Wieferich prime&rsquo;s is exactly 0. These are the smallest seen so far,
the most recent close calls, and the nearest miss in each batch of results. &ldquo;Closeness&rdquo; is the quotient&rsquo;s size relative to the prime.</p>
<div class="nmgrid">
<div class="cell"><h3>Ten closest so far</h3><p class="cap">Table 1. Ranked by closeness.</p>{top}</div>
<div class="cell"><h3>Latest close calls</h3><p class="cap">Table 2. Quotient within 15,000,000.</p>{recent}</div>
<div class="cell wide"><h3>Closest in each batch</h3><p class="cap">Table 3. Nearest miss in each of the latest ten batches of the base-2 search. Batches from every search, and what each contained, are on the <a href="batches/">Batches</a> page.</p>{batch}</div>
</div>
<p><a href="near-misses/">All near misses: the closest 100, the latest 100 close calls and every batch →</a></p>
<p class="meta">Refreshes about once a minute. Results appear here after they have been checked.</p>
<h2 id="recent">Recent discoveries</h2>
<div class="tl two">{cards}</div>
<p class="more"><a href="discoveries/">All {ndisc} discoveries &rarr;</a> &nbsp;&middot;&nbsp; <a href="coverage/">Coverage log &rarr;</a>{joinlink}</p>
""".format(headline=esc(status.get("headline", TITLE)), intro=paragraphs(status.get("intro", "")), spiral=spiral_svg(),
           live=live, upd=esc(status.get("updated", "")), stats=stats, note=note, gauge=gauge,
           searches=table(SEARCH_HEAD, "searches", search_rows(status.get("_searches"), "", status), "nm srch").replace(
               '<tbody id="searches"', '<tbody id="searches" data-links="%d"' % (1 if HAS_SRCH else 0), 1),
           top=table(["#", "closeness", "=quotient", "found", "from"], "nm-top", nm_rows(status.get("_top"), True), "nm rank"),
           recent=table(["when", "closeness", "=quotient", "from"], "nm-recent", nm_rows(status.get("_recent"), False)),
           batch=table(["checked", "primes", "closeness", "=quotient", "from"], "nm-batch", batch_rows(status.get("_batches"))),
           cards="".join(entry_card(e, "") for e in disc[:6]), ndisc=len(disc),
           joinlink=' &nbsp;&middot;&nbsp; <a href="join/">Join the hunt &rarr;</a>' if HAS_JOIN else "")
    page("index.html", TITLE, home, "home", JS)

    # ---- all near misses: the long tables (closest 100, latest 100 close calls, every batch up to 1000)
    try:
        with open(os.path.join(ROOT, "nearmiss.json"), encoding="utf-8") as f:
            NM = json.load(f)
    except (OSError, ValueError):
        NM = None
    if NM:
        shutil.copy(os.path.join(ROOT, "nearmiss.json"), os.path.join(OUT, "nearmiss.json"))
        nmjs = """
(function(){
  function fmt(n){return Math.floor(n).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
  function q(n){return n===null||n===undefined?'':(n<0?'\\u2212':'')+fmt(Math.abs(n));}
  function xs(x){ if(!x) return '-'; var e=x.toExponential(2).split('e'); return '<span class="nw">'+e[0]+' \\u00d7 10<sup>'+String(parseInt(e[1],10)).replace('-','\\u2212')+'</sup></span>'; }
  function ago(t){var d=Math.max(0,Date.now()/1000-t); if(d<90) return 'just now'; if(d<5400) return Math.round(d/60)+' min ago';
    if(d<129600) return Math.round(d/3600)+' h ago'; return Math.round(d/86400)+' days ago';}
  var D=null;
  function draw(){ if(!D) return; var a=document.getElementById('all-top'),b=document.getElementById('all-recent'),c=document.getElementById('all-batch'),n=document.getElementById('all-n');
    if(a) a.innerHTML=(D.top||[]).map(function(r,i){return '<tr><td>'+(i+1)+'</td><td>'+xs(r.x)+'</td><td class="num">'+q(r.q)+'</td><td>'+ago(r.t)+'</td><td>'+(r.m||'')+'</td></tr>';}).join('');
    if(b) b.innerHTML=(D.recent||[]).map(function(r){return '<tr><td>'+ago(r.t)+'</td><td>'+xs(r.x)+'</td><td class="num">'+q(r.q)+'</td><td>'+(r.m||'')+'</td></tr>';}).join('');
    if(c) c.innerHTML=(D.batches||[]).map(function(r,i){return '<tr><td>'+((D.batch_count||D.batches.length)-i)+'</td><td>'+ago(r.t)+'</td><td>'+(r.primes/1e12).toFixed(2)+' trillion</td><td>'+xs(r.x)+'</td><td class="num">'+q(r.q)+'</td><td>'+(r.m||'')+'</td></tr>';}).join('');
    if(n) n.textContent=fmt(D.batch_count||0); }
  function load(){ fetch('https://raw.githubusercontent.com/AgentsAlex/wieferich-hunt/live/nearmiss.json?t='+Date.now())
      .then(function(r){ if(!r.ok) throw 0; return r.json(); })
      .catch(function(){ return fetch('../nearmiss.json?t='+Date.now()).then(function(r){return r.json();}); })
      .then(function(d){ if(d&&(!D||d.epoch>=D.epoch)){ D=d; draw(); } }).catch(function(){}); }
  load(); setInterval(load,120000); setInterval(draw,30000);
})();
"""
        nb = NM.get("batch_count", len(NM.get("batches", [])))
        brows = "".join("<tr><td>%d</td><td>%s</td><td>%.2f trillion</td><td>%s</td><td class=\"num\">%s</td><td>%s</td></tr>"
                        % (nb - i, datetime.fromtimestamp(r["t"], timezone.utc).strftime("%-d %b %H:%M UTC"), r["primes"] / 1e12,
                           xsci(r["x"]) if r["x"] else "-",
                           "" if r["q"] is None else ("−" if r["q"] < 0 else "") + "{:,}".format(abs(r["q"])), esc(r.get("m") or ""))
                        for i, r in enumerate(NM.get("batches", [])))
        allnm = """<p class="crumb"><a href="../">Home</a> / Near misses</p>
<h1>All near misses</h1>
<p class="lead">The long versions of the three near-miss tables for the base-2 search: the hundred closest approaches so far,
the latest hundred close calls, and the nearest miss in every batch of results.</p>
<p class="meta">A Wieferich prime has Fermat quotient exactly 0. &ldquo;Closeness&rdquo; is the size of the quotient relative
to the prime. These lists refresh by themselves every couple of minutes.</p>
<h2 id="closest">The hundred closest so far</h2>
<p class="cap">Table 1. Ranked by closeness.</p>%s
<h2 id="calls">Latest close calls</h2>
<p class="cap">Table 2. The most recent hundred with quotient within 15,000,000, newest first.</p>%s
<h2 id="batches">Closest in each batch</h2>
<p class="cap">Table 3. Every batch checked so far (<span id="all-n">%s</span>), newest first, up to the latest thousand.</p>%s
""" % (table(["#", "closeness", "=quotient", "found", "from"], "all-top", nm_rows(NM.get("top"), True), "nm rank"),
       table(["when", "closeness", "=quotient", "from"], "all-recent", nm_rows(NM.get("recent"), False)),
       "{:,}".format(nb),
       table(["batch", "checked", "primes", "closeness", "=quotient", "from"], "all-batch", brows))
        page("near-misses/index.html", "All near misses", allnm, "home", nmjs,
             desc="The hundred closest approaches to a third Wieferich prime, the latest close calls, and the nearest miss in every batch.")

    # ---- batches: every batch of results from every search, what it contained and what it did not
    try:
        with open(os.path.join(ROOT, "batches.json"), encoding="utf-8") as f:
            BT = json.load(f)
    except (OSError, ValueError):
        BT = None
    if BT:
        shutil.copy(os.path.join(ROOT, "batches.json"), os.path.join(OUT, "batches.json"))
        KIND = {"wieferich2": ("a Wieferich prime", "Wieferich prime"),
                "allbases": ("a new generalised Wieferich prime", "new generalised Wieferich prime"),
                "lucas-q1": ("a new prime of this kind", "new prime"), "lucas-41": ("a new prime of this kind", "new prime")}
        DEF = ("a new k-Wall-Sun-Sun prime", "new k-Wall-Sun-Sun prime")
        names = BT.get("names", {})

        def qtxt(v):
            return "" if v is None else ("\u2212" if v < 0 else "") + "{:,}".format(abs(v))

        def brow(r):
            no, one = KIND.get(r["s"], DEF)
            h = int(r.get("hits") or 0)
            got = ('<b class="bt-hit">%d %s%s</b>' % (h, one, "" if h == 1 else "s")) if h else "near misses only"
            return ('<tr data-s="%s"><td>%s</td><td>%s</td><td><a href="../searches/%s/">%s</a></td><td>%s</td><td class="num">%s</td>'
                    '<td>%s</td><td>%s</td><td class="num">%s</td></tr>'
                    % (esc(r["s"]), datetime.fromtimestamp(r["t"], timezone.utc).strftime("%-d %b %H:%M UTC"), esc(r.get("m") or ""), esc(r["s"]),
                       sup(names.get(r["s"], r["s"])), sup(r.get("r", "")), "{:,}".format(int(r["primes"])), got,
                       "&ndash;" if h else no, qtxt(r.get("q"))))

        day = [r for r in BT["batches"] if BT["epoch"] - r["t"] < 86400]
        machs = [m for m in BT.get("machines", []) if isinstance(m, dict) and m.get("name")]

        def mrow(m):
            return ('<tr><td><b>%s</b></td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td><td class="num">%s</td>'
                    '<td class="num">%s</td><td>%s</td></tr>'
                    % (esc(m["name"]), "{:,}".format(int(m.get("batches") or 0)) if m.get("batches") else "&ndash;",
                       "{:,}".format(int(m.get("primes") or 0) + int(m.get("early") or 0)),
                       "{:,}".format(int(m.get("finds") or 0)) if m.get("batches") else "&ndash;",
                       qtxt(m.get("q")) or "&ndash;", xsci(m["x"]) if m.get("x") else "&ndash;",
                       datetime.fromtimestamp(m["t"], timezone.utc).strftime("%-d %b %H:%M UTC") if m.get("t") else ""))

        mchips = '<button type="button" class="bt-chip bt-m on" data-m="">All contributors</button>' + "".join(
            '<button type="button" class="bt-chip bt-m" data-m="%s">%s</button>' % (esc(m["name"]), esc(m["name"]))
            for m in machs if m.get("batches"))
        chips = '<button type="button" class="bt-chip bt-s on" data-s="">All searches</button>' + "".join(
            '<button type="button" class="bt-chip bt-s" data-s="%s">%s</button>' % (esc(k), sup(v)) for k, v in names.items()
            if any(r["s"] == k for r in BT["batches"]))
        btjs = """
(function(){
  var KIND=%s, DEF=%s, D=null, F='', FM='';
  function fmt(n){return Math.floor(n).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g,',');}
  function q(n){return n===null||n===undefined?'':(n<0?'\\u2212':'')+fmt(Math.abs(n));}
  function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');}
  function sup(t){return esc(t).replace(/\\^(-?\\d+)/g,function(m,a){return '<sup>'+a.replace('-','\\u2212')+'</sup>';}).replace('U_n','U<sub>n</sub>');}
  function ago(t){var d=Math.max(0,Date.now()/1000-t); if(d<90) return 'just now'; if(d<5400) return Math.round(d/60)+' min ago';
    if(d<129600) return Math.round(d/3600)+' h ago'; return Math.round(d/86400)+' days ago';}
  function xs(x){ if(!x) return '\u2013'; var e=x.toExponential(2).split('e'); return '<span class="nw">'+e[0]+' \u00d7 10<sup>'+String(parseInt(e[1],10)).replace('-','\u2212')+'</sup></span>'; }
  function draw(){ if(!D) return; var tb=document.getElementById('bt-rows'); if(!tb) return;
    var mt=document.getElementById('bt-mach'); if(mt&&D.machines) mt.innerHTML=D.machines.map(function(m){
      return '<tr><td><b>'+esc(m.name)+'</b></td><td class="num">'+(m.batches?fmt(m.batches):'\u2013')+'</td><td class="num">'+fmt((m.primes||0)+(m.early||0))+
        '</td><td class="num">'+(m.batches?fmt(m.finds||0):'\u2013')+'</td><td class="num">'+(q(m.q)||'\u2013')+'</td><td class="num">'+xs(m.x)+'</td><td>'+(m.t?ago(m.t):'')+'</td></tr>';}).join('');
    var rows=(D.batches||[]).filter(function(r){return (!F||r.s===F)&&(!FM||r.m===FM);});
    tb.innerHTML=rows.map(function(r){ var k=KIND[r.s]||DEF, h=r.hits||0;
      return '<tr><td>'+ago(r.t)+'</td><td>'+esc(r.m||'')+'</td><td><a href="../searches/'+esc(r.s)+'/">'+sup((D.names||{})[r.s]||r.s)+'</a></td><td>'+sup(r.r||'')+'</td><td class="num">'+fmt(r.primes)+'</td><td>'+
        (h?'<b class="bt-hit">'+h+' '+k[1]+(h==1?'':'s')+'</b>':'near misses only')+'</td><td>'+(h?'\\u2013':k[0])+'</td><td class="num">'+q(r.q)+'</td></tr>';}).join('');
    var now=D.epoch, day=(D.batches||[]).filter(function(r){return now-r.t<86400;});
    var set=function(id,v){var e=document.getElementById(id); if(e) e.textContent=v;};
    set('bt-n',fmt(D.count||0)); set('bt-day',fmt(day.length));
    set('bt-primes',fmt(day.reduce(function(a,r){return a+r.primes;},0)));
    set('bt-finds',fmt(day.reduce(function(a,r){return a+(r.hits||0);},0)));
    set('bt-shown',fmt(rows.length)); }
  function group(sel,attr,set){ var c=document.querySelectorAll(sel);
    for(var i=0;i<c.length;i++) c[i].addEventListener('click',function(){ set(this.getAttribute(attr));
      for(var j=0;j<c.length;j++) c[j].classList.toggle('on',c[j]===this); draw(); }); }
  group('.bt-s','data-s',function(v){F=v;}); group('.bt-m','data-m',function(v){FM=v;});
  function load(){ fetch('https://raw.githubusercontent.com/AgentsAlex/wieferich-hunt/live/batches.json?t='+Date.now(),{cache:'no-store'})
      .then(function(r){ if(!r.ok) throw 0; return r.json(); })
      .catch(function(){ return fetch('../batches.json?t='+Date.now()).then(function(r){return r.json();}); })
      .then(function(d){ if(d&&(!D||d.epoch>=D.epoch)){ D=d; draw(); } }).catch(function(){}); }
  load(); setInterval(load,30000); setInterval(draw,30000);
})();
""" % (json.dumps(KIND), json.dumps(DEF))
        bt_css = """<style>.bt-chips{display:flex;flex-wrap:wrap;gap:.4rem;margin:var(--s3) 0 var(--s4)}
.bt-chip{font:inherit;font-size:.82rem;padding:.2rem .6rem;border:1px solid var(--line);background:var(--paper);color:var(--fg);border-radius:2px;cursor:pointer}
.bt-chip:hover{border-color:var(--accent)}.bt-chip.on{background:var(--blue);border-color:var(--blue);color:var(--paper)}
.bt-hit{color:var(--ok)}</style>
"""
        bat = """<h1>Batches</h1>
<div class="hero"><div><p class="lead">Every batch of results, from every search, as it is checked: what it covered, what it contained,
and what it did not contain.</p>
<div class="note">Results arrive in batches. Each batch is re-verified independently before it is listed here. A batch from the base-2
search that contained a Wieferich prime would be the whole point of this project; so far none has. Values of new primes are withheld;
only counts are shown.</div></div>
<div class="tw"><table class="stats"><tbody>
<tr><td><span>Batches listed</span></td><td><b id="bt-n">{n}</b></td></tr>
<tr><td><span>Batches in the last 24 hours</span></td><td><b id="bt-day">{nday}</b></td></tr>
<tr><td><span>Primes tested in them</span></td><td><b id="bt-primes">{pday}</b></td></tr>
<tr><td><span>New primes of related kinds in them</span></td><td><b id="bt-finds">{fday}</b></td></tr>
<tr><td><span>Wieferich primes in any batch</span></td><td><b>0</b></td></tr></tbody></table></div></div>
<h2 id="contributors">Contributors</h2>
<p class="cap">Each contributor to the search has a name, taken from a star. &ldquo;Primes tested&rdquo; counts every search; the closest
quotient is that contributor&rsquo;s nearest miss in the base-2 search. The 28 new primes found before results arrived in batches are not
attributed to a contributor.</p>
{mtbl}
<h2 id="list">All batches, newest first</h2>
<p class="cap">Showing <span id="bt-shown">{shown}</span> batches (up to the latest thousand). &ldquo;Closest quotient&rdquo; is the nearest miss in the
batch: a hit has quotient exactly 0. The list refreshes by itself.</p>
<div class="bt-chips" role="group" aria-label="Filter by search">{chips}</div>
<div class="bt-chips" role="group" aria-label="Filter by contributor">{mchips}</div>
{tbl}
<p class="meta">The list starts when results began to arrive in batches (1 December 2026); earlier work is summarised on the
<a href="../coverage/">Coverage</a> page.</p>
""".format(n="{:,}".format(BT.get("count", 0)), nday="{:,}".format(len(day)),
           pday="{:,}".format(sum(int(r["primes"]) for r in day)), fday="{:,}".format(sum(int(r.get("hits") or 0) for r in day)),
           shown="{:,}".format(len(BT["batches"])), chips=chips, mchips=mchips,
           mtbl=table(["contributor", "=batches", "=primes tested", "=new primes", "=closest quotient", "=closeness", "last delivery"],
                      "bt-mach", "".join(mrow(m) for m in machs), "nm wrap"),
           tbl=table(["checked", "from", "search", "range covered", "=primes tested", "contained", "did not contain", "=closest quotient"],
                     "bt-rows", "".join(brow(r) for r in BT["batches"]), "nm wrap"))
        page("batches/index.html", "Batches", bt_css + bat, "bat", btjs,
             desc="Every batch of results from every search: what it covered, what it contained, and what it did not contain.")

    # ---- discoveries index (results) and coverage index (how far each search has reached)
    def index_page(lst, path, title, intro, key):
        body, last, months = [], None, []
        if key == "cov":
            body.append('<h2 id="searches-h">Searches</h2>%s<h2 id="milestones">Milestones</h2>'
                        % table(SEARCH_HEAD, None, search_rows(status.get("_searches"), "../", status), "nm srch"))
        body.append('<div class="tl">')
        for e in lst:
            dt = datetime.strptime(e["date"], "%Y-%m-%d")
            month = dt.strftime("%B %Y")
            if month != last:
                months.append((dt.strftime("m-%Y-%m"), month))
                body.append('<div class="month" id="%s">%s</div>' % (months[-1][0], month))
                last = month
            body.append(entry_card(e, "../"))
        body.append("</div>")
        kinds = {}
        for e in lst:
            kinds[e.get("kind", "result")] = kinds.get(e.get("kind", "result"), 0) + 1
        rail = ('<aside class="rail wide-only"><dl><dt>Entries</dt><dd class="count">%d</dd>'
                '<dt>Latest</dt><dd>%s</dd></dl><h4>By kind</h4><ul>%s</ul><h4>Months</h4><ul>%s</ul>'
                '<p><a href="../feed.xml">Atom feed</a></p></aside>'
                % (len(lst), esc(nice_date(lst[0]["date"])) if lst else "&ndash;",
                   "".join("<li>%s <span class=\"muted\">(%d)</span></li>" % (esc(k), n) for k, n in sorted(kinds.items(), key=lambda kv: -kv[1])),
                   "".join('<li><a href="#%s">%s</a></li>' % m for m in months)))
        page(path, title, '<h1>%s</h1><p class="lead prose">%s</p><div class="doc">%s<div>%s</div></div>'
             % (title, intro, rail, "".join(body)), key)

    index_page(disc, "discoveries/index.html", "Discoveries",
               "New primes, near misses, verifications and other results, newest first. %d entries. "
               "Also available as an <a href=\"../feed.xml\">Atom feed</a>." % len(disc), "disc")
    index_page(cov, "coverage/index.html", "Coverage",
               "How far each search has reached. Coverage milestones are recorded here, separately from discoveries.", "cov")

    # ---- one page per entry, with newer/older links inside its own section
    for lst, sec, name, key in ((disc, "discoveries", "Discoveries", "disc"), (cov, "coverage", "Coverage", "cov")):
        for i, e in enumerate(lst):
            url, label = entry_link(e)
            newer = lst[i - 1] if i > 0 else None
            older = lst[i + 1] if i + 1 < len(lst) else None
            pager = '<nav class="pager" aria-label="Neighbouring entries"><span>%s</span><span>%s</span></nav>' % (
                '<a href="../%s/">&larr; Newer: %s</a>' % (newer["id"], sup(newer["title"])) if newer else "",
                '<a href="../%s/">Older: %s &rarr;</a>' % (older["id"], sup(older["title"])) if older else "")
            b = """<p class="meta crumb"><a href="../">{name}</a> / {date}</p>
<div class="doc right"><article class="prose"><h1>{title}</h1><p class="lead">{summary}</p>{details}{pager}</article>
<aside class="rail"><dl><dt>Date</dt><dd>{date}</dd><dt>Kind</dt><dd><span class="tag">{kind}</span></dd>
<dt>Recorded in</dt><dd><a href="{url}">{label}</a></dd></dl><p><a href="../">&larr; All {lname}</a></p></aside></div>""".format(
                name=name, date=esc(nice_date(e["date"])), kind=esc(e.get("kind", "result")), title=sup(e["title"]),
                summary=md_inline(e["summary"], "../../"), details=paragraphs(e.get("details", "")), url=esc(url),
                label=esc(label), pager=pager, lname=name.lower())
            page("%s/%s/index.html" % (sec, e["id"]), e["title"], b, key, desc=re.sub(r"[*`]", "", e["summary"])[:200])

    # ---- new primes: one row per find, with its date and rough size only
    fd = status.get("_finds") or {}

    def when(t):
        return datetime.fromtimestamp(t, timezone.utc).strftime("%-d %b %Y, %H:%M UTC")

    gw_rows = "".join("<tr><td>%d</td><td>%s</td><td>about %s</td></tr>" % (r["n"], when(r["t"]), sup(r["size"]))
                      for r in reversed(fd.get("gw", [])))
    kw_rows = "".join("<tr><td>%d</td><td>%s</td><td>%s to 10&times; that</td><td>%s</td></tr>"
                      % (r["n"], when(r["t"]), sup(r["size"]), "certified smallest" if r["smallest"] else "smallest so far; re-scan under way")
                      for r in reversed(fd.get("kw", [])))
    # finds from the searches that run on Argus (counts, dates and rough sizes only)
    by_id = {x.get("id"): x for x in (status.get("searches") or []) if isinstance(x, dict)}

    def rough_size(v):
        v = str(v or "")
        return sup(v[6:] if v.startswith("about ") else v)

    ARGUS_SECTIONS = [
        ("kwss-known", "k-Wall-Sun-Sun primes, k = 2, 34, 42", "Further primes for three values of <i>k</i> that already had known ones."),
        ("kwss-high", "k-Wall-Sun-Sun primes, k = 1025 to 4096", "The first prime found for a value of <i>k</i> in this range that had none known."),
        ("lucas-q1", "Lucas sequences U<sub>n</sub>(P, 1)", "The first prime of this kind for a sequence that had none known."),
        ("kwss-small", "k-Wall-Sun-Sun primes, k = 3, 5, 6, 10", "Further primes for four small values of <i>k</i>."),
        ("lucas-41", "Lucas sequence (P, Q) = (4, 1)", "A further prime of this kind for this one sequence."),
    ]
    extra_stats, extra_secs = "", ""
    for sid_, title_, what_ in ARGUS_SECTIONS:
        fl_ = [r for r in (by_id.get(sid_, {}).get("finds") or []) if isinstance(r, dict)]
        if not fl_:
            continue
        rows_ = "".join("<tr><td>%d</td><td>%s</td><td>about %s</td></tr>" % (r.get("n", i + 1), when(r["t"]), rough_size(r.get("size")))
                        for i, r in reversed(list(enumerate(fl_))))
        extra_stats += "<tr><td><span>%s</span></td><td><b>%d</b></td></tr>" % (title_, len(fl_))
        extra_secs += '<div class="cell"><h2 id="%s">%s</h2><p>%s %d found.</p>%s</div>' % (
            sid_, title_, what_, len(fl_), table(["#", "found", "size of the prime"], None, rows_, "nm wrap"))
    # finds the Argus runs add to the two older searches appear after the older ones
    for sid_, key_ in (("allbases", "gw"), ("kwss-open", "kw")):
        more_ = [r for r in (by_id.get(sid_, {}).get("finds") or []) if isinstance(r, dict)][len(fd.get(key_, [])):]
        for r in more_:
            row_ = "<tr><td>%d</td><td>%s</td><td>about %s</td>%s</tr>" % (
                r.get("n", 0), when(r["t"]), rough_size(r.get("size")), "<td>first found</td>" if key_ == "kw" else "")
            if key_ == "gw":
                gw_rows = row_ + gw_rows
            else:
                kw_rows = row_ + kw_rows
    n_gw = len(fd.get("gw", [])) + max(0, len(by_id.get("allbases", {}).get("finds") or []) - len(fd.get("gw", [])))
    n_kw = len(fd.get("kw", [])) + max(0, len(by_id.get("kwss-open", {}).get("finds") or []) - len(fd.get("kw", [])))
    pr = """<h1>New primes</h1>
<div class="hero"><div><p class="lead">Every individual prime the searches have found, as it is found. A third Wieferich prime would head this page.</p>
<div class="note">Each prime here has been verified independently with exact arithmetic. The primes themselves, and the
bases or sequences they belong to, are withheld until they have been reported; this page records when each was found
and roughly how large it is.</div></div>
<div class="tw"><table class="stats"><tbody>
<tr><td><span>Wieferich primes, base 2 (new)</span></td><td><b>0</b></td></tr>
<tr><td><span>Generalised Wieferich primes</span></td><td><b>{ngw}</b></td></tr>
<tr><td><span>k-Wall-Sun-Sun primes, k up to 1024</span></td><td><b>{nkw}</b></td></tr>{xstats}</tbody></table></div></div>
<h2 id="base2">Wieferich primes, base 2</h2>
<p>None yet. Known: 1093 and 3511.</p>
<div>
<div class="cell"><h2 id="gw">Generalised Wieferich primes</h2>
<p>Primes <i>p</i> with <i>b</i><sup><i>p</i>&minus;1</sup> &equiv; 1 (mod <i>p</i><sup>2</sup>) for some base <i>b</i> from 1053 to 10125, beyond the limit of the
published tables. {ngw} found.</p>
{gwt}</div>
<div class="cell"><h2 id="kw">k-Wall-Sun-Sun primes</h2>
<p>The analogue of a Wieferich prime for a family of Fibonacci-like sequences. Each of these settles a value of
<i>k</i> for which no such prime was known. {nkw} found.</p>
{kwt}</div>{xsecs}</div>
""".format(ngw=n_gw, nkw=n_kw, xstats=extra_stats, xsecs=extra_secs,
           gwt=table(["#", "found", "size of the prime"], None, gw_rows, "nm wrap"),
           kwt=table(["#", "found", "size of the prime", "status"], None, kw_rows, "nm wrap"))
    page("primes/index.html", "New primes", pr, "pr")

    # ---- about, join
    doc_page("about.md", "about/index.html", "How it works", "about")
    if HAS_JOIN:
        doc_page("join.md", "join/index.html", "Join", "join",
                 desc="How taking part in the search for the third Wieferich prime works.")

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
