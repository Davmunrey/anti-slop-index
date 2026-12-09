"""Monthly revenue, 2025 against 2024.

The two lists below are placeholder figures, not real results. Replace them
with your own numbers and update SOURCE. This script has not been run here:
open the saved PNG at full size and check for clipped or overlapping labels
before you share it.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# Data: placeholder revenue per month, thousands of US dollars.
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
REVENUE_2024 = [412, 398, 455, 471, 489, 502, 478, 495, 521, 548, 590, 634]
REVENUE_2025 = [448, 431, 497, 509, 538, 561, 529, 552, 584, 611, 662, 708]
SOURCE = "Source: placeholder figures for illustration, not real results"

assert len(REVENUE_2024) == len(REVENUE_2025) == len(MONTHS)

# Theme, shared by every chart in this script.
INK = "#1f2328"      # title and annotations
MUTED = "#57606a"    # ticks, subtitle, source: 6.4:1 on white
GRID = "#e6e8eb"
CONTEXT = "#7d8590"  # 2024, the comparison: 3.7:1 on white
ACCENT = "#0b6bcb"   # 2025, the year in focus: 5.3:1 on white

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "font.family": "sans-serif",
    "font.size": 10,
    "text.color": INK,
    "axes.edgecolor": MUTED,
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
})

fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
x = list(range(len(MONTHS)))
ax.plot(x, REVENUE_2024, color=CONTEXT, linewidth=2)
ax.plot(x, REVENUE_2025, color=ACCENT, linewidth=2.5)

ax.set_xticks(x, MONTHS)
ax.set_xlim(-0.4, len(MONTHS))  # room on the right for the line labels
ax.margins(y=0.15)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}k"))

# Label each line where it ends instead of using a legend.
y_low, y_high = ax.get_ylim()
min_gap = 0.07 * (y_high - y_low)
end_2024, end_2025 = REVENUE_2024[-1], REVENUE_2025[-1]
if abs(end_2025 - end_2024) < min_gap:  # nudge apart labels that would touch
    middle = (end_2024 + end_2025) / 2
    sign = 1 if end_2025 >= end_2024 else -1
    end_2025 = middle + sign * min_gap / 2
    end_2024 = middle - sign * min_gap / 2
label_x = len(MONTHS) - 1 + 0.2
ax.text(label_x, end_2024, "2024", color=MUTED, fontweight="bold", va="center")
ax.text(label_x, end_2025, "2025", color=ACCENT, fontweight="bold", va="center")

# Two annotations, computed from the data so they stay true when it changes.
change = [new / old - 1 for old, new in zip(REVENUE_2024, REVENUE_2025)]
best = max(x, key=lambda i: change[i])
weakest = min(x, key=lambda i: change[i])


def note(i, y, text, dy):
    on_left = i < len(MONTHS) / 2
    ax.annotate(
        text, xy=(i, y), xytext=(8 if on_left else -8, dy), textcoords="offset points",
        ha="left" if on_left else "right", va="center", fontsize=9, color=INK,
        arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.8, shrinkA=2, shrinkB=3),
    )


note(best, REVENUE_2025[best],
     f"{MONTHS[best]}: {change[best]:+.0%} on a year earlier, the best month", 20)
note(weakest, REVENUE_2024[weakest],
     f"{MONTHS[weakest]}: {change[weakest]:+.0%} on a year earlier, the weakest month", -24)

# Title names metric, scope and period. Subtitle gives the unit.
total_2024, total_2025 = sum(REVENUE_2024), sum(REVENUE_2025)
ax.set_title("Monthly revenue, January to December, 2025 against 2024",
             loc="left", fontsize=13, fontweight="bold", color=INK, pad=30)
ax.annotate(
    f"Thousands of US dollars. Full year: ${total_2025:,}k in 2025, "
    f"${total_2024:,}k in 2024 ({total_2025 / total_2024 - 1:+.0%}).",
    xy=(0, 1), xycoords="axes fraction", xytext=(0, 10), textcoords="offset points",
    va="bottom", fontsize=10, color=MUTED,
)
ax.annotate(SOURCE, xy=(0, 0), xycoords="axes fraction", xytext=(0, -28),
            textcoords="offset points", va="top", fontsize=8.5, color=MUTED)

fig.savefig("revenue_2024_vs_2025.png", dpi=200)
plt.show()
