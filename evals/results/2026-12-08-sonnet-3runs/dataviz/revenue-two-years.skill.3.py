import matplotlib.pyplot as plt

# Sample data (not real results): monthly revenue in thousands of USD.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
rev_2024 = [410, 395, 430, 452, 470, 488, 475, 462, 501, 523, 560, 640]
rev_2025 = [448, 430, 471, 499, 524, 548, 531, 520, 566, 598, 641, 735]

GREY = "#8a8f98"
ACCENT = "#c2410c"
INK = "#1f2933"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8bcc2",
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": "#e6e8eb",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
})

fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
x = range(12)

ax.plot(x, rev_2024, color=GREY, linewidth=2)
ax.plot(x, rev_2025, color=ACCENT, linewidth=2.5)

# Direct labels replace the legend.
ax.text(11.15, rev_2024[-1], "2024", color=GREY, va="center", fontsize=11)
ax.text(11.15, rev_2025[-1], "2025", color=ACCENT, va="center",
        fontsize=11, fontweight="bold")

# Annotation: the December peak and the year-on-year gap.
gap = (sum(rev_2025) / sum(rev_2024) - 1) * 100
ax.annotate(f"December peak: ${rev_2025[-1]}k",
            xy=(11, rev_2025[-1]), xytext=(7.4, 700),
            color=INK, fontsize=10,
            arrowprops=dict(arrowstyle="-", color="#b8bcc2"))
ax.annotate(f"Full year up {gap:.0f}% on 2024 (sample data)",
            xy=(1, rev_2025[1]), xytext=(0.2, 600),
            color=INK, fontsize=10,
            arrowprops=dict(arrowstyle="-", color="#b8bcc2"))

ax.set_xticks(list(x))
ax.set_xticklabels(months)
ax.set_xlim(-0.3, 11.9)
ax.set_ylim(300, 780)
ax.set_ylabel("Revenue, $ thousands")

fig.suptitle("Monthly revenue ran about 9% above 2024 in every month of 2025",
             x=0.07, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.text(0.07, 0.01, "Source: sample figures defined in this script, Jan-Dec 2024 and 2025.",
         fontsize=8.5, color=GREY)

fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig("revenue_2024_vs_2025.png")
plt.show()
