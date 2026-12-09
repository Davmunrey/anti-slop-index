"""Answers to one five-point agreement question, by department.

The counts below are sample data, not real survey responses. Replace them
and set QUESTION, PERIOD and SOURCE to match your survey. This script has not
been run here: open the saved PNG at full size and check the labels before
you share it.

Layout: disagreement runs left of zero and agreement right of zero. Neutral
answers get their own panel on the same scale, so every bar starts at zero.
"""
import math

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

QUESTION = "I have the tools I need to do my job well"
PERIOD = "Period: none, sample data"
SOURCE = "Source: sample counts for illustration, not real responses"

SCALE = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
# Sample data: number of respondents giving each answer, in SCALE order.
COUNTS = {
    "Engineering": [4, 9, 12, 28, 17],
    "Sales": [6, 11, 9, 16, 8],
    "Support": [9, 14, 10, 11, 4],
    "Finance": [2, 4, 6, 13, 7],
}

# Theme, shared by every chart in this script. Diverging colours for an
# ordered scale: orange for disagree, blue for agree, grey for the midpoint.
# Orange against blue stays apart for the common forms of colour blindness.
INK = "#1f2328"
MUTED = "#57606a"  # ticks, subtitle, source: 6.4:1 on white
GRID = "#e6e8eb"
COLORS = {
    "Strongly disagree": "#8a3a0c",
    "Disagree": "#c96a2b",        # 3.8:1 on white
    "Neutral": "#8c959f",         # 3.0:1 on white
    "Agree": "#5b8fd1",           # 3.3:1 on white
    "Strongly agree": "#1d4f91",
}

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

# Shares of each department's respondents.
rows = []
for dept, counts in COUNTS.items():
    n = sum(counts)
    sd, d, neutral, a, sa = (c / n for c in counts)
    rows.append({"dept": dept, "n": n, "sd": sd, "d": d, "neutral": neutral,
                 "a": a, "sa": sa, "disagree": sd + d, "agree": a + sa})
# Sort by net agreement. barh draws from the bottom, so the highest ends on top.
rows.sort(key=lambda r: r["agree"] - r["disagree"])

LIMIT = 1.0
STEP = 0.25
neutral_limit = max(STEP, math.ceil(max(r["neutral"] for r in rows) / STEP) * STEP)

# Width ratios match the data ranges, so both panels share one scale.
fig, (ax, ax_n) = plt.subplots(
    1, 2, sharey=True, figsize=(9, 4.8), layout="constrained",
    gridspec_kw={"width_ratios": [2 * LIMIT, neutral_limit]},
)

HEIGHT = 0.62
edge = dict(edgecolor="white", linewidth=1)
for i, r in enumerate(rows):
    ax.barh(i, -r["d"], height=HEIGHT, color=COLORS["Disagree"], **edge)
    ax.barh(i, -r["sd"], left=-r["d"], height=HEIGHT,
            color=COLORS["Strongly disagree"], **edge)
    ax.barh(i, r["a"], height=HEIGHT, color=COLORS["Agree"], **edge)
    ax.barh(i, r["sa"], left=r["a"], height=HEIGHT,
            color=COLORS["Strongly agree"], **edge)
    ax_n.barh(i, r["neutral"], height=HEIGHT, color=COLORS["Neutral"], **edge)

percent = FuncFormatter(lambda v, _: f"{abs(v):.0%}")
ax.set_xlim(-LIMIT, LIMIT)
ax_n.set_xlim(0, neutral_limit)
for axis in (ax, ax_n):
    axis.xaxis.set_major_locator(MultipleLocator(STEP))
    axis.xaxis.set_major_formatter(percent)
    axis.axvline(0, color=INK, linewidth=1)  # the zero line every bar starts from

ax.set_yticks(range(len(rows)),
              [f"{r['dept']}\n(n = {r['n']})" for r in rows])
ax_n.set_title("Neutral", loc="left", fontsize=9.5, color=MUTED)

# Two annotations, computed from the data so they stay true when it changes.
most_agree = max(range(len(rows)), key=lambda i: rows[i]["agree"])
most_disagree = max(range(len(rows)), key=lambda i: rows[i]["disagree"])
note = dict(textcoords="offset points", va="center", fontsize=9, color=INK)
ax.annotate("Most agreement", xy=(rows[most_agree]["agree"], most_agree),
            xytext=(6, 0), ha="left", **note)
ax.annotate("Most disagreement", xy=(-rows[most_disagree]["disagree"], most_disagree),
            xytext=(-6, 0), ha="right", **note)

# Five answer categories: more than four, so a legend, in scale order.
ax.legend(handles=[Patch(facecolor=COLORS[k], label=k) for k in SCALE],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(SCALE),
          frameon=False, fontsize=9, handlelength=1, handleheight=1,
          handletextpad=0.4, columnspacing=1.2, borderaxespad=0.3)

# Title names the question and scope. Subtitle gives unit and period.
ax.set_title(f"Answers to “{QUESTION}”, by department",
             loc="left", fontsize=13, fontweight="bold", color=INK, pad=50)
ax.annotate(f"Share of respondents in each department. {PERIOD}.",
            xy=(0, 1), xycoords="axes fraction", xytext=(0, 30),
            textcoords="offset points", va="bottom", fontsize=10, color=MUTED)
ax.annotate(SOURCE, xy=(0, 0), xycoords="axes fraction", xytext=(0, -28),
            textcoords="offset points", va="top", fontsize=8.5, color=MUTED)

fig.savefig("survey_by_department.png", dpi=200)
plt.show()
