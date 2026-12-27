# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""Mango gate and abstention logic of analyze(), with CLIP replaced by a stub (no download)."""
import pytest

import mango_disease_ai.inference as inf
from mango_disease_ai import analyze


def _stub_clip(monkeypatch, conf):
    monkeypatch.setattr(inf, "is_mango", lambda img: (conf >= inf.MANGO_CONFIDENCE_THRESHOLD, conf))


def _stub_classifier(monkeypatch, conf):
    def fake(img):
        rest = (1.0 - conf) / 6
        scores = [{"class": "Scab", "score": conf}] + [
            {"class": c, "score": rest} for c in inf.CLASSES if c != "Scab"]
        return {"predicted_class": "Scab", "confidence": conf, "all_scores": scores}
    monkeypatch.setattr(inf, "classify_image", fake)


def test_first_gate_rejects_non_mango(monkeypatch, sample_image):
    _stub_clip(monkeypatch, 0.20)
    out = analyze(sample_image, include_gradcam=False)
    assert out["is_mango"] is False and out["predicted_class"] is None


def test_second_gate_rejects_when_both_models_unsure(monkeypatch, sample_image):
    _stub_clip(monkeypatch, 0.70)        # passes CLIP (>= 0.50) but < 0.80
    _stub_classifier(monkeypatch, 0.50)  # AA-ENet < 0.60
    out = analyze(sample_image, include_gradcam=False)
    assert out["is_mango"] is False and out["predicted_class"] is None


def test_second_gate_keeps_confident_classifier(monkeypatch, sample_image):
    _stub_clip(monkeypatch, 0.70)
    _stub_classifier(monkeypatch, 0.95)
    out = analyze(sample_image, include_gradcam=False)
    assert out["is_mango"] is True and out["predicted_class"] == "Scab"
    assert out["low_confidence"] is False


@pytest.mark.parametrize("conf,flag", [(0.65, True), (0.69, True), (0.70, False), (0.99, False)])
def test_low_confidence_flag(monkeypatch, sample_image, conf, flag):
    _stub_clip(monkeypatch, 0.95)
    _stub_classifier(monkeypatch, conf)
    out = analyze(sample_image, include_gradcam=False)
    assert out["low_confidence"] is flag


def test_mango_leaf_prompt_is_negative():
    leaf = inf.MANGO_LABELS.index("a photo of a mango leaf")
    assert leaf not in inf.MANGO_POSITIVE_INDICES
