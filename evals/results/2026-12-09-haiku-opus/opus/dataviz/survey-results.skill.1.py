"""Answers to one five-point agreement question, by department.

The counts below are sample data, not real survey results. Replace COUNTS,
QUESTION, PERIOD and SOURCE before you share the chart.

Not checked: this script was not run when it was written. Open the PNG it
saves and look for clipped or overlapping labels.
"""

import math

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

QUESTION = "I have the tools I need to do my job well"
PERIOD = "Sample data with no fieldwork dates"
SOURCE = "Source: sample counts written into this script, not real responses."
OUTFILE = "survey_by_department.png"

LEVELS = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Respondents giving each answer, in the order of LEVELS. Sample values.
COUNTS = {
    "Engineering": [4, 9, 15, 38, 18],
    "Sales": [8, 14, 12, 20, 6],
    "Support": [10, 16, 14, 12, 4],
    "Marketing": [2, 6, 9, 17, 11],
}

# House theme: one set of choices, reused for every chart.
INK = "#1a1a1a"      # titles and labels
MUTED = "#666666"    # secondary text, 5.7:1 on white
GRID = "#e6e6e6"
# Diverging scale for ordered answers: orange for disagreement, grey for
# neutral, blue for agreement, darker for stronger. Orange and blue stay apart
# under common colour blindness. The two end colours pass 4.5:1 on white, so
# they also colour the totals.
LEVEL_COLOURS = ["#a8530a", "#e9a66b", "#cfcfcf", "#86aedb", "#1f5aa6"]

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


def abs_percent(value, _position):
    return f"{abs(value):.0f}%"


def heading(ax, title, subtitle):
    # Placed above the legend.
    ax.annotate(title, xy=(0, 1), xycoords="axes fraction", xytext=(0, 58),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=13, fontweight="bold", color=INK)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 38),
                textcoords="offset points", ha="left", va="bottom",
                fontsize=10.5, color=MUTED)


def footer(ax, text):
    ax.annotate(text, xy=(0, 0), xycoords="axes fraction", xytext=(0, -30),
                textcoords="offset points", ha="left", va="top",
                fontsize=9, color=MUTED)


rows = []
for department, counts in COUNTS.items():
    total = sum(counts)
    shares = [count / total * 100 for count in counts]
    rows.append({
        "label": f"{department} (n={total})",
        "shares": shares,
        "disagree": shares[0] + shares[1],
        "agree": shares[3] + shares[4],
        # Bars are centred on the middle of the neutral answer.
        "start": -(shares[0] + shares[1] + shares[2] / 2),
    })

# Departments have no natural order, so sort by agreement.
# barh draws the first row at the bottom, so the most agreement ends on top.
rows.sort(key=lambda row: row["agree"])

fig, ax = plt.subplots(figsize=(9, 4.2))

for y, row in enumerate(rows):
    left = row["start"]
    for share, colour in zip(row["shares"], LEVEL_COLOURS):
        ax.barh(y, share, left=left, height=0.62, color=colour,
                edgecolor="white", linewidth=1)
        left += share

    # Totals for each side; the top row also names them.
    top_row = y == len(rows) - 1
    ax.annotate(f"{row['disagree']:.0f}%" + (" disagree" if top_row else ""),
                xy=(row["start"], y), xytext=(-6, 0), textcoords="offset points",
                ha="right", va="center", fontsize=10, color=LEVEL_COLOURS[0])
    ax.annotate(f"{row['agree']:.0f}%" + (" agree" if top_row else ""),
                xy=(left, y), xytext=(6, 0), textcoords="offset points",
                ha="left", va="center", fontsize=10, color=LEVEL_COLOURS[-1])

# Symmetric axis with room for the totals.
extent = max(max(-row["start"], row["start"] + 100) for row in rows)
limit = 20 * math.ceil((extent + 20) / 20)
ax.set_xlim(-limit, limit)
ax.xaxis.set_major_locator(MultipleLocator(20))
ax.xaxis.set_major_formatter(FuncFormatter(abs_percent))
ax.grid(False)
ax.grid(True, axis="x")
ax.axvline(0, color="#9e9e9e", linewidth=0.8, zorder=0)

ax.set_yticks(range(len(rows)))
ax.set_yticklabels([row["label"] for row in rows], color=INK)
ax.spines["left"].set_visible(False)

# Five answer levels: a legend, in the same left-to-right order as the bars.
ax.legend(handles=[Patch(facecolor=colour, edgecolor="none", label=level)
                   for level, colour in zip(LEVELS, LEVEL_COLOURS)],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(LEVELS),
          frameon=False, fontsize=9.5, handlelength=1.2, columnspacing=1.2,
          borderaxespad=0.3)

heading(ax, f"“{QUESTION}”: answers by department",
        f"Share of respondents in each department. {PERIOD}.")
footer(ax, SOURCE)

fig.savefig(OUTFILE, bbox_inches="tight")
print(f"Saved {OUTFILE}")
