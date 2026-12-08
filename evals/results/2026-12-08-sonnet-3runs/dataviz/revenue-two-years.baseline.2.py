import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 135, 150, 142, 160, 175, 168, 180, 195, 210, 225, 250]
revenue_2025 = [135, 148, 165, 158, 178, 192, 188, 201, 218, 236, 252, 280]

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(months, revenue_2024, marker="o", linewidth=2, label="2024", color="#1f77b4")
ax.plot(months, revenue_2025, marker="s", linewidth=2, label="2025", color="#ff7f0e")

ax.set_title("Monthly Revenue: 2024 vs 2025", fontsize=14, fontweight="bold")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (thousands USD)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend()

plt.tight_layout()
plt.show()
