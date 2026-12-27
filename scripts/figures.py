"""Draw every figure from results/*.csv."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from risk_gap import data, style
from risk_gap.style import AQUA, BLUE, INK, INK2, ORANGE

RES, FIG = data.ROOT / "results", data.ROOT / "figures"
PARTS = ["estimation noise", "large moves", "changing relationships", "changing volatility"]


def split():
    s = pd.read_csv(RES / "split.csv").query("days == 252 and hold == 21").set_index("part")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    level = 1.0
    for i, p in enumerate(PARTS):
        f = s.factor[p]
        ax.barh(i, level * (f - 1), left=level, height=0.55, color=BLUE)
        ax.text(level * f + 0.02, i, f"× {f:.2f}", va="center", color=INK)
        if i < 3:
            ax.plot([level * f] * 2, [i, i + 1], color=style.AXIS, lw=1)
        level *= f
    ax.barh(4, level - 1, left=1, height=0.55, color=INK2)
    ax.text(level + 0.02, 4, f"{level:.2f} times the forecast", va="center", color=INK, weight="bold")
    ax.set_yticks(range(5), [p.capitalize() for p in PARTS] + ["All together"], color=INK)
    ax.invert_yaxis()
    ax.set_xlim(1, 2.75)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Realised variance ÷ forecast variance (1 = honest)")
    ax.set_title("Estimation noise is the largest cause, but not the only one")
    fig.savefig(FIG / "split.png")


def history():
    s = pd.read_csv(RES / "split.csv").query("hold == 21")
    t = s[s.part == "total"].sort_values("days")
    n = s[s.part == "estimation noise"].sort_values("days")
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(len(t))
    ax.fill_between(x, t.low, t.high, color=ORANGE, alpha=0.18, lw=0)
    ax.plot(x, t.factor, "o-", color=ORANGE, ms=7, label="Real markets, 1927 to 2026 (95% range)")
    ax.plot(x, n.factor, "o-", color=BLUE, ms=7, label="Noise alone (exact formula)")
    for a, b, c in zip(x, t.factor, n.factor):
        ax.annotate(f"{b:.2f}", (a, b), (0, 9), textcoords="offset points", ha="center")
        ax.annotate(f"{c:.2f}", (a, c), (0, -16), textcoords="offset points", ha="center")
    ax.axhline(1, color=style.AXIS, lw=1)
    ax.set_xticks(x, ["6 months", "1 year", "2 years", "5 years"])
    ax.set_ylim(0.6, 4.6)
    ax.set_xlabel("History used to estimate the covariance")
    ax.set_ylabel("Realised ÷ forecast variance")
    ax.legend(loc="upper right")
    ax.set_title("More history removes the noise, not the shortfall")
    fig.savefig(FIG / "history.png")


def honesty():
    h = pd.read_csv(RES / "honesty.csv").query("era == '1927-2026'")
    order = h[h.forecast == "as is"].sort_values("honesty").estimator.tolist()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for k, (f, c) in enumerate((("as is", ORANGE), ("corrected with the past", AQUA))):
        d = h[h.forecast == f].set_index("estimator").loc[order]
        y = np.arange(len(order)) + (k - 0.5) * 0.28
        ax.errorbar(d.honesty, y, xerr=[d.honesty - d.low, d.high - d.honesty], fmt="o", ms=8, color=c, elinewidth=2,
                    label={"as is": "Forecast as it comes", "corrected with the past": "Forecast × average past shortfall"}[f])
    ax.axvline(1, color=INK, lw=1)
    ax.text(1.01, len(order) - 0.42, "honest", color=INK2, fontsize=9)
    ax.set_yticks(range(len(order)), order, color=INK)
    ax.set_ylim(len(order) - 0.3, -0.6)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Realised variance ÷ forecast variance, with 95% range")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2)
    ax.set_title("Shrinkage narrows the gap. Scaling by the past closes it, on average")
    fig.savefig(FIG / "honesty.png")


def reactive():
    d = pd.read_csv(RES / "react_thirds.csv").query("estimator == 'Sample' and half_life == 42")
    order = ["calm", "middle", "wild"]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for k, (m, c, label) in enumerate((("Average past gap", AQUA, "Old: same correction in every market"),
                                       ("Learned belief", BLUE, "New: also reacts to current volatility"))):
        t = d[d.method == m].set_index("third").loc[order]
        y = np.arange(3) + (k - 0.5) * 0.3
        ax.errorbar(t.honesty, y, xerr=[t.honesty - t.low, t.high - t.honesty], fmt="o", ms=8, color=c, elinewidth=2, label=label)
        for a, b in zip(t.honesty, y):
            ax.annotate(f"{a:.2f}", (a, b), (0, 7), textcoords="offset points", ha="center", fontsize=9)
    ax.axvline(1, color=INK, lw=1)
    ax.text(1.01, 2.52, "honest", color=INK2, fontsize=9)
    ax.set_yticks(range(3), ["After calm months", "In between", "After wild months"], color=INK)
    ax.set_ylim(2.65, -0.6)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Realised variance ÷ corrected forecast, with 95% range")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2)
    ax.set_title("One fixed correction is too high after calm and too low after wild months")
    fig.savefig(FIG / "reactive.png")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    style.use()
    split(), history(), honesty(), reactive()
