import matplotlib.pyplot as plt

# Illustrative figures (percent of page views), not a measurement.
# Replace with real data and name the source and period below.
share = {
    "Chrome": 65.0,
    "Safari": 18.5,
    "Edge": 5.2,
    "Firefox": 2.7,
    "Samsung Internet": 2.4,
}

GREY = "#9aa0a8"
ACCENT = "#1d4e89"
INK = "#1f2933"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.bottom": False,
    "axes.edgecolor": "#b8bcc2",
})

# Sort by value, largest at the top.
items = sorted(share.items(), key=lambda kv: kv[1])
names = [k for k, _ in items]
values = [v for _, v in items]
colors = [ACCENT if n == "Chrome" else GREY for n in names]

fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
bars = ax.barh(names, values, color=colors, height=0.62)

# Each value is encoded once, as a label at the bar end; the x axis is hidden.
for bar, v in zip(bars, values):
    ax.text(v + 1, bar.get_y() + bar.get_height() / 2, f"{v:.0f}%" if v >= 10 else f"{v:.1f}%",
            va="center", fontsize=11, color=INK)

ax.set_xlim(0, 75)
ax.set_xticks([])
ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)

ax.annotate("Chrome alone is more than the other four combined",
            xy=(65, 4), xytext=(30, 2.2), fontsize=10, color=INK,
            arrowprops=dict(arrowstyle="-", color="#b8bcc2"))

fig.suptitle("Share of web page views by browser, illustrative figures",
             x=0.02, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.text(0.02, 0.01, "Unit: % of page views. Source: sample numbers defined in this script; period not applicable.",
         fontsize=8.5, color=GREY)

fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig("browser_share.png")
plt.show()
