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
  (Kite Connect's data plan, for one), which is a separate decision.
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

Sources: TradingView's shortcuts [1], NSE's securities list [2], Bloomberg on its Terminal [3] and on consistency [4], Nielsen Norman
Group on response times [5], Streamlit's fragments [6], Lightweight Charts [7], Baymard on the Back button [8], TradingView's
watchlist table [9], WCAG on contrast [10], web.dev on layout shift [11], Nielsen Norman Group on
progressive disclosure [12].
