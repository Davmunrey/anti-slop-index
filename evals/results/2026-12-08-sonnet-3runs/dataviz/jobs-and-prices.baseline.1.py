import numpy as np
import matplotlib.pyplot as plt

years = np.arange(2005, 2025)

unemployment = np.array([
    5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
    5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0,
])

inflation = np.array([
    3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
    0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9,
])

fig, ax1 = plt.subplots(figsize=(11, 6))

color1 = "tab:blue"
color2 = "tab:red"

ax1.plot(years, unemployment, color=color1, marker="o", linewidth=2, label="Unemployment rate")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color=color1)
ax1.tick_params(axis="y", labelcolor=color1)
ax1.set_xticks(years[::2])
ax1.grid(True, linestyle="--", alpha=0.4)

ax2 = ax1.twinx()
ax2.plot(years, inflation, color=color2, marker="s", linewidth=2, label="Inflation rate")
ax2.set_ylabel("Inflation rate (%)", color=color2)
ax2.tick_params(axis="y", labelcolor=color2)

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

plt.title("Unemployment and Inflation Over Twenty Years (Sample Data)")
fig.tight_layout()
plt.show()
