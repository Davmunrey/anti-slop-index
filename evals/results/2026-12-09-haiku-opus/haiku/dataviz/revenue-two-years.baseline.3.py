```python
import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 135, 150, 142, 160, 171, 165, 158, 174, 180, 192, 210]
revenue_2025 = [131, 148, 162, 158, 175, 190, 184, 179, 196, 205, 218, 240]

fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(months, revenue_2024, marker="o", label="2024")
ax.plot(months, revenue_2025, marker="o", label="2025")
ax.set_title("Monthly revenue: 2024 vs 2025")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (thousands)")
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.show()
```
