import matplotlib.pyplot as plt

# Sample data for illustration. Replace it with published figures and name the source.
years = list(range(2005, 2025))
unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 3.6, 8.1, 5.4, 3.7, 4.1]
inflation = [3.4, 2.8, 3.2, 3.8, -0.4, 1.6, 3.2, 2.9, 3.8, -0.3,
             1.6, 3.1, 2.1, 1.5, 1.6, 0.1, 1.3, 8.0, 4.1, 2.9]

ACCENT = "#1f5fa8"
GREY = "#6b6b6b"


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#444444")
    ax.spines["bottom"].set_color("#444444")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#333333")


# Two aligned panels with a shared year axis. No second y-axis.
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)

ax1.plot(years, unemployment, color=ACCENT, linewidth=2.6)
ax1.set_ylim(0, 11)
ax1.set_title("Unemployment rate (%)", loc="left", fontsize=11)
ax1.text(years[-1] + 0.3, unemployment[-1], f"{unemployment[-1]:.1f}%",
         va="center", color=ACCENT)
ax1.annotate("Peak: 9.6% in 2010", (2010, 9.6), xytext=(2012.5, 10.2),
             color="#444444", arrowprops=dict(arrowstyle="-", color="#888888"))
style(ax1)

ax2.plot(years, inflation, color=GREY, linewidth=2.6)
ax2.axhline(0, color="#999999", linewidth=0.8)
ax2.set_ylim(-2, 10)
ax2.set_title("Inflation rate (%)", loc="left", fontsize=11)
ax2.text(years[-1] + 0.3, inflation[-1], f"{inflation[-1]:.1f}%",
         va="center", color=GREY)
ax2.annotate("Deflation in 2009", (2009, -0.4), xytext=(2011, -1.5),
             color="#444444", arrowprops=dict(arrowstyle="-", color="#888888"))
style(ax2)

ax2.set_xticks(range(2005, 2025, 2))
fig.suptitle("Unemployment and inflation, 2005 to 2024 (sample data)",
             x=0.01, ha="left", fontweight="bold")
fig.text(0.01, 0.01, "Source: sample values defined in this script.",
         fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 0.96))
plt.show()
