import numpy as np
import pandas as pd
import pytest

from risk_gap import backtest, data, estimators as E, gap


def frame(x):
    return pd.DataFrame(x, index=pd.bdate_range("1990-01-01", periods=len(x)), columns=[f"a{i}" for i in range(x.shape[1])])


def test_theory_matches_simulation():
    rng = np.random.default_rng(0)
    N, T = 20, 60
    A = rng.normal(size=(N, N)) + 2 * np.eye(N)
    got = np.mean([gap.ratio(rng.normal(size=(T, N)) @ A, rng.normal(size=(50, N)) @ A) for _ in range(6000)])
    assert got == pytest.approx(gap.theory(N, T), rel=0.03)
    assert gap.theory(490, 2520) == pytest.approx(gap.limit(490 / 2520), rel=0.01)


def test_split_gives_one_for_every_cause_that_is_absent():
    rng = np.random.default_rng(1)
    f = gap.factors(gap.split(frame(rng.normal(size=(252 + 21 * 300, 20)) * 0.01), shuffles=20))
    assert f["large moves"] == pytest.approx(1, abs=0.03)
    assert f["changing relationships"] == pytest.approx(1, abs=0.04)
    assert f["changing volatility"] == pytest.approx(1, abs=0.04)


def test_split_gives_one_for_absent_causes_when_assets_move_together():
    """A common factor makes one month's volatility noisy, which once leaked into two of the causes."""
    rng = np.random.default_rng(8)
    n = 252 + 21 * 500
    x = 0.01 * (rng.normal(size=(n, 15)) + 1.5 * rng.normal(size=(n, 1)))
    f = gap.factors(gap.split(frame(x), shuffles=20))
    for k in ("large moves", "changing relationships", "changing volatility"):
        assert f[k] == pytest.approx(1, abs=0.04)


def test_split_sees_changing_volatility():
    rng = np.random.default_rng(2)
    n = 252 + 21 * 300
    level = np.repeat(np.exp(rng.normal(0, 0.5, n // 63 + 1)), 63)[:n]
    f = gap.factors(gap.split(frame(rng.normal(size=(n, 20)) * 0.01 * level[:, None]), shuffles=20))
    assert f["changing volatility"] > 1.1  # the case without changes stays within 0.04 of 1
    assert f["changing relationships"] == pytest.approx(1, abs=0.05)


def test_estimators_are_unbiased_in_size_and_beat_sample_when_they_should():
    rng = np.random.default_rng(3)
    N, T = 50, 150
    lam = np.linspace(1, 10, N)
    loss = {k: 0.0 for k in E.ESTIMATORS}
    for _ in range(30):
        x = rng.normal(size=(T, N)) * np.sqrt(lam)
        for k, f in E.ESTIMATORS.items():
            s = f(x)
            assert np.allclose(s, s.T) and np.linalg.eigvalsh(s)[0] > 0
            w, _ = E.min_variance(s)
            loss[k] += w**2 @ lam / 30
    best = 1 / np.sum(1 / lam)
    assert loss["Nonlinear shrinkage"] < loss["Sample"]
    assert loss["Linear shrinkage"] < loss["Sample"]
    assert loss["Sample"] / best == pytest.approx((T - 2) / (T - N - 1), rel=0.06)


def test_nonlinear_shrinkage_flattens_pure_noise():
    x = np.random.default_rng(4).normal(size=(1000, 200))
    s = np.linalg.eigvalsh(E.sample(x))
    d = np.linalg.eigvalsh(E.nonlinear_shrinkage(x))
    assert d.std() < 0.2 * s.std()
    assert d.mean() == pytest.approx(1, abs=0.03)


def test_linear_shrinkage_matches_scikit_learn():
    sk = pytest.importorskip("sklearn.covariance")
    x = np.random.default_rng(5).normal(size=(120, 15)) * np.linspace(1, 3, 15)
    assert np.allclose(E.linear_shrinkage(x) * 119 / 120, sk.LedoitWolf().fit(x).covariance_)


def test_no_look_ahead():
    """Changing the future does not change earlier weights, returns or forecasts."""
    rng = np.random.default_rng(6)
    x = rng.normal(size=(800, 8)) * 0.01
    y = x.copy()
    y[600:] *= 3
    a, ia = backtest.run(frame(x), "Nonlinear shrinkage")
    b, ib = backtest.run(frame(y), "Nonlinear shrinkage")
    cut = frame(x).index[600]
    assert np.allclose(a[a.index < cut], b[b.index < cut])
    k = ia.index <= cut
    assert np.allclose(ia.predicted[k], ib.predicted[k])
    fa, fb = backtest.honest_forecast(ia, 3), backtest.honest_forecast(ib, 3)
    done = fa.index[fa.index + pd.Timedelta(days=0) <= frame(x).index[600 - 21]]
    assert np.allclose(fa[done], fb[done])


def test_costs_are_charged_on_what_is_traded():
    x = np.random.default_rng(0).normal(size=(300, 3)) * [0.01, 0.02, 0.03]
    free, info = backtest.run(frame(x), "Sample", cost_multiple=0)
    paid, _ = backtest.run(frame(x), "Sample", cost_multiple=1)
    c = data.cost(info.index[:1])[0]
    assert (1 + paid.iloc[0]) / (1 + free.iloc[0]) == pytest.approx(1 - info.turnover.iloc[0] * c)


def test_variance_test_size_and_power():
    rng = np.random.default_rng(7)
    p = [backtest.variance_test(rng.normal(size=1500), rng.normal(size=1500), reps=199, seed=i)[3] for i in range(100)]
    assert np.mean(np.array(p) < 0.05) < 0.12
    assert backtest.variance_test(rng.normal(size=1500) * 1.3, rng.normal(size=1500), reps=199)[3] < 0.05


def test_parser_reads_first_table_and_missing_codes():
    t = "header\n\n  Average Value Weighted Returns -- Daily\n,Agric, Food \n19260701,  0.56, -99.99\n19260702, -1.00, 0.06\n\n  Equal\n,Agric,Food\n19260701, 9, 9\n"
    r = data.parse(t)
    assert r.shape == (2, 2) and list(r.columns) == ["Agric", "Food"]
    assert np.isnan(r.iloc[0, 1]) and r.iloc[1, 0] == pytest.approx(-0.01)
