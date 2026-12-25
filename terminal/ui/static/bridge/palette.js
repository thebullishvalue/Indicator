/* Search and commands from the keyboard: start typing anywhere, or press "/", and this opens over the page. It lives in
   the page's own document (this frame has no face) and stays through every rerun. NSE's symbols (symbols.json) are here
   in the browser, so suggestions come as you type; what they do not hold goes to Yahoo's search on the server. Commands
   press the page's own buttons, so there is one way each thing is done. */
(function () {
  let P, D;
  try { P = window.parent; D = P.document; } catch (e) { return; }        // a page that is not ours
  let names = [], nav = { watch: [], tf: 'D' }, box = null, input, list, items = [], at = 0, back = null;
  fetch('symbols.json').then(r => r.json()).then(j => { names = j; }).catch(() => {});
  const esc = (s) => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (q) => D.querySelector(q);
  const press = (q, text) => { const b = [...D.querySelectorAll(q)].find(x => !text || x.textContent.trim().toLowerCase() === text.toLowerCase()); if (b) { b.click(); return true; } return false; };
  const frames = () => [...D.querySelectorAll('.st-key-chartframe iframe, .st-key-chartgrid iframe')];
  const inChart = (q) => { for (const f of frames()) { try { const b = f.contentDocument.querySelector(q); if (b) { b.click(); f.contentWindow.focus(); return; } } catch (e) {} } };
  const tab = (t) => { if (press('.st-key-desk button[role="tab"]', t)) $('.st-key-desk').scrollIntoView({ behavior: 'smooth', block: 'start' }); };

  const shown = (t) => [...D.querySelectorAll('.st-key-desk button[role="tab"]')].some(x => x.textContent.trim() === t && x.offsetParent);   // a tab that does not apply is hidden
  const TFS = ['1m', '5m', '15m', '30m', '1h', '4h', 'D', 'W', 'M'];
  const TFW = { '1m': '1 minute', '5m': '5 minutes', '15m': '15 minutes', '30m': '30 minutes', '1h': '1 hour', '4h': '4 hours', D: 'day daily', W: 'week weekly', M: 'month monthly' };
  const COMMANDS = TFS.map(t => [t, 'Interval · ' + TFW[t].split(' ').slice(0, 2).join(' '), TFW[t] + ' interval', () => press('.st-key-tf_seg button', t)]).concat([
    ['Alerts', 'Price alerts', 'alerts price bell', () => press('.st-key-tb_alerts button')],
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
  const cmdRow = (c) => ({ k: 'cmd', sym: c[0], desc: c[1], tag: c[1].startsWith('Interval') ? 'Interval' : c[1] === 'Tab' ? 'Tab' : 'Command', run: c[3] });

  // best first: the symbol itself, a symbol that begins so, a name whose words begin so, then anywhere in it
  function score(q, sym, desc) {
    const s = sym.toUpperCase(), d = desc.toUpperCase();
    if (s === q) return 0;
    if (s.startsWith(q)) return 1 + s.length / 100;
    if (d.startsWith(q)) return 2 + d.length / 1000;
    if ((' ' + d).includes(' ' + q)) return 3 + d.length / 1000;
    if (q.length > 2 && (s.includes(q) || d.includes(q))) return 4 + d.length / 1000;
    return 99;
  }
  function find(text) {
    const q = text.trim().toUpperCase(), out = [], seen = new Set();
    const add = (r) => { const k = r.k + (r.open || r.sym); if (!seen.has(k)) { seen.add(k); out.push(r); } };
    if (!q) {
      nav.watch.filter(w => w[3] === 'My list' || w[3] === 'Recent' || w[3] === 'India').slice(0, 14).forEach(w => add({ k: 'sym', sym: w[1], desc: w[2], tag: w[3], open: w[0] }));
      return out;
    }
    const known = new Set(nav.watch.map(w => w[1])), rows = [];
    nav.watch.forEach(w => { const s = score(q, w[1], w[2]); if (s < 99) rows.push([s, { k: 'sym', sym: w[1], desc: w[2], tag: w[3], open: w[0] }]); });
    names.forEach(n => { if (known.has(n[0])) return; const s = score(q, n[0], n[1]); if (s < 99) rows.push([(s === 0 ? 0 : s < 3 ? 1 + n[3] * 0.6 + s / 100 : s + n[3] * 0.1), { k: 'sym', sym: n[0], desc: n[1], tag: n[2] === 'F' ? 'NSE · fund' : 'NSE', open: 'NSE:' + n[0] }]); });
    const digit = /^\d/.test(q);
    COMMANDS.filter(c => c[0] !== 'Financials' || shown('Financials')).forEach(c => { const l = c[2].toUpperCase(), n = c[0].toUpperCase();
      const s = n === q ? (digit || q.length > 1 ? -1 : 0.5) : n.startsWith(q) ? (digit ? -0.5 : 1.02) : q.length > 2 && (' ' + l).includes(' ' + q) ? 2.5 : 99;
      if (s < 99) rows.push([s, cmdRow(c)]); });
    rows.sort((a, b) => a[0] - b[0]).slice(0, 30).forEach(r => add(r[1]));
    out.push({ k: 'find', sym: text.trim(), desc: 'Find it on Yahoo: any stock, fund, index, future, currency or coin', tag: 'Search' });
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
      '<div class="an-pal-list" id="an-pal-list" role="listbox"></div>' +
      '<div class="an-pal-foot"><span><kbd>↑</kbd><kbd>↓</kbd> choose</span><span><kbd>Enter</kbd> open</span><span><kbd>?</kbd> all keys</span></div></div>';
    D.body.appendChild(box);
    input = box.querySelector('input'); list = box.querySelector('.an-pal-list');
    input.addEventListener('input', () => { at = 0; draw(); });
    box.addEventListener('mousedown', (ev) => { if (ev.target === box) { ev.preventDefault(); close(); } });
    box.querySelector('.an-pal-x').addEventListener('click', close);
    list.addEventListener('mousemove', (ev) => { const r = ev.target.closest('[data-i]'); if (r && +r.dataset.i !== at) { at = +r.dataset.i; mark(); } });
    list.addEventListener('click', (ev) => { const r = ev.target.closest('[data-i]'); if (r) go(+r.dataset.i); });
    box.addEventListener('keydown', (ev) => {
      ev.stopPropagation();
      if (ev.isComposing) return;
      if (ev.key === 'Escape') { ev.preventDefault(); close(); }
      else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); const n = items.length; if (n) { at = (at + (ev.key === 'ArrowDown' ? 1 : n - 1)) % n; mark(true); } }
      else if (ev.key === 'Enter') { ev.preventDefault(); go(at); }
      else if (ev.key === 'Tab') { ev.preventDefault(); input.focus(); }
      else if (ev.key === '?' && !input.value) { ev.preventDefault(); help(); }
    });
  }
  function draw() {
    items = find(input.value);
    list.innerHTML = items.map((r, i) => `<div class="an-pal-row" role="option" id="an-pal-${i}" data-i="${i}"><span class="s">${r.k === 'find' ? '“' + esc(r.sym) + '”' : esc(r.sym)}</span><span class="d">${esc(r.desc)}</span><span class="t">${esc(r.tag)}</span></div>`).join('');
    list.scrollTop = 0;
    mark();
  }
  function mark(scroll) {
    [...list.children].forEach((x, i) => { x.classList.toggle('on', i === at); x.setAttribute('aria-selected', i === at); });
    const on = list.children[at];
    if (on) { input.setAttribute('aria-activedescendant', on.id); if (scroll) on.scrollIntoView({ block: 'nearest' }); }
  }
  function go(i) {
    const r = items[i];
    if (!r) return;
    const again = r.run && r.sym === 'Keyboard shortcuts';
    close();
    if (r.k === 'cmd') r.run();
    else { busy(); window.AnumaanBridge.ask(r.k === 'find' ? { cmd: 'find', q: r.sym } : { cmd: 'open', symbol: r.open }); }
    if (again) return;
  }
  function open(seed) {
    if (D.querySelector('[data-testid="stDialog"]')) return;
    build(); closeHelp();
    if (box.hidden) back = D.activeElement;
    box.hidden = false;
    input.value = seed || ''; at = 0; draw();
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }
  function close() { if (!box || box.hidden) return; box.hidden = true; input.blur(); try { if (back && back.focus && back.tagName !== 'INPUT') back.focus({ preventScroll: true }); } catch (e) {} }

  // the page answers a click at once; the bar goes when the new page has been drawn
  function busy() {
    let b = $('.an-busy');
    if (!b) { b = D.createElement('div'); b.className = 'an-busy'; b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', 'Loading'); D.body.appendChild(b); }
    b.hidden = false;
    const t0 = Date.now(); let seen = false;
    clearInterval(busy.t);
    busy.t = setInterval(() => {
      const run = !!$('[data-testid="stApp"][data-test-script-state="running"]');
      seen = seen || run;
      if ((!run && (seen || Date.now() - t0 > 2500) && Date.now() - t0 > 400) || Date.now() - t0 > 30000) { b.hidden = true; clearInterval(busy.t); }
    }, 120);
  }

  // ── every key, on one card ──
  const KEYS = [['Find and go', [['A letter or a digit', 'Search symbols, intervals and commands'], ['/', 'Search'], ['Alt ↓ · Alt ↑', 'Next, previous in the watchlist'], ['?', 'This card']]],
    ['Chart', [['Alt L', 'Logarithmic scale'], ['Alt R', 'Reset the view'], ['Alt G', 'Go to a date'], ['Shift F', 'Full screen'], ['Shift → · ← · ↓', 'In a replay: forward, back, play']]],
    ['Draw', [['Alt T', 'Trend line'], ['Alt H · Alt J', 'Horizontal line, ray'], ['Alt V', 'Vertical line'], ['Alt F', 'Fibonacci'], ['Alt Shift R', 'Rectangle'], ['Shift drag', 'Measure'], ['Delete', 'Remove the selected drawing'], ['Ctrl Z', 'Undo'], ['Esc', 'Back to the cursor']]]];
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
    if (card && ev.key === 'Escape') { ev.preventDefault(); ev.stopImmediatePropagation(); closeHelp(); return; }
    if (typing || ev.isComposing || ev.defaultPrevented || D.querySelector('[data-testid="stDialog"]')) return;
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
  // the toolbar's symbol box opens the search (it still takes a symbol by itself where this script does not run)
  const onBox = (ev) => { const t = ev.target; if (t && t.closest && t.closest('.st-key-tb_symbol') && t.tagName === 'INPUT') { ev.preventDefault(); ev.stopPropagation(); t.blur(); if (ev.type !== 'focusin' || !box || box.hidden) open(''); } };
  if (P.__anumaanDeskBox) ['mousedown', 'focusin'].forEach(e => D.removeEventListener(e, P.__anumaanDeskBox, true));
  P.__anumaanDeskBox = onBox;
  ['mousedown', 'focusin'].forEach(e => D.addEventListener(e, onBox, true));
  // the toolbar's own changes answer at once too, pressed by hand or from the search
  const onPress = (ev) => { const t = ev.target; if (t && t.closest && t.closest('.st-key-tf_seg button, .st-key-ap_seg button, .st-key-pane_seg button, .st-key-vol_seg button, .st-key-tb_refresh button')) busy(); };
  if (P.__anumaanDeskPress) D.removeEventListener('click', P.__anumaanDeskPress, true);
  P.__anumaanDeskPress = onPress;
  D.addEventListener('click', onPress, true);
  P.__anumaanDesk = { key, open, busy };

  // names for the icon buttons, which Streamlit leaves nameless to a screen reader
  const LABELS = { tb_search: 'Search Yahoo', tb_compare: 'Compare symbols', tb_layout: 'Chart layout', tb_alerts: 'Alerts', tb_ws: 'Workspace', tb_star: 'My list', tb_refresh: 'Refresh data', tb_settings: 'Settings' };
  const label = () => Object.entries(LABELS).forEach(([k, v]) => D.querySelectorAll(`.st-key-${k} button`).forEach(b => { if (b.getAttribute('aria-label') !== v) b.setAttribute('aria-label', v); }));
  setInterval(label, 1500);
  window.AnumaanPalette = { nav: (n) => { if (n) nav = n; build(); label(); } };
})();
