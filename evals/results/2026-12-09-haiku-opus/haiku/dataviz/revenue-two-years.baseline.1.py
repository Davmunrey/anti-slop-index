import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 125, 138, 142, 150, 158, 165, 160, 172, 180, 195, 210]
revenue_2025 = [130, 138, 145, 155, 163, 170, 178, 183, 190, 201, 215, 232]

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
