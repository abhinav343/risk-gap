# Design, written before the main results were computed

Written 27 December 2026.

## Question

The minimum-variance portfolio comes with a forecast of its own risk, and that forecast is too low. Three causes are known: estimating many correlations from few days, rare large moves, and markets that change. **How much does each one add, and what does it take to get an honest number?**

## What is already known

- For independent, normally distributed returns the shortfall is known exactly ([Basak, Jagannathan and Ma 2004](https://www.nber.org/papers/w10447), [Kan and Smith 2008](https://doi.org/10.1287/mnsc.1070.0852)) and in the large-portfolio limit ([Bun, Bouchaud and Potters 2016](https://arxiv.org/abs/1610.08104)).
- [Rice 2026](https://arxiv.org/abs/2611.30998) measured realised against predicted variance for the same 49 industries from 1990 to 2026: 2.06 for 250 days, against 1.55 from theory. He names heavy tails and changing markets as the reasons but does not separate them. His numbers are used here to check the code.
- Better covariance estimators have been compared many times, for example by [Bongiorno and Challet 2021](https://arxiv.org/abs/2112.07521), who also shuffle days to remove changes over time.

## Data

Kenneth French's 49 industry portfolios, daily, value weighted, July 1926 to October 2026. Industries enter when they have data for the whole window. The files may not be redistributed, so the code downloads them.

## Measuring the shortfall

Every 21 trading days: estimate the covariance from the last T = 252 days, form the fully invested minimum-variance portfolio (short positions allowed), and hold the weights for 21 days.

- **Score:** the average over months of (realised variance / predicted variance). 1 is honest, 2 means the true variance was twice the forecast. Realised variance is taken about zero mean over the 21 days.

## Splitting it

Each step changes one thing, for the same dates and industries.

| Step | Returns used | What the step adds |
|---|---|---|
| 1 | Exact formula for normal, independent returns | Estimation noise |
| 2 | Real days, shuffled inside each 273-day window | Large moves: the window's days are now in random order, so nothing changes over time |
| 3 | Real order, holding month rescaled so the average industry variance matches the estimation window | Changing relationships between industries |
| 4 | Real order | Changing overall volatility |

The steps are ratios that multiply to the total. The split depends on this order and on the window: shuffling turns calm and wild spells into large moves. Volatility that changes within a window therefore counts as "large moves". This is a definition, not a law.

## Fixing it

Estimators: sample, Ledoit-Wolf linear shrinkage, Ledoit-Wolf 2020 nonlinear shrinkage, random-matrix eigenvalue clipping, and exponentially weighted. Each is judged on (a) honesty, the score above, and (b) realised volatility after trading costs. A last version multiplies the forecast by the average shortfall seen **in the past only**.

**Main comparison, fixed in advance:** nonlinear shrinkage against the sample estimator, realised variance after costs, with the block-bootstrap test of [Ledoit and Wolf 2011](https://doi.org/10.1002/wilm.10036).

**Trading costs** per unit traded, one way: 0.85% before 1953, 1.10% to 1975, falling in a line to 0.50% in 1991 and 0.25% in 2000, then 0.05%. The figures up to 1991 follow [Jones 2002](https://business.columbia.edu/sites/default/files-efs/pubfiles/4048/A%20century%20of%20Market%20Liquidity%20and%20Trading%20Costs.pdf). The later ones are assumptions. Results are also shown at zero and double cost.

This is a study of risk forecasts. It is not a trading strategy and says nothing about future returns.

## Changes made after seeing results

Recorded 27 December 2026, after an independent review of the code.

1. **Step 3 was biased and has been corrected.** Matching the holding month's volatility divides by a noisy estimate, so the step did not give exactly 1 when nothing changed. The effect was small for 21 days and large for 5. The same rescaling is now applied to the shuffled windows and divided out. "Changing relationships" went from 1.17 to 1.15 and "changing volatility" from 1.09 to 1.12. The total did not change. A test with assets that move together now covers this.
2. **The results since 2001 now use the full history before them.** They first came from a separate run that started in 2000. The corrected forecast went from 1.15 to 1.08.
