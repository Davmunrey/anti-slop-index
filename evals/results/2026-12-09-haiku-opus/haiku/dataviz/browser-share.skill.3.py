import matplotlib.pyplot as plt

# Sample values, not current market data. Replace them with your figures.
shares = {
    "Chrome": 46.0,
    "Safari": 22.5,
    "Edge": 11.8,
    "Firefox": 6.4,
    "Samsung Internet": 4.1,
}

GREY = "#b5b5b5"
ACCENT = "#1f5fa8"

# Sort so the largest bar is at the top.
items = sorted(shares.items(), key=lambda kv: kv[1])
names = [name for name, _ in items]
values = [value for _, value in items]
top = max(values)
colors = [ACCENT if v == top else GREY for v in values]

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(names, values, color=colors, height=0.6)
ax.set_xlim(0, 55)

for bar, value in zip(bars, values):
    ax.text(value + 0.8, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%",
            va="center", color="#333333")

for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_color("#444444")
ax.set_xticks([])
ax.tick_params(axis="y", length=0, colors="#333333")

ax.set_title("Browser market share, five browsers (sample values)", loc="left",
             fontweight="bold")
fig.text(0.01, 0.01,
         "Unit: share of total browser use, %. Source: sample values defined in this script.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
plt.show()
