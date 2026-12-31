# The rail, from scratch: the results

**Verdict: the present rail stays, and gains one phase.** Eight readings with jobs from the literature, seven ways to put them together and an earlier start, chosen on ranks
1-500 in 2007-16 and judged once on ranks 501-1000 ([PROTOCOL.md](PROTOCOL.md)). The finalists worked about as well as the trend tape alone; neither beat it, which was the bar.

NSE shares, daily, 2006 to 24 Dec 2026. Excess over the equal-weight group, entry at the next close, no costs, Newey-West t in brackets.

## The eight together (rank correlation, ranks 1-500, 2007-16)
| | Histogram | Trend | Ladder | Risk | Risk mom. | 50/200 | C/200 | C/50 | C/VWAP |
|---|---|---|---|---|---|---|---|---|---|
| Trend | 0.30 | 1 | 0.41 | -0.08 | -0.02 | **0.88** | **0.96** | 0.60 | 0.12 |
| Ladder | **0.84** | 0.41 | 1 | 0.03 | 0.03 | 0.12 | 0.47 | **0.88** | 0.39 |

The averages are not new information: SMA 50 over SMA 200 and the close over SMA 200 are the trend tape again, the close over SMA 50 is the ladder again.
Rank correlation with the next 21 sessions: trend 0.063 (3.6), 50/200 0.060 (3.7), C/200 0.057 (3.3), C/50 0.026 (1.8), risk -0.025 (-2.9), risk momentum -0.009 (-2.3), ladder 0.007 (0.7),
histogram 0.003 (0.3), VWAP -0.002 (-0.3).

## Choosing (ranks 1-500, 2007-16: top fifth less bottom fifth)
| Score | 21 sessions | 63 sessions | Mean t |
|---|---|---|---|
| L0 the present rail: trend | +2.64 (3.8) | +7.65 (4.1) | 3.95 |
| L1 SMA 50 over SMA 200 | +2.39 (3.9) | +6.32 (4.2) | **4.04** |
| L2 three trends averaged | +2.70 (3.9) | +7.78 (4.2) | **4.05** |
| L3 all eight, signs from the papers | +1.83 (3.2) | +4.27 (2.7) | 2.92 |
| L4 trend, halved when the histogram disagrees | +2.09 (3.0) | +5.86 (2.9) | 2.94 |
| L5 eight fitted weights | +1.84 (2.8) | +5.11 (2.6) | 2.72 |
| L6 fitted, with interactions | +1.43 (2.4) | +3.23 (1.8) | 2.08 |
| X boosted trees | +1.52 (3.4) | +2.99 (2.4) | 2.89 |

## The judge (stronger / weaker state, 21 sessions; the last column is 63 sessions, stronger less weaker, minus the present rail's)
| | Present rail | L2 | L2 over the present rail |
|---|---|---|---|
| 501-1000, 2007-16 | +1.08 (3.1) / -0.77 (-1.9) | +1.29 (4.5) / -0.72 (-1.2) | -0.01 (-0.0) |
| 501-1000, 2017-26 | +0.82 (3.4) / -1.23 (-5.8) | +0.72 (3.2) / -1.24 (-6.5) | +0.04 (0.1) |
| 1-500, 2017-26 | +0.58 (2.9) / -0.87 (-5.1) | +0.59 (2.7) / -0.75 (-4.0) | +0.17 (0.5) |
| 1001-1500, 2017-26 | +0.66 (1.3) / -0.88 (-3.6) | +1.07 (1.9) / -0.85 (-3.3) | +0.76 (1.6) |

Bar 1 and 2 passed by all three; bar 3 (better than the present rail) failed by L2 (t 0.1) and L1 (t -0.8). The news for the present rail is good: on ranks 501-1000 both its sides held in
both decades (pooled +0.93, t 4.6; -1.03, t -4.8). L2 starts a third less often (1.0 a year for each share against 1.5), which is worth knowing and is not a reason the protocol gave to change.

## Initiation, continuation, maturity
- **It starts late.** Measured with hindsight, from the lowest close of the 126 bars before to the best of the state, 73% to 77% of the move is behind it at its start.
- **An earlier start did not help.** Letting it start at the two-fifths line when the averages agreed and risk was calm gave a smaller edge in every sample; its first 63 sessions
  were worse on ranks 1-500, so it failed its rule. The papers' trade-off: faster means more false alarms.
- **What follows is still continuation.** The 63 sessions after a start: ranks 501-1000 +2.0% (3.1) / -2.0% (-4.5), ranks 1-500 in 2017-26 +1.0% (2.0) / -1.7% (-2.8). On 1001-1500 the stronger start showed nothing.
- **Age and stretch are no warning.** Neither made what followed dependably worse.
- **Stressed risk is.** Stronger states, 21 sessions:

| | Calm | Normal | Stressed |
|---|---|---|---|
| 501-1000, 2007-16 | +1.72 (5.4) | +1.53 (4.2) | +0.20 (0.4) |
| 501-1000, 2017-26 | +1.80 (4.6) | +1.01 (3.8) | +0.39 (1.1) |
| 1-500, 2017-26 | +0.42 (1.9) | +0.90 (4.7) | +0.44 (1.7) |
| 1001-1500, 2017-26 | +1.31 (3.1) | +0.35 (1.0) | +0.41 (0.4) |

At 63 sessions, stressed less the rest: -2.9% (-3.5) on 501-1000, but -0.3% (-0.4) and -0.1% (-0.2) on 1-500. It passed the rule fixed beforehand, on the judging group; on the most liquid shares it is hardly there.
Weaker states went the other way: stressed risk made them trail by more in every sample (63 sessions, -1.4% to -3.1%). It is drawn as a fainter green and nothing on the red side.

## Limits
- Ranks 501-1000 were new for the averages, VWAP and the blends, not for the trend tape, which two Sanket studies had read there. Only data after 24 Dec 2026 is wholly fresh.
- Two phases outside the protocol were looked at beside it (histogram against the trend; the state close to its end) and are not used. `out/maturity.csv` has them.
- `stress.py` was written after the judge, to see the level and the confirming groups; it changed nothing in the rule.
- The papers mostly study US shares, monthly, or whole markets. Read in the original, for the parts used here: Goulding-Harvey-Mazzoleni (2020 draft), Avramov-Kaplanski-Subrahmanyam (2018 draft), Gulen-Woeppel, Lee-Swaminathan. The others from abstracts.
- Excess over a group is not profit: no costs, and a share that beats a falling group still falls.

## Run
```
SANKET_STORE=<v35 store>/splits SANKET=<checkout> python3 readings.py eight.npz    # about 75 s on four cores
RAIL_DATA=eight.npz python3 choose.py && RAIL_DATA=eight.npz python3 judge.py && RAIL_DATA=eight.npz python3 stress.py
```
