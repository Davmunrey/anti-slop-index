```python
import matplotlib.pyplot as plt

years = list(range(2005, 2025))

unemployment = [5.1, 4.6, 4.6, 5.8, 9.3, 9.6, 8.9, 8.1, 7.4, 6.2,
                5.3, 4.9, 4.4, 3.9, 3.7, 3.9, 4.0, 4.4, 3.9, 3.7]
inflation = [3.4, 3.2, 2.9, 3.8, -0.4, 1.6, 3.1, 2.1, 1.5, 3.0,
             1.7, 1.5, 0.8, 0.7, 2.1, 2.1, 1.9, 1.2, 4.7, 8.0]

fig, ax1 = plt.subplots(figsize=(11, 6))
ax2 = ax1.twinx()

line1, = ax1.plot(years, unemployment, color="#C44E52", marker="o", label="Unemployment rate (%)")
line2, = ax2.plot(years, inflation, color="#4C72B0", marker="s", label="Inflation rate (%)")

ax1.set_title("Unemployment and inflation, 2005-2024")
ax1.set_xlabel("Year")
ax1.set_ylabel("Unemployment rate (%)", color="#C44E52")
ax2.set_ylabel("Inflation rate (%)", color="#4C72B0")
ax1.grid(alpha=0.3)
ax1.legend(handles=[line1, line2], loc="upper right")
plt.tight_layout()
plt.show()
```
