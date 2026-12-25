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
| 6 | **Alive.** While a market is open the page keeps itself current | Every live terminal; Streamlit's timed fragments [6], Lightweight Charts' `series.update` [7] | Prices stand still until you click | Quotes each minute, the last candle with them, new bars by themselves, never while you draw or replay |
| 7 | **The chart first, on a phone too** | The chart is what the page is for | On an iPhone 13 the chart starts 340 px down a 664 px screen | Within 250 px |

## Not done, and why

- **Tabs drawn only when opened.** It would end each run about half a second sooner, but a tab now opens in under 0.1 s because
  it is already drawn, and the chart is on the screen before the tabs are. Opening one would then take a round trip.
- **Tick-by-tick prices, depth, order entry.** Yahoo's quotes are delayed and carry no depth. They need a paid, authorised feed
  (Kite Connect's data plan, for one), which is a separate decision.
- **Moving off Streamlit.** The chart, the search and the watchlist already run in the browser; what remains on the server is
  the script's calculation, about 0.3 s a chart.

[1]: https://www.tradingview.com/charting-library-docs/v29/getting_started/Shortcuts
[2]: https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv
[3]: https://www.bloomberg.com/company/stories/how-bloomberg-terminal-ux-designers-conceal-complexity
[4]: https://www.bloomberg.com/ux/2020/08/11/consistency-more-than-just-a-buzzword/
[5]: https://www.nngroup.com/articles/powers-of-10-time-scales-in-ux/
[6]: https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
[7]: https://tradingview.github.io/lightweight-charts/docs/api/interfaces/ISeriesApi#update

Sources: TradingView's shortcuts [1], NSE's securities list [2], Bloomberg on its Terminal [3] and on consistency [4], Nielsen Norman
Group on response times [5], Streamlit's fragments [6], Lightweight Charts [7].
