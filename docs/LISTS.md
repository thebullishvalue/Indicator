# Watchlist, search, alerts and workspace: what was wrong, and what was changed

Written on 25 Dec 2026 for terminal 1.14, after using each in a browser, with two tabs and with two separate browsers at once.
Research, not advice.

## Work that was lost

My list and the alerts are each kept as one value, and a page wrote the copy it had been drawn with. Any other page's change was
overwritten:

| Done | Before | Now |
|---|---|---|
| Add NIFTY to My list in one tab, SPX in another | Only SPX was left | Both |
| Set an alert in one tab, then in another | Each tab saw only its own, and the last one written was kept | Both, in both tabs |
| Join another workspace that has alerts of its own | This browser's alerts were dropped, though the page said they were merged | Both sets |

A page now reads the workspace's copy before each change, and once a minute. Two servers writing the same list within seconds
of each other can still collide: the later write is kept.

## Alerts

- The form opened at the last price with "Crosses above", so adding it as offered fired it at once. The direction now
  follows from the price typed, and a price already reached is refused. Arming a fired alert again had the same fault.
- Only the last price was checked, once a minute, with a page open. A spike between checks, or a cross while the terminal was closed and
  price had since returned, was never reported. Five-minute bars since the alert was made are now read too. Tried on 1,644
  alerts set 1% from price along the last 60 days of NIFTY, BANKNIFTY, RELIANCE and BTC-USD, it named the same bar as an
  independent check every time. In 589 of them price had crossed and come back by the end, which a page opened then would not
  have reported before. One: NIFTY at 25,922.81, set on 11 Dec at 11:25 IST, crossed at 14:05 that day, and back at 25,263.65.
- They were only shown inside the page. The browser can now notify you while another tab or window is in front.

Limits: nothing runs while no page is open, so an alert is late, not live, in that case. Yahoo keeps about 60 days of
five-minute bars. The bar an alert was made in is not counted, so a spike in its first five minutes can be missed.

## Search

60 queries were typed into it. These found nothing, or the wrong thing first, and now find the right one: `bank nifty`, `nifty50`,
`l&t`, `nse:tcs`, `tcs.ns`, `tatamotors`, `relaince`, `zomato`, `bank hdfc`, `hourly`, and every drawing tool, indicator and chart command (`measure`, `rsi`,
`trend line`, `full screen`, `snapshot`). Foreign shares such as `apple` are still one step away, through Yahoo's search.

## Measure

It was on the drawing rail and worked, behind an icon that looked like "expand", and the search did not know it. It has a ruler,
a labelled button above the chart, a place in the search, and shows the volume traded as well.

## Workspace

- An export could not be put back. It can now, after saying what the file holds.
- A mistyped key opened an empty new workspace. It now says that no workspace has that key.

## Watchlist

- My list keeps the order you drag it into, on a computer. A phone has no drag; sort by a column there.
- When Yahoo gives no quotes the list stays, so it can still open symbols. It used to vanish.
