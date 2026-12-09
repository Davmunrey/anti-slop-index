import matplotlib.pyplot as plt

# Sample values for illustration. Replace them with real monthly revenue.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
revenue_2024 = [412, 398, 455, 470, 491, 503, 488, 510, 532, 548, 571, 602]
revenue_2025 = [438, 441, 472, 512, 530, 556, 541, 575, 590, 611, 640, 668]

GREY = "#9a9a9a"
ACCENT = "#1f5fa8"
x = list(range(len(months)))

fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(x, revenue_2024, color=GREY, linewidth=2.2)
ax.plot(x, revenue_2025, color=ACCENT, linewidth=2.6)

# Direct labels at the line ends. No legend.
ax.annotate("2024", (x[-1], revenue_2024[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color=GREY)
ax.annotate("2025", (x[-1], revenue_2025[-1]), xytext=(8, 0),
            textcoords="offset points", va="center", color=ACCENT)

# One annotation that says why a point matters.
ax.annotate("Summer dip in both years", (x[6], revenue_2025[6]),
            xytext=(0, -38), textcoords="offset points", ha="center",
            color="#444444", arrowprops=dict(arrowstyle="-", color="#888888"))

ax.set_xticks(x)
ax.set_xticklabels(months)
ax.set_ylim(0, 700)
ax.set_ylabel("Revenue (sample units)")
ax.set_title("Monthly revenue, 2024 and 2025 (sample data)", loc="left",
             fontweight="bold")

ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color("#444444")
ax.spines["bottom"].set_color("#444444")
ax.tick_params(colors="#333333")

fig.text(0.01, 0.01, "Source: sample values defined in this script.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
plt.show()
