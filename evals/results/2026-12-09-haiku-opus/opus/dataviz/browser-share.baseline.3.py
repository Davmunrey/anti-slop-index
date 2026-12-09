import matplotlib.pyplot as plt

# Sample market share figures, in percent
browsers = ["Chrome", "Safari", "Edge", "Firefox", "Opera"]
share = [65.4, 18.6, 5.3, 2.7, 2.2]

# Sort ascending so the largest bar ends up at the top
pairs = sorted(zip(share, browsers))
share = [s for s, _ in pairs]
browsers = [b for _, b in pairs]

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(browsers, share, color="#4c78a8", height=0.6)

for bar, value in zip(bars, share):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}%", va="center", fontsize=10)

ax.set_title("Browser market share, top five browsers", loc="left", fontsize=14)
ax.set_xlabel("Share of users (%)")
ax.set_xlim(0, max(share) * 1.15)
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)
ax.spines[["top", "right"]].set_visible(False)

other = 100 - sum(share)
fig.text(0.01, 0.01, f"Other browsers account for the remaining {other:.1f}%.",
         fontsize=9, color="gray")

plt.tight_layout(rect=(0, 0.04, 1, 1))
plt.show()
