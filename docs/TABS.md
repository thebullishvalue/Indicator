# The bottom tabs: what each claims, and whether it holds

Written on 25 Dec 2026 for terminal 1.12, after reading every tab's code and using each on indices, shares, funds, futures,
currencies and coins. Daily bars from Yahoo, up to 5,000 a chart, unless said otherwise. Research, not advice.

## The order

Security first: **Overview** (what is it), **Financials** (companies only), **Risk** (how it moves), **News** (what is due), **Data**.
Then Anumaan: **Forecast** (how far can it go) → **Plan** (what to do about it) → **Audit** (has it been honest) → **Signals** (what fired).
A tab that cannot speak of an instrument is hidden, not removed, so changing symbol never throws you off the tab you were on.

## What was tested

**1. "Held 80%" is not evidence of skill.** The script widens a band after a miss and narrows it after a hit, so its long-run rate
lands near 80% whatever its skill. The fair test charges for width too: the interval score [1], against the range that held 80%
of the last 1,000 moves. Fourteen instruments, how much better the cone scored:

| Bars | Better on | Range | NIFTY |
|---|---|---|---|
| 5 | 11 of 14 | −1.4% to +8.4% | +3.0% |
| 10 | 8 of 14 | −3.2% to +3.5% | +1.3% |
| 20 | 1 of 14 | −7.9% to +2.9% | −3.3% |
| 40 | 0 of 14 | −18.7% to −3.2% | −18.2% |

So the cone is a short-horizon tool with a small edge, and its 40-bar range is worse than a plain one. The page says so for each chart.
Against a plain range of only the last 250 moves it does better: ahead at 5 bars on all fourteen.

**2. The exposure's Sharpe is not a proven gain.** It beat buy and hold on 9 of 14, but the difference was under 1.5 standard errors on every
one. What it does do is fall less: against the same average size held all the time, its worst fall was shallower on 10 of
14, equal on two, and deeper on gold and the rupee. That is now the comparison shown, and a colour needs more than chance.

**3. The ticket's simulation is honest on average.** On NIFTY it says 2% stopped in 10 bars where the record says 8%, which looked
like a fault. Over 2,072 past days on 14 instruments, using only what was known on each: long, 24% simulated against 20% that
happened in 20 bars; short, 22% against 25%. The gap today is because today's stop is further than usual (2.5σ against 1.9σ), so the
card now shows both. Two other versions (rescaled shocks, risk that changes along the path) improved the score by under 2% and
were not adopted.

**4. Reach a price.** On eight instruments, asked of past days with only the history before each, 10 bars:

| Said | Happened | Cases |
|---|---|---|
| 14% | 14% | 5,277 |
| 27% | 28% | 3,203 |
| 47% | 51% | 592 |
| 56% | 55% | 3,436 |
| 63% | 61% | 1,386 |

**5. Signals.** On NIFTY and Reliance, daily, none of the twelve was followed by anything beyond chance. With twelve looks, about two charts
in five would show one past two standard errors by luck, so the bar is 2.9.

## What was wrong, and is fixed

| Tab | Was | Now |
|---|---|---|
| Plan | Two different numbers both called "Long stop" | "Trailing stop" for the ticket, "Script's long stop" for the script |
| Plan | The exposure's trend half cut a short in a downtrend | Only the risk half speaks of a short |
| Plan | A lot of 1 on an index; no fractions of a coin; 10 lakh in every currency | NSE's lots, contract sizes, fractions, one equity per currency |
| Plan | "None" with no reason | The equity one lot would need |
| Plan | Silent about results inside the horizon | Says when they are due |
| Plan, Audit | The exposure shown on hourly bars with no caveat | Says it was made for daily and weekly bars |
| Forecast | "Bars from now" only | The date each horizon ends |
| Audit | Amber at 3 points off, whatever the sample; green for 0.63 against 0.62 | Starred or coloured only past chance |
| Signals | A 300-row log that repeated its own sentences | What followed each signal, then the figure on each bar |
| Signals | Counted the bar still forming | Finished bars only |
| Overview, Risk | Two definitions of one year | One |
| Overview | An empty statistics panel on an index or a coin | Technicals at full width |
| News | No stories on Reliance | Twelve |

## Known and left

- Each horizon learns its width alone, so a longer range can be narrower than a shorter one on a side (1-5% of bars). The script is
  ported bar for bar, so the page flags it instead of changing it.
- Dates count weekdays and know no exchange holidays.
- The equity you type lasts for the visit. It is not written to your workspace, which anyone holding its link can read.

[1] Gneiting and Raftery, [Strictly Proper Scoring Rules, Prediction, and Estimation](https://doi.org/10.1198/016214506000001437), JASA 2007.
