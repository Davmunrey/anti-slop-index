import matplotlib.pyplot as plt

# Sample data, not measured market share. Percent of browser use; the values sum to 100.
browsers = {
    "Chrome": 62,
    "Safari": 19,
    "Edge": 8,
    "Firefox": 6,
    "Opera": 5,
}

ACCENT = "#1F6FB2"
GREY = "#B5B5B5"

# Sort by value, largest first.
ranked = sorted(browsers.items(), key=lambda item: item[1], reverse=True)
names = [name for name, _ in ranked]
shares = [share for _, share in ranked]
colours = [ACCENT if name == "Chrome" else GREY for name in names]

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
})

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(names, shares, color=colours, height=0.6)
ax.invert_yaxis()

# Bars start at zero.
ax.set_xlim(0, 75)
ax.set_xlabel("Share of browser use (%)")
ax.grid(axis="x", color="#E6E6E6", linewidth=0.8)
ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)

for bar, share in zip(bars, shares):
    ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
            f"{share}%", va="center", color="#222222")

ax.set_title("Browser market share, sample data (percent, five browsers)", loc="left")
fig.text(0.01, 0.01, "Source: sample data for illustration, not measured figures.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig("browser_share.png", dpi=150)
plt.show()
