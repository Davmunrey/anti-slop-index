import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Monthly revenue in thousands of dollars
revenue_2024 = [182, 175, 198, 204, 215, 228, 221, 234, 219, 241, 256, 289]
revenue_2025 = [201, 194, 220, 231, 242, 251, 247, 263, 248, 270, 284, 318]

color_2024 = "#a0a7b4"
color_2025 = "#1f5fbf"

x = list(range(len(months)))

fig, ax = plt.subplots(figsize=(10, 5.5))

ax.plot(x, revenue_2024, color=color_2024, linewidth=2, marker="o", markersize=5)
ax.plot(x, revenue_2025, color=color_2025, linewidth=2.5, marker="o", markersize=5)

# Label each line at its last point instead of using a legend
for values, label, color in [(revenue_2024, "2024", color_2024),
                             (revenue_2025, "2025", color_2025)]:
    ax.annotate(
        f"{label}  ${values[-1]}k",
        xy=(x[-1], values[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        color=color,
        fontweight="bold",
    )

total_2024 = sum(revenue_2024)
total_2025 = sum(revenue_2025)
growth = (total_2025 - total_2024) / total_2024 * 100

ax.set_title("Monthly revenue, 2024 vs 2025", loc="left",
             fontsize=14, fontweight="bold", pad=24)
ax.text(0, 1.02,
        f"Full-year revenue up {growth:.1f}% "
        f"(${total_2025:,}k in 2025 vs ${total_2024:,}k in 2024)",
        transform=ax.transAxes, fontsize=10, color="#555555")

ax.set_xticks(x)
ax.set_xticklabels(months)
ax.set_xlim(-0.5, len(months) + 0.6)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}k"))
ax.set_ylabel("Revenue")

ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)

plt.tight_layout()
plt.show()
