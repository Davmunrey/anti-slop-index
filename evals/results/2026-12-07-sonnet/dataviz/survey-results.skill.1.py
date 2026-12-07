import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# SAMPLE DATA: % of respondents per answer (each row sums to 100).
# Question: "I have the tools I need to do my job well."
LEVELS = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
DATA = {
    "Engineering": [4, 9, 17, 46, 24],
    "Sales":       [8, 18, 22, 34, 18],
    "Support":     [12, 26, 24, 27, 11],
    "Finance":     [3, 8, 24, 43, 22],
}
for dept, row in DATA.items():
    assert sum(row) == 100, dept

# Diverging palette: warm = disagree, grey = neutral, blue = agree.
COLORS = ["#b2431f", "#e3a07e", "#d4d7dc", "#8fb2e3", "#1f5fbf"]
INK = "#222222"

# Sort departments by net agreement (agree + strongly agree - disagree side).
def net(row):
    return row[3] + row[4] - row[0] - row[1]

depts = sorted(DATA, key=lambda d: net(DATA[d]))   # lowest first -> bottom of chart

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.edgecolor": "#b8bcc2",
})

fig, ax = plt.subplots(figsize=(9.5, 4.8))

for i, d in enumerate(depts):
    row = np.array(DATA[d], dtype=float)
    # Centre the neutral band on zero; disagree extends left, agree right.
    left = -(row[0] + row[1] + row[2] / 2)
    for val, color in zip(row, COLORS):
        ax.barh(i, val, left=left, color=color, height=0.6, edgecolor="white", linewidth=0.8)
        left += val

ax.axvline(0, color="#555", linewidth=0.9)
ax.set_yticks(range(len(depts)))
ax.set_yticklabels(depts, fontsize=11, color=INK)
ax.tick_params(axis="y", length=0)

ax.set_xlim(-60, 80)
ticks = [-60, -40, -20, 0, 20, 40, 60, 80]
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t)}%" for t in ticks], color=INK)
ax.set_xlabel("Share of respondents (neutral centred on zero)", color=INK)
ax.xaxis.grid(True, color="#e6e8eb", linewidth=0.8)
ax.set_axisbelow(True)

# Five categories: a legend is the right choice here.
ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(COLORS, LEVELS)],
          loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=5,
          frameon=False, fontsize=9.5, handlelength=1.2, columnspacing=1.4)

# Annotation: the finding
s = depts.index("Support")
ax.annotate("Support: 38% disagree, 38% agree,\nthe only team with no net agreement",
            xy=(-30, s), xytext=(30, s - 0.05), fontsize=9.5, color=INK, va="center",
            arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))

fig.suptitle("Support is the only department where fewer than 40% agree they have the tools they need",
             x=0.02, ha="left", fontsize=13, fontweight="bold", color=INK)
fig.text(0.02, 0.015,
         "Share of respondents by answer, %. Sample data defined in this script; not a real survey.",
         fontsize=8.5, color="#6b7078")

fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig("survey_results.png", dpi=200)
plt.show()
