import numpy as np
import pandas as pd
import plotly.express as px

rng = np.random.default_rng(42)
n = 1000

data = pd.concat([
    pd.DataFrame({
        "endpoint": "/api/users",
        "response_time_ms": rng.lognormal(mean=4.0, sigma=0.4, size=n),
    }),
    pd.DataFrame({
        "endpoint": "/api/orders",
        "response_time_ms": rng.lognormal(mean=4.6, sigma=0.5, size=n),
    }),
    pd.DataFrame({
        "endpoint": "/api/search",
        "response_time_ms": rng.lognormal(mean=5.2, sigma=0.6, size=n),
    }),
], ignore_index=True)

fig = px.histogram(
    data,
    x="response_time_ms",
    color="endpoint",
    nbins=60,
    barmode="overlay",
    opacity=0.6,
    marginal="box",
    title="Response Time Distribution by API Endpoint",
    labels={"response_time_ms": "Response time (ms)", "count": "Requests"},
)
fig.update_layout(yaxis_title="Requests", legend_title_text="Endpoint")

fig.show()
