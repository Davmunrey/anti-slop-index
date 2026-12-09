"""Monthly revenue, 2025 against 2024.

The figures are sample values, not real results. Replace REVENUE_2024 and
REVENUE_2025 with your own monthly totals before reading anything into the chart.
Not run here: open the saved PNG and check for clipped or overlapping labels.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Sample data: monthly revenue in thousands of US dollars.
REVENUE_2024 = [182, 175, 198, 204, 211, 219, 207, 201, 226, 238, 251, 289]
REVENUE_2025 = [196, 188, 215, 229, 224, 247, 238, 231, 259, 266, 284, 322]

SOURCE = ("Source: sample data defined in this script, not real results. "
          "Revenue in thousands of US dollars.")
OUTPUT = "revenue_2025_vs_2024.png"

INK = "#1a1a1a"
MUTED = "#5f5f5f"
GRID = "#e6e6e6"
FOCUS = "#1f4e8c"    # 2025, the year being judged
CONTEXT = "#767676"  # 2024, the comparison


def apply_theme():
    """One theme, applied to every chart this script draws."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#b0b0b0",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 6,
        "ytick.major.pad": 6,
        "font.size": 10,
        "text.color": INK,
    })


def dollars_k(value, _pos):
    return f"${value:,.0f}k"


def main():
    if len(REVENUE_2024) != 12 or len(REVENUE_2025) != 12:
        raise ValueError("Each year needs twelve monthly values.")

    apply_theme()
    fig, ax = plt.subplots(figsize=(9, 5.4))
    fig.subplots_adjust(left=0.09, right=0.92, top=0.8, bottom=0.13)
    months = list(range(12))

    ax.plot(months, REVENUE_2024, color=CONTEXT, linewidth=1.8)
    ax.plot(months, REVENUE_2025, color=FOCUS, linewidth=2.6)
    ax.set_xticks(months)
    ax.set_xticklabels(MONTHS)
    ax.set_xlim(-0.3, 11.3)
    ax.yaxis.set_major_formatter(FuncFormatter(dollars_k))

    # Direct labels at the line ends, nudged apart if they would touch.
    low, high = ax.get_ylim()
    min_gap = (high - low) * 0.06
    end_2024, end_2025 = REVENUE_2024[-1], REVENUE_2025[-1]
    if abs(end_2025 - end_2024) < min_gap:
        middle = (end_2024 + end_2025) / 2
        direction = 1 if end_2025 >= end_2024 else -1
        end_2025 = middle + direction * min_gap / 2
        end_2024 = middle - direction * min_gap / 2
    ax.text(11.25, end_2025, "2025", color=FOCUS, fontweight="bold",
            va="center", clip_on=False)
    ax.text(11.25, end_2024, "2024", color=CONTEXT, va="center", clip_on=False)

    # Two notes worked out from the data, so they stay true when it changes.
    change = [(new - old) / old for old, new in zip(REVENUE_2024, REVENUE_2025)]
    best = max(months, key=change.__getitem__)
    worst = min(months, key=change.__getitem__)
    notes = [(best, REVENUE_2025[best], 34,
              f"Biggest rise on 2024: {change[best]:+.0%}")]
    if worst != best:
        notes.append((worst, REVENUE_2024[worst], -38,
                      f"Weakest month against 2024: {change[worst]:+.0%}"))
    for month, y, offset, text in notes:
        ax.plot([month, month], [REVENUE_2024[month], REVENUE_2025[month]],
                color=MUTED, linewidth=1, linestyle=":")
        align = "left" if month < 2 else "right" if month > 9 else "center"
        ax.annotate(text, xy=(month, y), xytext=(0, offset),
                    textcoords="offset points", ha=align, va="center",
                    fontsize=9, color=INK,
                    arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.8,
                                    shrinkA=2, shrinkB=3))

    total_2024, total_2025 = sum(REVENUE_2024), sum(REVENUE_2025)
    fig.text(0.09, 0.93, "Monthly revenue, 2025 against 2024",
             fontsize=14, fontweight="bold")
    fig.text(0.09, 0.875,
             f"Full year: ${total_2025 / 1000:,.2f}m in 2025, "
             f"{total_2025 / total_2024 - 1:+.1%} on ${total_2024 / 1000:,.2f}m in 2024",
             fontsize=10.5, color=MUTED)
    fig.text(0.09, 0.03, SOURCE, fontsize=8.5, color=MUTED)

    fig.savefig(OUTPUT, dpi=200)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
