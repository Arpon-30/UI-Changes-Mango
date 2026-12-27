# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Fine-tune (or retrain) AA-ENet on a new image folder, e.g. another cultivar.

The folder must contain one sub-folder per class. Training starts from the
released AA-ENet weights (default) and replaces the classification head when the
number of classes differs. The training recipe follows the paper: AdamW
(lr 2.49e-4, weight decay 7.97e-5), cosine schedule, label smoothing 0.1,
early stopping on validation loss (patience 4), 224x224 inputs.

Usage:
    python scripts/finetune.py DATA_DIR --out my_model.pt [--epochs 15] [--from-scratch]

The resulting weights can be used by the toolkit with MANGO_MODEL_PATH=my_model.pt
when the class list is unchanged; otherwise load them with
mango_disease_ai.model.AAENet(num_classes=K).
"""
from __future__ import annotations

import argparse
import copy
import json
import os

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms

from mango_disease_ai.model import AAENet, IMAGENET_MEAN, IMAGENET_STD, IMG_SIZE, resolve_model_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--out", default="aaenet_finetuned.pt")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.49e-4)
    ap.add_argument("--wd", type=float, default=7.97e-5)
    ap.add_argument("--dropout", type=float, default=0.276633)
    ap.add_argument("--val-frac", type=float, default=0.15)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--from-scratch", action="store_true", help="do not start from the released weights")
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(IMG_SIZE, scale=(0.75, 1.0)), transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(), transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10),
        transforms.ToTensor(), transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)])
    eval_tf = transforms.Compose([transforms.Resize((IMG_SIZE, IMG_SIZE)), transforms.ToTensor(),
                                  transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)])
    full = datasets.ImageFolder(args.data_dir)
    n_val = max(1, int(len(full) * args.val_frac))
    tr_idx, va_idx = random_split(range(len(full)), [len(full) - n_val, n_val],
                                  generator=torch.Generator().manual_seed(args.seed))
    tr = torch.utils.data.Subset(datasets.ImageFolder(args.data_dir, train_tf), list(tr_idx))
    va = torch.utils.data.Subset(datasets.ImageFolder(args.data_dir, eval_tf), list(va_idx))
    tl = DataLoader(tr, batch_size=args.batch_size, shuffle=True, num_workers=2)
    vl = DataLoader(va, batch_size=args.batch_size, num_workers=2)

    k = len(full.classes)
    model = AAENet(num_classes=7, dropout=args.dropout)
    if not args.from_scratch:
        model.load_state_dict(torch.load(resolve_model_path(), map_location="cpu", weights_only=True))
    if k != 7:
        model.head = nn.Linear(model.head.in_features, k)
    model.to(dev)

    crit = nn.CrossEntropyLoss(label_smoothing=0.1)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    best, best_state, wait = float("inf"), None, 0
    for ep in range(args.epochs):
        model.train()
        for xb, yb in tl:
            xb, yb = xb.to(dev), yb.to(dev)
            opt.zero_grad(); loss = crit(model(xb), yb); loss.backward(); opt.step()
        model.eval(); vloss = vcor = n = 0
        with torch.no_grad():
            for xb, yb in vl:
                xb, yb = xb.to(dev), yb.to(dev); out = model(xb)
                vloss += crit(out, yb).item() * len(yb); vcor += (out.argmax(1) == yb).sum().item(); n += len(yb)
        sched.step()
        print(f"epoch {ep+1:02d}  val_loss {vloss/n:.4f}  val_acc {vcor/n:.4f}")
        if vloss / n < best - 1e-4:
            best, best_state, wait = vloss / n, copy.deepcopy(model.state_dict()), 0
        else:
            wait += 1
            if wait >= args.patience:
                print("early stop"); break
    torch.save(best_state, args.out)
    with open(os.path.splitext(args.out)[0] + "_classes.json", "w") as fh:
        json.dump(full.classes, fh, indent=2)
    print("saved", args.out)


if __name__ == "__main__":
    main()
