import numpy as np
import matplotlib.pyplot as plt

question = "\"I have the resources I need to do my job well.\""
departments = ["Engineering", "Sales", "Marketing", "Support"]
responses = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Sample response counts: one row per department, one column per answer
counts = np.array([
    [4, 10, 18, 42, 26],
    [8, 15, 20, 35, 22],
    [3, 9, 22, 40, 26],
    [12, 20, 25, 28, 15],
])

percents = counts / counts.sum(axis=1, keepdims=True) * 100
colors = ["#ca0020", "#f4a582", "#d9d9d9", "#92c5de", "#0571b0"]
text_colors = ["white", "black", "black", "black", "white"]

# Diverging layout: the neutral segment is centered on zero,
# disagreement extends left and agreement extends right
starts = -(percents[:, 0] + percents[:, 1] + percents[:, 2] / 2)

fig, ax = plt.subplots(figsize=(11, 4.8))
y = np.arange(len(departments))

for i, (label, color) in enumerate(zip(responses, colors)):
    widths = percents[:, i]
    ax.barh(y, widths, left=starts, height=0.6, color=color,
            edgecolor="white", linewidth=1, label=label)
    for row, (start, width) in enumerate(zip(starts, widths)):
        if width >= 6:
            ax.text(start + width / 2, row, f"{width:.0f}%", ha="center", va="center",
                    fontsize=9, color=text_colors[i])
    starts = starts + widths

# Department labels with sample sizes
ax.set_yticks(y)
ax.set_yticklabels([f"{d}\n(n={n})" for d, n in zip(departments, counts.sum(axis=1))])
ax.invert_yaxis()

limit = np.ceil(np.abs(ax.get_xlim()).max() / 10) * 10
ax.set_xlim(-limit, limit)
ax.axvline(0, color="black", linewidth=0.8)
ax.xaxis.set_major_formatter(lambda value, _: f"{abs(value):.0f}%")
ax.set_xlabel("Share of respondents (disagree to the left, agree to the right)")

ax.set_title(question, loc="left", fontsize=13, pad=40)
ax.legend(ncol=5, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=9)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)

plt.tight_layout()
plt.show()
