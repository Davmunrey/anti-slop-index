import matplotlib.pyplot as plt

# Illustrative sample shares (% of page views) - replace with your own source.
SHARES = {
    "Chrome": 65.0,
    "Safari": 18.5,
    "Edge": 5.2,
    "Firefox": 2.8,
    "Samsung Internet": 2.4,
}

# Sort by value; barh draws the first item at the bottom, so reverse.
items = sorted(SHARES.items(), key=lambda kv: kv[1])
names = [k for k, _ in items]
values = [v for _, v in items]

GREY = "#b4b9c0"
ACCENT = "#1f5fbf"
INK = "#222222"
colors = [ACCENT if n == "Chrome" else GREY for n in names]

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.bottom": False,
    "axes.edgecolor": "#b8bcc2",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

fig, ax = plt.subplots(figsize=(8, 4.2))
bars = ax.barh(names, values, color=colors, height=0.62)

# Values are labelled on the bars, so the x axis is dropped (one encoding).
for bar, v in zip(bars, values):
    ax.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.0f}%" if v >= 10 else f"{v:.1f}%",
            va="center", ha="left", fontsize=11, color=INK)

ax.set_xlim(0, 75)            # bars start at zero
ax.set_xticks([])
ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)

ax.annotate("Chrome alone holds almost two-thirds\nof page views",
            xy=(65, 4), xytext=(30, 3.3), fontsize=10, color=INK, va="center",
            arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))

fig.suptitle("Chrome holds about two-thirds of browser share across the top five browsers",
             x=0.02, ha="left", fontsize=13, fontweight="bold", color=INK)
fig.text(0.02, 0.02,
         "Share of page views, %. Sample figures defined in this script; not measured data.",
         fontsize=8.5, color="#6b7078")

fig.tight_layout(rect=(0, 0.05, 1, 0.94))
fig.savefig("browser_share.png", dpi=200)
plt.show()
