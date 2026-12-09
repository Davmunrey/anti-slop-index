import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Monthly revenue in thousands of dollars
revenue_2024 = [120, 115, 130, 142, 150, 158, 165, 160, 172, 180, 195, 210]
revenue_2025 = [135, 128, 145, 155, 168, 175, 182, 178, 190, 205, 218, 236]

fig, ax = plt.subplots(figsize=(10, 5.5))

ax.plot(months, revenue_2024, marker="o", linewidth=2, color="#9aa5b1", label="2024")
ax.plot(months, revenue_2025, marker="o", linewidth=2.5, color="#1f77b4", label="2025")

# Label the last point of each line directly
ax.annotate("2024", (11, revenue_2024[-1]), xytext=(8, 0), textcoords="offset points",
            va="center", color="#9aa5b1", fontweight="bold")
ax.annotate("2025", (11, revenue_2025[-1]), xytext=(8, 0), textcoords="offset points",
            va="center", color="#1f77b4", fontweight="bold")

total_2024 = sum(revenue_2024)
total_2025 = sum(revenue_2025)
growth = (total_2025 - total_2024) / total_2024 * 100

ax.set_title(f"Monthly revenue, 2024 vs 2025 (full year {growth:+.1f}%)", loc="left", fontsize=14)
ax.set_ylabel("Revenue")
ax.set_ylim(0, max(revenue_2024 + revenue_2025) * 1.1)
ax.set_xlim(-0.5, 11.8)
ax.yaxis.set_major_formatter(lambda value, _: f"${value:,.0f}k")
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
plt.show()
