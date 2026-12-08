import matplotlib.pyplot as plt

YEARS = list(range(2005, 2025))

# Sample data, in percent. Illustrative values, not official statistics.
UNEMPLOYMENT = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.3, 3.6, 3.6, 4.0]
INFLATION = [3.4, 3.2, 2.8, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

# Two measures with different units of meaning get two aligned panels
# with a shared time axis, instead of a second y-axis.
COLOUR_UNEMPLOYMENT = "#1f5f99"
COLOUR_INFLATION = "#c4571a"
INK = "#2b2f33"
GRID = "#e6e8ea"


def apply_theme():
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#b9bec4",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.bottom": False,
        "ytick.left": False,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.labelcolor": INK,
        "font.family": "sans-serif",
        "font.size": 10.5,
        "text.color": INK,
    })


def panel(ax, values, colour, label, unit_label, notes):
    ax.plot(YEARS, values, color=colour, linewidth=2.6, solid_capstyle="round")
    ax.grid(axis="x", visible=False)
    ax.set_ylabel(unit_label)
    ax.text(YEARS[0], max(values) * 1.02, label, color=colour,
            fontweight="bold", va="bottom", ha="left", fontsize=11.5)
    for year, text, dx, dy in notes:
        v = values[YEARS.index(year)]
        ax.annotate(text, xy=(year, v), xytext=(year + dx, v + dy),
                    arrowprops={"arrowstyle": "-", "color": INK,
                                "linewidth": 0.8},
                    color=INK, va="center", fontsize=10)
        ax.plot([year], [v], "o", color=colour, markersize=5)


def main():
    apply_theme()

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(9, 6.6), dpi=150, sharex=True,
        gridspec_kw={"hspace": 0.28},
    )

    panel(top, UNEMPLOYMENT, COLOUR_UNEMPLOYMENT, "Unemployment rate",
          "% of labour force",
          [(2009, "Financial crisis: 9.3%", 1.2, 0.9),
           (2020, "Pandemic spike: 8.1%", -5.5, 0.5)])
    top.set_ylim(0, 11)

    panel(bottom, INFLATION, COLOUR_INFLATION, "Inflation rate",
          "% change in prices, year on year",
          [(2009, "Prices fell in 2009", 1.5, -1.3),
           (2022, "Peak: 8.0%", -4.0, 0.2)])
    bottom.axhline(0, color="#6b7280", linewidth=0.9)
    bottom.set_ylim(-2, 10)
    bottom.set_xticks(range(2005, 2025, 5))
    bottom.set_xlim(YEARS[0] - 0.4, YEARS[-1] + 0.4)

    fig.suptitle("Unemployment and inflation, 2005 to 2024 (sample data)",
                 x=0.07, y=0.975, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.07, 0.012,
             "Source: illustrative figures defined in this script, "
             "not official statistics. Annual values.",
             fontsize=8.5, color="#6b7280")

    fig.subplots_adjust(left=0.1, right=0.97, top=0.91, bottom=0.08)
    fig.savefig("jobs_and_prices.png")
    plt.show()


if __name__ == "__main__":
    main()
