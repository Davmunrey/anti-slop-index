"""Monthly revenue in 2025 against 2024.

REVENUE_2024 and REVENUE_2025 hold sample numbers, not real results.
Replace them with your figures and update SOURCE before you share the chart.

Not checked: this script was not run when it was written. Open the PNG it
saves and look for clipped or overlapping text, especially the two notes,
which are placed from the data.
"""

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Revenue per month, thousands of US dollars. Sample values.
REVENUE_2024 = [182, 175, 198, 204, 211, 219, 207, 213, 226, 232, 248, 271]
REVENUE_2025 = [196, 188, 214, 221, 209, 236, 241, 238, 252, 263, 279, 305]

SOURCE = "Source: sample figures written into this script, not actual results."
OUTFILE = "revenue_2024_vs_2025.png"

# House theme: one set of choices, reused for every chart.
INK = "#1a1a1a"      # titles and notes
MUTED = "#666666"    # secondary text, 5.7:1 on white
CONTEXT = "#8c8c8c"  # the comparison year, 3.4:1 on white
ACCENT = "#1f5aa6"   # the year in focus, 6.8:1 on white
GRID = "#e6e6e6"

plt.rcParams.update({
    "figure.figsize": (9, 5),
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


def usd_thousands(value, _position):
    return f"${value:,.0f}k"


def heading(ax, title, subtitle):
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 34),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=14, fontweight="bold", color=INK)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 14),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=10.5, color=MUTED)


def footer(ax, text):
    ax.annotate(text, xy=(0, 0), xycoords="axes fraction", xytext=(0, -34),
                textcoords="offset points", ha="left", va="top",
                fontsize=9, color=MUTED)


fig, ax = plt.subplots()
x = list(range(len(MONTHS)))

ax.plot(x, REVENUE_2024, color=CONTEXT, linewidth=2)
ax.plot(x, REVENUE_2025, color=ACCENT, linewidth=2.6)

ax.set_xticks(x)
ax.set_xticklabels(MONTHS)
ax.set_xlim(-0.4, len(MONTHS) - 0.6)
ax.margins(y=0.2)
ax.yaxis.set_major_formatter(FuncFormatter(usd_thousands))

# Name each line at its end instead of using a legend.
last = len(MONTHS) - 1
for values, label, colour in ((REVENUE_2025, "2025", ACCENT),
                              (REVENUE_2024, "2024", MUTED)):
    ax.annotate(label, xy=(last, values[last]), xytext=(8, 0),
                textcoords="offset points", va="center",
                color=colour, fontweight="bold")

# Two notes computed from the data, so they stay true when the numbers change.
change = [(new - old) / old * 100 for old, new in zip(REVENUE_2024, REVENUE_2025)]
best = max(x, key=lambda i: change[i])
worst = min(x, key=lambda i: change[i])

ax.plot([best], [REVENUE_2025[best]], "o", color=ACCENT, markersize=5)
ax.annotate(f"{MONTHS[best]} {change[best]:+.0f}% on 2024\nlargest rise",
            xy=(best, max(REVENUE_2024[best], REVENUE_2025[best])),
            xytext=(0, 12), textcoords="offset points",
            ha="center", va="bottom", fontsize=9.5, color=INK)

ax.plot([worst], [REVENUE_2025[worst]], "o", color=ACCENT, markersize=5)
ax.annotate(f"{MONTHS[worst]} {change[worst]:+.0f}% on 2024\nweakest month",
            xy=(worst, min(REVENUE_2024[worst], REVENUE_2025[worst])),
            xytext=(0, -14), textcoords="offset points",
            ha="center", va="top", fontsize=9.5, color=INK)

heading(ax, "Monthly revenue, 2025 against 2024",
        "Revenue per month in US dollars, January to December. Sample figures.")
footer(ax, SOURCE)

fig.savefig(OUTFILE, bbox_inches="tight")
print(f"Saved {OUTFILE}")
