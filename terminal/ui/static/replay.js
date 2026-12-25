/* Bar replay, after TradingView's: pick a bar, and the chart shows only the bars up to it; then step or play it forward
   one bar at a time. Everything drawn per bar follows the replay bar: candles, volume, the Anumaan pane and tapes, the
   script's lines and marks, the indicators and compare lines. The forward cone and its stops are drawn as the script
   would have drawn them standing on the replay bar (it is causal: the cone at a bar uses bars up to it only). The volume
   profile, its levels and tags, the tapes' words and the table are the last bar's, so they are hidden in replay.
   Paper trades: Buy, Sell and Flat fill at the replay bar's close; each trade is marked on the chart and tallied. */
(function () {
  const A = window.AN;
  if (!A || !A.setCut) return;
  const { chart, p, el, wrapEl, mk, K } = A;
  const N = p.bars.length, T = p.times, C = p.c;
  if (N < 3) return;

  let state = 'off';                 // off | pick | on
  let before = null;                 // the replay bar when a new pick began from a running replay
  let timer = null, speedK = 0;
  const SPEEDS = [1, 2, 5, 10, 20];  // bars a second
  let pos = 0, entry = null, entryI = null, priceLine = null, lineOn = null;
  let trades = [], marks = [], began = null, clock = 0;          // clock: when the replay's last bar closed; only a step moves it, never a change of interval
  // began: the close the replay started from, for buy and hold

  // ── a replay outlives a redraw of the chart (a theme, a toggle) and a change of interval, for this browser tab ──
  // Kept in time, not bars. On another interval it stands on the last bar that had closed by then, so nothing is given away.
  const RK = 'anumaan.replay', id = (A.title.ticker || A.title.name), pane = String(A.title.pane ?? '');
  const keptAll = () => { try { return JSON.parse(sessionStorage.getItem(RK) || '{}') || {}; } catch (e) { return {}; } };
  function keep() {
    const m = keptAll();
    if (state === 'on') {
      const k = A.cut();
      m[pane] = { id, tf: A.title.tf, t: T[k], end: clock, began, speedK, pos, entry, et: entryI === null ? null : T[entryI], trades, marks };
    } else delete m[pane];
    try { sessionStorage.setItem(RK, JSON.stringify(m)); } catch (e) { /* blocked */ }
  }
  // the last bar that had closed by t
  const closedBy = (t) => { const sec = (A.title.live || {}).sec || 86400; let k = barBy(t); while (k > 0 && Math.min(T[k + 1] || Infinity, T[k] + sec) > t) k--; return k; };
  const endOf = (k) => (k < N - 1 ? T[k + 1] : T[k] + ((A.title.live || {}).sec || 86400));
  const barBy = (t) => { let k = 0; while (k < N - 1 && T[k + 1] <= t) k++; return k; };

  const pct = (x) => A.signed(x * 100, v => v.toFixed(2)) + '%';
  // the page's date form (09 Dec 2026, 09 Dec 2026 14:30), as the desk and the notices write a date
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const when = (t) => { const s = new Date(t * 1000).toISOString(), d = `${s.slice(8, 10)} ${MON[+s.slice(5, 7) - 1]} ${s.slice(0, 4)}`;
    return p.intraday ? `${d} ${s.slice(11, 16)}` : d; };
  const ic = (d, fill) => `<svg viewBox="0 0 18 18" width="16" height="16" fill="${fill ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
  const I = {
    pick: ic('<path d="M9 2v14M2 9h4M12 9h4"/><circle cx="9" cy="9" r="2.2"/>'),
    back: ic('<path d="M4 3.5v11M14 4l-7 5 7 5z"/>'),
    play: ic('<path d="M5 3.5l9 5.5-9 5.5z"/>', true),
    pause: ic('<path d="M5.5 3.5v11M12.5 3.5v11"/>'),
    fwd: ic('<path d="M14 3.5v11M4 4l7 5-7 5z"/>'),
    x: ic('<path d="M4 4l10 10M14 4L4 14"/>'),
  };

  const bar = mk('rbar', wrapEl);
  bar.hidden = true;
  bar.innerHTML =
    `<button type="button" class="ri" data-r="pick" title="Select bar: start the replay from another bar">${I.pick}</button>` +
    `<button type="button" class="ri" data-r="back" title="Back one bar · Shift+←">${I.back}</button>` +
    `<button type="button" class="ri" data-r="play" title="Play · Shift+↓">${I.play}</button>` +
    `<button type="button" class="ri" data-r="fwd" title="Forward one bar · Shift+→">${I.fwd}</button>` +
    `<button type="button" class="rs" data-r="speed" title="Speed, in bars a second">1/s</button>` +
    `<span class="rdate"></span><span class="rsep"></span>` +
    `<button type="button" class="rt buy" data-r="buy" title="Buy at this bar's close (closes a short first)">Buy</button>` +
    `<button type="button" class="rt sell" data-r="sell" title="Sell short at this bar's close (closes a long first)">Sell</button>` +
    `<button type="button" class="rt flat" data-r="flat" title="Close the position at this bar's close">Flat</button>` +
    `<span class="rpnl"></span><span class="rsep"></span>` +
    `<button type="button" class="ri" data-r="exit" title="Exit replay">${I.x}</button>`;
  const guide = mk('rguide', wrapEl); guide.hidden = true;
  const hint = mk('rhint', wrapEl); hint.hidden = true;
  const $ = (k) => bar.querySelector(`[data-r="${k}"]`);
  const stripBtn = () => document.querySelector('#strip [data-s="replay"]');

  // ── the plot's area: where a pick can land ────────────────────────────────
  function plotXY(ev) {
    const r = el.getBoundingClientRect(), pt = ev.touches ? (ev.touches[0] || ev.changedTouches[0]) : ev;
    let psw = 0, tsh = 0;
    try { psw = chart.priceScale('right').width(); tsh = chart.timeScale().height(); } catch (e) { /* older builds */ }
    const x = pt.clientX - r.left, y = pt.clientY - r.top;
    return (x >= 0 && x <= r.width - psw && y >= 0 && y <= r.height - tsh) ? [x, y] : null;
  }
  // the bar under the crosshair, as the crosshair shows it (it works in whole pixels; the pointer can be fractional)
  let crossL = null;
  chart.subscribeCrosshairMove((pr) => { crossL = pr && pr.logical !== undefined && pr.point ? pr.logical : null; });
  const barAt = (x, useCross) => {
    const l = useCross && crossL !== null ? crossL : chart.timeScale().coordinateToLogical(Math.floor(x));
    return l === null ? null : Math.max(0, Math.min(N - 2, Math.round(l)));    // at least one bar left to play
  };

  // ── modes ─────────────────────────────────────────────────────────────────
  function sync() {
    const on = state === 'on';
    if (state !== 'pick') keep();
    bar.hidden = !on;
    document.body.classList.toggle('replaying', state !== 'off');
    const sb = stripBtn(); if (sb) sb.classList.toggle('on', state !== 'off');
    if (!on) return;
    const k = A.cut();
    $('play').innerHTML = timer ? I.pause : I.play;
    $('play').title = (timer ? 'Pause' : 'Play') + ' · Shift+↓';
    $('speed').textContent = SPEEDS[speedK] + '/s';
    $('back').disabled = k <= 0 || pos !== 0 || trades.length > 0;
    $('back').title = $('back').disabled && (pos || trades.length) ? 'Back is off once a trade is placed: the replay only moves forward' : 'Back one bar · Shift+←';
    $('fwd').disabled = k >= N - 1;
    bar.querySelector('.rdate').textContent = when(T[k]);
    $('buy').disabled = pos === 1; $('sell').disabled = pos === -1; $('flat').disabled = pos === 0;
    let txt = '';
    if (pos) {
      const r = pos * (C[k] / entry - 1);
      txt = `<span style="color:${pos > 0 ? K.candleUp : K.candleDown}">${pos > 0 ? 'Long' : 'Short'}</span> ${A.fmtPx(entry)} <span style="color:${r >= 0 ? K.candleUp : K.candleDown}">${pct(r)}</span>`;
    }
    if (trades.length) {
      const tot = trades.reduce((a, t) => a * (1 + t.ret), 1) - 1, won = trades.filter(t => t.ret > 0).length;
      txt += `${txt ? ' · ' : ''}<span class="muted">${trades.length} trade${trades.length > 1 ? 's' : ''}, ${won} won</span> ` +
             `<span style="color:${tot >= 0 ? K.candleUp : K.candleDown}">${pct(tot)}</span>`;
    }
    if ((pos || trades.length) && began) txt += ` <span class="muted" title="Buying at the replay's first bar and holding">hold ${pct(C[k] / began - 1)}</span>`;
    bar.querySelector('.rpnl').innerHTML = txt || '<span class="muted">No position</span>';
  }

  function beginPick() {
    stop();
    before = state === 'on' ? A.cut() : null;
    if (before !== null) A.setCut(null);        // every bar shows while a new start is picked
    state = 'pick';
    hint.hidden = false;
    hint.textContent = (matchMedia('(pointer: coarse)').matches ? 'Tap' : 'Click') + ' a bar to start the replay there · Esc to cancel';
    dice();
    sync();
  }
  // a bar chosen by chance, so the start is not one you remember
  function dice() {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'rdice'; b.textContent = 'Random bar'; b.title = 'Start from a bar chosen by chance, so you do not know what comes next';
    b.addEventListener('click', (ev) => { ev.stopPropagation(); const lo = Math.min(Math.floor(N * 0.2), N - 2), hi = Math.max(lo, N - 2 - Math.min(100, Math.floor(N / 4))); start(lo + Math.floor(Math.random() * (hi - lo + 1))); });
    hint.appendChild(b);
  }
  function cancelPick() {
    guide.hidden = true; hint.hidden = true;
    if (before !== null) { state = 'on'; A.setCut(before); before = null; sync(); return; }
    state = 'off'; sync();
  }
  function start(k) {
    guide.hidden = true; hint.hidden = true; before = null;
    clearTrades();
    state = 'on'; began = C[k]; clock = endOf(k);
    A.setCut(k);
    const r = chart.timeScale().getVisibleLogicalRange(), w = r ? Math.max(30, r.to - r.from) : 150;
    chart.timeScale().setVisibleLogicalRange({ from: k - w * 0.72, to: k + w * 0.28 });
    chart.priceScale('right', 0).applyOptions({ autoScale: true });
    A.later();
    sync();
    if (A.setStatus) A.setStatus('Replay from ' + when(T[k]) + ': the profile, its levels and the table are hidden' +
      (p.coneSeries ? '; the cone is this bar’s' : ''), 4000);
  }
  function exit() {
    stop();
    if (pos) close();                          // an open position counts, at this bar's close
    const summary = trades.length ? `Replay closed: ${trades.length} trade${trades.length > 1 ? 's' : ''}, ` +
      pct(trades.reduce((a, t) => a * (1 + t.ret), 1) - 1) : '';
    clearTrades();
    state = 'off'; before = null;
    guide.hidden = true; hint.hidden = true;
    A.setCut(null);
    A.home();
    A.later();
    sync();
    if (summary && A.setStatus) A.setStatus(summary, 5000);
  }
  function toggle() { if (state === 'off') beginPick(); else if (state === 'pick') cancelPick(); else exit(); }

  // ── moving ────────────────────────────────────────────────────────────────
  function follow(k) {
    const r = chart.timeScale().getVisibleLogicalRange();
    if (!r) return;
    const w = r.to - r.from;
    if (k > r.to - Math.max(3, w * 0.12) || k < r.from) chart.timeScale().setVisibleLogicalRange({ from: k - w * 0.72, to: k + w * 0.28 });
  }
  function step(d) {
    if (state !== 'on') return;
    const k = A.cut();
    if (d < 0 && (pos || trades.length)) return;
    const nk = k + d;
    if (nk < 0) return;
    if (nk > N - 1) { stop(); sync(); if (A.setStatus) A.setStatus('The last bar: nothing left to replay', 3000); return; }
    A.setCut(nk);
    clock = d > 0 ? Math.max(clock, endOf(nk)) : endOf(nk);
    follow(nk);
    if (nk === N - 1) { stop(); if (A.setStatus) A.setStatus('The last bar: nothing left to replay', 3000); }
    sync();
  }
  function stop() { if (timer) { clearInterval(timer); timer = null; } }
  function play() {
    if (timer) { stop(); sync(); return; }
    if (A.cut() >= N - 1) return;
    timer = setInterval(() => step(1), 1000 / SPEEDS[speedK]);
    sync();
  }
  function setSpeed() {
    speedK = (speedK + 1) % SPEEDS.length;
    if (timer) { stop(); play(); } else sync();
  }

  // ── paper trades ──────────────────────────────────────────────────────────
  function line(on) {
    if (priceLine && lineOn) { try { lineOn.removePriceLine(priceLine); } catch (e) { /* the type changed */ } }
    priceLine = null; lineOn = null;
    if (!on) return;
    lineOn = A.getMain();
    priceLine = lineOn.createPriceLine({ price: entry, color: pos > 0 ? K.candleUp : K.candleDown, lineWidth: 1, lineStyle: A.LW.LineStyle.Dashed,
      axisLabelVisible: true, title: pos > 0 ? 'Long' : 'Short' });
  }
  function open(side) {
    const k = A.cut();
    pos = side; entry = C[k]; entryI = k;
    marks.push({ time: T[k], position: side > 0 ? 'belowBar' : 'aboveBar', shape: side > 0 ? 'arrowUp' : 'arrowDown',
                 color: side > 0 ? K.candleUp : K.candleDown, text: side > 0 ? 'Buy' : 'Sell', size: 1 });
    line(true);
  }
  function close() {
    if (!pos) return;
    const k = A.cut(), ret = pos * (C[k] / entry - 1);
    trades.push({ side: pos, ei: entryI, xi: k, entry, exit: C[k], ret });
    marks.push({ time: T[k], position: pos > 0 ? 'aboveBar' : 'belowBar', shape: 'circle', color: ret >= 0 ? K.candleUp : K.candleDown,
                 text: pct(ret), size: 0.7 });
    pos = 0; entry = null; entryI = null;
    line(false);
  }
  function trade(kind) {
    if (state !== 'on') return;
    if (kind === 'buy' && pos !== 1) { close(); open(1); }
    if (kind === 'sell' && pos !== -1) { close(); open(-1); }
    if (kind === 'flat') close();
    A.setExtraMarkers(marks);
    sync();
  }
  function clearTrades() { pos = 0; entry = null; entryI = null; trades = []; marks = []; line(false); A.setExtraMarkers([]); }

  // ── input ─────────────────────────────────────────────────────────────────
  bar.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b || b.disabled) return;
    const r = b.dataset.r;
    if (r === 'pick') beginPick();
    if (r === 'back') step(-1);
    if (r === 'fwd') step(1);
    if (r === 'play') play();
    if (r === 'speed') setSpeed();
    if (r === 'exit') exit();
    if (r === 'buy' || r === 'sell' || r === 'flat') trade(r);
  });
  // a pick: the press is kept from the chart (no pan) and from the drawing tools; the release picks the bar
  let down = null;
  const press = (ev) => {
    if (state !== 'pick' || (ev.target.closest && ev.target.closest('.rhint'))) return;
    const xy = plotXY(ev);
    if (!xy) return;
    down = xy;
    ev.stopPropagation();
    if (ev.cancelable && ev.type !== 'pointerdown') ev.preventDefault();
  };
  ['pointerdown', 'mousedown', 'touchstart'].forEach(k => window.addEventListener(k, press, { capture: true, passive: false }));
  window.addEventListener('pointerup', (ev) => {
    if (state !== 'pick' || !down) return;
    const xy = plotXY(ev) || down; down = null;
    const k = barAt(xy[0], ev.pointerType === 'mouse');
    ev.stopPropagation();
    if (k !== null) start(k);
  }, true);
  el.addEventListener('pointermove', (ev) => {
    if (state !== 'pick') return;
    const xy = plotXY(ev);
    guide.hidden = !xy;
    if (!xy) return;
    const k = barAt(xy[0], ev.pointerType === 'mouse'), x = k === null ? xy[0] : chart.timeScale().logicalToCoordinate(k);
    guide.style.left = (x === null ? xy[0] : x) + 'px';
    if (k !== null) { hint.firstChild.textContent = 'Start the replay at ' + when(T[k]) + ' · Esc to cancel'; }
  });
  el.addEventListener('pointerleave', () => { guide.hidden = true; });
  function onKey(ev) {
    const t = ev.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
    if (typing) return;
    if (state === 'pick' && ev.key === 'Escape') { cancelPick(); return; }
    if (state !== 'on' || !ev.shiftKey || ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.key === 'ArrowRight') { ev.preventDefault(); step(1); }
    if (ev.key === 'ArrowLeft') { ev.preventDefault(); step(-1); }
    if (ev.key === 'ArrowDown') { ev.preventDefault(); play(); }
  }
  window.addEventListener('keydown', onKey);
  try { const P = window.parent; if (P.__anumaanReplayKeys) P.document.removeEventListener('keydown', P.__anumaanReplayKeys); P.__anumaanReplayKeys = onKey; P.document.addEventListener('keydown', onKey); } catch (e) { /* not ours */ }
  // the main series is built again when the chart type changes: the open position's line goes with it
  A.onMain(() => { if (pos && state === 'on') line(true); });

  {
    const v = keptAll()[pane];
    if (v && v.id === id && v.end > T[0]) {
      const same = v.tf === A.title.tf, k = Math.min(N - 1, same ? barBy(v.t) : closedBy(v.end));
      state = 'on'; began = v.began; clock = v.end; speedK = SPEEDS[v.speedK] ? v.speedK : 0;
      pos = v.pos || 0; entry = v.entry; entryI = v.et === null ? null : barBy(v.et); trades = v.trades || [];
      marks = (v.marks || []).map(m => ({ ...m, time: T[Math.min(k, barBy(m.time))] }));
      A.setCut(k);
      const w = 150, at = chart.timeScale().getVisibleLogicalRange();
      if (!same || !at || k < at.from || k > at.to) chart.timeScale().setVisibleLogicalRange({ from: k - w * 0.72, to: k + w * 0.28 });
      if (pos) line(true);
      A.setExtraMarkers(marks);
      A.later(); sync();
      if (A.setStatus) A.setStatus('Replay kept at ' + when(T[k]), 3000);
    } else if (v) keep();
  }

  A.replay = { toggle, start, exit, state: () => state };
})();
