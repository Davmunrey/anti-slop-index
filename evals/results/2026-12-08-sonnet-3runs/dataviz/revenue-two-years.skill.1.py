import matplotlib.pyplot as plt

# Sample data: monthly revenue in $ thousands. Replace with real figures.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
rev_2024 = [112, 108, 121, 125, 130, 128, 134, 131, 140, 146, 158, 171]
rev_2025 = [124, 119, 133, 141, 149, 152, 155, 150, 163, 171, 186, 204]

GREY = "#8a8f98"
ACCENT = "#1f5fbf"
TEXT = "#2b2f36"

# One theme for every chart.
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8bcc4",
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#e6e8ec",
    "grid.linewidth": 0.8,
})

growth = (sum(rev_2025) / sum(rev_2024) - 1) * 100

fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
ax.grid(axis="x", visible=False)

x = range(12)
ax.plot(x, rev_2024, color=GREY, linewidth=2)
ax.plot(x, rev_2025, color=ACCENT, linewidth=2.6)

# Direct labels instead of a legend.
ax.text(11.15, rev_2024[-1], "2024", color=GREY, va="center", fontweight="bold")
ax.text(11.15, rev_2025[-1], "2025", color=ACCENT, va="center", fontweight="bold")

# Annotations that say why a point matters.
ax.annotate("Both years peak in December",
            xy=(11, rev_2025[-1]), xytext=(6.6, 196),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa", linewidth=0.8),
            color=TEXT, fontsize=10)
ax.annotate("Only dip of 2025 in August",
            xy=(7, rev_2025[7]), xytext=(2.2, 168),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa", linewidth=0.8),
            color=TEXT, fontsize=10)

ax.set_xticks(list(x))
ax.set_xticklabels(months)
ax.set_xlim(-0.3, 12.2)
ax.set_ylim(80, 215)
ax.set_ylabel("Revenue, $ thousands")

fig.suptitle(f"Revenue ran {growth:.0f}% higher in 2025 than in 2024",
             x=0.125, ha="left", fontsize=15, fontweight="bold", y=0.98)
ax.set_title("Monthly revenue, January to December", loc="left",
             fontsize=11, color="#5b616b", pad=10)
fig.text(0.125, 0.01, "Source: sample data defined in this script, not real results.",
         fontsize=9, color="#5b616b")

fig.tight_layout(rect=(0, 0.03, 0.98, 0.95))
fig.savefig("revenue_2024_vs_2025.png")
plt.show()
