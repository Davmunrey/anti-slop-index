import numpy as np
import plotly.graph_objects as go

rng = np.random.default_rng(7)
n = 2000

# Sample response times in milliseconds (log-normal, with a slow tail on search)
endpoints = {
    "GET /users/{id}": rng.lognormal(mean=np.log(40), sigma=0.35, size=n),
    "POST /orders": rng.lognormal(mean=np.log(130), sigma=0.45, size=n),
    "GET /search": np.concatenate([
        rng.lognormal(mean=np.log(210), sigma=0.55, size=n - 60),
        rng.uniform(1200, 3000, size=60),  # occasional cache misses / slow queries
    ]),
}

colors = ["#4c78a8", "#f58518", "#54a24b"]

fig = go.Figure()

for (name, times), color in zip(endpoints.items(), colors):
    p50, p95, p99 = np.percentile(times, [50, 95, 99])
    label = (
        f"<b>{name}</b><br>"
        f"<span style='font-size:11px'>p50 {p50:.0f} · p95 {p95:.0f} · p99 {p99:.0f} ms</span>"
    )
    # Plot log10 of the times so the density is estimated on the log scale
    fig.add_trace(go.Violin(
        x=[label] * len(times),
        y=np.log10(times),
        name=name,
        line_color=color,
        fillcolor=color,
        opacity=0.6,
        box_visible=True,
        box_fillcolor="white",
        points=False,
        spanmode="hard",
        hoverinfo="skip",
    ))

tick_ms = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000]

fig.update_yaxes(
    title_text="Response time (ms, log scale)",
    tickvals=[float(np.log10(t)) for t in tick_ms],
    ticktext=[f"{t:,}" for t in tick_ms],
    gridcolor="#e5e5e5",
    zeroline=False,
)
fig.update_xaxes(title_text=None)

fig.update_layout(
    title=dict(
        text="API response time distribution by endpoint"
             f"<br><sup>Sample of {n:,} requests per endpoint</sup>",
        x=0.02,
    ),
    template="plotly_white",
    showlegend=False,
    violingap=0.25,
    height=560,
)

fig.show()
