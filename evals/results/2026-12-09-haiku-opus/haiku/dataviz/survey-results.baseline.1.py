import matplotlib.pyplot as plt
import numpy as np

departments = ["Engineering", "Sales", "Marketing", "Operations"]

# Percent of respondents per answer, each row sums to 100
labels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
responses = np.array([
    [5, 10, 15, 40, 30],   # Engineering
    [8, 12, 20, 35, 25],   # Sales
    [4, 9, 17, 42, 28],    # Marketing
    [12, 18, 25, 28, 17],  # Operations
])

colors = ["#C44E52", "#F5A25D", "#D3D3D3", "#8EC3E6", "#4C72B0"]

fig, ax = plt.subplots(figsize=(10, 6))
left = np.zeros(len(departments))

for i, label in enumerate(labels):
    values = responses[:, i]
    bars = ax.barh(departments, values, left=left, color=colors[i], label=label)
    for bar, value, start in zip(bars, values, left):
        if value >= 5:
            ax.text(start + value / 2, bar.get_y() + bar.get_height() / 2,
                    f"{value}%", ha="center", va="center", fontsize=9)
    left += values

ax.set_xlim(0, 100)
ax.set_xlabel("Percent of respondents")
ax.set_title("Agreement with: \"I have the tools I need to do my job\" (sample data)")
ax.invert_yaxis()
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)

plt.tight_layout()
plt.show()
