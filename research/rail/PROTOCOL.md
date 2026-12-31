# The rail, from scratch: eight readings, each with a job from the literature

Written and committed before any number of this study was computed. It replaces nothing until it wins.

**The owner's question.** The present rail (the trend tape as a state) looks like a trend's maturity, not its start or its continuation. Build the rail again
from the literature, out of the interplay of the histogram, the four tapes, SMA 50, SMA 200 and VWAP.

## What the literature says, and what it makes each reading do
| Finding | Source | Reading, and the sign it gets |
|---|---|---|
| Slow and fast signals agree in a trend and disagree near its turns; an intermediate speed (cut the position when they disagree) beats either | Goulding, Harvey, Mazzoleni (2023), market indices | slow = trend tape; fast = histogram. Four phases: Bull, Correction, Bear, Rebound |
| The distance of a short average (5 to 35 days) from the 200-day one predicts returns beyond momentum, for up to a year, without reversal. India: positive at three cut-offs, significant at one | Avramov, Kaplanski, Subrahmanyam (2021) | SMA 50 over SMA 200 (ours is 50, longer than theirs), close over SMA 200: + |
| Averages of several lengths together beat any one trend | Han, Zhou, Zhu (2016) | trend = the mean of three, not one |
| A path that curves upward is followed by lower returns in the next days to a month, whatever the return was | Gulen, Woeppel (JFQA) | close over SMA 50, ladder: - |
| Last month's return reverses among less traded shares and continues among the most traded | Medhat, Schmeling (2022) | histogram, close over VWAP: - (weak: the sign can go either way) |
| Momentum's risk is forecastable, and high risk is followed by worse momentum; low-risk shares did better in India | Barroso, Santa-Clara (2015); Daniel, Moskowitz (2016); Joshipura (2020) | risk, risk momentum: - |
| Equal weights are hard to beat with fitted ones | the forecast combination literature | blocks with equal weights inside |
| With this much searching, t = 2 is not enough | Harvey, Liu, Zhu (2016) | the bar is t ≥ 3 |
| Momentum has early and late stages, told apart by turnover, "for individual firms ... far less deterministic" | Lee, Swaminathan (2000) | turnover is not among the owner's readings; not used |

## Data
As in ../signal (every NSE EQ share 2006 to 24 Dec 2026, dead ones too, splits and bonuses right). Groups fixed at each month-end by liquidity: **A** ranks 1-500, **B** 501-1000,
**C** 1001-1500. VWAP is the script's on a daily chart: from Monday, hlc3 by volume (volume = traded value / hlc3).
What has been seen before: the tapes on A in all years and on C; the trend tape alone on B. **SMA 50, SMA 200, VWAP and any blend with them on B have not.**
So A 2007-16 chooses, and **B, both decades, is the judge**; A and C 2017-26 confirm.

## The readings in one unit (σ of the script's own forecast)
T, u, ladder, risk rank (-1 to 1) and risk momentum as in ../signal; **mad** = ln(SMA50/SMA200)/(σ√50); **d200** = ln(C/SMA200)/(σ√(200/3));
**d50** = ln(C/SMA50)/(σ√(50/3)); **dv** = ln(C/VWAP)/(σ√(5/3)). Clipped at 3 (u 3.5, risk momentum 0.7), divided by their standard deviation on A 2007-16.
TREND = mean(T, mad, d200). STRETCH = mean(u, ladder, d50, dv). RISK = mean(risk rank, risk momentum).

## Part 1 · The logic
| | Score | From |
|---|---|---|
| L0 | T | the present rail |
| L1 | mad | moving-average distance |
| L2 | TREND | several averages together |
| L3 | TREND - ½ STRETCH - ½ RISK | all eight, signs from the literature, nothing fitted |
| L4 | TREND, halved when the histogram disagrees with it | intermediate speed |
| L5 | the eight with fitted weights (ridge, within dates) | |
| L6 | L5 plus T×u, T×risk, T×risk momentum, mad×d50, T×dv | the interplay, fitted |
| X | boosted trees on the eight | the ceiling; not a candidate |

On A 2007-16: L5, L6, X on years they were not fitted on (63 sessions cut on each side). Top fifth less bottom fifth of the score's own 2007-16 distribution, against the group,
at 21 and 63 sessions. **Chosen: the largest mean of the two t-values.** The two best go to the judge if they are within 0.3 of each other; no more.

## Part 2 · When it starts
M0: starts in the top (bottom) fifth, lasts to the top (bottom) two fifths. M1, the early start: starts already at the two-fifths line if SMA 50 is on the
trend's side of SMA 200, the close is on its side of SMA 50 and risk is not stressed; ends at zero trend.
M1 replaces M0 only if its first 63 sessions after a start beat M0's on A 2007-16 and on B in both decades. Beside it: the part of the move already made at the start.

## Part 3 · Maturity
While the rail is on: is what follows worse when STRETCH (in the rail's direction) is in its top third; when risk is stressed; when it is over 126 bars old? A phase is drawn only if
it is worse on A 2007-16 and, on B, in both decades with a pooled t ≤ -2.

## The bar, once
1. Stronger less weaker, 21 and 63 sessions: t ≥ 3 on B in 2007-16 and 2017-26 pooled, above zero in each, and above zero on A and C 2017-26.
2. Stronger above and weaker below the group, |t| ≥ 2 on B pooled. A side that fails is said to have failed.
3. **Better than the present rail**: the same spread less L0's, same dates, 63 sessions: above zero on B in both decades with a pooled t ≥ 2.
If 3 fails the present rail stays, whatever else is true. Turnover (starts per share a year) is reported.
