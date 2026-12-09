import matplotlib.pyplot as plt

years = list(range(2005, 2025))

unemployment = [5.1, 4.7, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 3.9, 4.0, 4.7, 8.1, 5.4]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.1, 2.1, 1.5, 3.0,
             1.7, 1.5, 0.1, 0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7]

fig, ax1 = plt.subplots(figsize=(11, 6))

color_unemp = "tab:red"
ax1.plot(years, unemployment, color=color_unemp, marker="o", linewidth=2,
         label="Unemployment rate")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color=color_unemp)
ax1.tick_params(axis="y", labelcolor=color_unemp)

ax2 = ax1.twinx()
color_infl = "tab:blue"
ax2.plot(years, inflation, color=color_infl, marker="s", linewidth=2,
         linestyle="--", label="Inflation rate")
ax2.set_ylabel("Inflation rate (%)", color=color_infl)
ax2.tick_params(axis="y", labelcolor=color_infl)
ax2.axhline(0, color="gray", linewidth=0.8)

lines = ax1.get_lines() + ax2.get_lines()
ax1.legend(lines, [l.get_label() for l in lines], loc="upper right")

ax1.set_title("Unemployment and inflation, 2005 to 2024 (sample data)")
ax1.grid(axis="x", linestyle=":", alpha=0.4)

plt.tight_layout()
plt.show()
