import matplotlib.pyplot as plt

# Sample data (invented for illustration, not official statistics).
# Annual averages, percent.
years = list(range(2005, 2025))
unemployment = [5.1, 4.8, 4.6, 5.4, 8.1, 9.3, 8.7, 7.9, 7.4, 6.3,
                5.4, 4.9, 4.4, 3.9, 3.7, 8.2, 5.6, 3.9, 3.6, 4.0]
inflation = [3.4, 3.2, 2.9, 3.8, -0.1, 1.6, 3.1, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 7.9, 4.1, 3.0]

GREY = "#8a8f98"
BLUE = "#1d4e89"
ORANGE = "#c2410c"
INK = "#1f2933"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8bcc2",
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": "#e6e8eb",
    "axes.axisbelow": True,
    "xtick.color": INK,
    "ytick.color": INK,
})

# Two aligned panels with a shared time axis instead of a second y axis.
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.5), dpi=150, sharex=True)

ax1.plot(years, unemployment, color=BLUE, linewidth=2.5)
ax1.set_ylim(0, 10)
ax1.set_ylabel("Unemployment rate, %")
ax1.text(2005.1, 9.3, "Unemployment", color=BLUE, fontsize=11, fontweight="bold")
ax1.annotate("Financial crisis: 9.3% in 2010", xy=(2010, 9.3), xytext=(2012, 9.0),
             fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color="#b8bcc2"))
ax1.annotate("Pandemic spike: 8.2% in 2020", xy=(2020, 8.2), xytext=(2015.2, 8.2),
             fontsize=10, color=INK, ha="left",
             arrowprops=dict(arrowstyle="-", color="#b8bcc2"), va="center")

ax2.plot(years, inflation, color=ORANGE, linewidth=2.5)
ax2.axhline(0, color=GREY, linewidth=1)
ax2.set_ylim(-2, 9)
ax2.set_ylabel("Inflation, % per year")
ax2.text(2005.1, 7.9, "Inflation", color=ORANGE, fontsize=11, fontweight="bold")
ax2.annotate("Peak: 7.9% in 2022", xy=(2022, 7.9), xytext=(2017.2, 7.2),
             fontsize=10, color=INK, arrowprops=dict(arrowstyle="-", color="#b8bcc2"))

ax2.set_xticks(range(2005, 2025, 3))
ax2.set_xlim(2004.5, 2024.5)

fig.suptitle("Unemployment and inflation each peaked in a different crisis, 2005-2024 (sample data)",
             x=0.06, ha="left", fontsize=13.5, fontweight="bold", color=INK)
fig.text(0.06, 0.01, "Annual averages, %. Source: sample figures defined in this script, not official statistics.",
         fontsize=8.5, color=GREY)

fig.tight_layout(rect=(0, 0.03, 1, 0.96))
fig.savefig("jobs_and_prices.png")
plt.show()
