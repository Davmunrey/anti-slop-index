import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Sample responses, percent of respondents per answer. Replace with the survey export.
departments = {
    "Support":     [4, 8, 12, 46, 30],
    "Sales":       [5, 10, 15, 40, 30],
    "Finance":     [12, 18, 22, 35, 13],
    "Engineering": [10, 20, 25, 30, 15],
}
categories = ["Strongly disagree", "Disagree", "Neither", "Agree", "Strongly agree"]
# Disagree answers in warm tones, neutral in light grey, agree answers in the accent blue.
colors = ["#A4591F", "#E8B27A", "#E5E7EB", "#7FA7CF", "#1F4E8C"]
INK = "#1A1A1A"

# Sort by the share who agree or strongly agree, largest at the top.
order = sorted(departments.items(), key=lambda kv: kv[1][3] + kv[1][4], reverse=True)

fig, ax = plt.subplots(figsize=(9, 4.8))
for row, (name, vals) in enumerate(order):
    # Centre the neutral band on zero so agree and disagree share one baseline.
    x = -(vals[0] + vals[1] + vals[2] / 2)
    for i, value in enumerate(vals):
        ax.barh(row, value, left=x, height=0.6, color=colors[i],
                edgecolor="white", linewidth=0.5)
        x += value
    agree = vals[3] + vals[4]
    right_end = vals[2] / 2 + vals[3] + vals[4]
    ax.text(right_end + 2, row, f"{agree}% agree", va="center", color=INK, fontsize=10)

ax.set_yticks(range(len(order)))
ax.set_yticklabels([name for name, _ in order], color=INK)
ax.invert_yaxis()
ax.tick_params(axis="y", length=0)

ax.axvline(0, color=INK, linewidth=0.8)
ax.set_xlim(-50, 110)
ticks = list(range(-40, 81, 20))
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t)}%" for t in ticks], color="#5F6368")
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.grid(axis="x", color="#E5E7EB", linewidth=0.8)
ax.set_axisbelow(True)

ax.set_title("Agreement with the survey statement by department, sample data",
             loc="left", color=INK)

# Five answer categories, so the legend stays. It sits below the chart.
ax.legend(handles=[Patch(facecolor=c, label=l) for c, l in zip(colors, categories)],
          ncol=5, loc="upper center", bbox_to_anchor=(0.45, -0.12),
          frameon=False, fontsize=9)

fig.text(0.01, 0.01,
         "Source: sample responses written for this script. Departments sorted by share who agree or strongly agree.",
         fontsize=8, color="#5F6368")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("survey_results.png", dpi=200, bbox_inches="tight")
plt.show()
