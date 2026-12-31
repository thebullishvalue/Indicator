# Changelog

All notable changes to **Anumaan** are documented in this file.

The format is based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

Two things are versioned here, and each entry says which: the **terminal** (1.x), and the **script**,
`anumaan.pine` (2.x; named Kasauti through 2.3, Pragyam through 2.6, and briefly Pramana). Anumaan shares its
interface with the Pragyam family: one stylesheet, one set of components, one console, one way a panel, a table,
a chart or a number looks.

---

## [Terminal 1.38.2] — 2026-12-31
### Fixed
- **The watchlist went down with "Cannot convert tz-naive Timestamp",** a fault of 1.38.1. Yahoo's market time comes as a timestamp or as bare seconds, by the version of
  yfinance; it is now read into one form where it comes in. The repairs of an index's missing last session, which skipped themselves on the second form, now run on both.
- **One symbol that cannot be read** is left without a quote; it no longer takes the others with it.

---

## [Terminal 1.38.1] — 2026-12-31
### Fixed
- **One request to Kite that timed out took the header down,** though the bars it needed were already here. A top-up that fails now leaves the bars that are here on the
  screen and is asked for again; a connection that does not open is tried once more; and the day range and 52-week range show — until they can be had. The log says which.
- **A timed-out request for a continuous contract is no longer read as "no joined history"** and answered with one contract's own.
- **Yahoo's futures in the watchlist** take the market's own price when a new session has no daily bar yet. They showed the last session's when Yahoo had no hourly bars
  either, as on 31 Dec 2026, with a "possibly delisted" line in the log for each.

---

## [Terminal 1.38.0 · Script 2.11] — 2026-12-31
### Added
- **The stronger state goes faint while risk is stressed,** in `anumaan.pine` and in the terminal. It is the one warning that held:
  on NSE ranks 501-1000 a stronger state was followed by +0.3% in 21 sessions with risk stressed and by +1.2% to +1.8% without. On the 500 most liquid the difference was small.
### Fixed
- **Each tape's word stands at its own tape's height,** in the script and in the terminal. They were blocks of two or three lines centred between two tapes, so the
  stronger / weaker line pushed the others off theirs, and a taller or shorter pane did too.
### Studied
- **The rail, from scratch** (`research/rail`): eight readings, the pane's five with SMA 50, SMA 200 and VWAP, with jobs from the literature. Seven scores and an
  earlier start; none beat the trend tape alone on shares not used to choose. The rule stays. It starts late, and says so in its tooltip; its age is no warning.
- No engine number changed. Still 62 of TradingView's 64 plot counts. The switch still starts off.

---

## [Terminal 1.37.0 · Script 2.10] — 2026-12-31
### Added
- **A stronger / weaker signal, off by default,** in `anumaan.pine` and in the terminal: Settings › Display › Stronger / weaker signal. A thin rail
  under the trend tape, green or red, stands for as long as the state lasts, and the tape's tag says for how many bars. Nothing of it is on the
  candles: it is a state, not an entry. Two alerts come with it. No engine number changed.
- **It is the trend tape as a state,** because that is what the study of all five readings found (`research/signal`): the other four added
  nothing dependable. It is against the market, not a forecast that price will rise or fall.
- **It is off because it missed the bar set beforehand.** Weaker held on both later samples; stronger held on the NSE's 500 most liquid shares and
  not on smaller ones. On 109 other markets neither side showed anything.

### Changed
- **The script uses 62 of TradingView's 64 plot counts.** A changing colour counts as one more on every plot, so 2.9 was at 64 with no room left. The
  midline's cross marks (off by default) are labels now, the last few hundred of them, and a test keeps the count.

## [Terminal 1.36.0 · Script 2.9] — 2026-12-31
### Added
- **SMA 50 and SMA 200 on the price chart,** in `anumaan.pine` and in the terminal, each with a switch in Settings › Display and its value in the
  chart's legend. They are the averages of this chart's own bars. No engine number changed: the cone, tapes and exposure do not read them.
- **Teal is theirs alone:** bright and thin for the 50, deep and thicker for the 200, in both looks. Green, red, gold, amber, blue, rose and
  violet keep the meanings they had.

## [Terminal 1.35.0] — 2026-12-31
### Added
- **BSE's own shares and funds are in the search,** marked BSE: some 2,300 that NSE does not list (NSDL, NSE itself). A share on both exchanges
  opens on NSE, and its BSE row stands under it. Letters that are another company's in the United States (META) show both.
- **BSE's numbers work:** 500325 is Reliance, on BSE or NSE.
- **BSE's indices open without Kite,** Bankex among them, where Yahoo has them. BANKEX1! and SENSEX1! find their futures on Kite.
- **What the exchanges list is asked for every day while the terminal runs,** from NSE's, BSE's and Nasdaq's own files (engine/listed.py): a new
  listing, a new name, a new futures lot come by themselves. The page never waits for it, and an exchange that does not answer
  leaves the last copy. The lists in the repository serve until the first answer.

### Changed
- **The note on a BSE share with little daily history at Yahoo** says that NSE's has more, and opens it at a press.

### Fixed
- **A company is told apart by its ISIN.** BSE:KALYANI carried the name of another company, NSE's KALYANI.

## [Terminal 1.34.1] — 2026-12-31
### Fixed
- **The calendar's empty squares are empty again.** The days before the 1st and after the month's last were each drawn in a
  blue box, from 29 December. Only the highlighted day has a ring now.

## [Terminal 1.34.0] — 2026-12-30
### Changed
- **The app opens in Slate.** It is the default in every app of the family, first on the switch, and what the browser draws before the page.
  Paper is one press away and stays chosen in the browser that chose it.
- **The look an earlier version kept is not used.** The old default was written down for everyone, chosen or not, and
  would have hidden the new one. Whoever wants Paper chooses it once more.

### Fixed
- **A number box's − and + are seen in both looks when they are off,** at the end of the box's range. They took their
  colour from the browser's own theme and were lost on the look that theme is not. A heatmap's ticks and
  the loading ring took theirs there too.

## [Terminal 1.33.3] — 2026-12-30
A second pass over 1.33.2.
### Fixed
- **The Anumaan reading in the chart's legend agrees with the tabs again.** 1.33.2 rounded it twice, which put it a hundredth off in one bar of twenty. It was one in two
  hundred before that, and is none now.
### Changed
- **The Risk tab opens in 0.4 s the first time**, from 1.6 with Kite: the index it measures against is asked for quietly beforehand.
- The Board starts on its charts while the quotes are still coming, not after them.

## [Terminal 1.33.2] — 2026-12-30
Performance: what a click costs the server and the line.
### Changed
- **A chart already seen comes back sooner**: 0.60 s from 0.79 on a 10 Mbit/s line, 0.43 s from 0.53 with no line between.
- **The server works a third as long at each click**, about 100 ms from 290, so it has more to spare when several people use it. The bars inside the bars, which the
  volume profile reads, are one table; they were thousands of small ones, copied out of the cache at every click.
- **A chart is about 35-40% lighter to send**: prices and lines travel as their steps from bar to bar, and come back exactly as they were. Compared lines are packed too.
- The Overview's CCI is worked out for the bar it shows, not for every bar; the quotes are looked up once for the watchlist, not once a row.

## [Terminal 1.33.1] — 2026-12-30
A second pass over 1.33.0.
### Fixed
- **A window leaves at its button**: after Apply in Chart layout or Settings, or a pick on the Board, the window stood over the charts until the last of them was
  loaded, 1 to 4 s, and the search did not open meanwhile. It is out of sight in 0.3 s.
- **A note closes** when you click the chart or the list, press Escape or open another symbol. It stayed over the page with the text of the symbol before.
- **A page kept in Slate opens in Slate.** The terminal was drawn light and turned dark a moment later. The browser remembers the last look, in a cookie
  of its own. Streamlit's own empty page, before the terminal's first answer, is still light (0.3 s).
- **On a phone the header has one height**: the note is beside the name and the market's state beside the price. Everything below moved by 42 px between a symbol with
  a note and one without, and by 62 px at a long formula. A tablet's header keeps its height at a long formula too.
- On a phone in Slate, pulling the page past its edge showed a light strip.

## [Terminal 1.33.0] — 2026-12-29
How the page moves: from one look, one symbol and one formula to the next.
### Fixed
- **The page froze for good** a few seconds after a long formula was opened. Two copies of the watchlist, the old and the new, each put the tab's title back whenever the other
  changed it, without end.
- The page's styles were taken off for a moment at some clicks, and everything dropped by 80 px and came back.
- The chart, the watchlist and the tabs were built anew whenever a note above the chart came or went.
- The chart paled at once at every click and came back half a second later.
- A symbol opened after giving up a long formula waited behind that formula's requests to Kite: 3.5 s, from 9.9 s.
### Added
- **A long formula says how far it is**: "Adding up 30 symbols, 12 of 30 in", with **Cancel**, which brings the last chart back.
- A formula that cannot be opened names the symbol without prices.
### Changed
- **Paper and Slate change at the click**, the page, the charts and the lists in one frame, on every layout. The charts in their own colours fade in when they are ready.
- **A click is answered sooner**: Streamlit cleared the whole server's memory after each run, 0.2 s in which live prices stood still too. Python now does it as it needs to.
- A new chart fades in over the old one. The old one pales only when the wait is longer than half a second, and the bar at the top goes when the chart is there.
- **Thirty symbols from Yahoo open in about 3 s**, from 8 to 9. With Kite the chart still takes the 10 s its limit asks, and the tabs under it are done after 20 s, from 31.
- What there is to know of a chart's data is one word in the header, **1 note** or **1 warning**; a click opens it. The header has one height for every symbol.

## [Terminal 1.32.0] — 2026-12-29
Building a formula, and finding one contract of a future.
### Added
- **A formula can be built by clicking.** Each row of the search has a **+** (or `Tab`) that puts its symbol in the box and keeps the search open, and the signs
  `+ − × ÷ ( )` stand under the box. Each symbol in the formula is a chip to change or take out. The Symbol search window has the **+** too.
- On a formula's chart the search holds that formula, ready to be changed. A sign in an empty box starts from the open chart. `Esc` keeps an unfinished formula.
- **A contract is found by its name and month**: `crude oil mini feb`, `GOLDM apr`, `nifty jan 27`, inside a formula too. The search lists a future's contracts.
### Changed
- **Up to thirty symbols in a formula**, from ten. Each then makes fewer requests to Kite: thirty open in about 11 s the first time. The 52-week range of more than six follows after the chart.
- A formula of contracts is named in words, "Crude Oil Mini Feb 2027 − Crude Oil Mini Apr 2027", and a long name takes two lines, not the page.
### Fixed
- A contract's name without its exchange (`CRUDEOILM27FEBFUT`) found nothing.
- The bars of a long formula were asked for twice, because the first were old by the time the last had come.

## [Terminal 1.31.0] — 2026-12-29
Arithmetic of symbols, and a second look at 1.30.0.
### Added
- **A formula is a symbol**: `GOLDM + SILVERM - CRUDEOILM`, `GOLD / SILVER`, `NIFTY1! - NIFTY`, `GOLD * USDINR`, with `+ - * /`, brackets, numbers and up to ten symbols.
  It opens as a chart on every interval and works in Compare, My list, the Board, alerts, layouts, links and replay. With Kite it is live.
- Its bars are worked out from finer bars of each symbol, as TradingView does for spreads.
- The search helps to write one: it offers symbols for the last place, and says what is wrong with one it cannot read.
- The Overview shows what each symbol did to the formula since the previous close.
- Prices below zero: a plain scale, signed changes, and no reading where percent has no meaning.
### Fixed
- **A second tab opened as the server started did not wait for Kite**, and an MCX chart in it fell back to NIFTY.
- The check on Kite every five minutes could hold a click up for as long as it took, six seconds at most. It goes on beside the page.
- Clicking a symbol the pointer rested on could wait behind that early request, 4.9 s at worst in a test with others asking; now 1.7 s.
- A request that failed was made twice, so a time-out was waited for twice.
- Drawings on a future (`GOLD1!`) were not kept in the workspace: its name was refused for the `!`.

## [Terminal 1.30.0] — 2026-12-29
Speed: every click, with Kite and without it.
### Changed
- **A symbol, an interval or a theme changes in about a second**, a third to two thirds quicker than before. A symbol not seen before takes about a second and a half.
- **The old chart stays until the new one has painted.** It goes quiet at the click. There was a blank box in its place for most of a second.
- **A tab of the desk is drawn when it is opened**, or as the pointer rests on its name. All nine used to be drawn at every change of symbol, eight of them out of sight,
  which took longer than the chart. Changing something inside a tab draws that tab again and not the page.
- **Fewer requests to Kite.** As many days as the chart needs and no more, by each market's hours; a longer history adds what is missing to the one kept. A daily chart's
  profile took 5.6 s of hourly candles and takes 0.1 s.
- A change of theme reaches the page and the watchlist together.
### Added
- With Kite, **the bars are asked for as the pointer rests** on a symbol in the watchlist or on an interval. Such a request gives way to every one somebody waits for.
### Fixed
- One rule in the page's styles had the browser read all of them again at every change on the page, 24 ms each time. It is now 0.1 ms.
- Longer histories from Kite had a hole at each join of two requests: the bars after the present time of day, on that one day.
- A slow symbol no longer holds up the one clicked after it.

## [Terminal 1.29.3] — 2026-12-29
A fourth look at the live prices, where Kite is connected.
### Fixed
- **Futures and options on shares and indices are live to 15:45.** The exchanges moved their close to 15:40 on 3 August 2026 and to 15:45 on 7 December; the terminal
  stopped them at 15:30. An index contract still ends at 15:30 on the day it expires.
- **An alert rings on the trade that reached it.** The page looked a moment later, and a price that had gone back by then was missed, for good if it was within the five
  minutes the alert was made in.
- MCX's farm contracts close at 21:00 (cotton, kapas) or 17:00 (the others), not with gold.
- "Live" is not shown in a replay.
### Added
- **"Closing auction"** stands where "Market open" does, from 15:30 to 15:45, for a share with futures. The auction sets the day's closing price: the daily candle and
  the price at the top take it. An intraday chart ends with the last trade before it, unless Kite's own candles have it.

## [Terminal 1.29.2] — 2026-12-29
A third look at the live prices, where Kite is connected.
### Fixed
- **The price at the top of the page is always the named symbol's.** For a moment after a click on another symbol, the old name stood over the new one's price.
- **The volume of the bar being made** could stay too high until the next reading, or count a day twice when an older trade came late.
- **"Live" goes when the prices stop.** With the internet down it stayed on. It goes when nothing has come for 90 seconds.
- A computer that wakes, or a phone taken out again, connects at once instead of after a wait of up to half a minute.
### Added
- **The quick search finds India's futures.** `goldm` gave COMEX gold and a fund. `MCX:` lists all of MCX's, each with its next two contracts.
- **News under a future,** on what it is a future of: COMEX gold, the index, the share. The tab says whose they are. It was always empty.

## [Terminal 1.29.1] — 2026-12-29
A second look at the live prices of 1.29.0. All of this is where Kite is connected.
### Fixed
- **The view stays put.** Each new bar pushed the chart one bar to the left, and a view scrolled back slid by one: 60 bars in an hour of the 1-minute chart.
- **A compared symbol Kite does not have** stood still on a live chart, and any compared line was flat over the time the line was down. They come with each reading.
- **Where the live line cannot reach the page** (a firewall, a phone), the chart follows the quotes each minute as it did before. It stood still.
- **The Board opens in seconds.** It asked Kite for twenty years of every symbol, about two seconds each. Shares and indices are read on Yahoo's history at Kite's price.
- **The bar being made keeps its high and low** when Kite's history is some seconds behind the trades.
- **No daily bar before the market opens,** made of yesterday's prices.
- A week's and a month's volume goes on counting on the next day. The time left in a day's last bar runs to the close. The price at the top of the page no longer steps
  back for a moment each minute. "Live" is not shown for a last trade that is hours old. The volume profile moves in the contract's own steps.
- A stream that keeps ending is tried again after longer and longer waits, up to a minute, instead of every two seconds.
- On the day a futures contract expires, a terminal left open goes on to the next one.

## [Terminal 1.29.0] — 2026-12-29
### Added
- **Live prices from Zerodha's Kite, trade by trade.** Where the terminal runs on your own computer beside a signed-in
  [Kite CLI](https://github.com/zerodha/kite-cli), NSE and BSE shares and indices come from Kite. The open candle moves with every trade, the
  next one opens by itself, and the volume, the indicators, compared symbols, the watchlist, the command bar and the browser tab move with it.
  The time left in the bar stands under the price. The script reads the new bars two seconds after each bar opens and every half minute, in the same chart.
- **MCX and NSE futures.** GOLD1!, SILVER1!, CRUDEOIL1!, NATURALGAS1!, COPPER1!, NIFTY1!, BANKNIFTY1! and the rest: the nearest contract, with the
  expired ones joined behind it on daily bars. Single contracts and options open by name (`MCX:GOLD27FEBFUT`). The watchlist has a Futures section while Kite is connected.
- **An alert is checked on the trade that reaches it,** not at the next minute.
- `scripts/kite_check.py` says whether Kite works on this computer.
### Changed
- **The panes under the chart have their own figures.** They used the price's decimals, so a pane read "−0" under a price in whole rupees.
### Unchanged
- Without Kite CLI, as on Streamlit Cloud, prices are Yahoo's as before. Kite's prices stay on the computer: they are never written to the store.

## [Terminal 1.28.0] — 2026-12-29
### Changed
- **Nothing is washed out while it works.** A slow press faded the page to a third and back. It stays as it is; work past half a second
  is said by one still line at the top edge.
- **The first picture is light.** The app opened white, then black, then light.
- **Less is sent.** The stylesheet goes without its notes, near half of it.
### Fixed
- **A number being typed is not covered** by "Press Enter to submit form".

## [Terminal 1.27.0] — 2026-12-28
### Changed
- **Every note stands in a box.** The desk tabs, Settings, Search, Compare, Alerts, Layout, Workspace, the Board and the sign-in page had
  lines on the bare page.
- **The (i) on a panel opens under a finger.** It showed only under a mouse, so on an iPad or a phone the explanations could not be read.
- **Every input says what it is for,** eleven of which did not, and so do the cards of Financials, Risk and Overview.
- **Plainer words.** The "dial" is the exposure everywhere; "here" is "on record"; levels have their names beside their short forms; costs are
  percentages, not bp; "Term structure" is "Ranges by horizon"; Settings' button is Apply.
- **The exposure card shows its sum,** and says when an earlier figure is still held: risk × trend did not always make the number above it.
- **Exposure against buy and hold is drawn as growth of 1 (1×, 2×, 5×).** It was in log points under a % sign: +150% stood for +348%.
- **Dates on the Data and Signals tabs read 28 Dec 2026,** and Data says that it lists the latest 120 bars.
### Fixed
- **A program's error is no longer printed on the page.** A chart, a tab or a save that fails says so in plain words; the error goes to the log.
- **No return on equity, or debt to equity, on negative equity.** A profit there read as a loss of 97%.
- **Large rupee figures fit their card:** 10.57 L Cr, where 1,057,219 Cr was cut off. The tables keep the full figure.
- **A weekly or monthly chart with too few bars points to the daily one only when that has enough.** The number of bars needed is 253, not 262.
- **The Board shows all its columns.** The last was cut at the window's edge.

---

## [Terminal 1.26.2] — 2026-12-28
### Fixed
- **The note behind the small ? on a card is whole.** On a phone the left card's note could run off the page. A note
  is now a little wider than its card, wherever the card stands.

---

## [Terminal 1.26.1] — 2026-12-28
### Fixed
- **The log keeps to those who use the app.** Streamlit runs the app by itself every few minutes to see that it works, and
  each time read as a new visitor. The check is now said once, under the session `self`, and again only when its answer
  changes. Nor is its run traced: that took 45 lines each time.

---

## [Terminal 1.26.0] — 2026-12-28
### Added
- **The terminal says what was done with the app**, one line for each thing, always in the same columns: time, session, page,
  event, result, time taken, facts. Visits, runs, prices and how they were got, saves of the workspace, sign-ins, downloads
  and failures. A click that changes nothing adds no line, and nothing private is written: a workspace's key is a password,
  and is cut out.
### Fixed
- **A refresh no longer asks for the password again.** Without *Keep me signed in*, only this one connection was remembered:
  a refresh, a lost connection or an update signed you out. You now stay signed in until the browser is closed, or for half a
  day without use.
- **With *Keep me signed in*, Safari keeps it for the thirty days.** It drops after a week what a page's script wrote, so it
  is written again, to the same day, each time you come back. Signing out in one tab is not undone by another.
- **An update no longer breaks a page that is open.** Streamlit dropped the app's code file by file while pages were still
  reading it, and a page could fail with a KeyError. Changed code is now read all at once, one page at a time.

---

## [Terminal 1.25.1] — 2026-12-27
### Fixed
- **Plan: on an upright iPad mini the five headline cards stand three over two.** In one row the trailing stop broke in two: "23,708.2 / 2".
- **Symbol search on a phone**: a result's exchange and kind stand under its name. The next result was drawn over them, and a long name ran out.
- Signals: the last column fits a computer's width. On the chart, "1 above 1 below" is said with arrows where a phone has no room for the words.
- Settings: "Believable edge (σ)" had a capital Σ, which is a sum.
- A date or a figure is not split at the end of a line.
- The upload box is as tall as its words, which had run out of it.

---

## [Terminal 1.25.0] — 2026-12-27
### Fixed
- **An iPhone or iPad no longer enlarges the page when a field is touched.** Safari does so for type under 16px, so under a
  finger every field is 16px. A computer keeps 14px.
- **A choice tapped again stays chosen**: Quarterly in Financials, a list on the Board, a kind in the search. Each had gone back
  to the first, with none marked.
- "Press Enter to submit" no longer lies over the eye that shows the password.
- On a tablet a message's title stands over its words, not beside them.

## [Terminal 1.24.1] — 2026-12-27
### Fixed
- **Turning an iPad in Chrome.** The page could keep the width and height of the way it was held, with the rest of the
  screen blank, also when its tab was in the background at the turn. It now takes the window's own size in one step.
- An address ending in `?turncheck` shows a small box with the sizes the device reports, for checking this on a real one.

## [Terminal 1.24.0] — 2026-12-27
### Added
- **A sign-in screen: the name, one password, and nothing else**, as in Nivesa. No symbol is looked up and no workspace is
  read before the password is right. Set it as `[auth] password` in the app's secrets, or `ANUMAAN_PASSWORD`.
- *Keep me signed in* lasts 30 days on that device. After three wrong passwords each further try waits longer.
- **Sign out**, at the foot of the Workspace dialog. With no password set the terminal opens as before, and that dialog
  says that anyone with the address can use it.
- A link to a chart, or to a workspace, still opens it after signing in.

## [Terminal 1.23.3] — 2026-12-27
### Fixed
- **Section titles are drawn at the weight they were made for.** They asked for 650, which was not loaded, and came out as 700.
- **₹, ▲ ▼, ≈, → and the name in Devanagari look the same on every device**, on the page and in tables. Neither face's usual files have them, so each device drew its own.
- The watchlist, the board and the chart's buttons load the weights they use.
- **The family skill** checks both: every weight is loaded, and every sign has a face.

## [Terminal 1.23.2] — 2026-12-27
### Fixed
- An error or a warning has no coloured edge, like the other messages. Four kinds had kept theirs.
- A chosen item in a list shows its whole name where there is room, and a message stands level in its box.
- **The family skill** has what Samhita's pass taught.

## [Terminal 1.23.1] — 2026-12-27 — *A second look*
### Changed
- The horizons table says how it compares with the plain range under "Vs plain", in a word's width.
- Words on the chart are in ink: in their level's own colour some read at 3 to 4:1. The tint and the line keep the colour.
- **The family skill** has what this pass taught.

### Fixed
- On a phone, the first word of a short pane no longer runs into the pane's title, and a table is as tall as its rows.
- A line never starts with a dot.
- The sub-headings and the upload box in the dialogs are in the app's own type; they had fallen back to Streamlit's.
- On a phone, the example in Compare fits its box.

---

## [Terminal 1.23.0] — 2026-12-27 — *Clear Sight*
### Changed
- **Easier to read, in both appearances.** Text stands at 7:1 or more against what it sits on (it was 4.5:1).
  Nothing is set under 12px: labels are 12, figures and tables 14, explanations 16. Pages are a little longer
  for it.
- **Cards you can see the edge of.** They stand clearly off the page in Slate and in Paper.
- **Four colours that mean something:** green up, red down, amber caution, blue for the app itself. A
  direction is never colour alone: the figure carries its sign or arrow as well.
- **The header is in order at every width.** What it is, its value and its status stand in one band, the facts
  in a row of cells under it. On a wide desk all of it is one line. The parts used to drop wherever the room
  ran out.
- Rises and falls are written in the page's own green and red. The candles keep TradingView's.
- **The family skill** has these rules, and a check for each fault found by eye.

### Fixed
- On an upright tablet Paper and Slate stay on the controls' line, and on phones too; they had dropped to a
  line of their own.
- On the narrowest phones the symbol box had 20px. It now shares its line with Paper and Slate.
- Seasonality's figures read at every depth of colour.

---

## [Terminal 1.22.0] — 2026-12-26 — *The line people have*
A sixth audit: a phone's slow line between the reader and the server, then no line at all, then a server that restarts. Principles and
measurements are in [docs/VISION.md](docs/VISION.md).
### Added
- **A bar at the foot of a phone's screen**: Search, Chart, Watchlist, Analysis. A share tapped in the watchlist brings its chart into view.
- A plain line when you are offline or the server is not answering. The page stays as it was and picks up by itself.
### Changed
- **On a slow line the next share takes 2 to 3 seconds, not 12**, and the first page half as long as it did. The chart's program is kept by the
  browser, and its prices travel packed.
- A chart costs the server a fifth less, and keeping one for reuse a tenth of the memory.
### Fixed
- When the server restarted, the page was covered by a message meant for a developer.

## [Terminal 1.21.0] — 2026-12-25 — *Trust*
A fifth audit: the numbers worked out again with separate code, two tabs of one browser, five readers at once, hostile input, the keyboard alone.
Measurements are in [docs/VISION.md](docs/VISION.md).
### Added
- TradingView's exchange prefixes open that exchange's listing: `LSE:VOD`, `HKEX:700`, `TSX:RY`, `BINANCE:SOLUSDT`, `NYSE:BRK.B`. An exchange
  the terminal does not know is named in the message.
### Changed
- The server does a fifth less work for a chart, the Audit tab less than half, and every store of answers has a limit.
### Fixed
- **A share opened in a second browser tab could turn into the first tab's share.**
- **`LSE:VOD` showed the New York listing, in dollars, as London's**; `CRYPTO:BTC` showed a fund at $22.
- The workspace's Export (JSON) gave no file.
- The keyboard could not get past the search box to the rest of the page.
- A reloaded or second browser tab lost the price from its name.
- An alert's note was read as markdown: `$x$` became mathematics.

## [Terminal 1.20.0] — 2026-12-25 — *The December look*
### Changed
- **Turning an iPad leaves no blank.** After a turn the page asks Safari to measure it again, for when Safari
  keeps the zoom of the way it was held.
- **Message boxes have no coloured bar**: a hairline, a faint tint and the title in its colour, in every kind
  of box.
- On a phone an odd number of headline figures gives the first the full width, not the last.

### Fixed
- In Paper the chart's open, high, low and close read at 3.9:1. They take a deeper green and red; the candles
  keep theirs.
- News summaries and two notes were in the wrong typeface.
- The palest text and words in the accent on a tint now reach the 4.5:1 that small text needs.
- The README's badge said 1.17.0.

## [Terminal 1.19.0] — 2026-12-25 — *One number everywhere*
A fourth audit: whole tasks from start to finish, the same number wherever it appears, and unusual instruments. Measurements are in
[docs/VISION.md](docs/VISION.md).
### Changed
- A price has the same decimals in the header, the chart, the lists, the Board and the alerts, with four figures however small it is.
- Recently opened shares are listed by name (RELIANCE, Reliance Industries), not as RELIANCE.NS.
- The Audit's maximum drawdown is no longer green. A phone's Symbol box is shorter.
### Fixed
- The Plan's Side often showed neither Long nor Short while the ticket was worked out for one.
- On a phone a swipe that began on the chart did not scroll the page.
- A click on +1% in Alerts printed a developer's warning in the form; Add alert looked ready when it was not.
- Coins priced under 0.00001 read 0.00000 and their Plan failed.
- "Vol 0" on instruments without volume.

## [Terminal 1.18.0] — 2026-12-25 — *The first minute*
A third audit, as a new reader meets the terminal. Principles, measurements and what was not done are in
[docs/VISION.md](docs/VISION.md).
### Added
- **Reading**, first on Overview: what the script says on the last bar, in plain sentences.
- Day range, 52-week range and volume in the header, on every interval.
### Changed
- Candles get more of the chart: 52% of a phone's (was 32%), 77% of a laptop's (was 69%). The volume profile has its own scale beside the last bar.
- The watchlist is as tall as the chart; the Symbol box is for tablets and phones. Bars and the profile's source moved to the Data tab.
- The watchlist and the Board use the page's own green and red, readable on white.
- Every form is one width, its notes darker. Moving averages read by length, SMA beside EMA. A phone's Board shows the reading first.
### Fixed
- A link with a plain name (`?symbol=RELIANCE`) opened an empty page since 1.16.
- The chart jumped 109 px on a first visit when the progress card left.
- Near 1,200 px wide the toolbar ran past the page; close price tags covered each other; a tablet cut performance figures in two.

## [Terminal 1.17.0] — 2026-12-25 — *Clean bars*
An audit of the Board and the bottom tabs, against NSE's own prices. What was tested is in [docs/TABS.md](docs/TABS.md).
### Added
- **Lenders** get a lender's statements: net interest income, loans, return on assets, equity over assets.
- A notice when an NSE share moved over 40% down or 70% up in one session and Yahoo has not adjusted for it (Vedanta's demerger).
- The Board keeps the column you sorted by.
### Changed
- The Forecast's cards say what the range aims at and how often it held on this chart, in amber when that is off by more than chance. A short
  record says so.
- The Board's 1W, 1M, YTD and 52-week place follow the price shown beside them, and it says when a click opens another interval.
- The month still running is shown in Seasonality and left out of its averages.
### Fixed
- **Bars Yahoo prints on another scale are left out.** Nifty BeES, Bank BeES and Gold BeES had two sessions at a tenth or a hundredth of their
  price, and sixteen of the NSE shares scanned had one in July 2005. Gold BeES' exposure read 62% and is 51%; its worst fall read −99% and is −32%.
- **Sessions Yahoo dropped from NSE's funds are built from its hourly bars**, and so is a close that never traded.
- NSE's funds had a Financials tab that could not fill: Yahoo calls them companies.
- "Drawdown now" was measured from the record high and "Max drawdown" over five years, so now could be deeper than the maximum.
- A young listing's risk was labelled 5Y and 3Y whatever its age.
- The Symbol box's 52-week range covered five years on a weekly chart.
- Lines a company does not file are not shown as rows of dashes. Net cash is called net cash.

## [Terminal 1.16.0] — 2026-12-25 — *The whole day*
Built from a simulated day: four screen sizes, going back, scanning a list, and no Yahoo. The plan and its measurements are in
[docs/VISION.md](docs/VISION.md).
### Added
- **The Board**: a whole list at once, with each instrument's returns, its place in the 52-week range, and the script's trend, ladder, risk
  and exposure. Sort by any column, click to open, download as CSV.
- **Back and Forward** in the browser return to the chart before, on its interval.
### Changed
- **The chart fits the screen.** On a laptop its dates and the tabs' names are visible without scrolling; on a large screen it is taller.
- On a phone the Refresh button gives its place to the Board. The search still has it by name.
### Fixed
- With Yahoo out of reach, a chart with a saved history ended in an error. It now opens and says it is saved.
- With Yahoo out of reach, a symbol was said to have no data, and every interval was struck out.
- With several charts, they started 12 px below the watchlist.
- Panel subtitles were too faint for WCAG's 4.5:1.

## [Terminal 1.15.0] — 2026-12-25 — *Side by side*
An audit of the chart layout and compare. The findings are in [docs/LAYOUT.md](docs/LAYOUT.md).
### Fixed
- **Monthly bars** of markets that change their clocks were split in two each spring and autumn. Monthly readings on US and European symbols change.
- Clicking a chart no longer reloads it: its view, tool and replay stay.
- Scrolling in one browser tab moved the charts in another.
- The crosshair showed the day before on a finer chart, and matched exchanges by clock time instead of the instant.
- With the symbol or interval synced, clicking another chart brought back its old one.
- A smaller layout keeps the chart you are on.
- Two columns of charts stack on phones and tablets.
- A compared symbol without bars on one interval was dropped for good.
### Changed
- Compared symbols belong to their chart and are kept across a reload.
- Every chart has the same intrabar volume profile, active or not. The active chart sets the dates when the range is synced.

## [Terminal 1.14.0] — 2026-12-25 — *Nothing lost*
An audit of the watchlist, search, alerts and workspace. The findings are in [docs/LISTS.md](docs/LISTS.md).
### Added
- **Measure** has a labelled button above the chart and a ruler for an icon, and shows the volume traded.
- **Alerts find what you missed**: a cross while the terminal was closed, or a spike between two checks.
- **Notifications** from the browser when an alert fires and another tab is in front.
- The search knows the drawing tools, the indicators and the chart's commands, forgives one wrong letter, and takes words in any order.
- **Restore** a workspace from an export. My list can be dragged into order.
### Changed
- An alert's direction follows from its price. Quick buttons set it 1%, 2% or 5% away, and each alert shows how far off it is.
### Fixed
- Two tabs or devices no longer overwrite each other's My list and alerts.
- Joining a workspace adds this browser's alerts and My list to it; they were dropped.
- An alert added as the form offered it, or armed again, fired at once.
- A mistyped workspace key opened an empty workspace.
- With several charts, search commands went to the first chart, not the active one.
- The watchlist stays when Yahoo gives no quotes.

## [Terminal 1.13.0] — 2026-12-25 — *True tools*
An audit of the drawing tools, the indicators, bar replay and Settings. The findings and the measurements are in
[docs/TOOLS.md](docs/TOOLS.md).
### Added
- **Redo** (Ctrl+Y or Ctrl+Shift+Z), and undo that outlives a redraw of the chart.
- A selected line takes a **typed price** and an **alert** in one click; any drawing can be copied; Fibonacci has extensions.
- Replay from a **random bar**, and buy and hold beside your own result.
- Settings marks what differs from the script's defaults, greys out what nothing is reading, and explains every input.
### Changed
- Replay and its paper trades survive a theme, a toggle, new bars and a change of interval.
- Keltner Channels take TradingView's ATR (length 10, now an input); before, an EMA of the range over the channel's length.
- The indicators follow the last price while the market is open.
- The magnet is remembered. Settings opens at a form's width.
### Fixed
- Parabolic SAR matches TradingView's formula. It was wrong on 5% to 11% of daily bars.
- In replay, the magnet and the snapshot no longer use bars the replay is hiding.
- Text and ink-coloured drawings stay readable when the theme changes.
- The text tool no longer loses what you type to the page's search.
- A position's stop and target stay on their own sides of the entry.
- Closing a replay counts the trade still open, and shows the result on a phone.
- A range too short or too long for the interval says so.
- Plan's risk per trade follows Settings, and cancelled edits no longer linger in the Settings dialog.
- On a phone, the bar over a selected drawing fits the screen.
- Every tab failed on a chart whose last change was 1,000 points or more, such as NIFTY on W.
- A menu row lying over a divider between panes could not be clicked.

## [Terminal 1.12.0] — 2026-12-25 — *Prove it*
A second audit, of every tab: what each one claims, whether it holds, and whether it applies to what is on the chart. The
findings and the measurements are in [docs/TABS.md](docs/TABS.md).
### Added
- **Reach a price** (Forecast): type a price and see how often this chart covered that distance within 5, 10, 20 and 40 bars.
- **The cone against a plain range** (Audit, Forecast). Holding 80% of the time is by design, so it proves little; this says
  whether the cone beats a simple range of past moves. It does at 5 bars on most charts, at 10 on about half, and at 40 on none tested.
- **What followed each signal** (Signals), against what follows any bar, above the log.
- **By period** and **What the dial adds** (Audit): the record in five stretches, and the exposure against holding the same average
  size all the time.
- **Plan knows the contract**: NSE's futures lots, the exchanges' contract sizes, fractions of a coin, one equity per currency, the
  results date when it falls inside the horizon, and an alert at the stop in one click.
### Changed
- Forecast comes before Plan. Financials shows for companies only.
- An amber or green figure now means more than chance: a small gap in Sharpe or in a hit rate is no longer coloured.
- The ticket's stop is called the trailing stop, apart from the script's own stop, and its size row comes second.
- Indices, coins, futures and currencies show their technicals at full width in place of an empty statistics panel.
### Fixed
- One year means the same in Overview and Risk (NIFTY read −3.30% in one and −2.93% in the other).
- The exposure's trend half, which cuts a holding in a downtrend, no longer caps a short.
- For a short, the range row paired each R with the wrong price.
- Prices quoted in cents or pence are sized in dollars or pounds.
- News finds stories on Indian shares, which Yahoo keeps under the company's name.
- Signals leaves out the bar still forming.

## [Terminal 1.11.0] — 2026-12-25 — *Start typing*
Built from simulated sessions on a desktop, a phone and an open market, against the targets in
[docs/VISION.md](docs/VISION.md), which holds the measurements.
### Added
- **Search from anywhere.** Type a letter or a digit and the search opens: NSE's 2,663 shares and 373 funds by symbol or
  company, the watchlist, the intervals, and every command and tab by name. The best known names come first. `?` lists
  every key; Alt+↓ and Alt+↑ walk the watchlist.
- **The page keeps itself current.** Quotes renew each minute in the header, the watchlist, the browser tab's title and the
  last candle, and new bars come by themselves, but not while you draw, replay or have a menu open.
- **The watchlist sorts** by any column, within its sections, and tints a price as it changes.
### Changed
- **Faster.** The profile's bars are asked for beside the chart's own, and a page still drawing the last symbol's tabs gives
  way to the next. On the same steps, 1.10.0 to 1.11.0: a new watchlist symbol 2.7-3.0 s to 1.8-1.9 s, an interval 1.3-1.8 s
  to 0.9-1.3 s, a reload 2.2 s to 1.6 s.
- **Your zoom stays** through a theme change, a toggle, a refresh and a new bar, and the page no longer moves while a chart loads.
- **On a phone the chart starts 242px down**, where it was 340, with the market's state beside the symbol.
### Fixed
- **A plain name opens its chart.** `RELIANCE` or `tata steel` in a link ended on a page with no chart; a name nobody knows
  now opens NIFTY and says so.
- **One price everywhere.** Yahoo's daily bar can close at the last trade rather than the official close (SENSEX 82,179.20 for
  82,141.19). The chart, the header and the watchlist now all show the official one.
- **A change of nothing carries no sign.** The watchlist, the chart's legend, compare, replay and the measure read `+0.00%`; they
  now read `0.00%`, as the rest of the family does.
- Escape closes the Indicators menu, and the toolbar's icon buttons have names for a screen reader.

## [Terminal 1.10.0] — 2026-12-25 — *A link asks first*
The whole system was audited on 25 Dec 2026. These are its findings for the terminal, fixed.
### Security
- **A workspace link asks before it does anything.** Opening a link with a workspace key switched your browser to that
  workspace at once, and copied your drawings, lists and alerts into it. The page now says what the link is, and
  nothing is read or sent until you press *Join it*. *Keep mine* leaves everything as it was.
- **Text from a workspace or a link is only ever text.** A crafted watchlist name or indicator in a shared workspace could
  run a script in your browser, a chart note could end the page's own script, and a `?symbol=` link could put a false
  message on the page. Names, notes and indicators are escaped where they are shown, stored indicators are checked
  against what the terminal knows, and a symbol keeps only the characters a ticker can have.
### Fixed
- **A save that failed is tried again by itself**, after 30 seconds, then less often. It used to wait for your next change.
- **A workspace the server could not read at first is asked for again.** After one failed read it stayed empty on that
  server until a restart.
- **A full workspace stays usable.** One change too large was kept in memory, and then every later save was refused, even a
  deletion. The change that does not fit is now refused alone, and the message says what to do.
### Added
- The tests run on GitHub on every push.

---

## [Terminal 1.9.14] — 2026-12-25 — *The corner, lined up*
### Fixed
- **The read card's corner lines up at tablet width.** With the rail open on a tablet, the corner (the record
  chip, what to do, and why) wrapped under the signal to the left edge, right-aligned inside its own width:
  the chip sat centred over left-set prose. It now keeps to the right edge, as on a desktop. Desktop and phone
  are unchanged.
- **Aarambh joins the family.** The README's family table lists twelve applications, Aarambh among them: fair
  value for the NIFTY 50 PE, how unusual the gap is, and what that has been worth.

---

## [Terminal 1.9.13] — 2026-12-24 — *A dialog left alone*
### Fixed
- **An open dialog is no longer closed by the workspace arriving.** When a page has just loaded or rejoined, the
  browser says which workspace it holds a moment later (longer on a cold start after a reboot). When it did, the
  page was redrawn with your saved layout and theme, and a dialog open at that moment closed: the Chart layout
  dialog lost the symbols picked in it before Apply. While a dialog is open the redraw now waits: Apply keeps what
  you picked, and closing the dialog any other way shows the workspace. All six dialogs mark themselves open.
- **A change made before the workspace arrives is kept.** A layout applied, or a theme, Volume, pane or Settings
  change made in those first seconds was replaced by the workspace's older copy when it arrived. It is now held
  and saved over it.
- Checked by loading the bridge 25 s late: a dialog opened before it stayed open through its arrival; Apply
  before it kept SENSEX on one chart; Escape after it showed the workspace's four charts.

---

## [Terminal 1.9.12] — 2026-12-24 — *Back where you left it*
### Fixed
- **A page left in the background comes back with its layout.** A browser tab left alone loses its connection;
  after a couple of minutes the server drops the page's session, and on return the page joins a new one. The
  new session started on one chart and was never told which workspace the browser holds, because the bridge
  introduced the browser once per page, not once per session. Four charts became one, and the alerts and My
  list on the page went with them until a reload. The page now names its session; a new name has the bridge
  introduce the browser again, and the layout, alerts and My list come back from the workspace. Checked by
  restarting the server under an open page of four charts: before, one chart; now, the same four.
- **Paper or Slate, the Volume toggle and the Settings panel are kept too.** They lived only in the server's
  session, so a page that rejoined, a reload or another device opened on Paper with volume on and the script's
  defaults. They are now kept in the workspace beside the layout and come back with it. Nothing is written while
  they are the defaults, so a visitor who changes nothing adds nothing to the store. Checked the same way: Slate,
  volume off and the Proof pane, on four charts, came back after the server restart and in a new tab.

---

## [Terminal 1.9.11] — 2026-12-24 — *A hover by default*
### Fixed
- **A chart without a hover gets the family's.** Every chart in the Terminal writes its own hover; a chart
  added without one would have taken Plotly's raw hover: a hyphen for a minus, no thousands separator, and a
  bar lying down headed by its own length. The chart finisher now gives such a trace the members' default:
  "Close: 1,274.00", "0.00" for a zero, and a bar lying down named by its category, "RELIANCE: −0.28", hovered
  one bar at a time. Hand-written hovers are untouched; nothing on screen changes today.

---

## [Terminal 1.9.10] — 2026-12-24 — *Hovers in the family's hand*
### Fixed
- **A chart's hover reads as the family writes.** A series in a shared hover read "Median here : −0.01R",
  Plotly naming it with a space before the colon; it now reads "Median here: −0.01R", as in every member. A
  dated hover's header gives the day, "24 Jun 2022": the Drawdown chart's header gave only "Jun 2022" and
  repeated the day below it. A value that rounds to zero carries no sign: "−0.0%" and "−0.00R" read "0.0%" and
  "0.00R". From the family's Health-chart fixes (Vaaydo 7.5.1, the members' shared helpers in their releases
  of 23 Dec).
- **Daily returns names each bar's range.** The Risk tab's histogram hovered one bin edge signed with a
  hyphen, "-0.75%"; a bar now reads "−1.12% to −0.81%" and its number of days.

---

## [Terminal 1.9.9] — 2026-12-16 — *Whole words on a button*
### Fixed
- **A button keeps its words whole.** A button's label broke anywhere once its column was narrower than one of
  its words, so a squeezed row could read "REFRES / H", "POSITI / ONS" or "BANKNI / FTY" (the Symbol search picks, fixed in
  1.9.8 by their own layout, are now covered for every row and dialog). A label now breaks only between words;
  a column holding a button may still shrink, but never below that button's longest word, and when a word
  cannot fit, the row wraps instead of squeezing it. The rule sits in the family's shared block, measured
  under every app's theme at 320, 390, 834 and 1024px in Paper and Slate.

---

## [Terminal 1.9.8] — 2026-12-16 — *Whole words on a phone*
### Fixed
- **Symbol search's watchlist picks keep their tickers whole.** Four fixed columns broke "NIFTY", "BANKNIFTY" and
  "NIFTY_MICROCAP250" letter by letter on a phone; the picks are now buttons sized to their tickers, wrapping as the
  width allows, as Compare's are.
- **Settings' "Defaults" stays one word on a small phone.** At 320px its third of the footer split it in two; the
  footer buttons take less inset at that width.

## [Terminal 1.9.7] — 2026-12-16 — *Family fidelity*
### Fixed
- **Every number in a chart's hover signs a loss with a true minus.** Hovers skip the markdown layer that puts the
  family's minus in tables and prose, so Financials, Risk and the Overview drew "-27,384 Cr"; they now read
  "−27,384 Cr", as the tables do.
- **Oscillators read "—" when they cannot be computed.** RSI, Stochastic, CCI and Momentum on a short history showed
  "nan"; the value and the reading are now a dash.
- **Alert prices are plain figures.** The alert toasts and the Alerts list wrote large prices as "2.435e+04"; prices
  now carry 2 decimals from 10 up and 4 below, as the price field does.
- **Code blocks follow the appearance.** The Settings and Workspace snippets drew Streamlit's dark block on Paper;
  they now sit on the surface, in the desk's mono, with the line border.
- **Compare's quick picks keep their names whole.** Seven columns broke the labels letter by letter on a tablet;
  the picks now wrap as buttons sized to their names.
- **The Layout picker's label is outside its track,** as every other segmented control in the family.
- **Eight-card strips stop clipping.** Financials and Risk hold eight cards on one line from 1440px, and four to a
  line below it; the Overview's short returns hold eight from 1101px. Values no longer clip and labels no longer wrap
  on a laptop or tablet.

### Changed
- **Table tones are the family's.** Financials, Risk, Technicals, Data and the earnings surprise colour gains and losses in
  the desk's long and short tones, not the chart's candle colours; the seasonality grid is shaded in the same two.
- **Revenue and profit stop reading as loss and gain.** Operating income was green and net income red, so a
  profitable year's bottom line read as a loss. Revenue is now grey, and operating and net income are two steps of the
  accent, darkest the bottom line. A loss year is the bar below the line.
- **Dates read as the desk writes them.** Replay says "Replay from 03 Dec 2026", not an ISO date. The next earnings
  date counts calendar days in India, so it says "today" or "tomorrow" rather than "in 0 days", and is no longer a day
  short when the time of day is later than now.
- **Counts agree with their nouns:** "1 bar" in the measure tag, "1 story" in News, "1 symbol" in Workspace.
- **Smaller wording.** The Risk card reads "ES 95% · 1 day" (expected shortfall is spelled out in its panel's help),
  and Technicals says "daily bars", not "D bars".

## [Terminal 1.9.6] — 2026-12-16
### Fixed
- **Overview opens for every instrument.** Indices, futures, currencies, coins and funds without Yahoo statistics no
  longer fail with "name 'fund_kept' is not defined"; the panel draws its returns and technicals as before.
- **Dividend yield in the right units.** Yahoo gives the yield in per cent for some names and as a fraction for
  others; RELIANCE's 0.47% read as 47.00%. The yield is now read as per cent, with the trailing yield as a fallback.

### Changed
- **Seasonality is a table.** Monthly returns sit in a coloured grid, years down and months across, with an average
  row and the share of up years under it. Every cell is readable on a phone, which scrolls the grid sideways instead
  of squeezing it, and the exact return shows on hover.
- **Key statistics say where they come from.** Beta reads "Yahoo, 5Y monthly", against the desk's own 2-year weekly
  beta in Risk, and revenue growth reads "quarter on year".

## [Terminal 1.9.5] — 2026-12-16
### Changed
- **Symbol search sits in the symbol field**, at its right end, where a search belongs, instead of first among the
  app's controls; the strip of controls is seven. The field's old magnifier, which the family's field styles had
  been hiding, is gone.

## [Terminal 1.9.4] — 2026-12-16
### Changed
- **The bottom panel opens on the security.** Overview, Financials, Risk, News and Data come first, then a rule, then
  Anumaan's Plan, Forecast, Audit and Signals. The panel opens on Overview.

## [Terminal 1.9.3] — 2026-12-16
### Changed
- **The toolbar's controls are one track.** Search, compare, layout, alerts, workspace, My list, refresh and settings
  sit in a single bordered strip drawn as the interval and pane controls are, each a cell that lights on hover, instead
  of eight separate boxes. On a phone the symbol field has its own line and the eight controls run across the next,
  evenly, as the intervals do below; on a touch screen the cells are 34px in a 40px track.
- On a desktop the 32px tracks are centred on the 40px symbol field (they sat on its bottom edge).

## [Terminal 1.9.2] — 2026-12-16
### Changed
- A workspace is committed to the repository only once it holds something worth keeping (a drawing, an indicator, a
  chart setting, an alert, My list, a layout of several charts). Every first visit used to add a workspace file and a
  commit to anumaan-data holding only a one-chart layout; such a workspace now stays on the server's disk, and the
  Workspace dialog says so.

## [Terminal 1.9.1] — 2026-12-16
### Fixed
- After 1.9.0 reached Streamlit Community Cloud, every chart said "'Store' object has no attribute 'bars_get'". A push
  that leaves requirements.txt alone is applied as a hot update: the new app.py ran against the engine and ui modules
  still in memory from the previous version. Each run now compares the app's own modules with their source files and,
  when any changed, reloads them all.

## [Terminal 1.9.0] — 2026-12-16 — *Warm starts*
### Added
- **Daily bars kept in the store** (`bars/1d/<ticker>.parquet`, on disk and in anumaan-data). A cold start asks Yahoo
  only for the sessions since the kept copy (a month's request, longer if the copy is further behind) and splices them
  on, once the overlap agrees to within 0.3%; a split or an adjustment fetches the whole history again. The repository
  copy is refreshed every five new sessions, or when the early history changed. Weekly and monthly bars roll up from it.
- **The chart opens when Yahoo cannot be reached** on a symbol whose history is kept, and says to which date.
- The run card's **History** line: Yahoo in full, the store and Yahoo for the sessions since, or the store alone.
- **Drawing the Desk** is its own step in the console run, so its time is no longer counted as the watchlist's.

### Changed
- **The watchlist is quoted 20 symbols a request** from Yahoo's batch quote, on the rule the repaired chart follows (the
  market's own price, against the last session before the market's date); under a second for 77 symbols, from 7–11
  seconds. A symbol the batch cannot settle is quoted from its daily bars as before.
- **Key statistics and statements** are served from the store's copy while it is recent (a day; three days), asked for
  again in the background once older than an hour (a day), and otherwise asked for as soon as the bars are in, so they
  arrive while the engine, profile and watchlist run. Refresh asks Yahoo directly.
- Hourly bars are asked for only when the daily series is behind the market's date (NSE and BSE indices), not on every
  daily request.
- Cold start on RELIANCE · D, page complete: about 6 seconds, from 11–15.

### Fixed
- A refusal of the key statistics was never cached, so Yahoo was asked again (two to three seconds) on every rerun;
  it is now asked again after five minutes.

## [Terminal 1.8.0] — 2026-12-16 — *Layouts and the workspace*
### Added
- **Chart layouts.** One, two side by side, two stacked, three or four charts, each on its own symbol and interval and
  each running the whole script (its profile from bar ranges; the active chart keeps intrabars and compare). Click a
  chart to make it active: the toolbar, watchlist, command bar and bottom panel follow it, and the address bar names
  it. Sync between charts: crosshair (on by default; each chart finds the same date among its own bars), date range,
  symbol (one symbol across timeframes) and interval. Set in the Layout dialog, where each chart's symbol and interval
  can also be typed.
- **Workspace store** (`engine/store.py`), after Vyapti's archive: drawings per symbol, indicators, chart type and
  scale, My list, folded sections, the layout and alerts, kept beyond the browser in `workspaces/<key>.json` on this
  server's disk and, with `[storage] github_repo` / `github_token` in the secrets, in the private repository
  anumaan-data. Merged key by key on write time, so devices never overwrite each other's newer work; repository writes
  gathered into one commit per 20 seconds and sha-checked, a conflict merged and retried; an unreachable repository
  leaves the disk copy working and retries on the next edit.
- **Workspace dialog.** Where the workspace is kept and when it was last saved, what it holds, a link that opens it on
  another device, switching to another key, a new workspace, and a JSON export.
- **The bridge** (`ui/static/bridge`): a component with no face that tells the page the browser's key and what it holds,
  sends every change a moment after it is made, and carries the charts' requests (make me active, add an alert). All
  that is unacknowledged travels in each message, so a message the page never read loses nothing.
- **Alerts.** Crosses above or below a price, on any symbol, from the bell in the toolbar or a right-click on a chart;
  drawn on that symbol's charts as a dashed line; checked on every page load and once a minute while the terminal is
  open; a crossing raises a toast and marks the alert fired, ready to arm again.
- **Last good copies.** Key statistics and statements are kept on each good answer from Yahoo; when Yahoo refuses (401,
  429), Overview and Financials show the kept copy and say from when.
- Drawings on a symbol shown in two charts (or two tabs) appear in the other as they are saved.
- Store tests (`terminal/tests/test_store.py`).

### Changed
- Every write to the browser's storage is stamped with its time (`anumaan.ts`), which the merges read; storage written
  before 1.8.0 counts as the oldest write.
- On a phone the toolbar's eight action buttons share their row evenly.

---

## [Terminal 1.7.0] — 2026-12-16 — *Replay and the security desk*
### Added
- **Bar replay.** Replay in the chart strip, then click or tap a bar: the chart shows the bars up to it and steps
  forward one at a time or plays at 1, 2, 5, 10 or 20 bars a second (Shift+→, Shift+←, Shift+↓). Everything drawn
  bar by bar follows the replay bar: candles, volume, the Anumaan pane and tapes, the script's lines and marks, the
  indicators and compare lines, and the status lines. The script is causal, so a replay shows what it showed then.
  With the cone on, the cone and its stops are the replay bar's (the payload now carries the cone's inputs on every
  bar). The profile, its levels and tags, the tapes' words and the table belong to the last bar and are hidden in a
  replay. Paper trades: Buy, Sell and Flat fill at the replay bar's close, are marked on the chart, show a price
  line and running return, and are tallied (trades, won, compounded return); once one is placed the replay only
  moves forward.
- **Financials tab.** Income statement, balance sheet and cash flow, annual or quarterly, newest first: revenue,
  gross, operating and net profit with their margins, EBITDA, EPS, growth on the same period a year before (found by
  date, as Yahoo skips a quarter now and then), assets, liabilities, equity, debt, cash, net debt, book value a
  share, operating and free cash flow, capex, dividends and buybacks. Negatives in parentheses, as filed; Indian
  figures in crore. Eight cards for the latest period, revenue and profit charted, and the earnings record (estimate,
  reported, surprise) with the next date. Where Yahoo files no EPS line, net income over shares, and labelled so.
- **Risk tab.** Volatility over 20 days, 1 year and 5 years; the drawdown now and the 5-year worst; historical value at
  risk and expected shortfall at 95% and 99%, over 1 day and over overlapping 10-day returns; the drawdown and
  realised volatility charted; the spread of daily returns against a normal curve with skew and kurtosis; beta and
  correlation against Nifty 50 (S&P 500 for symbols outside India) and the compared symbols, on two years of weekly
  returns, because daily closes in different time zones are not simultaneous (Nifty against the S&P 500 read 0.00 on
  same-day returns and 0.23 a day apart); and monthly seasonality over ten years with each month's average and how
  often it rose.
- **News tab.** Yahoo's latest headlines with source, age and summary; a calendar of the next and last earnings, the
  last dividend and the trailing year's dividends with their yield, and the last split; the dividend history with
  each change, and every split.
- **Data tab.** The last 120 bars with the surprise, exposure, risk, cone and stops beside each, and two downloads:
  every bar with Anumaan's series, or the bars alone, as CSV.

### Changed
- **One interval control.** The chart strip's row of ranges (1D to All) read as a second interval bar beside the
  toolbar's. The ranges now sit in one **Range** menu with go to a date (Alt+G); the interval is chosen only in the
  toolbar.
- **The bottom panel is two desks.** Anumaan's tabs (Plan, Forecast, Audit, Signals, which was Events), a rule, then
  the security's (Overview, Financials, Risk, News, Data).

---

## [Terminal 1.6.0] — 2026-12-16 — *Tools and instruments*
### Added
- **Drawing rail.** Down the chart's left edge: trend line, ray, parallel channel, horizontal line and ray,
  vertical line, rectangle, Fibonacci retracement, long and short position, measure and text, with a magnet
  that snaps to the bar's open, high, low or close, hide, undo and remove all. Click once per point or press
  and drag. A selected drawing shows handles to reshape it and a bar to set its colour and width, edit its text
  or delete it. A position opens with its stop at the forward cone's stop (3% away while the cone warms up)
  and its target at 2R, and reads out both as percentages and the ratio. Drawings are kept per symbol in the
  browser, at their dates and prices, across intervals. Keys: Alt+T, Alt+H, Alt+J, Alt+V, Alt+F, Alt+Shift+R,
  Shift+drag to measure, Escape, Delete, Ctrl/Cmd+Z. On a phone the rail folds behind a pen in the chart strip.
- **Chart strip.** Six chart types (candles, hollow candles, bars, Heikin Ashi, line, area), the range presets
  1D 5D 1M 3M 6M YTD 1Y 5Y All, go to a date (Alt+G), a PNG snapshot with the symbol and interval on it, and
  full screen (Shift+F).
- **Thirteen indicators.** Overlays: moving average (SMA, EMA, WMA, RMA on any source), Bollinger Bands,
  Donchian and Keltner channels, Supertrend, Parabolic SAR. In their own panes: RSI, MACD, Stochastic, ATR,
  ADX with ±DI, OBV, CCI. Each has a legend line with its values at the crosshair and controls to hide it,
  change its inputs and colour, or remove it; the set is kept in the browser.
- **Price scale: Percent and Indexed to 100**, beside regular and logarithmic.
- **Symbol search.** A dialog that finds any stock, fund, index, future, currency or coin Yahoo carries by name
  or ticker, filtered by kind; NSE and BSE listings open under their exchange prefix.
- **Compare.** Up to four symbols over the price, rebased to its close at the first bar in view, with each one's
  change over the view in the legend; bars matched by date, or by instant intraday.
- **My list.** The bookmark in the toolbar adds the symbol to a section of your own at the top of the watchlist;
  × takes it off. Kept in the browser.
- **Watchlist sections.** Sectors (eleven Nifty sector indices), the S&P 500, Nasdaq 100, Dow and VIX, World
  (Nikkei, Hang Seng, FTSE, DAX), natural gas, copper and platinum, Forex (EURUSD, GBPUSD, USDJPY, EURINR) and
  ETH, SOL and XRP. The new sections open folded the first time.
- **Overview tab.** Performance over 1W, 1M, 3M, 6M, YTD, 1Y, 3Y and 5Y; key statistics (valuation, income,
  ownership) for stocks and funds, in crore for Indian figures and in the company's reporting currency for its
  statements; the company profile; and technicals, ten moving averages and five oscillators read on this
  chart's bars. When Yahoo refuses its quote summary the few figures it always serves are shown, and the panel
  says so.

### Changed
- The chart frame is 796px tall on a desktop (676 tablet, 580 phone) to hold the strip.
- Search, compare, My list and refresh are icon buttons in the toolbar's last group.

---

## [Terminal 1.5.6] — 2026-12-16 — *Checkbox on the line*
### Fixed
- **A checkbox's box sits level with its option.** Streamlit sets the box 4px under the top of its label,
  which centres a 16px box on a 24px line; the family's options are 12px type on an 18px line, so the box hung
  3.5px below its text and below the option's (?) mark. It now sits on the centre of the option's first line,
  1px down, worked out from the option's type size, with the option's line height set to match; a toggle's
  track moves the same way, and an option that wraps keeps its box on the first line.

---

## [Terminal 1.5.5] — 2026-12-15 — *Legends above the plot*
### Fixed
- **The chart legends sit above the plot, not on it.** A legend was placed 8% of the plot's height above it,
  inside an 8px top margin, so Plotly clamped it down over the plot: Paths' legend covered the top 11px of its
  plot at any width, and 49px on a phone, where its five entries wrap to three rows; after a phone was turned
  it kept the room of the old width. It now stands on the figure's top edge, and Plotly keeps room above the
  plot for every row it is drawn with, at every width and after every turn.
- **Paths' stopped pane shows at most three percent ticks.** On a phone the legend's rows come out of the
  chart's fixed height, and four labels in the pane's ~45px touched one another.

---

## [Terminal 1.5.4] — 2026-12-15 — *One input set*
### Fixed
- **One input set across the family.** Each app styled only the inputs it used, and any other input fell to
  Streamlit's static dark base: a near-black slab on Paper (a date picker in four apps, a multi-select in
  eight, a number's − and + in eight, a notes box in nine). The inputs an app did style disagreed between
  apps: white or grey fills (Vyāpti's As of was grey under a white Judge against), 34 to 40px tall, values at
  11, 12 or 16px. The shared block now carries one set for every app, used yet or not. A field is one bordered
  box, white on Paper and the recessed well on Slate, 40px tall, its value in the data face at 11px, the
  accent on focus; a number's − and + sit inside its box; a multi-select's values are quiet chips; the
  calendar is painted from tokens; a checkbox or toggle names its option in the reading face, with no square
  behind its (?). The set sits in a cascade layer, so no app's own field rule repaints a field, and Paper's
  white is a new `--well` token in LIGHT_TOKENS. In the terminal the Settings dialog's dropdowns, number boxes
  and checkboxes are drawn by the same set.

---

## [Terminal 1.5.3] — 2026-12-15 — *The help mark at the label's scale*
### Fixed
- **The help mark at the label's scale.** Streamlit draws the (?) that a `help=` puts beside a control's label
  at 16px: a 13px ring beside the family's 9-10px uppercase labels, more than twice their capitals and the
  largest thing in a rail of quiet labels (Vyāpti's Judge against and As of showed it). It is drawn at 12px,
  the size of the family's own (?) on a metric card, centred on the label's line.

---

## [Terminal 1.5.2] — 2026-12-14 — *Alerts in the family's type and colours*
### Fixed
- **An alert reads in the family's type.** Streamlit's alerts (an error, a warning, a note, a success) were
  given the family's type on their box, sans at the small size, but the message inside is Streamlit markdown,
  and its wrapper sets Streamlit's own 16px Source Sans between the box and the text, so every message read in
  Streamlit's type, off the scale. The message now takes the box's type.
- **An alert shows its kind.** The rules that colour an alert by kind keyed on a `kind` attribute Streamlit
  does not set (it marks the kind on an inner element), so none of them matched: every alert wore the same
  neutral edge and fill, and an error read like a success. They key on the inner mark now: an error takes the
  short colour, a warning the caution colour, a note the system colour, a success the long colour.

---

## [Terminal 1.5.1] — 2026-12-08 — *Zero reads as zero*
### Fixed
- **A figure that rounds to zero reads as zero.** The level ladder's *From close* coloured any value without a
  plus as a loss, so a level 0.00% from the close showed in the short colour. Only a signed value takes a colour
  now; zero, which this terminal already prints without a sign, takes none.

---

## [Terminal 1.5.0] — 2026-12-06 — *The ETFs join the watchlist*
### Added
- **An ETFs section in the watchlist, below Crypto:** the thirty ETFs of Samhita's `Summary Report.xlsx`, in its
  order, by their NSE symbols (`AUTOIETF.NS` … `MON100.NS`), each under its fund name. A row opens its chart, and
  each symbol also opens from the search by name (`MNC`, `NSE:MON100`). The watchlist now quotes 47 symbols; the
  thirty ETFs quote in about two seconds on a cold cache. Only the names and symbols are taken from the report.

---

## [Terminal 1.4.2] — 2026-12-04 — *Every number signed with a minus*
### Fixed
- **Every signed number carries the typographic minus** (−0.97, not -0.97), as the family writes them. It
  is applied where numbers reach the screen rather than at each f-string that makes one: Streamlit's
  markdown (`ui.theme.typographic_minus`, installed once; HTML-aware: only text and title tooltips change,
  never a style or script, never a hyphen after a digit or letter, so dates and tickers keep theirs),
  the shared table's cell formatter, and the chart panel (hover values, bar and heatmap text, legend names,
  annotations; a hover field Plotly would print with a hyphen is formatted in Python instead).
- **The landing's claim is on the type scale on a phone:** 19px (`--fs-xl`), not 1.25rem (20px).
- **The Paths chart's hover prints R with a minus** (−0.52R): Plotly's own `%{y:.2f}` signed a loss with a hyphen.

---

## [Terminal 1.4.1] — 2026-12-01 — *A panel title keeps its words*
### Fixed
- **A panel title keeps its words.** A short title beside a long context shrank with it, so on a phone and an
  iPad the title broke mid-phrase (Sanket's *Sell · 3* read *Sell* above *· 3*; here and in Samhita, Swing and
  Arthagati too) while the context took the row. The title keeps its natural width; the context fills the rest of
  the row, or drops under the title when too little room is left. An empty right-hand slot no longer wraps onto a
  row of its own, which added 16px of empty band under the header. The shared fidelity block, in every member.

---

## [Terminal 1.4.0] — 2026-11-30 — *The pull-back mark*
### Changed
- **The chart's triangle is the pull-back mark** (script 2.8): an arrow under a bar where the trend tape is 1 or more
  and the surprise column crosses below zero. The proven-state arrows are gone from the chart; the ledger still scores
  every state in its panel and keeps its alerts.
### Added
- **Alert: Trend · pull-back in a strong trend**, with its measured record in the alert's text.

---

## [Script 2.8] — 2026-11-30 — *The triangle, replaced*
### Changed
- **The proven-state triangles are replaced by one mark: a pull-back in a strong trend** - the trend tape at 1 or
  more while the surprise column crosses below zero. Measured on the NSE's 500 most liquid stocks, daily bars
  (Sanket's studies v20 and v23): the next 21 sessions beat the equal-weight market by +1.4% (2007–16, t 3.8) and
  +0.9% (2017–26, t 3.7), and the stock itself rose about 2% on average; three or four marks a stock a year. About one
  round trip's cost: context, not a trade. On the same stocks the proven-state triangles fired 36 times up and 116
  down in twenty years, none before 2017 - too rare to judge. The setting is renamed **Pull-back marks**; the ledger,
  its table row and its alerts are unchanged. No engine number changed. `pragyam.pine` carries the same change and
  stays identical apart from the name.
### Added
- **Alert: Trend · pull-back in a strong trend.**

---

## [Terminal 1.3.1] — 2026-11-25 — *Text keeps its size on an iPhone*
### Fixed
- **Text keeps its size on an iPhone.** iOS Safari enlarges the text of a block it judges too wide to read
  ("text autosizing"): a table that scrolls sideways with long lines in it was drawn with its prose
  columns, and their headers, at twice the size of the rest (found on Nivesa's Audit Trail). The page and
  every table's own iframe now keep the type scale as written (the shared fidelity block, the chart's and the watchlist's own documents, and the table iframe).

---

## [Terminal 1.3.0] — 2026-11-24 — *The plan as a ticket*
### Changed
- **Plan is a ticket, after VAAYDO** (thebullishvalue/Vaaydo, which takes its stops and ranges from this script). The
  side is yours - the script finds risk forecastable and direction not. Entry at the next open; a **trailing stop** at
  1 + 1.5 × the script's 20%-touch stop distance, from the best close since entry, checked on the close and filled at
  the next open (VAAYDO's ledger rule); a size that loses your risk at the first stop, never more than the **exposure
  dial** allows, in whole **lots** (1 for a share or a coin, the exchange's lot for a futures contract); the 80% range
  in **R**; and the script's cost, in and out, in R. The ticket's stop joins the level ladder, and the headline cards
  carry it and how often it is stopped.
### Added
- **Paths**: the ticket on 4,000 paths at today's risk, by VAAYDO's filtered historical simulation - this chart's own
  gaps and returns over the risk forecast that prevailed when each happened, bootstrapped in blocks of five bars,
  rescaled to today's forecast, with no drift. R by bar after costs (50% and 80% of paths, the median), this chart's
  own median beside it, and the share stopped by each bar.
- **Outcomes**: at one, two and three horizons, simulated and **here** - the same rule opened after every past bar of
  the chart, each with its own stop, overlapping, drift included: stopped, median, mean, 10th and 90th percentile R,
  and how often +1R and +2R were reached. Two claims side by side, the way the script audits its cone and stops.
  On NIFTY daily, long: stopped within 30 bars 28% of the time simulated, 33% here.

---

## [Terminal 1.2.1] — 2026-11-24 — *Log by default*
### Changed
- **The price scale opens logarithmic, with Auto on** - L and A both lit. A long history (BTC from 2014, NIFTY from
  2007) reads in proportion: a 10% move is the same height at any price. Turning L off is remembered in the browser
  as before; the setting moved to a new key, so a choice saved under 1.2.0 (when Regular was the default) does not
  carry over and everyone starts on log once.

---

## [Terminal 1.2.0] — 2026-11-24 — *Log and auto price scale*
### Added
- **A and L under the price scale, as on TradingView.** **L** makes the scale logarithmic, so a move of the same
  percentage is the same height anywhere on the chart; the volume profile, its levels, the cone, the stops and every
  other drawing follow, since each places itself through the series' own price conversion. The choice is remembered in
  the browser. **A** (auto) fits the scale to the bars in view; dragging the scale turns it off, and A, a double-click
  on the scale or *Reset price scale* turns it back on.
- **The price scale's menu.** A right-click on the chart (desktop) or a long press on the price scale (touch) opens it:
  *Reset price scale*, *Auto (fits data to screen)*, *Regular* / *Logarithmic*, *Reset chart view*. A tap or a drag on
  the scale opens nothing, and a press that does not move leaves Auto as it was (the library's scale drag turns it off
  the moment the scale is touched). Menu rows are 42px on a touch screen.
- **Alt+L and Alt+R**, TradingView's keys: log on and off, and the chart's first view with its scales reset.
### Changed
- The status line's cap (1.1.4) is measured again whenever the scale's mode or zoom changes, not only on a resize or a
  scroll: log labels and a dragged scale change the scale's width.
- A double-click on the plot still brings back the first view; on the scale it now resets the scale only.

---

## [Terminal 1.1.4] — 2026-11-24 — *The status line stops at the axis*
### Fixed
- **The chart's status line no longer runs over the price axis.** On a phone the symbol line (NIFTY_MICROCAP250 · D ·
  NSE, then the close and the change) was one unbroken row: the narrow-screen rule even turned wrapping off, under a
  width guessed from the screen, so the quote ran across the axis labels. The line is now capped at the plot's edge,
  measured from the price scale's own width as it draws (and again after a resize or a zoom widens its labels), and
  wraps between its parts, never inside one: on a phone the close and change sit under the symbol as one block. A
  table placed at the right clears the scale the same way. Checked at 320, 390, 834, 1024 and 1440px with the longest
  watchlist name: no text crosses the axis; from 834px up the line is still one row.

---

 — 2026-11-24 — *The help icon, shared*
### Changed
- **The help-icon rule moves into the family's fidelity block.** 1.1.2 fixed the (?) icons in Settings in the
  terminal's own stylesheet; the same leak was in Vyāpti's, Pragyam's, Arthagati's and Nivesa's hints, so the
  rule now lives in the block every member shares, and the terminal's copy goes. Nothing on screen changes.

---

## [Terminal 1.1.2] — 2026-11-24 — *Settings and the axes on Paper*
### Fixed
- **Settings is a panel of the app's own.** No other member of the family opens a dialog, so nothing
  painted one: Streamlit drew it from its static dark base, near-black on Paper, with near-white help
  icons and close button, native-dark unchecked boxes, and a tab-strip fade running from black to
  white. It is now the app's surface, hairline and ink in both appearances, its title in the reading
  face. Each checkbox reads as the option it is, in sentence case (Nivesa's style) rather than as an
  uppercase caption.
- **Help icons show on Paper.** Their ring was drawn with Streamlit's own near-white stroke at 60%,
  whatever their colour; the stroke now follows the colour, the family's quiet ink.
- **The charts' axes read on Paper.** Tick labels and axis titles were near-white, painted by
  Streamlit's Plotly template from its dark base over the layout's font, as the legends were. Every
  axis now names its colours: the page's axis tone, the zero line in the panel's hairline, gridlines
  only. The fan's price axis writes prices in full (27,000, not 27k), as the tables do.

---

 — *The family's mark and tab*
### Fixed
- **The browser tab reads like every member's.** It said "Anumaan · Terminal" beside a "◈" glyph;
  it now says "ANUMAAN | Chart Terminal", the family's "NAME | Descriptor", beside Tattva's cobalt
  ring-and-line icon, in the same bytes as every member's.
- **The mark is the family's.** Under ANU**MAAN** the command bar wrote "अनुमान · terminal"; every
  member's mark carries its name in Devanagari alone, so it now reads "अनुमान".

---

## [Terminal 1.1.0] — 2026-11-23 — *Into the family*
### Added
- **The family console.** `terminal/logger_config.py` is the console every member of the Pragyam family
  shares, byte for byte. Loading a chart now writes its trace to the terminal: the request (symbol, interval,
  the script's inputs), five numbered, timed steps (Looking Up the Symbol, Loading Bars, Running Anumaan,
  Building the Volume Profile, Quoting the Watchlist), a result card (symbol, last price and change, bars,
  exposure, risk, the cone, the profile, the watchlist), the chart's notices, and a closing line with the time,
  warnings and errors. Before, it printed nothing but Yahoo's own errors. A chart already traced (same symbol,
  interval and inputs, no refresh) prints nothing again when a tab or a control reruns the page; yfinance's
  output and Python warnings are routed into the run as dimmed lines instead of raw stderr; the masthead prints
  once per process.
- **The family progress card.** A chart loads under the family's card instead of two spinners: four phases
  (Symbol & Bars, Anumaan Engine, Volume Profile, Watchlist), each step named as it runs, the bar only ever moving
  forward. A fallback or a failure clears it.
- **The family footer**, under the chart library's attribution: © year · Anumaan · @thebullishvalue · version ·
  the time in IST.
### Changed
- **Paper first.** The terminal opens on Paper, and the appearance control reads Paper · Slate, as every
  member's does.
- **The bottom panel's charts hover like the family's.** The tooltip is the panel's own surface in the data face,
  and says what it points at. The fan printed a price as "26.0977k" and "Cone(10, …)"; it now reads "High · in 10
  bars · 26,097.70 (+2.95%)", the close by date, and each stop with its distance. Exposure against buy and hold
  printed raw floats ("6.132423%") and cut "Following exposure" to "Following ex…"; it reads "+6.1%" under the
  series' full names. The two histograms named a bin "−1 - −0.501" and gave whole percentages; they now read
  "−1 to −0.5σ · This state 11.2% · Every state 12.0%", and the surprise chart names its clipped end bins (below
  −2.875, above +2.875). Dates read 17 Aug 2009; risk's rank reads "95 of 100".
- **Every negative number carries the family's typographic minus** (−2.71, not -2.71): the panels' tables and
  headers, the script's table and the tapes' words, the watchlist, the chart's status lines and its price scale.
  Zero carries no sign.
### Fixed
- **Number inputs follow the appearance.** Position size's Equity and Risk per trade, and the numeric inputs in
  Settings, kept near-black steppers on Paper, from Streamlit's static dark base. They are now Nivesa's single
  input well: one border, the field and the steppers inside it, the steppers ruled off by a hairline and painted
  from the app's tokens in both appearances.
- **One rule per table row.** Streamlit's markdown table drew its own rule on every row, from the same dark base
  (near-white on Paper), against the cell's hairline. The cells now carry the only rule.
- **The charts' legends read on Paper.** Streamlit's Plotly template paints a legend from its own dark base, over
  the layout's font: "Every state", "This state", "Buy and hold", "Risk rank" were near-white (250, 250, 250) on
  the white panel, all but invisible. The legend's colour is now named, as in every member.
- **The watchlist fits a 320px phone.** There the frame is 298px, and four columns cut the prices ("25,349…") and
  the changes ("−1,483…"). On a frame under 340px the absolute change steps aside and Chg% carries the move, in
  its colour; 390px and up keep all four.
- **The chart's type is on the family's scale.** The pane's status line was 11.5px and the script's table 10.5px,
  between the family's tiers; both are now 11px.
### Checked
- Paper and Slate at 1920, 1440, 1194, 1024, 834, 390 and 320px, every tab: no colour from Streamlit's native
  base left on either appearance, nothing wider than the page, no console errors. What the family scan still
  reports is by design: the watchlist's descriptions and the panel headers' context end in an ellipsis where they
  run out of room. Type is on the family's tiers, in its two faces, Inter and JetBrains Mono.
### Docs
- The README in the family layout, the indicator's research and reading guide in `docs/GUIDE.md`, the family's
  proprietary `LICENSE` (the three Pine scripts stay under the Mozilla Public License 2.0, as their headers say),
  the family `.gitignore`, and this changelog.

---

## [Terminal 1.0.0] — 2026-11-23 — *The terminal*
### Added
- **A Streamlit chart terminal running the script**, ported to Python bar for bar (`terminal/engine`) and drawn on
  TradingView's open-source Lightweight Charts 5.2.1, on the family's design system. First built as Pramana ·
  Terminal, then renamed with the script.
- **The layout of a trading terminal.** A command bar (instrument, quote, change on the previous session, market
  state, as of); a one-row toolbar in three groups (symbol search and interval; the Anumaan pane and volume;
  refresh, Settings and appearance); the chart beside a rail with the watchlist and the Symbol box; and a bottom
  panel arranged by a trader's questions: Plan, Forecast, Audit, Events. Every panel's height is arithmetic, so
  side-by-side panels meet within a pixel.
- **Settings read from `anumaan.pine` itself**: the same labels, defaults, options, limits, groups and tooltips,
  all 45 inputs.
- **The watchlist**, curated to the TradingView list in sections (India, United States, Commodities, Crypto,
  Recent), as a two-way component with folding sections.
- **It says what went wrong.** Intervals Yahoo lacks for a symbol are dimmed; a symbol with no data keeps the last
  one that loaded; Yahoo's lagging daily bars for NSE and BSE indices are repaired from the hourly bars; the
  chart's conditions are notices under the toolbar, events are toasts. A tab that fails to draw says so while the
  others draw.
- **Every screen.** Desktop, tablet (1100px and below) and phone (640px and below) layouts in one order and one
  spacing rhythm, 40px controls on touch screens, and no sideways scroll from 320 to 1920px.

---

## [Script 2.7] — 2026-11-23 — *Anumaan*
### Changed
- Renamed to Anumaan (`pragyam.pine` stays, identical apart from the name). The forward cone is off by default.
  The script runs on the last 5,000 bars, so daily charts with decades of history stay inside TradingView's time
  limit.
### Fixed
- **The volume profile.** Its row search halved with `(lo + hi) / 2`, which Pine v6 makes fractional: rows went in
  out of order, and POC, VAH and VAL stood at an older session's values while the histogram showed this one. The
  profile is now built only over the stretch it draws from, with about sixteen intrabars per chart bar. No engine
  number changed.

## [Script 2.6.1] — 2026-11-23
### Changed
- Faster, with the same output.

## [Script 2.6] — 2026-11-13 — *The second interface audit*
### Changed
- On the chart the volume profile is the focal element and the cone is consulted; the tapes are green and red
  again. The column-flip signals were tested with tape, risk, midline and VWAP filters (`research/flips.txt`).
  On 17 Nov a pre-registered hyperparameter study kept every default.

## [Script 2.5] — 2026-11-12 — *The first interface audit*
### Changed
- Hierarchy, layout and wording, then the colour system.

## [Script 2.4] — 2026-11-12 — *Pragyam*
### Changed
- Renamed Kasauti → Pragyam, and the palette first set by meaning: gold for risk and nothing else.

## [Script 2.3] — 2026-11-12
### Changed
- The presentation closed: status line, line weights, column colours, a compact table. Stop asymmetry and VWAP
  tested (`research/observations.txt`).

## [Script 2.2] — 2026-11-12
### Added
- The landing band's midline, with its record (`research/midline.txt`).

## [Script 2.1] — 2026-11-12
### Added
- The volume profile, ported from Pragati. An experiment between 2.0 and 2.1 ("Maryada": touch probabilities on
  profile levels, unified tapes, Pragati's palette) was set aside; it remains at commit `7c5340a`.

## [Script 2.0] — 2026-11-11
### Added
- The tapes, a trend-aware cone, a stepped exposure dial, and a wider study.

## [Script 1.0] — 2026-11-11 — *Kasauti*
### Added
- The indicator: calibrated risk, exposure and a self-audit on the chart it is on.

---

## Pragati — 2026-11-02
- `pragati.pine`, the original multi-timeframe conviction oscillator, added. It is unchanged since; it was the
  direction of thought and the benchmark.
