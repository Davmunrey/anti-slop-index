import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

revenue_2024 = [120, 115, 130, 142, 150, 148, 155, 160, 158, 170, 185, 210]
revenue_2025 = [135, 128, 145, 158, 168, 172, 180, 186, 183, 197, 215, 245]

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(months, revenue_2024, marker="o", linewidth=2, label="2024", color="#1f77b4")
ax.plot(months, revenue_2025, marker="s", linewidth=2, label="2025", color="#ff7f0e")

ax.set_title("Monthly Revenue: 2024 vs 2025", fontsize=14, fontweight="bold")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue ($ thousands)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend()

plt.tight_layout()
plt.show()
