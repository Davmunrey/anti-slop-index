import matplotlib.pyplot as plt

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Sample data, in thousands of US dollars. Replace with your own figures.
REVENUE_2024 = [118, 112, 125, 131, 128, 136, 134, 129, 141, 148, 163, 187]
REVENUE_2025 = [124, 121, 138, 142, 147, 151, 149, 152, 158, 166, 189, 214]

GREY = "#8a929b"      # context series
ACCENT = "#1f5f99"    # the series the chart is about
INK = "#2b2f33"
GRID = "#e6e8ea"


def apply_theme():
    """One theme for every chart in the project."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#b9bec4",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK,
        "ytick.color": INK,
        "xtick.bottom": False,
        "ytick.left": False,
        "font.family": "sans-serif",
        "font.size": 10.5,
        "text.color": INK,
    })


def main():
    apply_theme()

    total_24, total_25 = sum(REVENUE_2024), sum(REVENUE_2025)
    change = total_25 / total_24 - 1
    direction = "ahead of" if change >= 0 else "behind"

    gaps = [b - a for a, b in zip(REVENUE_2024, REVENUE_2025)]
    peak = max(range(12), key=lambda i: gaps[i])

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
    x = range(12)

    ax.plot(x, REVENUE_2024, color=GREY, linewidth=2, solid_capstyle="round")
    ax.plot(x, REVENUE_2025, color=ACCENT, linewidth=2.8, solid_capstyle="round")

    # Direct labels replace the legend.
    ax.text(11.2, REVENUE_2024[-1], "2024", color=GREY, va="center",
            fontweight="bold")
    ax.text(11.2, REVENUE_2025[-1], "2025", color=ACCENT, va="center",
            fontweight="bold")

    # One annotation: where the two years are furthest apart.
    ax.annotate(
        f"Widest gap: {MONTHS[peak]}, +${gaps[peak]}k",
        xy=(peak, REVENUE_2025[peak]),
        xytext=(peak - 4.2, REVENUE_2025[peak] + 18),
        arrowprops={"arrowstyle": "-", "color": INK, "linewidth": 0.8},
        color=INK, va="center",
    )

    ax.set_xticks(list(x))
    ax.set_xticklabels(MONTHS)
    ax.set_xlim(-0.3, 12.2)
    ax.set_ylim(0, max(REVENUE_2025) * 1.18)
    ax.set_ylabel("Revenue, $ thousands")
    ax.grid(axis="x", visible=False)

    fig.suptitle(
        f"2025 revenue ran {abs(change):.0%} {direction} 2024, "
        f"${total_25:,}k vs ${total_24:,}k",
        x=0.07, y=0.97, ha="left", fontsize=14, fontweight="bold",
    )
    ax.set_title("Monthly revenue, January to December", loc="left",
                 fontsize=10.5, color="#555b62", pad=10)
    fig.text(0.07, 0.015,
             "Source: sample figures defined in this script, not real results.",
             fontsize=8.5, color="#6b7280")

    fig.tight_layout(rect=(0.02, 0.04, 0.97, 0.94))
    fig.savefig("revenue_2024_vs_2025.png")
    plt.show()


if __name__ == "__main__":
    main()
