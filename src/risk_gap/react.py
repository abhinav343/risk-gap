"""A correction of the variance forecast that reacts to current volatility (docs/design-reactive.md)."""
import numpy as np
import pandas as pd

from .gap import schedule

METHODS = ["Average past gap", "Recent gaps count more", "Full belief", "Learned belief"]


def signal(r: pd.DataFrame, T=252, H=21, half_life=42) -> pd.Series:
    """Recent variance relative to the whole estimation window, averaged over industries, at each rebalance."""
    X = r.to_numpy()
    w = 0.5 ** (np.arange(T)[::-1] / half_life)
    w /= w.sum()
    dates, out = [], []
    for t, cols in schedule(r, T, H):
        x = X[t - T : t][:, cols]
        out.append(w @ (x**2 / x.var(0, ddof=1)).mean(1))
        dates.append(r.index[t])
    return pd.Series(out, dates)


def loss(realised, forecast):
    """QLIKE: 0 when they are equal, and lowest on average for the true variance even if `realised` is noisy."""
    q = realised / forecast
    return q - np.log(q) - 1


def fit(q, s):
    """The b and c for which c * s**b has the lowest average loss against q.

    For a given b the best c is mean(q / s**b). What is left is convex in b, with slope
    mean(z) - (mean of z weighted by q / s**b), z = ln s, so the root is found by bisection."""
    q, z = np.asarray(q, float), np.log(np.asarray(s, float))
    lq, lo, hi = np.log(q), -10.0, 10.0
    for _ in range(40):
        b = (lo + hi) / 2
        a = lq - b * z
        p = np.exp(a - a.max())
        if z.mean() < p @ z / p.sum():
            lo = b
        else:
            hi = b
    return b, np.mean(q * np.exp(-b * z))


def forecasts(info: pd.DataFrame, s: pd.Series, start=60) -> pd.DataFrame:
    """Corrected forecasts by four methods, and the b and c in use. Fitted on finished months only."""
    q = info.realised / info.predicted
    s = s.loc[info.index]
    old = q.expanding(start).mean().shift(1)
    recent = q.ewm(halflife=12, min_periods=start).mean().shift(1)
    full = (q / s).expanding(start).mean().shift(1) * s
    bc = np.full((len(q), 2), np.nan)
    for i in range(start, len(q)):
        bc[i] = fit(q.iloc[:i], s.iloc[:i])
    learned = bc[:, 1] * s ** bc[:, 0]
    f = pd.DataFrame(dict(zip(METHODS, (old, recent, full, learned)))).mul(info.predicted, axis=0)
    return f.assign(b=bc[:, 0], c=bc[:, 1]).dropna()
