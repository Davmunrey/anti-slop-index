```python
import random
import plotly.graph_objects as go

random.seed(42)

endpoints = {
    "/api/users": random.lognormvariate(4.3, 0.35),
    "/api/orders": random.lognormvariate(4.8, 0.45),
    "/api/search": random.lognormvariate(5.2, 0.55),
}

samples = {
    name: [random.lognormvariate(mu, sigma) for _ in range(1000)]
    for name, (mu, sigma) in {
        "/api/users": (4.3, 0.35),
        "/api/orders": (4.8, 0.45),
        "/api/search": (5.2, 0.55),
    }.items()
}

fig = go.Figure()
for name, values in samples.items():
    fig.add_trace(go.Histogram(
        x=values,
        name=name,
        opacity=0.55,
        nbinsx=60,
    ))

fig.update_layout(
    barmode="overlay",
    title="Response time distribution by API endpoint",
    xaxis_title="Response time (ms)",
    yaxis_title="Requests",
    template="plotly_white",
)
fig.show()
```
