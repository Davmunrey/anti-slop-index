import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 125, 138, 142, 150, 158, 162, 170, 175, 181, 190, 205]
revenue_2025 = [132, 140, 145, 153, 161, 170, 178, 184, 190, 199, 210, 226]

fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(months, revenue_2024, marker="o", linewidth=2, label="2024")
ax.plot(months, revenue_2025, marker="o", linewidth=2, label="2025")

ax.set_title("Monthly revenue: 2024 vs 2025")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (thousands)")
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.legend()

plt.tight_layout()
plt.show()
