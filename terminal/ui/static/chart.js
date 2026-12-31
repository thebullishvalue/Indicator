/* Anumaan on Lightweight Charts. Reads window.ANUMAAN = {p, tokens, title, height}.
   Pane 0: candles, volume, the script's overlays and its drawings. Pane 1: the Anumaan pane.
   Drawings are primitives positioned in bar indices (logical) and prices, as the Pine script positions them. */
(function () {
  const { p, tokens: K, title, height } = window.ANUMAAN;
  // Which chart of a layout is the active one is the page's to say (#an-pane), not this chart's own data: a chart made
  // active is the same document, so it is not loaded again.
  const paneMark = () => { try { return window.frameElement && window.frameElement.isConnected ? window.parent.document.getElementById('an-pane') : null; } catch (e) { return null; } };
  const isMulti = title.pane !== null && title.pane !== undefined;
  Object.defineProperty(title, 'active', { get: () => { const m = paneMark(); return isMulti ? !!m && m.dataset.i === String(title.pane) : !m; } });
  // Keys pressed on the page go to the active chart; each chart has one handler there per name, the last render's.
  const pageKeys = (name, fn) => {
    window.addEventListener('keydown', fn);
    try {
      const P = window.parent, k = '__anumaan' + name + (title.pane ?? ''), h = (ev) => { if (title.active) fn(ev); };
      if (P[k]) P.document.removeEventListener('keydown', P[k]);
      P[k] = h;
      P.document.addEventListener('keydown', h);
    } catch (e) { /* a page that is not ours: no shortcut */ }
  };
  // names and symbols reach the page as text: they can come from a link or a shared workspace
  const esc = (s) => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // ── this browser's storage, stamped: every write records when it was made (anumaan.ts), so the page's workspace
  // store can merge this browser's copy with another device's key by key, the later write winning. The page hands the
  // chart the workspace's copies this browser lacks or holds older ones of (ANUMAAN.ws); a read takes the newer.
  const LS = (() => {
    const TS = 'anumaan.ts', SRV = window.ANUMAAN.ws || {};
    const tsm = () => { try { return JSON.parse(localStorage.getItem(TS) || '{}') || {}; } catch (e) { return {}; } };
    const put = (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* blocked */ } };
    const stamp = (k, t) => { try { const m = tsm(); m[k] = t; localStorage.setItem(TS, JSON.stringify(m)); } catch (e) { /* blocked */ } };
    return {
      get(k) {
        let v = null;
        try { v = localStorage.getItem(k); } catch (e) { return SRV[k] ? SRV[k].v : null; }
        const s = SRV[k];
        if (s && s.t > (tsm()[k] || 0)) { put(k, s.v); stamp(k, s.t); return s.v; }
        return v;
      },
      set(k, v) { put(k, v); stamp(k, Date.now()); },
      json(k, d) { try { const v = this.get(k); return v === null || v === undefined ? d : JSON.parse(v); } catch (e) { return d; } },
    };
  })();
  // unpack the compact payload: per-bar series are {v, c} aligned with its times, colours indices into its colours
  const PER_BAR = ['cols', 'bandU', 'bandD', 'tT', 'tL', 'tR', 'tM', 'tS', 'proofF', 'proofH', 'landU', 'landD', 'stopLh', 'stopSh', 'midl', 'vwap', 'sma50', 'sma200', 'vols'];
  function unpack(q) {
    const U = (o) => q.times.map((t, i) => (o.v[i] === null || o.v[i] === undefined) ? { time: t } :
      (o.c ? { time: t, value: o.v[i], color: q.colours[o.c[i]] } : { time: t, value: o.v[i] }));
    q.bars = q.times.map((t, i) => ({ time: t, open: q.o[i], high: q.h[i], low: q.l[i], close: q.c[i] }));
    PER_BAR.forEach(k => { q[k] = U(q[k]); });
    Object.keys(q.trails).forEach(k => { q.trails[k] = U(q.trails[k]); });
    q.read = q.bars.length;                          // the bars the script has read: on live prices the chart grows past them
    return q;
  }
  unpack(p);
  const LW = LightweightCharts;
  // ── replay's cut: every series indexed by bar is fed through feed(), so replay can show the bars up to one bar and
  // leave the rest as whitespace. The time scale keeps every bar's slot, so bar indices, drawings and the view hold.
  let cut = null;                                   // null: every bar; k: bars 0..k
  const fed = new Map();
  const clip = (data) => cut === null ? data : data.map((d, i) => (i <= cut ? d : { time: d.time }));
  // what a series draws is given as a function where it lives in p, so that the chart can be fed again when p has grown
  const dataOf = (d) => (typeof d === 'function' ? d() : d);
  // a line that is switched off has a place for each bar and nothing in any: the chart is given no rows, not five thousand empty ones
  const rowsOf = (data) => { const a = clip(dataOf(data)); return a.some(d => d.value !== undefined || d.open !== undefined) ? a : []; };
  function feed(sr, data) { fed.set(sr, data); sr.setData(rowsOf(data)); return sr; }
  const el = document.getElementById('chart');
  el.style.height = '100%';                 // the frame's height is set by the page; the strip above takes its share
  const dec = p.decimals;
  // the family's sign: a figure that rounds to zero carries none
  const signed = (x, f) => { const s = f(Math.abs(x)); return (/[1-9]/.test(s) ? (x > 0 ? '+' : '\u2212') : '') + s; };
  const nf = (k) => new Intl.NumberFormat('en-US', { minimumFractionDigits: k, maximumFractionDigits: k }), NF = nf(dec), NF2 = nf(2);      // made once: the scales ask for thousands of figures
  const fmtPx = (x) => (x === null || x === undefined || Number.isNaN(x)) ? '—' :
    NF.format(x).replace('-', '\u2212');   // the family's minus
  // each scale in its own figures: prices in the symbol's decimals, the script's and the studies' panes in two
  const fmt2 = (x) => { const s = NF2.format(Math.abs(x)); return (x < 0 && /[1-9]/.test(s) ? '\u2212' : '') + s; };
  const priceFmt = { type: 'custom', minMove: p.mintick, formatter: fmtPx }, paneFmt = { type: 'custom', minMove: 0.01, formatter: fmt2 };
  const fmtVol = (v) => v >= 1e9 ? (v / 1e9).toFixed(2) + 'B' : v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1e3 ? (v / 1e3).toFixed(2) + 'K' : v.toFixed(0);

  const chart = LW.createChart(el, {
    autoSize: true,
    layout: {
      background: { type: 'solid', color: K.bg }, textColor: K.axis, fontFamily: K.font, fontSize: 12,
      attributionLogo: false,          // the licence's link to tradingview.com is in the page footer
      panes: { separatorColor: K.separator, separatorHoverColor: K.separatorHover, enableResize: true },
    },
    grid: { vertLines: { color: K.grid }, horzLines: { color: K.grid } },
    crosshair: { mode: LW.CrosshairMode.Normal,
      vertLine: { color: K.crosshair, style: LW.LineStyle.LargeDashed, labelBackgroundColor: K.crosshairLabel },
      horzLine: { color: K.crosshair, style: LW.LineStyle.LargeDashed, labelBackgroundColor: K.crosshairLabel } },
    rightPriceScale: { borderColor: K.border, scaleMargins: { top: 0.08, bottom: 0.06 } },
    timeScale: { borderColor: K.border, timeVisible: p.intraday, secondsVisible: false, rightOffset: 6, barSpacing: 7, minBarSpacing: 0.5 },
    // a finger moving up or down scrolls the page, sideways the chart; the price scale itself still stretches prices
    handleScroll: { vertTouchDrag: !matchMedia('(pointer: coarse)').matches },
  });

  // ── pane 0 ─────────────────────────────────────────────────────────────
  // The main series, in the chart type chosen in the strip (studies.js), remembered in this browser. Everything that
  // hangs on it (markers, the script's drawings, the drawing tools) registers with onMain and is attached again when
  // the type changes.
  const TYPE_KEY = 'anumaan.chart.type';
  const TYPES = ['candles', 'hollow', 'bars', 'ha', 'line', 'area'];
  let chartType = 'candles';
  { const t = LS.get(TYPE_KEY); if (TYPES.includes(t)) chartType = t; }
  const traded = p.vols.slice(-250).some(v => v.value > 0);
  const whitespace = () => p.future.map(t => ({ time: t }));
  const pf = { priceFormat: priceFmt, priceLineStyle: LW.LineStyle.Dotted };
  function heikin() {
    const out = []; let po = null, pc = null;
    p.bars.forEach(b => {
      const c = (b.open + b.high + b.low + b.close) / 4, o = po === null ? (b.open + b.close) / 2 : (po + pc) / 2;
      out.push({ time: b.time, open: o, high: Math.max(b.high, o, c), low: Math.min(b.low, o, c), close: c });
      po = o; pc = c;
    });
    return out;
  }
  let candles = null;
  const attachers = [];
  function mainData(type) {
    if (type === 'line' || type === 'area') return p.bars.map(b => ({ time: b.time, value: b.close })).concat(whitespace());
    const up = K.candleUp, dn = K.candleDown;
    let data = type === 'ha' ? heikin() : p.bars;
    if (type === 'hollow') data = p.bars.map((b, i) => {
      const c = i && b.close < p.bars[i - 1].close ? dn : up;      // colour by the close against the last; hollow when it closed up on its open
      return Object.assign({}, b, b.close >= b.open ? { color: 'rgba(0,0,0,0)', borderColor: c, wickColor: c } : { color: c, borderColor: c, wickColor: c });
    });
    return data.concat(whitespace());
  }
  function buildMain(type) {
    if (candles) { fed.delete(candles); chart.removeSeries(candles); }
    const up = K.candleUp, dn = K.candleDown;
    if (type === 'bars') {
      candles = chart.addSeries(LW.BarSeries, Object.assign({ upColor: up, downColor: dn, thinBars: false }, pf), 0);
      feed(candles, () => mainData(type));
    } else if (type === 'line' || type === 'area') {
      candles = type === 'line'
        ? chart.addSeries(LW.LineSeries, Object.assign({ color: K.accent, lineWidth: 2 }, pf), 0)
        : chart.addSeries(LW.AreaSeries, Object.assign({ lineColor: K.accent, lineWidth: 2, topColor: K.accentFill.replace(/[\d.]+\)$/, '0.32)'), bottomColor: K.accentFill.replace(/[\d.]+\)$/, '0.0)') }, pf), 0);
      feed(candles, () => mainData(type));
    } else {
      candles = chart.addSeries(LW.CandlestickSeries, Object.assign({ upColor: up, downColor: dn, borderVisible: type === 'hollow', borderUpColor: up, borderDownColor: dn,
        wickUpColor: up, wickDownColor: dn }, pf), 0);
      feed(candles, () => mainData(type));
    }
    attachers.forEach(f => f(candles));
  }
  const onMain = (f) => { attachers.push(f); if (candles) f(candles); };

  let vol = null;
  if (p.showVolume) {
    vol = chart.addSeries(LW.HistogramSeries, { priceScaleId: 'vol', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false }, 0);
    feed(vol, () => p.vols);
    chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 }, visible: false });
  }

  const quiet = { lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false };
  const addLine = (data, color, opts = {}) => {
    const sr = chart.addSeries(LW.LineSeries, Object.assign({ color, lineWidth: 1, priceFormat: opts.pane ? paneFmt : priceFmt }, quiet, opts), opts.pane || 0);
    feed(sr, data);
    return sr;
  };
  addLine(() => p.sma200, p.sma200Color, { lineWidth: 2 });      // the moving averages first: every other line is drawn over them
  addLine(() => p.sma50, p.sma50Color);
  addLine(() => p.landU, p.landColor);
  addLine(() => p.landD, p.landColor);
  addLine(() => p.stopLh, p.stopLhColor, { lineType: LW.LineType.WithSteps });
  addLine(() => p.stopSh, p.stopShColor, { lineType: LW.LineType.WithSteps });
  addLine(() => p.midl, p.midColor);
  if (p.trails.vah) { addLine(() => p.trails.vah, p.trailVA); addLine(() => p.trails.val, p.trailVA); addLine(() => p.trails.poc, p.trailPOC); }
  addLine(() => p.vwap, p.vwapColor);
  // the script's marks, and in replay the paper trades' (replay.js); in replay only the marks up to the replay bar
  let markersApi = null, extraMarkers = [];
  const markersNow = () => {
    const tc = cut === null ? Infinity : p.times[cut];
    return p.markers.filter(m => m.time <= tc).concat(extraMarkers).sort((a, b) => a.time - b.time);
  };
  onMain((s) => { markersApi = LW.createSeriesMarkers(s, markersNow()); });

  // the forward cone as the script would have drawn it standing on bar t (replay)
  let coneCache = [null, null];
  function coneAt(t) {
    const cs = p.coneSeries;
    if (!cs || t === null || t === undefined || !cs.ok[t] || cs.sig[t] === null || cs.stopL[t] === null || cs.stopS[t] === null) return { on: false };
    if (coneCache[0] === t) return coneCache[1];
    const Hh = cs.H, sig = cs.sig[t], qU = cs.qU[t], qD = cs.qD[t], cl = p.c[t], segs = [];
    for (let i = 1; i <= Hh; i++) {
      const w0 = sig * Math.sqrt(i - 1), w1 = sig * Math.sqrt(i);
      segs.push([t + i - 1, cl * Math.exp(qU * w0), t + i, cl * Math.exp(qU * w1)]);
      segs.push([t + i - 1, cl * Math.exp(-qD * w0), t + i, cl * Math.exp(-qD * w1)]);
    }
    const stopL = cs.stopL[t], stopS = cs.stopS[t];
    const out = { on: true, segs, color: cs.color, stopL, stopS, x0: t, x1: t + Hh, stopLc: cs.stopLc, stopSc: cs.stopSc,
      topY: Math.max(stopS, cs.upper[t] ?? stopS), botY: Math.min(stopL, cs.lower[t] ?? stopL), tagX: t + Math.min(Hh, 10), tagC: cs.tagC,
      topTxt: 'short stop ' + fmtPx(stopS), botTxt: 'long stop ' + fmtPx(stopL) };
    coneCache = [t, out];
    return out;
  }
  const VP_PX = () => ((document.getElementById('chart').clientWidth || window.innerWidth) < 640 ? 1.1 : 3.6);
  const NO_PROFILE = { boxes: [], lines: [], tags: [] };

  // ── drawings: the profile, its levels and tags, the cone and the stops ──
  class Drawing {
    constructor(spec, z) { this.spec = spec; this.z = z; }
    attached({ chart: c, series, requestUpdate }) { this.c = c; this.s = series; this.req = requestUpdate; }
    detached() {}
    updateAllViews() {}
    autoscaleInfo() {
      const cn = cut === null ? this.spec.cone : coneAt(cut);
      if (this.z === 'top' && cn && cn.on) return { priceRange: { minValue: cn.botY, maxValue: cn.topY } };
      return null;
    }
    paneViews() {
      const self = this;
      return [{ zOrder: () => self.z, renderer: () => ({ draw: (target) => target.useMediaCoordinateSpace(({ context: ctx }) => self.draw(ctx)) }) }];
    }
    X(i) { return this.c.timeScale().logicalToCoordinate(i); }
    // The profile stands to the right of the last bar, and its width is volume, not time: it is drawn in its own unit
    // there, so that it does not take the candles' room or swell with the zoom. The cone keeps the bars' own scale.
    XP(i) {
      const last = p.read - 1;                       // drawn for the last bar read; it stands beside the last bar there is
      if (i <= last) return this.X(i);
      const x = this.X(p.bars.length - 1);
      return x === null ? null : x + (i - last) * Math.min(VP_PX(), this.c.timeScale().options().barSpacing);
    }
    Y(v) { return this.s.priceToCoordinate(v); }
    seg(x1, y1, x2, y2, color, width, style, prof) {
      const a = prof ? this.XP(x1) : this.X(x1), b = prof ? this.XP(x2) : this.X(x2), ya = this.Y(y1), yb = this.Y(y2);
      if (a === null || b === null || ya === null || yb === null) return;
      const ctx = this.ctx;
      ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = width || 1;
      ctx.setLineDash(style === 'dotted' ? [1, 2] : style === 'dashed' ? [4, 3] : []);
      ctx.beginPath(); ctx.moveTo(a, ya); ctx.lineTo(b, yb); ctx.stroke(); ctx.restore();
    }
    label(x, y, text, color, bg, style, at) {
      const px = style === 'left' ? this.XP(x) : this.X(x), py = this.Y(y);
      if (px === null || py === null) return;
      const ctx = this.ctx;
      ctx.save(); ctx.font = `12px ${K.monoFont}`;
      const linesT = String(text).split('\n');
      const w = Math.max(...linesT.map(t => ctx.measureText(t).width)) + 8, lh = 12, hgt = lh * linesT.length + 3;
      let bx = px, by = (at ?? py) - hgt / 2;
      if (style === 'left') { bx = px + 5; }
      if (style === 'lower_right') { bx = px - w; by = py - hgt - 2; }
      if (style === 'upper_right') { bx = px - w; by = py + 2; }
      if (style === 'plain') { bx = px + 2; }
      if (bg) {
        ctx.fillStyle = bg;
        ctx.beginPath();
        if (style === 'left') { ctx.moveTo(px, py); ctx.lineTo(bx, (at ?? py) - 4); ctx.lineTo(bx, (at ?? py) + 4); ctx.closePath(); ctx.fill(); }
        ctx.beginPath(); ctx.roundRect ? ctx.roundRect(bx, by, w, hgt, 2) : ctx.rect(bx, by, w, hgt); ctx.fill();
      }
      ctx.fillStyle = color; ctx.textBaseline = 'top';
      linesT.forEach((t, k) => ctx.fillText(t, bx + 4, by + 2 + k * lh));
      ctx.restore();
    }
    box(b) {
      const x1 = this.XP(b.x1), x2 = this.XP(b.x2), y1 = this.Y(b.y1), y2 = this.Y(b.y2);
      if (x1 === null || x2 === null || y1 === null || y2 === null) return;
      const ctx = this.ctx;
      const L = Math.min(x1, x2), T = Math.min(y1, y2), W = Math.abs(x2 - x1), Hh = Math.max(1, Math.abs(y2 - y1));
      if (b.fill) { ctx.fillStyle = b.fill; ctx.fillRect(L, T, W, Hh); }
      if (b.border) { ctx.strokeStyle = b.border; ctx.lineWidth = 1; ctx.strokeRect(L + 0.5, T + 0.5, W - 1, Hh - 1); }
    }
    draw(ctx) {
      this.ctx = ctx;
      // in replay the profile, its levels and tags are hidden (they are the last bar's), and the cone is the replay bar's
      const sp = cut === null ? this.spec : { profile: NO_PROFILE, cone: coneAt(cut) };
      if (this.z === 'bottom') {                       // the value-area band sits beneath the candles
        (sp.profile.boxes || []).filter(b => b.kind === 'va').forEach(b => this.box(b));
        return;
      }
      if (this.z === 'normal') {                       // the cone's lines render beneath the profile's rows
        const cn = sp.cone;
        if (cn && cn.on) {
          cn.segs.forEach(s => this.seg(s[0], s[1], s[2], s[3], cn.color, 1, 'solid'));
          this.seg(cn.x0, cn.stopL, cn.x1, cn.stopL, cn.stopLc, 1, 'dashed');
          this.seg(cn.x0, cn.stopS, cn.x1, cn.stopS, cn.stopSc, 1, 'dashed');
        }
        (sp.profile.lines || []).forEach(l => this.seg(l.x1, l.y, l.x2, l.y, l.color, l.width, l.style, true));
        return;
      }
      (sp.profile.boxes || []).filter(b => b.kind !== 'va').forEach(b => this.box(b));
      // The words are in ink: in the level's own hue they read at 3 to 4:1. The tint and the line carry the hue.
      // price tags closer than their own height are moved apart, each still pointing at its price
      const tags = (sp.profile.tags || []).map(t => ({ t, y: this.Y(t.y) })).filter(o => o.y !== null).sort((a, b) => a.y - b.y);
      const runs = [];
      tags.forEach(o => {
        let g = { items: [o], mid: o.y };
        while (runs.length) {
          const q = runs[runs.length - 1], reach = (q.items.length + g.items.length) * 8;
          if (g.mid - q.mid >= reach) break;
          runs.pop();
          const items = q.items.concat(g.items);
          g = { items, mid: items.reduce((s, v) => s + v.y, 0) / items.length };
        }
        runs.push(g);
      });
      runs.forEach(g => g.items.forEach((o, k) => this.label(o.t.x, o.t.y, o.t.text, K.ink, o.t.bg, 'left', g.mid + (k - (g.items.length - 1) / 2) * 16)));
      const cn = sp.cone;
      if (cn && cn.on) {
        this.label(cn.tagX, cn.topY, cn.topTxt, K.axis, null, 'lower_right');
        this.label(cn.tagX, cn.botY, cn.botTxt, K.axis, null, 'upper_right');
      }
    }
  }
  onMain((s) => ['bottom', 'normal', 'top'].forEach(z => s.attachPrimitive(new Drawing({ get profile() { return p.profile; }, get cone() { return p.cone; } }, z))));
  buildMain(chartType);

  // ── pane 1: Anumaan ───────────────────────────────────────────────────
  const P1 = 1;
  let pane1Series;
  if (p.pane === 'Surprise') {
    if (p.tapes) {
      [['tT', 'tT'], ['tL', 'tL'], ['tR', 'tR'], ['tM', 'tM'], ['tS', 'tS']].forEach(([k]) => {
        const sr = chart.addSeries(LW.HistogramSeries, Object.assign({ base: p.tapeBase[k] }, quiet, { priceFormat: paneFmt }), P1);
        feed(sr, () => p[k]);
      });
    }
    pane1Series = chart.addSeries(LW.HistogramSeries, Object.assign({ base: 0 }, quiet, { priceFormat: paneFmt }), P1);
    feed(pane1Series, () => p.cols);
    addLine(() => p.bandU, p.bandColor, { pane: P1 });
    addLine(() => p.bandD, p.bandColor, { pane: P1 });
    pane1Series.createPriceLine({ price: 0, color: p.zeroColor, lineWidth: 1, lineStyle: LW.LineStyle.Dotted, axisLabelVisible: false, title: '' });
    class TapeTags {
      attached({ chart: c, series }) { this.c = c; this.s = series; }
      updateAllViews() {}
      paneViews() {
        const self = this;
        return [{ zOrder: () => 'top', renderer: () => ({ draw: (t) => t.useMediaCoordinateSpace(({ context: ctx, mediaSize: size }) => {
          if (cut !== null) return;                 // the tapes' words are the last bar's
          // Each word at its own tape's height. Where a short pane sets the tapes closer than the words are tall, the words
          // get smaller, to 10px, and the thin tapes' words then step off the full tape's, which keeps its place.
          [p.tapeTags.filter(g => g.y > 0), p.tapeTags.filter(g => g.y < 0)].forEach(side => {
            const at = side.map(g => ({ g, x: self.c.timeScale().logicalToCoordinate(g.x + p.bars.length - p.read), y: self.s.priceToCoordinate(g.y) }));
            if (!at.length || at.some(o => o.x === null || o.y === null)) return;
            const gap = Math.min(...at.slice(1).map((o, k) => o.y - at[k].y)), px = Math.max(10, Math.min(12, Math.floor(gap)));
            const full = at.findIndex(o => Math.abs(o.g.y) === p.tapeY);
            for (let k = full - 1; k >= 0; k--) at[k].y = Math.min(at[k].y, at[k + 1].y - px);
            for (let k = full + 1; k < at.length; k++) at[k].y = Math.max(at[k].y, at[k - 1].y + px);
            ctx.save(); ctx.font = `${px}px ${K.monoFont}`; ctx.textBaseline = 'alphabetic';
            const cap = ctx.measureText('H').actualBoundingBoxAscent / 2;      // centred on the capitals, not on the font's box
            at.forEach(({ g, x, y }) => {
              // both sides at once is wider than half a phone, all the room the words get: "1 above 1 bel" lost its end
              const s = x + 4 + ctx.measureText(g.text).width <= size.width ? g.text : g.text.replace(' above', '\u2191').replace(' below', '\u2193');
              ctx.fillStyle = g.color; ctx.fillText(s, x + 4, y + cap);
            });
            ctx.restore();
          });
        }) }) }];
      }
    }
    pane1Series.attachPrimitive(new TapeTags());
  } else {
    pane1Series = addLine(() => p.proofF, p.proofFColor, { pane: P1, lineWidth: 2 });
    addLine(() => p.proofH, p.proofHColor, { pane: P1 });
  }
  const panes = chart.panes();
  // The Anumaan pane takes a third of the chart; each indicator pane (studies.js) takes a seventh, and the Anumaan pane
  // gives up some of its room to them.
  // Shares are set as stretch factors on every pane at once: setting heights one pane at a time lets each later
  // pane take its room from the ones already set.
  const sizePanes = () => {
    const ps = chart.panes(), extra = Math.max(0, ps.length - 2);
    const f1 = ps[1] ? (extra ? Math.max(0.14, 0.22 - 0.02 * extra) : 0.34) : 0, fe = extra > 2 ? 0.11 : 0.13;
    const f0 = Math.max(0.25, 1 - f1 - extra * fe);
    ps.forEach((pn, k) => pn.setStretchFactor(k === 0 ? f0 : k === 1 ? f1 : fe));
  };
  sizePanes();
  // keep every scale's end labels inside its pane: the Anumaan pane's ±6 labels sat on the pane's edges and were cut
  if (p.pane === 'Surprise') {
    const fixed = () => ({ priceRange: { minValue: -6.6, maxValue: 6.9 } });   // +0.3 at the top: the legend's strip
    chart.panes()[1].getSeries().forEach(sr => sr.applyOptions({ autoscaleInfoProvider: fixed }));
    pane1Series.priceScale().applyOptions({ scaleMargins: { top: 0.02, bottom: 0.02 } });
  } else {
    pane1Series.priceScale().applyOptions({ scaleMargins: { top: 0.12, bottom: 0.06 } });
  }

  // ── watermark ──────────────────────────────────────────────────────────
  try {
    LW.createTextWatermark(panes[0], { horzAlign: 'center', vertAlign: 'center',
      lines: [{ text: title.watermark, color: K.watermark, fontSize: Math.min(64, Math.max(18, Math.floor((window.innerWidth - 160) / (0.62 * title.watermark.length)))), fontStyle: '600' }] });
  } catch (e) { /* older builds */ }

  // ── legends (status lines) ─────────────────────────────────────────────
  const mk = (cls, parent) => { const d = document.createElement('div'); d.className = cls; parent.appendChild(d); return d; };
  const wrapEl = document.getElementById('wrap');
  const leg0 = mk('legend', wrapEl);
  const row1 = mk('lrow', leg0), row2 = mk('lrow', leg0), row3 = mk('lrow', leg0);
  const leg1 = mk('legend pane', wrapEl);
  const prevClose = (i) => (i > 0 ? p.bars[i - 1].close : p.bars[i].open);
  let byTime = new Map(p.bars.map((b, i) => [b.time, i]));
  let isLive = () => false;                          // on Kite's prices, with the line up (below)
  function paintLegend(i) {
    if (i === undefined || i === null || i < 0) i = cut === null ? p.bars.length - 1 : cut;
    if (cut !== null && i > cut) i = cut;           // in replay nothing after the replay bar is shown
    const b = p.bars[i];
    if (!b) return;
    const ch = b.close - prevClose(i), pc = ch / Math.abs(prevClose(i) || 1) * 100;
    const col = b.close >= b.open ? K.textUp : K.textDown;   // a rise or a fall, in the theme's own green or red
    const v = (k, x) => `<span class="q q${k}"><span class="k">${k}</span><span class="v" style="color:${col}">${fmtPx(x)}</span></span>`;
    row1.innerHTML = `<span class="sym">${esc(title.name)}</span><span class="dot">·</span><span class="tf">${title.tf}</span>` +
      `<span class="dot">·</span><span class="ex">${esc(title.exchange)}</span>` + (isLive() ? `<span class="live" style="color:${K.textUp}" title="Each trade is drawn as Kite reports it">Live</span>` : '') +
      `<span class="ohlc">${v('O', b.open)}${v('H', b.high)}${v('L', b.low)}${v('C', b.close)}` +
      `<span class="v" style="color:${col}">${signed(ch, fmtPx)} (${signed(pc, x => x.toFixed(2))}%)</span></span>`;
    row2.innerHTML = p.showVolume && traded ? `<span class="ind">Vol</span><span class="v" style="color:${col}">${fmtVol(p.vols[i].value)}</span>` : '';
    const r = Math.min(i, p.read - 1);
    row3.innerHTML = [['SMA 50', p.sma50, p.sma50Color], ['SMA 200', p.sma200, p.sma200Color]].filter(x => x[1][r] && x[1][r].value !== undefined)
      .map(x => `<span class="ind">${x[0]}</span><span class="v" style="color:${x[2]};margin-right:12px">${fmtPx(x[1][r].value)}</span>`).join('');
    const c = p.cols[Math.min(i, p.read - 1)];      // a bar just opened shows the last reading until the script has read it
    const val = p.pane === 'Surprise' ? (c && c.value !== undefined ? c.value : null) : null;
    const raw = p.pane === 'Surprise' ? p.uRaw[i] : val;
    leg1.innerHTML = `<span class="ind">Anumaan</span>` + (p.pane === 'Surprise'
      ? `<span class="v" style="color:${K.ink}">${raw === null || raw === undefined ? '∅' : Number(raw).toFixed(2).replace('-', '\u2212')}</span>`
      : `<span class="v">${p.proofF[i].value !== undefined ? p.proofF[i].value.toFixed(1).replace('-', '\u2212') : '∅'}</span>` +
        `<span class="v muted">${p.proofH[i].value !== undefined ? p.proofH[i].value.toFixed(1).replace('-', '\u2212') : '∅'}</span>`);
  }
  function placePaneLegend() {
    const ps = chart.panes();
    if (ps[1]) { const top = ps[0].getHeight() + 1 + 8; leg1.style.top = top + 'px'; }
  }
  chart.subscribeCrosshairMove((param) => {
    const i = param && param.time !== undefined ? byTime.get(param.time) : undefined;
    paintLegend(i);
  });
  // The status lines stop at the plot's edge. The price scale's width is measured, not guessed from the screen: on a
  // phone the quote (close and change) wraps under the symbol as one block instead of running across the axis labels,
  // and a right-hand table clears the scale whatever its labels' width.
  function fitLegend() {
    let psw = 0;
    try { psw = chart.priceScale('right').width(); } catch (e) { /* older builds */ }
    if (!psw) return;
    wrapEl.style.setProperty('--psw', psw + 'px');
    const room = Math.max(140, el.clientWidth - psw - leg0.offsetLeft - 8);
    leg0.style.maxWidth = room + 'px'; leg1.style.maxWidth = room + 'px';
  }
  paintLegend();
  placePaneLegend();
  requestAnimationFrame(fitLegend);
  chart.timeScale().subscribeVisibleLogicalRangeChange(fitLegend);     // a zoom can widen the scale's labels
  new ResizeObserver(() => { sizePanes(); placePaneLegend(); fitLegend(); }).observe(el);

  // ── the table (off by default) ─────────────────────────────────────────
  let tableEl = null;
  if (p.tableOn && p.table.length) {
    tableEl = mk('ptable ' + p.tablePos.toLowerCase().replace(' ', '-'), wrapEl);
    paintTable();
  }
  function paintTable() {
    if (tableEl) tableEl.innerHTML = p.table.map(r => `<div class="tr" title="${esc(r.tip)}"><span class="tk">${esc(r.key)}</span>` +
      `<span class="tv" style="color:${r.color}">${esc(r.value)}</span></div>`).join('');
  }

  // first view: the last ~150 bars and the profile beside them
  let n = p.bars.length;
  // The room kept at the right of the last bar, in pixels: the profile and its price tags, or the tapes' words.
  const roomPx = () => {
    const tx = p.profile.tag_x, tags = (p.profile.tags || []).length;
    const vp = tx ? (tx - p.read + 1) * VP_PX() + (tags ? 13 + 7.3 * Math.max(...p.profile.tags.map(t => t.text.length)) : 0) : 0;
    const words = p.pane === 'Surprise' && p.tapes ? 8 + 7.3 * Math.max(0, ...(p.tapeTags || []).flatMap(g => g.text.split('\n')).map(s => s.length)) : 0;
    return Math.max(24, vp, words) + 6;
  };
  const roomBars = (shown) => {
    const plot = Math.max(120, (el.clientWidth || window.innerWidth) - chart.priceScale('right').width()), px = Math.min(roomPx(), plot * 0.5);
    return Math.max(p.cone && p.cone.on ? p.cone.x1 - n + 4 : 0, shown * px / (plot - px));
  };
  const home = () => {
    const w = el.clientWidth || window.innerWidth;
    const narrow = w < 640;
    const plot = Math.max(120, w - chart.priceScale('right').width()), per = narrow ? 4.4 : 7;       // px a bar
    const shown = Math.min(n, Math.max(24, Math.min(240, Math.round((plot - roomPx()) / per))));
    chart.timeScale().setVisibleLogicalRange({ from: n - shown, to: n + roomBars(shown) });
  };
  // The view you left on this symbol and interval (a theme change, a toggle, a refresh or new bars redraw the chart):
  // kept for this browser tab, in bars from the last one, once you have moved it yourself.
  const VIEW = 'anumaan.view', viewKey = title.ticker + '|' + title.tf + '|' + (title.pane ?? '');
  const views = () => { try { return JSON.parse(sessionStorage.getItem(VIEW) || '{}') || {}; } catch (e) { return {}; } };
  const keepView = (v) => { try { const m = views(); delete m[viewKey]; if (v) m[viewKey] = v; const k = Object.keys(m); if (k.length > 24) delete m[k[0]]; sessionStorage.setItem(VIEW, JSON.stringify(m)); } catch (e) { /* blocked */ } };
  home();
  requestAnimationFrame(() => requestAnimationFrame(() => { if (!moved && !views()[viewKey] && cut === null) home(); }));     // again once the price scale has its width
  { const v = views()[viewKey]; if (v && v.to > v.from) chart.timeScale().setVisibleLogicalRange({ from: n + v.from, to: n + v.to }); }
  let moved = false, viewT = null, lastTouch = 0;
  ['pointerdown', 'wheel', 'touchstart', 'keydown'].forEach(e => window.addEventListener(e, () => { moved = true; lastTouch = Date.now(); }, { capture: true, passive: true }));
  chart.timeScale().subscribeVisibleLogicalRangeChange((r) => {
    if (!moved || !r || cut !== null) return;
    clearTimeout(viewT); viewT = setTimeout(() => { if (cut === null) keepView({ from: r.from - n, to: r.to - n }); }, 200);
  });

  // ── the price scale: Auto and Log, and its menu, as on TradingView ──────
  // A (auto) fits the scale to the bars in view; dragging the scale turns it off, A or Reset turns it back on.
  // L (log, on by default) spaces prices by ratio, so a 10% move is the same height anywhere on the chart; turning it
  // off is remembered in this browser. The menu opens on a right-click anywhere on the chart, or a long press on the price scale on a touch screen.
  const MODE = LW.PriceScaleMode;
  const ps0 = () => chart.priceScale('right', 0);
  const under = p.bars.some(b => b.low <= 0);         // a difference that reaches zero has no logarithm there: such a chart keeps the plain scale
  const isLog = () => ps0().options().mode === MODE.Logarithmic;
  // Log is the default, with Auto; turning it off is remembered. (The key is new in 1.2.1: a choice saved under 1.2.0's,
  // when Regular was the default, does not carry over - everyone starts on log once.)
  const LOG_KEY = 'anumaan.chart.log.v2';
  let startLog = true;
  startLog = LS.get(LOG_KEY) !== '0';
  ps0().applyOptions({ mode: startLog && !under ? MODE.Logarithmic : MODE.Normal, autoScale: true });
  const corner = mk('scale-corner', wrapEl);
  corner.innerHTML = '<button type="button" title="Auto: fit the scale to the bars in view">A</button>' +
                     '<button type="button" title="' + (under ? 'No logarithmic scale: this price goes to zero or below' : 'Logarithmic scale · Alt+L') + '">L</button>';
  const [bA, bL] = corner.querySelectorAll('button');
  const sync = () => {
    bA.classList.toggle('on', !!ps0().options().autoScale);
    bL.classList.toggle('on', isLog());
    corner.style.width = ps0().width() + 'px';
    corner.style.height = chart.timeScale().height() + 'px';
    fitLegend();                     // log labels, or a dragged scale, change the scale's width: the status line follows it
  };
  const later = () => requestAnimationFrame(() => requestAnimationFrame(sync));     // after the chart has laid out
  const setLog = (on) => {
    if (on && under) return;
    ps0().applyOptions({ mode: on ? MODE.Logarithmic : MODE.Normal, autoScale: true });
    LS.set(LOG_KEY, on ? '1' : '0');
    later();
  };
  const setAuto = (on) => { ps0().applyOptions({ autoScale: on }); later(); };
  const resetScale = () => { chart.panes().forEach((_, i) => chart.priceScale('right', i).applyOptions({ autoScale: true })); later(); };
  const resetView = () => { resetScale(); home(); setTimeout(() => { clearTimeout(viewT); keepView(null); }, 60); };
  bA.addEventListener('click', () => setAuto(!ps0().options().autoScale));
  bL.addEventListener('click', () => setLog(!isLog()));
  ['pointerup', 'touchend', 'dblclick'].forEach(k => el.addEventListener(k, later));
  el.addEventListener('wheel', () => setTimeout(sync, 60), { passive: true });
  new ResizeObserver(later).observe(el);
  later();

  const onScale = (x) => x >= el.getBoundingClientRect().right - ps0().width();
  // a double-click on the plot brings back the first view; on the scale the library resets the scale itself
  window.addEventListener('dblclick', (ev) => { if (!onScale(ev.clientX)) { home(); setTimeout(() => { clearTimeout(viewT); keepView(null); }, 60); } });

  const menu = mk('scale-menu', document.body);
  menu.hidden = true;
  const hideMenu = () => { menu.hidden = true; };
  function openMenu(x, y) {
    const auto = !!ps0().options().autoScale, log = isLog();
    const row = (a, mark, label, kb) => `<button type="button" data-a="${a}"><span class="ck">${mark}</span><span class="lb">${label}</span>` +
      (kb ? `<span class="kb">${kb}</span>` : '') + '</button>';
    menu.innerHTML = row('reset', '', 'Reset price scale', 'Double-click') + '<div class="sep"></div>' +
      row('auto', auto ? '✓' : '', 'Auto (fits data to screen)') + '<div class="sep"></div>' +
      row('regular', ps0().options().mode === MODE.Normal ? '●' : '', 'Regular') +
      row('percent', ps0().options().mode === MODE.Percentage ? '●' : '', 'Percent') +
      row('indexed', ps0().options().mode === MODE.IndexedTo100 ? '●' : '', 'Indexed to 100') +
      (under ? '' : row('log', log ? '●' : '', 'Logarithmic', 'Alt+L')) + '<div class="sep"></div>' +
      row('view', '', 'Reset chart view', 'Alt+R') +
      (title.alerts && menuPx !== null ? '<div class="sep"></div>' + row('alert', '', 'Add alert at ' + fmtPx(menuPx), '') : '');
    menu.hidden = false;
    const w = menu.offsetWidth, h = menu.offsetHeight;
    menu.style.left = Math.max(6, Math.min(x, window.innerWidth - w - 6)) + 'px';
    menu.style.top = Math.max(6, Math.min(y, window.innerHeight - h - 6)) + 'px';
  }
  menu.addEventListener('click', (ev) => {
    const b = ev.target.closest('button');
    if (!b) return;
    ({ reset: resetScale, auto: () => setAuto(!ps0().options().autoScale), regular: () => setLog(false),
       percent: () => { ps0().applyOptions({ mode: MODE.Percentage, autoScale: true }); later(); },
       indexed: () => { ps0().applyOptions({ mode: MODE.IndexedTo100, autoScale: true }); later(); },
       log: () => setLog(true), view: resetView, alert: () => link.alert(menuPx) })[b.dataset.a]();
    hideMenu();
  });
  document.addEventListener('pointerdown', (ev) => { if (!menu.hidden && !menu.contains(ev.target)) hideMenu(); }, true);
  window.addEventListener('blur', hideMenu);
  window.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') hideMenu(); });

  // A long press on the price scale (touch). Touching the scale starts the library's scale drag, which turns Auto off
  // even when the finger never moves; a press that did not move gives Auto back as it was.
  let pressT = null, pressAt = null, pressed = false, autoAtPress = true;
  el.addEventListener('touchstart', (ev) => {
    pressed = false;
    if (ev.touches.length !== 1 || !onScale(ev.touches[0].clientX)) return;
    const t = ev.touches[0];
    pressAt = [t.clientX, t.clientY];
    autoAtPress = !!ps0().options().autoScale;
    pressT = setTimeout(() => {
      pressT = null; pressed = true;
      if (autoAtPress) ps0().applyOptions({ autoScale: true });
      menuPx = null;
      openMenu(pressAt[0], pressAt[1]);
      if (navigator.vibrate) navigator.vibrate(8);
    }, 500);
  }, { passive: true, capture: true });
  el.addEventListener('touchmove', (ev) => {
    if (pressT && Math.hypot(ev.touches[0].clientX - pressAt[0], ev.touches[0].clientY - pressAt[1]) > 8) { clearTimeout(pressT); pressT = null; }
  }, { passive: true, capture: true });
  el.addEventListener('touchend', (ev) => {
    if (pressT) { clearTimeout(pressT); pressT = null; }
    if (pressed) { ev.preventDefault(); if (autoAtPress) setTimeout(() => setAuto(true), 0); }
  }, { capture: true });
  // the price under a right-click (or a long press), for the menu's alert
  let menuPx = null;
  const pxAt = (clientY) => {
    const y = clientY - el.getBoundingClientRect().top;
    if (y < 0 || y > chart.panes()[0].getHeight()) return null;
    const v = candles.coordinateToPrice(y);
    return v === null || !Number.isFinite(v) ? null : Math.round(v / p.mintick) * p.mintick;
  };
  el.addEventListener('contextmenu', (ev) => { ev.preventDefault(); if (!pressed) { menuPx = pxAt(ev.clientY); openMenu(ev.clientX, ev.clientY); } }, true);

  // the scale's own keys, from anywhere on the page. The handler lives on the page, and
  // each render of the chart replaces the last one's, so there is only ever one.
  try {
    const P = window.parent;
    const onKey = (ev) => {
      const t = ev.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
      if (ev.altKey && !typing && ev.code === 'KeyL') { ev.preventDefault(); setLog(!isLog()); }      // TradingView's keys
      else if (ev.altKey && !typing && ev.code === 'KeyR') { ev.preventDefault(); resetView(); }
    };
    pageKeys('Keys', onKey);
    // a letter, a digit, "/", "?" and Alt+arrows belong to the page's search and watchlist (bridge/palette.js)
    window.addEventListener('keydown', (ev) => { if (P.__anumaanDesk) P.__anumaanDesk.key(ev); });
  } catch (e) { /* a page that is not ours: no shortcut */ }

  // ── alive: the last bar follows the quotes, and new bars come by themselves while you are not at work on the chart ──
  const busyNow = () => cut !== null || document.body.classList.contains('replaying') || !menu.hidden || !!document.querySelector('.spop:not([hidden])') ||
    (window.AN && window.AN.drawing && window.AN.drawing()) || Date.now() - lastTouch < 8000 || /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '');
  const lv = title.live, secs = () => Date.now() / 1000;
  const inSession = () => lv && lv.s && lv.s[0] <= secs() && secs() <= lv.s[1];
  const lastIsOpen = () => lv && secs() < lv.t + lv.sec;             // the last bar is the one being made
  const lastListeners = [], sum = /^=\(/.test(title.ticker || '');         // a formula: its price can be zero or under it
  function setLast(px) {
    const b = p.bars[p.bars.length - 1];
    if (!b || cut !== null || !(px > 0 || (sum && Number.isFinite(px))) || px === b.close || (!sum && Math.abs(px / b.close - 1) > 0.2)) return;
    b.close = px; b.high = Math.max(b.high, px); b.low = Math.min(b.low, px);
    p.c[p.c.length - 1] = px; p.h[p.h.length - 1] = b.high; p.l[p.l.length - 1] = b.low;
    feed(candles, () => mainData(chartType));
    lastListeners.forEach(f => f());
    if (!el.matches(':hover')) paintLegend();
  }
  let lineUp = () => false;                          // Kite's trades reach this page; where they cannot (a firewall), it follows the minute's quotes
  if (lv) {
    try { new BroadcastChannel('anumaan.live').onmessage = (ev) => { const d = ev.data || {}; if (d.sess === lv.sess && d.q && !(title.kite && lineUp()) && inSession() && lastIsOpen()) setLast(d.q[title.ticker]); }; } catch (e) { /* no channel */ }
    const ASK = 'anumaan.asked', born = Date.now();
    const ask = (gap) => {
      try {
        const m = JSON.parse(sessionStorage.getItem(ASK) || '{}') || {}, k = title.ticker + '|' + title.tf;
        if (Date.now() - (m[k] || 0) < gap * 1000) return;
        const D = window.parent.document;
        if (D.hidden || busyNow() || D.querySelector('[data-testid="stDialog"], .an-pal:not([hidden])') || /INPUT|TEXTAREA|SELECT/.test((D.activeElement || {}).tagName || '')) return;
        sessionStorage.setItem(ASK, JSON.stringify({ [k]: Date.now() }));
        const c = new BroadcastChannel('anumaan.bridge'); c.postMessage({ cmd: 'refresh', sess: lv.sess }); c.close();
      } catch (e) { /* a page that is not ours */ }
    };
    setInterval(() => {
      if (!title.active || (title.kite && lineUp())) return;
      if (inSession() && !lastIsOpen() && secs() > lv.t + lv.sec + 20) ask(Math.max(60, Math.min(300, lv.sec)));
      else if (lv.s && secs() > lv.s[1] + 8 * 3600 && Date.now() - born > 1800e3) ask(1800);      // left open overnight: the next session's times
    }, 10000);
  }

  // ── replay: show the bars up to bar k (null: all of them) ──────────────
  const cutListeners = [];
  function setCut(k) {
    cut = k === null || k === undefined ? null : Math.max(0, Math.min(p.bars.length - 1, Math.round(k)));
    coneCache = [null, null];
    fed.forEach((data, sr) => { try { sr.setData(rowsOf(data)); } catch (e) { fed.delete(sr); } });
    if (markersApi) markersApi.setMarkers(markersNow());
    if (tableEl) tableEl.style.display = cut === null ? '' : 'none';
    paintLegend();
    cutListeners.forEach(f => { try { f(cut); } catch (e) { /* a listener's own trouble */ } });
  }

  // ── live: the chart on Kite's prices grows by itself (title.kite: the session's hours, and the name of this chart's reading) ──
  // Each trade comes with the exchange's own time (bridge/live.js), and goes into the bar that time belongs to: the bar's close,
  // high, low and volume move with it, and the first trade after a bar's end opens the next. What the script draws belongs to
  // the bars it has read (p.read); every half minute, and just after each bar closes, the terminal reads it again on the
  // newest bars, and the answer is laid into the same chart: the view, the drawings and an open menu stay.
  const growers = [], others = [];
  function refeed(was, gone = 0) {                   // was: how many bars there were; gone: how many of the oldest have left
    const ts = chart.timeScale(), r = ts.getVisibleLogicalRange(), d = p.bars.length - was + gone;
    n = p.bars.length; byTime = new Map(p.times.map((t, i) => [t, i])); coneCache = [null, null];
    growers.forEach(f => f());
    fed.forEach((data, sr) => { try { sr.setData(rowsOf(data)); } catch (e) { fed.delete(sr); } });
    if (markersApi) markersApi.setMarkers(markersNow());
    if (r) { const k = (r.to >= was - 1 ? d : 0) - gone; if (k || r.to >= was - 1) ts.setVisibleLogicalRange({ from: r.from + k, to: r.to + k }); }     // the last bar in view stays where it was
    paintTable(); paintLegend(hovered);
  }
  let hovered;
  chart.subscribeCrosshairMove((q) => { hovered = q && q.time !== undefined ? byTime.get(q.time) : undefined; });
  const volOf = (b, v) => ({ time: b.time, value: v, color: b.close >= b.open ? K.vol_up : K.vol_down });
  function put(i, b, v) {                             // bar i, new or changed: [open, high, low, close]
    p.times[i] = b.time; p.bars[i] = b; p.o[i] = b.open; p.h[i] = b.high; p.l[i] = b.low; p.c[i] = b.close;
    p.vols[i] = volOf(b, v);
    if (i >= p.cols.length) {
      PER_BAR.forEach(k => { if (k !== 'vols') p[k][i] = { time: b.time }; });
      Object.values(p.trails).forEach(a => { a[i] = { time: b.time }; });
      (p.compare || []).forEach(c => { c.c[i] = c.c[i - 1]; });
      const step = p.future.length > 1 ? p.future[1] - p.future[0] : 86400;
      p.future = p.future.map((_, k) => b.time + step * (k + 1));
    }
  }
  // a bar as the exchange's history has it, over the one the trades made here: it is the word on a bar that has closed, but on the
  // bar being made it can be some seconds behind, and must not take back a high or a low
  function lay(i, b, v) {
    const o = p.bars[i], open = i === p.bars.length - 1 && o && o.time === b.time;
    put(i, open ? { time: b.time, open: b.open, high: Math.max(b.high, o.high), low: Math.min(b.low, o.low), close: b.close } : b, v);
  }
  if (title.kite && lv) {
    const kt = title.kite, sec = lv.sec, me = title.ticker, DAY = 86400;
    const chan = (() => { try { return new BroadcastChannel('anumaan.live'); } catch (e) { return null; } })();
    let up = false, base = null, lastV = null, lastQ = null, heardAt = 0, seq = 0, waits = {}, readAt = 0, dueAt = Infinity, traded = false, anyAt = 0, was_ = false, raf = 0, held = false, pageAt = Date.now(), dayAt = null;
    const post = (m) => chan && chan.postMessage(Object.assign({ sess: lv.sess }, m));
    const ask = (m, f) => { const id = (title.pane ?? '') + me + ++seq + ':' + Date.now(); waits[id] = f; setTimeout(() => { delete waits[id]; }, 25000); post({ ask: Object.assign({ id }, m) }); };
    const startOf = (w) => {
      const sod = w % DAY, day = w - sod;
      if (p.intraday) return sec > 3600 ? day + Math.floor(sod / sec) * sec : day + kt.a + Math.floor((sod - kt.a) / sec) * sec;
      if (title.tf === 'W') return day - (day / DAY + 3) % 7 * DAY;
      if (title.tf === 'M') { const d = new Date(day * 1000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1) / 1000; }
      return day;
    };
    lineUp = () => up;
    isLive = () => up && cut === null && lastQ !== null && (Date.now() - heardAt < 90000 || (inSession() && Date.now() - anyAt < 90000));      // nothing from any symbol for a minute and a half: the line to Kite is down
    const drawLast = () => {
      raf = 0;
      if (cut !== null) return;
      const i = p.bars.length - 1;
      try { candles.update(mainData(chartType)[i], true); if (vol) vol.update(p.vols[i], true); } catch (e) { refeed(p.bars.length); }
      lastListeners.forEach(f => f());
      if (hovered === undefined || hovered === i) paintLegend(hovered);
    };
    function trade(q) {
      let [, px, w, v, o, h, l] = q;
      if (lastQ && w < lastQ[2] && lastQ[2] < Date.now() / 1000 + 19800 + 120) return;      // older than the last one heard: the day's volume would count twice
      lastQ = q;
      if (cut !== null || !(px > 0 || (sum && Number.isFinite(px)))) return;          // in replay the chart waits; it catches up when the replay ends
      const sod = w % DAY;
      if (p.intraday) { if (sod < kt.a) return; if (sod >= kt.z) { if (sod > kt.z + 60) return; w = w - sod + kt.z - 1; } }
      const at = startOf(w), i0 = p.bars.length - 1, t0 = p.times[i0], tick = p.mintick;
      if (at < t0 || (at > t0 && sod < kt.a)) return;
      const day = (x) => Math.floor(x / DAY);
      if (at > t0) {
        // what the day had traded before this bar: known after an earlier trade of the day, or at the day's first bar; else the history says (settle)
        base = p.intraday ? (lastV !== null && day(at) === day(t0) ? lastV : at <= day(at) * DAY + kt.a ? 0 : null) : 0;
        put(i0 + 1, p.intraday || !(sum ? h >= l && (o || h || l) : o) ? { time: at, open: px, high: px, low: px, close: px } : { time: at, open: o, high: Math.max(h, px), low: Math.min(l, px), close: px }, 0);
        lv.t += at - t0; dueAt = Date.now() + 2000;
        refeed(i0 + 1);
      }
      const i = p.bars.length - 1, b = p.bars[i], had = p.vols[i].value || 0;
      if (!p.intraday && dayAt !== null && day(w) !== dayAt && at === t0 && title.tf !== 'D') base = -had;    // a week's or a month's bar: the volume counts from nought each day
      dayAt = day(w);
      if (base === null && v) base = v - had;
      if (title.tf === 'D' && o !== 0 && o !== null) { b.open = o; b.high = Math.max(h, px); b.low = Math.min(l, px); }
      else { const inDay = !p.intraday && o; b.high = Math.max(b.high, px, inDay ? h : px); b.low = Math.min(b.low, px, inDay ? l : px); }
      b.close = px;
      put(i, b, title.tf === 'D' ? (v || had) : v && base !== null ? Math.max(had, v - base) : had);
      if (v) lastV = v;
      traded = true;
      if (!raf) raf = requestAnimationFrame(drawLast);
    }
    const again = () => { if (lastQ) trade(lastQ); };
    const settle = (v) => { base = v ? v - (p.vols[p.bars.length - 1].value || 0) : null; if (v) lastV = Math.max(lastV || 0, v); if (title.tf === 'D') base = 0; again(); };
    // no new bar, only the last ones as the exchange has them now: those are drawn again, not all five thousand
    const few = (from) => {
      try { const m = mainData(chartType); for (let i = from; i < p.bars.length; i++) { candles.update(m[i], true); if (vol) vol.update(p.vols[i], true); } } catch (e) { refeed(p.bars.length); return; }
      lastListeners.forEach(f => f());
      paintTable(); paintLegend(hovered);
    };
    // the bars since the last one here: on opening, after the line was down, after a replay
    const catchUp = () => {
      const was = p.bars.length, since = p.times[Math.max(0, was - 2)];
      ask({ tail: me, tf: title.tf, since }, (a) => {
        if (!a.b || cut !== null) return;
        const at = p.bars.length;
        a.b.forEach(([t, o, h, l, c, v]) => {
          let i = byTime.has(t) ? byTime.get(t) : t > p.times[p.times.length - 1] ? p.times.length : -1;
          if (i >= 0) lay(i, { time: t, open: o, high: h, low: l, close: c }, v || (p.vols[i] || {}).value || 0);
        });
        lv.t += p.times[p.times.length - 1] - p.times[at - 1];
        if (p.bars.length > at) refeed(at); else few(Math.max(0, was - 2));
        settle(a.v);
        if (p.bars.length > at || Date.now() / 1000 - lv.made > 20) dueAt = Date.now();
      });
    };
    // the script on the newest bars, laid into this chart
    const byT = (t) => p.times.lastIndexOf(t);
    const readAgain = () => {
      dueAt = Infinity; readAt = Date.now(); traded = false;
      ask({ read: kt.read }, async (a) => {
        if (!a.p) return;
        try {
          const q = unpack(await window.ANUMAAN.open(a.p));
          if (cut !== null || q.times[q.times.length - 1] < p.times[p.times.length - 1] - (p.intraday ? sec : 0)) return;
          const was = p.bars.length, t0 = p.times[was - 1], ours = p.bars.map((b, i) => [b, p.vols[i].value || 0]).filter(x => x[0].time >= q.times[q.times.length - 1]);
          // the reading keeps the newest 5,000 bars: a first bar that has left moves every index by one
          const gone = Math.max(0, p.times.indexOf(q.times[0])), cmp_ = p.compare;
          (cmp_ || []).forEach(c => { c.c.splice(0, gone); while (c.c.length < q.bars.length) c.c.push(c.c[c.c.length - 1]); c.c.length = q.bars.length; if (a.m && a.m[c.t] && a.m[c.t].length === c.c.length) a.m[c.t].forEach((x, i) => { c.c[i] = x; }); });
          Object.assign(p, q, { compare: cmp_ });
          ours.forEach(([b, v]) => { const i = byT(b.time); if (i >= 0) { const o = p.bars[i]; put(i, { time: b.time, open: o.open, high: Math.max(o.high, b.high), low: Math.min(o.low, b.low), close: o.close }, p.vols[i].value || 0); } else put(p.bars.length, b, v); });
          lv.t += p.times[p.times.length - 1] - t0;
          refeed(was, gone); settle(a.v);
        } catch (e) { console.error(e); }
      });
    };
    if (chan) chan.onmessage = (ev) => {
      const d = ev.data || {};
      if (d.sess !== lv.sess) return;
      if (d.up !== undefined && d.up !== up) { up = d.up; if (up) catchUp(); paintLegend(hovered); }
      if (d.k) { anyAt = Date.now(); d.k.forEach(q => { if (q[0] === me) { if (q[2] !== (lastQ || [])[2] && Math.abs(Date.now() / 1000 + 19800 - q[2]) < 120) heardAt = Date.now(); trade(q); } }); others.forEach(f => f(d.k)); }
      if (d.a && waits[d.a.id]) { const f = waits[d.a.id]; delete waits[d.a.id]; f(d.a); }
    };
    cutListeners.push((k) => { if (k === null && up) catchUp(); });
    window.addEventListener('pointerdown', () => { held = true; }, true);
    ['pointerup', 'pointercancel', 'blur'].forEach(e => window.addEventListener(e, () => { held = false; }, true));
    const seen = () => { try { return !window.parent.document.hidden; } catch (e) { return !document.hidden; } };
    // the time left in the bar, under the last price on the scale, as on TradingView
    let left = '';
    const clock = { attached: ({ series, requestUpdate }) => { clock.s = series; clock.req = requestUpdate; }, detached: () => { clock.s = null; }, updateAllViews() {},
      priceAxisViews: () => [{ coordinate: () => (clock.s ? clock.s.priceToCoordinate(p.bars[p.bars.length - 1].close) ?? -99 : -99) + 18, text: () => left, visible: () => !!left && cut === null, tickVisible: () => false,
        textColor: () => '#FFFFFF', backColor: () => { const b = p.bars[p.bars.length - 1]; return b.close >= b.open ? K.candleUp : K.candleDown; } }] };
    onMain(s => s.attachPrimitive(clock));
    setInterval(() => {
      const now = Date.now(), w = now / 1000 + 19800, t0 = p.times[p.times.length - 1], end = Math.min(t0 + sec, t0 - t0 % DAY + kt.z), go = p.intraday && isLive() ? Math.ceil(end - w) : -1;
      const two = (x) => String(x).padStart(2, '0'), txt = go > 0 && go <= sec ? (go >= 3600 ? Math.floor(go / 3600) + ':' + two(Math.floor(go % 3600 / 60)) : two(Math.floor(go / 60))) + ':' + two(go % 60) : '';
      if (was_ !== isLive()) { was_ = !was_; paintLegend(hovered); }
      if (txt !== left) { left = txt; if (clock.req) clock.req(); }
      if (!up || cut !== null || held || !seen() || (window.AN && window.AN.drawing && window.AN.drawing())) return;
      if (now >= dueAt || (traded && now - readAt > 30000)) readAgain();
      // the desk's tabs are the page's: drawn again every five minutes of trading, while nobody is at work on the chart
      if (title.active && traded && now - pageAt > 300000 && !busyNow()) { pageAt = now; const c = new BroadcastChannel('anumaan.bridge'); c.postMessage({ cmd: 'refresh', sess: lv.sess }); c.close(); }
    }, 1000);
    readAt = Date.now();
    setTimeout(() => post({ hello: 1 }), 0);           // once the strip and the tools have loaded
  }

  // ── the page and its other charts ──────────────────────────────────────
  // Requests to the page (make this chart the active one, add an alert) go on the channel 'anumaan.bridge', which the
  // page's bridge component passes on. In a multi-chart layout the charts tell each other where the crosshair is and,
  // if asked, which dates are in view, on 'anumaan.sync': each finds the same moment among its own bars.
  const link = (() => {
    const ask = (m) => { try { const c = new BroadcastChannel('anumaan.bridge'); c.postMessage(Object.assign({ sess: title.sess }, m)); c.close(); } catch (e) { /* none */ } };
    const multi = isMulti;
    if (multi) {
      const activate = () => { const m = paneMark(); if (m && !title.active) { m.dataset.i = String(title.pane); m.className = 'i' + title.pane; ask({ cmd: 'activate', pane: title.pane }); } };
      document.addEventListener('mousedown', activate, true);
      document.addEventListener('touchstart', activate, { capture: true, passive: true });
    }
    // alerts on this symbol: a dashed line at each level, with its direction; a fired one fainter
    const al = title.alerts || [];
    onMain((sr) => al.forEach(a => sr.createPriceLine({ price: a.px, color: a.hit ? K.axis : '#F59E0B', lineWidth: 1,
      lineStyle: LW.LineStyle.Dashed, axisLabelVisible: true, title: (a.op === 'above' ? '\u2191 ' : '\u2193 ') + 'Alert' + (a.hit ? ' \u2713' : '') })));
    const sy = title.sync || {};
    let ch = null;
    if (multi && (sy.cross || sy.range)) { try { ch = new BroadcastChannel('anumaan.sync'); } catch (e) { ch = null; } }
    if (ch) {
      const at = (t) => {               // the last bar at or before t
        const T = p.times;
        if (!T.length || t < T[0]) return -1;
        let lo = 0, hi = T.length - 1;
        while (lo < hi) { const m = (lo + hi + 1) >> 1; if (T[m] <= t) lo = m; else hi = m - 1; }
        return lo;
      };
      // A bar's time is its exchange's own clock. Between two intraday charts a moment is told as the instant itself (New
      // York's 09:30 is Mumbai's 20:00); with a daily or longer chart on either side, by the date.
      const zf = (() => { try { return new Intl.DateTimeFormat('en-US', { timeZone: title.tz || 'UTC', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' }); } catch (e) { return null; } })();
      const wall = (u) => { if (!zf) return u; const o = {}; zf.formatToParts(new Date(u * 1000)).forEach(x => { o[x.type] = +x.value; }); return Date.UTC(o.year, o.month - 1, o.day, o.hour, o.minute, o.second) / 1000; };
      const inst = (w) => { let u = w - (wall(w) - w); u = w - (wall(u) - u); return u; };
      const day = 86400;
      const endOf = (t) => {            // the last second of the bar that starts at t
        if (p.intraday) return t + ((title.live || {}).sec || 60) - 1;
        if (title.tf === 'M') { const d = new Date(t * 1000); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1) / 1000 - 1; }
        return t + (title.tf === 'W' ? 7 : 1) * day - 1;
      };
      const say = (t) => (p.intraday ? { w: t, u: inst(t), e: endOf(t) - t } : { w: t, e: endOf(t) - t });
      // a moment another chart told, on this chart's clock: its start, or its last second (the close both then show)
      const hear = (m, end) => (p.intraday && m.u !== undefined ? wall(m.u) : m.w) + (end ? m.e : 0);
      let echo = 0;                       // a move this chart was told to make is not told back
      chart.subscribeCrosshairMove((param) => {
        if (!sy.cross || !param || !param.sourceEvent || Date.now() < echo) return;
        ch.postMessage({ sess: title.sess, from: title.pane, kind: 'cross', t: param.time === undefined ? null : say(param.time) });
      });
      chart.timeScale().subscribeVisibleTimeRangeChange((r) => {
        if (!sy.range || !r || !moved || Date.now() < echo) return;      // a chart's own opening view moves nobody
        ch.postMessage({ sess: title.sess, from: title.pane, kind: 'range', from_: say(r.from), to: say(r.to) });
      });
      ch.onmessage = (ev) => {
        const d = ev.data || {};
        if (d.sess !== title.sess || d.from === title.pane) return;      // another tab's charts are not ours to follow
        if (d.kind === 'hello' && sy.range && title.active) {      // one that has just loaded opens on the active chart's dates
          const r = chart.timeScale().getVisibleRange();
          if (r) ch.postMessage({ sess: title.sess, from: title.pane, kind: 'range', from_: say(r.from), to: say(r.to) });
        } else if (d.kind === 'cross' && sy.cross) {
          if (d.t === null) { chart.clearCrosshairPosition(); paintLegend(); return; }
          const k = at(hear(d.t, true));
          if (k < 0 || (cut !== null && k > cut)) { chart.clearCrosshairPosition(); return; }
          echo = Date.now() + 30;
          chart.setCrosshairPosition(p.bars[k].close, p.times[k], candles);
          paintLegend(k);
        } else if (d.kind === 'range' && sy.range) {
          const a = hear(d.from_), b = hear(d.to, true);
          if (!p.times.length || b <= p.times[0]) return;             // before this chart's first bar: it stays where it is
          echo = Date.now() + 120;
          try { chart.timeScale().setVisibleRange({ from: a, to: b }); } catch (e) { /* outside this chart's bars */ }
        }
      };
      if (sy.range && !title.active) ch.postMessage({ sess: title.sess, from: title.pane, kind: 'hello' });
      el.addEventListener('mouseleave', () => ch.postMessage({ sess: title.sess, from: title.pane, kind: 'cross', t: null }));
    }
    return { alert: (px) => { if (px !== null) ask({ cmd: 'alert', ticker: title.ticker, symbol: title.symbol || title.name, px }); } };
  })();

  // ── what the strip (studies.js) and the drawing tools (tools.js) build on ──
  window.AN = { signed,
    esc,
    pageKeys, LW, LS, chart, K, p, title, el, wrapEl, mk, fmtPx, fmtVol, legend: leg0, paneLegend: leg1, home, later,
    getMain: () => candles, onMain, toggleLog: () => setLog(!isLog()), alert: title.alerts ? (px) => link.alert(px) : null, onLast: (f) => lastListeners.push(f), onGrow: (f) => growers.push(f), onOthers: (f) => others.push(f), priceFmt, paneFmt,
    feed, unfeed: (sr) => fed.delete(sr), setCut, cut: () => cut, onCut: (f) => cutListeners.push(f),
    roomBars, lastIndex: () => (cut === null ? p.bars.length - 1 : cut), coneAt, coneNow: () => (cut === null ? p.cone : coneAt(cut)),
    setExtraMarkers: (m) => { extraMarkers = m || []; if (markersApi) markersApi.setMarkers(markersNow()); },
    paintLegend: () => paintLegend(),
    sizePanes: () => { sizePanes(); placePaneLegend(); requestAnimationFrame(() => requestAnimationFrame(placePaneLegend)); },
    type: () => chartType,
    setType: (t) => { chartType = t; LS.set(TYPE_KEY, t); buildMain(t); later(); },
  };
})();
