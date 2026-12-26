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


def split(r: pd.DataFrame, T=252, H=21, shuffles=200, seed=0) -> pd.DataFrame:
    """One row per holding month: the score at each step of docs/design.md."""
    X, rng, rows = r.to_numpy(), np.random.default_rng(seed), []
    for t, cols in schedule(r, T, H):
        if len(cols) > T - 5:
            raise ValueError("more industries than days")
        x = X[t - T : t + H][:, cols]
        a, b = x[:T], x[T:]
        sh = 0.0
        for _ in range(shuffles):
            y = x[rng.permutation(T + H)]
            sh += ratio(y[:T], y[T:]) / shuffles
        scale = np.sqrt(np.mean(a.var(0, ddof=1)) / np.mean(np.mean(b**2, 0)))
        rows.append((r.index[t], len(cols), theory(len(cols), T), sh, ratio(a, b * scale), ratio(a, b), scale**-2))
    return pd.DataFrame(rows, columns=["date", "n", "theory", "shuffled", "same_volatility", "real", "volatility_change"]).set_index("date")


def factors(s: pd.DataFrame) -> pd.Series:
    m = s[["theory", "shuffled", "same_volatility", "real"]].mean()
    return pd.Series({"estimation noise": m.theory, "large moves": m.shuffled / m.theory,
                      "changing relationships": m.same_volatility / m.shuffled,
                      "changing volatility": m.real / m.same_volatility, "total": m.real})


def block_bootstrap(n, block, reps, rng):
    """Index arrays for a circular block bootstrap."""
    k = int(np.ceil(n / block))
    s = rng.integers(0, n, (reps, k))
    return ((s[:, :, None] + np.arange(block)) % n).reshape(reps, -1)[:, :n]
