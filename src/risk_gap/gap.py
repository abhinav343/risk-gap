"""How far realised variance exceeds the forecast, and why."""
import numpy as np
import pandas as pd

from .estimators import min_variance, sample


def theory(n_assets, n_days):
    """Average of realised/predicted variance for independent normal returns, mean estimated.

    Predicted: sigma^2 chi2(T-N)/(T-1). Realised, given the weights: independent of the
    prediction, with mean sigma^2 (T-2)/(T-N-1). E[1/chi2(k)] = 1/(k-2)."""
    N, T = np.asarray(n_assets, float), float(n_days)
    return (T - 1) * (T - 2) / ((T - N - 2) * (T - N - 1))


def limit(q):
    return 1 / (1 - q) ** 2


def schedule(r: pd.DataFrame, T, H):
    """(first held day, columns with complete data) every H days. Holding data are not used to pick columns
    beyond requiring that the industry still exists."""
    ok = r.notna().to_numpy()
    c = np.vstack([np.zeros(ok.shape[1]), np.cumsum(ok, 0)])
    return [(t, np.flatnonzero(c[t + H] - c[t - T] == T + H)) for t in range(T, len(r) - H + 1, H)]


def ratio(est, hold):
    w, v = min_variance(sample(est))
    return np.mean((hold @ w) ** 2) / v


def match_volatility(a, b):
    """The holding days, rescaled so the average asset variance equals that of the estimation window."""
    return b * np.sqrt(np.mean(a.var(0, ddof=1)) / np.mean(b**2))


def split(r: pd.DataFrame, T=252, H=21, shuffles=200, seed=0) -> pd.DataFrame:
    """One row per holding month: the score at each step of docs/design.md."""
    X, rng, rows = r.to_numpy(), np.random.default_rng(seed), []
    for t, cols in schedule(r, T, H):
        if len(cols) > T - 5:
            raise ValueError("more industries than days")
        x = X[t - T : t + H][:, cols]
        a, b = x[:T], x[T:]
        sh = sm = 0.0
        for _ in range(shuffles):
            y = x[rng.permutation(T + H)]
            sh += ratio(y[:T], y[T:]) / shuffles
            # Rescaling divides by a noisy number, which by itself moves the score. The shuffled days
            # show by how much, because in them volatility does not change.
            sm += ratio(y[:T], match_volatility(y[:T], y[T:])) / shuffles
        rows.append((r.index[t], len(cols), theory(len(cols), T), sh, sm, ratio(a, match_volatility(a, b)), ratio(a, b)))
    return pd.DataFrame(rows, columns=["date", "n", *STEPS]).set_index("date")


STEPS = ["theory", "shuffled", "shuffled_matched", "real_matched", "real"]
PARTS = ["estimation noise", "large moves", "changing relationships", "changing volatility", "total"]


def parts(m):
    """[..., step] averages -> [..., part] factors."""
    t, sh, sm, rm, re = np.moveaxis(np.asarray(m, float), -1, 0)
    return np.stack([t, sh / t, rm / sm, (re / sh) / (rm / sm), re], -1)


def factors(s: pd.DataFrame) -> pd.Series:
    return pd.Series(parts(s[STEPS].mean()), PARTS)


def block_bootstrap(n, block, reps, rng):
    """Index arrays for a circular block bootstrap."""
    k = int(np.ceil(n / block))
    s = rng.integers(0, n, (reps, k))
    return ((s[:, :, None] + np.arange(block)) % n).reshape(reps, -1)[:, :n]
