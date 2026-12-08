import matplotlib.pyplot as plt

# Sample data (invented): percent of respondents per answer, per department.
# Question (sample): "I have the tools I need to do my job well."
levels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
responses = {
    "Engineering": [4, 9, 17, 44, 26],
    "Sales":       [8, 18, 24, 35, 15],
    "Support":     [14, 26, 22, 28, 10],
    "Finance":     [3, 7, 20, 46, 24],
}
for dept, row in responses.items():
    assert sum(row) == 100, dept

# Diverging palette: warm for disagreement, grey for neutral, blue for agreement.
colors = ["#b2400f", "#e29a6b", "#d5d8dc", "#7aa6cf", "#1d4e89"]
INK = "#1f2933"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
})

# Sort by net agreement (agree + strongly agree minus disagree levels).
def net(row):
    return row[3] + row[4] - row[0] - row[1]

depts = sorted(responses, key=lambda d: net(responses[d]))  # lowest at the bottom

fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)

for y, dept in enumerate(depts):
    sd, d, n, a, sa = responses[dept]
    # Neutral is centred on zero; disagreement extends left, agreement right.
    starts = [-(n / 2 + d + sd), -(n / 2 + d), -n / 2, n / 2, n / 2 + a]
    widths = [sd, d, n, a, sa]
    for s, w, c in zip(starts, widths, colors):
        ax.barh(y, w, left=s, color=c, height=0.62, edgecolor="white", linewidth=0.8)

ax.axvline(0, color=INK, linewidth=0.8)
ax.set_yticks(range(len(depts)))
ax.set_yticklabels(depts, fontsize=11, color=INK)
ax.tick_params(axis="y", length=0)
ax.set_xlim(-60, 60)
ticks = [-60, -40, -20, 0, 20, 40, 60]
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t)}" for t in ticks], color=INK)
ax.set_xlabel("% of respondents (disagree to the left, agree to the right)")

# Legend kept: five levels, above the four-series limit for direct labels.
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in colors]
ax.legend(handles, levels, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2),
          frameon=False, fontsize=9.5, handlelength=1.2, columnspacing=1.4)

worst = depts[0]
ax.annotate(f"{worst}: {responses[worst][0] + responses[worst][1]}% disagree, "
            f"{responses[worst][3] + responses[worst][4]}% agree",
            xy=(-(responses[worst][2] / 2 + responses[worst][1] + responses[worst][0]), 0),
            xytext=(-58, -0.75), fontsize=10, color=INK, annotation_clip=False)

fig.suptitle("Support is the only department where more people disagree than agree (sample data)",
             x=0.02, ha="left", fontsize=13.5, fontweight="bold", color=INK)
fig.text(0.02, 0.01, "Question: \"I have the tools I need to do my job well.\" "
         "Source: sample responses defined in this script; each row sums to 100%.",
         fontsize=8.5, color="#7a828d")

fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig("survey_results.png")
plt.show()
