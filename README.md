# Risk Gap

A minimum-variance portfolio is built to have the lowest possible risk, and it comes with its own estimate of that risk. The estimate is too low. Over a century of US daily data, the true variance was **2.2 times** the forecast.

This project splits that gap into its causes and tests what closes it.

## What I found

**1. Estimation noise is about half of it.** With one year of history and up to 49 industries:

| Cause | Multiplies the variance by | 95% range |
|---|---|---|
| Estimation noise: 49 industries, only 252 days | 1.50 | 1.50 to 1.51 |
| Large moves | 1.14 | 1.12 to 1.16 |
| Relationships between industries change | 1.17 | 1.13 to 1.22 |
| Overall volatility changes | 1.09 | 0.99 to 1.21 |
| **All together** | **2.19** | 1.98 to 2.44 |

![The gap, cause by cause](figures/split.png)

**2. Waiting for more data does not fix it.** With five years of history the noise nearly disappears (1.08), but the true variance is still 1.53 times the forecast. What is left comes from markets that jump and change.

![The gap against length of history](figures/history.png)

**3. Better estimators help a little, and a simple correction helps a lot.** Shrinking the covariance matrix brings the gap from 2.18 down to about 1.75. Multiplying the forecast by the average gap seen so far, using past months only, brings it to between 1.0 and 1.1 for the sample and shrinkage estimators.

![Honesty of each estimator](figures/honesty.png)

**4. Shrinkage also gives a slightly safer portfolio.** This was the comparison fixed in advance. After trading costs, nonlinear shrinkage had 7% less variance than the sample estimator over 1927 to 2026 (95% range 6% to 8%), and 6% less from 2001 (2% to 10%). In volatility that is small: 9.7% a year against 10.1%.

## What to be careful about

- **An honest average is not an honest month.** The correction is right over many months. In February 2020 the realised variance was 108 times the forecast, and no version saw it coming. The typical (median) month is 1.5 times the forecast.
- **Since 2001 the corrected forecast is less certain:** 1.15, with a range of 0.85 to 1.56.
- **The split depends on its definition.** Days are shuffled inside each 273-day window to remove changes over time. A calm spell followed by a wild one inside the window then counts as "large moves", not as change. The order of the steps matters too ([design](docs/design.md)).
- **Industry portfolios cannot be bought directly,** and the portfolios here hold short positions of more than 100%. This is a study of risk forecasts, not a trading strategy, and it says nothing about future returns.
- **Trading costs after 1991 are my assumption.** Results at zero and double cost are in `results/variance_tests.csv`. The conclusion in point 4 holds at all three.

## How it works

Every 21 trading days: estimate the covariance from the last 252 days, take the portfolio with the lowest predicted variance, hold it for 21 days, and compare. Then change one thing at a time:

1. the exact answer for normal, independent returns,
2. real days in shuffled order,
3. real order, with the overall volatility of the holding month matched to the forecast window,
4. real order, untouched.

The design was [written down first](docs/design.md). As a check, the code gives nearly the same gaps as [Rice (2026)](https://arxiv.org/abs/2611.30998) on the same industries from 1990: 2.02 against his 2.06 for 250 days, and 1.63 against 1.63 for 500.

## Run it

You need [uv](https://docs.astral.sh/uv/). The data download is 4 MB and the whole run takes about 4 minutes.

```
git clone https://github.com/abhinav343/risk-gap
cd risk-gap
uv run pytest
uv run python scripts/run.py
uv run python scripts/figures.py
```

| Part | Where |
|---|---|
| The gap and its split | `src/risk_gap/gap.py` |
| Covariance estimators | `src/risk_gap/estimators.py` |
| Walk-forward test, costs, variance test | `src/risk_gap/backtest.py` |
| Every number above | `results/` |

The tests check the exact formula against simulation, that each cause measures 1 when it is absent, that nothing looks ahead, and that the shrinkage code agrees with scikit-learn.

## Earlier work

That the forecast is too low, and by how much for well-behaved returns, is known: [Basak, Jagannathan and Ma (2004)](https://www.nber.org/papers/w10447), [Kan and Smith (2008)](https://doi.org/10.1287/mnsc.1070.0852), [Bun, Bouchaud and Potters (2016)](https://arxiv.org/abs/1610.08104). Rice (2026) measured the gap on these same industries and named heavy tails and changing markets as the reasons it exceeds the theory. What this adds is the size of each cause, over a longer history, and the test of the past-only correction. I found no earlier split of this kind, but my search was short.

Shrinkage: [Ledoit and Wolf (2020)](https://doi.org/10.1214/19-AOS1921). Variance test: [Ledoit and Wolf (2011)](https://doi.org/10.1002/wilm.10036). Costs before 1991: [Jones (2002)](https://business.columbia.edu/sites/default/files-efs/pubfiles/4048/A%20century%20of%20Market%20Liquidity%20and%20Trading%20Costs.pdf).

**Data:** [Kenneth R. French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), 49 industry portfolios, daily, October 2026 version. The files may not be redistributed, so the code downloads them. French revises the history, so a later download can change the last digits.

**Next steps:** the same split on single stocks, where the number of assets is larger, and a correction that reacts to current volatility.
