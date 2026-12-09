import matplotlib.pyplot as plt

# Sample answers, not survey results. Replace them with your percentages.
# Each row sums to 100. Order of answers: strongly disagree, disagree,
# neutral, agree, strongly agree.
answers = {
    "Sales (n=40)":       [5, 10, 15, 40, 30],
    "Engineering (n=55)": [4, 12, 20, 42, 22],
    "Operations (n=38)":  [8, 17, 25, 35, 15],
    "HR (n=24)":          [3, 7, 13, 47, 30],
}

labels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
# Diverging palette: warm for disagree, grey for neutral, blue for agree.
colors = ["#8c2d04", "#e08a5b", "#e3e3e3", "#7fb3d9", "#1f5fa8"]
text_colors = ["white", "#222222", "#222222", "#222222", "white"]

# Sort departments by share who agree or strongly agree, largest first.
order = sorted(answers, key=lambda d: answers[d][3] + answers[d][4], reverse=True)

fig, ax = plt.subplots(figsize=(9, 4.8))
start = [0.0] * len(order)
for j, (label, color) in enumerate(zip(labels, colors)):
    widths = [answers[d][j] for d in order]
    bars = ax.barh(order, widths, left=start, color=color, height=0.6,
                   label=label, edgecolor="white", linewidth=0.8)
    for bar, width, offset in zip(bars, widths, start):
        if width >= 5:
            ax.text(offset + width / 2, bar.get_y() + bar.get_height() / 2,
                    f"{width}%", ha="center", va="center", fontsize=9,
                    color=text_colors[j])
    start = [s + w for s, w in zip(start, widths)]

ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xticks([])
for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color("#444444")
ax.tick_params(axis="y", length=0, colors="#333333")

# Five series: keep the legend, no direct labels.
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=5,
          frameon=False, fontsize=9, handlelength=1.2)

ax.set_title("Agreement with \"I have the tools I need to do my job\", by department (sample data)",
             loc="left", fontweight="bold")
fig.text(0.01, 0.01,
         "Unit: share of respondents, %. Source: sample answers defined in this script.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
plt.show()
