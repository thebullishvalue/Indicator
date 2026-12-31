# An up / down signal from the five readings: what will be tested, and what decides

Written and committed before any number of this study was computed.

**The owner's question.** Take the pane's five readings (the surprise histogram and the four tapes), work out how they move together and
what each combination was followed by, and give `anumaan.pine` an up / down indication if one is earned.

## What is already known, and so is not evidence here
Earlier studies (docs/GUIDE.md; Sanket v20 to v39) read these on the NSE's 500 most liquid shares: a strong trend tape is followed by
better-than-market months; flips of the histogram, the ladder and "early turn" setups by nothing; the pull-back mark by a small gain. The 500
most liquid, 2017-26, is therefore only partly unseen. No study here has looked at the **third 500** (liquidity ranks 1001-1500).

## Data
- NSE's own daily files, 2006 to 30 Dec 2026, every EQ share that ever traded (dead ones too), bonuses and splits put right (Sanket v35's store).
- Vyapti's archive (closes only, from Jul 2016; no open, high or low, which the risk forecast needs): an independent check of the returns.
- Groups fixed at each month-end from what was known then: **A** = liquidity ranks 1-500, **C** = ranks 1001-1500.
- **W**: the ~150 markets of research/fetch.py that are not Indian shares (US shares, indices, commodities, currencies, crypto, bonds).
- Readings: the terminal's port of the script, default settings, each share's own bars. A reading is used only once all five are ready.

## The five readings, as numbers and as the script's words
| | Number | Words |
|---|---|---|
| Histogram | u, clipped at 3.5 | below the band / below zero / above zero / above the band |
| Trend | T, clipped at 3 | strong down (≤ -1.5) / down / flat (within 0.5) / up / strong up (≥ 1.5) |
| Ladder | mean stretch, clipped at 3 | rungs below / inside / rungs above |
| Risk | rank in 500 bars, 0-100 | calm / normal / stressed |
| Risk momentum | 10-bar log change, clipped at 0.7 | falling / steady / rising |

## Outcomes
A signal is read at a close and acted on at the next session's close. Main horizon 21 sessions; 5, 10, 42 and 63 beside it.
**Relative**: the return over the group's equal-weight average. **Own**: the share's plain return. Averages are taken per date first, then over dates;
t is Newey-West with the horizon's lags.

## Part 1 · The map (description; decides nothing). Group A, 2007-16 first, 2017-26 beside it
Correlations (rank, pooled and within a date), partial correlations, how long each lasts, which leads which; each reading's tenths; each pair's
matrix (all ten); every combination of words with enough days.

## Part 2 · Choosing, on group A 2007-16 only
| | Score |
|---|---|
| S1 | the trend tape alone |
| S2 | the five numbers added with weights |
| S3 | S2 with squares and all ten products (the interplay) |
| S4 | the words added with points (a score card) |
| S5 | trend words × histogram words × risk words as a table, each cell pulled toward S4 |
| X | boosted trees: the ceiling, never a candidate, as it cannot be drawn in Pine |

Weights are fitted to the relative 21-session return (winsorised at ±50%), each date counting the same. Each is judged on years it was not fitted on (leave
one year out, 63 sessions cut on each side): the top fifth of scores less the bottom fifth. **The simplest score within one standard error of
the best is chosen** (order S1, S4, S2, S5, S3).

**The signal.** UP starts when the score reaches the top fifth of 2007-16 and lasts until it leaves the top two fifths; DOWN the same at the
bottom. Otherwise nothing. The cut-offs are numbers fixed here on 2007-16, not ranks among shares: one chart is enough to draw it.

## Part 3 · The bar, once, on A 2017-26, C 2007-16 and C 2017-26
1. UP less DOWN, relative, 21 sessions: above zero with t ≥ 3 in all three.
2. UP above the market with t ≥ 2, and DOWN below it with t ≤ -2, in A 2017-26 and C 2017-26. A side that fails is not drawn.
3. The chosen score, if it is not S1, beats S1's own signal (UP less DOWN, same dates) in all three and with t ≥ 2 pooled. If not, S1 takes its place and must
   itself pass 1 and 2.
4. On the share's own return: UP above all days, and DOWN below all days, in all three.

If nothing passes, nothing is drawn. **What it may say** depends on DOWN's own return: if a DOWN share still rose on average, the mark means "weaker than
the rest", and the script must say so. W, the horizons, five-year halves and the script's weekly chart are reported and
decide only the wording: where the sign fails in W, the script says that the record is NSE shares'.

## Amendment, before Part 3 was computed
The first run of Part 2 (`out/choice_first.csv`) fitted the weights without taking out what a whole date had in common. Readings move together on market-wide
days, so words that crowd into crashes were misjudged and the blends were handicapped (S1 +2.66%, S2 +2.61%, S3 +1.34%, S4 +1.11%, S5 +0.97%, trees
+1.12%; S1 chosen). Weights are now fitted within dates. Everything else stands. No signal had been read on the judging samples; the map of A 2017-26 had.

Correction: the store ends on 24 December 2026, not 30 December.
