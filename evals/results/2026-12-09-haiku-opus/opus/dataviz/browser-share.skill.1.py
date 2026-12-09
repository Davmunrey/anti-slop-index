"""Market share of the five largest web browsers.

The shares below are sample figures, not measured data. Replace them and
update MEASURE, PERIOD and SOURCE before you share the chart.

Not checked: this script was not run when it was written. Open the PNG it
saves and look for clipped or overlapping labels.
"""

import matplotlib.pyplot as plt

# Percent of page views. Sample values.
SHARES = {
    "Chrome": 65.0,
    "Safari": 18.5,
    "Edge": 5.2,
    "Firefox": 2.7,
    "Samsung Internet": 2.3,
}
MEASURE = "Share of page views on all devices, percent"
PERIOD = "Sample figures with no real period"
SOURCE = "Source: sample figures written into this script, not measured data."
OUTFILE = "browser_share.png"

# House theme: one set of choices, reused for every chart.
INK = "#1a1a1a"      # titles, labels and values
MUTED = "#666666"    # secondary text, 5.7:1 on white
ACCENT = "#1f5aa6"   # the data; white text on it is 6.8:1
GRID = "#e6e6e6"

plt.rcParams.update({
    "figure.facecolor": "white",
    "savefig.dpi": 200,
    "font.size": 11,
    "axes.facecolor": "white",
    "axes.edgecolor": "#bdbdbd",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "xtick.major.pad": 6,
    "ytick.major.pad": 6,
})


def heading(ax, title, subtitle):
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 30),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=14, fontweight="bold", color=INK)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 12),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=10.5, color=MUTED)


def footer(ax, text):
    ax.annotate(text, xy=(0, 0), xycoords="axes fraction", xytext=(0, -10),
                textcoords="offset points", ha="left", va="top",
                fontsize=9, color=MUTED)


# Sorted by share; barh draws the first item at the bottom, so the largest ends on top.
ranked = sorted(SHARES.items(), key=lambda item: item[1])
names = [name for name, _ in ranked]
values = [value for _, value in ranked]
rest = 100 - sum(values)

fig, ax = plt.subplots(figsize=(8, 3.6))
bars = ax.barh(names, values, height=0.62, color=ACCENT)

# Bars start at zero. The printed values replace the x axis, so each share appears once.
ax.set_xlim(0, max(values) * 1.12)
ax.xaxis.set_visible(False)
ax.grid(False)
ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", labelsize=11, labelcolor=INK)

for bar, value in zip(bars, values):
    ax.annotate(f"{value:.1f}%",
                xy=(bar.get_width(), bar.get_y() + bar.get_height() / 2),
                xytext=(6, 0), textcoords="offset points",
                ha="left", va="center", fontsize=10.5, color=INK)

# A note computed from the data, shown only when it is true.
leader = bars[-1]
if values[-1] > sum(values[:-1]):
    ax.annotate(f"More than the other {len(values) - 1} combined",
                xy=(leader.get_width(), leader.get_y() + leader.get_height() / 2),
                xytext=(-8, 0), textcoords="offset points",
                ha="right", va="center", fontsize=10, color="white")

subtitle = f"{MEASURE}. {PERIOD}."
if rest > 0:
    subtitle += f" Other browsers hold the remaining {rest:.1f}%."

heading(ax, "Browser market share, five largest browsers", subtitle)
footer(ax, SOURCE)

fig.savefig(OUTFILE, bbox_inches="tight")
print(f"Saved {OUTFILE}")
