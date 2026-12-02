/* The Wieferich Hunt: animated background.
   Layer 1 (far):  an Ulam spiral of the integers drawing itself outward, prime by prime.
                   When the spiral reaches 1093 and 3511 they light up in red with their congruence.
   Layer 2 (mid):  a tape of consecutive primes rising through a test gate. At the gate each prime p
                   gets its Fermat quotient q = (2^(p-1) - 1)/p mod p, drawn as a bar of length q/p.
                   q = 0 means 2^(p-1) = 1 (mod p^2): only 1093 and 3511 pass. All numbers are real. */
(function () {
  'use strict';
  var doc = document, win = window;
  var c = doc.getElementById ? doc.getElementById('bg') : null;
  if (!c || !c.getContext) return;
  var x;
  try { x = c.getContext('2d'); } catch (e) { return; }
  if (!x) return;

  function mq(q) { try { return win.matchMedia ? win.matchMedia(q) : null; } catch (e) { return null; } }
  function listen(m, fn) {
    if (!m) return;
    try { if (m.addEventListener) m.addEventListener('change', fn); else if (m.addListener) m.addListener(fn); } catch (e) {}
  }
  var RM = mq('(prefers-reduced-motion: reduce)'), DM = mq('(prefers-color-scheme: dark)');
  var reduced = !!(RM && RM.matches);

  /* ---------- colours ---------- */
  var BGC = '#fdfcf8', FG = '#1a1a1a', AC = '#7a1f2b', BL = '#1f3a5f', dark = false, K = 1;
  function readColors() {
    dark = !!(DM && DM.matches);
    var cs = null;
    try { cs = win.getComputedStyle(doc.documentElement); } catch (e) {}
    function g(n, f) {
      var v = null;
      try { v = cs && cs.getPropertyValue(n); } catch (e) {}
      v = v ? String(v).trim() : '';
      return v || f;
    }
    BGC = g('--bg', dark ? '#14161a' : '#fdfcf8');
    FG = g('--fg', dark ? '#e8e6df' : '#1a1a1a');
    AC = g('--accent', dark ? '#e08a93' : '#7a1f2b');
    BL = g('--blue', dark ? '#9db8dc' : '#1f3a5f');
    K = dark ? 0.8 : 1;                  /* light ink on dark reads stronger: tone it down */
  }

  /* ---------- primes ---------- */
  var RMAX = 400, LIM = (2 * RMAX + 1) * (2 * RMAX + 1);   /* enough for a 400-ring spiral */
  var comp = new Uint8Array(LIM + 1);
  comp[0] = comp[1] = 1;
  for (var i = 2; i * i <= LIM; i++) if (!comp[i]) for (var j = i * i; j <= LIM; j += i) comp[j] = 1;
  var NP = 0;
  for (i = 3; i <= LIM; i++) if (!comp[i]) NP++;
  var PR = new Int32Array(NP);           /* odd primes */
  for (i = 3, j = 0; i <= LIM; i++) if (!comp[i]) PR[j++] = i;
  function idxOf(p) { var lo = 0, hi = NP - 1; while (lo < hi) { var m = (lo + hi) >> 1; if (PR[m] < p) lo = m + 1; else hi = m; } return lo; }

  /* a*b mod m exactly in doubles, for m < 2^40 (p < 642000 gives p^2 < 2^39) */
  function mulmod(a, b, m) {
    var r = 0;
    for (var s = 36; s >= 0; s -= 12) {
      var piece = Math.floor(b / Math.pow(2, s)) % 4096;
      r = (r * 4096 + a * piece) % m;
    }
    return r;
  }
  /* Fermat quotient q_p = (2^(p-1) - 1)/p mod p */
  function fermatQ(p) {
    var m = p * p, e = p - 1, b = 2, r = 1;
    while (e > 0) { if (e & 1) r = mulmod(r, b, m); b = mulmod(b, b, m); e = Math.floor(e / 2); }
    return (r - 1 + m) % m / p;
  }
  var SUP = '⁰¹²³⁴⁵⁶⁷⁸⁹';
  function sup(n) { var s = String(n), o = ''; for (var k = 0; k < s.length; k++) o += SUP.charAt(s.charCodeAt(k) - 48); return o; }

  var SERIF = "'STIX Two Text','STIX Two Math',Georgia,'Times New Roman',serif";

  /* ---------- geometry ---------- */
  var W = 0, H = 0, D = 1, mobile = false, showSp = true, off_all = false;
  var off = null, o = null;              /* offscreen canvas holding the spiral's prime dots */
  var cell = 6, scx = 0, scy = 0, maxN = 0;
  var tx0 = 0, tw = 200, gy = 0, tapeA = 1, ROWH = 18;

  function layout() {
    D = Math.min(win.devicePixelRatio || 1, 2);
    W = Math.max(1, win.innerWidth || c.clientWidth || 300);
    H = Math.max(1, win.innerHeight || c.clientHeight || 150);
    c.width = Math.round(W * D); c.height = Math.round(H * D);
    mobile = W < 1000;
    off_all = W < 700;                 /* phones: the sheet is opaque and fills the width, so draw nothing */
    /* measure the real content sheet so the figures sit in the side gutters */
    var sh = document.querySelector('.sheet'), sw = sh ? sh.getBoundingClientRect().width : 0;
    var margin = (W - (sw > 200 ? sw : 860)) / 2;
    if (!mobile) {
      showSp = margin >= 300;            /* the spiral only where a wide gutter leaves it whole */
      scx = margin * 0.5; scy = Math.round(H * 0.44);
      tw = Math.max(110, Math.min(280, margin - 36));
      tx0 = W - margin * 0.5 - tw * 0.5;
      if (tx0 + tw > W - 12) tx0 = W - 12 - tw;
      tapeA = margin > 170 ? 1 : margin > 110 ? 0.75 : 0;
    } else {
      scx = W * 0.5; scy = H * 0.36;
      tw = Math.min(170, W * 0.42); tx0 = W - tw - 8; tapeA = 0; showSp = true;
    }
    gy = Math.round(H * 0.64);
    /* spiral must reach the farthest corner */
    var fx = Math.max(scx, W - scx), fy = Math.max(scy, H - scy), R;
    if (mobile) {
      var far = Math.sqrt(fx * fx + fy * fy);
      cell = Math.max(4.5, far / (RMAX - 10));
      R = Math.min(RMAX, Math.ceil(far / cell) + 1);
    } else {                             /* desktop: the square only needs to fill the left gutter, top to bottom */
      R = 30;                            /* 1 .. 3721, the same square as Figure 1, sized to sit inside the gutter */
      cell = Math.max(4, Math.min(8, (margin * 0.5 - 28) / R));
    }
    maxN = Math.min(LIM, (2 * R + 1) * (2 * R + 1));
    try {
      if (!off) off = doc.createElement('canvas');
      off.width = c.width; off.height = c.height;
      o = off.getContext('2d');
    } catch (e) { off = null; o = null; }
  }

  /* ---------- layer 1: Ulam spiral ---------- */
  var n = 1, ux = 0, uy = 0, udx = 1, udy = 0, useg = 1, udone = 0, uturn = 0;
  var acc = 0, phase = 0, phaseT = 0, spiralFade = 1;
  var TL = 56, tailX = new Float32Array(TL), tailY = new Float32Array(TL), tailN = 0, tailI = 0;
  var lastP = 0, lastPS = '', lastPX = 0, lastPY = 0;
  var hits = [];
  var GL = 48, glX = new Float32Array(GL), glY = new Float32Array(GL), glT = new Int32Array(GL), glI = 0;
  var PRE = 13 * 2 + 1;                  /* restart pre-grown to ring 13 (n = 729): 1093 lights a few seconds in */                         /* {p, x, y, t, a, b} Wieferich primes reached by the spiral */

  function spiralReset() {
    n = 1; ux = 0; uy = 0; udx = 1; udy = 0; useg = 1; udone = 0; uturn = 0;
    acc = 0; tailN = 0; tailI = 0; lastP = 0; hits.length = 0; spiralFade = 1;
    for (var g = 0; g < GL; g++) glT[g] = -9999;
    if (o) { o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, off.width, off.height); }
  }
  function stepWalk() {
    ux += udx; uy += udy; udone++;
    if (udone === useg) { udone = 0; var t = udx; udx = -udy; udy = t; uturn++; if ((uturn & 1) === 0) useg++; }
  }
  function wiefLabel(p) { return '2' + sup(p - 1) + ' ≡ 1 (mod ' + p + '²)'; }
  /* advance the spiral by cnt integers, plotting primes onto the offscreen canvas */
  function spiralAdvance(cnt, live) {
    if (o) {
      o.setTransform(D, 0, 0, D, 0, 0);
      o.globalAlpha = (mobile ? 0.22 : 0.42) * K; o.fillStyle = FG; o.beginPath();
    }
    var r = Math.max(0.9, cell * 0.19), any = false;
    while (cnt-- > 0 && n < maxN) {
      stepWalk(); n++;
      var px = scx + ux * cell, py = scy - uy * cell;
      if (!comp[n]) {
        if (n === 1093 || n === 3511) {
          hits.push({ p: n, x: px, y: py, t: live ? 0 : 999, s: String(n), l: wiefLabel(n) });
        } else if (o && px > -4 && px < W + 4 && py > -4 && py < H + 4) {
          o.moveTo(px + r, py); o.arc(px, py, r, 0, 6.2832); any = true;
        }
        lastP = n; lastPX = px; lastPY = py;
        if (live) { glX[glI] = px; glY[glI] = py; glT[glI] = f; glI = (glI + 1) % GL; }
      }
      if (live) { tailX[tailI] = px; tailY[tailI] = py; tailI = (tailI + 1) % TL; if (tailN < TL) tailN++; }
    }
    if (o && any) o.fill();
    if (live && lastP) lastPS = String(lastP);
  }
  function spiralRebuild() {           /* after resize or colour change: replay to the current n */
    var target = Math.min(n, maxN);
    var keep = hits.slice();
    spiralReset();
    spiralAdvance(target - 1, false);
    for (var k = 0; k < hits.length; k++) for (var m = 0; m < keep.length; m++) if (keep[m].p === hits[k].p) hits[k].t = keep[m].t;
  }
  function spiralTick() {
    if (phase === 0) {
      var ring = Math.max(Math.abs(ux), Math.abs(uy));
      acc += Math.max(1, ring * 0.5);        /* about 0.55 s per ring, steady outward growth */
      var k = Math.floor(acc); acc -= k;
      if (k) spiralAdvance(k, true);
      if (n >= maxN) { phase = 1; phaseT = 0; }
    } else if (phase === 1) {
      if (++phaseT > 240) { phase = 2; phaseT = 0; }
    } else if (phase === 2) {
      phaseT++; spiralFade = Math.max(0, 1 - phaseT / 60);
      if (phaseT > 66) { spiralReset(); spiralAdvance(PRE * PRE - 1, false); phase = 3; phaseT = 0; spiralFade = 0; }
    } else {                             /* fade the fresh, pre-grown spiral in while it keeps growing */
      phaseT++; spiralFade = Math.min(1, phaseT / 45);
      var ring2 = Math.max(Math.abs(ux), Math.abs(uy));
      acc += Math.max(1, ring2 * 0.5); var k2 = Math.floor(acc); acc -= k2; if (k2) spiralAdvance(k2, true);
      if (phaseT >= 45) phase = 0;
    }
  }
  function drawSpiral(f) {
    if (!showSp) return;
    if (off) {
      x.setTransform(1, 0, 0, 1, 0, 0);
      x.globalAlpha = spiralFade;
      if (mobile) x.drawImage(off, 0, 0);
      else {                             /* keep the tape's column clear of spiral dots */
        var a0 = Math.max(1, Math.round((tx0 - 14) * D)), b0 = Math.min(off.width - 1, Math.round((tx0 + tw + 14) * D));
        x.drawImage(off, 0, 0, a0, off.height, 0, 0, a0, off.height);
        x.drawImage(off, b0, 0, off.width - b0, off.height, b0, 0, off.width - b0, off.height);
      }
    }
    x.setTransform(D, 0, 0, D, 0, 0);
    /* the drawing head: a short trail along the spiral path and the latest prime */
    for (var g = 0; g < GL; g++) {          /* primes just reached glow navy, then settle into the field */
      var age = f - glT[g];
      if (age < 0 || age > 60) continue;
      x.globalAlpha = 0.55 * K * spiralFade * (1 - age / 60); x.fillStyle = BL;
      x.beginPath(); x.arc(glX[g], glY[g], Math.max(1.2, cell * 0.22) + 2.2 * (1 - age / 60), 0, 6.2832); x.fill();
    }
    if ((phase === 0 || phase === 3) && tailN > 1) {
      x.globalAlpha = 0.32 * K * spiralFade; x.strokeStyle = BL; x.lineWidth = 1.1; x.beginPath();
      var s = (tailI - tailN + TL) % TL;
      x.moveTo(tailX[s], tailY[s]);
      for (var k = 1; k < tailN; k++) { var q = (s + k) % TL; x.lineTo(tailX[q], tailY[q]); }
      x.stroke();
      var hx = tailX[(tailI - 1 + TL) % TL], hy = tailY[(tailI - 1 + TL) % TL];
      x.globalAlpha = 0.5 * K; x.fillStyle = BL; x.beginPath(); x.arc(hx, hy, 2, 0, 6.2832); x.fill();
      if (lastPS) {
        x.globalAlpha = 0.34 * K; x.fillStyle = FG; x.font = 'italic 11px ' + SERIF;
        x.textAlign = 'left'; x.textBaseline = 'middle';
        x.fillText(lastPS, lastPX + 6, lastPY - 8);
      }
    }
    /* Wieferich primes: red, pulsing rings, the congruence written beside them */
    for (var h = 0; h < hits.length; h++) {
      var w = hits[h]; w.t++;
      var a = spiralFade * K, fin = Math.min(1, w.t / 30);
      x.fillStyle = AC; x.strokeStyle = AC;
      x.globalAlpha = 0.75 * a; x.beginPath(); x.arc(w.x, w.y, 2.2 + 2.5 * (1 - fin), 0, 6.2832); x.fill();
      for (var rr = 0; rr < 2; rr++) {
        var ph = ((f + rr * 60 + w.p) % 120) / 120;
        var burst = w.t < 90 ? (1 - w.t / 90) : 0;
        x.globalAlpha = (0.32 * (1 - ph) + 0.4 * burst) * a; x.lineWidth = 1;
        x.beginPath(); x.arc(w.x, w.y, 4 + ph * 26 + burst * 40 * ph, 0, 6.2832); x.stroke();
      }
      if (mobile) continue;
      var bot = scy + 30 * cell + 30 + (w.p === 1093 ? 0 : 38), lx = scx - 30 * cell;
      x.globalAlpha = 0.35 * a * fin; x.lineWidth = 0.8; x.beginPath();
      x.moveTo(w.x, w.y + 5); x.lineTo(w.x, bot - 16); x.lineTo(lx - 6, bot - 16); x.stroke();
      x.textAlign = 'left'; x.textBaseline = 'alphabetic';
      x.globalAlpha = 0.85 * a * fin; x.font = '600 14px ' + SERIF; x.fillText(w.s, lx, bot);
      x.globalAlpha = 0.6 * a * fin; x.font = 'italic 12px ' + SERIF; x.fillText(w.l, lx + 40, bot);
    }
  }

  /* ---------- layer 2: the tape of primes and the test gate ---------- */
  var MAXR = 120, rows = [], rN = 0, rHead = 0;   /* ring buffer of rows, oldest first */
  for (i = 0; i < MAXR; i++) rows.push({ i: 0, p: 0, q: 0, s: '', qs: '', y: 0, g: 0, hit: false, near: false, t: 0 });
  var nextIdx = 0, speed = 1.2, hold = 0, cur = null, gateFlash = 0, gateHit = 0;
  function rowAt(k) { return rows[(rHead + k) % MAXR]; }
  function pushRow(y, tested) {
    if (rN === MAXR) { rHead = (rHead + 1) % MAXR; rN--; }
    var r = rows[(rHead + rN) % MAXR]; rN++;
    if (nextIdx >= NP) nextIdx = 0;
    var p = PR[nextIdx++], q = fermatQ(p);
    r.p = p; r.q = q; r.s = String(p); r.qs = 'q = ' + q;
    r.y = y; r.hit = q === 0;
    var d = Math.min(q, p - q) / p;
    r.near = !r.hit && d < 0.01;
    r.g = tested ? 1 : 0; r.t = tested ? 999 : 0;
    return r;
  }
  function tapeInit(gateIdx) {
    rN = 0; rHead = 0;
    var above = Math.ceil(gy / ROWH) + 1;
    nextIdx = Math.max(0, gateIdx - above);
    var y = gy - above * ROWH;
    while (y < H + ROWH && rN < MAXR) { pushRow(y, y < gy); y += ROWH; }
    cur = null;
  }
  function tapeTick() {
    if (hold > 0) { hold--; return; }
    var v = speed;
    for (var k = 0; k < rN; k++) {
      var r = rowAt(k), was = r.y >= gy;
      r.y -= v;
      if (was && r.y < gy) {                 /* crossing the gate: evaluate */
        cur = r; r.t = 0;
        if (r.hit) { hold = 80; gateHit = 1; } else if (r.near) gateFlash = 1;
      }
      if (r.y < gy) { r.t++; r.g = Math.min(1, r.g + 0.08); }
    }
    while (rN && rowAt(0).y < -ROWH) { rHead = (rHead + 1) % MAXR; rN--; }
    var last = rN ? rowAt(rN - 1).y : gy;
    while (last < H + ROWH && rN < MAXR) { last += ROWH; pushRow(last, false); }
    gateFlash *= 0.95; gateHit *= 0.985;
  }
  function drawTape(f) {
    if (tapeA <= 0) return;
    x.setTransform(D, 0, 0, D, 0, 0);
    var A = tapeA * K, lx = tx0 + 46, bx = tx0 + 54, bw = tw - 76, mx = tx0 + tw - 8;
    x.textBaseline = 'middle';
    /* faint guide: q/p axis ticks at 0 and 1 */
    x.globalAlpha = 0.12 * A; x.strokeStyle = FG; x.lineWidth = 1; x.beginPath();
    x.moveTo(bx, 170); x.lineTo(bx, H - 24); x.moveTo(bx + bw, 170); x.lineTo(bx + bw, H - 24); x.stroke();
    for (var k = 0; k < rN; k++) {
      var r = rowAt(k), y = r.y;
      if (y < -ROWH || y > H + ROWH) continue;
      var a;
      if (y >= gy) a = 0.38 * Math.min(1, (H - y) / 80 + 0.15) * Math.max(0, Math.min(1, (y - gy - 40) / 36));
      else a = 0.55 * Math.pow(Math.max(0, y / gy), 0.6);
      if (y < gy) a *= Math.min(1, Math.max(0, (y - 150) / 120));   /* fade out well below the masthead */
      if (a <= 0.005) continue;
      var col = r.hit ? AC : r.near ? BL : FG;
      x.globalAlpha = a * A * (r.hit && y < gy ? 1.9 : 1);
      x.fillStyle = col; x.textAlign = 'right';
      x.font = (r.hit ? '600 13px ' : '12px ') + SERIF;
      x.fillText(r.s, lx, y);
      if (y < gy) {
        var len = bw * (r.q / r.p) * (1 - Math.pow(1 - r.g, 3));
        x.globalAlpha = a * A * (r.near ? 1.4 : 0.8);
        if (len > 0) x.fillRect(bx, y - 1.5, len, 3);
        x.strokeStyle = col; x.lineWidth = 1.2; x.beginPath();
        if (r.hit) {                          /* q = 0: a tick */
          x.globalAlpha = Math.min(1, a * A * 2);
          x.moveTo(mx - 4, y); x.lineTo(mx - 1.5, y + 3); x.lineTo(mx + 4, y - 4); x.stroke();
          var ph = (f % 60) / 60;
          x.globalAlpha = 0.5 * (1 - ph) * a * A * 2; x.beginPath(); x.arc(mx, y, 5 + ph * 16, 0, 6.2832); x.stroke();
          x.globalAlpha = a * A * 1.6; x.textAlign = 'left'; x.font = 'italic 11px ' + SERIF;
          x.fillText('q = 0', bx + 4, y);
        } else {                              /* q != 0: a small cross */
          x.globalAlpha = a * A * 0.7 * r.g;
          x.moveTo(mx - 3, y - 3); x.lineTo(mx + 3, y + 3); x.moveTo(mx + 3, y - 3); x.lineTo(mx - 3, y + 3); x.stroke();
        }
      }
    }
    /* the gate */
    var gA = A * (0.35 + 0.5 * gateHit + 0.3 * gateFlash);
    x.globalAlpha = gA; x.strokeStyle = gateHit > 0.05 ? AC : BL; x.lineWidth = 1;
    x.beginPath(); x.moveTo(tx0 - 6, gy + ROWH * 0.5); x.lineTo(tx0 + tw + 6, gy + ROWH * 0.5); x.stroke();
    /* scanning sweep along the gate */
    var sp = (f % 45) / 45;
    x.globalAlpha = gA * 0.8 * (1 - sp); x.fillStyle = BL;
    x.fillRect(tx0 - 6 + (tw + 12) * sp, gy + ROWH * 0.5 - 1.5, 10, 3);
    x.textAlign = 'left'; x.textBaseline = 'top'; x.fillStyle = FG;
    x.globalAlpha = 0.42 * A; x.font = 'italic 12px ' + SERIF;
    x.fillText('2ᵖ⁻¹ ≡ 1 (mod p²) ?', tx0, gy + ROWH * 0.5 + 6);
    if (cur && cur.y > -ROWH) {
      x.globalAlpha = (cur.hit ? 0.9 : 0.4) * A; x.fillStyle = cur.hit ? AC : cur.near ? BL : FG;
      x.font = (cur.hit ? '600 ' : '') + '11px ' + SERIF;
      x.fillText(cur.hit ? 'p = ' + cur.s + ':  yes' : 'p = ' + cur.s + ':  ' + cur.qs + (cur.near ? '  (near miss)' : ''),
        tx0, gy + ROWH * 0.5 + 22);
    }
    x.globalAlpha = 0.3 * A; x.fillStyle = FG; x.font = 'italic 11px ' + SERIF; x.textBaseline = 'alphabetic';
    x.fillText('q/p', bx, 164); x.textAlign = 'right'; x.fillText('1', bx + bw, 164);
  }

  /* ---------- loop ---------- */
  var f = 0, last = 0, raf = 0, running = false;
  function render() {
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.globalAlpha = 1;
    x.clearRect(0, 0, c.width, c.height);
    if (off_all) return;
    drawSpiral(f);
    drawTape(f);
    x.globalAlpha = 1;
  }
  function frame(t) {
    raf = 0;
    if (!running) return;
    if (!last || t - last >= 32) {
      last = t; f++;
      spiralTick(); tapeTick(); render();
    }
    raf = win.requestAnimationFrame(frame);
  }
  function start() {
    if (reduced || running || doc.hidden) return;
    running = true; last = 0;
    if (!raf) raf = win.requestAnimationFrame(frame);
  }
  function stop() {
    running = false;
    if (raf && win.cancelAnimationFrame) { win.cancelAnimationFrame(raf); raf = 0; }
  }

  function staticFrame() {             /* reduced motion: one complete, still picture */
    layout(); spiralReset(); spiralAdvance(maxN - 1, false);
    phase = 1; tapeInit(idxOf(3511) - 4);
    for (var k = 0; k < rN; k++) { var r = rowAt(k); if (r.y < gy) { r.g = 1; cur = r; } }
    f = 20; render();
  }

  function boot() {
    readColors();
    if (reduced) { staticFrame(); }
    else {
      layout(); spiralReset(); spiralAdvance(PRE * PRE - 1, false);
      tapeInit(idxOf(1093) - 10 - Math.floor(Math.random() * 10));
      /* optional fast-forward (frames) for previews: <canvas id="bg" data-ff="900"> */
      var ff = 0;
      try { ff = Math.min(20000, parseInt(c.getAttribute('data-ff'), 10) || 0); } catch (e) {}
      for (var k = 0; k < ff; k++) { f++; spiralTick(); tapeTick(); for (var h = 0; h < hits.length; h++) hits[h].t++; }
      render();
      start();
    }
  }

  var rT = 0;
  function onResize() {
    if (rT) clearTimeout(rT);
    rT = setTimeout(function () {
      rT = 0;
      if (reduced) { staticFrame(); return; }
      var gi = cur ? idxOf(cur.p) : nextIdx;
      layout(); spiralRebuild(); tapeInit(gi + 1); render();
    }, 150);
  }
  function onScheme() {
    readColors();
    if (reduced) staticFrame(); else { spiralRebuild(); render(); }
  }

  try {
    boot();
    win.addEventListener('resize', onResize);
    doc.addEventListener('visibilitychange', function () { if (doc.hidden) stop(); else start(); });
    listen(DM, onScheme);
    listen(RM, function () {
      reduced = !!(RM && RM.matches);
      if (reduced) { stop(); staticFrame(); } else { boot(); }
    });
  } catch (e) { /* a background must never break the page */ }
})();
