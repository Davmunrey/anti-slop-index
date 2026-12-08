import matplotlib.pyplot as plt

# Sample figures: share of page views, all devices, in percent.
# They are placeholders defined here, not a measurement. Replace with real data.
SHARE = {
    "Chrome": 64.8,
    "Safari": 18.6,
    "Edge": 5.3,
    "Firefox": 2.7,
    "Opera": 2.1,
}

ACCENT = "#1f5f99"
GREY = "#a9b0b8"
INK = "#2b2f33"


def apply_theme():
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.bottom": False,
        "axes.edgecolor": "#b9bec4",
        "xtick.bottom": False,
        "ytick.left": False,
        "font.family": "sans-serif",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
    })


def main():
    apply_theme()

    # Sorted by value, largest at the top.
    items = sorted(SHARE.items(), key=lambda kv: kv[1], reverse=True)
    names = [k for k, _ in items]
    values = [v for _, v in items]
    colors = [ACCENT] + [GREY] * (len(items) - 1)

    leader_share = values[0]
    rest = sum(values[1:])

    fig, ax = plt.subplots(figsize=(8.5, 4.4), dpi=150)
    bars = ax.barh(names, values, color=colors, height=0.62)
    ax.invert_yaxis()

    # Each value is written once, at the bar end. The value axis is hidden
    # so the number is not encoded twice. Bars start at zero.
    for bar, v in zip(bars, values):
        ax.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%",
                va="center", ha="left")

    ax.set_xlim(0, max(values) * 1.12)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, labelsize=11.5)

    fig.suptitle(
        f"{names[0]} carries {leader_share:.0f}% of page views, "
        f"more than the other four combined ({rest:.0f}%)",
        x=0.03, y=0.97, ha="left", fontsize=13.5, fontweight="bold",
    )
    ax.set_title("Share of web page views by browser, percent, all devices",
                 loc="left", fontsize=10.5, color="#555b62", pad=10)
    fig.text(0.03, 0.02,
             "Source: sample figures defined in this script, not measured data. "
             "Shares of other browsers are not shown.",
             fontsize=8.5, color="#6b7280")

    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    fig.savefig("browser_share.png")
    plt.show()


if __name__ == "__main__":
    main()
