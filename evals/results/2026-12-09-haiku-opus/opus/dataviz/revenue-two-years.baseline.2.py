import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Monthly revenue in US dollars
revenue_2024 = [182000, 175000, 198000, 205000, 214000, 221000,
                209000, 216000, 228000, 240000, 262000, 295000]
revenue_2025 = [196000, 191000, 215000, 224000, 231000, 247000,
                238000, 244000, 252000, 268000, 289000, 321000]

fig, ax = plt.subplots(figsize=(10, 5.5))

ax.plot(months, revenue_2024, marker="o", linewidth=2, color="#9aa5b1", label="2024")
ax.plot(months, revenue_2025, marker="o", linewidth=2.5, color="#1f6feb", label="2025")

ax.set_title("Monthly revenue, 2024 vs 2025", fontsize=14, loc="left", pad=12)
ax.set_ylabel("Revenue")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1000:,.0f}k"))
ax.set_ylim(0, max(revenue_2024 + revenue_2025) * 1.1)

ax.grid(axis="y", alpha=0.3)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Label the last point of each line directly
ax.annotate("2024", (months[-1], revenue_2024[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color="#9aa5b1", fontweight="bold")
ax.annotate("2025", (months[-1], revenue_2025[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color="#1f6feb", fontweight="bold")

total_2024 = sum(revenue_2024)
total_2025 = sum(revenue_2025)
change = (total_2025 - total_2024) / total_2024 * 100
ax.text(0.0, -0.14,
        f"Full-year total: 2024 ${total_2024:,.0f}, 2025 ${total_2025:,.0f} ({change:+.1f}%)",
        transform=ax.transAxes, fontsize=9, color="#555555")

plt.tight_layout()
plt.show()
