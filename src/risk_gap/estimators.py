"""Covariance estimators. Each takes returns [T, N] and gives an [N, N] matrix."""
import numpy as np


def sample(x):
    x = x - x.mean(0)
    return x.T @ x / (len(x) - 1)


def linear_shrinkage(x):
    """Ledoit & Wolf 2004: towards a multiple of the identity."""
    x = x - x.mean(0)
    n, p = x.shape
    s = x.T @ x / n
    m = np.trace(s) / p
    d2 = ((s - m * np.eye(p)) ** 2).sum() / p
    b2 = min(((x**2).T @ (x**2) / n - s**2).sum() / n / p, d2)
    return (b2 / d2 * m * np.eye(p) + (1 - b2 / d2) * s) * n / (n - 1)


def nonlinear_shrinkage(x):
    """Ledoit & Wolf 2020 (Annals of Statistics 48(5)), analytical formula, for N < T."""
    n, p = len(x) - 1, x.shape[1]
    lam, u = np.linalg.eigh(sample(x))
    h = n ** (-1 / 3)
    L = np.repeat(lam[:, None], p, 1)
    H = h * L.T
    z = (L - L.T) / H
    f = (3 / 4 / np.sqrt(5) * np.maximum(1 - z**2 / 5, 0) / H).mean(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = 3 / 4 / np.sqrt(5) / np.pi * (1 - z**2 / 5) * np.log(np.abs((np.sqrt(5) - z) / (np.sqrt(5) + z)))
    hilb = -3 / 10 / np.pi * z + np.where(np.isclose(np.abs(z), np.sqrt(5)), 0, t)
    hilb = (hilb / H).mean(1)
    c = p / n
    d = lam / ((np.pi * c * lam * f) ** 2 + (1 - c - np.pi * c * lam * hilb) ** 2)
    return u * d @ u.T


def clipping(x):
    """Laloux et al. 1999: correlation eigenvalues inside the random-matrix band are replaced by their mean."""
    s = sample(x)
    sd = np.sqrt(np.diag(s))
    lam, u = np.linalg.eigh(s / np.outer(sd, sd))
    edge = (1 + np.sqrt(x.shape[1] / len(x))) ** 2
    lo = lam < edge
    lam = np.where(lo, lam[lo].mean() if lo.any() else 0, lam)
    c = u * lam @ u.T
    d = np.sqrt(np.diag(c))
    return c / np.outer(d, d) * np.outer(sd, sd)


def exponential(x, half_life=63):
    w = 0.5 ** (np.arange(len(x))[::-1] / half_life)
    w /= w.sum()
    x = x - w @ x
    return (x * w[:, None]).T @ x / (1 - (w**2).sum())


ESTIMATORS = {
    "Sample": sample,
    "Linear shrinkage": linear_shrinkage,
    "Nonlinear shrinkage": nonlinear_shrinkage,
    "Eigenvalue clipping": clipping,
    "Exponentially weighted": exponential,
}


def min_variance(cov):
    """Fully invested weights with the smallest predicted variance, and that variance."""
    w = np.linalg.solve(cov, np.ones(len(cov)))
    return w / w.sum(), 1 / w.sum()
