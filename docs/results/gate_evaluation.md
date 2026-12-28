# Evaluation of the two-stage mango gate (v0.2.2)

Run of `notebooks/kaggle/Kaggle_Mango_Gate_Evaluation.ipynb` on Kaggle (CPU) with
mango-disease-ai 0.2.2 (weights SHA-256 `d4a30774…0a98`). The gate is unchanged:
CLIP `openai/clip-vit-base-patch32` with 18 prompts (3 mango, 15 not mango, including
"a photo of a mango leaf"); an image is rejected if the summed mango probability is below
0.50, or below 0.80 while the AA-ENet confidence is below 0.60.

## Images

- **Mango:** the 525-image test split of the Amrapali Mango Fruit Diseases dataset (Alam et al.,
  Mendeley Data, doi:10.17632/ypttkp5fb5.1), rebuilt exactly as in the training notebook
  (75 images per class).
- **Not mango (1,200):** 400 images drawn at random (seed 42) from each of
  Fruits-360 (other fruits; folders with "mango" in the name excluded),
  MangoLeafBD (mango leaves) and Natural Images (objects, people, animals; the mixed
  "fruit" class excluded).

## Result

| Gate | FRR (mango rejected) | FAR (non-mango accepted) |
|---|---|---|
| CLIP stage only (>= 0.50) | 26/525 (5.0 %, 95 % CI 3.4–7.2) | 52/1200 (4.3 %, 95 % CI 3.3–5.6) |
| Full two-stage gate (v0.2.2) | 26/525 (5.0 %, 95 % CI 3.4–7.2) | 45/1200 (3.8 %, 95 % CI 2.8–5.0) |

Confidence intervals: Wilson score, 95 %.

Non-mango images accepted by the full gate, per source:

| Source | Accepted |
|---|---|
| Natural Images (objects, people, animals) | 0/400 |
| MangoLeafBD (mango leaves) | 9/400 |
| Fruits-360 (other fruits) | 36/400 |

Mango test images rejected, per class: Anthracnose 1/75, Bacterial Canker 2/75, Healthy 5/75,
Powdery Mildew 11/75, Scab 1/75, Sooty Mould 1/75, Stem End Rot 5/75.

- **Mango leaves.** Of the 9 leaf photographs that passed the gate, 8 received the
  `low_confidence` flag (AA-ENet confidence below 0.70), so 399 of the 400 leaf photographs
  were either rejected or flagged as uncertain.
- **Other fruits.** Most accepted images are fruits of similar shape or skin texture
  (pear, apple, papaya, guava, avocado); 5 of the 36 were flagged as uncertain.
- **Mango images.** The rejected mango images are mostly dark, heavily diseased fruit
  (mainly Powdery Mildew); among the 499 accepted mango test images, 7 (1.4 %) were flagged
  as uncertain.
- **Thresholds.** At the shipped first-stage threshold of 0.50 the two error rates of the
  CLIP stage are close to equal (FRR 5.0 %, FAR 4.3 %; `gate_threshold_sensitivity.png`).
  The second check lowers the false acceptances from 52 to 45 without rejecting any
  additional mango image.

CLIP-stage error rates for other thresholds (for information; the shipped threshold is
not changed):

| Threshold | 0.30 | 0.40 | 0.45 | **0.50** | 0.55 | 0.60 | 0.70 | 0.80 |
|---|---|---|---|---|---|---|---|---|
| FRR % | 1.5 | 2.7 | 4.2 | **5.0** | 6.5 | 9.7 | 14.7 | 24.2 |
| FAR % | 9.8 | 6.5 | 5.3 | **4.3** | 3.3 | 3.2 | 2.1 | 1.4 |

## Reproduce

Kaggle: import the notebook, add the four datasets, Internet ON, Run All (about 15–25 minutes
on CPU), or locally:

```bash
python scripts/evaluate_gate.py --mango <test images> --non-mango <fruits> <leaves> <objects>
```
