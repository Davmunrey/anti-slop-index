"""Unemployment and inflation over twenty years.

The figures are sample data, not official statistics for any country.
Replace them with a real series and update SOURCE. This script has not been
run here: open the saved PNG at full size and check the labels before sharing.

Two aligned panels instead of a second y-axis: each measure keeps its own
scale and nobody has to work out which line belongs to which axis.
"""
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

YEARS = list(range(2005, 2025))
# Sample data: annual averages, percent.
UNEMPLOYMENT = [6.2, 5.9, 5.6, 6.1, 8.4, 9.1, 8.8, 8.2, 7.6, 7.0,
                6.4, 5.9, 5.5, 5.1, 4.8, 7.9, 6.9, 5.2, 4.9, 5.0]
INFLATION = [2.4, 2.9, 3.1, 3.8, -0.3, 1.4, 2.8, 2.1, 1.5, 1.2,
             0.2, 0.9, 1.8, 2.2, 1.7, 0.6, 3.9, 7.4, 4.6, 2.8]
SOURCE = ("Source: sample data for illustration, not official statistics. "
          "Annual averages.")

assert len(YEARS) == len(UNEMPLOYMENT) == len(INFLATION)

# Theme, shared by every chart in this script.
INK = "#1f2328"
MUTED = "#57606a"               # ticks, source, zero line: 6.4:1 on white
GRID = "#e6e8eb"
UNEMPLOYMENT_COLOR = "#1d4f91"  # 8.6:1 on white
INFLATION_COLOR = "#c2410c"     # 5.2:1 on white; blue and orange stay apart
                                # for the common forms of colour blindness

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "font.family": "sans-serif",
    "font.size": 10,
    "text.color": INK,
    "axes.edgecolor": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
})

fig, (ax_u, ax_i) = plt.subplots(2, 1, sharex=True, figsize=(8, 6.2),
                                 layout="constrained")

ax_u.plot(YEARS, UNEMPLOYMENT, color=UNEMPLOYMENT_COLOR, linewidth=2.2)
ax_i.plot(YEARS, INFLATION, color=INFLATION_COLOR, linewidth=2.2)
ax_i.axhline(0, color=MUTED, linewidth=1)  # below this line, prices fell

percent = FuncFormatter(lambda v, _: f"{v:.0f}%")
for ax in (ax_u, ax_i):
    ax.yaxis.set_major_formatter(percent)
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.margins(x=0.02, y=0.3)
ax_i.xaxis.set_major_locator(MultipleLocator(5))
ax_i.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))

# Panel labels carry the measure and unit, in the colour of the line.
for ax, label, color in (
    (ax_u, "Unemployment rate, % of the labour force", UNEMPLOYMENT_COLOR),
    (ax_i, "Inflation, % change in consumer prices on a year earlier", INFLATION_COLOR),
):
    ax.annotate(label, xy=(0, 1), xycoords="axes fraction", xytext=(0, 8),
                textcoords="offset points", va="bottom", fontsize=10.5,
                fontweight="bold", color=color)


# Annotations, computed from the data so they stay true when it changes.
def note(ax, i, y, text, above):
    third = len(YEARS) / 3
    ha = "left" if i < third else "right" if i > 2 * third else "center"
    ax.annotate(text, xy=(YEARS[i], y), xytext=(0, 16 if above else -16),
                textcoords="offset points", ha=ha,
                va="bottom" if above else "top", fontsize=9, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.8,
                                shrinkA=0, shrinkB=3))


peak_u = max(range(len(YEARS)), key=UNEMPLOYMENT.__getitem__)
note(ax_u, peak_u, UNEMPLOYMENT[peak_u], "Highest unemployment of the period", True)
peak_i = max(range(len(YEARS)), key=INFLATION.__getitem__)
note(ax_i, peak_i, INFLATION[peak_i], "Highest inflation of the period", True)
low_i = min(range(len(YEARS)), key=INFLATION.__getitem__)
if INFLATION[low_i] < 0:
    note(ax_i, low_i, INFLATION[low_i], "Prices fell over the year", False)

# Title names the measures and the period. Sample data: no finding claimed.
ax_u.set_title(f"Unemployment and inflation, {YEARS[0]} to {YEARS[-1]}",
               loc="left", fontsize=13, fontweight="bold", color=INK, pad=30)
ax_i.annotate(SOURCE, xy=(0, 0), xycoords="axes fraction", xytext=(0, -28),
              textcoords="offset points", va="top", fontsize=8.5, color=MUTED)

fig.savefig("unemployment_and_inflation.png", dpi=200)
plt.show()
