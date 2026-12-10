"""The README chart: test error by horizon, LightGBM against two simple methods.

Reads the test predictions saved by `python -m src.train`.

Usage:  python -m src.readme_charts
"""
import matplotlib.pyplot as plt
import pandas as pd

from src import config
from src.evaluate import mae
from src.train import PREDICTIONS, RESULTS

BLUE, AQUA, YELLOW = "#257de0", "#00b894", "#f2a600"
INK, MUTED = "#191919", "#666666"


def error_chart(path):
    rows = []
    for H in config.HORIZONS:
        d = pd.read_parquet(PREDICTIONS / f"test_{H}h.parquet")
        rows.append({"H": H, "LightGBM (this repo)": mae(d.y, d.y_hat),
                     "same as now": mae(d.y, d.fr_now),
                     "usual for that hour": mae(d.y, d.clim_target)})
    res = pd.DataFrame(rows).set_index("H") * 100
    fig, ax = plt.subplots(figsize=(6, 3.4))
    x = range(len(res))
    for (name, s), color in zip(res.items(), [BLUE, AQUA, YELLOW]):
        lw = 2.5 if name.startswith("LightGBM") else 1.5
        ax.plot(x, s.values, marker="o", ms=5, lw=lw, color=color, label=name)
    for i, v in enumerate(res.iloc[:, 0]):
        ax.annotate(f"{v:.1f}", (i, v), textcoords="offset points", xytext=(0, -14),
                    ha="center", fontsize=8, color=INK)
    ax.set_xticks(list(x), [f"+{h} h" for h in res.index])
    ax.set_ylim(0, None)
    ax.set_ylabel("average error (% of docks)", color=MUTED, fontsize=9)
    ax.set_title("Forecast error by horizon, test set (Mar-Apr 2021). Lower is better.",
                 fontsize=10, color=INK, loc="left")
    ax.grid(axis="y", alpha=0.3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#cccccc")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return res


def main():
    print(error_chart(RESULTS / "readme_error.png").round(1).to_markdown())


if __name__ == "__main__":
    main()
