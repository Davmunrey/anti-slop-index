import numpy as np
import plotly.graph_objects as go

# Sample data: simulated response times in milliseconds, 5,000 requests per endpoint.
# Replace with measured response times before use.
rng = np.random.default_rng(42)
samples = {
    "/search": rng.lognormal(mean=np.log(120), sigma=0.45, size=5000),
    "/profile": rng.lognormal(mean=np.log(90), sigma=0.35, size=5000),
    "/checkout": rng.lognormal(mean=np.log(240), sigma=0.55, size=5000),
}

ACCENT = "#1F6FB4"
GREY = "#8C939B"
LIGHT_GREY = "#B0B6BD"
INK = "#1A1A1A"

styles = {
    "/search": dict(color=GREY, width=2),
    "/profile": dict(color=LIGHT_GREY, width=2, dash="dot"),
    "/checkout": dict(color=ACCENT, width=3),
}

fig = go.Figure()
for name, values in samples.items():
    ordered = np.sort(values)
    share = np.arange(1, ordered.size + 1) / ordered.size * 100
    fig.add_trace(go.Scatter(
        x=ordered,
        y=share,
        mode="lines",
        name=name,
        line=styles[name],
        hovertemplate="%{x:.0f} ms: %{y:.1f}% of requests took this long or less<extra>"
                      + name + "</extra>",
    ))
    # Direct label next to the 99th percentile of each curve. The legend is off.
    fig.add_annotation(
        x=float(np.percentile(values, 99)),
        y=99,
        text=name,
        showarrow=False,
        xanchor="right",
        xshift=-6,
        yanchor="bottom",
        font=dict(color=styles[name]["color"], size=13),
    )

fig.update_layout(
    title=dict(text="Response time by endpoint, sample data, 5,000 requests each",
               x=0, xanchor="left", font=dict(color=INK, size=18)),
    showlegend=False,
    xaxis=dict(
        title="Response time, ms (log scale)",
        type="log",
        tickvals=[50, 100, 200, 500, 1000],
        ticktext=["50", "100", "200", "500", "1,000"],
        showline=True,
        linecolor=INK,
        showgrid=False,
        ticks="outside",
    ),
    yaxis=dict(
        title="Requests at or below this time",
        range=[0, 100],
        ticksuffix="%",
        gridcolor="#E5E7EB",
    ),
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(l=70, r=40, t=80, b=110),
    width=860,
    height=480,
)
fig.add_annotation(
    x=0, y=-0.25, xref="paper", yref="paper",
    text="Source: simulated with a lognormal model in this script, not measured traffic.",
    showarrow=False, xanchor="left",
    font=dict(size=11, color="#5F6368"),
)

fig.write_html("latency_by_endpoint.html")
fig.show()
