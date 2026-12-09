import random
import plotly.graph_objects as go

# Sample data generated here for illustration. Replace it with your request logs.
random.seed(7)
N = 2000
# Log-normal parameters (mu, sigma) per endpoint. Response times in milliseconds.
params = {
    "/search": (4.2, 0.40),
    "/profile": (3.9, 0.35),
    "/checkout": (4.7, 0.55),
}
samples = {
    name: [random.lognormvariate(mu, sigma) for _ in range(N)]
    for name, (mu, sigma) in params.items()
}

COLORS = {
    "/search": "#8c8c8c",
    "/profile": "#b5b5b5",
    "/checkout": "#1f5fa8",
}


def ecdf(values):
    xs = sorted(values)
    n = len(xs)
    ys = [(i + 1) / n for i in range(n)]
    return xs, ys


fig = go.Figure()
for name, values in samples.items():
    xs, ys = ecdf(values)
    fig.add_trace(go.Scatter(
        x=xs,
        y=ys,
        mode="lines",
        name=name,
        line=dict(color=COLORS[name], width=3),
        hovertemplate="%{x:.0f} ms: %{y:.0%} of requests<extra>" + name + "</extra>",
    ))
    # Direct label at the 95th percentile of each line. No legend.
    p95_index = int(0.95 * len(xs))
    fig.add_annotation(
        x=xs[p95_index],
        y=0.95,
        text=name,
        showarrow=False,
        xanchor="left",
        xshift=6,
        font=dict(color=COLORS[name], size=13),
    )

fig.update_layout(
    title=dict(
        text="Response time by endpoint, 2,000 sample requests each (sample data)",
        x=0,
        xanchor="left",
    ),
    xaxis=dict(
        title="Response time (ms, log scale)",
        type="log",
        showgrid=False,
        linecolor="#444444",
    ),
    yaxis=dict(
        title="Share of requests at or below this time",
        tickformat=".0%",
        range=[0, 1.02],
        gridcolor="#ebebeb",
        linecolor="#444444",
    ),
    showlegend=False,
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(family="Arial, sans-serif", color="#333333"),
    margin=dict(l=70, r=110, t=80, b=90),
)

fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0,
    y=-0.2,
    showarrow=False,
    text="Source: sample data generated in this script (log-normal). Replace it with your logs.",
    font=dict(size=11, color="#666666"),
)

fig.show()
