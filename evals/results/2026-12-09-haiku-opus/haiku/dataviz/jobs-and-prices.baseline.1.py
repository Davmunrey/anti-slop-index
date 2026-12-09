import matplotlib.pyplot as plt

years = list(range(2005, 2025))

unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 3.9, 4.4, 4.0, 3.7, 8.1]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.1, 2.1, 1.5, 3.0,
             1.7, 1.5, 0.8, 0.7, 2.1, 2.1, 1.9, 2.4, 1.8, 4.1]

fig, ax1 = plt.subplots(figsize=(11, 6))

color_unemp = "#C44E52"
color_infl = "#4C72B0"

ax1.plot(years, unemployment, color=color_unemp, marker="o", label="Unemployment rate")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color=color_unemp)
ax1.tick_params(axis="y", labelcolor=color_unemp)

ax2 = ax1.twinx()
ax2.plot(years, inflation, color=color_infl, marker="s", linestyle="--", label="Inflation rate")
ax2.set_ylabel("Inflation rate (%)", color=color_infl)
ax2.tick_params(axis="y", labelcolor=color_infl)
ax2.axhline(0, color="grey", linewidth=0.8)

lines = ax1.get_lines() + ax2.get_lines()
ax1.legend(lines, [line.get_label() for line in lines], loc="upper left")

ax1.set_title("Unemployment and inflation, 2005 to 2024 (sample data)")
ax1.grid(alpha=0.3)

plt.tight_layout()
plt.show()
