import numpy as np
import matplotlib.pyplot as plt

departments = ["Engineering", "Sales", "Marketing", "Support"]
responses = [
    "Strongly disagree",
    "Disagree",
    "Neutral",
    "Agree",
    "Strongly agree",
]

# Percentage of respondents per answer (each row sums to 100)
data = np.array([
    [5, 10, 20, 40, 25],   # Engineering
    [10, 15, 25, 30, 20],  # Sales
    [4, 8, 18, 45, 25],    # Marketing
    [15, 20, 25, 25, 15],  # Support
])

colors = ["#d73027", "#fc8d59", "#d9d9d9", "#91bfdb", "#4575b4"]

fig, ax = plt.subplots(figsize=(10, 5))

left = np.zeros(len(departments))
for i, label in enumerate(responses):
    ax.barh(departments, data[:, i], left=left, label=label, color=colors[i])
    for j, value in enumerate(data[:, i]):
        ax.text(left[j] + value / 2, j, f"{value}%", ha="center", va="center", fontsize=9)
    left += data[:, i]

ax.set_xlim(0, 100)
ax.set_xlabel("Share of respondents (%)")
ax.set_title("Survey: 'I feel valued at work' by department")
ax.invert_yaxis()
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=5, frameon=False)

plt.tight_layout()
plt.show()
