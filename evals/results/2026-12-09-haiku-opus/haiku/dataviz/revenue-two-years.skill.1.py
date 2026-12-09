import matplotlib.pyplot as plt

# Sample data, not actual revenue. Units: USD thousands per month.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
revenue_2024 = [112, 118, 125, 121, 130, 128, 134, 131, 140, 146, 152, 161]
revenue_2025 = [135, 139, 146, 144, 151, 158, 163, 160, 170, 176, 183, 192]

GREY = "#9A9A9A"
ACCENT = "#1F6FB2"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.8,
})

fig, ax = plt.subplots(figsize=(9, 5))
x = list(range(len(months)))

ax.plot(x, revenue_2024, color=GREY, linewidth=2.2, marker="o", markersize=4)
ax.plot(x, revenue_2025, color=ACCENT, linewidth=2.6, marker="o", markersize=4)

# Two series: label the lines directly and leave out the legend.
ax.text(x[-1] + 0.3, revenue_2024[-1], "2024", color=GREY, va="center")
ax.text(x[-1] + 0.3, revenue_2025[-1], "2025", color=ACCENT, va="center", fontweight="bold")

ax.set_xticks(x)
ax.set_xticklabels(months)
ax.set_xlim(-0.4, len(months) + 0.3)
ax.set_ylim(100, 200)
ax.set_ylabel("Revenue (USD thousands)")
ax.set_title("Monthly revenue, January to December, 2024 and 2025 (sample data)", loc="left")
fig.text(0.01, 0.01, "Source: sample data defined in this script, not actual figures.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("revenue_two_years.png", dpi=150)
plt.show()
