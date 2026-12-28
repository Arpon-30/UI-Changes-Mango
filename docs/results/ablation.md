# Ablation of AA-ENet

Run of `notebooks/kaggle/Kaggle_AA-ENet_Ablation.ipynb` (identical to `scripts/run_ablation.py`)
on Kaggle with a Tesla T4 GPU. Same data, split (stratified 70/15/15, seed 42; 2,450 / 525 / 525
images) and recipe as the training notebook: AdamW (lr 2.49e-4, weight decay 7.97e-5), dropout
0.276633, cosine schedule, label smoothing 0.1, batch 32, mixed precision, early stopping on the
validation loss (patience 3). Every variant had the same budget of 8 epochs; one run per variant.

| Configuration | Params (M) | Test accuracy (%) | Macro F1 |
|---|---|---|---|
| Backbone only (EfficientNet-B0) | 4.26 | 96.95 | 0.9694 |
| + CBAM | 4.26 | 96.38 | 0.9638 |
| + Transformer | 4.56 | 96.19 | 0.9619 |
| Full AA-ENet (CBAM + Transformer) | 4.57 | 94.86 | 0.9485 |
| Full AA-ENet, no augmentation | 4.57 | 97.14 | 0.9714 |

All variants lie between 94.86 % and 97.14 % test accuracy, a range of 12 of the 525 test images,
and the order does not follow the blocks that are added. With one run per variant these
differences most likely reflect run-to-run variation: on this dataset the CBAM block and the
Transformer encoder do not change accuracy measurably. This agrees with the 5-fold
cross-validation of the training notebook (AA-ENet 0.9663 ± 0.0061, EfficientNet-B0
0.9660 ± 0.0066, paired t-test p = 0.90).

The released model (trained for up to 15 epochs in the training notebook) is not changed.
