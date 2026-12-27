# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Count near-duplicate images that fall on both sides of the train/test split.

Rebuilds the exact split of the training notebook (stratified 70/15/15, seed 42,
same file ordering) and compares every test image with every training/validation
image using a perceptual hash that is invariant to flips and 90-degree rotations.

Usage:
    python scripts/check_duplicates.py DATA_DIR [--max-dist 6]

DATA_DIR contains one sub-folder per class (as in the Mendeley/Kaggle download).
Needs: pandas, scikit-learn, Pillow, numpy, scipy.
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from scipy.fft import dct
from sklearn.model_selection import train_test_split

SEED, TEST_FRAC, VAL_FRAC = 42, 0.15, 0.15
EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")


def phash(img: Image.Image) -> np.ndarray:
    a = np.asarray(ImageOps.grayscale(img).resize((32, 32), Image.LANCZOS), dtype=np.float32)
    d = dct(dct(a, axis=0, norm="ortho"), axis=1, norm="ortho")[:8, :8]
    return (d > np.median(d)).ravel()


def hashes(path: str) -> list[np.ndarray]:
    img = Image.open(path).convert("RGB")
    variants = [img, ImageOps.mirror(img), ImageOps.flip(img)] + [img.rotate(a, expand=True) for a in (90, 180, 270)]
    return [phash(v) for v in variants]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--max-dist", type=int, default=6, help="Hamming distance (of 64 bits) counted as near-duplicate")
    args = ap.parse_args()

    classes = sorted(d for d in os.listdir(args.data_dir) if os.path.isdir(os.path.join(args.data_dir, d)))
    rows = [{"path": os.path.join(args.data_dir, c, f), "label": i}
            for i, c in enumerate(classes)
            for f in sorted(os.listdir(os.path.join(args.data_dir, c))) if f.lower().endswith(EXT)]
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    trval, test = train_test_split(df, test_size=TEST_FRAC, stratify=df["label"], random_state=SEED)

    train_h = np.stack([phash(Image.open(p).convert("RGB")) for p in trval["path"]])
    hits = []
    for _, r in test.iterrows():
        best = min(int(np.min((train_h != h).sum(1))) for h in hashes(r["path"]))
        if best <= args.max_dist:
            hits.append((r["path"], best, classes[r["label"]]))
    print(f"Test images: {len(test)}; with a near-duplicate (<= {args.max_dist}/64 bits) in train/val: {len(hits)}")
    for c in classes:
        print(f"  {c:20s} {sum(1 for h in hits if h[2] == c)}")
    pd.DataFrame(hits, columns=["test_image", "hamming", "class"]).to_csv("near_duplicates.csv", index=False)


if __name__ == "__main__":
    main()
