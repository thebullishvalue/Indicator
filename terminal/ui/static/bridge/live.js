/* The live line: one WebSocket from this page to the terminal (ui/live.py), held here because the bridge is the one frame that stays
   while charts come and go. Each trade is told to the page's frames on the channel 'anumaan.live' ({sess, k: [[ticker, price,
   clock, volume, open, high, low, close before], ...]}); a chart's question ({sess, ask: {...}}) goes up the line and its answer
   comes back the same way ({sess, a: {id, ...}}). The command bar's price is written here. */
(function () {
  let ws = null, conf = null, sess = null, tries = 0, timer = null, up = false, sub = '';
  let futs = [];
  const last = {}, rung = new Set();
  let P = null; try { window.parent.document; P = window.parent; } catch (e) { /* a page that is not ours */ }
  let ch = null; try { ch = new BroadcastChannel('anumaan.live'); } catch (e) { return; }
  const tell = (m) => ch.postMessage(Object.assign({ sess }, m));
  ch.onmessage = (ev) => {
    const d = ev.data || {};
    if (d.sess !== sess) return;
    if (d.hello) { tell({ up }); const q = Object.values(last); if (up && q.length) tell({ k: q }); }
    if (d.ask && up) try { ws.send(JSON.stringify(d.ask)); } catch (e) { /* closing */ }
  };
  const state = (v) => { if (up !== v) { up = v; tell({ up }); if (P) P.document.documentElement.classList.toggle('an-live', v); } };
  function heads(k) {
    // the command bar's price, in the page's own text nodes: the page draws the same nodes again each minute
    // the bar of the last symbol can still stand there while the next one's page is made: each says whose price it is
    const bar = P && P.document.querySelector('.command-bar .cb-quote[data-t]'); if (!bar || !conf) return;
    const x = k.filter(q => q[0] === bar.dataset.t).pop(); if (!x) return;
    const px = bar.querySelector('.px'), chg = bar.querySelector('.chg'), dec = (px.textContent.split('.')[1] || '').length;
    const pct = x[7] ? (x[1] - x[7]) / Math.abs(x[7]) * 100 : 0, cls = pct > 0.005 ? 'up' : pct < -0.005 ? 'down' : 'flat';
    const set = (el, t) => { if (el && el.firstChild && el.firstChild.nodeType === 3 && el.childNodes.length === 1) { if (el.firstChild.nodeValue !== t) el.firstChild.nodeValue = t; } };
    set(px, x[1].toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }).replace('-', '\u2212'));
    set(chg, (cls === 'up' ? '\u25B2' : cls === 'down' ? '\u25BC' : '\u25AC') + ' ' + Math.abs(pct).toFixed(2) + '%');
    if (chg) chg.className = 'chg ' + cls;
  }
  function bells(k) {
    // a trade at or through an armed alert's price: the page checks its alerts now, not at the next minute
    const hits = [];
    (conf.alerts || []).forEach(a => {
      const q = rung.has(a.id) ? null : k.find(q => q[0] === a.t && (a.op === 'above' ? q[1] >= a.px : q[1] <= a.px));
      if (!q) return;
      rung.add(a.id); setTimeout(() => rung.delete(a.id), 30000);
      hits.push([a.id, q[1]]);               // the trade itself: by the time the page looks, the price can be back
    });
    if (hits.length) window.AnumaanBridge.ask({ cmd: 'alerts', hits });
  }
  function open() {
    clearTimeout(timer);
    if (!conf || !P || P.location.protocol === 'https:') return;      // a secure page may not open a plain line: it keeps the minute's quotes
    const w = ws = new WebSocket(`ws://${P.location.hostname}:${conf.port}/live?k=${encodeURIComponent(conf.key)}&s=${encodeURIComponent(sess || '')}`);
    w.onopen = () => { if (w !== ws) return; tries = 0; sub = ''; send(); state(true); };
    w.onmessage = (ev) => {
      if (w !== ws) return;
      let d = null; try { d = JSON.parse(ev.data); } catch (e) { return; }
      if (d.k) { d.k.forEach(q => { last[q[0]] = q; }); tell({ k: d.k }); heads(d.k); bells(d.k); }
      else if (d.names) futs = d.names;
      else if (d.off) window.AnumaanBridge.ask({ cmd: 'source' });
      else if (d.id) tell({ a: d });
    };
    w.onclose = () => { if (w !== ws) return; ws = null; state(false); if (conf) timer = setTimeout(open, Math.min(15000, 500 * 2 ** tries++)); };
  }
  function send() {
    const s = JSON.stringify({ sub: conf.subs });
    if (ws && ws.readyState === 1 && s !== sub) { sub = s; ws.send(s); }
  }
  // the page draws its bar again each minute, on a quote up to a minute old: the last trade is put back
  setInterval(() => { if (up && conf) heads(Object.values(last)); }, 500);
  // a computer that wakes, a phone taken out again: tried at once, not after the wait
  const wake = () => { if (conf && !ws && !(P && P.document.hidden)) { tries = 0; open(); } };
  if (P) { P.document.addEventListener('visibilitychange', wake); P.addEventListener('online', wake); }
  window.AnumaanLive = {
    warm: (s, tf) => { if (up && ws && ws.readyState === 1) try { ws.send(JSON.stringify({ warm: [s, tf] })); } catch (e) { /* closing */ } },
    futures: () => (up ? futs : []),
    set(c, s) {
      const other = !!c !== !!conf || (c && (c.key !== conf.key || c.port !== conf.port)) || s !== sess;
      conf = c || null; sess = s;
      if (!other) { if (conf) send(); return; }
      if (ws) { const w = ws; ws = null; w.close(); }
      state(false); tries = 0;
      open();
    },
  };
  window.addEventListener('pagehide', () => { if (P) { P.document.removeEventListener('visibilitychange', wake); P.removeEventListener('online', wake); } conf = null; if (ws) ws.close(); });
})();
