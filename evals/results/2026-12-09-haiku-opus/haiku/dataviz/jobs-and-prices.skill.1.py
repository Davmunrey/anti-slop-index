import matplotlib.pyplot as plt

# Sample data, not official statistics. Percent per year, 2005 to 2024.
years = list(range(2005, 2025))
unemployment = [5.1, 4.7, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.7, 4.0]
inflation = [3.4, 2.8, 3.8, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

ACCENT = "#1F6FB2"
GREY = "#7A7A7A"

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.8,
})

# Two aligned panels instead of a second y-axis.
fig, (ax_top, ax_bottom) = plt.subplots(2, 1, sharex=True, figsize=(9, 7))

ax_top.plot(years, unemployment, color=ACCENT, linewidth=2.4, marker="o", markersize=4)
ax_top.set_title("Unemployment rate (%)", loc="left")
ax_top.annotate("Downturn peak", xy=(2010, 9.6), xytext=(2012.5, 10.3), fontsize=9,
                color="#333333", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))

ax_bottom.plot(years, inflation, color=GREY, linewidth=2.4, marker="o", markersize=4)
ax_bottom.axhline(0, color="#999999", linewidth=0.8)
ax_bottom.set_title("Inflation rate (%)", loc="left")
ax_bottom.annotate("Prices fell in 2009", xy=(2009, -0.4), xytext=(2011.5, -2.0), fontsize=9,
                   color="#333333", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))
ax_bottom.annotate("2022 high", xy=(2022, 8.0), xytext=(2017.5, 7.2), fontsize=9,
                   color="#333333", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))

ax_bottom.set_xticks(years[::2])
fig.suptitle("Unemployment and inflation, 2005 to 2024 (sample data)", x=0.01, ha="left")
fig.text(0.01, 0.01, "Source: sample data defined in this script, not official statistics.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 0.96))
fig.savefig("jobs_and_prices.png", dpi=150)
plt.show()
