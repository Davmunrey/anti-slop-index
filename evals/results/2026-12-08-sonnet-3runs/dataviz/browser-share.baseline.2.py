import matplotlib.pyplot as plt

browsers = ["Chrome", "Safari", "Edge", "Firefox", "Opera"]
share = [65.0, 18.5, 5.5, 3.0, 2.5]
colors = ["#4285F4", "#34A853", "#0078D7", "#FF7139", "#CC0F16"]

fig, ax = plt.subplots(figsize=(8, 8))

ax.pie(
    share,
    labels=browsers,
    colors=colors,
    autopct="%1.1f%%",
    startangle=90,
    wedgeprops={"edgecolor": "white"},
)
ax.set_title("Web Browser Market Share", fontsize=14, fontweight="bold")
ax.axis("equal")

plt.tight_layout()
plt.show()
