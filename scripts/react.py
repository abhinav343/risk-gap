"""Test the correction that reacts to current volatility (docs/design-reactive.md). Writes results/react_*.csv."""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from risk_gap import backtest, data, gap, react
from risk_gap.estimators import ESTIMATORS

OUT = data.ROOT / "results"
ERAS = (("1931-2026", "1931"), ("2001-2026", "2001"))


def interval(x, reps=2000, block=12):
    x = np.asarray(x)
    m = x[gap.block_bootstrap(len(x), block, reps, np.random.default_rng(0))].mean(1)
    return x.mean(), *np.percentile(m, [2.5, 97.5])


def group_interval(x, member, reps=2000, block=12):
    """As `interval`, for the months in a group. Blocks are drawn from all months, to keep their order."""
    x, member = np.asarray(x), np.asarray(member)
    ix = gap.block_bootstrap(len(x), block, reps, np.random.default_rng(0))
    return x[member].mean(), *np.percentile((x * member)[ix].sum(1) / member[ix].sum(1), [2.5, 97.5])


def belief(info, s, reps=1000, block=12):
    """The belief b fitted to all months at once, with its 95% range."""
    q, s = (info.realised / info.predicted).to_numpy(), s.to_numpy()
    b = [react.fit(q[i], s[i])[0] for i in gap.block_bootstrap(len(q), block, reps, np.random.default_rng(0))]
    return react.fit(q, s)[0], *np.percentile(b, [2.5, 97.5])


def study(name):
    """Every score for one estimator, and the monthly forecasts at the planned half-life."""
    r = data.load()
    _, info = backtest.run(r, name)
    rows, thirds, months = [], [], None
    for half_life in (42, 21, 168):
        s = react.signal(r, half_life=half_life)
        f = react.forecasts(info, s)
        i, s = info.loc[f.index], s.loc[f.index]
        if half_life == 42:
            b = (name, *belief(info, react.signal(r)))
            months = pd.concat([i.predicted, i.realised, s.rename("signal"), f], axis=1)
        for era, start in ERAS:
            R = i.realised.loc[start:]
            old, full = (react.loss(R, f.loc[start:, k]) for k in ("Average past gap", "Full belief"))
            for method in ("As it comes", *react.METHODS):
                g = (i.predicted if method == "As it comes" else f[method]).loc[start:]
                q, L = R / g, react.loss(R, g)
                rows.append((name, half_life, era, method, L.mean(), *interval(L - old), *interval(L - full), *interval(q),
                             (q > 1).mean(), (q > 4).mean(), len(q)))
                if era == ERAS[0][0]:
                    third = pd.qcut(s, 3, labels=["calm", "middle", "wild"])
                    for k in third.cat.categories:
                        d = q[third == k]
                        thirds.append((name, half_life, method, k, *group_interval(q, third == k), d.median(), len(d)))
    return rows, thirds, months, b


def main():
    data.load()  # download once, before the workers start
    with ProcessPoolExecutor(5) as pool:
        out = dict(zip(ESTIMATORS, pool.map(study, ESTIMATORS)))
    scores = pd.DataFrame([x for o in out.values() for x in o[0]], columns=[
        "estimator", "half_life", "era", "method", "loss", "vs_old", "vs_old_low", "vs_old_high", "vs_full", "vs_full_low",
        "vs_full_high", "honesty", "honesty_low", "honesty_high", "share_above_1", "share_vol_over_twice", "months"])
    scores.to_csv(OUT / "react_scores.csv", index=False)
    thirds = pd.DataFrame([x for o in out.values() for x in o[1]], columns=[
        "estimator", "half_life", "method", "third", "honesty", "low", "high", "median_month", "months"])
    thirds.to_csv(OUT / "react_thirds.csv", index=False)
    out["Sample"][2].to_csv(OUT / "react_months.csv")
    beliefs = pd.DataFrame([o[3] for o in out.values()], columns=["estimator", "belief", "low", "high"])
    beliefs.to_csv(OUT / "react_belief.csv", index=False)

    pd.set_option("display.width", 250)
    main_rows = scores[scores.half_life == 42].drop(columns="half_life")
    print(main_rows[main_rows.estimator == "Sample"].round(3).to_string(index=False))
    print(thirds[(thirds.estimator == "Sample") & (thirds.half_life == 42)].round(2).to_string(index=False))
    print(scores[scores.method == "Learned belief"].iloc[:, :13].round(3).to_string(index=False))
    print(beliefs.round(2).to_string(index=False))
    print(out["Sample"][2].groupby(out["Sample"][2].index.year // 10 * 10)[["signal", "b", "c"]].mean().round(2))


if __name__ == "__main__":
    main()
