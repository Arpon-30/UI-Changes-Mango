# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Evaluate the two-stage mango gate of analyze().

Reports the false-rejection rate (FRR) on mango images and the false-acceptance
rate (FAR) on non-mango images, for the CLIP gate alone and for the full gate
(CLIP >= 0.50, then reject if CLIP < 0.80 and AA-ENet < 0.60).

Usage:
    python scripts/evaluate_gate.py --mango DIR [DIR ...] --non-mango DIR [DIR ...] [--out gate.csv]

Every image file found (recursively) under a --mango folder counts as a mango
image, under a --non-mango folder as a non-mango image. Use the 525-image test
split for --mango (and, if available, phone photos), and e.g. other fruits,
mango leaves and unrelated objects for --non-mango.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def _images(dirs):
    for d in dirs:
        for p in sorted(Path(d).rglob("*")):
            if p.suffix.lower() in EXT:
                yield p


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mango", nargs="+", required=True)
    ap.add_argument("--non-mango", nargs="+", required=True)
    ap.add_argument("--out", default="gate_results.csv")
    args = ap.parse_args()

    from PIL import Image
    from mango_disease_ai import inference as inf

    rows = []
    for label, dirs in (("mango", args.mango), ("non_mango", args.non_mango)):
        for p in _images(dirs):
            img = Image.open(p).convert("RGB")
            clip_ok, clip_conf = inf.is_mango(img)
            model_conf = inf.classify_image(img)["confidence"] if clip_ok else None
            full_ok = clip_ok and not (model_conf < inf.UNSURE_MODEL_CONFIDENCE
                                       and clip_conf < inf.UNSURE_MANGO_CONFIDENCE)
            rows.append({"file": str(p), "group": label, "clip_conf": clip_conf,
                         "model_conf": model_conf, "clip_accept": clip_ok, "full_accept": full_ok,
                         "parent": p.parent.name})

    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    def rate(group, key, accept):
        sel = [r for r in rows if r["group"] == group]
        n = sum(1 for r in sel if r[key] is accept)
        return n, len(sel)

    for key, name in (("clip_accept", "CLIP gate only"), ("full_accept", "Full two-stage gate")):
        fr, nm = rate("mango", key, False)
        fa, nn = rate("non_mango", key, True)
        print(f"{name:22s} FRR = {fr}/{nm} ({100*fr/max(nm,1):.1f}%)   FAR = {fa}/{nn} ({100*fa/max(nn,1):.1f}%)")
    # per-folder breakdown (e.g. per disease class or per non-mango category)
    for group in ("mango", "non_mango"):
        for parent in sorted({r["parent"] for r in rows if r["group"] == group}):
            sel = [r for r in rows if r["group"] == group and r["parent"] == parent]
            acc = sum(r["full_accept"] for r in sel)
            print(f"  {group:9s} {parent:25s} accepted {acc}/{len(sel)}")


if __name__ == "__main__":
    main()
