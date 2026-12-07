import numpy as np
import plotly.graph_objects as go

# SAMPLE DATA: simulated log-normal latencies (ms). Replace with real request logs.
rng = np.random.default_rng(42)
N = 2000
samples = {
    "/search": rng.lognormal(mean=np.log(180), sigma=0.55, size=N),
    "/checkout": rng.lognormal(mean=np.log(320), sigma=0.40, size=N),
    "/profile": rng.lognormal(mean=np.log(60), sigma=0.35, size=N),
}

# Sort endpoints by median latency (slowest at top of the chart).
order = sorted(samples, key=lambda k: np.median(samples[k]))

GREY = "#9aa0a8"
ACCENT = "#1f5fbf"
INK = "#222222"
FONT = dict(family="Helvetica, Arial, sans-serif", size=13, color=INK)

fig = go.Figure()
for name in order:
    focal = name == "/search"   # widest spread: the one worth looking at
    color = ACCENT if focal else GREY
    fig.add_trace(go.Box(
        x=samples[name],
        y=[name] * N,
        orientation="h",
        name=name,
        marker=dict(color=color, size=3, opacity=0.5),
        line=dict(color=color, width=1.6),
        fillcolor="rgba(0,0,0,0)",
        boxpoints="outliers",
        showlegend=False,   # axis already names each endpoint
    ))

p50 = {k: np.percentile(v, 50) for k, v in samples.items()}
p99 = {k: np.percentile(v, 99) for k, v in samples.items()}

fig.add_annotation(
    x=np.log10(p99["/search"]), y="/search", xref="x", yref="y",
    text=f"/search p99 ≈ {p99['/search']:.0f} ms,<br>about {p99['/search'] / p50['/search']:.0f}x its median",
    showarrow=True, arrowhead=0, ax=60, ay=-40, font=dict(size=12, color=INK),
    arrowcolor="#9aa0a6",
)

fig.update_layout(
    title=dict(
        text="Response time by API endpoint (ms, log scale; simulated sample of 2,000 requests each)",
        x=0.01, xanchor="left", font=dict(size=16, color=INK),
    ),
    template="simple_white",
    font=FONT,
    plot_bgcolor="white",
    paper_bgcolor="white",
    height=420,
    width=900,
    margin=dict(l=100, r=40, t=80, b=70),
    xaxis=dict(
        type="log",
        title="Response time (ms)",
        showgrid=True, gridcolor="#e6e8eb",
        tickvals=[20, 50, 100, 200, 500, 1000, 2000],
        ticktext=["20", "50", "100", "200", "500", "1,000", "2,000"],
        showline=False, zeroline=False,
    ),
    yaxis=dict(categoryorder="array", categoryarray=order, showgrid=False),
    annotations=list(fig.layout.annotations) + [
        dict(text="Source: randomly generated sample data, not measured traffic. Boxes: p25-p75, line: median, whiskers: 1.5x IQR.",
             xref="paper", yref="paper", x=0, y=-0.22, showarrow=False,
             xanchor="left", font=dict(size=11, color="#6b7078")),
    ],
)

fig.show()
