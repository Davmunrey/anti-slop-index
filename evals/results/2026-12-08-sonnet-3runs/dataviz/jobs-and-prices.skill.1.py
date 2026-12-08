import matplotlib.pyplot as plt

# Sample data, annual averages in percent. Illustrative, not official statistics.
years = list(range(2005, 2025))
unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 8.1, 5.4, 3.6, 3.6, 4.0]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.2, 2.1, 1.5, 1.6,
             0.1, 1.3, 2.1, 2.4, 1.8, 1.2, 4.7, 8.0, 4.1, 2.9]

GREY = "#6b7280"
ACCENT = "#1f5fbf"
ORANGE = "#c2410c"
TEXT = "#2b2f36"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b8bcc4",
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#e6e8ec",
})

# Both series are percentages, so they share one axis. No second y-axis.
fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
ax.grid(axis="x", visible=False)
ax.axhline(0, color="#b8bcc4", linewidth=1)

ax.plot(years, unemployment, color=ACCENT, linewidth=2.4)
ax.plot(years, inflation, color=ORANGE, linewidth=2.4)

# Direct labels, no legend.
ax.text(years[-1] + 0.3, unemployment[-1] + 0.5, "Unemployment", color=ACCENT,
        fontweight="bold", va="center")
ax.text(years[-1] + 0.3, inflation[-1] - 0.5, "Inflation", color=ORANGE,
        fontweight="bold", va="center")

# Annotations.
ax.annotate("2009: unemployment jumps\nwhile prices briefly fall",
            xy=(2009, 9.3), xytext=(2010.6, 11.2),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa"), fontsize=10)
ax.annotate("2020: pandemic spike\nin unemployment",
            xy=(2020, 8.1), xytext=(2014.2, 10.2),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa"), fontsize=10)
ax.annotate("2022: inflation peaks at 8%",
            xy=(2022, 8.0), xytext=(2016.2, 7.7),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa"), fontsize=10)

ax.set_xlim(2004.5, 2026.3)
ax.set_ylim(-1.5, 12.5)
ax.set_xticks(range(2005, 2025, 3))
ax.set_ylabel("Percent")

fig.suptitle("Inflation and unemployment moved apart in 2009 and again after 2020",
             x=0.125, ha="left", fontsize=14.5, fontweight="bold", y=0.98)
ax.set_title("Annual unemployment rate and inflation rate, 2005 to 2024, percent",
             loc="left", fontsize=11, color="#5b616b", pad=10)
fig.text(0.125, 0.01, "Source: sample data defined in this script, not official statistics.",
         fontsize=9, color="#5b616b")

fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig("unemployment_and_inflation.png")
plt.show()
