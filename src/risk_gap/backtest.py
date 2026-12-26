"""Walk-forward portfolios with drifting weights and trading costs."""
import numpy as np
import pandas as pd

from .data import cost
from .estimators import ESTIMATORS, min_variance
from .gap import block_bootstrap, schedule


def run(r: pd.DataFrame, estimator, T=252, H=21, cost_multiple=1.0):
    """Daily net returns, and one row per rebalance (forecast, realised, turnover)."""
    X = r.to_numpy()
    held = np.zeros(X.shape[1])
    net, idx, info = [], [], []
    for t, cols in schedule(r, T, H):
        w = np.zeros(X.shape[1])
        if estimator == "Equal weight":
            w[cols], v = 1 / len(cols), np.nan
        else:
            w[cols], v = min_variance(ESTIMATORS[estimator](X[t - T : t][:, cols]))
        turn = np.abs(w - held).sum()
        c = cost(r.index[[t]])[0] * cost_multiple
        held = w.copy()
        g = []
        for k in range(t, t + H):
            day = np.nan_to_num(X[k])
            p = held @ day
            g.append(p)
            held = held * (1 + day) / (1 + p)
        g = np.array(g)
        fixed = X[t : t + H][:, cols] @ w[cols]  # constant weights, as in the shortfall measure
        info.append((r.index[t], v, np.mean(fixed**2), turn, np.abs(w).sum()))
        g[0] = (1 - turn * c) * (1 + g[0]) - 1
        net.append(g)
        idx.append(r.index[t : t + H])
    return (pd.Series(np.concatenate(net), np.concatenate(idx)),
            pd.DataFrame(info, columns=["date", "predicted", "realised", "turnover", "gross"]).set_index("date"))


def honest_forecast(info: pd.DataFrame, start=60):
    """Forecast times the average shortfall seen so far. Uses finished months only."""
    ratio = info.realised / info.predicted
    return (info.predicted * ratio.expanding(start).mean().shift(1)).dropna()


def variance_test(a, b, block=21, reps=2000, seed=0):
    """Ledoit & Wolf 2011: studentised block bootstrap for log(var a / var b). Returns estimate, 95% interval, p."""
    y = np.column_stack([a, b])
    n = len(y)

    def stat(u):
        m, g = u.mean(0), (u**2).mean(0)
        v = g - m**2
        grad = np.array([-2 * m[0] / v[0], 2 * m[1] / v[1], 1 / v[0], -1 / v[1]])
        z = np.column_stack([u - m, u**2 - g]) @ grad
        k = n // block
        blocks = z[: k * block].reshape(k, block).sum(1) / np.sqrt(block)
        return np.log(v[0] / v[1]), np.sqrt(np.mean(blocks**2) / n)

    d, se = stat(y)
    rng = np.random.default_rng(seed)
    t = np.empty(reps)
    for i, ix in enumerate(block_bootstrap(n, block, reps, rng)):
        di, si = stat(y[ix])
        t[i] = abs(di - d) / si
    q = np.quantile(t, 0.95)
    return d, d - q * se, d + q * se, (1 + np.sum(t >= abs(d) / se)) / (reps + 1)
