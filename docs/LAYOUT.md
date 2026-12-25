# Several charts, and compare: what was wrong, and what was changed

Written on 25 Dec 2026 for terminal 1.15, after using both in a browser on a desktop, a tablet and a phone width, and beside 1.14.
Research, not advice.

## Monthly bars split at a clock change

Found through compare, but true of every monthly chart of a market that changes its clocks (New York, Frankfurt, currencies).
Bars were counted back to the 1st in hours, so the sessions after a change landed an hour off it and became a second bar.

| Monthly bars | Before | Real months |
|---|---|---|
| S&P 500 | 1,347 | 1,188 |
| AAPL | 626 | 553 |
| Gold | 360 | 317 |
| DAX | 535 | 469 |
| EURUSD | 317 | 277 |
| NIFTY, BTC-USD | 232, 148 | the same |

Every monthly reading of the script on those symbols was worked out on the split bars, so they change with this version. The
weekly S&P 500 had one extra bar; the other weekly charts checked had none. The script itself is unchanged.

## Several charts

| | Before | Now |
|---|---|---|
| Click a chart to work on it | Both charts loaded again; outlined after 2.0 to 2.5 s; its zoom, tool and replay were interrupted | Nothing reloads; outlined in 0.1 to 0.25 s. The toolbar and the tabs below still follow a moment later |
| Two browser tabs open | Scrolling a chart in one moved charts in the other | Each tab keeps to itself |
| Crosshair, daily beside hourly | 15 Dec on the daily chart showed 14 Dec on the hourly | The last bar of the same day |
| Crosshair, two exchanges, intraday | Matched by clock time: 15:15 in Mumbai with 15:15 in New York | Matched by the instant |
| Date sync, on opening | The last chart to load set the dates | The active chart does |
| Symbol sync, click another chart | Read in the code: it switched every chart to that chart's old symbol | The symbol stays |
| Go to fewer charts | The chart you were on could be dropped | It stays; the one it displaces comes back with a larger layout |
| Volume profile | Finer on the active chart than on the others | The same on all |
| Phone, two or more columns | Squeezed side by side | Stacked at full width |

Four charts opened in 3.4 s against 2.7 s before, one run each: the others now fetch the finer bars for their profile too.

## Compare

- The compared symbols followed whichever chart you clicked. Each chart now has its own.
- They were lost on a reload. They are now kept with the layout.
- A symbol with no bars on an interval was removed for good. It now stays in the list, with the reason, and is drawn again on
  an interval that has it.
- The same symbol under another name (`RELIANCE.NS`, `NSE:RELIANCE`) could be added twice.

## Still so

- Removing a compared symbol moves the colours of the ones after it.
- Compared prices are each in their own currency; nothing is converted.
- After a compared symbol's market has closed, an intraday chart shows its last close.
