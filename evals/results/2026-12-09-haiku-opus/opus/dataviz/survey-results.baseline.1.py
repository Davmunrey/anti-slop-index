import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

question = "I have the tools I need to do my job well."
responses = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
departments = ["Engineering", "Sales", "Marketing", "Operations"]

# Sample response counts per department (columns follow `responses`)
counts = np.array([
    [4, 9, 15, 38, 22],
    [10, 18, 20, 30, 12],
    [3, 7, 12, 25, 18],
    [8, 14, 22, 27, 9],
])

totals = counts.sum(axis=1)
percent = counts / totals[:, None] * 100

colors = ["#ca0020", "#f4a582", "#d9d9d9", "#92c5de", "#0571b0"]

# Diverging layout: centre each bar on the middle of the neutral segment
left = -(percent[:, 0] + percent[:, 1] + percent[:, 2] / 2)

fig, ax = plt.subplots(figsize=(11, 4.8))
y = np.arange(len(departments))

for i, (response, color) in enumerate(zip(responses, colors)):
    widths = percent[:, i]
    ax.barh(y, widths, left=left, height=0.6, color=color,
            edgecolor="white", linewidth=0.8, label=response)
    text_color = "white" if i in (0, 4) else "#333333"
    for yi, (start, width) in enumerate(zip(left, widths)):
        if width >= 5:
            ax.text(start + width / 2, yi, f"{width:.0f}%",
                    ha="center", va="center", fontsize=9, color=text_color)
    left = left + widths

ax.axvline(0, color="#555555", linewidth=0.8)

negative = percent[:, 0] + percent[:, 1] + percent[:, 2] / 2
positive = percent[:, 3] + percent[:, 4] + percent[:, 2] / 2
limit = np.ceil(max(negative.max(), positive.max()) / 10) * 10
ax.set_xlim(-limit, limit)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):.0f}%"))

ax.set_yticks(y)
ax.set_yticklabels([f"{d}\n(n={n})" for d, n in zip(departments, totals)])
ax.invert_yaxis()
ax.tick_params(axis="y", length=0)

ax.set_title(f"“{question}”", loc="left",
             fontsize=13, fontweight="bold", pad=24)
ax.text(0, 1.02, "Share of responses by department. Sample data.",
        transform=ax.transAxes, fontsize=10, color="#555555")

ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12),
          frameon=False, fontsize=9)

for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)

plt.tight_layout()
plt.show()
