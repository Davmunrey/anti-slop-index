"""Response times for three API endpoints.

Every timing here is generated sample data, not measured traffic. Replace
SAMPLES with real per-request timings in milliseconds before drawing conclusions.
Not run here: open the saved HTML and check for clipped or overlapping labels.
"""
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

INK = "#1a1a1a"
MUTED = "#5f5f5f"
GRID = "#e8e8e8"
BARS = "#4a6f99"
MARK = "#1a1a1a"    # 95th percentile on every panel
ACCENT = "#b8461b"  # the endpoint whose tail is longest against its median
OUTPUT = "latency_by_endpoint.html"

# One theme for every chart in this script.
pio.templates["report"] = go.layout.Template(layout=dict(
    font=dict(family="Helvetica, Arial, sans-serif", size=13, color=INK),
    paper_bgcolor="white",
    plot_bgcolor="white",
    showlegend=False,
    xaxis=dict(showgrid=False, zeroline=False, showline=True, linecolor="#9a9a9a",
               ticks="outside", tickcolor="#9a9a9a", tickfont=dict(color=MUTED)),
    yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, showline=False,
               tickfont=dict(color=MUTED)),
    hoverlabel=dict(bgcolor="white", font=dict(color=INK)),
))
pio.templates.default = "report"

# Sample data: simulated response times in milliseconds, seeded so runs match.
N = 5000
rng = np.random.default_rng(seed=7)


def simulated_ms(median_ms, spread, size):
    return rng.lognormal(mean=np.log(median_ms), sigma=spread, size=size)


SAMPLES = {
    "GET /users/{id}": simulated_ms(40, 0.35, N),
    "GET /search": simulated_ms(120, 0.50, N),
    "POST /orders": np.concatenate([
        simulated_ms(90, 0.30, int(N * 0.8)),
        simulated_ms(380, 0.35, N - int(N * 0.8)),
    ]),
}


def main():
    order = sorted(SAMPLES, key=lambda name: np.median(SAMPLES[name]))
    p50 = {name: np.percentile(SAMPLES[name], 50) for name in order}
    p95 = {name: np.percentile(SAMPLES[name], 95) for name in order}
    widest = max(order, key=lambda name: p95[name] / p50[name])

    # Shared log-spaced bins, 25 per decade, so every panel uses one scale.
    logs = {name: np.log10(SAMPLES[name]) for name in order}
    low = np.floor(min(v.min() for v in logs.values()) * 5) / 5
    high = np.ceil(max(v.max() for v in logs.values()) * 5) / 5
    edges = np.linspace(low, high, int(round((high - low) * 25)) + 1)
    centres = (edges[:-1] + edges[1:]) / 2
    bounds_ms = np.column_stack([10 ** edges[:-1], 10 ** edges[1:]])

    shares = {}
    for name in order:
        counts, _ = np.histogram(logs[name], bins=edges)
        shares[name] = counts / counts.sum() * 100
    peak = max(s.max() for s in shares.values())

    fig = make_subplots(
        rows=len(order), cols=1, shared_xaxes=True, vertical_spacing=0.1,
        subplot_titles=[f"<b>{name}</b>  ·  median {p50[name]:,.0f} ms" for name in order],
    )
    for heading in fig.layout.annotations:
        heading.update(x=0, xanchor="left", font=dict(size=13, color=INK))

    for row, name in enumerate(order, start=1):
        fig.add_trace(go.Bar(
            x=centres, y=shares[name], width=np.diff(edges),
            marker=dict(color=BARS, line=dict(width=0)),
            customdata=bounds_ms,
            hovertemplate=(name + "<br>%{customdata[0]:,.0f}–%{customdata[1]:,.0f} ms: "
                           "%{y:.1f}% of requests<extra></extra>"),
        ), row=row, col=1)

        colour = ACCENT if name == widest else MARK
        x = float(np.log10(p95[name]))
        label = f"p95 {p95[name]:,.0f} ms"
        if name == widest:
            label += f"<br>{p95[name] / p50[name]:.1f}× its median, the longest tail"
        left_side = x > (low + high) / 2
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=peak * 1.05,
                      line=dict(color=colour, width=1.5, dash="dot"), row=row, col=1)
        fig.add_annotation(x=x, y=peak * 1.05, text=label, showarrow=False,
                           xanchor="right" if left_side else "left",
                           xshift=-6 if left_side else 6, yanchor="top",
                           align="right" if left_side else "left",
                           font=dict(size=12, color=colour), row=row, col=1)

    ticks = [t for t in (5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)
             if low <= np.log10(t) <= high]
    fig.update_xaxes(range=[low, high], tickvals=[float(np.log10(t)) for t in ticks],
                     ticktext=[f"{t:,}" for t in ticks])
    fig.update_xaxes(title_text="Response time, ms (log scale)", row=len(order), col=1)
    fig.update_yaxes(range=[0, peak * 1.15], ticksuffix="%", nticks=4)
    fig.update_yaxes(title_text="Share of requests", row=(len(order) + 1) // 2, col=1)

    fig.update_layout(
        width=900, height=680,
        margin=dict(l=90, r=40, t=120, b=110),
        title=dict(
            text=("<b>API response times by endpoint</b><br>"
                  f"<span style='font-size:13px;color:{MUTED}'>"
                  f"Sample data: {N:,} simulated requests per endpoint</span>"),
            x=0, xref="paper", xanchor="left", y=0.96, yanchor="top",
        ),
    )
    fig.add_annotation(
        xref="paper", yref="paper", x=0, y=-0.2, xanchor="left", yanchor="top",
        showarrow=False, font=dict(size=11, color=MUTED),
        text="Source: lognormal sample data generated in this script (seed 7), not measured traffic.",
    )

    fig.write_html(OUTPUT, include_plotlyjs="cdn")
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
