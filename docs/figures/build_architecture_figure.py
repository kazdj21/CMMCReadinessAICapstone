"""Render Figure 1 for the Project 7 synthesis paper."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


OUT = Path(__file__).with_name("crai_architecture.png")


def box(ax, xy, width, height, label, color):
    x, y = xy
    ax.add_patch(FancyBboxPatch((x, y), width, height,
                                boxstyle="round,pad=0.015,rounding_size=0.08",
                                linewidth=1.1, edgecolor="#334155", facecolor=color))
    ax.text(x + width / 2, y + height / 2, label, ha="center", va="center",
            fontsize=7.5, color="#162335", linespacing=1.2)


def arrow(ax, start, end, label=None, rad=0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=11,
                                linewidth=1.15, color="#475569",
                                connectionstyle=f"arc3,rad={rad}"))
    if label:
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2
        ax.text(mx, my + 0.10, label, fontsize=7.4, ha="center", color="#334155")


fig, ax = plt.subplots(figsize=(7.2, 4.7), dpi=300)
fig.patch.set_facecolor("white")
ax.set_xlim(0, 10)
ax.set_ylim(0, 7)
ax.axis("off")

box(ax, (0.25, 5.8), 2.05, 0.75, "Human reviewer", "#DBEAFE")
box(ax, (3.7, 5.8), 2.55, 0.75, "Streamlit application\n(six pages)", "#DBEAFE")
box(ax, (3.7, 3.65), 2.55, 0.85, "Core services\nvalidation + workspace", "#E2E8F0")
box(ax, (7.65, 5.8), 2.05, 0.75, "Regulatory CSVs\n(read only)", "#DCFCE7")
box(ax, (7.65, 3.65), 2.05, 0.85, "Local JSON\nworkspace", "#DCFCE7")
box(ax, (0.25, 3.65), 2.05, 0.85, "Local ML\ncandidate ranking", "#FEF3C7")
box(ax, (0.25, 1.55), 2.05, 0.85, "Optional agent\ntool calling", "#FCE7F3")
box(ax, (3.7, 1.55), 2.55, 0.85, "Ten restricted tools\npending proposals", "#FCE7F3")
box(ax, (7.65, 1.55), 2.05, 0.85, "Analytics and\ndraft reports", "#EDE9FE")
box(ax, (0.25, 0.15), 2.05, 0.55, "External LLM\nOpenRouter", "#FEE2E2")

arrow(ax, (2.32, 6.18), (3.67, 6.18))
arrow(ax, (4.98, 5.76), (4.98, 4.53))
arrow(ax, (6.28, 4.20), (7.62, 6.00))
arrow(ax, (6.28, 4.00), (7.62, 4.00))
arrow(ax, (3.67, 6.00), (2.34, 4.25))
arrow(ax, (3.67, 5.95), (2.34, 2.02))
arrow(ax, (2.34, 1.98), (3.67, 1.98))
arrow(ax, (4.98, 2.44), (4.98, 3.61))
arrow(ax, (6.28, 1.98), (7.62, 1.98))
arrow(ax, (1.27, 1.51), (1.27, 0.74))
arrow(ax, (8.67, 3.61), (8.67, 2.44))

fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.08)
plt.close(fig)
print(OUT)
