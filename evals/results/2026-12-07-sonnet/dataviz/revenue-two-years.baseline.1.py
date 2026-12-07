import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 125, 132, 138, 145, 150, 148, 155, 160, 172, 185, 210]
revenue_2025 = [135, 140, 150, 158, 165, 172, 170, 180, 188, 200, 218, 245]

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(months, revenue_2024, marker="o", linewidth=2, label="2024")
ax.plot(months, revenue_2025, marker="s", linewidth=2, label="2025")

ax.set_title("Monthly Revenue: 2024 vs 2025", fontsize=14)
ax.set_xlabel("Month")
ax.set_ylabel("Revenue ($ thousands)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend()

plt.tight_layout()
plt.show()
