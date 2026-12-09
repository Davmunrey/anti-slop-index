import matplotlib.pyplot as plt

# Sample shares, percent of page views. Replace with measured data before use.
shares = {"Chrome": 62.0, "Safari": 19.0, "Edge": 6.0, "Firefox": 4.0, "Opera": 3.0}

ACCENT = "#1F6FB4"
GREY = "#B0B6BD"
INK = "#1A1A1A"

# Sort so the largest share sits at the top.
items = sorted(shares.items(), key=lambda kv: kv[1])
names = [name for name, _ in items]
values = [value for _, value in items]
colors = [ACCENT if name == "Chrome" else GREY for name in names]

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(names, values, color=colors, height=0.6)
ax.set_xlim(0, 75)
for bar, value in zip(bars, values):
    ax.text(value + 1, bar.get_y() + bar.get_height() / 2, f"{value:.0f}%",
            va="center", color=INK)

ax.set_xticks([])
for side in ("top", "right", "bottom"):
    ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.set_title("Browser market share, sample figures, % of page views, five browsers",
             loc="left", color=INK)

fig.text(0.01, 0.01,
         "Source: sample figures written for this script. Other browsers are not shown.",
         fontsize=8, color="#5F6368")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("browser_share.png", dpi=200)
plt.show()
