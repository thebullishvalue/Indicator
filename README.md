<div align="center">

# ANUMAAN

**अनुमान** · *inference*

Calibrated Risk · Stops · Exposure · Self-Audit · Volume Profile

[![Version](https://img.shields.io/badge/version-1.33.1-2B5FD9)](CHANGELOG.md) [![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)](terminal/requirements.txt) [![Streamlit](https://img.shields.io/badge/streamlit-1.52.2-FF4B4B)](terminal/requirements.txt) [![License](https://img.shields.io/badge/license-proprietary-6B7280)](LICENSE) [![Pragyam Family](https://img.shields.io/badge/pragyam-family-0F1217)](#the-pragyam-family)

</div>

> It forecasts only what can be forecast, and keeps a record of whether each forecast came true
> on the chart it is on.

## Overview

*Anumaan*, from *anumāna* (अनुमान), inference: knowing what cannot be seen from what can, as smoke tells of fire. It is
one TradingView indicator (Pine v6) and a chart terminal that runs it, ported to Python bar for bar.

It answers three questions for the chart it is on, and then tests its own answers:

1. **How far can it go?** A cone for the close 10 bars ahead that holds 80% of the time.
2. **Where am I wrong?** A stop level that is touched within 10 bars 20% of the time, and the position size that goes with it.
3. **How much should I hold?** An exposure dial between 0 and 1.

It does not call direction. On 151 instruments over 25 years, nothing on a single chart led the next ten bars in a way
that held in all three eras tested; risk did, forecast out of sample with a log R² of 0.71. So Anumaan forecasts risk,
states it as probabilities, and turns it into a cone, stops, a size and an exposure. The [guide](docs/GUIDE.md#why-it-does-not-call-direction)
has the study.

Built with Streamlit, TradingView's open-source Lightweight Charts and Plotly. Prices from Yahoo Finance, delayed; on your own computer, live from
Zerodha's Kite, MCX included, once its free Kite CLI is signed in.

## What It Does

| Part | What it is |
|---|---|
| `anumaan.pine` | **The indicator.** The pane, the tapes, the cone and stops, the volume profile and the table, in one script. The only data it requests is the chart symbol's own lower timeframe, for the profile |
| `terminal/` | **Anumaan · Terminal.** The script running in a Streamlit chart terminal, drawn on Lightweight Charts, with a watchlist and a bottom panel that audits it on the chart in front of you |
| `research/` | The data fetch, the Python reference for the script, and the study behind every number in the guide |
| `pragyam.pine` | The same script under its earlier name, Pragyam. Identical apart from the name; kept so charts that use it keep working |
| `pragati.pine` | **Pragati**, the original multi-timeframe conviction oscillator. Unchanged; it was the direction of thought and the benchmark |

**The terminal** is laid out like a trading terminal: a command bar, a toolbar, the chart beside a watchlist rail, and a
bottom panel arranged by the questions a trader brings to a chart. The chart has a drawing rail (trend lines, channels,
Fibonacci, long and short positions, measure, text and more), thirteen indicators, six chart types, range presets and
snapshots; symbol search finds any stock, fund, index, future, currency or coin Yahoo carries, up to four symbols can be
compared on the chart, and My list keeps your own symbols at the top of the watchlist. Bar replay plays the chart forward
from any bar, with the script as it stood then, and paper trades. Up to four charts share the screen, each on its own symbol and interval with the crosshair synced, and
price alerts ring on any symbol. Drawings (per symbol), indicators, layout, theme, Settings, My list and alerts are kept in a workspace that
opens on any device, stored in a private repository, anumaan-data, which also keeps each symbol's daily history so a cold start asks Yahoo only for what is new.

| Tab | Question | Contents |
|---|---|---|
| **Plan** | What do I do now? | A ticket after VAAYDO: side, entry at the next open, a trailing stop on the script's stop, size, range in R · the ticket on 4,000 paths at today's risk · its outcomes beside its record on this chart · risk and exposure over time · the level ladder |
| **Forecast** | How far can it go? | The four horizons as a fan and a term structure · the stops' record here · what followed the current state |
| **Audit** | Has it been honest here? | Calibration by horizon, risk regime and trend · every surprise in band widths · the exposure against buy and hold · the ledger |
| **Signals** | What changed, and when? | Every alert condition as it fired, filterable by kind |
| **Overview** | What is this instrument? | Anumaan's reading in plain sentences · performance 1W to 5Y · key statistics · profile · technicals on this chart's bars |
| **Financials** | What does the business earn and owe? | Income statement, balance sheet, cash flow (annual or quarterly) · margins and growth · the earnings record and next date |
| **Risk** | How does it move, and with what? | Volatility · drawdowns · value at risk and expected shortfall · beta and correlation · return spread · seasonality |
| **News** | What is said, and what is due? | Headlines · the earnings calendar · dividends and splits |
| **Data** | The numbers themselves | The bars with Anumaan's series beside them, and every bar as a CSV |

Its settings are read from `anumaan.pine` itself, all 45 inputs. The [terminal's page](terminal/README.md) covers every
screen size, what it does when something does not go as asked, and how faithful the port is.

## Quick Start

```bash
pip install -r terminal/requirements.txt
streamlit run terminal/app.py
```

To ask for a password, set `[auth] password` in the app's secrets ([how](terminal/README.md#workspace-and-data-store)).

Python 3.10+. On TradingView, open the Pine Editor, paste `anumaan.pine` and add it to a chart. To reproduce the study,
see the [guide](docs/GUIDE.md#reproduce).

## Project Structure

```
anumaan.pine         the indicator (Pine v6)
pragyam.pine         the same script under its earlier name
pragati.pine         the original conviction oscillator, the benchmark
terminal/            the chart terminal
  app.py             the page: command bar, toolbar, chart and rail, bottom panel, footer
  logger_config.py   the family console (shared byte for byte with every member)
  engine/            the script ported bar for bar: engine, volume profile, table and words,
                     palette, Yahoo data
  ui/                the family's design system (theme.css, theme.py), the terminal's layout
                     (terminal.css), components, panels, the chart payload, and static/
                     (the Lightweight Charts renderer and the watchlist component)
research/            the data fetch, the Python reference, the study and its outputs
docs/                the guide and the images
```

## Documentation

| Document | What it covers |
|---|---|
| [Guide](docs/GUIDE.md) | The indicator: why it does not call direction, the tapes, what the study measured, the observations since, what it does not do, its chart interface, how to read it, its status, and how to reproduce every number |
| [Terminal](terminal/README.md) | The terminal: what is on the screen, what it does when something goes wrong, every screen size, how faithful the port is, what it is built on, its files |
| [Changelog](CHANGELOG.md) | Every release of the terminal and the script, newest first |

## The Pragyam Family

Twelve Streamlit applications built on one design system and one set of components, so a
panel, a table, a chart or a number reads the same in each.

| Product | What it is |
|---|---|
| [**Tattva**](https://github.com/thebullishvalue/Tattva) | Cross-asset fair value, with a call only where its own record supports one |
| [**Nishkarsh**](https://github.com/thebullishvalue/Nishkarsh) | Nifty 50 inference: a top-down forecast and bottom-up breadth, read as one |
| [**Arthagati**](https://github.com/thebullishvalue/Arthagati) | Valuation-anchored market sentiment, tested on data it never saw |
| [**Vyapti**](https://github.com/thebullishvalue/Vyapti) | Market breadth: where participation stands, which way it moves, and what that has meant |
| [**Aarambh**](https://github.com/thebullishvalue/Aarambh) | Fair value for the NIFTY 50 PE, how unusual the gap is, and what that has been worth |
| [**Pragyam**](https://github.com/thebullishvalue/Pragyam) | Portfolio curation that spreads risk rather than predicting returns |
| [**Sanket**](https://github.com/thebullishvalue/Sanket) | A momentum book to run, and two tested signals to read |
| [**Vaaydo**](https://github.com/thebullishvalue/Vaaydo) | An F&O trade screener on option positioning, with futures tickets |
| **Anumaan** · *this repository* | A chart terminal: calibrated risk, stops and exposure, audited on the chart it is on |
| [**Nivesa**](https://github.com/thebullishvalue/Nivesa) | A bond portfolio ledger: cost, yield, duration and cashflows across accounts |
| [**Samhita**](https://github.com/thebullishvalue/Samhita) | A portfolio tracker: live prices, performance and risk against the benchmark |
| [**Swing**](https://github.com/thebullishvalue/Swing) | A portfolio tracker for the swing book, on the same engine as Samhita |

## License

Proprietary. © 2026 @thebullishvalue. All rights reserved. The source is visible here
for reference only: viewing it grants no right to use, copy, modify or distribute it.
See [LICENSE](LICENSE).

The three Pine scripts (`anumaan.pine`, `pragyam.pine`, `pragati.pine`) are the exception:
each is published under the Mozilla Public License 2.0, as its header states.

## Disclaimer

Anumaan is a research and decision-support tool, not investment advice. Nothing it shows is
a recommendation to buy or sell any security, and past or measured results do not guarantee
future ones. Every decision made with it is your own.

---

<div align="center"><sub>© 2026 @thebullishvalue · Part of the Pragyam product family</sub></div>
