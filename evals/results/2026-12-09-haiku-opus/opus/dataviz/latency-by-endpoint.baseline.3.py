import numpy as np
import plotly.graph_objects as go

rng = np.random.default_rng(42)
n = 2000

# Response times in milliseconds, drawn from log-normal distributions
endpoints = {
    "GET /users": rng.lognormal(mean=np.log(80), sigma=0.35, size=n),
    "POST /orders": rng.lognormal(mean=np.log(220), sigma=0.45, size=n),
    "GET /search": rng.lognormal(mean=np.log(150), sigma=0.75, size=n),
}

colors = ["#4c78a8", "#f58518", "#54a24b"]

fig = go.Figure()

for (name, times), color in zip(endpoints.items(), colors):
    p50, p95, p99 = np.percentile(times, [50, 95, 99])
    label = f"{name}<br><sub>p50 {p50:.0f} ms · p95 {p95:.0f} ms · p99 {p99:.0f} ms</sub>"
    fig.add_trace(go.Box(
        y=times,
        name=label,
        marker_color=color,
        boxpoints="outliers",
        marker=dict(size=3, opacity=0.4),
        line=dict(width=1.5),
        hoverinfo="y",
    ))

fig.update_layout(
    title="Response time distribution by API endpoint",
    yaxis=dict(title="Response time (ms, log scale)", type="log"),
    template="plotly_white",
    showlegend=False,
    height=550,
)

fig.show()
