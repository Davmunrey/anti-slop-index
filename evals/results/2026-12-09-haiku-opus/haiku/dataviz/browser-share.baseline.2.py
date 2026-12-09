import matplotlib.pyplot as plt

browsers = ["Chrome", "Safari", "Edge", "Firefox", "Opera"]
share = [65.2, 18.4, 5.3, 3.1, 2.0]

fig, ax = plt.subplots(figsize=(8, 8))
ax.pie(
    share,
    labels=browsers,
    autopct="%1.1f%%",
    startangle=90,
    counterclock=False,
    wedgeprops={"linewidth": 1, "edgecolor": "white"},
)
ax.set_title("Web browser market share")
ax.axis("equal")

plt.tight_layout()
plt.show()
