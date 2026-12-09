import matplotlib.pyplot as plt
import numpy as np

# Sample data, not survey results. Share of responses per department, in percent.
# Each department has 100 sample responses, so each row sums to 100.
departments = ["Engineering", "Sales", "Marketing", "Operations"]
scale = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
shares = {
    "Engineering": [6, 14, 20, 38, 22],
    "Sales":       [10, 18, 24, 30, 18],
    "Marketing":   [4, 10, 16, 42, 28],
    "Operations":  [12, 22, 26, 26, 14],
}

# Sort by the share that agrees (agree plus strongly agree), highest first.
order = sorted(departments, key=lambda d: shares[d][3] + shares[d][4], reverse=True)

# Diverging palette: warm for disagree, neutral grey, blue for agree.
colours = ["#8E3B26", "#E3A08C", "#D9D9D9", "#9CC3E0", "#1F6FB2"]
text_colours = ["#FFFFFF", "#222222", "#222222", "#222222", "#FFFFFF"]

plt.rcParams.update({"font.family": "sans-serif"})

fig, ax = plt.subplots(figsize=(10, 5))
y = np.arange(len(order))
left = np.zeros(len(order))

for j, label in enumerate(scale):
    values = np.array([shares[d][j] for d in order])
    bars = ax.barh(y, values, left=left, color=colours[j], label=label,
                   edgecolor="white", height=0.6)
    for bar, v in zip(bars, values):
        # Show a percentage only where the segment is wide enough to read.
        if v >= 6:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2,
                    f"{v}%", ha="center", va="center", color=text_colours[j], fontsize=10)
    left += values

ax.set_yticks(y)
ax.set_yticklabels(order)
ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xlabel("Share of responses (%)")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.18), frameon=False)
ax.set_title("Agreement with the statement, by department (sample data, n = 100 per department)",
             loc="left")
fig.text(0.01, 0.01, "Source: sample data defined in this script, not survey results.",
         fontsize=8, color="#666666")
fig.savefig("survey_results.png", dpi=150, bbox_inches="tight")
plt.show()
