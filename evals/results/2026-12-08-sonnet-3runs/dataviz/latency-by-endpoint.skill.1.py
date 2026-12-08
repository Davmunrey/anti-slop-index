import numpy as np
import plotly.graph_objects as go

# Sample data: simulated response times in milliseconds, 2,000 requests per endpoint.
# Log-normal is a common shape for latency: most calls are fast, a few are very slow.
rng = np.random.default_rng(7)
N = 2000
samples = {
    "/search": rng.lognormal(mean=np.log(180), sigma=0.55, size=N),
    "/checkout": rng.lognormal(mean=np.log(320), sigma=0.45, size=N),
    "/profile": rng.lognormal(mean=np.log(70), sigma=0.40, size=N),
}

GREY = "#9aa0aa"
ACCENT = "#1f5fbf"
TEXT = "#2b2f36"

# Sort endpoints by median, fastest first.
order = sorted(samples, key=lambda k: np.median(samples[k]))
slowest = order[-1]

fig = go.Figure()
for name in order:
    colour = ACCENT if name == slowest else GREY
    fig.add_trace(go.Box(
        y=samples[name],
        name=name,
        boxpoints=False,
        marker_color=colour,
        line=dict(color=colour, width=2),
        fillcolor="rgba(0,0,0,0)" if name != slowest else "rgba(31,95,191,0.18)",
        showlegend=False,
    ))

# Annotate the 95th percentile of the slowest endpoint.
p95 = float(np.percentile(samples[slowest], 95))
fig.add_annotation(
    x=slowest, y=np.log10(p95), xref="x", yref="y",
    text=f"1 in 20 requests takes longer than {p95:,.0f} ms",
    showarrow=True, arrowhead=0, ax=-120, ay=-40,
    font=dict(size=12, color=TEXT), arrowcolor="#9aa0aa",
)

fig.update_layout(
    template="simple_white",
    font=dict(family="Helvetica, Arial, sans-serif", size=13, color=TEXT),
    title=dict(
        text=(f"{slowest} is the slowest endpoint, with a median of "
              f"{np.median(samples[slowest]):,.0f} ms"
              "<br><sup>Response time by endpoint, milliseconds, log scale. "
              "Box = middle 50% of requests; whiskers = 1.5x that range.</sup>"),
        x=0.02, xanchor="left",
    ),
    yaxis=dict(type="log", title="Response time (ms)", gridcolor="#e6e8ec",
               showgrid=True, tickvals=[30, 100, 300, 1000, 3000],
               ticktext=["30", "100", "300", "1,000", "3,000"]),
    xaxis=dict(showgrid=False),
    plot_bgcolor="white",
    margin=dict(l=70, r=30, t=100, b=70),
    width=900, height=560,
)
fig.add_annotation(
    text="Source: simulated sample data generated in this script, not real traffic.",
    xref="paper", yref="paper", x=0, y=-0.14, showarrow=False,
    font=dict(size=11, color="#5b616b"), xanchor="left",
)

fig.show()
