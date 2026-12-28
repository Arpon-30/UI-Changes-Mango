# Saved results of the training notebook (v0.2.1 weights)

- `confusion_matrices_test_set.png`: confusion matrices of all six models on the 525-image test set (75 images per class).
- Numbers: see Section 3.4 of the article and `MODEL_CARD.md`. All values come from the saved outputs of `notebooks/AA-ENet_training.ipynb`.
- `near_duplicate_check.md`: near-duplicate analysis of the test split and the accuracy of the released model on the test images without a near-duplicate (`notebooks/kaggle/Kaggle_Near_Duplicate_Check.ipynb`).
- `near_duplicates_closest_pairs.png`: closest test / training-validation pairs found by the perceptual hash.
- `gate_evaluation.md`: evaluation of the two-stage mango gate on the 525 test images and 1,200 non-mango images (`notebooks/kaggle/Kaggle_Mango_Gate_Evaluation.ipynb`).
- `gate_threshold_sensitivity.png`: false-rejection and false-acceptance rates of the CLIP stage for other thresholds (the shipped threshold is 0.50).
- `ablation.md`: ablation of AA-ENet (backbone only, + CBAM, + Transformer, full, full without augmentation; `notebooks/kaggle/Kaggle_AA-ENet_Ablation.ipynb`).
- `cpu_benchmark.md`: time per image, peak memory and model size on an ordinary laptop CPU (`scripts/benchmark_cpu.py`).
