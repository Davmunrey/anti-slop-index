"""Unemployment and inflation over twenty years, 2005 to 2024.

All values are sample data, not official statistics. Replace the lists with
real annual series and update SOURCE before publishing.
Two aligned panels with a shared scale, not a second y-axis.
Not run here: open the saved PNG and check for clipped or overlapping labels.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

YEARS = list(range(2005, 2025))

# Sample data: annual averages in percent.
UNEMPLOYMENT = [5.2, 4.8, 4.7, 5.6, 8.4, 9.1, 8.7, 8.0, 7.3, 6.4,
                5.6, 5.0, 4.6, 4.2, 3.9, 7.6, 6.1, 4.3, 4.0, 4.2]
INFLATION = [3.1, 2.9, 2.6, 4.1, 0.2, 1.8, 2.9, 2.0, 1.6, 1.4,
             0.4, 1.2, 2.0, 2.3, 1.9, 1.0, 4.3, 7.4, 4.6, 3.0]

SOURCE = "Source: sample data defined in this script, not official statistics."
OUTPUT = "unemployment_and_inflation.png"

INK = "#1a1a1a"
MUTED = "#5f5f5f"
GRID = "#e6e6e6"
UNEMPLOYMENT_COLOUR = "#1f4e8c"
INFLATION_COLOUR = "#b35c12"


def apply_theme():
    """One theme, applied to every chart this script draws."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 6,
        "ytick.major.pad": 6,
        "font.size": 10,
        "text.color": INK,
    })


def draw_panel(ax, values, colour, heading):
    ax.plot(YEARS, values, color=colour, linewidth=2.2)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_title(heading, loc="left", fontsize=11, fontweight="bold",
                 color=colour, pad=10)

    # One note per panel, worked out from the data: the highest value.
    peak = max(range(len(values)), key=values.__getitem__)
    ax.plot(YEARS[peak], values[peak], "o", color=colour, markersize=5)
    on_right = peak < len(values) - 5
    ax.annotate(f"Highest in the {len(YEARS)} years",
                xy=(YEARS[peak], values[peak]),
                xytext=(8 if on_right else -8, 8), textcoords="offset points",
                ha="left" if on_right else "right", va="bottom",
                fontsize=9, color=INK)


def main():
    for name, values in (("UNEMPLOYMENT", UNEMPLOYMENT), ("INFLATION", INFLATION)):
        if len(values) != len(YEARS):
            raise ValueError(f"{name} needs one value per year.")

    apply_theme()
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, sharey=True,
                                      figsize=(9, 6.6))
    fig.subplots_adjust(left=0.08, right=0.96, top=0.8, bottom=0.1, hspace=0.42)

    draw_panel(top, UNEMPLOYMENT, UNEMPLOYMENT_COLOUR,
               "Unemployment rate, % of the labour force")
    draw_panel(bottom, INFLATION, INFLATION_COLOUR,
               "Inflation, % change in consumer prices on a year earlier")

    everything = UNEMPLOYMENT + INFLATION
    lower = min(0, min(everything))
    if lower < 0:
        lower -= 0.5
    bottom.set_ylim(lower, max(everything) * 1.22)
    bottom.yaxis.set_major_locator(MultipleLocator(2))
    bottom.yaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:.0f}%"))
    bottom.set_xticks(sorted(set(YEARS[::5] + [YEARS[-1]])))
    bottom.set_xlim(YEARS[0] - 0.3, YEARS[-1] + 0.3)

    fig.text(0.08, 0.94, f"Unemployment and inflation, {YEARS[0]}–{YEARS[-1]}",
             fontsize=14, fontweight="bold")
    fig.text(0.08, 0.895,
             "Annual averages for one economy. Sample data, not official statistics.",
             fontsize=10.5, color=MUTED)
    fig.text(0.08, 0.025, SOURCE, fontsize=8.5, color=MUTED)

    fig.savefig(OUTPUT, dpi=200)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
