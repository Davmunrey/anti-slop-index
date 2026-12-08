import numpy as np
import plotly.graph_objects as go

# Sample data only: log-normal response times, fixed seed so runs repeat.
# Replace SAMPLE with measured latencies to use this on real traffic.
SEED = 7
N_REQUESTS = 5000
# endpoint: (median ms, log-scale spread)
SAMPLE = {
    "GET /health": (12, 0.35),
    "GET /search": (85, 0.55),
    "POST /checkout": (240, 0.70),
}

ACCENT = "#1f5f99"
GREY = "#8a929b"
INK = "#2b2f33"
GRID = "#e6e8ea"


def generate():
    rng = np.random.default_rng(SEED)
    return {
        name: rng.lognormal(mean=np.log(median), sigma=sigma, size=N_REQUESTS)
        for name, (median, sigma) in SAMPLE.items()
    }


def main():
    data = generate()
    stats = {
        name: {"p50": np.percentile(v, 50), "p95": np.percentile(v, 95)}
        for name, v in data.items()
    }
    # Slowest first, so it sits at the top of the chart.
    order = sorted(data, key=lambda n: stats[n]["p50"], reverse=True)
    slowest = order[0]

    fig = go.Figure()
    for name in order:
        colour = ACCENT if name == slowest else GREY
        fig.add_trace(go.Box(
            x=data[name],
            name=name,
            orientation="h",
            boxpoints=False,
            line={"color": colour, "width": 2},
            fillcolor="rgba(0,0,0,0)" if name != slowest else "rgba(31,95,153,0.18)",
            showlegend=False,
            hoverinfo="skip",
        ))

    p95 = stats[slowest]["p95"]
    fig.add_annotation(
        x=np.log10(p95), y=slowest, xref="x", yref="y",
        text=f"1 in 20 requests takes longer than {p95:,.0f} ms",
        showarrow=True, arrowhead=0, ax=60, ay=-42,
        font={"color": ACCENT, "size": 12},
    )

    fig.update_layout(
        template="simple_white",
        width=900, height=420,
        font={"family": "Helvetica, Arial, sans-serif", "size": 13, "color": INK},
        title={
            "text": "Response time by endpoint, sample data, "
                    f"{N_REQUESTS:,} requests each",
            "x": 0.02, "xanchor": "left", "font": {"size": 17},
        },
        margin={"l": 130, "r": 30, "t": 70, "b": 90},
        yaxis={"categoryorder": "array", "categoryarray": order[::-1],
               "showline": False, "ticks": ""},
        xaxis={
            "type": "log",
            "title": "Response time, milliseconds (log scale)",
            "showgrid": True, "gridcolor": GRID,
            "tickvals": [10, 30, 100, 300, 1000, 3000],
            "ticktext": ["10", "30", "100", "300", "1,000", "3,000"],
            "showline": False,
        },
        plot_bgcolor="white",
    )
    fig.add_annotation(
        text="Box: 25th to 75th percentile with the median marked; "
             "whiskers reach 1.5 interquartile ranges. "
             "Source: random sample generated in this script, not measured.",
        xref="paper", yref="paper", x=0, y=-0.28, showarrow=False,
        xanchor="left", align="left", font={"size": 11, "color": "#6b7280"},
    )

    fig.write_html("latency_by_endpoint.html")
    fig.show()


if __name__ == "__main__":
    main()
