# Anumaan · Terminal

*Part of [Anumaan](../README.md), in the Pragyam family.*

A chart terminal for `anumaan.pine`, laid out the way a trading terminal is. The script runs in it, ported to Python bar
for bar, and is drawn on TradingView's open-source charting library.

```
streamlit run terminal/app.py
```

Prices are Yahoo Finance's, delayed. For live prices and MCX, see [Live prices from Kite](#live-prices-from-kite).

![Anumaan terminal, Nifty 50 daily](../docs/terminal_nifty_d.png)

## What is on the screen

| Area | What it is |
|---|---|
| **Command bar** | The instrument, its last price and its change on the previous session's close (on every interval, as a terminal shows it), the exchange, the day's and the year's range and the day's volume (from daily bars on every interval), the currency, when Yahoo last priced it (As of), and whether the market is open. The number of bars (at most 5,000, as `calc_bars_count`) and where the profile's intrabars came from are on the Data tab |
| **Toolbar** | Three groups: what you are looking at (the symbol box, which opens the **search**: see *Search and keys*; at its right end, Yahoo's own search with its filters; and the interval, 1m 5m 15m 30m 1h 4h D W M), how it is drawn (the Anumaan pane, Surprise or Proof, and volume), and the app's own controls: the **Board**, **compare**, **chart layout**, **alerts**, the **workspace**, **add to My list**, refresh, **Settings** and Paper / Slate. Intervals Yahoo has no bars for on this symbol are dimmed and struck through |
| **Board** | A whole list at once (My list, or a section of the watchlist): last price, 1D, 1W, 1M and YTD, the place in the 52-week range, and the script's trend, ladder, risk and exposure on daily bars, the same as on each one's own chart. Sort by any column, click a row to open it, export it as CSV |
| **Chart strip** | Above the chart: the chart type (candles, hollow candles, bars, Heikin Ashi, line, area), **Indicators**, **Range** (how much of the chart is in view: 1D 5D 1M 3M 6M YTD 1Y 5Y All, or go to a date; the interval itself is chosen only in the toolbar), **Replay**, **Measure** (the change, bars, time and volume between two points), and on the right a snapshot (PNG) and full screen |
| **Drawing rail** | Down the chart's left edge: the cursor, then trend line, ray, parallel channel, horizontal line, horizontal ray, vertical line, rectangle, Fibonacci retracement, long and short position, measure and text; below them the magnet, hide drawings, undo and remove all |
| **Chart layout** | One chart, two side by side, two stacked, three (one large, two beside it) or four. Each chart has its own symbol and interval and runs the whole script; click one to make it the **active** chart (outlined in the accent): the toolbar, the watchlist, the command bar and the bottom panel follow it. Sync between charts: the crosshair (on by default: every chart shows the same date), the date range (scroll or zoom one, the others follow; the active chart sets it on opening), the symbol (every chart on the active symbol, each on its own interval: one symbol across timeframes) and the interval |
| **Chart** | Candles and volume, the volume profile with its value area, POC, VWAP, Initial Balance, prior-session and naked-POC levels and their tags, the landing band, midline, SMA 50 and SMA 200, stop history, pull-back marks, the forward cone with its stops, and the table. Below it, the Anumaan pane: the surprise columns against the landing band, and the four tapes with their labels. The status lines follow the crosshair |
| **Watchlist** | **My list** on top (symbols you add with the bookmark, each with a × to take it off, in the order you drag them into), then the TradingView list in its own sections: India, Sectors, United States, World, Commodities, Forex, Crypto, then ETFs (the thirty ETFs of Samhita's Summary Report), plus Recent for symbols you search. Click a row to open it, a section's header to fold it, a column's header to sort within the sections (again to reverse, a third time for the list's own order). Prices renew each minute, tinted as they change |
| **Symbol** | Exchange and type, the day's range and the 52-week range |
| **Bottom panel** | Arranged by the questions a trader brings to the chart. First the security's own tabs. **Overview**, what is this instrument: Anumaan's **Reading** of the last bar in plain sentences (the trend and risk now, the price against its forecast, the range of the next bars and how often such ranges held, whether a direction is proven, how much to hold), its performance over 1W to 5Y, key statistics (valuation, income, ownership, as Yahoo reports them, for stocks and funds), its profile, and technicals, ten moving averages and five oscillators read on this chart's bars. **Financials**, what does the business earn and owe: the income statement, balance sheet and cash flow, annual or quarterly, with margins and growth on the same period a year before, revenue and profit charted, and the earnings record against the analysts' estimate with the next date. **Risk**, how does it move and with what: volatility (20 days, 1 year, 5 years), the drawdown now and its 5-year worst, value at risk and expected shortfall at 95% and 99% over 1 and 10 days, the drawdown and realised volatility charted, the spread of daily returns, beta and correlation against Nifty 50 (S&P 500 for others) and the compared symbols, and monthly seasonality over ten years as a coloured table, years down and months across. **News**, what is being said and what is due: Yahoo's headlines, the next and last earnings dates, dividends (with the trailing yield) and splits. **Data**, the numbers: the latest 120 bars with Anumaan's series beside them (surprise, exposure, risk, stops), and every bar as a CSV. Then, after a rule, Anumaan's. **Forecast**, how far can it go: the ranges at one and four horizons with the date they end, the direction's verdict and the risk; the four horizons as a fan and a table, each with its record here and its score against a plain range; what followed the current state against every state; and **Reach a price**, how often this chart covered the distance to a price you type, within each horizon. **Plan**, what do I do about it: a ticket after VAAYDO: your side, entry at the next open, a trailing stop at 1.5× the script's stop distance from the best close, a size from your equity (one for each currency) and risk that the exposure caps, in whole lots (NSE's own futures lots, the exchanges' contracts, fractions of a coin), the range in R, the cost, and an alert at the stop; a warning when results fall due inside the horizon; the ticket on 4,000 paths of this chart's own shocks at today's risk (no drift), with how often it is stopped; its outcomes at one, two and three horizons beside the same rule replayed from every past bar of this chart; risk and exposure over time; and every level by price. For a short, only the risk half of the exposure caps the size. **Audit**, has it been honest here: calibration by horizon, risk regime, trend and period, starred only when off its target by more than chance; the cone against a plain range; the exposure against the same average size held all the time; every surprise in band widths; the ledger. **Signals**, what fired and did it matter: each signal's last firing and what followed it against every bar, then the log, on finished bars only. Financials shows for companies only. |

**Settings** reads its inputs from `anumaan.pine` itself: the same labels, defaults, options, limits, groups and tooltips, all 47 of
them; the eleven the script leaves without a tooltip are explained here. A dot marks an input that differs from its default,
and one that nothing is reading is greyed out. The **Display** group's **Theme** behaves as in the script: on Auto it follows the terminal's appearance, which opens on
Paper, as every member of the family does.

The first chart of a visit loads under the family's progress card, four phases (Symbol & Bars, Anumaan Engine, Volume Profile, Watchlist) with
each step named as it runs, and the page closes on the family footer: the year, Anumaan, @thebullishvalue, the version and the
time in IST.

## Arithmetic of symbols

Type a sum, a difference, a product or a ratio wherever a symbol goes: the search (`/`), Compare, My list, the Chart layout, an alert, a link.

| Type | It is |
|---|---|
| `GOLDM + SILVERM - CRUDEOILM` | Three MCX futures together (needs [Kite](#live-prices-from-kite)) |
| `GOLD / SILVER` | The gold to silver ratio, on COMEX |
| `NIFTY1! - NIFTY` | The basis (needs Kite) |
| `GOLD * USDINR` | COMEX gold in rupees |
| `(HDFCBANK + ICICIBANK) / BANKNIFTY` | Brackets, and numbers such as `2 * NIFTY`, up to thirty symbols |
| `crude oil mini feb - crude oil mini apr` | Two contracts of one future (needs Kite) |

**To build one in the search:** the **+** at the end of a row, or `Tab`, puts that symbol in the box and keeps the search open. Then press a sign, on the keyboard or
under the box, and choose the next symbol; once there is a sign, a click on a row adds it too. `Enter` opens the chart. Without a formula begun, a click on a row
opens it as always.

- Under the box, each symbol is a chip: click it to change it, or its × to take it out. `( )` puts brackets around what is there.
- A sign in an empty box starts from the chart that is open. On a formula's chart the search holds that formula, ready to be changed.
- `Esc` keeps an unfinished formula: the search offers it at the top the next time.
- The Symbol search window (the magnifier) has the same **+**, for symbols from everywhere.

**One contract of a future** is its name and month, in any case: `crude oil mini feb`, `GOLDM apr`, `nifty jan 27`. The search lists a future's contracts under it
too. A month that is not listed is said, with the ones that are; another is never opened in its place.

A hyphen or a slash with a space beside it is always a sign. Without one it can be part of a name, and `BAJAJ-AUTO` stays a share.

- **The bars** are worked out from finer bars of each symbol, 1-minute ones up to 5 minutes, as
  [TradingView makes a spread's](https://www.tradingview.com/support/solutions/43000502298/). The high of a sum is not the sum of the highs.
- **Live** where every symbol in it is: a trade in any of them moves the chart.
- **Many symbols take time.** Kite answers three requests a second, so thirty of them take about ten seconds the first time. Beyond six, the 52-week range follows
  after the chart, and a formula of many symbols has a shorter history than one of a few.
- **No volume**: contracts of different things cannot be added.
- **Overview** says what each symbol did to it today.
- **Prices are added as they stand.** Rupees and dollars in one sum bring a notice, and so do markets that close at different hours.
- **No reading** for a difference that goes below zero or is under a tenth of the prices in it, such as a basis: the script reads moves in percent, which mean
  nothing there. The candles, indicators, drawings, replay, compare and alerts work.

## Live prices from Kite

With a Zerodha account, the terminal can take its prices from Kite: every trade as it happens, and MCX, which Yahoo does not have. It uses Zerodha's
own free program, [Kite CLI](https://github.com/zerodha/kite-cli), so it works only where that program is: **on your own computer, not on Streamlit Cloud.**

1. Install Kite CLI as its page says.
2. Each morning, run `kite auth login` and sign in with Zerodha. Zerodha ends a sign-in about 06:00.
3. Run `python scripts/kite_check.py` from this folder once. It says what works.
4. Run `streamlit run app.py`. "Live" stands beside the symbol on the chart. It goes when no trade of any symbol has come for 90 seconds.

The quick search (`/`) then has India's futures too: `crude`, `goldm`, or `MCX:` for all of MCX's. **News** under a future is on what it is a future of (COMEX gold, the
index, the share), and says so.

The terminal finds `kite` by itself. If Kite is signed out during the day, shares and indices go back to Yahoo's prices, an MCX chart stands at its last trade, a
notice says so, and live prices return within a minute or two of signing in. The terminal only reads prices: it has no command that places an order.
The prices are for the account holder. They are never written to the workspace store, and the page should not be shared with others while they show.

| Setting (environment variable) | What it does |
|---|---|
| `ANUMAAN_KITE` | Where `kite` is, if the terminal does not find it; `off` leaves it alone |
| `ANUMAAN_LIVE_PORT` | The port the live prices reach the page on. By default Streamlit's plus 100 (8601). To open the terminal from a phone on the same Wi-Fi, the computer's firewall must allow it too |

## In the terminal it runs from

Each chart it builds writes a trace to the console, in the family's format (`logger_config.py`, shared byte for byte with
every member): the request (symbol, interval, the script's inputs), five numbered and timed steps, a result card (symbol, last
price and change, bars, exposure, risk, the cone, the profile, the watchlist), the chart's notices, and a closing line with
the time, warnings and errors. A rerun that draws a chart already traced (a tab, a toggle) prints nothing; a refresh traces
again. Yahoo's own output (rate limits, retries) and Python warnings appear as dimmed lines inside the run.

## When something does not go as asked

The terminal says so, rather than drawing nothing or the wrong thing. Events are toasts, at the bottom right; conditions of
the chart in front of you are one word in the header, **1 note** or **1 warning**, for as long as they hold; a click opens the text, and a click anywhere else, Escape or another symbol closes it.

| What happened | What the terminal does |
|---|---|
| An interval Yahoo has no bars for on this symbol (a fund has daily bars only) | The interval is dimmed. Clicking it says why and stays put. Opening such a symbol on that interval falls back to D, with a toast |
| An interval with too few bars to calculate | Falls back to D, with a toast |
| A symbol Yahoo does not have | Stays on the last symbol that loaded, with a toast saying why; for TradingView symbols Yahoo lacks (NIFTY1!, GOLD1!, SILVER1!, XAUUSD), what to open instead. TradingView prefixes work: `NSE:NIFTY`, `TVC:GOLD`, `LSE:VOD`, `BINANCE:BTCUSDT`; an exchange the terminal does not know is named |
| You are offline, or the server is restarting | A line at the foot of the page says which. The page stays as it was, a click made meanwhile is done when the line is back |
| Yahoo unreachable, or no data on a first visit | A notice with the reason in plain words and **Try again**; the program's own error goes to the log |
| Yahoo's daily bars a session behind (NSE and BSE indices: on 23 Nov NIFTY's daily bars stopped at 20 Nov, its hourly bars and quote did not) | The missing session is built from the hourly bars and closes at the official close (`regularMarketPrice`); a notice says so. Weekly and monthly bars are rolled up from these daily bars, and the watchlist quotes on the same rule (the market's own price, against the last session before the market's date), so chart and watchlist agree |
| A chart too short for the risk forecast (fewer than 253 bars) | A notice: there is no cone, stop or exposure yet, how many bars it has and needs, and whether the daily chart has enough |
| The market is open but the last bar is old | A notice: the feed is behind |
| No volume (yields, some indices), no intraday bars for the profile, intrabars failing to load | A notice each |
| Settings applied, defaults restored, data refreshed | A toast |
| Yahoo refuses the key statistics or the statements | The last good copy from the store, with a notice saying from when |
| Yahoo unreachable on a symbol whose history the store keeps | The chart opens on the kept daily history, with a notice saying to when |
| Yahoo's batch quote unavailable for a symbol | That symbol is quoted from its daily bars, as before 1.9.0 |
| A chart in a layout whose symbol or interval has no data | That chart says why in its place; the others draw |
| The workspace repository unreachable | The disk copy carries on; the Workspace dialog shows the error, and the next edit tries again |

## Workspace and data store

Nothing you build on the chart starts cold. Drawings are kept **per symbol** (a line drawn on TCS is there the next time TCS
opens, on any interval), and the indicators, chart type, log scale, My list, folded watchlist sections, the chart layout and
alerts are kept too: first in the browser, at once, and then in the **workspace store** (`engine/store.py`), modelled on
Vyapti's archive:

- A workspace is one JSON document, `workspaces/<key>.json`, holding each key with the time it was written. Two copies merge
  key by key, the later write winning, so a phone and a desktop editing different symbols never lose each other's work, and
  nothing is ever replaced by an older copy.
- The key is made by the browser on its first visit. **Workspace** (the cloud in the toolbar) shows where it is kept and when it
  was saved, what it holds, and a link that opens it on another device; you can switch to another key, start a new
  workspace or export it as JSON. Anyone holding the key can open and change the workspace, so keep it as you would a password.
- Writes go to this server's disk at once (`ANUMAAN_STORE_DIR`, default `~/.anumaan`) and to a private GitHub repository in the
  background, a workspace at most once every 20 seconds however many edits: a burst of drawing is one commit. Every upload names
  the version it last saw; if the file moved (another server, another device), GitHub refuses, the two are merged and the merge
  goes up.
- A workspace goes to the repository only once it holds something worth keeping: a drawing, an indicator, a chart
  setting, an alert, My list, a layout of several charts. Until then (a passing visit: which watchlist sections were seen or
  folded, one chart) it stays on this server's disk, and the Workspace dialog says so.
- **Last good copies.** Yahoo rations key statistics and statements (it often answers 401 or 429). Each good answer is kept
  under `snapshots/`; when Yahoo refuses, Overview and Financials show the kept copy and say from when. A copy younger than a
  day (statistics) or three days (statements) is served as it is, without asking Yahoo, and asked for again in the background
  once it is an hour (a day) old; the Refresh button asks Yahoo directly.
- **Daily bars.** Each symbol's daily history is kept as `bars/1d/<ticker>.parquet` (Yahoo's own bars, without the
  sessions built from hourly bars, which are rebuilt every time). A cold start asks Yahoo only for the last month (three
  months, a year, as far as the copy is behind) and splices it on, after checking that the two agree where they overlap: a
  close that moved by more than 0.3% there (a split, an adjustment) fetches the whole history again. The repository copy
  is refreshed every five new sessions, or at once when the early history changed. If Yahoo cannot be reached, the chart
  opens on the kept history and says to when. Weekly and monthly bars are rolled up from these.

**Cold start.** Measured on RELIANCE · D, from a restarted server with the store on disk: the chart in about 2.5–3.5
seconds, the whole page in about 6 (it was 11–15 before 1.9.0). What went: the watchlist's 77 symbols are quoted 20 at a
time from Yahoo's batch quote (under a second, from 7–11 seconds of one or two requests a symbol); the statistics and
statements are served from the store or asked for while the chart is built; and the bars come from the store with one short
request.

To keep the store in the repository, add to the app's secrets (`.streamlit/secrets.toml`, or the Secrets box on Streamlit
Community Cloud) a fine-grained token for that repository only, with Contents read and write:

```toml
[storage]
github_repo = "thebullishvalue/anumaan-data"
github_token = "github_pat_..."
# path = ""        # a folder in the repository to keep everything under
# branch = "main"  # default: the repository's default branch
```

**Signing in.** Set a password and the terminal opens on a sign-in screen; nothing is looked up or read before it is right.
Put it in the same secrets, or in `ANUMAAN_PASSWORD` in the environment:

```toml
[auth]
password = "a long passphrase"
```

*Keep me signed in* lasts 30 days on that device; Sign out is at the foot of the Workspace dialog, and a new password signs
every device out. With none set, anyone who has the address can use the terminal, and the Workspace dialog says so.

Without the `[storage]` settings (or `ANUMAAN_STORE_REPO` and `ANUMAAN_STORE_TOKEN` in the environment) the store is this server's disk only, and
the Workspace dialog says so: on Streamlit Community Cloud a redeploy then starts empty, though each browser still keeps its own.

**Alerts.** The bell in the toolbar, a right-click on a chart (Add alert at that price), or Alert on a selected horizontal
line. An alert fires when the symbol's price crosses a level, from whichever side it is on now. Alerts are checked on every page
load and once a minute while the terminal is open. Five-minute bars since the alert was made are read too, so a cross that
happened while it was closed is reported when you open it, with its time. A crossing raises a toast, and a browser notification
if you allow it, and marks the alert fired, ready to arm again.

**Refresh** (the ↻ beside Settings) reloads bars and quotes from Yahoo; bars are otherwise kept 5 minutes. Quotes renew each minute by themselves, and with them the header, the watchlist, the browser tab's title and the chart's last candle; when a bar finishes, the next one comes by itself, but not while you draw, replay or have a menu or dialog open. Your zoom is kept through all of it. The symbol and
interval live in the address bar (`?symbol=GOLD&tf=W`), so a reload keeps your place and a link opens that chart.

## Chart tools

**Drawings.** Pick a tool on the rail, then click once for each point or press and drag. A trend line, ray, rectangle,
Fibonacci retracement or measure takes two points; a channel takes a third for its width; a horizontal line, ray, vertical
line or text takes one. A **long** or **short position** opens at the price you click with its stop at the forward cone's
stop (or 3% away when the cone is warming up) and its target at 2R; drag either edge to move it, and it shows the stop and
target as percentages and the ratio. Click a drawing to select it: drag a handle to reshape it or its body to move it, and
a bar over it sets the colour and width, edits a text, copies or deletes it. On a horizontal line or ray the bar also takes a
typed price and sets an alert there; on a Fibonacci it adds the 1.272, 1.618 and 2.618 extensions. A position's stop and target
stay on their own sides of the entry. The **magnet** snaps a point to the nearest bar's
open, high, low or close. Ctrl+Z undoes and Ctrl+Y redoes. Drawings are kept per symbol in your workspace, and stay at their dates and prices when the interval
changes.

**Indicators.** Overlays on the price: moving average (SMA, EMA, WMA or RMA, on any source), Bollinger Bands, Donchian and
Keltner channels, Supertrend and Parabolic SAR. In panes of their own below the Anumaan pane: RSI, MACD, Stochastic, ATR,
ADX with ±DI, On Balance Volume and CCI. Each opens with the defaults of Pine's built-in of the same name. Each has
a line in the legend with its values at the crosshair, and buttons to hide it, change its inputs and colour, or remove it.
The set is kept in your workspace and comes back on every symbol. Their last values follow the last price while the market is
open, and `tests/test_studies.py` holds each formula to an independent copy.

**Compare.** Up to four symbols drawn over the price, rebased to its close at the first bar in view, so the lines start
together and show relative performance; each one's change over the view is in the legend. Their bars are matched to this
chart's by date (by instant, intraday). Each chart of a layout has its own, kept with the layout; one without bars on an
interval stays in the list and says so. See `docs/LAYOUT.md`.

**Replay.** **Replay** in the strip, then click (or tap) a bar, or take a **Random bar**: the chart shows the bars up to it and nothing after, and
steps forward a bar at a time (▶| or Shift+→), or plays at 1 to 20 bars a second (▶ or Shift+↓). Everything drawn bar by
bar follows the replay bar: candles and volume, the Anumaan pane and its tapes, the landing band, stops, midline and
marks, the indicators and the compare lines; the status lines never show a bar after it. The script is causal, so this
is what it showed on that day, not a recalculation with hindsight. When the forward cone is on, it is drawn as it stood
on the replay bar, with that bar's stops. The volume profile, its levels and tags, the tapes' words and the table are the
last bar's, so they are hidden during a replay. **Buy**, **Sell** and **Flat** paper-trade at the replay bar's close:
each fill is marked on the chart, the open position has its price line and running return, and the bar keeps the count,
the trades won, the compounded return and what buying and holding made. Fills carry no costs. Once a trade is placed the replay only moves forward. ✕ ends it and returns
the chart to the last bar, closing an open trade at the replay bar; the crosshair button picks a new starting bar. A replay
and its trades survive a redraw and a change of interval, for the browser tab: on another interval it stands on the last bar
that had closed by then.

**Price scale.** Besides regular and logarithmic, the scale's menu offers **Percent** (from the first bar in view) and
**Indexed to 100**.

| Key | Does |
|---|---|
| Alt+T, Alt+H, Alt+J, Alt+V, Alt+F, Alt+Shift+R | Trend line, horizontal line, horizontal ray, vertical line, Fibonacci, rectangle |
| Shift + drag | Measure, with any tool |
| Escape | Cancel the drawing, or back to the cursor |
| Delete, Backspace | Remove the selected drawing |
| Ctrl+Z (Cmd+Z) | Undo |
| Alt+G | Range and go to a date |
| Shift+→, Shift+←, Shift+↓ | In a replay: forward a bar, back a bar, play or pause |
| Shift+F | Full screen |

On a phone the rail folds behind the pen at the left of the chart strip, and folds away again once a tool is picked, leaving the chart clear to draw on.

## Screens

It works on any screen, and every size is organised the same way, top to bottom: the mark and the market's state, the
instrument and its quote with the chart's notices, the toolbar, the chart, the watchlist, the Symbol box (tablet and phone), the bottom panel.

| | Desktop (over 1100px) | Tablet (641-1100px) | Phone (640px and under) |
|---|---|---|---|
| Chart layout | The charts in their grid, each column's charts splitting the frame's height | Charts stacked at full width, 520px each | Charts stacked, 460px each |
| Command bar | One line: mark, instrument, quote, details, market state | One line, as on a desktop: mark, instrument, quote, market state; the details move to the Symbol box | Two lines: mark and market state; symbol left, quote right |
| Toolbar | One line in three groups | Two lines: the symbol box and the intervals; pane and volume on the left, search, compare, My list, refresh, Settings and appearance on the right | Three lines: the symbol box with search, compare, layout, alerts, workspace, My list, refresh and Settings sharing the row evenly; the nine intervals across the width; pane, volume, appearance. Buttons as icons |
| Rail | The watchlist, beside the chart and exactly its height | Under the chart, panels at full width; the Symbol box in two columns, carrying the command bar's details (exchange, day range, 52-week range, volume, currency, as of) | Under the chart; the Symbol box in one column |
| Bottom panel | Side-by-side panels with computed, flush heights | Panels stacked at full width; headline cards in one even row, seven or more in rows of four | Panels stacked; headline cards two to a row; wide tables scroll sideways with a shadow at the edge and the first column pinned |

On a touch screen the toolbar's controls are 40px high instead of 32. Spacing is one rhythm per size: 12px between blocks on
a desktop or tablet, 10px on a phone, 8px between toolbar lines. Tested at 320 (iPhone SE, Galaxy S9+), 390, 768, 834,
1194, 1280, 1440 and 1920px wide, with no sideways scroll at any of them.

**Price scale.** As on TradingView: **A** and **L** sit in the corner under the price scale. **A** (auto) fits the scale to
the bars in view; dragging the scale turns it off, and A, a double-click on the scale or **Reset price scale** turns it back
on. **L** makes the scale logarithmic, so a move of the same percentage is the same height anywhere on the chart; the
volume profile, levels, cone and stops follow it. Log and Auto are both on by default; turning log off is remembered in
the browser. The scale's menu opens on a
right-click (desktop) or a long press on the price scale (touch): Reset price scale, Auto, Regular / Logarithmic, Reset chart
view. Alt+L toggles log, Alt+R resets the chart view.

**Search and keys.** Start typing anywhere and the search opens over the page. It also knows the intervals, tabs, drawing tools,
indicators and commands, and forgives one wrong letter: 2,663 NSE shares and 373 funds by symbol or
company (`tata st`), the watchlist, the intervals (`15`, `W`) and every command and tab by name (`layout`, `slate`, `audit`).
What it does not know, Yahoo's search finds. A plain name works in a link and in the compare, layout and alert forms too.

| Key | Does |
|---|---|
| A letter, a digit, `/` | Search |
| The browser's Back and Forward | The chart before, the chart after |
| Alt+↓, Alt+↑ | The next, the previous row of the watchlist |
| Alt+L, Alt+R, Alt+G | Logarithmic scale, reset the view, go to a date |
| `?` | Every key, the drawing tools' and the replay's included |

What is listed is asked of the exchanges every day while the terminal runs (`engine/listed.py`), behind the page: NSE's shares, funds, index members and
futures lots; BSE's shares, funds, numbers and indices from its daily files; and which of BSE's letters are another company's in the United States. The same
share on both exchanges is known by its ISIN. An exchange that does not answer leaves the last copy. Until the first answer the terminal reads NSE's
list from a file here (`ui/static/bridge/symbols.json`), which GitHub renews every Saturday morning (`.github/workflows/symbols.yml`);
`python scripts/update_symbols.py` does the same by hand.

**NSE and BSE.** A plain name is NSE's where NSE lists it; `BSE:TCS`, `TCS.BO` or BSE's number (`500325`) is BSE's. A share on BSE alone (`NSDL`) needs no prefix.
BSE's indices (`BANKEX`) open where Yahoo has them, or from Kite. Yahoo keeps little daily history for many large shares on BSE: the chart says so and
offers NSE's. With Kite, BSE's history is whole.

**Memory.** Folded watchlist sections are remembered
in the browser. A tab that fails to draw says so in its place while the others draw; if the script itself fails on a chart,
the terminal steps back to D, else to the last symbol that ran, and says why.

## How faithful it is

**The engine** (`engine/anumaan.py`) ports sections 1 to 6b of the script in its own order, with Pine's semantics where they decide
a value: `ta.ema` seeded on the first value, `ta.rma` seeded on an SMA, `ta.percentrank` returning na if its window holds one,
`ta.sma` skipping na, comparisons with na false. On six instruments it matches the research reference (`research/anumaan.py`) to
floating-point error on every series. The one exception is the cone widths, which differ by 3e-9. The script starts them from
Acklam's inverse normal, and the port follows the script.

**The volume profile** (`engine/profile.py`) ports section 7: sessions, ATR rows frozen at the session's first bar, the intrabar
spread, POC, value-area walk, prior session, naked POCs, VWAP, Initial Balance, row aggregation, HVN / LVN, and tag collision.

**The table and the tapes' words** (`engine/table.py`) use the script's own text and number formats.

What cannot be identical is the **data**. TradingView's feed is not Yahoo's:

- **Intraday history.** Yahoo serves 1m bars for 7 days, 2m to 30m for 60 days and 1h for 730 days. Daily and longer go back as
  far as Yahoo has them. The script runs on the last 5,000 bars either way.
- **Intrabar timeframes.** The script asks for about sixteen intrabars per chart bar. Where Yahoo has no such interval the terminal
  uses the nearest finer one: 2m for the script's 3, and 5m for its 10. It builds 2h and 4h by resampling 1h. Bars older than the
  intrabar history are spread over their range, as the script does where intrabar data does not reach.
- **Volume.** Yahoo reports no intraday volume for some symbols (indices) whose daily bars carry it. There, the profile shares each
  bar's own volume evenly over its intrabars, and the page says so.
- **Sessions.** A session is the exchange's calendar day on intraday charts, the week on daily, and the month above. Futures
  sessions that open the evening before (CME's 6pm) therefore split where the calendar does, not where the exchange does.
- **Min tick** is Yahoo's price hint.

The port has not been compared bar for bar against TradingView's own output: no Pine runtime is available here. On any chart, the
table's eight rows and the Data Window can be checked against the script's table and data window in TradingView.

## Built on

- **Design system.** The Pragyam family's: `ui/theme.css` is the stylesheet every member shares, with its fidelity block, and
  `ui/terminal.css` is the terminal's own layout on the same tokens. It uses the Graphite and Paper tokens, Inter and
  JetBrains Mono, and Streamlit pinned to exactly 1.52.2 (see `requirements.txt`). Numbers read as in every member: tabular,
  right-aligned, signed changes with a typographic minus (−2.71).
- **Console.** The family's (`logger_config.py`), byte for byte.
- **Charts.** [TradingView Lightweight Charts™](https://www.tradingview.com/) 5.2.1, Apache-2.0, vendored in `ui/static` with its
  licence and notice. The licence's link to tradingview.com is in the page footer. Anumaan's drawings that the library has no series for, such
  as profile rows, level lines and tags, the cone and the tapes' labels, are custom primitives positioned in bar indices and
  prices, as the script positions them.
- **Data.** Yahoo Finance via `yfinance`, delayed.
- **Watchlist.** A two-way Streamlit component in plain JavaScript (`ui/static/watchlist`), with no build step. The list
  lives in `engine/data.py` (`WATCHLIST`) as TradingView names mapped to Yahoo tickers:

  | Section | TradingView | Yahoo | Note |
  |---|---|---|---|
  | India | NIFTY, SENSEX, BANKNIFTY | `^NSEI`, `^BSESN`, `^NSEBANK` | |
  | | CNXMIDCAP, CNXSMALLCAP, NIFTY_MICROCAP250 | `NIFTY_MIDCAP_100.NS`, `^CNXSC`, `NIFTY_MICROCAP250.NS` | Yahoo keeps one daily bar; D, W and M are built from the hourly bars (from Dec 2023), whose closes match Yahoo's daily closes |
  | | NSE's funds | `NIFTYBEES.NS` and the rest | Yahoo drops whole sessions and prints a close that never traded now and then; those are built from the hourly bars, and the page says which |
  | | Any | | A run of one to three daily bars on another scale (1.8 times or more, and straight back) is left out, and the page says which |
  | | INDIAVIX, USDINR | `^INDIAVIX`, `INR=X` | |
  | Sectors | CNXIT, CNXFINANCE, CNXAUTO, CNXPHARMA, CNXFMCG, CNXMETAL, CNXENERGY, CNXREALTY, CNXPSUBANK, CNXINFRA, CNXMEDIA | `^CNXIT`, `NIFTY_FIN_SERVICE.NS`, `^CNXAUTO` … `^CNXMEDIA` | Nifty's sector indices |
  | United States | ES1!, US10Y, DXY | `ES=F`, `^TNX`, `DX-Y.NYB` | |
  | | SPX, NDX, DJI, VIX | `^GSPC`, `^NDX`, `^DJI`, `^VIX` | |
  | World | NI225, HSI, UKX, DAX | `^N225`, `^HSI`, `^FTSE`, `^GDAXI` | |
  | Commodities | CT2!, USOIL, UKOIL | `CT=F`, `CL=F`, `BZ=F` | |
  | | GOLD, SILVER | `GC=F`, `SI=F` | COMEX front-month futures stand in for spot, which Yahoo does not carry |
  | | NATURALGAS, COPPER, PLATINUM | `NG=F`, `HG=F`, `PL=F` | |
  | Forex | EURUSD, GBPUSD, USDJPY, EURINR | `EURUSD=X`, `GBPUSD=X`, `USDJPY=X`, `EURINR=X` | |
  | Crypto | BTCUSD, ETHUSD, SOLUSD, XRPUSD | `BTC-USD`, `ETH-USD`, `SOL-USD`, `XRP-USD` | |
  | ETFs | AUTOIETF … MON100, thirty | `AUTOIETF.NS` … `MON100.NS` | The ETFs of Samhita's `Summary Report.xlsx`, in its order, by their NSE symbols |

  Not on Yahoo, so not in the list: NIFTY1! (GIFT Nifty) and the MCX contracts GOLD1! and SILVER1!. Sectors, World and Forex
  open folded the first time a browser sees them. **My list** is kept in the workspace, and every open tab shows the same one; symbol search (`engine/data.py`,
  `search`) uses Yahoo's search, and the Overview's statistics its quote summary, falling back to the few figures Yahoo
  always serves when it refuses the rest.
- **Bad prints.** Yahoo has the odd zero open, high or low (CT=F, the week of 25 May 2020, has a low of 0). Its log is minus
  infinity and would end the risk forecast for good, so a zero price is read as missing when the bars are cleaned.

The terminal is laid out like a trading terminal but carries none of TradingView's branding: its name, logo and trademarks are
TradingView's own. The chart library's attribution, in the footer, is the one exception, and its licence requires it.

## Files

| File | What it is |
|---|---|
| `app.py` | The page: command bar, toolbar, chart and rail, bottom panel, footer, and the run's trace and progress card |
| `logger_config.py` | The family console |
| `engine/anumaan.py` | The script's engine, sections 1 to 6b, and its alerts |
| `engine/profile.py` | Section 7, the volume profile |
| `engine/table.py` | Section 9, the table, and the tapes' words |
| `engine/palette.py` | The script's palette and transparency ladder |
| `engine/data.py` | Timeframes, symbols, Yahoo bars and intrabars |
| `engine/kite.py` | Kite's instruments, candles, quotes and ticks, through Kite CLI |
| `ui/live.py`, `ui/static/bridge/live.js` | The live line: each trade from the terminal to the page |
| `scripts/kite_check.py` | Whether Kite works on this computer |
| `ui/chart.py`, `ui/static/chart.js` | The chart payload and its renderer |
| `ui/static/tools.js` | The drawing rail and the drawings |
| `ui/static/studies.js` | The chart strip: chart types, indicators, ranges, go to, snapshot, full screen, and compare |
| `ui/static/replay.js` | Bar replay and its paper trades |
| `ui/desk.py` | The security's tabs: Financials, Risk, News, Data |
| `engine/store.py` | The workspace store, last good copies and kept daily bars: disk first, a private GitHub repository behind it |
| `ui/static/bridge/index.html` | The bridge: the browser's workspace to the store and back, and the charts' requests to the page |
| `ui/static/bridge/palette.js`, `symbols.json` | The search, the commands and the keys; NSE's shares and funds |
| `scripts/update_symbols.py` | Renews `symbols.json` and `engine/lots.json` from NSE's own lists |
| `engine/evidence.py` | The tests behind Audit, Signals and Reach a price: interval score, the exposure against the same size held, what followed a signal |
| `ui/static/watchlist/index.html` | The watchlist |
| `tests/test_data.py`, `tests/test_app.py` | Names to tickers, official closes; when the page gives way to the next chart |
| `tests/test_store.py` | The store's tests: merges, conflicts, an unreachable repository, snapshots, kept bars and the splice, batch quotes (`pytest terminal/tests`) |
| `ui/auth.py`, `tests/test_auth.py` | The password in front of the terminal, and its tests |
| `ui/inputs.py` | The settings, read from `anumaan.pine` |
| `ui/panels.py` | The bottom panel |
| `ui/theme.css`, `ui/theme.py`, `ui/terminal.css`, `ui/components.py` | The design system, the progress card, and the terminal's layout |

To deploy on Streamlit Community Cloud, set the main file to `terminal/app.py`. Its `requirements.txt` sits beside it, and the
theme config is in `.streamlit/` at the repository root.
