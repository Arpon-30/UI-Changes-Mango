# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""The bundled AA-ENet weights load and the model produces valid class probabilities."""
import os

import pytest
import torch

from mango_disease_ai.model import CLASSES, IMG_SIZE, MODEL_PATH, load_model


def test_weights_bundled():
    assert os.path.exists(MODEL_PATH)
    # Real weights (~18 MB), not a Git LFS pointer file
    assert os.path.getsize(MODEL_PATH) > 10 * 1024 * 1024


def test_forward_pass():
    model = load_model()
    with torch.no_grad():
        logits = model(torch.rand(2, 3, IMG_SIZE, IMG_SIZE))
    assert logits.shape == (2, len(CLASSES))
    probs = torch.softmax(logits, dim=1)
    assert torch.allclose(probs.sum(dim=1), torch.ones(2), atol=1e-5)


def test_parameter_count():
    model = load_model()
    n_params = sum(p.numel() for p in model.parameters())
    # Exact count of the released AA-ENet weights (catches architecture drift)
    assert n_params == 4_572_733


def test_classify_image(sample_image):
    from mango_disease_ai.inference import classify_image

    out = classify_image(sample_image)
    assert out["predicted_class"] in CLASSES
    assert 0.0 <= out["confidence"] <= 1.0
    assert len(out["all_scores"]) == len(CLASSES)
    assert sum(s["score"] for s in out["all_scores"]) == pytest.approx(1.0, abs=1e-3)


def test_gradcam(sample_image):
    from mango_disease_ai.inference import generate_gradcam

    out = generate_gradcam(sample_image)
    assert out  # heatmap images are produced


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_light_clip_dtype(monkeypatch, sample_image, dtype):
    """Low-memory CLIP runs its vision encoder in the chosen precision (MANGO_CLIP_DTYPE)."""
    import transformers

    import mango_disease_ai.model as M

    def fake_text(_id, torch_dtype, **_kw):
        cfg = transformers.CLIPTextConfig(projection_dim=512, num_hidden_layers=1)
        return transformers.CLIPTextModelWithProjection(cfg).to(torch_dtype)

    def fake_vision(_id, torch_dtype, **_kw):
        cfg = transformers.CLIPVisionConfig(projection_dim=512, num_hidden_layers=1)
        return transformers.CLIPVisionModelWithProjection(cfg).to(torch_dtype)

    class FakeProcessor:
        def tokenizer(self, labels, **_):
            n = len(labels)
            return {"input_ids": torch.randint(0, 49408, (n, 8)), "attention_mask": torch.ones(n, 8, dtype=torch.long)}

        def __call__(self, images, return_tensors):
            return {"pixel_values": torch.rand(1, 3, 224, 224)}

    monkeypatch.setattr(transformers.CLIPTextModelWithProjection, "from_pretrained", staticmethod(fake_text))
    monkeypatch.setattr(transformers.CLIPVisionModelWithProjection, "from_pretrained", staticmethod(fake_vision))
    monkeypatch.setattr(M, "CLIP_VISION_DTYPE", dtype)
    monkeypatch.setattr(M, "clip_model_dir", lambda model_id=None: "stub")  # no download

    from mango_disease_ai.inference import MANGO_LABELS

    clip = M.LightClip(FakeProcessor(), MANGO_LABELS)
    assert next(clip.vision.parameters()).dtype == dtype
    probs = clip.probs(sample_image)
    assert probs.shape == (len(MANGO_LABELS),)
    assert float(probs.sum()) == pytest.approx(1.0, abs=1e-3)


def test_reference_prediction_regression():
    """Regression guard: the bundled example photo keeps its released prediction."""
    from pathlib import Path

    from PIL import Image

    from mango_disease_ai.inference import classify_image

    img = Image.open(Path(__file__).resolve().parents[1] / "examples" / "sample_mango.jpg")
    out = classify_image(img)
    assert out["predicted_class"] == "Bacterial Canker"
    assert out["confidence"] == pytest.approx(0.954, abs=0.01)
