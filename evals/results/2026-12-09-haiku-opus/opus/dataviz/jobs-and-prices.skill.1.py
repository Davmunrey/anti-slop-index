"""Unemployment and inflation, 2005 to 2024.

Both series are sample data for a fictional economy, not official
statistics. Replace them with real series and update SOURCE before you
share the chart.

The two measures share a unit (percent) but not a meaning, so they are drawn
in two aligned panels with one time axis and one scale, not on a second y-axis.

Not checked: this script was not run when it was written. Open the PNG it
saves and look for clipped or overlapping labels.
"""

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

YEARS = list(range(2005, 2025))

# Annual averages, percent. Sample values.
UNEMPLOYMENT = [6.2, 5.8, 5.5, 6.1, 8.4, 9.1, 8.7, 8.2, 7.6, 6.9,
                6.1, 5.6, 5.2, 4.8, 4.6, 7.9, 6.3, 4.9, 4.7, 4.9]
INFLATION = [2.6, 2.9, 3.1, 3.8, -0.3, 1.4, 2.8, 2.1, 1.5, 1.1,
             0.1, 0.9, 1.8, 2.2, 1.9, 0.8, 4.2, 7.6, 4.5, 2.8]

SOURCE = "Source: sample series written into this script, not official statistics."
OUTFILE = "unemployment_and_inflation.png"

# House theme: one set of choices, reused for every chart.
INK = "#1a1a1a"      # titles and notes
MUTED = "#666666"    # secondary text, 5.7:1 on white
ZERO = "#9e9e9e"     # zero reference line
GRID = "#e6e6e6"
# One fixed colour per measure, kept the same in every chart. Blue and orange
# stay distinct under the common forms of colour blindness, and both pass
# 4.5:1 on white, so they also colour the panel titles.
UNEMPLOYMENT_COLOUR = "#1f5aa6"
INFLATION_COLOUR = "#b85c00"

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
})


def percent(value, _position):
    return f"{value:.0f}%"


def heading(ax, title, subtitle):
    # Placed above the panel title of the top panel.
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 52),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=14, fontweight="bold", color=INK)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 32),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=10.5, color=MUTED)


def footer(ax, text):
    ax.annotate(text, xy=(0, 0), xycoords="axes fraction", xytext=(0, -30),
                textcoords="offset points", ha="left", va="top",
                fontsize=9, color=MUTED)


fig, (ax_u, ax_i) = plt.subplots(2, 1, figsize=(9, 6.4), sharex=True, sharey=True,
                                 gridspec_kw={"hspace": 0.45})

panels = (
    (ax_u, UNEMPLOYMENT, UNEMPLOYMENT_COLOUR,
     "Unemployment rate, % of the labour force"),
    (ax_i, INFLATION, INFLATION_COLOUR,
     "Inflation, % change in consumer prices on a year earlier"),
)

# One shared scale, with room above the highest point for its note.
all_values = UNEMPLOYMENT + INFLATION
ax_u.set_ylim(min(0, min(all_values)) - 0.8, max(all_values) + 1.6)
ax_i.xaxis.set_major_locator(MultipleLocator(5))

for ax, values, colour, label in panels:
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.yaxis.set_major_formatter(FuncFormatter(percent))
    ax.axhline(0, color=ZERO, linewidth=0.9, zorder=1)
    ax.plot(YEARS, values, color=colour, linewidth=2.4, zorder=2)
    # The panel title names the line, so no legend is needed.
    ax.set_title(label, loc="left", fontsize=11, fontweight="bold",
                 color=colour, pad=8)

    # A note computed from the data: the highest point of each series.
    peak = max(range(len(values)), key=lambda i: values[i])
    on_right = peak > len(values) / 2
    ax.plot([YEARS[peak]], [values[peak]], "o", color=colour, markersize=5, zorder=3)
    ax.annotate(f"Highest of the {len(YEARS)} years ({YEARS[peak]})",
                xy=(YEARS[peak], values[peak]),
                xytext=(-8, 4) if on_right else (8, 4), textcoords="offset points",
                ha="right" if on_right else "left", va="bottom",
                fontsize=9.5, color=INK)

heading(ax_u, f"Unemployment and inflation, {YEARS[0]} to {YEARS[-1]}",
        "Annual averages. Sample data for a fictional economy, not official statistics.")
footer(ax_i, SOURCE)

fig.savefig(OUTFILE, bbox_inches="tight")
print(f"Saved {OUTFILE}")
