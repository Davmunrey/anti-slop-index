import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Sample data, generated here. Not measurements from a real service.
rng = np.random.default_rng(7)
N = 5000
samples = {
    "GET /search": rng.lognormal(mean=np.log(120), sigma=0.45, size=N),
    "POST /orders": rng.lognormal(mean=np.log(220), sigma=0.35, size=N),
    "GET /reports": rng.lognormal(mean=np.log(380), sigma=0.60, size=N),
}

GREY = "#9aa0a8"
ACCENT = "#c2410c"
INK = "#1f2933"
highlight = "GET /reports"  # the slowest tail, the point of the chart

names = list(samples)
fig = make_subplots(
    rows=len(names), cols=1, shared_xaxes=True,
    vertical_spacing=0.07, subplot_titles=names,
)

# Shared bins so the three panels compare directly.
x_max = 1500
bins = dict(start=0, end=x_max, size=25)

for i, name in enumerate(names, start=1):
    data = np.clip(samples[name], 0, x_max)
    p50, p95 = np.percentile(samples[name], [50, 95])
    color = ACCENT if name == highlight else GREY
    fig.add_trace(
        go.Histogram(x=data, xbins=bins, marker_color=color, histnorm="percent",
                     showlegend=False),
        row=i, col=1,
    )
    fig.add_vline(x=p95, line_dash="dot", line_color=INK, line_width=1, row=i, col=1)
    fig.add_annotation(
        x=p95, xref=f"x{i if i > 1 else ''}", yref=f"y{i if i > 1 else ''} domain",
        y=0.92, text=f"p95 {p95:.0f} ms (median {p50:.0f})",
        showarrow=False, xanchor="left", xshift=6,
        font=dict(size=11, color=INK),
    )

fig.update_xaxes(range=[0, x_max], showgrid=False, linecolor="#b8bcc2")
fig.update_xaxes(title_text="Response time, ms", row=len(names), col=1)
fig.update_yaxes(showgrid=True, gridcolor="#e6e8eb", zeroline=False,
                 title_text="% of requests")

fig.update_layout(
    template="simple_white",
    width=900, height=720,
    bargap=0.05,
    font=dict(family="Helvetica, Arial, sans-serif", color=INK, size=12),
    title=dict(
        text="Report requests have a long slow tail; search and orders stay under about 400 ms at p95"
             "<br><sup>Response-time distribution per endpoint, 5,000 simulated requests each. "
             "Source: sample data generated in this script.</sup>",
        x=0.02, xanchor="left", font=dict(size=16),
    ),
    margin=dict(t=110, l=70, r=30, b=60),
    plot_bgcolor="white",
)
# Panel titles act as direct labels, left aligned.
for ann in fig.layout.annotations[:len(names)]:
    ann.update(x=0.0, xanchor="left", font=dict(size=13, color=INK))

fig.show()
