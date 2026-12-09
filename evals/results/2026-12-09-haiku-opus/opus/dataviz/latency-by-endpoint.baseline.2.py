import numpy as np
import plotly.graph_objects as go

rng = np.random.default_rng(42)

# Response times in milliseconds, drawn from log-normal distributions
# so each endpoint has a realistic long right tail.
endpoints = {
    "GET /users": rng.lognormal(mean=np.log(45), sigma=0.35, size=1000),
    "POST /orders": rng.lognormal(mean=np.log(120), sigma=0.45, size=1000),
    "GET /search": rng.lognormal(mean=np.log(220), sigma=0.6, size=1000),
}

colors = ["#1f77b4", "#ff7f0e", "#2ca02c"]

fig = go.Figure()

for (name, times), color in zip(endpoints.items(), colors):
    fig.add_trace(go.Violin(
        x=times,
        name=name,
        orientation="h",
        line_color=color,
        fillcolor=color,
        opacity=0.6,
        box_visible=True,
        meanline_visible=True,
        points=False,
        hoverinfo="x+name",
    ))

annotations = []
for name, times in endpoints.items():
    p50, p95, p99 = np.percentile(times, [50, 95, 99])
    annotations.append(dict(
        x=1.0, xref="paper", xanchor="left",
        y=name, yref="y",
        text=f"p50 {p50:.0f} · p95 {p95:.0f} · p99 {p99:.0f} ms",
        showarrow=False,
        font=dict(size=11, color="#444"),
    ))

fig.update_layout(
    title="Response time distribution by endpoint",
    xaxis_title="Response time (ms)",
    xaxis_type="log",
    yaxis_title="",
    showlegend=False,
    template="plotly_white",
    violingap=0.3,
    annotations=annotations,
    margin=dict(l=110, r=230, t=70, b=60),
    height=480,
)

fig.show()
