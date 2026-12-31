/* Search and commands from the keyboard: start typing anywhere, or press "/", and this opens over the page. It lives in
   the page's own document (this frame has no face) and stays through every rerun. What NSE and BSE list (listed.json, asked of
   the exchanges every day by engine/listed.py; symbols.json until then) is here in the browser, so suggestions come as you type; what they do not hold goes to Yahoo's search on the server. Commands
   press the page's own buttons, so there is one way each thing is done. */
(function () {
  let P, D;
  try { P = window.parent; D = P.document; } catch (e) { return; }        // a page that is not ours
  let names = [], bse = [], both = new Map(), nseOf = new Map(), us = {}, lists = null, listT = null, nav = { watch: [], tf: 'D' }, box = null, input, list, sumEl, items = [], at = 0, back = null;
  let placed = '', moved = false, brought = false, draft = '', opened = false;      // the symbol last put into a formula; a row chosen by hand; the box holds this chart's own formula, untouched; a formula left unfinished
  // [symbol, name, S share | F fund, tier] of NSE; [symbol, name, S | M | F, number] of what is on BSE alone; [symbol, number] of what is on both; BSE's indices
  function take(j) { names = j.n; bse = j.b.concat(j.i.map(x => [x[0], x[1], 'I', ''])); both = new Map(j.d); nseOf = new Map(j.d.map(x => [x[1], x[0]])); us = j.u || {}; }
  fetch('symbols.json').then(r => r.json()).then(j => { if (!names.length) names = j; }).catch(() => {});
  // the day's lists, when the terminal has new ones. On its first start they come seconds after the page: looked for again meanwhile
  function renew(v, n) {
    if (v === undefined || (v === lists && !n)) return;
    lists = v; clearTimeout(listT);
    const again = () => { if (n < 8) listT = setTimeout(() => renew(v, n + 1), 8000); }; n = n || 0;
    fetch('../ui.components.anumaan_lists/listed.json?v=' + v + '.' + n).then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => { take(j); if (box && !box.hidden && input.value && !moved) draw(); }).catch(again);
  }
  const esc = (s) => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (q) => D.querySelector(q);
  const WINDOW = '[data-testid="stDialog"]:not(.an-gone)';      // an open window: one put away (leave, below) is not
  const press = (q, text) => { const b = [...D.querySelectorAll(q)].find(x => !text || x.textContent.trim().toLowerCase() === text.toLowerCase()); if (b) { b.click(); return true; } return false; };
  const frames = () => [...D.querySelectorAll('.st-key-chartframe iframe, .st-key-chartgrid iframe')];
  // the chart you are working on: with several on show, the active one
  const chartWin = () => { let first = null; for (const f of frames()) { try { const w = f.contentWindow; if (!w.AN) continue; first = first || w; if (w.ANUMAAN.title.active) return w; } catch (e) {} } return first; };
  const withChart = (fn) => { const w = chartWin(); if (w) { fn(w); w.focus(); } };
  const inChart = (q) => { const w = chartWin(), b = w && w.document.querySelector(q); if (b) { b.click(); w.focus(); return; } for (const f of frames()) { try { const b = f.contentDocument.querySelector(q); if (b) { b.click(); f.contentWindow.focus(); return; } } catch (e) {} } };
  const tab = (t) => { if (press('.st-key-desk button[role="tab"]', t)) $('.st-key-desk').scrollIntoView({ behavior: 'smooth', block: 'start' }); };

  const shown = (t) => [...D.querySelectorAll('.st-key-desk button[role="tab"]')].some(x => x.textContent.trim() === t && x.offsetParent);   // a tab that does not apply is hidden
  const TFS = ['1m', '5m', '15m', '30m', '1h', '4h', 'D', 'W', 'M'];
  const TFW = { '1m': '1 minute', '5m': '5 minutes', '15m': '15 minutes', '30m': '30 minutes', '1h': '1 hour hourly', '4h': '4 hours', D: 'day daily', W: 'week weekly', M: 'month monthly' };
  const COMMANDS = TFS.map(t => [t, 'Interval · ' + TFW[t].split(' ').slice(0, 2).join(' '), TFW[t] + ' interval', () => press('.st-key-tf_seg button', t)]).concat([
    ['Alerts', 'Price alerts', 'alerts price bell', () => press('.st-key-tb_alerts button')],
    ['Board', 'A whole list at once: returns and readings', 'board scan screener overview table monitor heatmap', () => press('.st-key-tb_board button')],
    ['Chart layout', 'One to four charts', 'layout split grid charts', () => press('.st-key-tb_layout button')],
    ['Compare', 'Draw other symbols on this chart', 'compare overlay', () => press('.st-key-tb_compare button')],
    ['Settings', "The script's inputs", 'settings inputs', () => press('.st-key-tb_settings button')],
    ['Workspace', 'Open it on another device, export', 'workspace sync cloud export', () => press('.st-key-tb_ws button')],
    ['My list', 'Add or remove this symbol', 'my list bookmark star watchlist add', () => press('.st-key-tb_star button')],
    ['Refresh', 'Reload bars and quotes', 'refresh reload', () => press('.st-key-tb_refresh button')],
    ['Replay', 'Play the chart bar by bar', 'replay', () => inChart('#strip [data-s="replay"]')],
    ['Indicators', 'Add to the chart', 'indicators studies', () => inChart('#strip [data-s="ind"]')],
    ['Paper', 'Light appearance', 'paper light theme', () => press('.st-key-ap_seg button', 'Paper')],
    ['Slate', 'Dark appearance', 'slate dark theme night', () => press('.st-key-ap_seg button', 'Slate')],
    ['Volume', 'Show or hide', 'volume', () => press('.st-key-vol_seg button', 'Volume')],
    ['Surprise', 'The Anumaan pane', 'surprise pane', () => press('.st-key-pane_seg button', 'Surprise')],
    ['Proof', 'The Anumaan pane', 'proof pane', () => press('.st-key-pane_seg button', 'Proof')],
  ]).concat(['Overview', 'Financials', 'Risk', 'News', 'Data', 'Forecast', 'Plan', 'Audit', 'Signals'].map(t => [t, 'Tab', t.toLowerCase() + ' tab', () => tab(t)]))
    .concat([['Keyboard shortcuts', 'Every key', 'keyboard shortcuts keys help', () => help()]]);
  // the chart's own tools and indicators: found from three letters on, so they never crowd a symbol's first letters
  const tool = (n, d, w, t) => [n, d, w, () => withChart(x => x.AN.setTool(t)), 'Tool'];
  const study = (n, d, k) => [n, d, n + ' ' + d + ' indicator', () => withChart(x => x.AN.addStudy(k)), 'Indicator'];
  const MORE = [tool('Measure', 'Change, bars and time between two points', 'measure ruler distance', 'measure'),
    tool('Trend line', 'Draw on the chart', 'trend line trendline', 'trend'), tool('Ray', 'Draw on the chart', 'ray', 'ray'), tool('Parallel channel', 'Draw on the chart', 'parallel channel', 'channel'),
    tool('Horizontal line', 'Draw on the chart', 'horizontal line hline support resistance', 'hline'), tool('Horizontal ray', 'Draw on the chart', 'horizontal ray', 'hray'),
    tool('Vertical line', 'Draw on the chart', 'vertical line vline', 'vline'), tool('Rectangle', 'Draw on the chart', 'rectangle box', 'rect'),
    tool('Fibonacci', 'Retracement and extensions', 'fibonacci retracement fib', 'fib'), tool('Long position', 'Entry, stop and target', 'long position risk reward', 'long'),
    tool('Short position', 'Entry, stop and target', 'short position risk reward', 'short'), tool('Text', 'A note on the chart', 'text note', 'text'),
    study('MA', 'Moving Average', 'ma'), study('Bollinger Bands', 'On the price', 'bb'), study('Supertrend', 'On the price', 'supertrend'), study('Parabolic SAR', 'On the price', 'sar'),
    study('Donchian Channels', 'On the price', 'donchian'), study('Keltner Channels', 'On the price', 'keltner'), study('RSI', 'Relative Strength Index', 'rsi'), study('MACD', 'In a pane', 'macd'),
    study('Stochastic', 'In a pane', 'stoch'), study('ADX and DI', 'In a pane', 'adx'), study('ATR', 'Average True Range', 'atr'), study('CCI', 'Commodity Channel Index', 'cci'), study('OBV', 'On Balance Volume', 'obv'),
    ['Log scale', 'On or off', 'log logarithmic scale', () => withChart(x => x.AN.toggleLog()), 'Command'],
    ['Range', 'How much is in view, or go to a date', 'range go to date', () => inChart('#strip [data-s="goto"]'), 'Command'],
    ['Snapshot', 'Save the chart as a picture', 'snapshot screenshot image png save', () => inChart('#strip [data-s="snap"]'), 'Command'],
    ['Full screen', 'The chart alone', 'full screen fullscreen', () => inChart('#strip [data-s="full"]'), 'Command']];
  const cmdRow = (c) => ({ k: 'cmd', sym: c[0], desc: c[1], tag: c[4] || (c[1].startsWith('Interval') ? 'Interval' : c[1] === 'Tab' ? 'Tab' : 'Command'), run: c[3] });

  const sq = (x) => x.toUpperCase().replace(/[^A-Z0-9]/g, '');
  // what people call a company or an index, where its symbol and name do not say so
  const ALIAS = { 'L&T': 'LT', RIL: 'RELIANCE', HUL: 'HINDUNILVR', ZOMATO: 'ETERNAL', FINNIFTY: 'CNXFINANCE', 'FIN NIFTY': 'CNXFINANCE', WTI: 'USOIL', BRENT: 'UKOIL', NIKKEI: 'NI225', FTSE: 'UKX' };
  // one letter wrong, missing, extra or swapped with the next
  function oneOff(a, b) {
    if (a === b) return true;
    const la = a.length, lb = b.length; if (Math.abs(la - lb) > 1) return false;
    let i = 0; while (i < la && i < lb && a[i] === b[i]) i++;
    return a.slice(i + 1) === b.slice(i + 1) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
  }
  const MON = ['JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER'];
  // the month (and year) said in what was typed, and the name before it; null where there is none
  function month(q, futs) {
    let w = q.split(/\s+/).filter(x => !/^(FUT|FUTURES?|CONTRACT)$/.test(x));
    const one = w.length === 1 && /^(.+?)(\d\d)?(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)$/.exec(w[0]);
    if (one && futs.some(f => f[1] === one[1] + '1!')) w = [one[1], one[3], ...(one[2] ? [one[2]] : [])];
    for (let i = w.length - 1; i > 0; i--) if (w[i].length > 2) {
      const m = MON.find(x => x.startsWith(w[i])), y = w[i + 1];
      if (m && w.length <= i + 2 && (!y || /^(20)?\d\d?$/.test(y))) return { name: w.slice(0, i).join(' '), mon: m.slice(0, 3), year: y && /\d\d$/.test(y) ? y.slice(-2) : '' };
    }
    return null;
  }
  // best first: the symbol itself, a symbol that begins so, a name whose words begin so, then anywhere in it
  function score(q, sym, desc) {
    const s = sym.toUpperCase(), d = desc.toUpperCase();
    if (s === q) return 0;
    if (s.startsWith(q)) return 1 + s.length / 100;
    if (d.startsWith(q)) return 2 + d.length / 1000;
    if ((' ' + d).includes(' ' + q)) return 3 + d.length / 1000;
    // spacing and punctuation aside (NIFTY50, BAJAJ AUTO), then the same words in any order (BANK NIFTY)
    const z = sq(q);
    if (z.length > 2) {
      const zs = sq(s), zd = sq(d);
      if (zs === z) return 0;
      if (zs.startsWith(z)) return 1.5 + s.length / 100;
      if (zd.startsWith(z)) return 2.2 + d.length / 1000;
    }
    const w = q.split(/\s+/);
    if (w.length > 1 && w.every(x => (' ' + d + ' ' + s).includes(' ' + x))) return 3.1 + d.length / 1000;
    if (q.length > 2 && (s.includes(q) || d.includes(q))) return 4 + d.length / 1000;
    return 99;
  }
  // Arithmetic of symbols (engine/formula.py reads it): GOLDM + SILVERM - CRUDEOILM. What stands before the last symbol, and that symbol.
  // A hyphen or a slash is a sign beside a space; without one it can belong to the symbol (BAJAJ-AUTO), and the terminal decides.
  const SIGN = /[+*()\u00D7\u00F7]|[-\u2212\u2013/](?=\s|$)|(?:(?<=\s)|^)[-\u2212\u2013/]/g;
  // The formula in the box as terms and signs, and the term the caret is in: {ops, terms, s, e, head, tail, rest, done}.
  function sums(text, caret) {
    const ops = []; let m; SIGN.lastIndex = 0;
    while ((m = SIGN.exec(text))) if (/[^\s()]/.test(text.slice(0, m.index)) || m[0] === '(' || m[0] === ')') ops.push(m.index);
    if (!ops.length && !(placed && text.startsWith(placed + ' '))) return null;
    if (caret === undefined || caret === null) caret = text.length;
    const before = ops.filter(o => o < caret), s = before.length ? before[before.length - 1] + 1 : 0, next = ops.find(o => o >= caret), e = next === undefined ? text.length : next;
    const terms = [], cuts = [-1, ...ops, text.length];
    for (let k = 1; k < cuts.length; k++) {
      const a = cuts[k - 1] + 1, raw = text.slice(a, cuts[k]), t = raw.trim();
      if (t && t !== '=') terms.push({ t, s: a + raw.indexOf(t), e: a + raw.indexOf(t) + t.length });
      if (cuts[k] < text.length) terms.push({ op: text[cuts[k]] });
    }
    return { ops, terms, s, e, head: text.slice(0, s), tail: text.slice(s, e).trim(), rest: text.slice(e), done: s > 0 && text[s - 1] === ')' };
  }
  const isNum = (t) => /^[\d.]+$/.test(t);
  // a symbol put there from the list, with the caret after it: what comes now is a sign
  const waits = (f, text, caret) => !!f && (f.done && !f.tail || (f.tail === placed || isNum(f.tail)) && /\s$/.test(text.slice(f.s, caret)));
  function find(text, caret) {
    if (text && whole()) return [{ k: 'none', sym: 'This chart', desc: 'Click into it to change it', tag: 'Formula' }].concat(find('').filter(r => r.open !== nav.now));
    const f = sums(text, caret);
    if (f) {
      const out = [], n = new Set(f.terms.filter(t => t.t && !isNum(t.t)).map(t => t.t.toUpperCase())).size, most = nav.most || 30;
      const over = n > most;
      if (over) out.push({ k: 'none', sym: `${n} symbols`, desc: `${most} is the most`, tag: 'Formula' });
      else if (f.terms.length && !(f.terms[f.terms.length - 1].op && f.terms[f.terms.length - 1].op !== ')')) out.push({ k: 'find', sym: n > 4 ? 'This formula' : text.trim(), q: text.trim(), plain: 1, desc: f.ops.length ? `Open · ${n} symbol${n === 1 ? '' : 's'}` : `Open ${text.trim()}`, tag: P.matchMedia('(pointer: coarse)').matches ? 'Open' : 'Enter' });
      if (waits(f, text, caret === undefined ? text.length : caret)) { out.push({ k: 'none', sym: '+  \u2212  \u00D7  \u00F7', desc: 'Now a sign', tag: '' }); return out; }
      // typed on after a symbol, with no sign between: the next one is added to it
      const run = placed && f.tail.startsWith(placed + ' '), word = run ? f.tail.slice(placed.length + 1).trim() : f.tail;
      if (!isNum(word)) find(word).filter(r => r.k === 'sym').slice(0, 14).forEach(r => out.push(Object.assign({}, r, { k: 'part', after: run })));
      if (!out.length) out.push({ k: 'none', sym: text.trim(), desc: 'Add a symbol or a number', tag: 'Formula' });
      return out;
    }
    let q = text.trim().toUpperCase(); const onBse = /^BSE:|\.BO$/.test(q);
    q = q.replace(/^(NSE|BSE):\s*/, '').replace(/\.(NS|BO)$/, '');
    const said = ALIAS[q], out = [], seen = new Set();
    const add = (r) => { const k = r.k + (r.open || r.sym); if (!seen.has(k)) { seen.add(k); out.push(r); } };
    if (!q) {
      if (draft && !text && !input.value) add({ k: 'draft', sym: draft, desc: 'Go on with this formula', tag: 'Unfinished', plain: 1 });
      nav.watch.filter(w => w[3] === 'My list' || w[3] === 'Recent' || w[3] === 'India').slice(0, 14).forEach(w => add({ k: 'sym', sym: w[1], desc: w[2] === w[1] ? 'Formula' : w[2], tag: w[3], open: w[0] }));
      return out;
    }
    if (said) q = said;
    const listedB = (w) => /^BSE:|\.BO$/.test(w[0]) && (both.has(w[1]) || bse.some(n => n[0] === w[1]));       // BSE's own rows below have it: it does not stand for the share on NSE
    const known = new Set(nav.watch.filter(w => !listedB(w)).map(w => w[1])), rows = [];
    // India's futures, as Kite lists them: [symbol, short, description, exchange]; a share's own name comes before its future's
    const at_ = /^(MCX|NFO|BFO|CDS|BCD|NCO):\s*(.*)$/.exec(q), futs = window.AnumaanLive ? window.AnumaanLive.futures() : [];
    if (at_) q = at_[2];
    // A contract by its month: "crude oil mini feb", "goldm apr 27", CRUDEOILMFEB. Without a month, a future's own contracts follow it.
    const when = month(q, futs);
    futs.forEach(f => {
      const mine = at_ ? f[0].startsWith(at_[1]) : true; if (!mine) return;
      const base = when ? when.name : q, sc = base ? score(base, f[1].replace(/1!$/, ''), f[2].replace(/ \u00B7 [A-Z][a-z]{2} \d{4}$/, '')) : when ? 99 : 1, home_ = at_ ? -5 : f[3] === 'MCX' ? 0 : 1.7;
      if (sc >= 99) return;
      let each = (f[4] || []).filter(c => !when || c[1].slice(0, 3).toUpperCase() === when.mon && (!when.year || c[1].endsWith(when.year)));
      const none = when && !each.length; if (none) each = f[4] || [];          // no such month: the ones there are
      const exact = sc === 0 || f[2].toUpperCase().startsWith(base + ' FUTURES');
      each.slice(0, when ? 6 : sc < 2.2 ? 6 : 0).forEach((c, i) => rows.push([(when ? sc - (none ? 5 : 6) : sc === 0 ? 1.15 : sc + (exact ? 0.07 : 0.6)) + home_ + i / 1000,
        { k: 'sym', sym: f[1].replace(/1!$/, ' ') + c[1], desc: f[2].replace(/ \u00B7 .*$/, '') + ' \u00B7 this contract', tag: f[3], open: f[0].split(':')[0] + ':' + c[0], put: c[0], no: none }]));
      if (known.has(f[1])) return;
      const own = q ? score(q, f[1], f[2]) : 1;
      if (own < 99 && !when) rows.push([own + home_, { k: 'sym', sym: f[1], desc: f[2], tag: f[3], open: f[0], put: f[3] === 'MCX' ? f[1] : f[0] }]);
    });
    nav.watch.forEach(w => { if (listedB(w) || (at_ || when) && futs.some(f => f[1] === w[1])) return; const s = score(q, w[1], w[2]); if (s < 99) rows.push([s, { k: 'sym', sym: w[1], desc: w[2] === w[1] ? 'Formula' : w[2], tag: w[3], open: w[0] }]); });
    names.forEach(n => { if (known.has(n[0])) return; const s = score(q, n[0], n[1]); if (s < 99) rows.push([(s === 0 ? 0 : s < 3 ? 1 + n[3] * 0.6 + s / 100 : s + n[3] * 0.1), { k: 'sym', sym: n[0], desc: n[1], tag: n[2] === 'F' ? 'NSE · fund' : 'NSE', open: 'NSE:' + n[0] }]); });
    // BSE: what is listed there alone, after NSE's of the same fit. A share on both is NSE's row, and BSE's under it once its symbol is all typed, or its number
    const tagB = (n) => n[2] === 'F' ? 'BSE · fund' : n[2] === 'I' ? 'BSE · index' : 'BSE', rowB = (s, d, t) => ({ k: 'sym', sym: s, desc: d, tag: t, open: 'BSE:' + s });
    if (!at_ && !when) {
      const code = /^\d{6}$/.test(q) && nseOf.get(q), sym = code || (both.has(q) ? q : '');
      if (sym) { const n = names.find(x => x[0] === sym); if (n) { rows.push([code || onBse ? -2 : 0.01, rowB(sym, n[1], 'BSE')]); if (code) rows.push([-1.9, { k: 'sym', sym, desc: n[1], tag: 'NSE', open: 'NSE:' + sym }]); } }
      bse.forEach(n => { const s = q === n[3] ? 0 : score(q, n[0], n[1]); if (s < 99) rows.push([onBse ? s - 2 : s === 0 ? 0.02 : s < 3 ? 2.3 + s / 100 : s + 0.3, rowB(n[0], n[1], tagB(n))]); });
      if (us[q] && !onBse) rows.push([0.015, { k: 'sym', sym: q, desc: us[q], tag: 'US', open: q }]);      // META is another company there
    }
    if (!rows.length && q.length > 4) {                    // nothing by that spelling: the nearest one
      const near = (sym, desc) => oneOff(q, sym.toUpperCase()) || desc.toUpperCase().split(/[^A-Z0-9&]+/).some(x => x.length > 4 && oneOff(q, x));
      nav.watch.forEach(w => { if (near(w[1], w[2])) rows.push([5, { k: 'sym', sym: w[1], desc: w[2], tag: w[3], open: w[0] }]); });
      names.forEach(n => { if (!known.has(n[0]) && near(n[0], n[1])) rows.push([5 + n[3] * 0.1, { k: 'sym', sym: n[0], desc: n[1], tag: n[2] === 'F' ? 'NSE · fund' : 'NSE', open: 'NSE:' + n[0] }]); });
      bse.forEach(n => { if (near(n[0], n[1])) rows.push([5.3, rowB(n[0], n[1], tagB(n))]); });
    }
    if (said) q = text.trim().toUpperCase();
    const digit = /^\d/.test(q);
    COMMANDS.concat(q.length > 2 || q === 'MA' ? MORE : []).filter(c => c[0] !== 'Financials' || shown('Financials')).forEach(c => { const l = c[2].toUpperCase(), n = c[0].toUpperCase();
      const s = n === q ? (digit || q.length > 1 ? -1 : 0.5) : n.startsWith(q) ? (digit ? -0.5 : 1.02) : q.length > 2 && (' ' + l).includes(' ' + q) ? 2.5 : 99;
      if (s < 99) rows.push([s, cmdRow(c)]); });
    // a month that is not listed is said, and Enter opens nothing: never another month in its place
    if (rows.some(r => r[1].no) && !rows.some(r => r[1].k === 'sym' && !r[1].no)) add({ k: 'none', sym: `No ${when.mon[0] + when.mon.slice(1).toLowerCase()}${when.year ? ' 20' + when.year : ''} contract`, desc: 'These are listed', tag: '' });
    rows.sort((a, b) => a[0] - b[0]).slice(0, 30).forEach(r => add(r[1]));
    out.push({ k: 'find', sym: text.trim(), desc: (futs.length ? 'Find it: any' : 'Find it on Yahoo: any stock, fund, index, future, currency or coin'), tag: 'Search' });
    return out;
  }

  function build() {
    if (box && box.isConnected) return;
    D.querySelectorAll('.an-pal').forEach(x => x.remove());
    box = D.createElement('div');
    box.className = 'an-pal'; box.hidden = true;
    box.innerHTML = '<div class="an-pal-card" role="dialog" aria-modal="true" aria-label="Search and commands"><div class="an-pal-top">' +
      '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.5-4.5"/></svg>' +
      '<input type="text" role="combobox" aria-expanded="true" aria-controls="an-pal-list" aria-autocomplete="list" aria-label="Symbol, company or command" ' +
      'placeholder="Symbol, company, interval or command" autocomplete="off" autocapitalize="characters" autocorrect="off" spellcheck="false" enterkeyhint="go">' +
      '<button type="button" class="an-pal-x" aria-label="Close"></button></div>' +
      '<div class="an-pal-ops" role="group" aria-label="Make a formula">' + [['+', '+', 'Plus'], ['-', '\u2212', 'Minus'], ['*', '\u00D7', 'Times'], ['/', '\u00F7', 'Divided by'], ['()', '( )', 'Brackets around what is there']]
        .map(o => `<button type="button" tabindex="-1" data-op="${o[0]}" title="${o[2]}" aria-label="${o[2]}">${o[1]}</button>`).join('') + '<span class="h"></span></div>' +
      '<div class="an-pal-sum" hidden></div>' +
      '<div class="an-pal-list" id="an-pal-list" role="listbox"></div>' +
      '<div class="an-pal-foot"><span><kbd>↑</kbd><kbd>↓</kbd> choose</span><span><kbd>Enter</kbd> open</span><span><kbd>Tab</kbd> use in a formula</span><span><kbd>?</kbd> all keys</span></div></div>';
    D.body.appendChild(box);
    input = box.querySelector('input'); list = box.querySelector('.an-pal-list'); sumEl = box.querySelector('.an-pal-sum');
    input.addEventListener('input', () => { brought = false; at = 0; moved = false; draw(); });
    // a sign typed: it finishes the name before it, or takes the place of the sign before it. Inside a name (BAJAJ-AUTO) a hyphen is a letter.
    input.addEventListener('beforeinput', (ev) => {
      const c = ({ '\u2212': '-', '\u00D7': '*', '\u00F7': '/' })[ev.data] || ev.data;
      if (ev.data === ' ' && input.selectionStart === input.selectionEnd && /[-+*/(] $/.test(input.value.slice(0, input.selectionStart))) { ev.preventDefault(); return; }      // the sign brought its space
      if (ev.isComposing || !c || c.length !== 1 || !'+-*/'.includes(c)) return;
      const v = input.value, k = input.selectionStart, f = sums(v, k), loose = !v || whole() || /(\s|!|\dFUT|\d[A-Z]{3}FUT|\))$/i.test(v.slice(0, k)) || (f && !f.tail);
      if ((c === '-' || c === '/') && !loose) return;
      ev.preventDefault(); sign(c);
    });
    const caretMoved = () => { if (brought && !whole()) brought = false; at = 0; moved = false; draw(); };
    input.addEventListener('click', caretMoved);
    input.addEventListener('keyup', (ev) => { if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(ev.key)) caretMoved(); });
    box.addEventListener('mousedown', (ev) => { if (ev.target.closest('.an-pal-ops, .an-pal-sum, .an-pal-list button')) ev.preventDefault(); });      // the box keeps the caret
    box.querySelector('.an-pal-ops').addEventListener('click', (ev) => { const b = ev.target.closest('[data-op]'); if (b) sign(b.dataset.op); });
    sumEl.addEventListener('click', (ev) => { const b = ev.target.closest('[data-s]'); if (!b) return;
      if (ev.target.closest('.x')) { drop(+b.dataset.s, +b.dataset.e); return; }
      input.focus(); input.setSelectionRange(+b.dataset.s, +b.dataset.e); brought = false; placed = ''; at = 0; draw(); });
    box.addEventListener('mousedown', (ev) => { if (ev.target === box) { ev.preventDefault(); close(); } });
    box.querySelector('.an-pal-x').addEventListener('click', close);
    list.addEventListener('mousemove', (ev) => { const r = ev.target.closest('[data-i]'); if (r && +r.dataset.i !== at) { at = +r.dataset.i; moved = true; mark(); } });
    list.addEventListener('click', (ev) => { const r = ev.target.closest('[data-i]'); if (!r) return; if (ev.target.closest('.a')) use(items[+r.dataset.i]); else go(+r.dataset.i); });
    box.addEventListener('keydown', (ev) => {
      ev.stopPropagation();
      if (ev.isComposing) return;
      if (ev.key === 'Escape') { ev.preventDefault(); close(); }
      else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); const n = items.length; if (n) { at = (at + (ev.key === 'ArrowDown' ? 1 : n - 1)) % n; moved = true; mark(true); } }
      else if (ev.key === 'Enter') { ev.preventDefault(); go(at); }
      else if (ev.key === 'Tab') { ev.preventDefault(); input.focus(); const r = pick(); if (r && (moved || !r.no)) use(r); }
      else if (ev.key === '?' && !input.value) { ev.preventDefault(); help(); }
    });
  }
  function draw() {
    items = find(input.value, input.selectionEnd);
    terms();
    list.innerHTML = items.map((r, i) => `<div class="an-pal-row${r.plain ? ' f' : ''}" role="option" id="an-pal-${i}" data-i="${i}"><span class="s">${r.k === 'find' && !r.plain ? '“' + esc(r.sym) + '”' : esc(r.sym)}</span><span class="d">${esc(r.desc)}</span><span class="t">${esc(r.tag)}</span>${r.k === 'sym' || r.k === 'part' ? '<button type="button" class="a" tabindex="-1" title="Use it in a formula (Tab)" aria-label="Use ' + esc(r.sym) + ' in a formula">+</button>' : ''}</div>`).join('');
    list.scrollTop = 0;
    mark();
  }
  function mark(scroll) {
    [...list.children].forEach((x, i) => { x.classList.toggle('on', i === at); x.setAttribute('aria-selected', i === at); });
    const on = list.children[at];
    if (on) { input.setAttribute('aria-activedescendant', on.id); if (scroll) on.scrollIntoView({ block: 'nearest' }); }
  }
  // ── a formula, made from the list and the signs ──
  const whole = () => brought && !!input && input.value === nav.now && input.selectionStart === 0 && input.selectionEnd === input.value.length;
  const set = (v, caret) => { input.value = v; brought = false; at = 0; moved = false; input.focus(); input.setSelectionRange(caret, caret); draw(); input.scrollLeft = caret >= v.length ? 1e6 : input.scrollLeft; };
  const pick = () => { const r = items[at]; return r && (r.k === 'sym' || r.k === 'part') ? r : first(); };
  const first = () => items.find(x => (x.k === 'sym' || x.k === 'part') && !x.no);
  // a formula used in another one stands in brackets
  const inside = (t) => t.startsWith('=(') ? t.slice(1) : /\s[-+*/]\s/.test(t) ? '(' + t + ')' : t;
  function use(r) {                                  // this symbol, where the caret is
    if (!r) return;
    const v = whole() ? '' : input.value, k = input.selectionEnd, f = v ? sums(v, k) : null, name = inside(r.put || r.open);
    let head = '', rest = '';
    if (f) { const add = r.after || waits(f, v, k); head = add ? v.slice(0, f.e).trimEnd() + ' + ' : f.head.trimEnd() + (!f.head || /\($/.test(f.head.trimEnd()) ? '' : ' '); rest = f.rest.trimStart(); }
    placed = name;
    set(head + name + ' ' + rest, (head + name + ' ').length);
  }
  function sign(c) {
    if (whole()) { placed = ''; input.setSelectionRange(input.value.length, input.value.length); brought = false; }
    if (!input.value.trim()) { if (c === '()') { set('(', 1); return; } if (!nav.now) return; placed = nav.now; set(nav.now + ' ', nav.now.length + 1); }      // from the chart that is open
    let v = input.value, k = input.selectionEnd, f = sums(v, k);
    // a name begun, or said in words: the symbol it stands for takes its place
    const word = f ? f.tail : v.trim();
    if (word && !isNum(word) && word !== placed && !waits(f, v, k)) {
      const r = moved ? pick() : first(), q = word.toUpperCase();
      if (r && (moved || /\s/.test(word) || r.sym.toUpperCase() === q || (q.length > 3 && score(q, r.sym, r.desc) < 3))) { use(r); v = input.value; k = input.selectionEnd; }
    }
    if (c === '()') { const t = v.trim(); if (/[-+*/(]$/.test(t)) set(v.trimEnd() + ' (', v.trimEnd().length + 2); else set('(' + t + ') ', t.length + 3); return; }
    let left = v.slice(0, k).trimEnd(); const right = v.slice(k).trimStart();
    if (/(^|[\s)])[-+*/]$/.test(left)) left = left.slice(0, -1).trimEnd();
    set(left + ' ' + c + ' ' + (/^[-+*/)]/.test(right) && !/^\)/.test(right) ? right.replace(/^[-+*/]\s*/, '') : right), left.length + 3);
  }
  function drop(s, e) {                              // a term, and the sign before it (the first one: the sign after it)
    const v = input.value, a = v.slice(0, s).replace(/[-+*/\u2212\u00D7\u00F7]\s*$/, ''), first = a === v.slice(0, s);
    const n = (a.trimEnd() + ' ' + (first ? v.slice(e).replace(/^\s*[-+*/\u2212\u00D7\u00F7]\s*/, '') : v.slice(e).trimStart())).trim().replace(/^\( /, '(');
    placed = ''; set(n + (n ? ' ' : ''), n ? n.length + 1 : 0);
  }
  function terms() {
    const f = whole() ? null : sums(input.value, input.selectionEnd), show = !!f && f.ops.length > 0;
    sumEl.hidden = !show;
    box.querySelector('.an-pal-ops .h').textContent = show || (f && placed) ? '' : 'Make a formula: a symbol, a sign, a symbol';
    if (!show) return;
    sumEl.innerHTML = f.terms.map(t => t.op ? `<i>${({ '-': '\u2212', '*': '\u00D7', '/': '\u00F7' })[t.op] || esc(t.op)}</i>` : `<span class="c${t.s >= f.s && t.e <= f.e ? ' on' : ''}" data-s="${t.s}" data-e="${t.e}" title="${esc(t.t)}: change it">${esc(t.t.replace(/^(MCX|NSE|BSE|NFO):/i, ''))}<button type="button" class="x" tabindex="-1" aria-label="Remove ${esc(t.t)}">\u00D7</button></span>`).join('');
    const on = sumEl.querySelector('.on') || sumEl.lastElementChild; if (on) sumEl.scrollTop = on.offsetTop - sumEl.offsetTop - 40;
  }
  function go(i) {
    const r = items[i];
    if (!r || r.k === 'none') return;
    if (r.k === 'draft') { set(r.sym + ' ', r.sym.length + 1); return; }
    if (r.k === 'part') { use(r); return; }          // the symbol goes into the formula, which waits for its next sign
    opened = r.k !== 'cmd';
    const again = r.run && r.sym === 'Keyboard shortcuts';
    close();
    if (r.k === 'cmd') r.run();
    else { busy(); window.AnumaanBridge.ask(r.k === 'find' ? { cmd: 'find', q: r.q || r.sym } : { cmd: 'open', symbol: r.open }); }
    if (again) return;
  }
  // "+" in the Symbol search window: its symbol goes on in here, after a formula left unfinished
  function seeded([id, sym]) {
    if (P.__anumaanSeed === id) return;
    P.__anumaanSeed = id;
    const kept = draft, t0 = Date.now(), t = setInterval(() => {
      if (D.querySelector(WINDOW) && Date.now() - t0 < 5000) return;
      clearInterval(t); open(kept || ' '); if (kept && !/[-+*/(]$/.test(kept)) sign('+'); else set(kept ? kept + ' ' : '', kept ? kept.length + 1 : 0);
      use({ open: sym });
    }, 80);
  }
  function open(seed) {
    if (D.querySelector(WINDOW)) return;
    build(); closeHelp();
    if (box.hidden) back = D.activeElement;
    box.hidden = false;
    // on a formula's chart the search holds that formula, selected: a letter starts a new search, a click changes a part of it
    placed = ''; moved = false; brought = !seed && !!nav.sum;
    input.value = seed || (brought ? nav.now : ''); at = 0;
    input.focus();
    input.setSelectionRange(brought ? 0 : input.value.length, input.value.length);
    draw();
  }
  function close() { if (!box || box.hidden) return; box.hidden = true; if (!opened && input.value.trim()) draft = !whole() && (sums(input.value) || {}).ops ? input.value.trim() : ''; if (opened) draft = ''; opened = false; input.blur(); try { if (back && back.focus) back.focus({ preventScroll: true }); } catch (e) {} }

  // the page answers a click at once; the bar goes when the new page has been drawn
  function busy(quiet) {          // quiet: only the bar, the chart is not about to change
    let b = $('.an-busy');
    if (!b) { b = D.createElement('div'); b.className = 'an-busy'; b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', 'Loading'); D.body.appendChild(b); }
    b.hidden = false; if (quiet !== true) { dim(); noteOff(); }      // the next chart has its own notes
    const t0 = Date.now(); let seen = false, rest = 0;
    const desk = () => $('.st-key-desk');
    clearInterval(busy.t); busy.drawn = false; if (desk()) desk().classList.remove('an-late');
    busy.t = setInterval(() => {
      const run = !!$('[data-testid="stApp"][data-test-script-state="running"]');
      seen = seen || run;
      // the chart is there: the bar has done its work. The tabs under it can take seconds more, and pale meanwhile: they are still the last chart's
      if (busy.drawn && run) { b.hidden = true; rest = rest || Date.now(); if (Date.now() - rest > 900 && desk()) desk().classList.add('an-late'); if (Date.now() - t0 < 60000) return; }
      if ((!run && (seen || Date.now() - t0 > 2500) && Date.now() - t0 > 400) || Date.now() - t0 > 30000) { b.hidden = true; clearInterval(busy.t); if (desk()) desk().classList.remove('an-late'); setTimeout(undim, 400); }
    }, 120);
  }

  // ── from one chart to the next ──
  // The chart you leave goes quiet at the click and stays until the next one has painted: its frame is emptied as soon as the next
  // one's prices arrive, and for most of a second the page had a blank hole there. A picture of it (its canvases copied, its strip
  // and legends cloned under its own styles) is laid over the frame when it empties, and lifted off by the new chart (painted).
  const HOME = '[class*="st-key-pane"], .st-key-chartframe', home = (f) => f.closest(HOME);
  // The pointer rests on a symbol or an interval: the terminal asks Kite for its bars now, and a click finds them there (live.js, warm).
  let warmT = null, warmed = '';
  function warm(s, tf, now) {
    clearTimeout(warmT);
    if (!s || !window.AnumaanLive) return;
    const go = () => { const k = s + ' ' + (tf || nav.tf); if (k === warmed) return; warmed = k; setTimeout(() => { if (warmed === k) warmed = ''; }, 20000); window.AnumaanLive.warm(s, tf || nav.tf); };
    if (now) go(); else warmT = setTimeout(go, 90);
  }
  const onRest = (ev) => { const b = ev.target.closest && ev.target.closest('.st-key-tf_seg button'), q = $('.command-bar .cb-quote[data-t]');
    if (b && q && TFS.includes(b.textContent.trim())) warm(q.dataset.t, b.textContent.trim());
    const t = ev.target.closest && ev.target.closest('.st-key-desk [role="tab"]'), panel = t && D.getElementById(t.getAttribute('aria-controls'));
    clearTimeout(onRest.t); if (panel && ev.pointerType === 'mouse') onRest.t = setTimeout(() => openTab(panel), 70); };
  if (P.__anumaanDeskRest) D.removeEventListener('pointerover', P.__anumaanDeskRest, true);
  P.__anumaanDeskRest = onRest;
  D.addEventListener('pointerover', onRest, true);
  // The look changes in the browser at the click, all of it in one frame: Paper's colours are on the page already, switched on or off. A chart or a
  // list still drawn in the other look is turned over by a filter until the server's own arrives in the right colours (tone).
  const paper = () => D.querySelector('style.an-paper'), isPaper = () => { const s = paper(); return !!s && s.media === 'all'; };
  const drawn = (w) => { try { return w.__anumaanLook || (w.ANUMAAN && w.ANUMAAN.tokens ? (w.ANUMAAN.tokens.bg === '#FFFFFF' ? 'Paper' : 'Slate') : ''); } catch (e) { return ''; } };
  function tone(f) { const is = drawn(f.contentWindow), want = isPaper() ? 'Paper' : 'Slate';
    f.classList.toggle('an-to-slate', is === 'Paper' && want === 'Slate'); f.classList.toggle('an-to-paper', is === 'Slate' && want === 'Paper'); }
  const toneAll = () => D.querySelectorAll('iframe').forEach(tone);
  function look(to) { const s = paper(); if (!s || !to || (to === 'Paper') === isPaper()) return;
    s.media = to === 'Paper' ? 'all' : 'not all'; toneAll();
    try { D.cookie = `anumaan_appearance=${to}; path=/; max-age=31536000; SameSite=Lax` + (P.location.protocol === 'https:' ? '; Secure' : ''); } catch (e) { /* the next visit opens on Slate, and turns when the workspace is read */ } }
  // At rest the page wears what its button says. A press that came while the buttons were being drawn anew is lost on the way: it is made once more.
  let wish = null;
  function agree() {
    const all = [...D.querySelectorAll('.st-key-ap_seg button')], on = all.find(b => b.getAttribute('aria-checked') === 'true' || /Active$/.test(b.dataset.testid || ''));
    if (!on) return;
    const is = on.textContent.trim(), w = wish; wish = null;
    if (w && w.to !== is && !w.again) { const b = all.find(x => x.textContent.trim() === w.to); if (b) { agree.again = true; b.click(); agree.again = false; return; } }
    look(is);
  }
  function dim() { const w = chartWin(), f = w && w.frameElement; if (f) f.classList.add('an-dim'); }
  const undim = () => { if (!$('.an-hold')) { D.querySelectorAll('.an-dim').forEach(f => f.classList.remove('an-dim')); agree(); toneAll(); } };
  function rules(w) {
    const out = [], name = (s) => s.replace(/:root|\bhtml\b/g, '.an-h').replace(/(^|[\s,>])body\b/g, '$1.an-b');
    const walk = (list) => { for (const r of list) {
      if (r.media && r.cssRules) { if (w.matchMedia(r.media.mediaText).matches) walk(r.cssRules); }      // the frame's width, not the page's
      else if (r.selectorText) out.push(name(r.selectorText) + '{' + r.style.cssText + '}');
    } };
    for (const s of w.document.styleSheets) { try { walk(s.cssRules); } catch (e) { /* the fonts' own sheet: the page has those fonts */ } }
    return out.join('');
  }
  function hold(w) {
    const f = w.frameElement, at = f && home(f);
    if (!at || D.hidden) return;
    at.querySelectorAll('.an-hold').forEach(x => x.remove());
    const a = at.getBoundingClientRect(), r = f.getBoundingClientRect(), o = D.createElement('div'), css = D.createElement('style'), h = D.createElement('div');
    if (r.width < 40 || r.height < 40) return;
    o.className = 'an-hold'; o.setAttribute('aria-hidden', 'true'); o.inert = true;
    o.style.cssText = `left:${r.left - a.left}px;top:${r.top - a.top}px;width:${r.width}px;height:${r.height}px`;
    css.textContent = rules(w);
    h.className = 'an-h ' + w.document.documentElement.className;
    const b = D.createElement('div'); b.className = 'an-b ' + w.document.body.className; b.style.cssText = 'width:100%;height:100%;' + w.document.body.style.cssText;
    w.document.body.childNodes.forEach(n => { if (n.nodeName !== 'SCRIPT') b.appendChild(D.importNode(n, true)); });
    const from = w.document.body.querySelectorAll('canvas'), to = b.querySelectorAll('canvas');
    from.forEach((c, i) => { if (c.width && c.height && to[i]) to[i].getContext('2d').drawImage(c, 0, 0); });
    h.style.cssText = 'width:100%;height:100%;opacity:' + D.defaultView.getComputedStyle(f).opacity; h.appendChild(b);
    o.attachShadow({ mode: 'open' }).append(css, h);
    at.appendChild(o);
    o.style.filter = D.defaultView.getComputedStyle(f).filter;
    try { o.style.background = w.ANUMAAN.tokens.bg; } catch (e) { /* the page's */ }      // its own ground: the page's new one came out white under the filter
    const t0 = Date.now(); let gone = 0;
    const t = setInterval(() => {                    // a chart that never says it has painted, or a place with no chart any more
      gone = !at.matches(HOME) ? 9 : at.querySelector('iframe') ? 0 : gone + 1;      // another layout: the page turns one chart's box into the grid's
      if (!o.isConnected || gone > 3 || Date.now() - t0 > 12000) { o.remove(); clearInterval(t); undim(); }
    }, 100);
  }
  function painted(w) {
    const f = w.frameElement;
    if (!f) return;
    busy.drawn = true; f.classList.remove('an-dim'); tone(f);
    D.querySelectorAll('.an-hold').forEach(x => { if (x.parentNode.contains(f)) { x.classList.add('an-off'); setTimeout(() => x.remove(), 170); } });
  }

  // ── every key, on one card ──
  const KEYS = [['Find and go', [['A letter or a digit', 'Search symbols, intervals and commands'], ['/', 'Search'], ['Alt ↓ · Alt ↑', 'Next, previous in the watchlist'], ['Tab', 'In the search: use the symbol in a formula'], ['+ − * /', 'In the search: the next sign. First, from this chart'], ['?', 'This card']]],
    ['Chart', [['Alt L', 'Logarithmic scale'], ['Alt R', 'Reset the view'], ['Alt G', 'Go to a date'], ['Shift F', 'Full screen'], ['Shift → · ← · ↓', 'In a replay: forward, back, play']]],
    ['Draw', [['Alt T', 'Trend line'], ['Alt H · Alt J', 'Horizontal line, ray'], ['Alt V', 'Vertical line'], ['Alt F', 'Fibonacci'], ['Alt Shift R', 'Rectangle'], ['Shift drag', 'Measure'], ['Delete', 'Remove the selected drawing'], ['Ctrl Z · Ctrl Y', 'Undo, redo'], ['Esc', 'Back to the cursor']]]];
  let card = null;
  function help() {
    close(); closeHelp();
    card = D.createElement('div'); card.className = 'an-pal an-keys';
    card.innerHTML = '<div class="an-pal-card" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts" tabindex="-1"><div class="an-keys-hdr"><b>Keyboard shortcuts</b><button type="button" class="an-pal-x" aria-label="Close"></button></div><div class="an-keys-body">' +
      KEYS.map(g => `<section><h4>${g[0]}</h4>${g[1].map(k => `<div><span>${esc(k[1])}</span><kbd>${esc(k[0])}</kbd></div>`).join('')}</section>`).join('') + '</div></div>';
    D.body.appendChild(card);
    card.addEventListener('mousedown', (ev) => { if (ev.target === card) closeHelp(); });
    card.querySelector('button').addEventListener('click', closeHelp);
    card.firstChild.focus();
  }
  function closeHelp() { if (card) { card.remove(); card = null; return true; } return false; }

  // ── keys: from the page, the chart and the watchlist alike (their frames hand theirs on) ──
  function key(ev) {
    const t = ev.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);
    if ($('.st-key-gate')) return;                     // signed out: there is nothing to search or to open yet
    if (noteAt && ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); noteOff(); return; }
    if (card && ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); closeHelp(); return; }
    if (typing || ev.isComposing || ev.defaultPrevented || D.querySelector(WINDOW)) return;
    if (ev.altKey && !ev.ctrlKey && !ev.metaKey && (ev.key === 'ArrowDown' || ev.key === 'ArrowUp')) {
      if (P.__anumaanWatch) { ev.preventDefault(); P.__anumaanWatch(ev.key === 'ArrowDown' ? 1 : -1); }
      return;
    }
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.key === '?') { ev.preventDefault(); ev.stopImmediatePropagation(); help(); return; }
    // a letter or a digit starts a search; caught before Streamlit's own one-letter keys (r reruns, c clears its cache)
    if (ev.key === '/' || (/^[a-z0-9]$/i.test(ev.key) && !ev.shiftKey)) { ev.preventDefault(); ev.stopImmediatePropagation(); open(ev.key === '/' ? '' : ev.key.toUpperCase()); }
  }
  if (P.__anumaanDeskKeys) D.removeEventListener('keydown', P.__anumaanDeskKeys, true);
  P.__anumaanDeskKeys = key;
  D.addEventListener('keydown', key, true);
  // The toolbar's symbol box opens the search: at a press, or at a key once it is focused. Tab only passes over it: opening at
  // focus kept a keyboard from ever reaching the rest of the page (WCAG 2.1.2, no keyboard trap).
  const inBox = (t) => t && t.closest && t.tagName === 'INPUT' && t.closest('.st-key-tb_symbol');
  const onBox = (ev) => { if (!inBox(ev.target)) return;
    if (ev.type === 'keydown') {
      const one = ev.key.length === 1 && !ev.ctrlKey && !ev.metaKey && !ev.altKey;
      if (!one && ev.key !== 'Enter' && ev.key !== 'ArrowDown') return;
      ev.preventDefault(); ev.stopImmediatePropagation(); open(one && ev.key !== ' ' && ev.key !== '/' ? ev.key.toUpperCase() : '');
    } else { ev.preventDefault(); ev.stopPropagation(); open(''); } };
  if (P.__anumaanDeskBox) ['mousedown', 'focusin', 'keydown'].forEach(e => D.removeEventListener(e, P.__anumaanDeskBox, true));
  P.__anumaanDeskBox = onBox;
  ['mousedown', 'keydown'].forEach(e => D.addEventListener(e, onBox, true));
  // The word in the header for what there is to know of this chart's data (components.py, note_chip): its text, over the page
  let noteAt = null;
  const noteOff = () => { D.querySelectorAll('.an-note').forEach(x => x.remove()); if (noteAt) noteAt.setAttribute('aria-expanded', 'false'); noteAt = null; };
  const onNote = (ev) => { const t = ev.target, c = t && t.closest && t.closest('.cb-note'), go_ = t && t.closest && t.closest('.an-note [data-open]');
    if (go_ && (ev.type === 'click' || ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); ev.stopImmediatePropagation(); noteOff(); busy(); window.AnumaanBridge.ask({ cmd: 'open', symbol: go_.dataset.open }); return; }
    if (ev.type === 'keydown') { if (ev.key === 'Escape' && noteAt) { noteOff(); return; } if (!c || (ev.key !== 'Enter' && ev.key !== ' ')) return; ev.preventDefault(); ev.stopImmediatePropagation(); }
    else if (t && t.closest && t.closest('.an-note')) return;
    const was = noteAt; noteOff();
    if (!c || was === c) return;
    const o = D.createElement('div'), r = c.getBoundingClientRect(); o.className = 'an-note'; o.innerHTML = c.nextElementSibling.innerHTML;
    D.body.appendChild(o); o.style.top = r.bottom + 6 + 'px'; o.style.left = Math.max(16, Math.min(r.left, P.innerWidth - o.offsetWidth - 16)) + 'px';
    noteAt = c; c.setAttribute('aria-expanded', 'true'); };
  if (P.__anumaanNote) ['click', 'keydown'].forEach(e => D.removeEventListener(e, P.__anumaanNote, true));
  // a click in the chart or the list is not the page's: the page only loses the focus to it
  if (P.__anumaanNoteOff) P.removeEventListener('blur', P.__anumaanNoteOff);
  P.__anumaanNoteOff = noteOff; P.addEventListener('blur', noteOff); noteOff();
  P.__anumaanNote = onNote;
  ['click', 'keydown'].forEach(e => D.addEventListener(e, onNote, true));
  // the toolbar's own changes answer at once too, pressed by hand or from the search
  const onPress = (ev) => { const t = ev.target;
    const stop = t && t.closest && t.closest('.an-stop');        // a long formula, given up: back to the chart that is still there
    if (stop) { stop.disabled = true; stop.textContent = 'Going back\u2026'; window.AnumaanBridge.ask({ cmd: 'open', symbol: stop.dataset.back }); return; }
    const ap = t && t.closest && t.closest('.st-key-ap_seg button');
    if (ap) { D.documentElement.classList.add('an-cut'); clearTimeout(onPress.t); onPress.t = setTimeout(() => D.documentElement.classList.remove('an-cut'), 2500); const to = ap.textContent.trim(); wish = { to, again: !!agree.again }; look(to); busy(true); }      // one cut, no fades
    if (t && t.closest && t.closest('.st-key-desk [role="tab"]')) setTimeout(() => openTab(), 0);
    if (t && t.closest && t.closest('.st-key-tf_seg button, .st-key-pane_seg button, .st-key-vol_seg button, .st-key-tb_refresh button, .st-key-tb_board button')) busy();
    if (t && t.closest && t.closest('.st-key-al_notify button')) { try { const r = P.Notification.requestPermission(); if (r && r.then) r.then(label); } catch (e) {} } };
  // A tab of the Desk is drawn when it is opened: until then it holds one button, pressed here as soon as the tab is on show,
  // or already when the pointer rests on its name.
  const openTab = (at) => (at || D).querySelectorAll('[class*="st-key-opentab_"] button').forEach(b => {
    if ((!at && !b.offsetParent) || Date.now() - (b.asked || 0) < 4000) return;
    b.asked = Date.now(); b.click(); if (!at) busy(true);
  });
  setInterval(() => openTab(), 200);             // opened with the keyboard, or drawn anew under the open tab
  if (P.__anumaanDeskPress) D.removeEventListener('click', P.__anumaanDeskPress, true);
  P.__anumaanDeskPress = onPress;
  D.addEventListener('click', onPress, true);
  // on a phone the chart is a screen above the list: a share tapped there is shown, not changed out of sight
  const scrollTo_ = (y) => { const m = $('.stMain'); if (m) m.scrollTo({ top: y, behavior: P.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
  const toChart = () => { if (P.innerWidth <= 640) scrollTo_(0); };
  P.__anumaanDesk = { used: () => { const d = $(WINDOW); if (d) used = { d, t: Date.now() }; }, key, open, busy, toChart, hold, painted, warm, tone };

  // names for the icon buttons, which Streamlit leaves nameless to a screen reader
  const LABELS = { tb_search: 'Search Yahoo', tb_board: 'Board', tb_compare: 'Compare symbols', tb_layout: 'Chart layout', tb_alerts: 'Alerts', tb_ws: 'Workspace', tb_star: 'My list', tb_refresh: 'Refresh data', tb_settings: 'Settings' };
  // an alert that fired, as the browser's own notification when this tab is not the one in front
  const told = new Set();
  const notes = (l) => (l || []).forEach(n => {
    if (told.has(n.id + n.ms)) return;
    told.add(n.id + n.ms);
    if (Date.now() - n.ms > 120000 || (!D.hidden && D.hasFocus())) return;
    try { if (P.Notification.permission === 'granted') { const x = new P.Notification('Anumaan alert', { body: n.text, tag: n.id }); x.onclick = () => { P.focus(); x.close(); }; } } catch (e) {}
  });
  const allowed = () => { try { return { granted: 'On in this browser.', denied: 'Blocked in this browser: allow notifications for this site in its settings.', default: '' }[P.Notification.permission]; } catch (e) { return 'This browser has no notifications here.'; } };
  const label = () => { const s = $('.an-notify-state'); if (s && s.textContent !== allowed()) { s.textContent = allowed(); s.classList.toggle('has-word', !!allowed()); } names_(); };
  const names_ = () => Object.entries(LABELS).forEach(([k, v]) => D.querySelectorAll(`.st-key-${k} button`).forEach(b => { if (b.getAttribute('aria-label') !== v) b.setAttribute('aria-label', v); }));
  setInterval(label, 1500);

  // ── the line to the server: said when it is down, because a click then marks a share in the list and no chart comes ──
  const LINE = { off: ['You are offline.', 'The page stays as it was. A click is kept and done when the line is back.'],
    lost: ['The server is not answering.', 'Trying again by itself. The page stays as it was.'], back: ['Connected again.', ''] };
  let downAt = 0, said = '';
  function line() {
    const app = $('[data-testid="stApp"]'), st = app && app.getAttribute('data-test-connection-state');
    // Streamlit covers the page with a message for whoever runs the server ("Is Streamlit still running?"): this line says it instead
    D.querySelectorAll('[role="dialog"]').forEach(d => { if (/^\s*Connection error/.test(d.textContent)) { const o = d.closest('[data-baseweb="modal"]') || d; o.style.display = 'none'; } });
    const off = P.navigator.onLine === false, down = off || (st && st !== 'CONNECTED' && st !== 'INITIAL');
    if (!down) { downAt = 0; if (said && said !== 'back') say('back'); return; }
    downAt = downAt || Date.now();
    if (Date.now() - downAt > (off ? 0 : 2000)) say(off ? 'off' : 'lost');
  }
  function say(k) {
    if (k === said) return;
    said = k;
    let b = $('.an-line');
    if (!b) { b = D.createElement('div'); b.className = 'an-line'; b.setAttribute('role', 'status'); D.body.appendChild(b); }
    b.dataset.k = k; b.hidden = false; b.innerHTML = `<b>${LINE[k][0]}</b><span>${LINE[k][1]}</span>`;
    if (k === 'lost') { const r = D.createElement('button'); r.type = 'button'; r.textContent = 'Reload'; r.onclick = () => P.location.reload(); b.appendChild(r); }
    if (k === 'back') setTimeout(() => { if (said === 'back') { b.hidden = true; said = ''; } }, 2500);
  }
  setInterval(line, 300);

  // ── a phone's bar: the page is one long column there, and these are its parts (terminal.css shows it under 640 px) ──
  const DOCK = [['Search', 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-5-5', null], ['Chart', 'M7 4v3M7 15v5M5 7h4v8H5zM17 3v4M17 13v6M15 7h4v6h-4z', '.st-key-chartframe, .st-key-chartgrid'],
    ['Watchlist', 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01', '.st-key-panel-watch'], ['Analysis', 'M4 20V10M10 20V4M16 20v-7M22 20H2', '.st-key-desk']];
  function dock() {
    D.querySelectorAll('.an-dock').forEach(x => x.remove());
    const n = D.createElement('nav'); n.className = 'an-dock'; n.setAttribute('aria-label', 'Parts of the page');
    DOCK.forEach(([t, d, q]) => {
      const b = D.createElement('button'); b.type = 'button';
      b.innerHTML = `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg><span>${t}</span>`;
      b.onclick = () => { if (!q) { open(''); return; }
        const m = $('.stMain'), e = $(q); if (!m || !e) return;
        scrollTo_(t === 'Chart' ? 0 : e.getBoundingClientRect().top + m.scrollTop - 8); };
      n.appendChild(b);
    });
    D.body.appendChild(n);
    // the part that fills the upper half of the screen is the one you are in
    const here = () => { let on = 1; DOCK.forEach(([, , q], i) => { const e = q && $(q); if (e && e.getBoundingClientRect().top < P.innerHeight * 0.45) on = i; });
      [...n.children].forEach((b, i) => { if (i === on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); }); };
    if (P.__anumaanDock) D.removeEventListener('scroll', P.__anumaanDock, true);
    let due = 0; P.__anumaanDock = () => { if (!due) due = setTimeout(() => { due = 0; here(); }, 120); };
    D.addEventListener('scroll', P.__anumaanDock, true); here(); setTimeout(here, 3000);
  }
  dock();
  // A button in a window that starts the whole page again has closed it: Apply, a pick on the Board. Streamlit takes the window away only when
  // that run ends, seconds later with four charts to load, and it stood over them until then. The server says when such a run starts.
  let used = null;
  const pressed = (ev) => { const d = ev.target && ev.target.closest && ev.target.closest(WINDOW); if (d) used = { d, t: Date.now() }; };
  if (P.__anumaanInside) D.removeEventListener('click', P.__anumaanInside, true);
  P.__anumaanInside = pressed; D.addEventListener('click', pressed, true);
  function leave() {
    const u = used; used = null;
    if (!u || !u.d.isConnected || Date.now() - u.t > 5000) return;
    u.d.classList.add('an-gone');
    const t0 = Date.now(), t = setInterval(() => {         // back in sight if it is still there after the run: then it was not closed
      if (u.d.isConnected && ($('[data-testid="stApp"][data-test-script-state="running"]') || Date.now() - t0 < 300) && Date.now() - t0 < 60000) return;
      clearInterval(t); u.d.classList.remove('an-gone');
    }, 100);
  }
  window.AnumaanPalette = { notes, nav: (n) => { if (n && nav.run && n.run !== nav.run) leave(); if (n) nav = n; if (n) renew(n.lists); build(); label(); if (nav.seed) seeded(nav.seed); } };
})();
