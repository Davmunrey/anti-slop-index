import matplotlib.pyplot as plt

# Sample desktop browser market share, in percent
browsers = ["Chrome", "Safari", "Edge", "Firefox", "Opera"]
share = [65.4, 18.6, 5.3, 2.7, 2.3]

# Sort so the largest share is at the top
pairs = sorted(zip(browsers, share), key=lambda p: p[1])
labels = [p[0] for p in pairs]
values = [p[1] for p in pairs]

fig, ax = plt.subplots(figsize=(8, 4.5))

colors = ["#c3cad3"] * (len(values) - 1) + ["#1f6feb"]
bars = ax.barh(labels, values, color=colors, height=0.6)

for bar, value in zip(bars, values):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}%", va="center", fontsize=10)

ax.set_title("Browser market share", fontsize=14, loc="left", pad=12)
ax.set_xlabel("Share of users (%)")
ax.set_xlim(0, max(values) * 1.15)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)

other = 100 - sum(share)
ax.text(0.0, -0.2, f"Other browsers account for the remaining {other:.1f}%. Sample data.",
        transform=ax.transAxes, fontsize=9, color="#555555")

plt.tight_layout()
plt.show()
