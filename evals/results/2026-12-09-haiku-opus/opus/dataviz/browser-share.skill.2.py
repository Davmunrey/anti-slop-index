"""Browser market share: the five largest browsers.

The shares below are sample figures, not measurements. Replace them with
figures from a named source and set MEASURE, PERIOD and SOURCE to match.
This script has not been run here: open the saved PNG at full size and check
the labels before you share it.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, PercentFormatter

# Sample data: percent of all page views. Not real measurements.
SHARES = {
    "Chrome": 64.9,
    "Safari": 18.6,
    "Edge": 5.3,
    "Firefox": 2.8,
    "Samsung Internet": 2.4,
}
MEASURE = "Share of page views, all devices, percent"
PERIOD = "Period: none, sample data"
SOURCE = "Source: sample figures for illustration, not measured data"

# Theme, shared by every chart in this script.
INK = "#1f2328"
MUTED = "#57606a"    # ticks, subtitle, source: 6.4:1 on white
GRID = "#e6e8eb"
CONTEXT = "#8c959f"  # the other browsers: 3.0:1 on white
ACCENT = "#0b6bcb"   # the leader, the point of the chart: 5.3:1 on white

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "font.family": "sans-serif",
    "font.size": 10,
    "text.color": INK,
    "axes.edgecolor": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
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
})

# Sort by share, largest first.
ranked = sorted(SHARES.items(), key=lambda item: item[1], reverse=True)
names = [name for name, _ in ranked]
values = [share for _, share in ranked]
colors = [ACCENT] + [CONTEXT] * (len(ranked) - 1)

# The five do not add up to 100, so show the rest. It stays last, not sorted.
remainder = round(100 - sum(values), 1)
if remainder > 0:
    names.append("All other browsers")
    values.append(remainder)
    colors.append(CONTEXT)

fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
rows = list(range(len(names)))
ax.barh(rows, values, color=colors, height=0.62)
ax.set_yticks(rows, names)
ax.invert_yaxis()

ax.set_xlim(0, 100)
ax.xaxis.set_major_locator(MultipleLocator(20))
ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
ax.spines["left"].set_color(INK)  # the zero line every bar starts from

# Two annotations, computed from the data so they stay true when it changes.
leader, leader_share = ranked[0]
runner_up, runner_up_share = ranked[1]
rest_of_top = sum(share for _, share in ranked[1:])
if leader_share > rest_of_top:
    lead_note = f"More than the other {len(ranked) - 1}\nput together"
else:
    lead_note = f"{leader_share / runner_up_share:.1f} times the\nshare of {runner_up}"
note = dict(xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
ax.annotate(lead_note, xy=(leader_share, 0), **note)
ax.annotate(f"Top two together: {leader_share + runner_up_share:.0f}%",
            xy=(runner_up_share, 1), **note)

# Title names metric and scope. Subtitle gives measure, unit and period.
ax.set_title("Browser market share, five largest browsers",
             loc="left", fontsize=13, fontweight="bold", color=INK, pad=30)
ax.annotate(f"{MEASURE}. {PERIOD}.", xy=(0, 1), xycoords="axes fraction",
            xytext=(0, 10), textcoords="offset points", va="bottom",
            fontsize=10, color=MUTED)
ax.annotate(SOURCE, xy=(0, 0), xycoords="axes fraction", xytext=(0, -28),
            textcoords="offset points", va="top", fontsize=8.5, color=MUTED)

fig.savefig("browser_share.png", dpi=200)
plt.show()
