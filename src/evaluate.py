"""Figure 1, p. 78. Exact empirical steps with zero costs at the left edge."""

import csv
from bisect import bisect_right
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .dataset import FAMILIES
from .heuristics import METHODS, methods


def write(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def curve(rows, metric, lo, hi):
    costs = sorted(r[metric] for r in rows if r["verified"])
    return [
        (x, 100 * bisect_right(costs, x) / len(rows))
        for x in sorted({lo, hi, *[max(lo, t) for t in costs]})
    ]


def export(rows, c, out):
    write(out / "raw.csv", rows)
    data = []
    fig, axes = plt.subplots(4, 2, figsize=(12, 13))
    colors = [
        "#007771",
        "#ca4624",
        "#465285",
        "#9658ad",
        "#9b7000",
        "#637282",
        "#337dbe",
    ]
    for j, f in enumerate(FAMILIES):
        for col, (metric, lo, title) in enumerate(
            [
                ("backtracks", 0.1, "Backtracks"),
                ("seconds", 1e-6, "Wall time (seconds)"),
            ]
        ):
            ax = axes[j, col]
            for k, m in enumerate(METHODS):
                if m not in methods(f):
                    continue
                group = [r for r in rows if r["family"] == f and r["method"] == m]
                points = curve(group, metric, lo, c[metric])
                data.extend(
                    dict(family=f, method=m, metric=metric, budget=x, percent=y)
                    for x, y in points
                )
                ax.step(
                    *zip(*points),
                    where="post",
                    label=m,
                    color=colors[k],
                    lw=2.3 if k < 2 else 1.45,
                    ls=["-", "--", "-.", ":"][k % 4],
                    alpha=0.88,
                )
            ax.set(
                xscale="log",
                ylim=(-3, 105),
                xlim=(lo, c[metric]),
                yticks=[0, 25, 50, 75, 100],
                xlabel=title,
            )
            if not col:
                ax.set_ylabel(f + "\nSolved (%)", fontweight="bold")
            ax.grid(alpha=0.2)
            ax.spines[["right", "top"]].set_visible(False)
    fig.suptitle(
        "EMSP-G   /   Synthetic feasibility benchmarks",
        fontsize=19,
        fontweight="bold",
        y=0.986,
    )
    fig.text(
        0.5,
        0.954,
        f"{len(rows)//27} instances per family   •   Zero backtracks shown at 0.1   •   Coincident curves overlap",
        ha="center",
    )
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="upper center",
        ncol=7,
        frameon=False,
        bbox_to_anchor=(0.5, 0.945),
        fontsize=9,
    )
    fig.tight_layout(rect=(0.02, 0.01, 0.99, 0.925), h_pad=1.7)
    write(out / "cumulative.csv", data)
    for ext in ["png", "pdf"]:
        fig.savefig(out / ("synthetic." + ext), dpi=160)
    plt.close(fig)
    return axes
