import numpy as np
import matplotlib.pyplot as plt

# Question: "I have the tools I need to do my job well."
departments = ["Engineering", "Sales", "Marketing", "Support"]
responses = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Sample counts of respondents per answer, per department
counts = np.array([
    [3, 8, 12, 30, 17],   # Engineering
    [6, 11, 9, 18, 6],    # Sales
    [2, 5, 10, 15, 8],    # Marketing
    [9, 14, 11, 13, 5],   # Support
])

# Convert to percentages of each department's respondents
percent = counts / counts.sum(axis=1, keepdims=True) * 100

colors = ["#c0392b", "#e88a7d", "#d5d8dc", "#7fb3d5", "#1f618d"]

# Diverging stacked bar: disagree to the left of zero, agree to the right,
# neutral split evenly across the centre line.
left_start = -(percent[:, 0] + percent[:, 1] + percent[:, 2] / 2)

fig, ax = plt.subplots(figsize=(11, 4.8))

y = np.arange(len(departments))
starts = left_start.copy()
for i, (label, color) in enumerate(zip(responses, colors)):
    widths = percent[:, i]
    ax.barh(y, widths, left=starts, color=color, edgecolor="white",
            height=0.6, label=label)
    for yi, (s, w) in enumerate(zip(starts, widths)):
        if w >= 6:
            text_color = "white" if i in (0, 4) else "#222222"
            ax.text(s + w / 2, yi, f"{w:.0f}%", ha="center", va="center",
                    fontsize=9, color=text_color)
    starts = starts + widths

ax.axvline(0, color="#555555", linewidth=1)

ax.set_yticks(y)
ax.set_yticklabels([f"{d} (n={n})" for d, n in zip(departments, counts.sum(axis=1))])
ax.invert_yaxis()

limit = np.ceil(max(abs(left_start.min()), (left_start + 100).max()) / 10) * 10
ax.set_xlim(-limit, limit)
ticks = np.arange(-limit, limit + 1, 20)
ax.set_xticks(ticks)
ax.set_xticklabels([f"{abs(t):.0f}%" for t in ticks])
ax.set_xlabel("Share of respondents")

ax.set_title('"I have the tools I need to do my job well."', fontsize=13, loc="left", pad=36)
ax.legend(ncol=5, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=9)

for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)

plt.tight_layout()
plt.show()
