import numpy as np
import pandas as pd
import pytest

from risk_gap import backtest, react


def frame(x):
    return pd.DataFrame(x, index=pd.bdate_range("1990-01-01", periods=len(x)), columns=[f"a{i}" for i in range(x.shape[1])])


def market(level, seed, n_assets=8):
    """Assets that move together, with the given volatility on each day."""
    rng = np.random.default_rng(seed)
    n = len(level)
    return frame(0.01 * level[:, None] * (rng.normal(size=(n, n_assets)) + rng.normal(size=(n, 1))))


def spells(n, seed):
    return np.repeat(np.exp(np.random.default_rng(seed).normal(0, 0.6, n // 126 + 1)), 126)[:n]


def corrected(r, T=252, start=60):
    _, info = backtest.run(r, "Sample", T=T, cost_multiple=0)
    return info, react.forecasts(info, react.signal(r, T=T), start)


def test_fit_recovers_a_known_belief():
    rng = np.random.default_rng(0)
    s = np.exp(rng.normal(0, 0.5, 20000))
    noise = rng.chisquare(21, 20000) / 21
    for b in (0.0, 0.6, 1.0):
        got_b, got_c = react.fit(2 * s**b * noise, s)
        assert got_b == pytest.approx(b, abs=0.02)
        assert got_c == pytest.approx(2, rel=0.02)


def test_fit_minimises_the_loss():
    rng = np.random.default_rng(1)
    s, q = np.exp(rng.normal(0, 0.5, 300)), np.exp(rng.normal(0, 1, 300))
    b, c = react.fit(q, s)
    best = react.loss(q, c * s**b).mean()
    for db, dc in ((0.05, 0), (-0.05, 0), (0, 0.03), (0, -0.03), (0.05, 0.03), (-0.05, 0.03)):
        assert react.loss(q, c * (1 + dc) * s ** (b + db)).mean() > best


def test_no_belief_is_the_old_correction():
    info, f = corrected(market(np.ones(252 + 21 * 80), 2))
    old = backtest.honest_forecast(info)
    assert f.index.equals(old.index)
    assert np.allclose(f["Average past gap"], old)
    # and the old correction is the best constant multiplier on the past, which makes the comparison fair
    q = (info.realised / info.predicted).to_numpy()[:70]
    assert react.loss(q, q.mean()).mean() < min(react.loss(q, q.mean() * k).mean() for k in (0.97, 1.03))


def test_signal_is_one_when_nothing_changes_and_rises_with_volatility():
    n = 252 * 9
    flat = react.signal(market(np.ones(n), 3))
    assert flat.mean() == pytest.approx(1, abs=0.03)
    level = np.ones(n)
    level[1200:] = 2.0
    s = react.signal(market(level, 3))
    day = market(level, 3).index
    assert s[(s.index > day[1200 + 42]) & (s.index < day[1200 + 84])].min() > 1.2


def test_reacting_helps_when_volatility_comes_in_spells_and_costs_little_when_it_does_not():
    n = 252 + 21 * 400
    for level, helps in ((spells(n, 4), True), (np.ones(n), False)):
        info, f = corrected(market(level, 5))
        R = info.realised.loc[f.index]
        gain = (react.loss(R, f["Learned belief"]) - react.loss(R, f["Average past gap"])).mean()
        assert gain < -0.03 if helps else abs(gain) < 0.01


def test_no_look_ahead():
    x = market(spells(252 + 21 * 100, 6), 7)
    cut = 252 + 21 * 80  # a rebalance day
    y = x.copy()
    y.iloc[cut:] *= 3
    a, b = corrected(x)[1], corrected(y)[1]
    k = a.index <= x.index[cut]
    assert k.sum() == 21 and np.allclose(a[k], b[k])
    assert not np.allclose(a[~k], b[~k])
