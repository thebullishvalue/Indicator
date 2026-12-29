/* The chart's top strip and its studies, after TradingView's top toolbar.
   Chart type (candles, hollow candles, bars, Heikin Ashi, line, area), indicators (on the price chart or in panes of
   their own, each with its inputs, colour, eye and remove), compare lines from the page, range presets, go to date,
   a snapshot and full screen. Choices are remembered in this browser; indicators are one list for every symbol. */
(function () {
  const A = window.AN;
  if (!A) return;
  const { chart, LW, K, p, el, wrapEl, mk } = A;
  const strip = document.getElementById('strip');
  const store = { get: (k, d) => A.LS.json(k, d), set: (k, v) => A.LS.set(k, JSON.stringify(v)) };
  const quiet = { lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false };
  const fmt = (x, d = 2) => (x === null || x === undefined || Number.isNaN(x)) ? '∅' : Number(x).toFixed(d).replace('-', '−');
  // the bars as the studies read them; read again when a live chart has grown (A.onGrow, below)
  let N, O, H, Lo, C, V, T, tr, byTime;
  const SRC = {};
  function load() {
    N = p.bars.length; T = p.times;
    O = p.bars.map(b => b.open); H = p.bars.map(b => b.high); Lo = p.bars.map(b => b.low); C = p.bars.map(b => b.close);
    V = p.vols.map(v => v.value || 0);
    tr = H.map((h, i) => i ? Math.max(h - Lo[i], Math.abs(h - C[i - 1]), Math.abs(Lo[i] - C[i - 1])) : h - Lo[i]);
    Object.assign(SRC, { close: C, open: O, high: H, low: Lo, hl2: H.map((h, i) => (h + Lo[i]) / 2), hlc3: H.map((h, i) => (h + Lo[i] + C[i]) / 3), ohlc4: H.map((h, i) => (O[i] + h + Lo[i] + C[i]) / 4) });
    byTime = new Map(T.map((t, k) => [t, k]));
  }
  load();

  // ── math, with Pine's seeds (ta.sma, ta.ema seeded on an SMA, ta.rma) ────
  const na = () => new Array(N).fill(null);
  function sma(x, n) { const o = na(); let s = 0, k = 0; for (let i = 0; i < N; i++) { if (x[i] === null) { s = 0; k = 0; continue; } s += x[i]; k++; if (k > n) { s -= x[i - n]; k = n; } if (k === n) o[i] = s / n; } return o; }
  function ema(x, n, alpha) { const o = na(); const a = alpha || 2 / (n + 1); let prev = null, s = 0, k = 0;
    for (let i = 0; i < N; i++) { const v = x[i]; if (v === null) continue; if (prev === null) { s += v; k++; if (k === n) { prev = s / n; o[i] = prev; } } else { prev = a * v + (1 - a) * prev; o[i] = prev; } } return o; }
  const rma = (x, n) => ema(x, n, 1 / n);
  function wma(x, n) { const o = na(); const den = n * (n + 1) / 2; for (let i = n - 1; i < N; i++) { let s = 0, ok = true; for (let j = 0; j < n; j++) { const v = x[i - j]; if (v === null) { ok = false; break; } s += v * (n - j); } if (ok) o[i] = s / den; } return o; }
  function stdev(x, n) { const m = sma(x, n), o = na(); for (let i = n - 1; i < N; i++) { if (m[i] === null) continue; let s = 0; for (let j = 0; j < n; j++) s += (x[i - j] - m[i]) ** 2; o[i] = Math.sqrt(s / n); } return o; }
  const highest = (x, n) => x.map((_, i) => i < n - 1 ? null : Math.max(...x.slice(i - n + 1, i + 1)));
  const lowest = (x, n) => x.map((_, i) => i < n - 1 ? null : Math.min(...x.slice(i - n + 1, i + 1)));
  const MA = { SMA: sma, EMA: ema, WMA: wma, RMA: rma };

  // ── the studies ─────────────────────────────────────────────────────────
  // inputs: [key, label, default, {min, max, step} | [options]]; plots: [{key, name, type, color}]
  const PAL = ['#2962FF', '#FF6D00', '#AB47BC', '#00897B', '#E91E63', '#795548'];
  const DEF = {
    ma: { name: 'Moving Average', short: 'MA', over: true, inputs: [['type', 'Type', 'EMA', ['SMA', 'EMA', 'WMA', 'RMA']], ['len', 'Length', 20, { min: 1, max: 1000 }], ['src', 'Source', 'close', Object.keys(SRC)]],
      calc: (i) => ({ v: MA[i.type](SRC[i.src], i.len) }), plots: (c) => [{ k: 'v', color: c, w: 2 }], label: (i) => `${i.type} ${i.len}` },
    bb: { name: 'Bollinger Bands', short: 'BB', over: true, inputs: [['len', 'Length', 20, { min: 1, max: 500 }], ['mult', 'StdDev', 2, { min: 0.1, max: 10, step: 0.1 }]],
      calc: (i) => { const m = sma(C, i.len), s = stdev(C, i.len); return { m, u: m.map((x, k) => x === null ? null : x + i.mult * s[k]), d: m.map((x, k) => x === null ? null : x - i.mult * s[k]) }; },
      plots: (c) => [{ k: 'm', color: '#FF6D00', w: 1 }, { k: 'u', color: c, w: 1 }, { k: 'd', color: c, w: 1 }], label: (i) => `BB ${i.len} ${i.mult}` },
    donchian: { name: 'Donchian Channels', short: 'DC', over: true, inputs: [['len', 'Length', 20, { min: 1, max: 500 }]],
      calc: (i) => { const u = highest(H, i.len), d = lowest(Lo, i.len); return { u, d, m: u.map((x, k) => x === null ? null : (x + d[k]) / 2) }; },
      plots: (c) => [{ k: 'u', color: c, w: 1 }, { k: 'm', color: '#FF6D00', w: 1 }, { k: 'd', color: c, w: 1 }], label: (i) => `DC ${i.len}` },
    keltner: { name: 'Keltner Channels', short: 'KC', over: true, inputs: [['len', 'Length', 20, { min: 1, max: 500 }], ['mult', 'Multiplier', 2, { min: 0.1, max: 10, step: 0.1 }], ['atr', 'ATR length', 10, { min: 1, max: 200 }]],
      calc: (i) => { const m = ema(C, i.len), r = rma(tr, i.atr); return { m, u: m.map((x, k) => x === null || r[k] === null ? null : x + i.mult * r[k]), d: m.map((x, k) => x === null || r[k] === null ? null : x - i.mult * r[k]) }; },
      plots: (c) => [{ k: 'u', color: c, w: 1 }, { k: 'm', color: c, w: 1 }, { k: 'd', color: c, w: 1 }], label: (i) => `KC ${i.len} ${i.mult}` },
    supertrend: { name: 'Supertrend', short: 'ST', over: true, inputs: [['len', 'ATR length', 10, { min: 1, max: 200 }], ['mult', 'Factor', 3, { min: 0.1, max: 20, step: 0.1 }]],
      calc: (i) => {
        const atr = rma(tr, i.len), up = na(), dn = na();
        let fu = null, fl = null, dir = 1;
        for (let k = 0; k < N; k++) {
          if (atr[k] === null) continue;
          const hl2 = (H[k] + Lo[k]) / 2, bu = hl2 + i.mult * atr[k], bl = hl2 - i.mult * atr[k];
          const pu = fu, pl = fl;
          fl = (pl === null || bl > pl || C[k - 1] < pl) ? bl : pl;
          fu = (pu === null || bu < pu || C[k - 1] > pu) ? bu : pu;
          if (pu === null) dir = 1; else if (dir === -1 && C[k] > pu) dir = 1; else if (dir === 1 && C[k] < pl) dir = -1;
          if (dir === 1) up[k] = fl; else dn[k] = fu;
        }
        return { up, dn };
      },
      plots: () => [{ k: 'up', color: '#089981', w: 2 }, { k: 'dn', color: '#F23645', w: 2 }], label: (i) => `Supertrend ${i.len} ${i.mult}` },
    sar: { name: 'Parabolic SAR', short: 'SAR', over: true, inputs: [['start', 'Start', 0.02, { min: 0.001, max: 1, step: 0.001 }], ['inc', 'Increment', 0.02, { min: 0.001, max: 1, step: 0.001 }], ['max', 'Max', 0.2, { min: 0.01, max: 1, step: 0.01 }]],
      calc: (i) => {
        // ta.sar, step by step as Pine's reference writes it: the turn is judged before the clamp to the last two bars
        const o = na(); if (N < 2) return { v: o };
        let up = C[1] > C[0], ep = up ? H[1] : Lo[1], sar = up ? Lo[0] : H[0], af = i.start;
        for (let k = 1; k < N; k++) {
          let first = k === 1;
          sar += af * (ep - sar);
          if (up && sar > Lo[k]) { first = true; up = false; sar = Math.max(H[k], ep); ep = Lo[k]; af = i.start; }
          else if (!up && sar < H[k]) { first = true; up = true; sar = Math.min(Lo[k], ep); ep = H[k]; af = i.start; }
          if (!first && (up ? H[k] > ep : Lo[k] < ep)) { ep = up ? H[k] : Lo[k]; af = Math.min(af + i.inc, i.max); }
          const j = Math.max(0, k - 2);
          sar = up ? Math.min(sar, Lo[k - 1], Lo[j]) : Math.max(sar, H[k - 1], H[j]);
          o[k] = sar;
        }
        return { v: o };
      },
      plots: (c) => [{ k: 'v', color: c, w: 2, dots: true }], label: (i) => `SAR ${i.start} ${i.inc} ${i.max}` },
    rsi: { name: 'Relative Strength Index', short: 'RSI', over: false, inputs: [['len', 'Length', 14, { min: 1, max: 500 }], ['src', 'Source', 'close', Object.keys(SRC)]],
      calc: (i) => { const x = SRC[i.src]; const g = x.map((v, k) => k ? Math.max(v - x[k - 1], 0) : null), l = x.map((v, k) => k ? Math.max(x[k - 1] - v, 0) : null);
        const ag = rma(g, i.len), al = rma(l, i.len); return { v: ag.map((a, k) => a === null ? null : al[k] === 0 ? 100 : a === 0 ? 0 : 100 - 100 / (1 + a / al[k])) }; },
      plots: () => [{ k: 'v', color: '#7E57C2', w: 1.5 }], levels: [70, 50, 30], range: [0, 100], label: (i) => `RSI ${i.len}` },
    macd: { name: 'MACD', short: 'MACD', over: false, inputs: [['fast', 'Fast', 12, { min: 1, max: 500 }], ['slow', 'Slow', 26, { min: 1, max: 500 }], ['sig', 'Signal', 9, { min: 1, max: 200 }]],
      calc: (i) => { const f = ema(C, i.fast), s = ema(C, i.slow); const m = f.map((x, k) => x === null || s[k] === null ? null : x - s[k]); const sg = ema(m, i.sig);
        return { h: m.map((x, k) => x === null || sg[k] === null ? null : x - sg[k]), m, s: sg }; },
      plots: () => [{ k: 'h', hist: true }, { k: 'm', color: '#2962FF', w: 1.5 }, { k: 's', color: '#FF6D00', w: 1.5 }], levels: [0], label: (i) => `MACD ${i.fast} ${i.slow} ${i.sig}` },
    stoch: { name: 'Stochastic', short: 'Stoch', over: false, inputs: [['k', '%K length', 14, { min: 1, max: 500 }], ['ks', '%K smoothing', 1, { min: 1, max: 50 }], ['d', '%D smoothing', 3, { min: 1, max: 50 }]],
      calc: (i) => { const hh = highest(H, i.k), ll = lowest(Lo, i.k); const raw = C.map((c, k) => hh[k] === null ? null : hh[k] === ll[k] ? 50 : 100 * (c - ll[k]) / (hh[k] - ll[k]));
        const kk = sma(raw, i.ks); return { k: kk, d: sma(kk, i.d) }; },
      plots: () => [{ k: 'k', color: '#2962FF', w: 1.5 }, { k: 'd', color: '#FF6D00', w: 1.5 }], levels: [80, 20], range: [0, 100], label: (i) => `Stoch ${i.k} ${i.ks} ${i.d}` },
    atr: { name: 'Average True Range', short: 'ATR', over: false, inputs: [['len', 'Length', 14, { min: 1, max: 500 }]],
      calc: (i) => ({ v: rma(tr, i.len) }), plots: () => [{ k: 'v', color: '#B71C1C', w: 1.5 }], label: (i) => `ATR ${i.len}` },
    adx: { name: 'ADX and DI', short: 'ADX', over: false, inputs: [['len', 'DI length', 14, { min: 1, max: 200 }], ['sm', 'ADX smoothing', 14, { min: 1, max: 200 }]],
      calc: (i) => {
        const pdm = H.map((h, k) => { if (!k) return null; const u = h - H[k - 1], d = Lo[k - 1] - Lo[k]; return u > d && u > 0 ? u : 0; });
        const mdm = H.map((h, k) => { if (!k) return null; const u = h - H[k - 1], d = Lo[k - 1] - Lo[k]; return d > u && d > 0 ? d : 0; });
        const r = rma(tr.map((x, k) => k ? x : null), i.len), pp = rma(pdm, i.len), mm = rma(mdm, i.len);
        const pdi = pp.map((x, k) => x === null || !r[k] ? null : 100 * x / r[k]), mdi = mm.map((x, k) => x === null || !r[k] ? null : 100 * x / r[k]);
        const dx = pdi.map((x, k) => x === null ? null : (x + mdi[k]) ? 100 * Math.abs(x - mdi[k]) / (x + mdi[k]) : 0);
        return { adx: rma(dx, i.sm), p: pdi, m: mdi };
      },
      plots: () => [{ k: 'adx', color: '#E91E63', w: 2 }, { k: 'p', color: '#089981', w: 1 }, { k: 'm', color: '#F23645', w: 1 }], levels: [25], label: (i) => `ADX ${i.len} ${i.sm}` },
    obv: { name: 'On Balance Volume', short: 'OBV', over: false, inputs: [],
      calc: () => { const o = na(); let s = 0; for (let k = 0; k < N; k++) { if (k) s += C[k] > C[k - 1] ? V[k] : C[k] < C[k - 1] ? -V[k] : 0; o[k] = s; } return { v: o }; },
      plots: () => [{ k: 'v', color: '#2962FF', w: 1.5 }], label: () => 'OBV', vol: true },
    cci: { name: 'Commodity Channel Index', short: 'CCI', over: false, inputs: [['len', 'Length', 20, { min: 1, max: 500 }]],
      calc: (i) => { const tp = SRC.hlc3, m = sma(tp, i.len), o = na(); for (let k = i.len - 1; k < N; k++) { if (m[k] === null) continue; let md = 0; for (let j = 0; j < i.len; j++) md += Math.abs(tp[k - j] - m[k]); md /= i.len; o[k] = md ? (tp[k] - m[k]) / (0.015 * md) : 0; } return { v: o }; },
      plots: () => [{ k: 'v', color: '#2962FF', w: 1.5 }], levels: [100, 0, -100], label: (i) => `CCI ${i.len}` },
  };
  const ORDER = ['ma', 'bb', 'supertrend', 'sar', 'donchian', 'keltner', 'rsi', 'macd', 'stoch', 'adx', 'atr', 'cci', 'obv'];
  const SKEY = 'anumaan.studies.v1';
  // a stored study keeps only the inputs its definition knows; a missing or bad one falls back to the default
  let list = store.get(SKEY, []).filter(s => s && DEF[s.kind]).map(s => {
    const inp = {}, got = s.inputs || {};
    DEF[s.kind].inputs.forEach(([k, , dv, opt]) => { const v = got[k]; inp[k] = typeof dv === 'number' ? (v === undefined || v === null || !Number.isFinite(+v) ? dv : +v) : (Array.isArray(opt) && opt.includes(v) ? v : dv); });
    // a stored study can come from a shared workspace: only what is known is kept, in the form it is written in
    return { id: s.id && /^[a-z0-9]{1,16}$/i.test(s.id) ? s.id : Math.random().toString(36).slice(2, 9), kind: s.kind, inputs: inp,
      color: /^#[0-9a-f]{3,8}$/i.test(s.color) ? s.color : PAL[0], hidden: !!s.hidden };
  });
  const saveList = () => store.set(SKEY, list.map(({ _s, _v, _legend, _pane, ...s }) => s));

  // ── drawing them ────────────────────────────────────────────────────────
  const lineData = (arr) => T.map((t, k) => arr[k] === null || arr[k] === undefined || !Number.isFinite(arr[k]) ? { time: t } : { time: t, value: arr[k] });
  const plotData = (s, pl) => { const a = s._v[pl.k]; return !pl.hist ? lineData(a) :
    T.map((t, k2) => a[k2] === null ? { time: t } : { time: t, value: a[k2], color: a[k2] >= 0 ? (k2 && a[k2] < a[k2 - 1] ? 'rgba(8,153,129,0.45)' : '#089981') : (k2 && a[k2] > a[k2 - 1] ? 'rgba(242,54,69,0.45)' : '#F23645') }); };
  function paneOf(s) {
    // an oscillator gets a pane of its own after the Anumaan pane, in list order
    const osc = list.filter(x => !DEF[x.kind].over && !x.hidden);
    return 2 + osc.indexOf(s);
  }
  function detach(s) { (s._s || []).forEach(sr => { A.unfeed(sr); try { chart.removeSeries(sr); } catch (e) { /* gone */ } }); s._s = []; }
  function draw(s) {
    detach(s);
    if (s.hidden) return;
    const d = DEF[s.kind];
    s._v = d.calc(s.inputs);
    const pane = d.over ? 0 : paneOf(s);
    const fmtOpt = d.over ? { priceFormat: A.priceFmt } : (d.vol ? { priceFormat: { type: 'volume' } } : { priceFormat: A.paneFmt });
    d.plots(s.color).forEach((pl, k) => {
      let sr;
      if (pl.hist) {
        sr = chart.addSeries(LW.HistogramSeries, Object.assign({}, quiet, fmtOpt), pane);
        A.feed(sr, plotData(s, pl));
      } else {
        sr = chart.addSeries(LW.LineSeries, Object.assign({ color: pl.color, lineWidth: pl.w || 1.5, lastValueVisible: !d.over || k === 0, priceLineVisible: false, crosshairMarkerVisible: false },
          pl.dots ? { lineVisible: false, pointMarkersVisible: true, pointMarkersRadius: 1.5 } : {}, fmtOpt), pane);
        A.feed(sr, plotData(s, pl));
      }
      s._s.push(sr);
      // a new pane takes the price chart's scale mode (logarithmic by default): an oscillator's is always regular
      if (k === 0 && !d.over) chart.priceScale('right', pane).applyOptions({ mode: LW.PriceScaleMode.Normal, autoScale: true, scaleMargins: { top: 0.12, bottom: 0.08 } });
      if (k === 0 && d.levels) d.levels.forEach(lv => sr.createPriceLine({ price: lv, color: K.axis, lineWidth: 1, lineStyle: LW.LineStyle.Dashed, axisLabelVisible: false, title: '' }));
      if (k === 0 && d.range) sr.applyOptions({ autoscaleInfoProvider: () => ({ priceRange: { minValue: d.range[0], maxValue: d.range[1] } }) });
    });
  }
  function redrawAll() {
    list.forEach(detach);
    // empty panes beyond the Anumaan pane go; then every study is drawn again so panes keep list order
    for (let k = chart.panes().length - 1; k >= 2; k--) { try { chart.removePane(k); } catch (e) { /* in use */ } }
    list.forEach(draw);
    A.sizePanes();
    legends();
    requestAnimationFrame(() => requestAnimationFrame(legends));     // pane heights settle on the next layout
  }
  new ResizeObserver(() => requestAnimationFrame(legends)).observe(el);

  // ── their status lines: name, values at the crosshair, eye, settings, remove ──
  const legBox0 = mk('slegend', A.legend);
  const paneLegs = [];
  let crossI = null;
  function valueAt(s, i) {
    if (s.hidden || !s._v) return '';
    const d = DEF[s.kind];
    return d.plots(s.color).map(pl => {
      const a = s._v[pl.k], v = a ? a[i] : null;
      const dec = d.over ? p.decimals : (d.vol ? 0 : 2);
      const txt = d.vol && v !== null ? A.fmtVol(Math.abs(v)).replace(/^/, v < 0 ? '−' : '') : (d.over ? A.fmtPx(v) : fmt(v, dec));
      return `<span class="v" style="color:${pl.color || (v >= 0 ? K.textUp : K.textDown)}">${v === null || v === undefined ? '∅' : txt}</span>`;
    }).join('');
  }
  const BTN = {
    eye: '<svg viewBox="0 0 18 18" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M1.5 9s2.8-5 7.5-5 7.5 5 7.5 5-2.8 5-7.5 5-7.5-5-7.5-5z"/><circle cx="9" cy="9" r="2.2"/></svg>',
    gear: '<svg viewBox="0 0 18 18" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="9" cy="9" r="2.4"/><path d="M9 1.5v2.2M9 14.3v2.2M1.5 9h2.2M14.3 9h2.2M3.7 3.7l1.5 1.5M12.8 12.8l1.5 1.5M3.7 14.3l1.5-1.5M12.8 5.2l1.5-1.5"/></svg>',
    x: '<svg viewBox="0 0 18 18" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 4l10 10M14 4L4 14"/></svg>',
  };
  function row(s) {
    const d = DEF[s.kind];
    return `<div class="srow${s.hidden ? ' off' : ''}" data-id="${s.id}"><span class="sname">${d.label(s.inputs)}</span><span class="svals">${valueAt(s, at(crossI))}</span>` +
      `<span class="sbtn"><button type="button" data-x="eye" title="${s.hidden ? 'Show' : 'Hide'}">${BTN.eye}</button>` +
      `<button type="button" data-x="gear" title="Settings">${BTN.gear}</button><button type="button" data-x="rm" title="Remove">${BTN.x}</button></span></div>`;
  }
  function legends() {
    legBox0.innerHTML = list.filter(s => DEF[s.kind].over).map(row).join('') + compareRows();
    paneLegs.forEach(x => x.remove()); paneLegs.length = 0;
    const ps = chart.panes();
    list.filter(s => !DEF[s.kind].over).forEach(s => {
      const lg = mk('legend pane slegend', wrapEl);
      lg.innerHTML = row(s);
      if (!s.hidden) {
        const k = paneOf(s);
        let top = 0; for (let j = 0; j < k && j < ps.length; j++) top += ps[j].getHeight() + 1;
        lg.style.top = (top + 6) + 'px';
      } else lg.style.display = 'none';
      paneLegs.push(lg);
    });
    hiddenNote();
  }
  function hiddenNote() {
    const off = list.filter(s => !DEF[s.kind].over && s.hidden);
    if (off.length) legBox0.insertAdjacentHTML('beforeend', off.map(row).join(''));
  }
  // the bar a status line shows: the crosshair's, else the last; in replay never one after the replay bar
  const at = (i) => { const li = A.lastIndex(); return i === null || i === undefined || i > li ? li : i; };
  function paintValues(i) {
    crossI = i;
    document.querySelectorAll('.srow').forEach(r => {
      const s = list.find(x => x.id === r.dataset.id);
      if (s) r.querySelector('.svals').innerHTML = valueAt(s, at(i));
    });
    cmpValues(i);
  }
  chart.subscribeCrosshairMove((pr) => paintValues(pr && pr.time !== undefined ? byTime.get(pr.time) : undefined));
  wrapEl.addEventListener('click', (ev) => {
    const b = ev.target.closest('.srow button'); if (!b) return;
    const id = b.closest('.srow').dataset.id, s = list.find(x => x.id === id); if (!s) return;
    if (b.dataset.x === 'eye') { s.hidden = !s.hidden; saveList(); redrawAll(); }
    if (b.dataset.x === 'rm') { detach(s); list = list.filter(x => x !== s); saveList(); redrawAll(); }
    if (b.dataset.x === 'gear') openSettings(s);
  });

  // ── menus and dialogs ───────────────────────────────────────────────────
  const pop = mk('spop', document.body); pop.hidden = true;
  const closePop = () => { pop.hidden = true; pop.innerHTML = ''; };
  document.addEventListener('pointerdown', (ev) => { if (!pop.hidden && !pop.contains(ev.target) && !ev.target.closest('#strip')) closePop(); }, true);
  // Escape closes the menu and gives the keys back (its search box kept them)
  window.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && !pop.hidden) { ev.stopImmediatePropagation(); if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); closePop(); } }, true);
  function place(anchor, wide) {
    pop.hidden = false; pop.classList.toggle('wide', !!wide);
    const r = anchor.getBoundingClientRect(), w = pop.offsetWidth;
    pop.style.left = Math.max(6, Math.min(r.left, window.innerWidth - w - 6)) + 'px';
    pop.style.top = (r.bottom + 4) + 'px';
    pop.style.maxHeight = (window.innerHeight - r.bottom - 14) + 'px';
  }
  function addStudy(kind) {
    const d = DEF[kind];
    const used = new Set(list.map(s => s.color));
    const s = { id: Math.random().toString(36).slice(2, 9), kind, inputs: Object.fromEntries(d.inputs.map(i => [i[0], i[2]])), color: PAL.find(c => !used.has(c)) || PAL[0], hidden: false };
    if (kind === 'ma') { const n = list.filter(x => x.kind === 'ma').length; s.inputs.len = [20, 50, 200, 100, 10][n % 5]; }
    list.push(s); saveList(); redrawAll();
  }
  function openIndicators(anchor) {
    const item = (k) => `<button type="button" class="mi" data-k="${k}"><span class="lb">${DEF[k].name}</span><span class="kb">${DEF[k].short}</span></button>`;
    pop.innerHTML = `<div class="ptitle">Indicators</div><input class="psearch" placeholder="Search" />` +
      `<div class="plist"><div class="pgroup">On the price chart</div>${ORDER.filter(k => DEF[k].over).map(item).join('')}` +
      `<div class="pgroup">In a pane</div>${ORDER.filter(k => !DEF[k].over).map(item).join('')}</div>` +
      `<div class="pnote">Added for every symbol, and kept in your workspace. The Anumaan pane stays.</div>`;
    place(anchor, true);
    const q = pop.querySelector('.psearch');
    q.addEventListener('input', () => { const v = q.value.toLowerCase(); pop.querySelectorAll('.mi').forEach(b => { b.hidden = !b.textContent.toLowerCase().includes(v); }); });
    pop.querySelector('.plist').addEventListener('click', (ev) => { const b = ev.target.closest('.mi'); if (b) { addStudy(b.dataset.k); b.classList.add('added'); setTimeout(() => b.classList.remove('added'), 500); } });
    if (!matchMedia('(pointer: coarse)').matches) q.focus();
  }
  function openSettings(s) {
    const d = DEF[s.kind];
    const field = ([k, lab, , opt]) => Array.isArray(opt)
      ? `<label>${lab}<select data-k="${k}">${opt.map(o => `<option${o === s.inputs[k] ? ' selected' : ''}>${o}</option>`).join('')}</select></label>`
      : `<label>${lab}<input type="number" data-k="${k}" value="${s.inputs[k]}" min="${opt.min}" max="${opt.max}" step="${opt.step || 1}"></label>`;
    pop.innerHTML = `<div class="ptitle">${d.name}</div><div class="pform">${d.inputs.map(field).join('')}` +
      (d.plots(s.color).some(pl => pl.color === s.color) ? `<label>Colour<input type="color" data-k="__color" value="${s.color}"></label>` : '') +
      `</div><div class="pbtns"><button type="button" data-b="def">Defaults</button><button type="button" data-b="ok" class="pri">Apply</button></div>`;
    const anchor = document.querySelector(`.srow[data-id="${s.id}"]`) || strip;
    place(anchor);
    pop.querySelector('.pbtns').addEventListener('click', (ev) => {
      const b = ev.target.closest('button'); if (!b) return;
      if (b.dataset.b === 'def') { s.inputs = Object.fromEntries(d.inputs.map(i => [i[0], i[2]])); }
      else pop.querySelectorAll('[data-k]').forEach(f => {
        const k = f.dataset.k;
        if (k === '__color') s.color = f.value;
        else if (f.tagName === 'SELECT') s.inputs[k] = f.value;
        else { const spec = d.inputs.find(i => i[0] === k)[3]; let v = Number(f.value); if (!Number.isFinite(v)) v = s.inputs[k]; v = Math.max(spec.min, Math.min(spec.max, v)); s.inputs[k] = spec.step ? v : Math.round(v); }
      });
      saveList(); closePop(); redrawAll();
    });
  }

  // ── chart type ──────────────────────────────────────────────────────────
  const TYPES = [['candles', 'Candles'], ['hollow', 'Hollow candles'], ['bars', 'Bars'], ['ha', 'Heikin Ashi'], ['line', 'Line'], ['area', 'Area']];
  const TICON = {
    candles: '<path d="M5 2v3M5 12v4M13 1v4M13 11v5"/><rect x="3" y="5" width="4" height="7" rx=".5" fill="currentColor"/><rect x="11" y="5" width="4" height="6" rx=".5"/>',
    hollow: '<path d="M5 2v3M5 12v4M13 1v4M13 11v5"/><rect x="3" y="5" width="4" height="7" rx=".5"/><rect x="11" y="5" width="4" height="6" rx=".5"/>',
    bars: '<path d="M5 2v14M3 5h2M5 12h2M13 2v13M11 10h2M13 5h2"/>',
    ha: '<path d="M5 3v12M13 2v13"/><rect x="3" y="6" width="4" height="6" rx=".5" fill="currentColor"/><rect x="11" y="4" width="4" height="7" rx=".5" fill="currentColor"/>',
    line: '<path d="M2 14l4-5 3 3 7-8"/>', area: '<path d="M2 14l4-5 3 3 7-8v12H2z" fill="currentColor" fill-opacity=".25"/><path d="M2 14l4-5 3 3 7-8"/>',
  };
  const ti = (k) => `<svg viewBox="0 0 18 18" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${TICON[k]}</svg>`;
  function openTypes(anchor) {
    pop.innerHTML = '<div class="plist">' + TYPES.map(([k, lab]) => `<button type="button" class="mi${A.type() === k ? ' on' : ''}" data-k="${k}">${ti(k)}<span class="lb">${lab}</span></button>`).join('') + '</div>';
    place(anchor);
    pop.querySelector('.plist').addEventListener('click', (ev) => { const b = ev.target.closest('.mi'); if (!b) return; A.setType(b.dataset.k); closePop(); syncStrip(); });
  }

  // ── ranges, as the presets under TradingView's chart ─────────────────────
  const DAY = 86400;
  const RANGES = [['1D', DAY], ['5D', 5 * DAY], ['1M', 30.4 * DAY], ['3M', 91 * DAY], ['6M', 182 * DAY], ['YTD', 'ytd'], ['1Y', 365 * DAY], ['5Y', 5 * 365 * DAY], ['All', 'all']];
  function setRange(spec) {
    const li = A.lastIndex(), last = T[li];          // the last bar shown: in replay, the replay bar
    let from = 0;
    if (spec === 'ytd') { const d = new Date(last * 1000); spec = last - Date.UTC(d.getUTCFullYear(), 0, 1) / 1000; }
    if (spec !== 'all') { const t0 = last - spec; let k = li; while (k > 0 && T[k - 1] >= t0) k--; from = k; }
    if (spec !== 'all' && li - from < 2) A.setStatus(`That is ${li - from + 1 === 1 ? 'one bar' : li - from + 1 + ' bars'} on ${A.title.tf}: the last 8 are shown. A shorter interval shows more`, 4500);
    else if (spec !== 'all' && last - spec < T[0] - 5 * DAY) A.setStatus(`Every bar is shown: this ${A.title.tf} chart starts ${dayOf(T[0])}`, 4500);
    from = Math.min(from, Math.max(0, li - 7));
    chart.timeScale().setVisibleLogicalRange({ from: from - 0.5, to: li + (document.body.classList.contains('replaying') ? Math.max(5, (li + 1 - from) * 0.1) : A.roomBars(li + 1 - from)) });   // room for the profile and cone
    chart.priceScale('right', 0).applyOptions({ autoScale: true });
    A.later();
  }
  // ── the range menu: the presets, then go to a date ──────────────────────
  // One control: the interval is chosen in the page's toolbar, and how much of it is in view here.
  const RTIP = { '1D': 'the last day', '5D': 'the last 5 days', '1M': 'the last month', '3M': 'the last 3 months', '6M': 'the last 6 months',
                 YTD: 'the year to date', '1Y': 'the last year', '5Y': 'the last 5 years', All: 'every bar' };
  function openGoto(anchor, focusDate) {
    const li = A.lastIndex();
    const d = new Date(T[li] * 1000).toISOString().slice(0, 10), d0 = new Date(T[0] * 1000).toISOString().slice(0, 10);
    pop.innerHTML = `<div class="ptitle">Show</div><div class="rgrid">` +
      RANGES.map(([k]) => `<button type="button" class="rb" data-r="${k}" title="Show ${RTIP[k]}">${k}</button>`).join('') + '</div>' +
      `<div class="ptitle">Go to</div><div class="pform"><label>Date<input type="date" value="${d}" min="${d0}" max="${d}"></label></div>` +
      `<div class="pbtns"><button type="button" class="pri" data-b="go">Go to</button></div>`;
    place(anchor);
    pop.querySelector('.rgrid').addEventListener('click', (ev) => {
      const b = ev.target.closest('.rb'); if (!b) return;
      setRange(RANGES.find(r => r[0] === b.dataset.r)[1]); closePop();
    });
    if (focusDate) pop.querySelector('input').focus();
    const go = () => {
      const v = pop.querySelector('input').value; if (!v) return;
      const t = Date.parse(v + 'T00:00:00Z') / 1000; let k = 0; while (k < A.lastIndex() && T[k] < t) k++;
      const r = chart.timeScale().getVisibleLogicalRange(), w = r ? r.to - r.from : 120;
      chart.timeScale().setVisibleLogicalRange({ from: k - w / 2, to: k + w / 2 });
      chart.priceScale('right', 0).applyOptions({ autoScale: true });
      A.later();
      closePop();
    };
    pop.querySelector('[data-b="go"]').addEventListener('click', go);
    pop.querySelector('input').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') go(); });
  }

  // ── snapshot: the chart's canvas under its status line, saved as a PNG ────
  const dayOf = (t) => { const s = new Date(t * 1000).toISOString(); return `${s.slice(8, 10)} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+s.slice(5, 7) - 1]} ${s.slice(0, 4)}`; };
  function snapshot() {
    const cv = chart.takeScreenshot();
    const head = 34, out = document.createElement('canvas');
    out.width = cv.width; out.height = cv.height + head * (cv.width / el.clientWidth);
    const r = cv.width / el.clientWidth, ctx = out.getContext('2d');
    ctx.fillStyle = K.bg; ctx.fillRect(0, 0, out.width, out.height);
    ctx.drawImage(cv, 0, head * r);
    const li = A.lastIndex(), b = p.bars[li], prev = li ? p.bars[li - 1].close : b.open, ch = b.close - prev;      // in replay, the replay bar
    ctx.scale(r, r);
    ctx.font = `600 14px ${K.font}`; ctx.fillStyle = K.ink; ctx.textBaseline = 'middle';
    const t1 = `${A.title.name} · ${A.title.tf} · ${A.title.exchange} · ${dayOf(T[li])}${li < N - 1 ? ' · replay' : ''}`;
    ctx.fillText(t1, 12, head / 2);
    let x = 12 + ctx.measureText(t1).width + 14;
    ctx.font = `12px ${K.monoFont}`;
    ctx.fillStyle = b.close >= b.open ? K.candleUp : K.candleDown;
    const q = `O ${A.fmtPx(b.open)}  H ${A.fmtPx(b.high)}  L ${A.fmtPx(b.low)}  C ${A.fmtPx(b.close)}  ${A.signed(ch, A.fmtPx)} (${A.signed(ch / Math.abs(prev || 1) * 100, x => x.toFixed(2))}%)`;
    ctx.fillText(q, x, head / 2);
    ctx.fillStyle = K.axis; ctx.textAlign = 'right';
    ctx.fillText(`Anumaan · ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC`, el.clientWidth - 12, head / 2);
    const a = document.createElement('a');
    a.download = `${A.title.name}_${A.title.tf}_${new Date().toISOString().slice(0, 10)}.png`.replace(/[^\w.\-]+/g, '_');
    a.href = out.toDataURL('image/png');
    document.body.appendChild(a); a.click(); a.remove();
    A.setStatus('Snapshot saved as ' + a.download, 2500);
  }
  // ── full screen: the chart's frame fills the screen ─────────────────────
  function fullscreen() {
    const fe = window.frameElement, doc = window.parent.document;
    try {
      if (doc.fullscreenElement) doc.exitFullscreen();
      else if (fe && fe.requestFullscreen) fe.requestFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    } catch (e) { A.setStatus('Full screen is not allowed here', 2500); }
  }

  // ── compare: other symbols from the page, rebased to this one at the left edge of the view ──
  const cmp = (p.compare || []).map(c => ({ ...c, sr: chart.addSeries(LW.LineSeries, Object.assign({ color: c.color, lineWidth: 1.5 }, quiet, { priceFormat: A.priceFmt }), 0) }));
  let base = null;
  function rebase() {
    if (!cmp.length) return;
    const r = chart.timeScale().getVisibleLogicalRange();
    let k = Math.max(0, Math.min(N - 1, Math.ceil(r ? r.from : 0)));
    const k0 = k;
    while (k < N - 1 && cmp.some(c => c.c[k] === null)) k++;
    if (k === base) return;
    base = k;
    cmp.forEach(c => {
      let j = k; while (j < N - 1 && c.c[j] === null) j++;
      const f = c.c[j] ? C[j] / c.c[j] : 1;
      c.k = j; c.f = f;
      A.feed(c.sr, T.map((t, q) => c.c[q] === null ? { time: t } : { time: t, value: c.c[q] * f }));
    });
    if (k0 !== k) { /* the view starts before a compared symbol's history: rebased where both exist */ }
  }
  function compareRows() {
    return cmp.map(c => `<div class="crow"><span class="cdot" style="background:${c.color}"></span><span class="sname">${A.esc(c.name)}</span><span class="cval" data-c="${A.esc(c.name)}"></span></div>`).join('');
  }
  function cmpValues(i) {
    const k = at(i);
    cmp.forEach(c => {
      const elx = legBox0.querySelector(`.cval[data-c="${CSS.escape(c.name)}"]`);
      if (!elx) return;
      const v = c.c[k], b0 = c.c[c.k];
      elx.innerHTML = v === null || !b0 ? '∅' : `<span style="color:${c.color}">${A.fmtPx(v)}</span> <span class="v" style="color:${v >= b0 ? K.textUp : K.textDown}">${A.signed((v / b0 - 1) * 100, x => x.toFixed(2))}%</span>` +
        ` <span class="muted">vs ${A.esc(A.title.name)} ${A.signed((C[k] / C[c.k] - 1) * 100, x => x.toFixed(2))}%</span>`;
    });
  }
  if (cmp.length) {
    let raf = 0;
    chart.timeScale().subscribeVisibleLogicalRangeChange(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => { rebase(); cmpValues(crossI); }); });
  }

  // ── the strip ───────────────────────────────────────────────────────────
  const SI = {
    fx: '<path d="M3 15c3 0 3-12 6-12M5 8h5M11 9l5 6M16 9l-5 6"/>',
    replay: '<path d="M3.5 9a5.5 5.5 0 1 0 1.6-3.9"/><path d="M3 2.8v3.4h3.4"/><path d="M8 6.6v4.8l3.6-2.4z" fill="currentColor"/>',
    cal: '<rect x="2.5" y="3.5" width="13" height="12" rx="1.5"/><path d="M2.5 7.5h13M6 2v3M12 2v3"/>',
    cam: '<path d="M2.5 6h3l1.5-2h4l1.5 2h3v8.5h-13z"/><circle cx="9" cy="10" r="2.6"/>',
    full: '<path d="M2.5 6.5v-4h4M11.5 2.5h4v4M15.5 11.5v4h-4M6.5 15.5h-4v-4"/>',
    ruler: '<path d="M2 12.5L12.5 2 16 5.5 5.5 16z"/><path d="M4.6 9.9l1.6 1.6M7 7.5l2.3 2.3M9.4 5.1L11 6.7"/>',
    pen: '<path d="M3 15l1-4 8-8 3 3-8 8z"/><path d="M10.5 4.5l3 3"/>',
  };
  const si = (k) => `<svg viewBox="0 0 18 18" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${SI[k]}</svg>`;
  strip.innerHTML = `<div class="sg"><button type="button" class="ib drawt" data-s="draw" title="Drawing tools">${si('pen')}</button>` +
    `<button type="button" class="ib" data-s="type" title="Chart type"></button>` +
    `<button type="button" class="tb" data-s="ind" title="Indicators">${si('fx')}<span>Indicators</span></button></div>` +
    `<div class="sg"><button type="button" class="tb" data-s="goto" title="Range and go to date · Alt+G">${si('cal')}<span>Range</span></button>` +
    `<button type="button" class="tb" data-s="replay" title="Bar replay: play the chart forward from any bar, with paper trades">${si('replay')}<span>Replay</span></button>` +
    `<button type="button" class="tb" data-s="measure" title="Measure: change, bars and time between two points · Shift+drag">${si('ruler')}<span>Measure</span></button></div>` +
    `<div class="sg end"><span class="sstatus"></span>` +
    `<button type="button" class="ib" data-s="snap" title="Snapshot: save the chart as a PNG">${si('cam')}</button>` +
    `<button type="button" class="ib" data-s="full" title="Full screen · Shift+F">${si('full')}</button></div>`;
  function syncStrip() {
    const b = strip.querySelector('[data-s="type"]');
    b.innerHTML = ti(A.type()); b.title = 'Chart type: ' + TYPES.find(t => t[0] === A.type())[1];
  }
  strip.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    const s = b.dataset.s;
    if (s === 'measure') { closePop(); A.setTool('measure'); return; }
    if (s === 'replay') { closePop(); if (A.replay) A.replay.toggle(); return; }
    if (!pop.hidden && pop.dataset.for === s) { closePop(); return; }
    closePop(); pop.dataset.for = s || '';
    if (s === 'type') openTypes(b);
    if (s === 'ind') openIndicators(b);
    if (s === 'goto') openGoto(b);
    if (s === 'snap') snapshot();
    if (s === 'full') fullscreen();
    if (s === 'draw') { document.body.classList.toggle('rail-open'); b.classList.toggle('on', document.body.classList.contains('rail-open')); }
  });
  A.closeRail = () => { if (matchMedia('(max-width: 640px)').matches) { document.body.classList.remove('rail-open'); strip.querySelector('.drawt').classList.remove('on'); } };
  A.onTool = (t) => strip.querySelector('[data-s="measure"]').classList.toggle('on', t === 'measure');
  A.addStudy = addStudy;
  const status = strip.querySelector('.sstatus');
  let stT = 0;
  A.setStatus = (txt, ms) => { status.textContent = txt || ''; clearTimeout(stT); if (ms) stT = setTimeout(() => { status.textContent = ''; }, ms); };
  function onKey(ev) {
    const t = ev.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
    if (typing) return;
    if (ev.altKey && ev.code === 'KeyG') { ev.preventDefault(); closePop(); pop.dataset.for = 'goto'; openGoto(strip.querySelector('[data-s="goto"]'), true); }
    if (ev.shiftKey && !ev.altKey && !ev.ctrlKey && !ev.metaKey && ev.code === 'KeyF') { ev.preventDefault(); fullscreen(); }
    if (ev.key === 'Escape') closePop();
  }
  A.pageKeys('StripKeys', onKey);

  A.onCut(() => paintValues(crossI));
  const recalc = () => list.forEach(s => { if (!s.hidden && s._s) { s._v = DEF[s.kind].calc(s.inputs); DEF[s.kind].plots(s.color).forEach((pl, j) => A.feed(s._s[j], plotData(s, pl))); } });
  // the last price moved: the indicators follow it, at most once a second
  let liveT = null;
  A.onLast(() => { if (liveT) return; liveT = setTimeout(() => {
    liveT = null;
    const k = N - 1, b = p.bars[k];
    O[k] = b.open; H[k] = b.high; Lo[k] = b.low; C[k] = b.close; V[k] = p.vols[k].value || 0;
    SRC.hl2[k] = (H[k] + Lo[k]) / 2; SRC.hlc3[k] = (H[k] + Lo[k] + C[k]) / 3; SRC.ohlc4[k] = (O[k] + H[k] + Lo[k] + C[k]) / 4;
    tr[k] = k ? Math.max(H[k] - Lo[k], Math.abs(H[k] - C[k - 1]), Math.abs(Lo[k] - C[k - 1])) : H[k] - Lo[k];
    recalc();
    paintValues(crossI);
  }, A.title.kite ? 300 : 1000); });
  // a live chart has grown, or the script has read it again: the studies and the compared lines are worked out anew
  A.onGrow(() => {
    load();
    recalc();
    base = null; rebase(); paintValues(crossI);
  });
  // a compared symbol's own trades move the end of its line
  A.onOthers((k) => cmp.forEach(c => {
    const q = k.filter(x => x[0] === c.t).pop(); if (!q || A.cut() !== null) return;
    c.c[N - 1] = q[1];
    if (c.f) { try { c.sr.update({ time: T[N - 1], value: q[1] * c.f }, true); } catch (e) { /* fed again with the next bar */ } }
    cmpValues(crossI);
  }));
  A.setRangeSpec = (k) => { const r = RANGES.find(x => x[0] === k); if (r) setRange(r[1]); };
  syncStrip();
  redrawAll();
  rebase();
  cmpValues(null);
})();
