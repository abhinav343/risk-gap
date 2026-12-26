"""Compute every number in the README. Writes results/*.csv."""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import pandas as pd

from risk_gap import backtest, data, gap
from risk_gap.estimators import ESTIMATORS, min_variance, sample

OUT = data.ROOT / "results"


def interval(s, reps=2000, block=12):
    """95% intervals for the factors, resampling blocks of a year of months."""
    ix = gap.block_bootstrap(len(s), block, reps, np.random.default_rng(0))
    m = s[["theory", "shuffled", "same_volatility", "real"]].to_numpy()[ix].mean(1)
    f = np.column_stack([m[:, 0], m[:, 1] / m[:, 0], m[:, 2] / m[:, 1], m[:, 3] / m[:, 2], m[:, 3]])
    return np.percentile(f, [2.5, 97.5], axis=0)


def mean_interval(x, reps=2000, block=12):
    x = np.asarray(x)
    m = x[gap.block_bootstrap(len(x), block, reps, np.random.default_rng(0))].mean(1)
    return x.mean(), *np.percentile(m, [2.5, 97.5])


def main():
    OUT.mkdir(exist_ok=True)
    r = data.load()
    print("data", r.shape, r.index[0].date(), r.index[-1].date())

    # 0. agreement with Rice (2026), who reports the ratio of average variances from 1990
    rows = []
    q = r["1990":"2026-09-30"]
    for T, theirs in ((60, 44.07), (120, 3.77), (250, 2.06), (500, 1.63)):
        real, pred = [], []
        for t, cols in gap.schedule(q, T, 21):
            if t < 500:
                continue
            w, v = min_variance(sample(q.to_numpy()[t - T : t][:, cols]))
            h = q.to_numpy()[t : t + 21][:, cols] @ w
            real.append(np.mean(h**2)), pred.append(v)
        rows.append((T, np.mean(real) / np.mean(pred), theirs, np.mean(np.array(real) / pred)))
    pd.DataFrame(rows, columns=["days", "ratio_of_averages", "rice_2026", "average_ratio"]).to_csv(OUT / "check_rice.csv", index=False)
    print(pd.read_csv(OUT / "check_rice.csv").round(2))

    # 1. the split
    out = []
    for T, H in ((252, 21), (126, 21), (504, 21), (1260, 21), (252, 5), (252, 63)):
        s = gap.split(r, T, H, shuffles=100)
        if (T, H) == (252, 21):
            s.to_csv(OUT / "split_months.csv")
            main_split = s
        lo, hi = interval(s, block=max(1, 252 // H))
        f = gap.factors(s)
        for i, k in enumerate(f.index):
            out.append((T, H, k, f[k], lo[i], hi[i], len(s)))
        print(T, H, f.round(3).to_dict(), flush=True)
    pd.DataFrame(out, columns=["days", "hold", "part", "factor", "low", "high", "months"]).to_csv(OUT / "split.csv", index=False)
    decades = pd.concat({d: gap.factors(g) for d, g in main_split.groupby(main_split.index.year // 10 * 10)}, axis=1).T
    decades["industries"] = main_split.n.groupby(main_split.index.year // 10 * 10).mean()
    decades.to_csv(OUT / "split_by_decade.csv")
    print(decades.round(2))
    # how much rests on a few months
    top = main_split.real.sort_values(ascending=False)
    pd.DataFrame({"median_ratio": [main_split.real.median()], "share_of_months_above_1": [(main_split.real > 1).mean()],
                  "average_without_worst_12": [top.iloc[12:].mean()], "worst_month": [str(top.index[0].date())], "worst": [top.iloc[0]]}
                 ).to_csv(OUT / "split_robustness.csv", index=False)

    # 2. estimators, honesty and cost
    rows, tests, honest = [], [], []
    for era, q in (("1927-2026", r), ("2001-2026", r["2000":])):
        daily, infos = {}, {}
        for mult in (0.0, 1.0, 2.0):
            for name in [*ESTIMATORS, "Equal weight"]:
                x, info = backtest.run(q, name, cost_multiple=mult)
                daily[name, mult], infos[name] = x, info
                ratio = info.realised / info.predicted
                rows.append((era, name, mult, x.std() * np.sqrt(252), ratio.mean(), info.turnover.iloc[1:].mean(), info.gross.mean()))
        for name in ESTIMATORS:  # forecast corrected with the past only
            fixed = backtest.honest_forecast(infos[name])
            info = infos[name].loc[fixed.index]
            honest.append((era, name, "as is", *mean_interval(info.realised / info.predicted), len(fixed)))
            honest.append((era, name, "corrected with the past", *mean_interval(info.realised / fixed), len(fixed)))
        for name in [*list(ESTIMATORS)[1:], "Equal weight"]:
            for mult in (0.0, 1.0, 2.0):
                d, lo, hi, p = backtest.variance_test(daily[name, mult].to_numpy(), daily["Sample", mult].to_numpy())
                tests.append((era, name, mult, np.exp(d), np.exp(lo), np.exp(hi), p))
    e = pd.DataFrame(rows, columns=["era", "estimator", "cost", "volatility", "honesty", "turnover", "gross"])
    e.to_csv(OUT / "estimators.csv", index=False)
    v = pd.DataFrame(tests, columns=["era", "estimator", "cost", "variance_vs_sample", "low", "high", "p"])
    v.to_csv(OUT / "variance_tests.csv", index=False)
    h = pd.DataFrame(honest, columns=["era", "estimator", "forecast", "honesty", "low", "high", "months"])
    h.to_csv(OUT / "honesty.csv", index=False)
    print(h.round(2).to_string())
    print(e.round(3).to_string()), print(v.round(4).to_string())


if __name__ == "__main__":
    main()
