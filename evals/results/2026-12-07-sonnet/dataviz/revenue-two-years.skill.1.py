import matplotlib.pyplot as plt

# Sample figures (USD thousands) - replace with real revenue data.
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
REV_2024 = [412, 398, 445, 463, 480, 471, 455, 462, 498, 521, 560, 640]
REV_2025 = [455, 441, 492, 518, 541, 539, 520, 531, 574, 603, 655, 748]

GREY = "#8a8f98"      # context series (prior year)
ACCENT = "#1f5fbf"    # focal series (current year)
INK = "#222222"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.edgecolor": "#b8bcc2",
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#e6e8eb",
    "grid.linewidth": 0.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

fig, ax = plt.subplots(figsize=(9, 5))
x = range(len(MONTHS))

ax.plot(x, REV_2024, color=GREY, linewidth=2)
ax.plot(x, REV_2025, color=ACCENT, linewidth=2.6)

# Direct labels instead of a legend
ax.text(11.15, REV_2024[-1], "2024", color=GREY, va="center", fontsize=11)
ax.text(11.15, REV_2025[-1], "2025", color=ACCENT, va="center",
        fontsize=11, fontweight="bold")

# Annotations that explain why points matter
ax.annotate("Q4 peak: December\n+17% vs 2024",
            xy=(11, REV_2025[-1]), xytext=(7.6, 700),
            color=INK, fontsize=10, ha="left",
            arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))
gap = [b - a for a, b in zip(REV_2024, REV_2025)]
low = min(range(12), key=lambda i: gap[i] / REV_2024[i])
ax.annotate(f"Smallest gain: {MONTHS[low]} "
            f"(+{gap[low] / REV_2024[low]:.0%})",
            xy=(low, REV_2025[low]), xytext=(low - 0.3, REV_2025[low] - 85),
            color=INK, fontsize=10,
            arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))

ax.set_xticks(list(x))
ax.set_xticklabels(MONTHS)
ax.set_ylim(300, 800)
ax.set_ylabel("Revenue (USD thousands)")
ax.set_xlim(-0.3, 12)

fig.suptitle("Monthly revenue, 2025 vs 2024 (USD thousands)",
             x=0.075, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.text(0.075, 0.015,
         "Source: sample data defined in this script, not real results.",
         fontsize=8.5, color="#6b7078")

fig.tight_layout(rect=(0, 0.04, 1, 0.96))
fig.savefig("revenue_2024_vs_2025.png", dpi=200)
plt.show()
