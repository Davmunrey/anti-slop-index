import matplotlib.pyplot as plt

years = list(range(2005, 2025))

unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0]

inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

fig, ax1 = plt.subplots(figsize=(11, 6))

color_u = "#1f77b4"
color_i = "#d62728"

ax1.plot(years, unemployment, color=color_u, marker="o", linewidth=2, label="Unemployment rate")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color=color_u)
ax1.tick_params(axis="y", labelcolor=color_u)
ax1.set_xticks(years[::2])
ax1.grid(True, linestyle="--", alpha=0.4)

ax2 = ax1.twinx()
ax2.plot(years, inflation, color=color_i, marker="s", linewidth=2, label="Inflation rate")
ax2.set_ylabel("Inflation rate (%)", color=color_i)
ax2.tick_params(axis="y", labelcolor=color_i)

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

plt.title("Unemployment and Inflation Over Twenty Years (Sample Data)", fontsize=14, fontweight="bold")
fig.tight_layout()
plt.show()
