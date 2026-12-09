import matplotlib.pyplot as plt

# Sample annual data, in percent
years = list(range(2005, 2025))
unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

fig, ax = plt.subplots(figsize=(11, 5.5))

ax.plot(years, unemployment, color="#1f6feb", linewidth=2.5, marker="o",
        markersize=4, label="Unemployment rate")
ax.plot(years, inflation, color="#d1495b", linewidth=2.5, marker="o",
        markersize=4, label="Inflation rate (CPI)")

ax.axhline(0, color="#888888", linewidth=0.8)

# Shade recession periods for context
for start, end in [(2007.9, 2009.5), (2020.0, 2020.4)]:
    ax.axvspan(start, end, color="#999999", alpha=0.15, linewidth=0)
ax.text(2008.7, 10.2, "Recession", ha="center", fontsize=9, color="#666666")
ax.text(2020.2, 10.2, "Recession", ha="center", fontsize=9, color="#666666")

# Label lines at their right end
ax.annotate("Unemployment", (years[-1], unemployment[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color="#1f6feb", fontweight="bold")
ax.annotate("Inflation", (years[-1], inflation[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color="#d1495b", fontweight="bold")

ax.set_title("Unemployment and inflation, 2005–2024", fontsize=14, loc="left", pad=12)
ax.set_ylabel("Percent")
ax.set_xticks(years[::2])
ax.set_xlim(years[0] - 0.5, years[-1] + 2)
ax.set_ylim(-1.5, 11)

ax.grid(axis="y", alpha=0.3)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax.text(0.0, -0.13, "Sample data. Annual averages.", transform=ax.transAxes,
        fontsize=9, color="#555555")

plt.tight_layout()
plt.show()
