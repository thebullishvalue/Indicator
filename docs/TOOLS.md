# The chart's tools, replay and Settings: what was wrong, and what was measured

Written on 25 Dec 2026 for terminal 1.13, after using each tool in a browser on a desktop and a phone. Research, not advice.

## Indicators, against an independent copy of each formula

Up to 5,000 daily bars each of NIFTY, RELIANCE, BTC-USD and NVDA, compared with Pine's reference formulas.

| Indicator | Before | Now |
|---|---|---|
| Parabolic SAR | Wrong on 5% to 11% of bars, by up to 29%: it turned after the clamp to earlier lows and highs, not before | The same on every bar |
| Keltner Channels | Bands up to 0.55% out: an EMA of the range over the channel's length, where TradingView takes its ATR over 10 | The same; the ATR length is an input |
| Supertrend | The same | The same |
| MA, Bollinger, Donchian, RSI, MACD, Stochastic, ATR, ADX, CCI, OBV | Not checked | The same, on made-up bars (EMA, population deviation) |

`tests/test_studies.py` repeats this on every push. During market hours the indicators also stood still while the last bar
moved; they now follow it.

## Replay

| Found | Now |
|---|---|
| Any redraw (a theme, Volume, an alert, new bars) ended the replay and lost its trades | It resumes at its bar with its trades, for the browser tab, and never goes back in time |
| The magnet snapped to bars the replay was hiding | It reads only the bars shown |
| The snapshot printed today's prices over a chart cut months earlier | The replay bar's, with its date and the word replay |
| Closing with a trade open left that trade out of the result | It is closed at the replay bar and counted |
| On a phone the result was never shown | Shown over the chart |

On a change of interval the replay stands on the last bar that had closed by then, so a weekly chart does not give away the
rest of the week. **Random bar** starts from a bar you did not choose, and the bar shows what buying and holding made since.

Limits: fills are at the close with no costs or slippage, so a real result would be worse. The page's header, tabs and
watchlist still show today.

## Drawing tools

- Text and ink-coloured lines kept the theme's hex, so a note written on Paper all but vanished on Slate. Ink is now a name.
- The text tool's box lost its first keys to the page's search on a desktop.
- Undo was emptied by any redraw, and there was no redo.
- A long's stop could be dragged above its entry, and the ratio still looked sound.
- On a phone the selected drawing's bar ran off both edges.

## Settings

Every input was run at both its limits, and every option of every list, on NIFTY: 66 cases, none failed. The 80% cone held
79% to 80% of the time whatever the horizon, the learning rate or the regression. A cone set to 50% held 50%, and one set to 98% held 97%.

The dialog did not show what had been changed, left inputs live that nothing was reading, and gave eleven no explanation.
Edits left by Cancel could still be in the fields when it was next opened. Plan's risk per trade did not follow a change in Settings.

## Found on the way

- Every tab showed an error in place of its content when a figure moved by 1,000 or more: the thousands separator was read back as
  part of the number. NIFTY on W, at +2,134.25, was one such chart.
- With several indicator panes open, the dividers between them took the clicks meant for the menu above.

## Left as they are

- Replay does not hide the header or the tabs. Recalculating the whole page at each step would make it too slow to play.
- The drawings hold no lock, group or template: not needed until someone keeps dozens on a chart.
