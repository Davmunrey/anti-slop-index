import matplotlib.pyplot as plt

# Sample figures: share of page views, percent. Illustrative, not measured.
share = {
    "Chrome": 65.0,
    "Safari": 18.5,
    "Edge": 5.2,
    "Firefox": 2.7,
    "Samsung Internet": 2.4,
}

GREY = "#aeb3bb"
ACCENT = "#1f5fbf"
TEXT = "#2b2f36"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.bottom": False,
    "axes.edgecolor": "#b8bcc4",
})

# Sort by value, largest at the top.
items = sorted(share.items(), key=lambda kv: kv[1])
names = [k for k, _ in items]
values = [v for _, v in items]
colors = [ACCENT if n == "Chrome" else GREY for n in names]

fig, ax = plt.subplots(figsize=(8.5, 4.4), dpi=150)
bars = ax.barh(names, values, color=colors, height=0.62)

# Values are printed on the bars, so the x axis is not needed.
for bar, v in zip(bars, values):
    ax.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.0f}%" if v >= 10 else f"{v:.1f}%",
            va="center", fontsize=11, color=TEXT)

ax.set_xlim(0, 75)  # bars start at zero
ax.set_xticks([])
ax.tick_params(axis="y", length=0)

top, top_share = items[-1][0], items[-1][1]
fig.suptitle(f"{top} alone carries about {top_share / 100:.0%} of browser use",
             x=0.02, ha="left", fontsize=15, fontweight="bold", y=0.97)
ax.set_title("Share of page views by browser, percent (five browsers shown; others omitted)",
             loc="left", fontsize=10.5, color="#5b616b", pad=12, x=-0.28)
fig.text(0.02, 0.02, "Source: illustrative sample numbers defined in this script, not a real survey.",
         fontsize=9, color="#5b616b")

fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig("browser_share.png")
plt.show()
