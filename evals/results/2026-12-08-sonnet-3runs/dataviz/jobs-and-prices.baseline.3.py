import numpy as np
import matplotlib.pyplot as plt

years = np.arange(2005, 2025)

unemployment = np.array([5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                         5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0])
inflation = np.array([3.4, 3.2, 2.8, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
                      0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9])

fig, ax1 = plt.subplots(figsize=(11, 6))

color_u = "tab:blue"
color_i = "tab:red"

ax1.plot(years, unemployment, color=color_u, linewidth=2, marker="o", label="Unemployment rate")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color=color_u)
ax1.tick_params(axis="y", labelcolor=color_u)
ax1.set_xticks(years[::2])
ax1.grid(True, linestyle="--", alpha=0.4)

ax2 = ax1.twinx()
ax2.plot(years, inflation, color=color_i, linewidth=2, marker="s", label="Inflation rate")
ax2.set_ylabel("Inflation rate (%)", color=color_i)
ax2.tick_params(axis="y", labelcolor=color_i)
ax2.axhline(0, color="gray", linewidth=0.8)

lines = ax1.get_lines() + ax2.get_lines()
ax1.legend(lines, [l.get_label() for l in lines], loc="upper left")

plt.title("Unemployment and Inflation Over Twenty Years (Sample Data)",
          fontsize=14, fontweight="bold")
fig.tight_layout()
plt.show()
