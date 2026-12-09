import matplotlib.pyplot as plt

browsers = ["Chrome", "Safari", "Edge", "Firefox", "Other"]
share = [65.2, 18.4, 5.1, 3.2, 8.1]  # percent of global page views

fig, ax = plt.subplots(figsize=(8, 6))
bars = ax.bar(browsers, share, color="#4C72B0")

for bar, value in zip(bars, share):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8,
            f"{value:.1f}%", ha="center", va="bottom")

ax.set_title("Web browser market share")
ax.set_ylabel("Market share (%)")
ax.set_ylim(0, max(share) + 10)
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)

plt.tight_layout()
plt.show()
