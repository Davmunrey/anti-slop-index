import matplotlib.pyplot as plt
import numpy as np

departments = ["Engineering", "Sales", "Marketing", "Operations"]

categories = [
    "Strongly disagree",
    "Disagree",
    "Neutral",
    "Agree",
    "Strongly agree",
]

# Sample counts: rows are departments, columns follow the categories above.
counts = np.array([
    [4, 9, 12, 28, 17],   # Engineering
    [7, 11, 15, 19, 8],   # Sales
    [3, 6, 10, 22, 14],   # Marketing
    [6, 10, 18, 16, 9],   # Operations
])

percentages = counts / counts.sum(axis=1, keepdims=True) * 100

colors = ["#b91c1c", "#f87171", "#d1d5db", "#60a5fa", "#1d4ed8"]

fig, ax = plt.subplots(figsize=(11, 6))
left = np.zeros(len(departments))

for i, category in enumerate(categories):
    bars = ax.barh(departments, percentages[:, i], left=left,
                   color=colors[i], label=category, edgecolor="white")
    for bar, pct in zip(bars, percentages[:, i]):
        if pct >= 5:
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_y() + bar.get_height() / 2,
                    f"{pct:.0f}%", ha="center", va="center", fontsize=9)
    left += percentages[:, i]

ax.set_xlim(0, 100)
ax.set_xlabel("Share of responses (%)")
ax.set_title("Agreement with the statement, by department (sample data)")
ax.invert_yaxis()
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=False)

plt.tight_layout()
plt.show()
