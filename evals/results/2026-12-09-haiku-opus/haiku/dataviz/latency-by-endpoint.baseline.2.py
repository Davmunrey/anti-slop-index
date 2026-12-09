import numpy as np
import plotly.graph_objects as go

rng = np.random.default_rng(42)

endpoints = {
    "/api/users": rng.lognormal(mean=4.2, sigma=0.35, size=2000),
    "/api/orders": rng.lognormal(mean=4.6, sigma=0.45, size=2000),
    "/api/search": rng.lognormal(mean=5.0, sigma=0.55, size=2000),
}

fig = go.Figure()
for name, times_ms in endpoints.items():
    fig.add_trace(go.Histogram(
        x=times_ms,
        name=name,
        nbinsx=60,
        opacity=0.6,
    ))

fig.update_layout(
    title="Response time distribution by API endpoint",
    xaxis_title="Response time (ms)",
    yaxis_title="Number of requests",
    barmode="overlay",
    template="plotly_white",
    legend_title_text="Endpoint",
)

fig.show()
