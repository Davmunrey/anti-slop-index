import matplotlib.pyplot as plt
from matplotlib.patches import Patch

QUESTION = "I understand how my work supports company goals"

ANSWERS = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]

# Sample data: respondent counts per answer, in the order of ANSWERS.
# Placeholders defined here, not survey results.
COUNTS = {
    "Engineering": [6, 14, 31, 78, 41],
    "Sales":       [4, 11, 22, 52, 36],
    "Support":     [12, 27, 35, 44, 18],
    "Finance":     [2, 6, 14, 29, 19],
}

# Diverging scale: warm for disagreement, grey for neutral, blue for agreement.
COLOURS = ["#a63d2f", "#e0906f", "#d4d7da", "#7fb0d6", "#1f5f99"]
INK = "#2b2f33"


def apply_theme():
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#b9bec4",
        "xtick.color": INK,
        "ytick.color": INK,
        "ytick.left": False,
        "axes.labelcolor": INK,
        "font.family": "sans-serif",
        "font.size": 10.5,
        "text.color": INK,
    })


def percentages(counts):
    total = sum(counts)
    return [c / total * 100 for c in counts], total


def net_agreement(counts):
    pct, _ = percentages(counts)
    return pct[3] + pct[4] - pct[0] - pct[1]


def main():
    apply_theme()

    # Departments sorted by net agreement, most positive first.
    order = sorted(COUNTS, key=lambda d: net_agreement(COUNTS[d]), reverse=True)

    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=150)

    for row, dept in enumerate(order):
        pct, _ = percentages(COUNTS[dept])
        # Centre the neutral band on zero: half of it sits on each side.
        left = -(pct[0] + pct[1] + pct[2] / 2)
        for share, colour in zip(pct, COLOURS):
            ax.barh(row, share, left=left, color=colour, height=0.62,
                    edgecolor="white", linewidth=0.8)
            left += share

    ax.axvline(0, color=INK, linewidth=0.9)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(
        [f"{d}\nn = {sum(COUNTS[d])}" for d in order], linespacing=1.3)
    ax.invert_yaxis()

    ax.set_xlim(-60, 70)
    ticks = range(-60, 71, 20)
    ax.set_xticks(list(ticks))
    ax.set_xticklabels([f"{abs(t)}%" for t in ticks])
    ax.xaxis.grid(True, color="#e6e8ea", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Share of respondents (neutral answers split across the centre line)")

    # Annotate the department that stands apart.
    worst = order[-1]
    worst_row = order.index(worst)
    ax.annotate(
        f"{worst}: more disagree than agree "
        f"({net_agreement(COUNTS[worst]):+.0f} points net)",
        xy=(-5, worst_row - 0.34), xytext=(10, worst_row - 0.78),
        arrowprops={"arrowstyle": "-", "color": INK, "linewidth": 0.8},
        fontsize=10, va="center",
    )

    handles = [Patch(facecolor=c, label=a) for a, c in zip(ANSWERS, COLOURS)]
    ax.legend(handles=handles, ncol=5, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), frameon=False, handlelength=1.2,
              columnspacing=1.4, fontsize=10)

    fig.suptitle(
        f"Survey statement: \"{QUESTION}\", answers by department (sample data)",
        x=0.03, y=0.98, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.03, 0.015,
             "Source: sample responses defined in this script, not real survey results. "
             "Departments sorted by agree minus disagree.",
             fontsize=8.5, color="#6b7280")

    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig("survey_results.png")
    plt.show()


if __name__ == "__main__":
    main()
