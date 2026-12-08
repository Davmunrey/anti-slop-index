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
    [8, 15, 25, 32, 20],   # Sales
    [3, 12, 30, 35, 20],   # Marketing
    [12, 20, 28, 25, 15],  # Support
])

colors = ["#b2182b", "#ef8a62", "#d9d9d9", "#67a9cf", "#2166ac"]

fig, ax = plt.subplots(figsize=(10, 5))

left = np.zeros(len(departments))
for i, label in enumerate(responses):
    ax.barh(departments, data[:, i], left=left, color=colors[i], label=label)
    for y, (l, v) in enumerate(zip(left, data[:, i])):
        ax.text(l + v / 2, y, f"{v}%", ha="center", va="center",
                color="white" if i in (0, 4) else "black", fontsize=9)
    left += data[:, i]

ax.set_xlim(0, 100)
ax.set_xlabel("Percentage of respondents")
ax.set_title("'I feel my work is valued': Responses by Department",
             fontsize=14, fontweight="bold")
ax.invert_yaxis()
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=False)

plt.tight_layout()
plt.show()
