#!/usr/bin/env python3
"""
Generate a GitHub social-preview card (1280x640) → assets/social-preview.png.
Upload it under Settings > General > Social preview. Self-contained (matplotlib only);
the headline stats are the measured findings from the study.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)

BG = "#0d1117"       # GitHub dark
INK = "#e6edf3"      # primary text
MUTED = "#8b949e"    # secondary text
ACCENTS = ["#0072B2", "#009E73", "#E69F00"]  # Okabe-Ito (colorblind-safe)

TILES = [
    ("$0.001", "per 1,000 requests"),
    ("100%", "API Gateway  (Lambda $0)"),
    ("~2.5M", "break-even req / month"),
]

fig = plt.figure(figsize=(12.8, 6.4), dpi=100)
fig.patch.set_facecolor(BG)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

# top accent rule
ax.add_patch(plt.Rectangle((0.06, 0.90), 0.88, 0.012, color=ACCENTS[0], transform=ax.transAxes))

# title + subtitle
ax.text(0.06, 0.78, "serverless-ml-finops", color=INK, fontsize=46, fontweight="bold",
        family="monospace", va="center")
ax.text(0.06, 0.68, "A reproducible serverless MLOps + FinOps pipeline on AWS",
        color=INK, fontsize=22, va="center")
ax.text(0.06, 0.615, "Serve a model, measure what it actually costs, and find the break-even.",
        color=MUTED, fontsize=16, va="center")

# three stat tiles
tile_w, tile_h, gap = 0.265, 0.26, 0.025
total = tile_w * 3 + gap * 2
x0 = (1 - total) / 2
for i, (big, label) in enumerate(TILES):
    x = x0 + i * (tile_w + gap)
    ax.add_patch(FancyBboxPatch((x, 0.21), tile_w, tile_h,
                                boxstyle="round,pad=0.006,rounding_size=0.02",
                                facecolor="#161b22", edgecolor=ACCENTS[i], linewidth=2,
                                transform=ax.transAxes))
    cx = x + tile_w / 2
    ax.text(cx, 0.375, big, color=INK, fontsize=38, fontweight="bold", ha="center", va="center")
    ax.text(cx, 0.275, label, color=MUTED, fontsize=14.5, ha="center", va="center")

# footer stack line
ax.text(0.5, 0.10, "AWS Lambda  ·  API Gateway  ·  S3  ·  CloudWatch  ·  Terraform  ·  OIDC CI/CD  ·  Python",
        color=MUTED, fontsize=15, ha="center", va="center")

fig.savefig(OUT / "social-preview.png", facecolor=BG)
print(f"wrote {OUT / 'social-preview.png'}  (1280x640)")
