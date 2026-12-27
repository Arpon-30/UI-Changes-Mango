# Near-duplicate analysis of the test split

Run of `notebooks/kaggle/Kaggle_Near_Duplicate_Check.ipynb` on Kaggle (CPU) with the
Amrapali Mango Fruit Diseases dataset (Alam et al., Mendeley Data, doi:10.17632/ypttkp5fb5.1,
CC BY 4.0). The split is rebuilt exactly as in `notebooks/AA-ENet_training.ipynb`
(stratified 70/15/15, seed 42): 2,450 / 525 / 525 images, 75 test images per class.

## Method

Every test image is compared with all training and validation images using a 64-bit
perceptual hash (DCT of a 32 × 32 grey-scale image) that is invariant to horizontal and
vertical flips and 90° rotations (`scripts/check_duplicates.py`). A Hamming distance of
6 bits or less is counted as a near-duplicate. As a second, independent check, the cosine
similarity of ImageNet EfficientNet-B0 embeddings is computed (Part C of the notebook).

## Result

The public dataset includes mirrored and rotated versions of some photographs. Of the 525
test images, **357 have no near-duplicate** (Hamming distance > 6) in the training or
validation data.

Accuracy of the released model (v0.2.2, the same weights as v0.2.1), evaluated with the
package on CPU (`inference.classify_image`):

| Test subset | Images | Correct | Accuracy | 95 % CI (Wilson) |
|---|---|---|---|---|
| All test images | 525 | 505 | 96.19 % | 94.2–97.5 % |
| No exact-hash copy in train/val (d > 0) | 434 | 416 | 95.85 % | 93.5–97.4 % |
| No near-duplicate in train/val (d > 6) | 357 | 342 | 95.80 % | 93.2–97.4 % |
| No near-duplicate by either check (d > 6 and cosine < 0.95) | 347 | 332 | 95.68 % | 93.0–97.4 % |

Accuracy on the test images without a near-duplicate stays within the confidence interval
of the full test set: the performance does not depend on near-duplicate images.

Per class, test images without a near-duplicate (d > 6):

| Class | Correct / images |
|---|---|
| Anthracnose | 23/23 |
| Bacterial Canker | 66/66 |
| Healthy | 70/71 |
| Powdery Mildew | 62/62 |
| Scab | 53/63 |
| Sooty Mould | 42/46 |
| Stem End Rot | 26/26 |

As on the full test set, the remaining errors occur mainly between Scab and Sooty Mould.
The dataset contains two image pairs that are identical but carry different labels:
`Scab/Scab_347.jpg` = `Sooty Mould/Sooty Mould_012.jpg` and
`Sooty Mould/Sooty Mould_500.jpg` = `Scab/Scab_434.jpg`.

The training notebook (GPU, PyTorch 2.10) reported 508/525 correct test predictions for the
same weights; the values above come from the released package on CPU.

`near_duplicates_closest_pairs.png` shows the closest test / training-validation pairs found
by the perceptual hash (images from the dataset above, CC BY 4.0).

## Reproduce

```bash
python scripts/check_duplicates.py "<DATA_DIR>"          # near-duplicate count (Part A)
```
or run the Kaggle notebook (Add Input: the dataset; Internet: ON; Run All).
