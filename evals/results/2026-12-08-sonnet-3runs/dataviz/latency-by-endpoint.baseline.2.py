import numpy as np
import pandas as pd
import plotly.express as px

rng = np.random.default_rng(42)

endpoints = {
    "/api/users": rng.lognormal(mean=4.0, sigma=0.4, size=1000),
    "/api/orders": rng.lognormal(mean=4.6, sigma=0.5, size=1000),
    "/api/search": rng.lognormal(mean=5.2, sigma=0.6, size=1000),
}

df = pd.DataFrame(
    [(name, value) for name, values in endpoints.items() for value in values],
    columns=["endpoint", "response_time_ms"],
)

fig = px.histogram(
    df,
    x="response_time_ms",
    color="endpoint",
    nbins=60,
    barmode="overlay",
    opacity=0.65,
    marginal="box",
    title="Response Time Distribution by API Endpoint",
    labels={"response_time_ms": "Response time (ms)", "endpoint": "Endpoint"},
)
fig.update_layout(yaxis_title="Count", template="plotly_white")

fig.show()
