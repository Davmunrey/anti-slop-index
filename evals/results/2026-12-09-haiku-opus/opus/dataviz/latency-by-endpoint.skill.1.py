"""Response time by API endpoint.

The data is a simulated sample generated below with a fixed seed, not
measured traffic. Replace `samples` with response times from your logs
before you draw conclusions from the chart.

Not checked: this script was not run when it was written. Open the HTML it
saves and look for clipped or overlapping labels.
"""

import math
import random
import statistics

import plotly.graph_objects as go
import plotly.io as pio

SEED = 7
REQUESTS_PER_ENDPOINT = 600
SOURCE = "Source: simulated with a fixed random seed in this script, not measured traffic."
OUTFILE = "latency_by_endpoint.html"

# Simulation settings: median response time in ms, and log-normal spread.
SIMULATION = {
    "GET /users/{id}": (45, 0.35),
    "POST /orders": (120, 0.45),
    "GET /search": (180, 0.60),
}

random.seed(SEED)
samples = {
    endpoint: [random.lognormvariate(math.log(median), spread)
               for _ in range(REQUESTS_PER_ENDPOINT)]
    for endpoint, (median, spread) in SIMULATION.items()
}

# House theme, registered once and used as the default for every figure.
INK = "#1a1a1a"      # titles, labels and notes
MUTED = "#666666"    # secondary text, 5.7:1 on white
CONTEXT = "#8c8c8c"  # endpoints shown for comparison
ACCENT = "#1f5aa6"   # the endpoint with the slowest tail
GRID = "#e6e6e6"

pio.templates["house"] = go.layout.Template(layout=dict(
    font=dict(family="Helvetica Neue, Helvetica, Arial, sans-serif", size=13, color=INK),
    paper_bgcolor="white",
    plot_bgcolor="white",
    colorway=[ACCENT, CONTEXT],
    showlegend=False,
    xaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, showline=False,
               ticks="", tickfont=dict(color=MUTED)),
    yaxis=dict(showgrid=False, zeroline=False, showline=False,
               ticks="", tickfont=dict(color=INK)),
    hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(color=INK)),
))
pio.templates.default = "house"


def percentile(values, p):
    return statistics.quantiles(values, n=100, method="inclusive")[p - 1]


p95 = {endpoint: percentile(values, 95) for endpoint, values in samples.items()}
# Sorted by median. Plotly draws the first category at the bottom, so the slowest ends on top.
order = sorted(samples, key=lambda endpoint: statistics.median(samples[endpoint]))
slowest = max(p95, key=p95.get)

fig = go.Figure()
for endpoint in order:
    colour = ACCENT if endpoint == slowest else CONTEXT
    fig.add_trace(go.Box(
        x=samples[endpoint],
        name=endpoint,
        orientation="h",
        boxpoints="all",
        jitter=0.6,
        pointpos=0,
        marker=dict(color=colour, size=3, opacity=0.3),
        line=dict(color=colour, width=1.5),
        fillcolor="rgba(255,255,255,0)",
    ))

# One note per endpoint: the 95th percentile, the figure a latency budget is set against.
fig.add_trace(go.Scatter(
    x=[p95[endpoint] for endpoint in order],
    y=order,
    mode="markers+text",
    marker=dict(symbol="line-ns-open", size=20, color=INK,
                line=dict(width=2.5, color=INK)),
    text=[f"p95 {p95[endpoint]:,.0f} ms" + (", slowest tail" if endpoint == slowest else "")
          for endpoint in order],
    textposition="middle right",
    textfont=dict(size=12, color=INK),
    cliponaxis=False,
    hoverinfo="skip",
))

# Response times are skewed with a long tail, so the axis is logarithmic.
fig.update_xaxes(
    type="log",
    tickvals=[10, 20, 50, 100, 200, 500, 1000, 2000],
    ticktext=["10", "20", "50", "100", "200", "500", "1,000", "2,000"],
    title=dict(text="Response time, milliseconds (log scale)",
               font=dict(size=12, color=MUTED)),
)

fig.update_layout(
    width=900,
    height=440,
    margin=dict(l=150, r=150, t=100, b=110),
    title=dict(
        text=("<b>Response time by API endpoint</b><br>"
              f"<span style='font-size:13px;color:{MUTED}'>"
              f"Simulated sample of {REQUESTS_PER_ENDPOINT} requests per endpoint, "
              "no real time period</span>"),
        x=0, xref="paper", xanchor="left", y=0.95, yanchor="top",
    ),
    annotations=[dict(
        text=SOURCE, xref="paper", yref="paper", x=0, y=-0.36,
        xanchor="left", yanchor="top", showarrow=False,
        font=dict(size=11, color=MUTED),
    )],
)

fig.write_html(OUTFILE, include_plotlyjs="cdn")
print(f"Saved {OUTFILE}")
