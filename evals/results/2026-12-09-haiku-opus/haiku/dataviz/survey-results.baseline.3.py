```python
import matplotlib.pyplot as plt
import numpy as np

departments = ["Engineering", "Sales", "Marketing", "Operations"]
scale = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Percent of respondents per department; each row sums to 100
responses = np.array([
    [5, 12, 18, 40, 25],   # Engineering
    [8, 15, 22, 35, 20],   # Sales
    [4, 10, 16, 42, 28],   # Marketing
    [10, 20, 25, 30, 15],  # Operations
])

colors = ["#C44E52", "#F28E8E", "#CCCCCC", "#8DBCE0", "#4C72B0"]

fig, ax = plt.subplots(figsize=(11, 5))
left = np.zeros(len(departments))

for i, label in enumerate(scale):
    ax.barh(departments, responses[:, i], left=left, color=colors[i], label=label)
    left += responses[:, i]

ax.set_xlim(0, 100)
ax.set_xlabel("Share of respondents (%)")
ax.set_title("Agreement with the survey statement, by department")
ax.invert_yaxis()
ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=False)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
```
