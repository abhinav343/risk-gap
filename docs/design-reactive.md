# Design: a correction that reacts to current volatility

Written 27 December 2026, before any result below was computed. The first study's results on the same data were already known, and they are what prompted this one.

## Question

The first study fixed the forecast on average by multiplying it by the average gap seen so far. That number is nearly the same in a calm month and in a wild one. **If the forecast may also look at how volatile markets are now, how much better does it get, and how far should it believe what it sees?**

## What is already known

- Reacting to current volatility is not a new idea. MSCI's Barra model multiplies its forecasts by a recent average of (squared return / forecast variance), with a half-life of 42 trading days in the short-horizon version ([Menchero, Orr and Wang 2011](https://www.top1000funds.com/wp-content/uploads/2011/09/USE4_Methodology_Notes_August_2011.pdf), section 4.3). It believes that signal fully.
- [Basak, Jagannathan and Ma 2004](https://www.nber.org/papers/w10447) give a version of their minimum-variance correction that puts more weight on recent days.
- What this adds: the degree of belief is learned from the past instead of assumed, and it is compared with no belief and full belief over a century of data. No earlier test of that was found, but the search was short.

## The correction

At each rebalance the portfolio and its forecast `v` stay exactly as before. Only the multiplier changes.

**Signal.** `s` compares recent volatility with the whole estimation window. For each day, average over industries (squared return / that industry's variance in the 252-day window). Then average over the window's days with a 42-day half-life. `s = 1` means volatility now is like the window as a whole, and `s = 2` means the variance is twice as high. All industries are used, not the portfolio's own returns, because the portfolio was chosen to look calm on those days.

**Forecast.**

    forecast = v * c * s^b

`b` is the belief: 0 ignores current volatility and gives back the old correction, 1 believes it fully. `c` closes the average gap. Both are chosen at every rebalance to minimise the loss below over finished months only, starting after 60 months. `b` is not limited to the range 0 to 1.

## Scoring

**Loss:** QLIKE, `R/f - ln(R/f) - 1`, for realised variance `R` and forecast `f`. It is 0 for a perfect forecast, and it still ranks forecasts correctly when the realised variance is a noisy measurement ([Patton 2011](https://doi.org/10.1016/j.jeconom.2010.03.034)). The old correction is exactly the `c` that minimises this loss when `b = 0`, so the comparison is fair to it.

The average of `R/f` cannot be the main score. The old correction already gets 1.00 there and is still poor in single months.

**Main comparison, fixed in advance:** average QLIKE of the learned correction minus that of the old one, for the sample estimator with T = 252 and 21-day holding, over every month the old correction covers (1,183 months, from August 1931). The 95% range comes from resampling blocks of 12 months.

- Range entirely below 0: reacting helps.
- Range includes 0: no clear gain, and that is what the README will say.
- If it wins on QLIKE but the average `R/f` is no longer consistent with 1, both facts go in the headline.

**Also reported, not used to decide:**

1. Full belief (`b = 1`, `c` learned), which is close to the Barra recipe, and a faster-forgetting version of the old correction (average of past gaps with a 12-month half-life).
2. The average `R/f` in calm, middle and wild months, split into thirds by `s`. If the old correction fails by not reacting, it should be too high in calm months and too low in wild ones.
3. The share of months where realised volatility is more than twice the forecast.
4. The path of `b` over time.
5. The other four estimators, the period since 2001, and half-lives of 21 and 168 days.

**Do not aim for 50% of months above and below.** Twenty-one days give a noisy, lopsided variance. Even a perfect forecast would be too high in about 54% of months if returns were normal, and more often with large moves.

## Expected

`b` between 0 and 1, and most of the gain in calm months. A shock after a calm spell, such as 19 February 2020 with 108 times the forecast, should still be missed: nothing in the past days announces it.

## Approaches considered

| Approach | For | Against |
|---|---|---|
| **Learned belief in current volatility (proposed)** | One extra number, contains the old correction as a special case, answers "how far to believe" | Assumes one belief for all conditions |
| Forget old gaps faster | Simplest | Learns from one noisy number a month, so it reacts late. Kept as a comparison |
| GARCH-type model of all covariances | Most complete | Changes the portfolio too, so a better forecast could not be told from a different portfolio. Many more choices |

## Not included

No change to the portfolio weights, no trading strategy, no claim about returns.

## What will be built

- `src/risk_gap/react.py`: signal, fit and loss
- `scripts/react.py`: writes `results/react_*.csv` and one figure. The existing results are not touched
- `tests/test_react.py`: `b = 0` gives back the old correction exactly; with constant volatility `b` comes out near 0; with volatility that comes in spells the loss falls; changing the future does not change earlier forecasts
- One new README section and an updated "Next steps"

## Changes made after seeing results

Recorded 27 December 2026. The method, the main comparison and its settings did not change.

1. **The expectation about `b` was wrong.** It came out at 1.00 (0.71 to 1.28), so full belief, not partial. The other two held: the largest gain is in calm months (average loss down 0.059, against 0.038 in wild months and up 0.016 in between), and February 2020 was missed.
2. **The ranges for calm, middle and wild months** first treated months as independent. They now use the same 12-month blocks as everything else. They barely moved.
3. **Added after the main result:** the 95% range of `b` over all months, and a check that the main result does not depend on the block length (6, 24 and 60 months also give ranges below 0).
4. A 21-day half-life scored better than the planned 42 days (0.289 against 0.302). The planned one stays the headline, because choosing the best after looking would flatter it. With 168 days the range just includes 0 (-0.035 to 0.001).
