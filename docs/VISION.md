# The terminal: what it should be, and how that is measured

Written on 25 Dec 2026, before the work it describes (terminal 1.11). Each principle has a source, a measurement of the
terminal as it was (1.10.0), and a target. A change that serves none of them is not made.

**In one line:** a trader reaches any instrument in two seconds without touching the mouse, never loses their place, and can
trust that every number on the page agrees and is current.

| | Principle | Source | 1.10.0, measured | Target |
|---|---|---|---|---|
| 1 | **Any instrument from the keyboard.** Start typing anywhere and the search is there; suggestions come as you type | TradingView: typing a symbol opens the search, a digit changes the interval, arrows walk the watchlist [1] | Typing does nothing; no suggestions in the box; only `/` works | Suggestions within 0.1 s of a key; every action reachable by name |
| 2 | **Natural names work** | NSE's own list of securities [2] | `RELIANCE` ends on a page with no chart and no watchlist | Every NSE symbol or company name opens; nothing ends on an empty page |
| 3 | **Never lose the user's place** | Bloomberg: even moving a button disrupts its users [3]; consistency and predictability first [4] | A theme change, a toggle or a refresh resets the zoom; a progress card pushes the page down on every change | Zoom kept; nothing on the page moves while a chart loads |
| 4 | **Within the limits of attention**: 0.1 s feels instant, 1 s keeps the train of thought [5] | Nielsen Norman Group | Interval 1.3-2.0 s to idle, symbol 1.8-3.0 s, theme 1.2-1.5 s | An answer to every click in 0.1 s; a chart seen before redrawn within 1 s |
| 5 | **One truth.** The same instrument shows one price everywhere | The exchange's official close | SENSEX 82,179.20 in the chart and 82,141.19 in the watchlist; Midcap 100 off its official close in both | The official price in the header, the chart and the watchlist |
| 6 | **Alive.** While a market is open the page keeps itself current | Every live terminal; Streamlit's timed fragments [6], Lightweight Charts' realtime updates [7] | Prices stand still until you click | Quotes each minute, the last candle with them, new bars by themselves, never while you draw or replay |
| 7 | **The chart first, on a phone too** | The chart is what the page is for | On an iPhone 13 the chart starts 340 px down a 664 px screen | Within 250 px |

## 1.11.0, measured

Both versions on the same machine, one after the other, the same steps, each on a cold start (25 Dec 2026, markets closed
except crypto). One run each, over Yahoo's network, so read differences under 0.2 s as noise.

| Until the page is idle | 1.10.0 | 1.11.0 |
|---|---|---|
| First chart | 5.6 s | 5.2 s |
| Reload | 2.2 s | 1.6 s |
| Interval | 1.3-1.8 s | 0.9-1.3 s |
| Symbol from the watchlist, first time | 2.7-3.0 s | 1.8-1.9 s |
| Symbol from the watchlist, seen before | 1.7 s | 1.1 s |
| Paper / Slate | 1.2-1.4 s | 1.0-1.2 s (noise) |

| | Target | Result |
|---|---|---|
| 1 | Search within 0.1 s, all by name | **Met** when the page is idle: 7-30 ms. While a chart is being drawn it can take up to 0.2 s. All commands and tabs open by name |
| 2 | No dead ends | **Met.** An unknown name opens NIFTY and says so |
| 3 | Zoom kept, nothing moves | **Met**, through theme, toggle, refresh and new bars |
| 4 | An answer in 0.1 s; a chart seen before within 1 s | **Partly.** A bar at the top answers every symbol, interval and toolbar change at once. Seen before: 0.5-1.0 s to the chart, up to 1.2 s to idle. A new symbol's chart takes 0.6-2.1 s, most of it Yahoo |
| 5 | One official price | **Met** on the six instruments compared |
| 6 | Alive | **Met** on Bitcoin: the header moved and a new 1-minute bar came within 50 s; a replay and a zoomed view were left alone |
| 7 | Phone chart within 250 px | **Met**: 242 px |

## Not done, and why

- **Tabs drawn only when opened.** It would end each run about half a second sooner, but a tab now opens in under 0.1 s because
  it is already drawn, and the chart is on the screen before the tabs are. Opening one would then take a round trip.
- **Tick-by-tick prices, depth, order entry.** Yahoo's quotes are delayed and carry no depth. They need a paid, authorised feed
  (Kite Connect's data plan, for one), which is a separate decision. Tick-by-tick prices came in the seventh round, on your own computer.
- **Moving off Streamlit.** The chart, the search and the watchlist already run in the browser; what remains on the server is
  the script's calculation, about 0.3 s a chart.

## Second round (terminal 1.16): the whole day, not the parts

Written before its work, on 25 Dec 2026, after 1.12 to 1.15 had audited each part alone. This time a day was simulated from end
to end: four screen sizes, going back, scanning, no Yahoo, an accessibility checker (axe-core).

| | Principle | Source | 1.15.0, measured | Target |
|---|---|---|---|---|
| 8 | **Back goes back.** | Baymard: people expect Back to return the view they came from [8] | Back changes the address and leaves the chart | The chart before, on its interval |
| 9 | **The chart fits the screen it is on** | Principle 7, on a laptop too | A fixed 796 px: a 1366x768 laptop hides its last 179 px, the dates among them; 1440x900 hides 47 | The whole chart and the tabs' names on every desktop screen |
| 10 | **Scan before you look.** The script's reading on a whole list at once | TradingView's watchlist table view, with risk and technical columns [9] | One symbol at a time | A section read in a few seconds, each number the same as on its own chart |
| 11 | **Fail softly.** No Yahoo, no crash | Principle 5: say what is shown | With a saved history at hand, the page ends in a Python error | The saved chart, said to be saved |
| 12 | **Readable by everyone** | WCAG 2.2, 4.5:1 for text [10] | Panel subtitles at 4.16:1 | No contrast failure |

### 1.16.0, measured

| | Target | Result |
|---|---|---|
| 8 | Back returns the chart before | **Met.** Three steps back and three forward over two symbols and two intervals: the right chart each time, in 0.6 to 2.2 s |
| 9 | The whole chart on every desktop screen | **Met** at 1366x768, 1440x900, 1920x1080 and 2560x1440 (551, 683, 863 and 1,100 px tall), the tabs' names below it. Two charts in one column keep 740 px between them, so a laptop scrolls for the second |
| 10 | A section in a few seconds, the same numbers | **Met.** The Board: 8 instruments in 2.4 to 5.8 s the first time. Its words and exposure are checked against the chart's own table by a test |
| 11 | No crash without Yahoo | **Met** with Yahoo cut off: a saved chart opens and says it is saved; a symbol with none says Yahoo is not answering, where it said the symbol has no data |
| 12 | No contrast failure | **Met** on the main page and the Board, in both appearances. Text inside the charts was not checked |

Found on the way and fixed: with several charts, 1.15.0 set them 12 px below the watchlist's top.

Not done: a Board of all of NSE (2,663 shares would take Yahoo many minutes; Sanket scans NSE each night), and colour-blind candle
colours (every change also carries its sign, and hollow candles tell direction without colour).

## Third round (terminal 1.18): the first minute, and what the eye meets

Written before its work, on 25 Dec 2026. The terminal opened as a new reader opens it: cold, from a link, on a laptop, a large
screen and a phone; then every tab and dialog looked at side by side.

| | Principle | Source | 1.17.0, measured | Target |
|---|---|---|---|---|
| 13 | **A link opens what it names** | Principle 2 | `?symbol=RELIANCE` ends on an empty page: 1.16's guard for a silent Yahoo also stopped a plain name being looked up | The share |
| 14 | **Nothing moves on the first load either** | Cumulative Layout Shift [11] | The chart is drawn, then jumps 109 px up when the progress card leaves, up to 3 s later | 0 px |
| 15 | **The candles get the chart** | Principle 7 | On a phone the candles take 32% of the chart's width and blank space the rest; on a laptop 69%. The volume profile is drawn in bars, and keeps 58 to 74 of them | Over half on a phone, over 75% on a laptop |
| 16 | **One fact, one colour, readable** | WCAG 4.5:1 [10]; consistency [4] | A fall is one red in the header and the tabs, another in the watchlist and the Board, at 3.89:1: 113 and 40 cells under the standard | One pair of colours, none under |
| 17 | **Say it once** | Tufte's data-ink; Bloomberg on hiding complexity [3] | The header gives a third of its room to the interval (shown twice below it), a count of bars and the profile's source; the day's and the year's range sit in a box that takes 134 px from the watchlist | The header holds what a trader reads; the watchlist gets the room |
| 18 | **The answer before the evidence** | Progressive disclosure [12] | The script's reading is spread over three tabs and the chart's margin, in its own words (ladder, state, rank) | A few plain sentences, first on the first tab, the same numbers as the tabs |
| 19 | **Forms the width of a form** | Consistency [4] | Dialogs in four widths, 500 to 1,280 px; an alert's price field is 510 px wide | One width, but for the Board's table |

### 1.18.0, measured

| | Target | Result |
|---|---|---|
| 13 | A link opens what it names | **Met.** `?symbol=RELIANCE` and `?symbol=TCS` open the shares; a name nobody has says so and shows NIFTY. With Yahoo cut off the page still says Yahoo is not answering |
| 14 | 0 px | **Met.** The chart is drawn at its final place and never moves; the card leaves first |
| 15 | Over half on a phone, over 75% on a laptop | **Met.** 52% at 390 px, 77% at 1440, 84% at 1920. The profile has its own scale beside the last bar, 3.6 px a step (1.1 on a phone), and does not swell when the chart is zoomed in. Between the two, less: 68% at 820, 70% at 1200 |
| 16 | One pair of colours, none under 4.5:1 | **Met in Paper:** the watchlist and the Board take the page's green and red, checked by a test; the last cell, a description on the selected row at 4.28:1, was darkened. Slate uses the family's pair (5.9:1 and 5.1:1); the checking tool cannot read text in its see-through frames. Candles keep TradingView's colours |
| 17 | The header holds what a trader reads | **Met.** Day range, 52-week range and volume in the header. The watchlist takes the chart's whole height on a desktop, 134 px more. The Symbol box shows on tablets and phones only, six rows instead of eight |
| 18 | A few plain sentences, the same numbers | **Met.** The Reading, first on Overview; a test checks it against the script's own table |
| 19 | One width | **Met.** Every form 720 px, the Board 1,080 |

Found on the way and fixed: at 1,200 px the toolbar ran 84 px past the page; the profile's price tags covered each other when close;
a tablet broke the performance figures in two; a phone's Board opened on prices with the reading off its edge; five oscillator rows
were stretched to the height of ten averages.

Not done: the unlabelled − and + of number fields and the file field are Streamlit's own.

## Fourth round (terminal 1.19): whole tasks, and one number everywhere

Written before its work, on 25 Dec 2026. Each everyday task done from start to finish (find a share, set an alert, write a ticket,
click fast), the same number read wherever it appears, and instruments off the beaten path: a coin at 0.000003, a currency, an index
without volume, a new listing.

| | Principle | Source | 1.18.0, measured | Target |
|---|---|---|---|---|
| 20 | **One number, one form** | Consistency [4] | India VIX is 12.65 in the header, 12.66 on the chart and 12.6550 in the list. Shiba Inu is 0.00000 everywhere and its Plan fails: three places decide a price's decimals, each its own way | One rule, used by all; four figures for any price |
| 21 | **A control shows what it is set to** | Visibility of system status [4] | The Plan's Side shows neither Long nor Short on most visits, while the ticket is worked out for a long | The side always lit |
| 22 | **A page can be scrolled from anywhere** | Lightweight Charts' own setting for this [13] | On a phone the chart fills two thirds of the screen, and a swipe up that starts on it moves nothing | The page moves with the finger; sideways still moves the chart |
| 23 | **Nothing of the workshop shows** | Principle 5 | One click on +1% in Alerts prints a developer's warning in the form; a share opened from search is listed as "RELIANCE.NS", twice; "Vol 0" where there is no volume | None |
| 24 | **Colour means what it says** | Principle 16 | The Audit prints a 53% loss in green, for being smaller than its rival's | A loss is never green |

### 1.19.0, measured

| | Target | Result |
|---|---|---|
| 20 | One rule, four figures for any price | **Met.** One function decides, and a test holds it. India VIX is 12.6550 in the header, the chart and the list; Shiba Inu is 0.000003220 and its Plan draws |
| 21 | The side always lit | **Met.** Lit on the first visit on all of five charts tried on 1.19, through five clicks (a click on the lit side leaves it) and a change of symbol. A button that cannot be pressed yet is faded: Add alert looked ready with no price to add |
| 22 | The page moves with the finger | **Met.** The same swipe moves the page 235 px from the header, the chart and the pane; sideways moves the chart by 26 bars and the page not at all |
| 23 | None | **Met.** No warning in the form; the share is "RELIANCE, Reliance Industries Limited" in the list, the Board and the search; no volume line without volume |
| 24 | A loss is never green | **Met.** The Audit's drawdown is plain, with its rival's beside it |

Looked at and right: a chart opens in 0.4 to 0.8 s once the server is warm and 1.6 to 2.0 s cold, an interval in 0.5 to 1.2 s, a form in 0.3 to 0.5 s; five
symbols clicked in a second end on the last one; an alert survives a reload; the price, the forecast range and the exposure agree across
the header, the list, the Reading, the Forecast and the Plan on NIFTY, Reliance, gold, bitcoin and India VIX.

Also: a phone's Symbol box is shorter, so its tabs start 84 px sooner. They are still a screen and a half down, below the chart and the
watchlist. Contrast was checked again in Paper: no failure, the one cell left over from 1.18 included.

## Fifth round (terminal 1.21): trust

Written before its work, on 25 Dec 2026. The numbers on screen worked out again from raw prices with separate code; two tabs of one browser;
five readers at once; a long session; links and notes written to break the page.

| | Principle | Source | 1.19.0, measured | Target |
|---|---|---|---|---|
| 25 | **A tab is its own** | What was asked for is what opens (user control [4]) | With SBIN open, a link to ITC in a second tab turned into SBIN: the browser repeats its greeting until it is answered, and the repeat took the first tab's layout over the link | Each tab keeps its chart, however the greetings fall |
| 26 | **The tab's name carries the price, always** | Principle 5: what a trader reads out of the corner of an eye | A second tab, or a reload, ended named "ANUMAAN, Chart Terminal": a later run reset the title and nothing set it again | The symbol and price on every tab |
| 27 | **A note is what was typed** | Visibility of system status [4] | An alert's note `**b** $x$` is shown bold and as mathematics (markup in it is shown, never run) | Shown letter for letter |
| 28 | **The server has room for everyone** | Streamlit Community Cloud gives an app 0.078 to 2 cores and 690 MB to 2.7 GB [14] | 470 MB after ten charts, 670 MB after five readers; most stores of answers had no upper limit. A chart costs the server 0.9 s of work, 0.76 s of it in the tabs, a third of that the Audit's | Every store has a limit; the Audit's cost halved |
| 29 | **The exchange named is the exchange opened** | Accuracy before all: the wrong listing is a wrong price; Yahoo's table of exchange endings [15] | `LSE:VOD` opens Vodafone's New York listing, in dollars, under London's name; `CRYPTO:BTC` a fund at $22 | The named exchange's listing, or a plain "not known" |
| 30 | **Everything can be reached from the keyboard** | WCAG 2.1.2, no keyboard trap [16] | Tab opens the search at the symbol box, and leaving it returns to the top of the page: the intervals, Settings, the chart and the tabs cannot be reached | Tab walks the whole page |
| 31 | **A button does what it says** | Visibility of system status [4] | The workspace's Export gives no file and no message: it reads the session where Streamlit has none | A file, and the file restores |

29 to 31 were found while the first four were being tested, and written down before they were built.

### 1.21.0, measured

| | Target | Result |
|---|---|---|
| 25 | Each tab keeps its chart | **Met.** Two tabs opened together, half a second apart and four seconds apart: each kept its own share, and changing one left the other |
| 26 | The symbol and price on every tab | **Met.** In the same three runs |
| 27 | Shown letter for letter | **Met.** In the list, and in the message when the alert fired on a live Bitcoin price |
| 28 | Every store has a limit; the Audit's cost halved | **Met.** The Audit takes 131 ms (was 326), a whole chart 722 ms (was 901). Memory climbs to 540 MB over the first 24 charts, the limit, and 24 more add 35 MB. Visits come on top (Streamlit keeps a closed one for two minutes): the server stood at 820 MB after the day's tests, under a third of the most it is given |
| 29 | The named exchange's listing, or "not known" | **Met.** 16 exchanges abroad and in India, the US ones, coins and currencies; a share on each was quoted by Yahoo. An unknown one is named in the message |
| 30 | Tab walks the whole page | **Met.** Search, intervals, toolbar, chart, drawing tools and watchlist in order. A press, Enter, the down arrow or a letter opens the search |
| 31 | A file, and the file restores | **Met.** Four charts exported from one browser opened in another. A test refuses any download that would fail the same way |

Looked at and right: returns, averages, RSI, MACD, drawdown, value at risk, beta and correlation, worked out again from raw prices for Reliance,
NIFTY and Apple; hostile links and notes (nothing ran); 30 charts by five readers at once, none wrong; replay, which leaves the chart as it was;
four charts at once; drawing by touch; both CSV files.

Not solved: five readers starting in the same second waited 19 s for their first chart here, where the browsers shared the server's own
machine. Most of a chart's work is still in tabs nobody may open. Streamlit 1.52 draws every tab on every run, and drawing one only when
opened would add a wait to each tab, so it was left.

## Sixth round (terminal 1.22): the line people have

Written before its work, on 26 Dec 2026. Every earlier round was measured on a machine beside the server. This one puts a real line between
them (1.6 Mbit/s and 150 ms, Lighthouse's phone on a slow 4G [17]), then takes the line away, and follows a thumb down a phone.

**In one line:** the terminal feels the same in a train as at a desk: the chart comes first and quickly, the page says so when it cannot reach
its server, and every part of it is one tap away.

| | Principle | Source | 1.21.0, measured | Target |
|---|---|---|---|---|
| 32 | **Send only what is new** | Lighthouse on payloads and its slow 4G [17]; HTTP caching | One click on a share sends 2.5 MB: 336 KB is the chart's own program, the same every time, 1.2 MB is prices as text, 469 KB one chart in the Audit. On the slow line the next share takes 12.0 s, the first page 21.8 s | A share under 0.7 MB; its chart within 4 s on the slow line, and no slower on a fast one |
| 33 | **Say when the line is down** | "Inform the user when a change in state occurs" [18]; visibility of system status [4] | Offline, a click marks the new share in the list while the chart stays on the old one, and nothing says why | A plain line within 3 s, what happens to the click, and gone when the line is back |
| 34 | **One tap to any part, on a phone** | A bar of three to five destinations [19] | The tabs start at 1,378 px of an 844 px screen, below a list that takes the swipe for itself | Search, chart, watchlist and analysis one tap away from anywhere |
| 35 | **The server keeps what it needs** | Principle 28 | Each chart kept for reuse holds 3.7 MB of numbers it will only send as text | A tenth of it |

### 1.22.0, measured

| | Target | Result |
|---|---|---|
| 32 | A share under 0.7 MB; its chart within 4 s on the slow line; a fast one no slower | **Met.** The chart's program is a file the browser keeps, its prices travel packed (0.33 MB for 1.2) and are unpacked in the browser [20], comments are left out of the stylesheets, and the Audit's 20-year chart draws every 4th day. The slow line: 3.3 and 2.2 s (was 12.0), a share seen before 0.9 s, the first page 11.5 s (was 21.8). A fast line: 0.7 to 1.5 s, as before. Where a host strips the line's own compression: 4.6 and 3.7 s |
| 33 | A plain line within 3 s, and gone when the line is back | **Met.** Offline is said within 3 s, and the click made meanwhile opened its chart on return. Killing the server showed something worse, Streamlit's message to a developer over the whole page ("Is Streamlit still running?"): the same line stands in its place. After a restart the page came back on its share and its tab by itself |
| 34 | Search, chart, watchlist and analysis one tap away | **Met.** A bar under 640 px. A share tapped in the list now brings the chart into view; it used to change a screen above |
| 35 | A tenth of 3.7 MB | **Met.** 0.33 MB for each chart kept |

A chart costs the server a fifth less than on 1.21 (530 to 426 ms, both run in turn on one machine). Five readers arriving in the same second are
no better off: 5.1 s to the first chart on both. The 19 s written under 1.21 was a slower day on the same machine, so only numbers taken side
by side are compared here. Looked at and right after the change: replay, four charts, an export restored elsewhere, two tabs, Paper and Slate, and
the contrast of everything new.

Not done: the first page on a slow line is still 11.5 s, most of it Streamlit's and Plotly's own files, sent once and then kept by the browser.

## Seventh round (terminal 1.29): the market itself

On 29 Dec 2026. Every price so far was Yahoo's, delayed, and India's futures were missing. Zerodha's Kite CLI [21] gives an account holder's own
computer live prices without a paid plan.

**In one line:** where Kite is signed in, the chart moves with the market, trade by trade; where it is not, nothing is different.

| | Principle | Source | 1.28.0 | Target | 1.29.0, measured |
|---|---|---|---|---|---|
| 36 | **A trade moves the candle** | Kite's stream [22]; `update()` for the last bar [7] | A quote a minute | On the screen within 0.1 s, each at its own price | **Met.** 30 ms from the page hearing a trade to the drawn candle (95 in 100 within 42 ms), 134 of 134 at the exchange's price; closed bars the same as the exchange's to the last digit |
| 37 | **The chart is never loaded again** | Principle 6 | A new page every few minutes | Grows in place; the view, replay and drawings stay | **Met.** The same chart through new bars, a page run, a change of tab and a broken line. The script has read a new bar 1.8 s after it opens |
| 38 | **All of India's market** | Kite's instruments | No MCX, no index futures | Found by the names TradingView uses | **Met.** GOLD1!, NIFTY1!, single contracts, options |
| 39 | **Say whose prices these are** | Visibility of system status [4] | "Yahoo" throughout | Source and state on the page; no chart lost when Kite is | **Met.** Signed out in mid-session: Yahoo's prices in 13 s, an MCX chart stands at its last trade, live again 47 s after signing in |
| 40 | **Without Kite, nothing changes** | | | No new request, port or word | **Met.** |

At about 300 trades a second over 13 symbols the page kept 50 frames a second.

**1.29.1, looked at again.** 37 was not met over an hour: every new bar moved the view by one. It is now held through new bars and readings, both at the last bar
and scrolled back. Tried with trades stamped for the next day: before the open, the first trade, a gap, the last minute, after the close, a new week. The page with its
live line blocked follows the minute's quotes. A new bar takes the page 70 ms.

**1.29.2, a third look.** What was tried this time: every tab on an MCX contract, an option and an index future; the search; one symbol after another quickly; drawing and
panning while bars open; a silent line; a computer waking. The header showed one symbol's price under another's name in 3 of 29 states over three clicks; now 0 of 33.
Finished bars matched the exchange's in 177 looks of 177.

**1.29.3, a fourth look.** The sessions were taken from memory and were out of date: they are now NSE's own
([closing auction session](https://www.nseindia.com/static/products-services/closing-auction-session)) and MCX's
([Zerodha's notice](https://zerodha.com/marketintel/bulletin/459705/revision-in-commodity-market-trading-hours-from-november-02-2026)), by date. An alert on a spike of
one trade is told in 0.5 s. A replay of 20 seconds on a live chart did not move, and the chart was whole again after it.

**1.30.0, speed.** Click to painted chart, and to a page ready for the next click, in milliseconds. One run each on the same machine with four
cores and no graphics card, so a figure can be off by a few hundred:

| With Kite | 1.29.3 | 1.30.0 |
|---|---|---|
| First page | 4,080 / 13,640 | 2,125 / 4,927 |
| A new symbol (four of them) | 1,699 to 5,624 / 4,893 to 6,405 | 1,436 to 1,750 / 2,612 to 2,884 |
| A symbol seen before | 1,570 and 2,087 / 2,126 and 2,560 | 986 and 1,193 / 1,045 and 1,261 |
| 15 minutes, new · 5 minutes, again · daily, new | 1,779 · 1,343 · 2,871 | 1,083 · 865 · 956 |
| Slate · Paper | 2,417 · 1,477 | 959 · 903 |
| **On Yahoo:** a new symbol (two) · seen before · daily, new | 3,984 and 2,723 · 1,621 · 3,761 | 1,721 and 1,707 · 840 · 1,135 |

| | Principle | Source | 1.29.3 | Target | 1.30.0, measured |
|---|---|---|---|---|---|
| 41 | **Something answers within 0.1 s, the chart within 1 s** | Response times [5] | 1.6 to 2.1 s for a symbol seen before | Under 1 s | **Partly.** 0.8 to 1.2 s. A new symbol is 1.4 to 1.8 s |
| 42 | **Never an empty box** | Principle 3 | The chart's frame blank for 0.8 s | The old chart until the new one paints | **Met**, in one chart and in four, both themes |
| 43 | **Do the work somebody is looking at** | Principle 32 | 1,510 of the server's 1,760 ms went on tabs out of sight, and nine charts in the browser | Only the open tab | **Met.** A tab opens in 0.05 to 0.25 s; the first Risk of a symbol takes 1.3 s, for its long history |
| 44 | **A change costs what it changes** | MDN on `:has()`: do not anchor it on the body [23] | 24 ms for any change on the page | Under 1 ms | **Met.** 0.1 ms |
| 45 | **Ask before the click** | A pointer that rests 65 ms is a click half of the time [24] | | The bars there at the click | **Met.** 6 ms to load them, for 200 to 600 |

What a tab costs is now paid when it is opened: a tab was there at once before. The numbers in every chart are the ones 1.29.3 drew, compared value by value.
`tests/test_speed.py` holds 43 to 45.

**1.31.0, arithmetic of symbols.**

| | Principle | Source | Before | Target | 1.31.0, measured |
|---|---|---|---|---|---|
| 46 | **What a trader watches is a symbol**, a spread or a ratio too | TradingView's spread charts [25] | One symbol a chart | A formula wherever a symbol goes | **Met** in the search, Compare, My list, the Board, alerts, layouts, links and replay |
| 47 | **A formula's candle is what it traded at**, not a sum of highs | The same: made of 1-minute bars, then put together [25] | | Every bar the same as worked out by hand | **Met.** 24,995 5-minute bars of 24,995, five formulas, against a separate calculation |
| 48 | **Say nothing rather than something meaningless** | Fifth round: trust | | No percent readings of a price near zero | **Met.** Under a tenth of the prices in it, or below zero |

A formula new to the server opened in 2.1 s and 4.5 s, one seen before in 1.1 s; each symbol in it is a request, and Kite allows three a second. The tenth in 48
is this terminal's own choice: below it, 1% in one symbol moves the formula ten times as much. Not the same as TradingView's: from 15 minutes up, bars are made
of 5- and 15-minute ones, so a high or a low can miss a moment inside those. TradingView's own can change on a reload for a like reason [25].

## Building a formula (1.32.0)

The owner could not build one by clicking: a click on a name opened its chart. And one contract of a future could not be found by what it is called.

| | Principle | Source | Before | Target | 1.32.0, measured |
|---|---|---|---|---|---|
| 49 | **A choice says what it does**: opening a symbol and using it in a formula are two acts | TradingView has signs in its symbol search [26] | A click on a name always opened it | Build, change and open a formula with the mouse alone, or the keys alone | **Met**, on a laptop and a phone: **+** or `Tab` uses, a click or `Enter` opens |
| 50 | **A contract is what a trader calls it** | Name and month, as it is said aloud | `crude oil mini feb` found nothing | Found by name and month, inside a formula too; never another month | **Met.** A month that is not listed is said, and nothing opens |
| 51 | **A formula is as long as it needs to be** | TradingView stops at ten [25]; Kite answers three requests a second [21] | Ten; thirty took over 45 s | Thirty, in the time its requests need: 10 s | **Met.** 11 s the first time, against the stand-in for Kite |
`tests/test_formula.py` holds 46 to 48.

## How the page moves (1.33.0)

The owner's words: still jerky at a change of look, of symbol and of formula, and a formula of thirty funds stuck the page. Eighteen operations were timed and filmed
frame by frame, with Kite and without.

| | Principle | Source | Before | Target | 1.33.0, measured |
|---|---|---|---|---|---|
| 52 | **The server does nothing while somebody waits** | Streamlit clears all memory after each run unless told not to [27] | 210 ms a run in which everything stood still; 250 ms from a click to the first answer | Under 100 ms to the first answer | **Met.** About 50 ms; 287 MB after fifty changes of symbol, as after ten |
| 53 | **Nothing moves that was not asked to** | A shift under 0.1 is good [11] | 0.2 to 2.8 at most clicks | Under 0.1 at every one | **Met.** 0.04 at most, over 36 measurements |
| 54 | **What the browser can do, it does at the click** | 0.1 s feels like one's own hand [28]; a filter turns light to dark and keeps the hues [29] | A change of look took 0.7 s, through a grey frame | Within 0.1 s | **Met**: under 80 ms, on one chart, four charts and a phone |
| 55 | **A wait under a second is left alone; a long one says how long** | No sign needed under 1 s; past 10 s, how far it is [28] | Each click paled the chart; thirty symbols said nothing for 10 s | No flicker; a count and a way out | **Met.** Pales after half a second; Cancel is back in 0.35 s |
| 56 | **The last click comes first** | Kite's three requests a second [21] | 9.9 s for a symbol after a formula given up | Not behind what nobody waits for | **Met.** 3.5 s |

One hitch is left: as a new chart is put together the page draws no frame for 0.12 to 0.2 s (the old chart stands still meanwhile), on this machine without a graphics card.
`tests/test_motion.py` holds 52 to 56.

Measured with the real Kite CLI 0.3.2 against a stand-in for Zerodha's servers that speaks their formats, on one machine. **Not measured:** a real Zerodha
account, for which `scripts/kite_check.py` was written. Not done: market depth, which the stream carries and no part of the terminal shows.

### Second pass (1.33.1)

What 1.33.0 brought in was tried where it had not been: on a phone, with windows open, on a reload, with four charts, and with a formula given up for another.

| | Principle | Source | Before | Target | 1.33.1, measured |
|---|---|---|---|---|---|
| 57 | **What is done with goes away by itself** | A popover closes at a click outside it or at Escape [30]; Streamlit closes a window by running the page again [31], and takes it away when that run ends | A note stayed open over the next symbol; a window stood over the charts for 1 to 4 s after Apply | Gone at the click | **Met.** Notes at once; windows in 0.12 to 0.3 s |
| 58 | **The page opens as it was left** | A page should not show a flash of the wrong colours [32] | Slate opened light, then turned | The first styles are the right ones | **Met for the terminal's own page**, on a device that has chosen a look. Streamlit's empty page before it is light for 0.3 s here, longer on a slow line |
| 59 | **One height for the header, on a phone too** | A shift under 0.1 is good [11] | 0.23 between a symbol with a note and one without | Under 0.1 | **Met.** 0.00 from the header at 390 px, 91 px high for every symbol, at 340 px too |

`tests/test_motion.py` holds 57 to 59. The hitch at a new chart, above, is as it was.

### What a click costs (1.33.2)

Two versions side by side, NIFTY and BANKNIFTY in turn at five minutes, everything already asked for; the line is a stand-in for a home connection to Streamlit Cloud,
10 Mbit/s and 60 ms there and back.

| | Principle | Source | Before | Target | 1.33.2, measured |
|---|---|---|---|---|---|
| 60 | **What is kept is cheap to take out again** | Streamlit copies what it keeps out of its cache with pickle, at every use [33] | 290 ms of the server's work a click, 130 of them copying small tables | Under 100 ms | **Met, just.** About 100 ms; the copy takes under 1 ms |
| 61 | **Only what is new is sent** | Sound is kept without loss as what a guess from the samples before got wrong [34] | 264 to 339 KB a chart; 0.79 s from click to chart on the line | A third less | **Met.** 165 to 227 KB; 0.60 s. Every number comes back exactly |

`tests/test_wire.py` holds both, and runs the page's own code on what is sent. Not better: the hitch of about 0.13 s as a new chart is painted, the first visit, which is
mostly Streamlit's own files, and thirty symbols from Kite, which wait for its three requests a second.

Second pass (1.33.3). The legend's reading was sent with three digits and rounded again to two, so it left the tabs' by a hundredth in 5% of bars; it is sent as it is shown.
Six charts of 1.33.1 and 1.33.3 were compared point by point and are the same drawing. Four people clicking at once: nine charts in ten are sent within 0.59 s, from 0.79.
Four live pages with nobody clicking take 5% of one core. A tab left open while the app is updated draws itself anew in about 0.3 s and is live again. The Risk tab's first
opening with Kite took 1.6 s, the Board's 2.4; now 0.44 and 2.1.

[1]: https://www.tradingview.com/charting-library-docs/v29/getting_started/Shortcuts
[2]: https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv
[3]: https://www.bloomberg.com/company/stories/how-bloomberg-terminal-ux-designers-conceal-complexity
[4]: https://www.bloomberg.com/ux/2020/08/11/consistency-more-than-just-a-buzzword/
[5]: https://www.nngroup.com/articles/powers-of-10-time-scales-in-ux/
[6]: https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
[7]: https://tradingview.github.io/lightweight-charts/docs/api/interfaces/ISeriesApi#update
[8]: https://baymard.com/blog/back-button-expectations
[9]: https://www.tradingview.com/support/solutions/43000771546-watchlist-advanced-view-mode/
[10]: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
[11]: https://web.dev/articles/cls
[12]: https://www.nngroup.com/articles/progressive-disclosure/
[13]: https://tradingview.github.io/lightweight-charts/docs/api/interfaces/HandleScrollOptions
[14]: https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app
[15]: https://help.yahoo.com/kb/finance/SLN2310.html
[16]: https://www.w3.org/WAI/WCAG22/Understanding/no-keyboard-trap.html
[17]: https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md
[18]: https://web.dev/articles/offline-ux-design-guidelines
[19]: https://m1.material.io/components/bottom-navigation.html
[20]: https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream
[21]: https://github.com/zerodha/kite-cli
[22]: https://kite.trade/docs/connect/v3/websocket/
[23]: https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Selectors/:has
[24]: https://instant.page/
[25]: https://www.tradingview.com/support/solutions/43000502298/
[26]: https://www.tradingview.com/charting-library-docs/latest/customization/Featuresets/
[27]: https://github.com/streamlit/streamlit/blob/1.52.2/lib/streamlit/runtime/scriptrunner/script_runner.py
[28]: https://www.nngroup.com/articles/response-times-3-important-limits/
[29]: https://developer.mozilla.org/en-US/docs/Web/CSS/filter
[30]: https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using
[31]: https://docs.streamlit.io/develop/api-reference/execution-flow/st.dialog
[32]: https://web.dev/articles/prefers-color-scheme
[33]: https://docs.streamlit.io/develop/concepts/architecture/caching
[34]: https://www.rfc-editor.org/rfc/rfc9639.html

Sources: TradingView's shortcuts [1], NSE's securities list [2], Bloomberg on its Terminal [3] and on consistency [4], Nielsen Norman
Group on response times [5], Streamlit's fragments [6], Lightweight Charts [7], Baymard on the Back button [8], TradingView's
watchlist table [9], WCAG on contrast [10], web.dev on layout shift [11], Nielsen Norman Group on
progressive disclosure [12], Lightweight Charts' scrolling [13], Streamlit Community Cloud's limits [14], Yahoo's exchanges [15], WCAG on
keyboard traps [16], Lighthouse's slow line [17], web.dev on being offline [18], Material on a bar of destinations [19], MDN on
decompression in the browser [20], Zerodha's Kite CLI [21] and its stream of prices [22], MDN on
`:has()` [23], instant.page on hovering [24], TradingView on spread charts [25] and
on the signs in its symbol search [26], Streamlit's own code [27], Nielsen Norman Group on the three limits of response times [28],
MDN on filters [29] and on popovers [30], Streamlit on its windows [31], web.dev on dark pages [32], Streamlit on its cache [33] and
the FLAC format, RFC 9639 [34].
