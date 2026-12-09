import matplotlib.pyplot as plt

# Sample figures in USD thousands. Replace with actual monthly revenue before use.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
revenue_2024 = [120, 124, 131, 128, 137, 142, 139, 145, 151, 149, 158, 166]
revenue_2025 = [131, 129, 140, 146, 150, 155, 153, 162, 168, 171, 179, 188]

GREY = "#8C939B"
ACCENT = "#1F6FB4"
INK = "#1A1A1A"
x = list(range(len(months)))

fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(x, revenue_2024, color=GREY, linewidth=2)
ax.plot(x, revenue_2025, color=ACCENT, linewidth=2.5)

ax.set_xticks(x)
ax.set_xticklabels(months)
ax.set_xlim(-0.4, 12.6)
ax.set_ylim(100, 200)
ax.set_ylabel("Revenue, USD thousands")
ax.set_title("Monthly revenue, January to December, 2024 and 2025 (sample figures)",
             loc="left", color=INK)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
ax.set_axisbelow(True)

ax.text(11.2, revenue_2025[-1], "2025: 188", color=ACCENT, va="center", fontweight="bold")
ax.text(11.2, revenue_2024[-1], "2024: 166", color="#5F6368", va="center")
ax.annotate("December is the peak month in both years",
            xy=(11, revenue_2025[-1]), xytext=(6.5, 187),
            fontsize=9, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK, linewidth=0.8))

fig.text(0.01, 0.01, "Source: sample figures written for this script, not company accounts.",
         fontsize=8, color="#5F6368")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("revenue_two_years.png", dpi=200)
plt.show()
