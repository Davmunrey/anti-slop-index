import numpy as np
import matplotlib.pyplot as plt

departments = ["Engineering", "Sales", "Marketing", "Support"]
responses = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Percentage of respondents per department (rows) for each response (columns)
data = np.array([
    [5, 10, 20, 40, 25],
    [10, 15, 25, 35, 15],
    [4, 8, 18, 45, 25],
    [15, 20, 30, 25, 10],
])

colors = ["#d7191c", "#fdae61", "#cccccc", "#a6d96a", "#1a9641"]

fig, ax = plt.subplots(figsize=(10, 5))

left = np.zeros(len(departments))
for i, label in enumerate(responses):
    ax.barh(departments, data[:, i], left=left, color=colors[i], label=label)
    for y, (l, v) in enumerate(zip(left, data[:, i])):
        ax.text(l + v / 2, y, f"{v}%", ha="center", va="center", fontsize=9)
    left += data[:, i]

ax.set_xlim(0, 100)
ax.set_xlabel("Percentage of respondents")
ax.set_title("Survey Responses by Department")
ax.invert_yaxis()
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)

plt.tight_layout()
plt.show()
