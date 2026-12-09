```python
import matplotlib.pyplot as plt

browsers = ["Chrome", "Safari", "Edge", "Firefox", "Other"]
market_share = [64.5, 18.9, 5.2, 3.4, 8.0]  # percent of page views

fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(browsers, market_share, color="#4C72B0")
ax.bar_label(bars, fmt="%.1f%%", padding=3)
ax.set_title("Web browser market share")
ax.set_ylabel("Share of page views (%)")
ax.set_ylim(0, max(market_share) * 1.15)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.show()
```
