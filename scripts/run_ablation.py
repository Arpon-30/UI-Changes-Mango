# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Ablation study of AA-ENet (Section 12 of notebooks/AA-ENet_training.ipynb), standalone.

Rebuilds exactly the notebook's split (sorted files per class, shuffle with seed 42,
stratified 70/15/15) and trains five variants for 8 epochs each with the notebook's
recipe (AdamW lr 2.49e-4, wd 7.97e-5, dropout 0.276633, cosine schedule, label
smoothing 0.1, batch 32, AMP, early stopping on validation loss with patience 3):

    Backbone only | + CBAM | + Transformer | Full AA-ENet | Full AA-ENet without augmentation

Usage (Kaggle GPU, about 1.5-2.5 h on a T4; the full notebook is not needed):
    python scripts/run_ablation.py --data-dir "/kaggle/input/.../Amrapali Mango Diseases Dataset"
    python scripts/run_ablation.py --data-dir DATA --fast      # 2-epoch smoke test

Writes ablation.csv and prints a Markdown table to paste into Table 5.
"""
from __future__ import annotations

import argparse
import copy
import os
import random

import numpy as np
import pandas as pd
import timm
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

SEED, IMG, BS = 42, 224, 32
LR, WD, DROPOUT = 2.49e-4, 7.97e-5, 0.276633
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")


class CBAM(nn.Module):
    def __init__(self, ch, r=8):
        super().__init__()
        self.mlp = nn.Sequential(nn.Linear(ch, ch // r), nn.ReLU(inplace=True), nn.Linear(ch // r, ch))
        self.conv = nn.Conv2d(2, 1, 7, padding=3, bias=False)

    def forward(self, x):
        b, c, _, _ = x.shape
        ca = torch.sigmoid(self.mlp(F.adaptive_avg_pool2d(x, 1).view(b, c))
                           + self.mlp(F.adaptive_max_pool2d(x, 1).view(b, c))).view(b, c, 1, 1)
        x = x * ca
        sa = torch.sigmoid(self.conv(torch.cat([x.mean(1, keepdim=True), x.max(1, keepdim=True)[0]], 1)))
        return x * sa


class AAENet(nn.Module):
    """Identical to the notebook / package model, with switches for the ablation."""

    def __init__(self, num_classes, dropout=DROPOUT, embed=192, use_cbam=True, use_transformer=True,
                 allow_random_init=False):
        super().__init__()
        try:
            self.backbone = timm.create_model("efficientnet_b0", pretrained=True, num_classes=0, global_pool="")
        except Exception as exc:
            if not allow_random_init:  # results without ImageNet weights would not match the paper
                raise SystemExit(f"ImageNet weights could not be downloaded ({exc}). Turn Internet ON in Kaggle.")
            print(f"[warn] pretrained weights unavailable ({exc}); using random init (smoke test only)")
            self.backbone = timm.create_model("efficientnet_b0", pretrained=False, num_classes=0, global_pool="")
        self.reduce = nn.Sequential(nn.Conv2d(self.backbone.num_features, embed, 1, bias=False),
                                    nn.BatchNorm2d(embed), nn.ReLU(inplace=True))
        self.cbam = CBAM(embed) if use_cbam else nn.Identity()
        self.use_transformer = use_transformer
        if use_transformer:
            self.cls = nn.Parameter(torch.zeros(1, 1, embed))
            self.pos = nn.Parameter(torch.zeros(1, 50, embed))
            enc = nn.TransformerEncoderLayer(d_model=embed, nhead=4, dim_feedforward=embed * 2,
                                             dropout=dropout, batch_first=True, activation="gelu")
            self.transformer = nn.TransformerEncoder(enc, num_layers=1)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(embed * 2 if use_transformer else embed, num_classes)

    def forward(self, x):
        x = self.cbam(self.reduce(self.backbone(x)))
        gap = F.adaptive_avg_pool2d(x, 1).flatten(1)
        if self.use_transformer:
            tok = x.flatten(2).transpose(1, 2)
            tok = torch.cat([self.cls.expand(x.size(0), -1, -1), tok], 1) + self.pos[:, :tok.size(1) + 1]
            gap = torch.cat([gap, self.transformer(tok)[:, 0]], 1)
        return self.head(self.drop(gap))


class ImgDS(Dataset):
    def __init__(self, frame, tf):
        self.f, self.tf = frame.reset_index(drop=True), tf

    def __len__(self):
        return len(self.f)

    def __getitem__(self, i):
        r = self.f.iloc[i]
        return self.tf(Image.open(r["path"]).convert("RGB")), int(r["label"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--patience", type=int, default=3)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--fast", action="store_true", help="2 epochs, 40 images per class (smoke test only)")
    ap.add_argument("--out", default="ablation.csv")
    a = ap.parse_args()
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED); torch.cuda.manual_seed_all(SEED)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    epochs = 2 if a.fast else a.epochs

    classes = sorted(d for d in os.listdir(a.data_dir) if os.path.isdir(os.path.join(a.data_dir, d)))
    rows = []
    for i, c in enumerate(classes):
        files = sorted(f for f in os.listdir(os.path.join(a.data_dir, c)) if f.lower().endswith(EXT))
        files = files[:40] if a.fast else files
        rows += [{"path": os.path.join(a.data_dir, c, f), "label": i} for f in files]
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    trval, test = train_test_split(df, test_size=0.15, stratify=df["label"], random_state=SEED)
    train, val = train_test_split(trval, test_size=0.15 / 0.85, stratify=trval["label"], random_state=SEED)
    print(f"classes={classes}\ntrain={len(train)} val={len(val)} test={len(test)} device={dev}")

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(IMG, scale=(0.75, 1.0)), transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(), transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10),
        transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    eval_tf = transforms.Compose([transforms.Resize((IMG, IMG)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])

    def loaders(aug):
        kw = dict(batch_size=BS, num_workers=a.workers, pin_memory=(dev == "cuda"))
        return (DataLoader(ImgDS(train, train_tf if aug else eval_tf), shuffle=True, drop_last=True, **kw),
                DataLoader(ImgDS(val, eval_tf), shuffle=False, **kw),
                DataLoader(ImgDS(test, eval_tf), shuffle=False, **kw))

    def run(model, tl, vl):
        model.to(dev)
        crit = nn.CrossEntropyLoss(label_smoothing=0.1)
        opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WD)
        sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
        scaler = torch.cuda.amp.GradScaler(enabled=(dev == "cuda"))
        best, state, wait = float("inf"), None, 0
        for ep in range(epochs):
            model.train()
            for xb, yb in tl:
                xb, yb = xb.to(dev), yb.to(dev)
                opt.zero_grad()
                with torch.cuda.amp.autocast(enabled=(dev == "cuda")):
                    loss = crit(model(xb), yb)
                scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
            model.eval(); vloss = n = 0
            with torch.no_grad():
                for xb, yb in vl:
                    xb, yb = xb.to(dev), yb.to(dev)
                    vloss += crit(model(xb), yb).item() * len(yb); n += len(yb)
            sch.step()
            if vloss / n < best - 1e-4:
                best, state, wait = vloss / n, copy.deepcopy(model.state_dict()), 0
            else:
                wait += 1
                if wait >= a.patience:
                    break
        model.load_state_dict(state)
        return model

    @torch.no_grad()
    def evaluate(model, te):
        model.eval(); ys, ps = [], []
        for xb, yb in te:
            ps += model(xb.to(dev)).argmax(1).cpu().tolist(); ys += yb.tolist()
        _, _, f1, _ = precision_recall_fscore_support(ys, ps, average="macro", zero_division=0)
        return accuracy_score(ys, ps), f1

    configs = [("Backbone only", dict(use_cbam=False, use_transformer=False), True),
               ("+ CBAM", dict(use_cbam=True, use_transformer=False), True),
               ("+ Transformer", dict(use_cbam=False, use_transformer=True), True),
               ("Full AA-ENet", dict(use_cbam=True, use_transformer=True), True),
               ("Full AA-ENet, no augmentation", dict(use_cbam=True, use_transformer=True), False)]
    out = []
    for name, kw, aug in configs:
        tl, vl, te = loaders(aug)
        m = run(AAENet(len(classes), allow_random_init=a.fast, **kw), tl, vl)
        acc, f1 = evaluate(m, te)
        out.append({"config": name, "params_M": round(sum(p.numel() for p in m.parameters()) / 1e6, 2),
                    "test_acc_pct": round(100 * acc, 2), "macro_f1": round(f1, 4)})
        print(out[-1], flush=True)
        del m
        if dev == "cuda":
            torch.cuda.empty_cache()
    pd.DataFrame(out).to_csv(a.out, index=False)
    print("\n| Configuration | Params (M) | Test accuracy (%) | Macro F1 |\n|---|---|---|---|")
    for r in out:
        print(f"| {r['config']} | {r['params_M']} | {r['test_acc_pct']} | {r['macro_f1']} |")


if __name__ == "__main__":
    main()
