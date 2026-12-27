# Data used to train and evaluate AA-ENet

The model was trained on the public **Amrapali Mango Fruit Diseases** dataset:

> M. N. Alam, A. A. Noman, M. H. Ali, *Amrapali mango fruit diseases: A cultivar-specific image dataset for computer vision and deep CNN classification*, Mendeley Data, V1, 2026. https://doi.org/10.17632/ypttkp5fb5.1 (CC BY 4.0)

The dataset was **not** collected by the authors of mango-disease-ai.

## Getting the data
1. Download the archive from the Mendeley DOI above and extract it, or, on Kaggle, add the mirror `prantikbaroi/amrapali` to the notebook.
2. The folder that the notebook expects (`DATA_DIR`) contains exactly seven sub-folders, one per class:

```
DATA_DIR/
  Anthracnose/        (500 images)
  Bacterial Canker/   (500 images)
  Healthy/            (500 images)
  Powdery Mildew/     (500 images)
  Scab/               (500 images)
  Sooty Mould/        (500 images)
  Stem End Rot/       (500 images)
```

On Kaggle the notebook finds this folder automatically; elsewhere set `DATA_DIR` in Section 3 of `notebooks/AA-ENet_training.ipynb`.

## Split
Files are listed per class in sorted order, shuffled with seed 42 and split with a stratified 70/15/15 train/validation/test split (2,450 / 525 / 525 images). `scripts/check_duplicates.py DATA_DIR` rebuilds this split and counts test images that have a near-duplicate in the training or validation sets.

## Near-duplicates
The dataset includes mirrored and rotated versions of some photographs; 357 of the 525 test images have no near-duplicate in the training or validation data. The accuracy of the released model on these 357 images (95.80 %) is within the confidence interval of the full test set (96.19 %, both measured with the package on CPU). Details: `docs/results/near_duplicate_check.md`.
