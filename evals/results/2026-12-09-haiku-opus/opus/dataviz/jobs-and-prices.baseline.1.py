import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

years = list(range(2005, 2025))

# Sample annual averages, in percent
unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

color_unemp = "#1f5fbf"
color_infl = "#d1495b"

fig, ax = plt.subplots(figsize=(11, 5.5))

# Shade downturn periods
for start, end, label in [(2007.5, 2009.5, "Financial crisis"),
                          (2019.5, 2020.5, "Pandemic")]:
    ax.axvspan(start, end, color="#eeeeee", zorder=0)
    ax.text((start + end) / 2, 10.6, label, ha="center", va="bottom",
            fontsize=9, color="#777777")

ax.axhline(0, color="#999999", linewidth=0.8)

ax.plot(years, unemployment, color=color_unemp, linewidth=2.5, marker="o", markersize=4)
ax.plot(years, inflation, color=color_infl, linewidth=2.5, marker="o", markersize=4)

# Direct labels at the end of each line
ax.text(years[-1] + 0.4, unemployment[-1], "Unemployment", color=color_unemp,
        va="center", fontsize=11, fontweight="bold")
ax.text(years[-1] + 0.4, inflation[-1], "Inflation", color=color_infl,
        va="center", fontsize=11, fontweight="bold")

# Call out the peaks
peak_u = unemployment.index(max(unemployment))
peak_i = inflation.index(max(inflation))
ax.annotate(f"{unemployment[peak_u]:.1f}%", xy=(years[peak_u], unemployment[peak_u]),
            xytext=(0, 8), textcoords="offset points", ha="center",
            fontsize=9, color=color_unemp)
ax.annotate(f"{inflation[peak_i]:.1f}%", xy=(years[peak_i], inflation[peak_i]),
            xytext=(0, 8), textcoords="offset points", ha="center",
            fontsize=9, color=color_infl)

ax.set_title("Unemployment and inflation, 2005–2024", loc="left",
             fontsize=14, fontweight="bold", pad=24)
ax.text(0, 1.02, "Annual averages, percent. Sample data.",
        transform=ax.transAxes, fontsize=10, color="#555555")

ax.set_xlim(years[0] - 0.5, years[-1] + 3)
ax.set_ylim(-1.5, 11.5)
ax.set_xticks(range(years[0], years[-1] + 1, 2))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))

ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)

plt.tight_layout()
plt.show()
