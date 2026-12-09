"""Browser market share in one month.

The shares are sample values, not measured data. Replace SHARES, PERIOD and
SOURCE with figures from a real source before publishing the chart.
Not run here: open the saved PNG and check for clipped or overlapping labels.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

# Sample data: share of page views, all platforms, worldwide, in percent.
SHARES = {
    "Chrome": 64.8,
    "Safari": 18.6,
    "Edge": 5.3,
    "Firefox": 2.7,
    "Samsung Internet": 2.4,
}
PERIOD = "Sample month"
SOURCE = "Source: sample data defined in this script, not measured results."
OUTPUT = "browser_share.png"

INK = "#1a1a1a"
MUTED = "#5f5f5f"
GRID = "#e6e6e6"
FOCUS = "#1f4e8c"    # the leading browser
CONTEXT = "#8c8c8c"  # every other browser

COUNT_WORDS = {2: "two", 3: "three", 4: "four"}


def apply_theme():
    """One theme, applied to every chart this script draws."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.grid": True,
        "axes.grid.axis": "x",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "ytick.major.pad": 8,
        "font.size": 10,
        "text.color": INK,
    })


def main():
    ranked = sorted(SHARES.items(), key=lambda item: item[1], reverse=True)
    names = [name for name, _ in ranked]
    values = [value for _, value in ranked]
    rest = 100 - sum(values)

    apply_theme()
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    fig.subplots_adjust(left=0.19, right=0.96, top=0.76, bottom=0.14)

    rows = list(range(len(values)))
    colours = [FOCUS] + [CONTEXT] * (len(values) - 1)
    ax.barh(rows, values, height=0.62, color=colours)
    ax.set_yticks(rows)
    ax.set_yticklabels(names, fontsize=11)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.1)
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:.0f}%"))
    ax.axvline(0, color=INK, linewidth=1)  # zero baseline

    # Note on the leader, worked out from the data.
    leader, others = values[0], values[1:]
    if leader > sum(others):
        lead_note = f"More than the other {COUNT_WORDS.get(len(others), len(others))} combined"
    else:
        lead_note = f"{leader / values[1]:.1f} times the share of {names[1]}"
    inside = leader >= 0.45 * ax.get_xlim()[1]
    ax.text(1.5 if inside else leader + 1.5, 0, lead_note,
            color="white" if inside else INK, fontsize=10,
            fontweight="bold", va="center")

    # Note on the tail: how little the smallest browsers add up to.
    tail = values[2:]
    if len(tail) >= 2:
        first, last = 2 - 0.31, len(values) - 1 + 0.31
        x = max(tail) + 1.5
        tail_note = f"These {COUNT_WORDS.get(len(tail), len(tail))} combined: {sum(tail):.1f}%"
        if sum(tail) < values[1]:
            tail_note += f", less than {names[1]} alone"
        ax.plot([x, x], [first, last], color=MUTED, linewidth=0.9)
        ax.text(x + 1, (first + last) / 2, tail_note,
                va="center", fontsize=9.5, color=INK)

    fig.text(0.03, 0.92, "Browser market share, worldwide",
             fontsize=14, fontweight="bold")
    fig.text(0.03, 0.855,
             f"Share of page views on all platforms. {PERIOD}. "
             f"Other browsers make up the remaining {rest:.1f}%.",
             fontsize=10.5, color=MUTED)
    fig.text(0.03, 0.03, SOURCE, fontsize=8.5, color=MUTED)

    fig.savefig(OUTPUT, dpi=200)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
