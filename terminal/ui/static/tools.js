/* Drawing tools for the Anumaan chart, after TradingView's left toolbar.
   Reads window.AN (chart.js). Drawings live in time and price, so they stay put across intervals, and are saved in this
   browser per symbol. Each one is drawn by one primitive on the main series, in the price pane.

   Tools: trend line, ray, horizontal line, horizontal ray, vertical line, parallel channel, rectangle, Fib retracement,
   long and short position, measure (not kept), text. Select a drawing to drag it or its handles; Delete removes it,
   Ctrl+Z undoes. Magnet snaps a point to the nearest open, high, low or close of its bar. */
(function () {
  const A = window.AN;
  if (!A) return;
  const { chart, K, p, el, wrapEl } = A;
  const KEY = 'anumaan.draw.v1.' + (A.title.ticker || A.title.name);
  const touch = matchMedia('(pointer: coarse)').matches;
  const HIT = touch ? 14 : 6;

  // ── time <-> logical index: drawings are kept in time, drawn in bar indices ──
  const allT = p.times.concat(p.future);
  const nT = allT.length;
  const stepAt = (k) => (allT[Math.min(k + 1, nT - 1)] - allT[Math.max(0, Math.min(k, nT - 2))]) || 86400;
  function toL(t) {
    if (!nT) return 0;
    if (t <= allT[0]) return (t - allT[0]) / stepAt(0);
    if (t >= allT[nT - 1]) return nT - 1 + (t - allT[nT - 1]) / stepAt(nT - 2);
    let lo = 0, hi = nT - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (allT[m] <= t) lo = m; else hi = m; }
    return lo + (t - allT[lo]) / (allT[hi] - allT[lo]);
  }
  function toT(L) {
    if (L <= 0) return allT[0] + L * stepAt(0);
    if (L >= nT - 1) return allT[nT - 1] + (L - nT + 1) * stepAt(nT - 2);
    const k = Math.floor(L);
    return allT[k] + (L - k) * (allT[k + 1] - allT[k]);
  }
  const ts = () => chart.timeScale();
  const X = (t) => ts().logicalToCoordinate(toL(t));
  const Y = (v) => A.getMain().priceToCoordinate(v);
  const plotW = () => ts().width();
  const paneH = () => chart.panes()[0].getHeight();

  // ── state ──────────────────────────────────────────────────────────────
  let items = [];
  items = A.LS.json(KEY, []); if (!Array.isArray(items)) items = [];
  // the ink swatch is a name, not a colour: near-black on Paper, near-white on Slate. Drawings kept before 1.13 hold the hex.
  items.forEach(d => { if (d && (d.color === '#141920' || d.color === '#E6EAF1')) d.color = 'ink'; });
  let tool = 'cursor', sel = null, draft = null, measure = null;
  let magnet = A.LS.get('anumaan.magnet') === '1';
  // Undo, redo and Hide outlive a redraw of the chart (a theme, a toggle, new bars), for this browser tab and symbol.
  const TAB = 'anumaan.drawtab';
  const tab = (() => { try { const v = JSON.parse(sessionStorage.getItem(TAB) || 'null'); return v && v.key === KEY && v.now === JSON.stringify(items) ? v : null; } catch (e) { return null; } })();
  let hidden = !!(tab && tab.hidden);
  const undo = tab && Array.isArray(tab.undo) ? tab.undo : [], redo = tab && Array.isArray(tab.redo) ? tab.redo : [];
  const keepTab = () => { try { sessionStorage.setItem(TAB, JSON.stringify({ key: KEY, now: JSON.stringify(items.map(({ _bb, ...d }) => d)), hidden, undo: undo.slice(-20), redo: redo.slice(-20) })); } catch (e) { /* blocked or full */ } };
  const save = () => { A.LS.set(KEY, JSON.stringify(items.map(({ _bb, ...d }) => d))); keepTab(); };
  const snap = () => { undo.push(JSON.stringify(items)); if (undo.length > 60) undo.shift(); redo.length = 0; };
  const uid = () => Math.random().toString(36).slice(2, 9);
  let req = () => {};
  const redraw = () => req();
  // Another chart of this symbol (a multi-chart layout) or another tab saved its drawings: take them, unless one is being drawn.
  window.addEventListener('storage', (ev) => {
    if (ev.key !== KEY || draft) return;
    let got; try { got = JSON.parse(ev.newValue || '[]'); } catch (e) { return; }
    if (!Array.isArray(got)) return;
    items = got; sel = null; redraw();
  });

  const COLORS = [K.accent, '#F23645', '#089981', '#F59E0B', '#8B5CF6', 'ink'];
  const hue = (c) => (c === 'ink' ? K.ink : c || K.accent);
  const FIB = [[0, '#787B86'], [0.236, '#F23645'], [0.382, '#FF9800'], [0.5, '#4CAF50'], [0.618, '#089981'], [0.786, '#00BCD4'], [1, '#787B86']];
  const FIBX = [[-0.272, '#8B5CF6'], [-0.618, '#2962FF'], [-1.618, '#E91E63']];     // past the second point: 1.272, 1.618 and 2.618 of the move
  const NPTS = { trend: 2, ray: 2, rect: 2, fib: 2, measure: 2, channel: 3, hline: 1, hray: 1, vline: 1, text: 1, long: 1, short: 1 };
  const NAMES = { cursor: 'Cursor', trend: 'Trend line', ray: 'Ray', hline: 'Horizontal line', hray: 'Horizontal ray', vline: 'Vertical line',
    channel: 'Parallel channel', rect: 'Rectangle', fib: 'Fib retracement', long: 'Long position', short: 'Short position',
    measure: 'Measure', text: 'Text' };
  const KEYS = { trend: 'Alt+T', hline: 'Alt+H', hray: 'Alt+J', vline: 'Alt+V', fib: 'Alt+F', rect: 'Alt+Shift+R', measure: 'Shift+drag' };

  // ── a point under the pointer: the nearest bar, and the price (or the bar's nearest OHLC with the magnet) ──
  function pointAt(x, y, snapBar = true) {
    let L = ts().coordinateToLogical(x);
    if (L === null) return null;
    if (snapBar) L = Math.round(L);
    let price = A.getMain().coordinateToPrice(y);
    if (price === null) return null;
    if (magnet && L >= 0 && L <= A.lastIndex()) {          // in replay the bars ahead are hidden: nothing snaps to them
      const b = p.bars[L];
      let best = price, bd = Infinity;
      [b.open, b.high, b.low, b.close].forEach(v => { const d = Math.abs(Y(v) - y); if (d < bd) { bd = d; best = v; } });
      price = best;
    }
    return { t: toT(L), p: price };
  }

  // ── geometry: what each drawing puts on screen, for drawing and for hit-testing ──
  function extendTo(x1, y1, x2, y2, xEnd) {
    if (x2 === x1) return [x2, y2];
    const k = (y2 - y1) / (x2 - x1);
    return [xEnd, y1 + k * (xEnd - x1)];
  }
  function geom(d) {
    const P = d.pts.map(q => [X(q.t), Y(q.p)]);
    if (P.some(([a, b]) => a === null || b === null)) {
      if (!(d.type === 'hline' && P[0][1] !== null) && !(d.type === 'vline' && P[0][0] !== null)) return null;
    }
    const g = { segs: [], areas: [], handles: P.map(([x, y], i) => ({ x, y, i })) };
    const W = plotW(), Hh = paneH();
    switch (d.type) {
      case 'trend': g.segs.push([...P[0], ...P[1]]); break;
      case 'ray': { const e = extendTo(...P[0], ...P[1], P[1][0] >= P[0][0] ? W : 0); g.segs.push([...P[0], ...e]); break; }
      case 'hline': g.segs.push([0, P[0][1], W, P[0][1]]); g.handles = [{ x: Math.min(W - 30, Math.max(30, P[0][0] ?? W / 2)), y: P[0][1], i: 0 }]; break;
      case 'hray': g.segs.push([P[0][0], P[0][1], W, P[0][1]]); break;
      case 'vline': g.segs.push([P[0][0], 0, P[0][0], Hh]); g.handles = [{ x: P[0][0], y: Hh / 2, i: 0 }]; break;
      case 'rect': case 'measure': {
        g.areas.push([Math.min(P[0][0], P[1][0]), Math.min(P[0][1], P[1][1]), Math.max(P[0][0], P[1][0]), Math.max(P[0][1], P[1][1])]);
        if (d.type === 'rect') g.handles.push({ x: P[1][0], y: P[0][1], i: 2 }, { x: P[0][0], y: P[1][1], i: 3 });
        break;
      }
      case 'channel': {
        g.segs.push([...P[0], ...P[1]]);
        if (P[2]) {
          const k = P[1][0] === P[0][0] ? 0 : (P[1][1] - P[0][1]) / (P[1][0] - P[0][0]);
          const dy = P[2][1] - (P[0][1] + k * (P[2][0] - P[0][0]));
          g.segs.push([P[0][0], P[0][1] + dy, P[1][0], P[1][1] + dy]);
          g.handles[2] = { x: (P[0][0] + P[1][0]) / 2, y: (P[0][1] + P[1][1]) / 2 + dy, i: 2 };
          g.poly = [[P[0][0], P[0][1]], [P[1][0], P[1][1]], [P[1][0], P[1][1] + dy], [P[0][0], P[0][1] + dy]];
          g.mid = [P[0][0], P[0][1] + dy / 2, P[1][0], P[1][1] + dy / 2];
        }
        break;
      }
      case 'fib': {
        const [x1, x2] = [Math.min(P[0][0], P[1][0]), Math.max(P[0][0], P[1][0])];
        g.levels = (d.ext ? FIBX.slice().reverse().concat(FIB) : FIB).map(([lv, c]) => {
          const price = d.pts[1].p + (d.pts[0].p - d.pts[1].p) * lv;
          return { lv: lv < 0 ? +(1 - lv).toFixed(3) : lv, c, price, y: Y(price), x1, x2 };
        }).filter(o => o.y !== null);
        g.levels.forEach(o => g.segs.push([o.x1, o.y, o.x2, o.y]));
        g.segs.push([...P[0], ...P[1]]);
        break;
      }
      case 'long': case 'short': {
        const [e, s, t] = d.pts;
        const xa = X(e.t), xb = X(s.t), ye = Y(e.p), ysl = Y(s.p), ytp = Y(t.p);
        if ([xa, xb, ye, ysl, ytp].some(v => v === null)) return null;
        const l = Math.min(xa, xb), r = Math.max(xa, xb);
        g.areas.push([l, Math.min(ye, ytp), r, Math.max(ye, ytp)], [l, Math.min(ye, ysl), r, Math.max(ye, ysl)]);
        g.box = { l, r, ye, ysl, ytp };
        g.handles = [{ x: l, y: ye, i: 0 }, { x: r, y: ysl, i: 1 }, { x: r, y: ytp, i: 2 }];
        break;
      }
      case 'text': if (d._bb) g.areas.push(d._bb.map((v, k) => v + (k % 2 ? P[0][1] : P[0][0]))); break;
    }
    return g;
  }

  // ── painting ───────────────────────────────────────────────────────────
  const pct = (a, b) => ((b / a - 1) * 100);
  const sgn = A.signed;
  const fmt = (x) => A.fmtPx(x);
  function tag(ctx, x, y, text, fg, bg, align = 'center') {
    ctx.save();
    ctx.font = `500 11px ${K.font}`;
    const ls = text.split('\n'), w = Math.max(...ls.map(s => ctx.measureText(s).width)) + 12, h = ls.length * 15 + 6;
    let bx = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    const by = y - h / 2;
    ctx.fillStyle = bg; ctx.beginPath(); ctx.roundRect ? ctx.roundRect(bx, by, w, h, 4) : ctx.rect(bx, by, w, h); ctx.fill();
    ctx.fillStyle = fg; ctx.textBaseline = 'top';
    ls.forEach((s, k) => ctx.fillText(s, bx + 6, by + 4 + k * 15));
    ctx.restore();
  }
  function barsBetween(t1, t2) { return Math.round(Math.abs(toL(t2) - toL(t1))); }
  function span(t1, t2) {
    const s = Math.abs(t2 - t1);
    if (s >= 86400) { const dd = Math.round(s / 86400); return dd >= 60 ? `${Math.round(dd / 30.4)}mo` : `${dd}d`; }
    const hh = Math.floor(s / 3600), mm = Math.round((s % 3600) / 60);
    return hh ? `${hh}h${mm ? ' ' + mm + 'm' : ''}` : `${mm}m`;
  }
  function paint(ctx, d, isSel) {
    const g = geom(d);
    if (!g) return;
    const col = hue(d.color), lw = d.width || (touch ? 2 : 1.5);
    ctx.save();
    ctx.lineWidth = lw; ctx.strokeStyle = col; ctx.lineCap = 'round';
    const line = (s, dash) => { ctx.setLineDash(dash || []); ctx.beginPath(); ctx.moveTo(s[0], s[1]); ctx.lineTo(s[2], s[3]); ctx.stroke(); };
    switch (d.type) {
      case 'trend': case 'ray': case 'hline': case 'hray': case 'vline': g.segs.forEach(s => line(s)); break;
      case 'rect': { const [l, t, r, b] = g.areas[0]; ctx.fillStyle = col + '22'; ctx.fillRect(l, t, r - l, b - t); ctx.strokeRect(l, t, r - l, b - t); break; }
      case 'channel': {
        if (g.poly) { ctx.fillStyle = col + '1A'; ctx.beginPath(); g.poly.forEach(([x, y], k) => k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath(); ctx.fill(); }
        g.segs.forEach(s => line(s));
        if (g.mid) { ctx.lineWidth = 1; line(g.mid, [4, 4]); }
        break;
      }
      case 'fib': {
        ctx.lineWidth = 1;
        for (let k = 0; k < g.levels.length - 1; k++) {
          const a = g.levels[k], b = g.levels[k + 1];
          ctx.fillStyle = b.c + '18'; ctx.fillRect(a.x1, Math.min(a.y, b.y), a.x2 - a.x1, Math.abs(b.y - a.y));
        }
        g.levels.forEach(o => {
          ctx.strokeStyle = o.c; line([o.x1, o.y, o.x2, o.y]);
          ctx.fillStyle = o.c; ctx.font = `10px ${K.monoFont}`; ctx.textBaseline = 'bottom'; ctx.textAlign = 'right';
          ctx.fillText(`${o.lv} (${fmt(o.price)})`, o.x1 - 4, o.y + 5);
        });
        ctx.strokeStyle = K.axis; line([g.handles[0].x, g.handles[0].y, g.handles[1].x, g.handles[1].y], [3, 3]);
        break;
      }
      case 'measure': {
        const [a, b] = d.pts, up = b.p >= a.p, c = up ? '#2962FF' : '#F23645';
        const [l, t, r, bt] = g.areas[0];
        ctx.fillStyle = c + '26'; ctx.fillRect(l, t, r - l, bt - t);
        ctx.strokeStyle = c; ctx.lineWidth = 1;
        const xm = (l + r) / 2, ym = (t + bt) / 2;
        line([xm, Y(a.p), xm, Y(b.p)]); line([X(a.t), ym, X(b.t), ym]);
        const ch = b.p - a.p;
        tag(ctx, xm, up ? t - 26 : bt + 26, `${sgn(ch, fmt)} (${sgn(pct(a.p, b.p), x => x.toFixed(2))}%)\n${((n) => `${n} ${n === 1 ? 'bar' : 'bars'}`)(barsBetween(a.t, b.t))}, ${span(a.t, b.t)}${volBetween(a.t, b.t)}`, '#fff', c);
        break;
      }
      case 'long': case 'short': {
        const { l, r, ye, ysl, ytp } = g.box, [e, s, t] = d.pts;
        ctx.fillStyle = 'rgba(8,153,129,0.20)'; ctx.fillRect(l, Math.min(ye, ytp), r - l, Math.abs(ytp - ye));
        ctx.fillStyle = 'rgba(242,54,69,0.20)'; ctx.fillRect(l, Math.min(ye, ysl), r - l, Math.abs(ysl - ye));
        ctx.lineWidth = 1; ctx.strokeStyle = K.axis; line([l, ye, r, ye]);
        const risk = Math.abs(e.p - s.p), reward = Math.abs(t.p - e.p), rr = risk > 0 ? reward / risk : 0;
        const xm = (l + r) / 2;
        tag(ctx, xm, ytp + (ytp < ye ? -14 : 14), `Target ${fmt(t.p)} (${sgn(pct(e.p, t.p), x => x.toFixed(2))}%)`, '#fff', '#089981');
        tag(ctx, xm, ysl + (ysl > ye ? 14 : -14), `Stop ${fmt(s.p)} (${sgn(pct(e.p, s.p), x => x.toFixed(2))}%)`, '#fff', '#F23645');
        tag(ctx, xm, ye, `${d.type === 'long' ? 'Long' : 'Short'} ${fmt(e.p)} · R:R ${rr.toFixed(2)}`, K.ink, K.menuBg);
        break;
      }
      case 'text': {
        const x = X(d.pts[0].t), y = Y(d.pts[0].p);
        ctx.font = `500 ${d.size || 13}px ${K.font}`; ctx.fillStyle = col; ctx.textBaseline = 'middle';
        const ls = String(d.text || '').split('\n');
        const w = Math.max(...ls.map(s => ctx.measureText(s).width)), h = ls.length * 17;
        ls.forEach((s, k) => ctx.fillText(s, x, y + (k - (ls.length - 1) / 2) * 17));
        d._bb = [-3, -h / 2 - 3, w + 3, h / 2 + 3];
        if (isSel) { ctx.setLineDash([3, 3]); ctx.lineWidth = 1; ctx.strokeRect(x - 3, y - h / 2 - 3, w + 6, h + 6); }
        break;
      }
    }
    if (isSel || d === draft) {
      ctx.setLineDash([]);
      g.handles.forEach(hd => {
        if (hd.x === null || hd.y === null || hd.x === undefined) return;
        ctx.beginPath(); ctx.arc(hd.x, hd.y, touch ? 7 : 5, 0, Math.PI * 2);
        ctx.fillStyle = K.bg; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = col; ctx.stroke();
      });
    }
    ctx.restore();
  }

  // The primitive: draws everything, and puts horizontal levels' prices on the price scale.
  class Layer {
    attached({ requestUpdate }) { req = requestUpdate; }
    detached() {}
    updateAllViews() {}
    paneViews() {
      return [{ zOrder: () => 'top', renderer: () => ({ draw: (target) => target.useMediaCoordinateSpace(({ context: ctx }) => {
        if (!hidden) items.forEach(d => paint(ctx, d, d === sel));
        if (draft) paint(ctx, draft, true);
        if (measure) paint(ctx, measure, false);
      }) }) }];
    }
    priceAxisViews() {
      if (hidden) return [];
      const out = [];
      const add = (price, color) => out.push({ coordinate: () => Y(price) ?? -100, text: () => fmt(price), textColor: () => '#fff', backColor: () => color, visible: () => true, tickVisible: () => true });
      items.forEach(d => {
        if (d.type === 'hline' || d.type === 'hray') add(d.pts[0].p, d.color === 'ink' ? K.axis : hue(d.color));
        else if (d === sel) d.pts.forEach(q => add(q.p, d.color === 'ink' ? K.axis : hue(d.color)));
      });
      return out;
    }
  }
  A.onMain((s) => s.attachPrimitive(new Layer()));

  // ── hit-testing ────────────────────────────────────────────────────────
  function dSeg(px, py, [x1, y1, x2, y2]) {
    const dx = x2 - x1, dy = y2 - y1, L2 = dx * dx + dy * dy;
    const u = L2 ? Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / L2)) : 0;
    return Math.hypot(px - (x1 + u * dx), py - (y1 + u * dy));
  }
  function hit(x, y) {
    if (hidden) return null;
    for (let k = items.length - 1; k >= 0; k--) {
      const d = items[k], g = geom(d);
      if (!g) continue;
      if (d === sel) for (const hd of g.handles) if (hd.x !== null && Math.hypot(hd.x - x, hd.y - y) <= HIT + 3) return { d, handle: hd.i };
      if (g.segs.some(s => dSeg(x, y, s) <= HIT)) return { d, handle: null };
      if (g.areas.some(([l, t, r, b]) => x >= l - 2 && x <= r + 2 && y >= t - 2 && y <= b + 2)) return { d, handle: null };
      if (g.poly) {
        const [a, b, c] = g.poly, inside = (x >= Math.min(a[0], b[0]) && x <= Math.max(a[0], b[0])) &&
          (y - (a[1] + (b[1] - a[1]) * (x - a[0]) / ((b[0] - a[0]) || 1))) * (y - (c[1] + (b[1] - a[1]) * (x - c[0]) / ((b[0] - a[0]) || 1))) <= 0;
        if (inside) return { d, handle: null };
      }
    }
    return null;
  }

  // ── the rail ───────────────────────────────────────────────────────────
  const ICON = {
    cursor: '<path d="M9 2v14M2 9h14" /><circle cx="9" cy="9" r="1.2" fill="currentColor" stroke="none"/>',
    trend: '<path d="M3 15L15 3"/><circle cx="3" cy="15" r="1.6"/><circle cx="15" cy="3" r="1.6"/>',
    ray: '<path d="M3 15L16 2"/><circle cx="3" cy="15" r="1.6"/><circle cx="9" cy="9" r="1.6"/>',
    hline: '<path d="M1 9h16"/><circle cx="9" cy="9" r="1.6"/>',
    hray: '<path d="M5 9h12"/><circle cx="5" cy="9" r="1.6"/>',
    vline: '<path d="M9 1v16"/><circle cx="9" cy="9" r="1.6"/>',
    channel: '<path d="M2 11L12 3M6 15L16 7"/><path d="M4 13L14 5" stroke-dasharray="2 2"/>',
    rect: '<rect x="3" y="4.5" width="12" height="9" rx="1"/>',
    fib: '<path d="M2 3h14M2 7h14M2 11h14M2 15h14" /><path d="M3 15L15 3" stroke-dasharray="2 2"/>',
    long: '<rect x="3" y="2.5" width="12" height="7" rx="1" fill="rgba(8,153,129,.35)"/><rect x="3" y="9.5" width="12" height="5" rx="1" fill="rgba(242,54,69,.35)"/>',
    short: '<rect x="3" y="3.5" width="12" height="5" rx="1" fill="rgba(242,54,69,.35)"/><rect x="3" y="8.5" width="12" height="7" rx="1" fill="rgba(8,153,129,.35)"/>',
    measure: '<path d="M2 12.5L12.5 2 16 5.5 5.5 16z"/><path d="M4.6 9.9l1.6 1.6M7 7.5l2.3 2.3M9.4 5.1L11 6.7"/>',
    text: '<path d="M4 4h10M9 4v11M7 15h4"/>',
    magnet: '<path d="M4 3v6a5 5 0 0010 0V3h-3v6a2 2 0 01-4 0V3z"/>',
    eye: '<path d="M1.5 9s2.8-5 7.5-5 7.5 5 7.5 5-2.8 5-7.5 5-7.5-5-7.5-5z"/><circle cx="9" cy="9" r="2.2"/>',
    eyeoff: '<path d="M1.5 9s2.8-5 7.5-5 7.5 5 7.5 5-2.8 5-7.5 5-7.5-5-7.5-5z"/><path d="M3 15L15 3"/>',
    trash: '<path d="M3 5h12M7 5V3h4v2M5 5l1 10h6l1-10"/>',
    undo: '<path d="M6 4L2.5 7.5 6 11"/><path d="M3 7.5h8a4 4 0 010 8H8"/>',
  };
  const svg = (k) => `<svg viewBox="0 0 18 18" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${ICON[k]}</svg>`;
  const rail = document.getElementById('rail');
  const GROUPS = [['cursor'], ['trend', 'ray', 'channel'], ['hline', 'hray', 'vline'], ['rect', 'fib'], ['long', 'short'], ['measure', 'text']];
  rail.innerHTML = GROUPS.map(g => g.map(k => `<button type="button" data-t="${k}" title="${NAMES[k]}${KEYS[k] ? ' · ' + KEYS[k] : ''}">${svg(k)}</button>`).join('')).join('<div class="rsep"></div>') +
    '<div class="rsep"></div>' +
    `<button type="button" data-a="magnet" title="Magnet: snap points to the bar's open, high, low or close">${svg('magnet')}</button>` +
    `<button type="button" data-a="hide" title="Hide all drawings">${svg('eye')}</button>` +
    `<button type="button" data-a="undo" title="Undo · Ctrl+Z (redo: Ctrl+Y)">${svg('undo')}</button>` +
    `<button type="button" data-a="clear" title="Remove all drawings on this symbol">${svg('trash')}</button>`;
  function syncRail() {
    rail.querySelectorAll('[data-t]').forEach(b => b.classList.toggle('on', b.dataset.t === tool));
    rail.querySelector('[data-a="magnet"]').classList.toggle('on', magnet);
    const hb = rail.querySelector('[data-a="hide"]');
    hb.classList.toggle('on', hidden); hb.innerHTML = svg(hidden ? 'eyeoff' : 'eye');
    hb.title = hidden ? 'Show drawings' : 'Hide all drawings';
    rail.querySelector('[data-a="undo"]').disabled = !undo.length;
    rail.querySelector('[data-a="clear"]').disabled = !items.length;
    el.classList.toggle('drawing', tool !== 'cursor');
    if (A.onTool) A.onTool(tool);
    A.setStatus && A.setStatus(tool !== 'cursor' ? `${NAMES[tool]}: ${NPTS[tool] === 1 ? 'click a point' : NPTS[tool] === 3 ? 'click three points' : 'click two points, or drag'} · Esc to cancel` : '');
  }
  // the volume traded over the bars measured, those a replay hides left out
  function volBetween(ta, tb) {
    const x = Math.round(toL(ta)), y = Math.round(toL(tb)), lo = Math.max(0, Math.min(x, y) + 1), hi = Math.min(A.lastIndex(), Math.max(x, y));
    let v = 0; for (let k = lo; k <= hi; k++) v += (p.vols[k] && p.vols[k].value) || 0;
    if (!v) return '';
    const u = v >= 1e9 ? [1e9, 'B'] : v >= 1e6 ? [1e6, 'M'] : v >= 1e3 ? [1e3, 'K'] : [1, ''];
    return `\nVol ${(v / u[0]).toFixed(u[1] ? 2 : 0)}${u[1]}`;
  }
  function setTool(t) { tool = t; draft = null; if (t !== 'cursor') { sel = null; bar.hidden = true; } syncRail(); redraw(); if (A.closeRail && t !== 'cursor') A.closeRail(); }
  A.setTool = (t) => setTool(t === tool ? 'cursor' : t);
  rail.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    if (b.dataset.t) setTool(b.dataset.t === tool ? 'cursor' : b.dataset.t);
    const a = b.dataset.a;
    if (a === 'magnet') { magnet = !magnet; A.LS.set('anumaan.magnet', magnet ? '1' : '0'); }
    if (a === 'hide') { hidden = !hidden; sel = null; bar.hidden = true; keepTab(); }
    if (a === 'undo') doUndo();
    if (a === 'clear' && items.length && confirm(`Remove all ${items.length} drawing${items.length > 1 ? 's' : ''} on ${A.title.name}?`)) { snap(); items = []; sel = null; bar.hidden = true; save(); }
    syncRail(); redraw(); chart.applyOptions({});
  });
  function doUndo(from = undo, to = redo) {
    if (!from.length) return;
    to.push(JSON.stringify(items)); items = JSON.parse(from.pop()); sel = null; bar.hidden = true; save(); syncRail(); redraw(); chart.applyOptions({});
  }

  // ── the floating bar of a selected drawing: colour, width, delete ──────
  const bar = A.mk('dbar', wrapEl);
  bar.hidden = true;
  const CNAME = ['Blue', 'Red', 'Green', 'Amber', 'Violet', 'Ink'];
  const LEVEL = ['hline', 'hray'];
  function showBar() {
    if (!sel) { bar.hidden = true; return; }
    const lv = LEVEL.includes(sel.type);
    bar.innerHTML = COLORS.map((c, k) => `<button type="button" class="sw${(sel.color || K.accent) === c ? ' on' : ''}" data-c="${c}" title="${CNAME[k]}" aria-label="${CNAME[k]}" style="--c:${hue(c)}"></button>`).join('') +
      (lv ? `<span class="bsep"></span><input class="dpx" type="number" step="any" value="${+sel.pts[0].p.toFixed(p.decimals)}" title="Price: type one and press Enter" aria-label="Price">` +
        (A.alert ? '<button type="button" data-al="1" title="Alert when price crosses this line">Alert</button>' : '') : '') +
      (sel.type === 'fib' ? `<span class="bsep"></span><button type="button" data-x="1" class="${sel.ext ? 'on' : ''}" title="Extensions: 1.272, 1.618 and 2.618 of the move">Ext</button>` : '') +
      (['text', 'long', 'short', 'measure'].includes(sel.type) ? '' : `<span class="bsep"></span><button type="button" data-w="1" title="Line width">${(sel.width || 1.5)}px</button>`) +
      (sel.type === 'text' ? `<span class="bsep"></span><button type="button" data-e="1" title="Edit the text">Edit</button>` : '') +
      `<span class="bsep"></span><button type="button" data-dup="1" title="Duplicate">Copy</button><button type="button" data-del="1" title="Remove · Delete">${svg('trash')}</button>`;
    bar.hidden = false;
  }
  bar.addEventListener('pointerdown', (ev) => ev.stopPropagation());
  bar.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b || !sel) return;
    if (b.dataset.al) { A.alert(Math.round(sel.pts[0].p / p.mintick) * p.mintick); return; }
    snap();
    if (b.dataset.x) sel.ext = !sel.ext;
    if (b.dataset.dup) {                    // beside the first: ten pixels down, and a few bars on where time matters
      const { _bb, ...d } = sel, q = JSON.parse(JSON.stringify(d)), dt = d.type === 'hline' ? 0 : 4;
      q.id = uid();
      q.pts = q.pts.map(a => { const y = Y(a.p), v = y === null || d.type === 'vline' ? null : A.getMain().coordinateToPrice(y + 14); return { t: dt ? toT(toL(a.t) + dt) : a.t, p: v === null ? a.p : v }; });
      items.push(q); sel = q;
    }
    if (b.dataset.c) sel.color = b.dataset.c;
    if (b.dataset.w) sel.width = ({ 1: 1.5, 1.5: 2.5, 2.5: 4, 4: 1 })[sel.width || 1.5] || 1.5;
    if (b.dataset.e) { undo.pop(); editText(sel); return; }
    if (b.dataset.del) { items = items.filter(d => d !== sel); sel = null; }
    save(); showBar(); syncRail(); redraw();
  });

  bar.addEventListener('keydown', (ev) => {
    if (!ev.target.matches || !ev.target.matches('.dpx')) return;
    ev.stopPropagation();
    if (ev.key === 'Escape') { ev.target.blur(); showBar(); }
    if (ev.key !== 'Enter' || !sel) return;
    const v = Number(ev.target.value);
    if (!(v > 0) && !(p.c.some(x => x <= 0) && Number.isFinite(v))) { showBar(); return; }
    snap(); sel.pts[0].p = v; save(); showBar(); syncRail(); redraw(); chart.applyOptions({});
  });

  // ── text entry, in place ───────────────────────────────────────────────
  function editText(d, fresh) {
    const inp = A.mk('dtext', wrapEl);
    const box = document.createElement('textarea');
    inp.appendChild(box);
    box.value = d.text || '';
    inp.style.left = Math.max(4, X(d.pts[0].t) - 4) + 'px';
    inp.style.top = Math.max(4, Y(d.pts[0].p) - 16) + 'px';
    box.focus();
    let done = false;
    const close = (ok) => {
      if (done) return; done = true;
      const v = box.value.trim();
      inp.remove();
      if (ok && v) { if (!fresh) snap(); d.text = v; if (fresh) { snap(); items.push(d); } sel = d; save(); showBar(); }
      else if (!fresh && ok && !v) { snap(); items = items.filter(x => x !== d); sel = null; save(); showBar(); }
      syncRail(); redraw();
    };
    box.addEventListener('keydown', (ev) => {
      ev.stopPropagation();
      if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); close(true); }
      if (ev.key === 'Escape') close(false);
    });
    box.addEventListener('blur', () => close(true));
  }

  // ── pointer: drawing, selecting, dragging ──────────────────────────────
  let grab = false, drag = null, downAt = null;
  const local = (ev) => { const r = el.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  const inPlot = (x, y) => x >= 0 && x <= plotW() && y >= 0 && y <= paneH();

  function finishDraft() {
    if (!draft) return;
    if (draft.type === 'measure') { measure = draft; draft = null; setTool('cursor'); return; }
    snap(); items.push(draft); sel = draft; draft = null; save(); setTool('cursor'); showBar();
  }
  function startDraft(pt) {
    const t = tool, base = { id: uid(), type: t, color: K.accent };
    // the box opens once the press is over: opened during it, the browser's own focus change took the keys away and
    // what was typed went to the page's search
    if (t === 'text') { setTool('cursor'); const d = { ...base, color: 'ink', pts: [pt] }; window.addEventListener('pointerup', () => setTimeout(() => editText(d, true), 0), { once: true }); return; }
    if (t === 'long' || t === 'short') {
      const L = toL(pt.t), t2 = toT(L + Math.max(12, Math.round(((ts().getVisibleLogicalRange() || { from: 0, to: 100 }).to - (ts().getVisibleLogicalRange() || { from: 0 }).from) / 6)));
      const cn = A.coneNow ? A.coneNow() : p.cone;       // in replay, the replay bar's cone
      const cs = cn && cn.on ? (t === 'long' ? cn.stopL : cn.stopS) : null;
      let stop = cs !== null && cs !== undefined && (t === 'long' ? cs < pt.p : cs > pt.p) ? cs : pt.p * (t === 'long' ? 0.97 : 1.03);
      const target = pt.p + 2 * (pt.p - stop);
      draft = { ...base, pts: [pt, { t: t2, p: stop }, { t: t2, p: target }] };
      finishDraft(); return;
    }
    draft = { ...base, pts: [pt, { ...pt }] };
    if (NPTS[t] === 1) { draft.pts = [pt]; finishDraft(); return; }
    draft._n = 1;
  }

  function onDown(ev) {
    if (ev.button !== undefined && ev.button !== 0 && ev.pointerType === 'mouse') return;
    const [x, y] = local(ev);
    grab = false;
    if (!inPlot(x, y)) return;
    if (measure) { measure = null; redraw(); }
    if (tool === 'cursor' && ev.shiftKey && ev.pointerType === 'mouse') tool = 'measure';
    if (tool !== 'cursor') {
      grab = true;
      const pt = pointAt(x, y);
      if (!pt) return;
      downAt = [x, y];
      if (!draft) startDraft(pt);
      else {                                  // a later click of a click-click drawing
        draft.pts[draft._n] = pt; draft._n += 1;
        if (draft._n >= NPTS[draft.type]) finishDraft(); else draft.pts[draft._n] = { ...pt };
      }
      redraw(); return;
    }
    const h = hit(x, y);
    if (h) {
      grab = true;
      sel = h.d; showBar();
      const redone = redo.slice(); snap();
      drag = { redone, d: h.d, handle: h.handle, x0: x, y0: y, orig: JSON.parse(JSON.stringify(h.d.pts)), moved: false };
      redraw();
    } else if (sel) { sel = null; showBar(); redraw(); }
  }
  function onMove(ev) {
    const [x, y] = local(ev);
    if (draft && draft._n !== undefined) {
      const pt = pointAt(x, y);
      if (pt) { draft.pts[draft._n] = pt; redraw(); }
      return;
    }
    if (drag) {
      drag.moved = drag.moved || Math.hypot(x - drag.x0, y - drag.y0) > 2;
      const d = drag.d, o = drag.orig;
      if (drag.handle === null) {
        const dL = Math.round((ts().coordinateToLogical(x) ?? 0) - (ts().coordinateToLogical(drag.x0) ?? 0)), dy = y - drag.y0;
        d.pts = o.map(q => {
          const ny = Y(q.p), np = ny === null ? q.p : A.getMain().coordinateToPrice(ny + dy);
          return { t: d.type === 'hline' ? q.t : toT(toL(q.t) + dL), p: d.type === 'vline' ? q.p : (np ?? q.p) };
        });
      } else {
        const pt = pointAt(x, y);
        if (!pt) return;
        const i = drag.handle;
        if (d.type === 'hline') d.pts[0] = { t: o[0].t, p: pt.p };
        else if (d.type === 'vline') d.pts[0] = { t: pt.t, p: o[0].p };
        else if (d.type === 'rect' && i >= 2) {
          if (i === 2) { d.pts[1] = { t: pt.t, p: o[1].p }; d.pts[0] = { t: o[0].t, p: pt.p }; }
          else { d.pts[0] = { t: pt.t, p: o[0].p }; d.pts[1] = { t: o[1].t, p: pt.p }; }
        } else if (d.type === 'long' || d.type === 'short') {
          // the stop stays on its side of the entry and the target on the other: past it, R:R means nothing
          const up = d.type === 'long' ? 1 : -1, m = p.mintick, over = (a, b) => (up * (a - b) >= m ? a : b + up * m);
          if (i === 0) d.pts[0] = { t: pt.t, p: over(d.pts[2].p, pt.p) === d.pts[2].p ? over(pt.p, d.pts[1].p) : d.pts[2].p - up * m };
          else { d.pts[i] = { t: pt.t, p: i === 2 ? over(pt.p, d.pts[0].p) : up * (d.pts[0].p - pt.p) >= m ? pt.p : d.pts[0].p - up * m }; d.pts[3 - i] = { t: pt.t, p: d.pts[3 - i].p }; }
        } else d.pts[i] = pt;
      }
      redraw(); return;
    }
    if (tool === 'cursor' && !touch) {
      const h = inPlot(x, y) ? hit(x, y) : null;
      el.style.cursor = h ? (h.handle !== null ? 'grab' : 'pointer') : '';
    }
  }
  function onUp(ev) {
    if (draft && draft._n !== undefined && downAt) {
      const [x, y] = local(ev);
      if (Math.hypot(x - downAt[0], y - downAt[1]) > 6 && draft._n === 1) {   // drag to draw
        draft._n = 2;
        if (NPTS[draft.type] === 2) finishDraft(); else draft.pts[2] = { ...draft.pts[1] };
      }
    }
    downAt = null;
    if (drag) { if (!drag.moved) { undo.pop(); redo.push(...drag.redone); } else { save(); showBar(); } drag = null; syncRail(); }
    grab = false;
  }
  el.addEventListener('pointerdown', onDown, true);
  window.addEventListener('pointermove', onMove, true);
  window.addEventListener('pointerup', onUp, true);
  // the chart library pans on mousedown and touchstart: a press that draws or drags a drawing is kept from it
  const block = (ev) => { if (grab || (tool !== 'cursor' && inPlot(...local(ev.touches ? ev.touches[0] : ev)))) { ev.stopPropagation(); if (ev.cancelable && ev.type === 'touchstart') ev.preventDefault(); } };
  el.addEventListener('mousedown', block, true);
  el.addEventListener('touchstart', block, { capture: true, passive: false });
  el.addEventListener('touchmove', (ev) => { if (grab || drag || (draft && draft._n !== undefined)) { ev.stopPropagation(); if (ev.cancelable) ev.preventDefault(); } }, { capture: true, passive: false });
  el.addEventListener('dblclick', (ev) => {
    const [x, y] = local(ev); const h = hit(x, y);
    if (h && h.d.type === 'text') { ev.stopPropagation(); editText(h.d); }
    else if (h) ev.stopPropagation();
  }, true);

  // ── keys, as TradingView's ─────────────────────────────────────────────
  function onKey(ev) {
    const t = ev.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
    if (typing) return;
    const k = ev.code;
    if (ev.altKey && !ev.ctrlKey && !ev.metaKey) {
      const m = { KeyT: 'trend', KeyH: 'hline', KeyJ: 'hray', KeyV: 'vline', KeyF: 'fib' }[k] || (ev.shiftKey && k === 'KeyR' ? 'rect' : null);
      if (m) { ev.preventDefault(); setTool(m); return; }
    }
    if (ev.key === 'Escape') { if (tool !== 'cursor' || draft) setTool('cursor'); else if (sel) { sel = null; showBar(); } measure = null; redraw(); }
    if ((ev.key === 'Delete' || ev.key === 'Backspace') && sel) { ev.preventDefault(); snap(); items = items.filter(d => d !== sel); sel = null; save(); showBar(); syncRail(); redraw(); }
    if ((ev.ctrlKey || ev.metaKey) && (k === 'KeyZ' || k === 'KeyY')) { ev.preventDefault(); if (k === 'KeyY' || ev.shiftKey) doUndo(redo, undo); else doUndo(); }
  }
  window.addEventListener('keydown', onKey);
  try {
    const P = window.parent;
    if (P.__anumaanToolKeys) P.document.removeEventListener('keydown', P.__anumaanToolKeys);
    P.__anumaanToolKeys = onKey;
    P.document.addEventListener('keydown', onKey);
  } catch (e) { /* not our page */ }

  A.drawings = () => items;
  A.drawing = () => tool !== 'cursor' || !!draft || !!sel || !!grab || !!drag;
  syncRail();
})();
