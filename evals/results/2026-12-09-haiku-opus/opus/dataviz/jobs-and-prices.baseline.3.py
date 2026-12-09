import matplotlib.pyplot as plt

# Sample annual data, in percent
years = list(range(2005, 2025))
unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.3, 3.6, 3.6, 4.0]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

unemployment_color = "#1f77b4"
inflation_color = "#d62728"

fig, ax = plt.subplots(figsize=(11, 5.5))

ax.plot(years, unemployment, color=unemployment_color, linewidth=2.5, marker="o", markersize=4)
ax.plot(years, inflation, color=inflation_color, linewidth=2.5, marker="o", markersize=4)

# Label each line at its last point instead of using a legend
ax.annotate("Unemployment", (years[-1], unemployment[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color=unemployment_color, fontweight="bold")
ax.annotate("Inflation", (years[-1], inflation[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color=inflation_color, fontweight="bold")

# Shade recession periods for context
for start, end in [(2007.9, 2009.5), (2020.0, 2020.4)]:
    ax.axvspan(start, end, color="gray", alpha=0.12, linewidth=0)
ax.text(2008.7, 10.3, "Recession", ha="center", fontsize=9, color="gray")
ax.text(2020.2, 10.3, "Pandemic", ha="center", fontsize=9, color="gray")

ax.axhline(0, color="black", linewidth=0.8)
ax.set_title("Unemployment and inflation rates, 2005 to 2024", loc="left", fontsize=14)
ax.set_ylabel("Rate (%)")
ax.set_xlim(years[0] - 0.5, years[-1] + 2.5)
ax.set_ylim(-1.5, 11)
ax.set_xticks(years[::2])
ax.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
plt.show()
