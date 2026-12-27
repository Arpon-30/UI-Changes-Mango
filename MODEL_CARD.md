# Model card: AA-ENet (mango-disease-ai v0.2.2)

## Model
- **Architecture:** EfficientNet-B0 backbone (ImageNet-pretrained, timm `efficientnet_b0`) → 1×1 conv 1280→192 + BatchNorm + ReLU → CBAM (channel reduction 8, 7×7 spatial kernel) → one Transformer encoder layer over the 7×7 = 49 spatial tokens plus a learnable [CLS] token (d_model 192, 4 heads, feed-forward 384, GELU, learnable positional embedding) → concatenation of the [CLS] output and the global-average-pooled CBAM features (384-d) → dropout (0.277) → linear classifier (7 classes).
- **Parameters:** 4,572,733 (4.57 M). Weights file `AA-ENet_proposed.pt`, 18.6 MB, SHA-256 `d4a30774549633661a963201bc537d777c53197d9517a5f98c345a45b0630a98`. The weights are bundled in the wheel and versioned with the package.
- **Input:** RGB, resized to 224×224, ImageNet normalisation.

## Training data
- Amrapali Mango Fruit Diseases dataset (Alam, Noman, Ali; Mendeley Data V1, doi:10.17632/ypttkp5fb5.1; CC BY 4.0). Not collected by the authors of this toolkit.
- 3,500 fruit images, 500 per class: Anthracnose, Bacterial Canker, Healthy, Powdery Mildew, Scab, Sooty Mould, Stem End Rot.
- According to the dataset description, images were taken with consumer phone cameras under natural light in orchard and post-harvest settings, and smaller classes were balanced with augmented copies (rotation, flipping, brightness).
- Split: stratified 70/15/15 (2,450 / 525 / 525 images), seed 42.

## Training procedure
AdamW (lr 2.49e-4, weight decay 7.97e-5), cosine annealing, cross-entropy with label smoothing 0.1, batch size 32, mixed precision, up to 15 epochs with early stopping on validation loss (patience 4), Tesla T4 GPU. Augmentation: RandomResizedCrop (0.75–1.0), horizontal/vertical flips, rotation ±20°, mild colour jitter. Hyper-parameters were fixed by hand before the final runs (an earlier exploratory tuning log was not kept) and used for all compared models.

## Evaluation (hold-out test set, 525 images, 75 per class)
- Accuracy 96.76% (508/525); macro precision/recall/F1 0.9681/0.9676/0.9676.
- Per-class correct: Anthracnose 75/75, Bacterial Canker 75/75, Healthy 75/75, Powdery Mildew 75/75, Scab 64/75, Sooty Mould 69/75, Stem End Rot 75/75.
- 5-fold cross-validation (8 epochs, same folds as EfficientNet-B0): 0.9663 ± 0.0061 (EfficientNet-B0: 0.9660 ± 0.0066; paired t-test p = 0.90). McNemar vs Xception on the test set: n01 = n10 = 4, p = 0.72. AA-ENet is therefore on par with its own backbone and with Xception; its practical advantage over Xception is size (4.6× fewer parameters).

## Intended use
Preliminary screening of photos of Amrapali mango **fruit** by farmers, extension workers, students and developers, together with a person who can confirm the diagnosis. Not a replacement for expert or laboratory diagnosis.

## Out of scope / known failure modes
- Leaf, twig or flower photos (rejected by the mango check; not supported by the classifier).
- Other cultivars, other devices and field photos with cluttered backgrounds: not evaluated.
- Scab and Sooty Mould are confused with each other in every model tested (11 Scab images predicted as Sooty Mould, 6 Sooty Mould as Scab).
- Fruit with more than one disease: the model returns a single class.
- Predictions with confidence < 0.70 are flagged `low_confidence`.
- The Grad-CAM++ outline shows where the model looked, not the lesion boundary or severity.

## Licence
Code and weights: MIT. The training data are CC BY 4.0 (attribution to the dataset authors is given above and in the article).
