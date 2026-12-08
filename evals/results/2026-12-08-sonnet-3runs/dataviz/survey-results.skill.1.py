import numpy as np
import matplotlib.pyplot as plt

# Sample data: percent of respondents per answer, each row sums to 100.
# Question: "I have the tools I need to do my job well."
answers = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
data = {
    "Engineering": [4, 9, 17, 41, 29],
    "Sales":       [6, 14, 22, 36, 22],
    "Support":     [12, 23, 22, 30, 13],
    "Finance":     [3, 7, 20, 44, 26],
}
for dept, row in data.items():
    assert sum(row) == 100, dept

# Diverging palette: warm for disagreement, cool for agreement, grey for neutral.
colors = ["#b2412e", "#e08a6b", "#d3d6db", "#7aa6d6", "#1f5fbf"]
TEXT = "#2b2f36"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.edgecolor": "#b8bcc4",
})

# Sort by total agreement, highest at the top.
agree = {d: r[3] + r[4] for d, r in data.items()}
depts = sorted(data, key=lambda d: agree[d])  # lowest first, drawn at the bottom

fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)

for y, dept in enumerate(depts):
    r = np.array(data[dept], dtype=float)
    # Centre the neutral band on zero: disagreement goes left, agreement right.
    starts = [
        -(r[0] + r[1] + r[2] / 2),   # strongly disagree
        -(r[1] + r[2] / 2),          # disagree
        -r[2] / 2,                   # neutral
        r[2] / 2,                    # agree
        r[2] / 2 + r[3],             # strongly agree
    ]
    for s, w, c in zip(starts, r, colors):
        ax.barh(y, w, left=s, color=c, height=0.62, edgecolor="white", linewidth=1)

ax.axvline(0, color="#5b616b", linewidth=1)
ax.set_yticks(range(len(depts)))
ax.set_yticklabels(depts)
ax.tick_params(axis="y", length=0)

ax.set_xlim(-60, 80)
ticks = [-60, -40, -20, 0, 20, 40, 60, 80]
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t)}%" for t in ticks])
ax.grid(axis="x", color="#e6e8ec", linewidth=0.8)
ax.set_axisbelow(True)
ax.set_xlabel("Share of respondents (disagree to the left, agree to the right)")

# Annotation on the department that stands out.
low = depts[0]
ax.annotate(f"{low}: only {agree[low]}% agree,\n35% disagree",
            xy=(-35, 0), xytext=(-58, 1.55),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa"), fontsize=10,
            va="center")

# Five categories, so a legend is the right choice. Order matches the bars.
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
ax.legend(handles, answers, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2),
          frameon=False, fontsize=10, handlelength=1.2, columnspacing=1.2)

best = depts[-1]
fig.suptitle(f"{best} agrees most with the statement; Support agrees least",
             x=0.02, ha="left", fontsize=14.5, fontweight="bold", y=0.98)
ax.set_title("\"I have the tools I need to do my job well\": answers by department, percent",
             loc="left", fontsize=11, color="#5b616b", pad=10)
fig.text(0.02, 0.01, "Source: sample survey data defined in this script, not real responses.",
         fontsize=9, color="#5b616b")

fig.tight_layout(rect=(0, 0.03, 1, 0.94))
fig.savefig("survey_results.png")
plt.show()
