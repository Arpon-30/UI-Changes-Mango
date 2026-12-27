# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Draw Figure 2 of the paper: the architecture of AA-ENet.

Every number in the figure is taken from the model itself: the per-block parameter
counts are computed from mango_disease_ai/AA-ENet_proposed.pt at run time, and the
script stops if they do not add up to the total.

Usage:
    python docs/build_aaenet_figure.py            # writes docs/aaenet_architecture.png and .pdf
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image

from mango_disease_ai.model import load_model

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "aaenet_architecture"

# ── parameter counts from the shipped weights ────────────────────────────────
model = load_model()
count = {}
for name, p in model.named_parameters():
    count[name.split(".")[0]] = count.get(name.split(".")[0], 0) + p.numel()
TOTAL = sum(count.values())
TOKENS = count["cls"] + count["pos"]
assert TOTAL == 4_572_733, TOTAL


def n(v: int) -> str:
    return f"{v:,} parameters"


# ── style ────────────────────────────────────────────────────────────────────
plt.rcParams.update({"font.family": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 7.5})
INK, GREY = "#1F2933", "#5B6670"
STEM = ("#EEF3EA", "#5E7F55")        # backbone path: soft green
ATTN = ("#FBF0DF", "#B9822F")        # attention blocks (CBAM, Transformer): soft amber
POOL = ("#EEF1F6", "#5C7391")        # pooling branch: soft blue-grey
HEAD = ("#F3EEF6", "#7A5E8C")        # classifier: soft violet

W, H = 7.1, 2.75                     # inches, drawn at print size
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def box(x, y, w, h, colours, title, lines, params=None, dashed=False):
    face, edge = colours
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=face, ec=edge, lw=0.9, ls="--" if dashed else "-"))
    top = y + h - 0.13
    ax.text(x + w / 2, top, title, ha="center", va="top", fontsize=8, fontweight="bold", color=INK)
    ax.text(x + w / 2, top - 0.2, "\n".join(lines), ha="center", va="top", fontsize=7, color=INK, linespacing=1.35)
    if params is not None:
        ax.text(x + w / 2, y + 0.08, n(params), ha="center", va="bottom", fontsize=6.5, color=GREY, style="italic")
    return x, y, w, h


def arrow(p, q, label=None, label_dy=0.07, connection="arc3"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, lw=0.9, color=INK,
                                 shrinkA=0, shrinkB=0, connectionstyle=connection))
    if label:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + label_dy, label, ha="center", va="bottom",
                fontsize=6.5, color=GREY)


# geometry: main row
ym, hm = 0.72, 1.32                  # main-row boxes: bottom, height
cy = ym + hm / 2                     # centre line

# input photo
photo = Image.open(ROOT / "examples" / "sample_mango.jpg").convert("RGB")
side = min(photo.size)
photo = photo.crop(((photo.width - side) // 2, (photo.height - side) // 2,
                    (photo.width + side) // 2, (photo.height + side) // 2)).resize((300, 300))
px, pw = 0.08, 0.66
ax.imshow(photo, extent=(px, px + pw, cy - pw / 2, cy + pw / 2), zorder=2)
ax.add_patch(FancyBboxPatch((px, cy - pw / 2), pw, pw, boxstyle="square,pad=0", fc="none", ec=GREY, lw=0.6, zorder=3))
ax.text(px + pw / 2, cy - pw / 2 - 0.05, "Fruit photo\n224 × 224 × 3", ha="center", va="top", fontsize=7, color=INK)

b1 = box(0.96, ym, 1.0, hm, STEM, "EfficientNet-B0", ["pretrained on", "ImageNet", "", "out: 7 × 7 × 1280"], count["backbone"])
b2 = box(2.14, ym, 0.9, hm, STEM, "1 × 1 conv", ["+ batch norm", "+ ReLU", "", "out: 7 × 7 × 192"], count["reduce"])
b3 = box(3.22, ym, 0.96, hm, ATTN, "CBAM", ["channel attention", "(ratio 8)", "spatial attention", "(7 × 7 kernel)"], count["cbam"])

# two branches after CBAM
bx, bw = 4.42, 1.32
t = box(bx, 1.36, bw, 1.16, ATTN, "Transformer encoder",
        ["49 tokens + [CLS] token,", "positional embeddings;", "1 layer, 4 heads, FFN 384", "out: [CLS] 192-d"], count["transformer"] + TOKENS)
g = box(bx, 0.36, bw, 0.72, POOL, "Global average pooling", ["over the 7 × 7 map", "out: 192-d"])

# classifier
hx, hw = 5.98, 1.06
hd = box(hx, ym, hw, hm, HEAD, "Classifier", ["concatenate", "[CLS ; GAP], 384-d", "dropout 0.28", "linear → 7 classes"], count["head"])

# arrows along the main row
arrow((px + pw + 0.02, cy), (b1[0], cy))
arrow((b1[0] + b1[2], cy), (b2[0], cy))
arrow((b2[0] + b2[2], cy), (b3[0], cy))
# fork from CBAM to both branches (elbow), and merge into the classifier
cx = b3[0] + b3[2]
for ty in (t[1] + t[3] / 2, g[1] + g[3] / 2):
    ax.plot([cx, cx + 0.12, cx + 0.12], [cy, cy, ty], color=INK, lw=0.9, solid_capstyle="butt")
    arrow((cx + 0.12, ty), (bx, ty))
for ty in (t[1] + t[3] / 2, g[1] + g[3] / 2):
    ax.plot([bx + bw, hx - 0.12, hx - 0.12], [ty, ty, cy], color=INK, lw=0.9)
arrow((hx - 0.12, cy), (hx, cy))

# Grad-CAM++ target layer
gx = b3[0] + b3[2] / 2
ax.add_patch(FancyArrowPatch((gx, 2.48), (gx, ym + hm + 0.02), arrowstyle="-|>", mutation_scale=7,
                             lw=0.8, color=ATTN[1], ls=(0, (3, 2))))
ax.text(gx, 2.52, "Grad-CAM++ is computed\non the CBAM output", ha="center", va="bottom", fontsize=6.5,
        color=ATTN[1], linespacing=1.25)

# footnote
ax.text(0.08, 0.1, f"Total: {TOTAL:,} trainable parameters; numbers in italics are per block "
        "(the Transformer figure includes the [CLS] token and positional embeddings).",
        fontsize=6.5, color=GREY, ha="left", va="bottom")

fig.savefig(OUT.with_suffix(".png"), dpi=600)
fig.savefig(OUT.with_suffix(".pdf"))
print("written:", OUT.with_suffix(".png"), OUT.with_suffix(".pdf"))
print({k: f"{v:,}" for k, v in count.items()}, "total", f"{TOTAL:,}")
