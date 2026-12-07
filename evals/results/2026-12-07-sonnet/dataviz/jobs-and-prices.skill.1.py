import matplotlib.pyplot as plt

# SAMPLE DATA, annual averages, 2005-2024. Illustrative only; not official statistics.
YEARS = list(range(2005, 2025))
UNEMPLOYMENT = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0]   # % of labour force
INFLATION = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]       # % change in CPI, y/y

BLUE = "#1f5fbf"      # unemployment
ORANGE = "#c8561b"    # inflation
INK = "#222222"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8bcc2",
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#e6e8eb",
    "grid.linewidth": 0.8,
    "xtick.color": INK,
    "ytick.color": INK,
})

# Two aligned panels with a shared x axis instead of a dual y axis.
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True,
                               gridspec_kw={"hspace": 0.18})

ax1.plot(YEARS, UNEMPLOYMENT, color=BLUE, linewidth=2.4)
ax1.set_ylim(0, 11)
ax1.set_ylabel("Unemployment rate (%)")
ax1.annotate("Financial crisis: peak 9.6% in 2010",
             xy=(2010, 9.6), xytext=(2012.2, 9.9), fontsize=10, color=INK,
             arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))
ax1.annotate("Pandemic spike: 8.1% in 2020",
             xy=(2020, 8.1), xytext=(2013.6, 7.4), fontsize=10, color=INK,
             arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))

ax2.axhline(0, color="#8a8f98", linewidth=1)
ax2.plot(YEARS, INFLATION, color=ORANGE, linewidth=2.4)
ax2.set_ylim(-2, 10)
ax2.set_ylabel("Inflation (% change, y/y)")
ax2.annotate("Post-pandemic surge: 8.0% in 2022",
             xy=(2022, 8.0), xytext=(2013.2, 8.2), fontsize=10, color=INK,
             arrowprops=dict(arrowstyle="-", color="#9aa0a6", lw=0.8))
ax2.set_xticks(range(2005, 2025, 3))
ax2.set_xlim(2005, 2024.3)

fig.suptitle("Unemployment and inflation, 2005-2024: two shocks, two different patterns",
             x=0.07, ha="left", fontsize=14, fontweight="bold", color=INK)
fig.text(0.07, 0.01,
         "Annual averages. Source: invented sample data defined in this script; not official statistics.",
         fontsize=8.5, color="#6b7078")

fig.subplots_adjust(left=0.1, right=0.97, top=0.92, bottom=0.08)
fig.savefig("unemployment_inflation.png", dpi=200)
plt.show()
