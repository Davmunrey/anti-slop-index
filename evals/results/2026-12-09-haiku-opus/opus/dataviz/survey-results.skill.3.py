"""Answers to one five-point agreement question, by department.

All responses are sample data, not a real survey. Replace QUESTION and COUNTS
with your own results before drawing conclusions.
Neutral answers sit in their own panel so agreement and disagreement both
start from zero.
Not run here: open the saved PNG and check for clipped or overlapping labels.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

QUESTION = "I have the tools I need to do my job well"
LEVELS = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Sample data: number of respondents giving each answer, in LEVELS order.
COUNTS = {
    "Engineering": [4, 9, 14, 38, 19],
    "Sales": [7, 12, 10, 21, 8],
    "Support": [11, 16, 9, 17, 6],
    "Finance": [2, 5, 8, 14, 6],
}

SOURCE = "Source: sample data defined in this script, not a real survey."
OUTPUT = "survey_by_department.png"

INK = "#1a1a1a"
MUTED = "#5f5f5f"
GRID = "#e6e6e6"
# Diverging: rust for disagreement, blue for agreement, grey for neutral.
COLOURS = {
    "Strongly disagree": "#a8461f",
    "Disagree": "#e3a284",
    "Neutral": "#bdbdbd",
    "Agree": "#8db3da",
    "Strongly agree": "#25578f",
}
MAIN_RANGE = (-60, 90)
NEUTRAL_RANGE = (0, 30)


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
        "axes.grid.axis": "x",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "ytick.major.pad": 8,
        "font.size": 10,
        "text.color": INK,
    })


def percent(value, _pos):
    return f"{abs(value):.0f}%"


def main():
    shares = {}
    for dept, counts in COUNTS.items():
        if len(counts) != len(LEVELS):
            raise ValueError(f"{dept} needs one count per answer.")
        total = sum(counts)
        shares[dept] = [100 * c / total for c in counts]
    agree = {d: s[3] + s[4] for d, s in shares.items()}
    disagree = {d: s[0] + s[1] for d, s in shares.items()}
    order = sorted(shares, key=agree.get, reverse=True)

    apply_theme()
    main_width = MAIN_RANGE[1] - MAIN_RANGE[0]
    neutral_width = NEUTRAL_RANGE[1] - NEUTRAL_RANGE[0]
    fig, (ax, ax_neutral) = plt.subplots(
        1, 2, sharey=True, figsize=(10, 4.8),
        gridspec_kw={"width_ratios": [main_width, neutral_width]},
    )
    fig.subplots_adjust(left=0.15, right=0.97, top=0.72, bottom=0.12, wspace=0.06)

    bar = dict(height=0.6, edgecolor="white", linewidth=0.8)
    for row, dept in enumerate(order):
        sd, d, n, a, sa = shares[dept]
        ax.barh(row, -d, color=COLOURS["Disagree"], **bar)
        ax.barh(row, -sd, left=-d, color=COLOURS["Strongly disagree"], **bar)
        ax.barh(row, a, color=COLOURS["Agree"], **bar)
        ax.barh(row, sa, left=a, color=COLOURS["Strongly agree"], **bar)
        ax_neutral.barh(row, n, color=COLOURS["Neutral"], **bar)

    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{d}\nn = {sum(COUNTS[d])}" for d in order])
    ax.invert_yaxis()
    for axis, limits in ((ax, MAIN_RANGE), (ax_neutral, NEUTRAL_RANGE)):
        axis.set_xlim(*limits)
        axis.axvline(0, color=INK, linewidth=1)
        axis.xaxis.set_major_locator(MultipleLocator(20))
        axis.xaxis.set_major_formatter(FuncFormatter(percent))

    # Two notes worked out from the data.
    top = order[0]
    ax.annotate("Highest agreement", xy=(-disagree[top], 0), xytext=(-6, 0),
                textcoords="offset points", ha="right", va="center",
                fontsize=9, color=INK)
    most_against = max(order, key=disagree.get)
    if most_against != top:
        note = ("More disagree than agree" if disagree[most_against] > agree[most_against]
                else "Most disagreement")
        ax.annotate(note, xy=(agree[most_against], order.index(most_against)),
                    xytext=(6, 0), textcoords="offset points", ha="left",
                    va="center", fontsize=9, color=INK)

    fig.legend(handles=[Patch(facecolor=COLOURS[level], label=level) for level in LEVELS],
               ncol=len(LEVELS), loc="upper left", bbox_to_anchor=(0.15, 0.83),
               frameon=False, handlelength=1, handleheight=1, columnspacing=1.4,
               fontsize=9.5)
    fig.text(0.02, 0.94, f"Agreement with “{QUESTION}”, by department",
             fontsize=14, fontweight="bold")
    fig.text(0.02, 0.885, "Percent of respondents in each department. Sample survey.",
             fontsize=10.5, color=MUTED)
    fig.text(0.02, 0.03, SOURCE, fontsize=8.5, color=MUTED)

    fig.savefig(OUTPUT, dpi=200)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
