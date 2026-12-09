import matplotlib.pyplot as plt

# Sample figures, percent per year. Not official statistics. Replace before use.
years = list(range(2005, 2025))
unemployment = [5.1, 4.6, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4,
                6.2, 5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.9, 3.6]
inflation = [3.4, 2.8, 3.8, 3.9, 0.1, 1.6, 3.1, 2.1, 1.5, 3.0,
             1.7, 1.5, 0.1, 1.3, 2.1, 1.9, 1.2, 4.7, 8.0, 3.0]

GREY = "#8C939B"
ACCENT = "#1F6FB4"
INK = "#1A1A1A"

fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(years, unemployment, color=ACCENT, linewidth=2.5)
ax.plot(years, inflation, color=GREY, linewidth=2)

# Direct labels at the end of each line. No legend.
ax.text(years[-1] + 0.4, unemployment[-1], f"Unemployment {unemployment[-1]:.1f}%",
        color=ACCENT, va="center", fontweight="bold")
ax.text(years[-1] + 0.4, inflation[-1], f"Inflation {inflation[-1]:.1f}%",
        color="#5F6368", va="center")

# Two annotations that say why a point matters.
peak_u = max(range(len(unemployment)), key=lambda i: unemployment[i])
peak_i = max(range(len(inflation)), key=lambda i: inflation[i])
ax.annotate(f"Unemployment peak {unemployment[peak_u]:.1f}% ({years[peak_u]})",
            xy=(years[peak_u], unemployment[peak_u]),
            xytext=(years[peak_u] + 1.5, unemployment[peak_u] + 0.8),
            fontsize=9, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK, linewidth=0.8))
ax.annotate(f"Inflation peak {inflation[peak_i]:.1f}% ({years[peak_i]})",
            xy=(years[peak_i], inflation[peak_i]),
            xytext=(years[peak_i] - 5, inflation[peak_i] + 0.8),
            fontsize=9, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK, linewidth=0.8))

ax.set_xlim(2004, 2030)
ax.set_ylim(0, 11)
ax.set_xticks(range(2005, 2025, 5))
ax.set_ylabel("Percent per year")
ax.set_title("Unemployment and inflation, 2005 to 2024, sample figures (% per year)",
             loc="left", color=INK)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
ax.set_axisbelow(True)

fig.text(0.01, 0.01, "Source: sample figures written for this script, not official statistics.",
         fontsize=8, color="#5F6368")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("jobs_and_prices.png", dpi=200)
plt.show()
