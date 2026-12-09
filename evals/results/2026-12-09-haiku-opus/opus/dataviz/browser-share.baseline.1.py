import matplotlib.pyplot as plt

# Browser market share in percent (sample figures)
browsers = ["Chrome", "Safari", "Edge", "Firefox", "Samsung Internet"]
share = [65.3, 18.7, 5.2, 2.6, 2.3]

# Sort ascending so the largest bar ends up at the top of a horizontal chart
pairs = sorted(zip(browsers, share), key=lambda p: p[1])
labels = [p[0] for p in pairs]
values = [p[1] for p in pairs]

fig, ax = plt.subplots(figsize=(9, 4.5))

bars = ax.barh(labels, values, color="#3b6fb6", height=0.6)

# Value labels at the end of each bar
for bar, value in zip(bars, values):
    ax.text(
        bar.get_width() + 0.8,
        bar.get_y() + bar.get_height() / 2,
        f"{value:.1f}%",
        va="center",
        fontsize=10,
        color="#333333",
    )

other = 100 - sum(share)

ax.set_title("Browser market share", loc="left",
             fontsize=14, fontweight="bold", pad=24)
ax.text(0, 1.02,
        f"Share of page views, %. The remaining {other:.1f}% is other browsers.",
        transform=ax.transAxes, fontsize=10, color="#555555")

ax.set_xlim(0, max(values) * 1.12)
ax.xaxis.set_visible(False)
ax.tick_params(axis="y", length=0, labelsize=11)
for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)

plt.tight_layout()
plt.show()
