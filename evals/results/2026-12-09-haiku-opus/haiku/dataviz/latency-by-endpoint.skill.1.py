import math
import random

import plotly.graph_objects as go

# Sample data generated in this script, not measured response times.
# Each endpoint draws 500 values from a log-normal distribution, a common shape for latency.
# Units: milliseconds.
random.seed(7)
endpoints = {
    "/checkout": {"median_ms": 210, "spread": 0.55},
    "/search": {"median_ms": 120, "spread": 0.45},
    "/users": {"median_ms": 45, "spread": 0.35},
}

samples = {
    name: [random.lognormvariate(math.log(cfg["median_ms"]), cfg["spread"]) for _ in range(500)]
    for name, cfg in endpoints.items()
}

ACCENT = "#1F6FB2"
GREY = "#8C8C8C"

fig = go.Figure()
for name, values in samples.items():
    colour = ACCENT if name == "/checkout" else GREY
    fig.add_trace(go.Box(
        y=values,
        name=name,
        marker_color=colour,
        line_color=colour,
        boxpoints=False,
    ))

fig.update_layout(
    template="simple_white",
    title="Response time by endpoint, sample data (milliseconds, log scale)",
    showlegend=False,
    yaxis=dict(type="log", title="Response time (ms)", gridcolor="#E6E6E6"),
    xaxis=dict(title="Endpoint"),
    width=820,
    height=520,
    margin=dict(b=90),
    font=dict(family="Arial", size=13, color="#333333"),
)
fig.add_annotation(
    text="Source: sample data generated in this script, not measured figures.",
    xref="paper", yref="paper", x=0, y=-0.22, showarrow=False,
    font=dict(size=11, color="#666666"),
)

fig.write_html("latency_by_endpoint.html")
fig.show()
