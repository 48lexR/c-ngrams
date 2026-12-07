#!/usr/bin/env python
"""
Plot n vs. average NLL and n vs. average perplexity per window for each
smoothing method, plus n vs. the percent of test n-grams never seen in
training, with one line per tokenizer. Writes one PDF per figure for
groff's .PDFPIC.

usage: make_figures.py C_RESULTS_CSV CHAR_RESULTS_CSV OUT_DIR
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# One entry per tokenizer: (CSV value, legend name, color, line style).
# The dashes keep the lines apart when printed in grayscale.
TOKENIZERS = [
    ("c", "C tokens", "#2a78d6", "-"),
    ("char", "Characters", "#eb6834", (0, (4, 1.5))),
]
INK = "#1a1a19"      # text
MUTED = "#6b6a63"    # axes and ticks
GRID = "#e4e3dc"     # recessive gridlines

METHODS = {          # file-name stem -> smoothing-name prefix in the CSV
    "laplace": "laplace",
    "addk": "add-k",
    "backoff": "backoff",
}
METRICS = {          # file-name stem -> (CSV column, y-axis label)
    "nll": ("avg_nll", "Average NLL"),
    "ppl": ("perplexity_per_window", "Average perplexity"),
}

plt.rcParams.update({
    "font.family": "serif",          # matches the groff Times body text
    "font.size": 8,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "pdf.fonttype": 42,
})


def new_axes():
    fig, ax = plt.subplots(figsize=(3.0, 2.3))
    return fig, ax


def finish(fig, ax, ylabel: str, path: str):
    # Above the plot, so it never covers a line
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.02), fontsize=6.5,
              frameon=False, handlelength=2.2, borderaxespad=0,
              labelcolor=INK)
    ax.set_xlabel("n (window size)")
    ax.set_ylabel(ylabel)
    ax.set_xticks(range(2, 31, 4))
    ax.set_xlim(1, 31)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(pad=0.3)
    fig.savefig(path)
    plt.close(fig)


def plot(df: pd.DataFrame, column: str, ylabel: str, path: str):
    fig, ax = new_axes()
    for tok, name, color, style in TOKENIZERS:
        sub = df[df["tokenizer"] == tok].sort_values("n")
        x, y = sub["n"], sub[column]
        # The legend names each line and gives its lowest value, which is
        # also marked with a dot on the line
        best = sub.loc[y.idxmin()]
        label = f"{name} (lowest: n={best['n']}, {best[column]:.3g})"
        ax.plot(x, y, color=color, linewidth=1.5, linestyle=style, label=label)
        ax.plot(best["n"], best[column], "o", color=color, markersize=4,
                markeredgecolor="white", markeredgewidth=0.8, zorder=3)

    # Values spanning several orders of magnitude go on a log scale
    if df[column].max() / df[column].min() > 1000:
        ax.set_yscale("log")
    finish(fig, ax, ylabel, path)


def plot_unseen(df: pd.DataFrame, path: str):
    """
    Percent of test n-grams that never occurred in training. This doesn't
    depend on smoothing, so the unsmoothed rows are used.
    """
    fig, ax = new_axes()
    for tok, name, color, style in TOKENIZERS:
        sub = df[(df["tokenizer"] == tok) & (df["smoothing"] == "none")].sort_values("n")
        pct = 100 * sub["unseen_ngrams"] / sub["test_ngrams"]
        ax.plot(sub["n"], pct, color=color, linewidth=1.5, linestyle=style, label=name)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    finish(fig, ax, "Unseen n-grams", path)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    *results, out_dir = sys.argv[1:]
    os.makedirs(out_dir, exist_ok=True)
    df = pd.concat([pd.read_csv(f) for f in results])
    for mstem, prefix in METHODS.items():
        sub = df[df["smoothing"].str.startswith(prefix)]
        for tok, *_ in TOKENIZERS:
            if sub[sub["tokenizer"] == tok].empty:
                sys.exit(f"No {tok} {prefix} rows in {' or '.join(results)}")
        for kstem, (column, ylabel) in METRICS.items():
            path = os.path.join(out_dir, f"{kstem}-{mstem}.pdf")
            plot(sub, column, ylabel, path)
            print(f"Wrote {path}")
    path = os.path.join(out_dir, "unseen.pdf")
    plot_unseen(df, path)
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
