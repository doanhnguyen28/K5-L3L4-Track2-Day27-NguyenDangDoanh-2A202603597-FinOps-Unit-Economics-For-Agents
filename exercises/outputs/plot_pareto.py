"""Vẽ pareto.csv (bài 3): cost per resolved vs resolution rate. Chạy từ thư mục exercises/."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("pareto.csv", encoding="utf-8")))
x = [float(r["cost_per_resolved"]) * 1000 for r in rows]   # $ per 1k resolved
y = [float(r["resolution_rate"]) * 100 for r in rows]
th = [r["threshold"] for r in rows]
BASE_X, BASE_Y = 0.00819 * 1000, 98.3

fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=150)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.grid(color="#eeeeee", linewidth=0.8)
ax.set_axisbelow(True)
ax.axhline(90, color="#999999", linewidth=1, linestyle="--")
ax.text(8.9, 89.3, "eval gate 90%", color="#666666", fontsize=8, ha="right", va="top")
ax.plot(x, y, color="#257de0", linewidth=2, marker="o", markersize=6,
        markeredgecolor="white", markeredgewidth=1.5, zorder=3)
ax.plot([BASE_X], [BASE_Y], marker="s", markersize=8, color="#191919", zorder=4)
ax.annotate("100% Sonnet (baseline)", (BASE_X, BASE_Y), xytext=(-8, -14),
            textcoords="offset points", ha="right", fontsize=8, color="#191919")
i = th.index("0.6")
ax.annotate("ngưỡng 0.6 (chọn)\n$1.99 / 1k resolved", (x[i], y[i]), xytext=(22, -48),
            textcoords="offset points", fontsize=8, color="#191919",
            arrowprops=dict(arrowstyle="-", color="#666666", linewidth=0.8))
for xi, yi, t in zip(x, y, th):
    if t in ("0.0", "0.4", "0.8", "1.0"):
        ax.annotate(f"th={t}", (xi, yi), xytext=(4, 5), textcoords="offset points",
                    fontsize=7, color="#666666")
ax.set_xlabel("Cost per resolved ticket (USD / 1.000 ticket resolved)", fontsize=9, color="#191919")
ax.set_ylabel("Resolution rate (%)", fontsize=9, color="#191919")
ax.tick_params(colors="#666666", labelsize=8)
ax.set_title("Cascade Haiku → Sonnet: cost vs resolution theo ngưỡng confidence",
             fontsize=10, color="#191919", loc="left")
fig.text(0.01, 0.01, "Tập eval giả lập 1.000 ticket (seed 42), human_cost = 0", fontsize=7, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("outputs/pareto.png")
print("saved outputs/pareto.png")
