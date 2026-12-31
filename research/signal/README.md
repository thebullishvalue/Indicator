# An up / down signal from the five readings: the results

**Verdict: the signal missed the bar fixed in [PROTOCOL.md](PROTOCOL.md).** The trend tape is the only reading that leads anything. DOWN (weaker than the market)
held on both later samples, UP only on the 500 most liquid shares. The protocol said nothing would be drawn if it failed; the owner had asked for an
indication, so it exists as a switch that is **off** until someone turns it on, with these numbers on it. The script calls UP *stronger* and DOWN *weaker*, which is what was measured, and draws the state as a rail under the trend tape.

2,559 NSE shares, daily, 2006 to 24 Dec 2026, dead ones included. Checks first: the published pull-back result came out again (+1.48% / +0.82% against
+1.49% / +0.88%), and 99.99% of 1.68 million returns are Vyapti's.

## How the five move together (rank correlation, 2017-26; 2007-16 is much the same)
| | Histogram | Trend | Ladder | Risk | Risk momentum |
|---|---|---|---|---|---|
| **Histogram** | 1 | 0.31 | **0.84** | 0.04 | 0.04 |
| **Trend** | | 1 | 0.44 | 0.00 | -0.01 |
| **Ladder** | | | 1 | 0.04 | 0.03 |
| **Risk** | | | | 1 | 0.31 |
| **Risk momentum** | | | | | 1 |

Two families: direction (histogram, ladder, trend) and risk (risk, its momentum). The histogram and the ladder are nearly one reading. The histogram has
forgotten itself in 10 sessions; the trend still correlates 0.85 with itself after 21. A high histogram today still shows in the trend 21 sessions later (0.33), as it must: the trend contains that move. The reverse is 0.03.

## What each was followed by (21 sessions, against the group's average; t in brackets)
| | 2007-16 | 2017-26 |
|---|---|---|
| Trend strong up / up | +1.52% (2.9) / +0.06% (0.2) | +1.07% (3.1) / +0.34% (2.0) |
| Trend flat | -0.55% (-2.7) | -0.53% (-5.3) |
| Trend down / strong down | -1.40% (-4.0) / -2.61% (-3.1) | -0.92% (-4.8) / -1.43% (-1.7) |
| Histogram above / below the band | +0.12% (0.5) / -0.86% (-3.1) | -0.25% (-1.4) / -0.26% (-1.6) |
| Ladder rungs above / below | +0.34% (1.9) / -0.57% (-2.9) | -0.13% (-0.9) / -0.29% (-2.9) |
| Risk stressed | -0.43% (-2.6) | -0.25% (-2.3) |
| Risk momentum rising | -0.13% (-1.1) | -0.20% (-2.2) |

Together: all ten pair matrices are in `out/map_pairs.csv`. In the four that hold the trend, it mostly decides the sign and the other reading shades it. The interplays that kept
their sign in both decades: a strong trend with the histogram **below zero** (+2.25%, +1.20%), and a down-trend with **stressed** risk (-1.77%, -1.62%). Of 139 full
combinations with enough days, 81% kept their sign from one decade to the next (`out/map_combinations.csv`).

## Choosing, on 2007-16, each year judged by the others
| Score | Top fifth less bottom fifth, 21 sessions | t |
|---|---|---|
| Trend alone (**chosen**) | +2.66% | 3.7 |
| Five weights | +2.71% | 3.5 |
| Weights, squares and products | +1.50% | 2.7 |
| Table of words | +1.05% | 1.9 |
| Points | +1.00% | 2.1 |
| Boosted trees (ceiling) | +1.12% | 2.4 |

## The test, once
| | UP | DOWN | UP less DOWN | All / UP / DOWN shares themselves |
|---|---|---|---|---|
| Ranks 1-500, 2017-26 | +0.58% (2.9) | -0.87% (-5.1) | +1.46% (4.4) | 1.3% / 1.9% / 0.5% |
| Ranks 1001-1500, 2007-16 | -0.42% (-0.4) | -1.22% (-2.4) | +0.37% (0.3) | 0.5% / 1.0% / -0.2% |
| Ranks 1001-1500, 2017-26 | +0.66% (1.3) | -0.88% (-3.6) | +1.61% (2.7) | 2.1% / 2.8% / 1.2% |

| Bar | Result |
|---|---|
| 1. The gap has t ≥ 3 in all three | **missed**: 4.4, 0.3, 2.7 |
| 2. UP t ≥ 2 in both late samples | **missed**: 2.9, 1.3 |
| 2. DOWN t ≤ -2 in both late samples | met: -5.1, -3.6 |
| 4. Own returns in the right order in all three | met |

The early half of ranks 1001-1500 could not have settled anything: it held 1 to 17 shares with all five readings a day in 2010-14, and 144 UP marks in all. That is
a fault of the design, found afterwards; the bar stands as written.

**Also reported.** The five weights did a little better than the trend alone on the test samples (gaps 1.54%, 1.08%, 1.98%), but the rules chose before the test and the
difference was not tested. The bar the state starts on had no dependable edge (UP +0.51%, t 1.9, on the liquid shares; -1.75%, t -2.8, on the smaller ones): it is a
state, not an entry. On weekly bars DOWN held (-0.81%, t -3.1, 2017-26) and UP did not (+0.20%, t 1.3). On 109 markets outside NSE shares, neither side showed anything
(+0.22%, t 0.8; -0.05%, t -0.2). No costs are taken off. The 500 most liquid had been read by earlier studies, so that sample is not fresh evidence.

One amendment, made before the test and written in the protocol: weights are fitted within dates. The first run (`out/choice_first.csv`) chose the same score.

## Reproduce
```
SANKET=<sanket checkout> SANKET_STORE=<its v35 store>/splits python3 readings.py five.npz     # 1 minute, 4 cores
export SIGNAL_DATA=five.npz
python3 check.py <vyapti-data checkout>
python3 map.py; python3 choose.py; python3 judge.py; python3 wider.py <folder where ../fetch.py ran>
```
