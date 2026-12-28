# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""CLIP loads from a local Hugging Face snapshot that holds only pytorch_model.bin (as openai/clip-vit-base-patch32
does), with one copy of the weights and without the on-line safetensors conversion. Offline: a tiny CLIP is used."""
import fnmatch
import json
import shutil

import pytest
import torch
import transformers

import mango_disease_ai.model as M


def _tiny_clip_repo(path):
    """A small stand-in for the Hugging Face repository: config, tokenizer, processor and pytorch_model.bin."""
    letters = [chr(c) for c in range(ord("a"), ord("z") + 1)]
    vocab = {"<|startoftext|>": 0, "<|endoftext|>": 1}
    for tok in letters + [l + "</w>" for l in letters]:
        vocab[tok] = len(vocab)
    (path / "vocab.json").write_text(json.dumps(vocab))
    (path / "merges.txt").write_text("#version: 0.2\n")
    tokenizer = transformers.CLIPTokenizer(str(path / "vocab.json"), str(path / "merges.txt"))
    image_processor = transformers.CLIPImageProcessor(size={"shortest_edge": 32}, crop_size={"height": 32, "width": 32})
    transformers.CLIPProcessor(image_processor=image_processor, tokenizer=tokenizer).save_pretrained(path)
    config = transformers.CLIPConfig(
        text_config=dict(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                         num_attention_heads=2, max_position_embeddings=77),
        vision_config=dict(hidden_size=32, intermediate_size=64, num_hidden_layers=1, num_attention_heads=2,
                           image_size=32, patch_size=16),
    )
    config.save_pretrained(path)
    torch.save(transformers.CLIPModel(config).state_dict(), path / "pytorch_model.bin")  # no safetensors file
    (path / "tf_model.h5").write_bytes(b"not needed")                                  # must not be downloaded
    assert not (path / "model.safetensors").exists()


@pytest.fixture
def fake_hub(tmp_path, monkeypatch):
    """Replace huggingface_hub.snapshot_download by a copy from a local stand-in repository."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _tiny_clip_repo(repo)
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    calls = []

    def snapshot_download(repo_id, allow_patterns=None, **_):
        calls.append((repo_id, list(allow_patterns)))
        for f in repo.iterdir():
            if any(fnmatch.fnmatch(f.name, p) for p in allow_patterns):
                shutil.copy(f, snapshot / f.name)
        return str(snapshot)

    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "snapshot_download", snapshot_download)
    monkeypatch.setattr(M, "_cached_mango_detector", None)

    def no_remote(*args, **kwargs):  # any on-line lookup by transformers would fail the test
        raise AssertionError(f"unexpected Hugging Face request: {args}")
    monkeypatch.setattr(transformers.utils.hub, "hf_hub_download", no_remote)
    return snapshot, calls


@pytest.mark.parametrize("low_memory", [True, False])
def test_clip_loads_from_local_snapshot(fake_hub, monkeypatch, sample_image, low_memory):
    snapshot, calls = fake_hub
    monkeypatch.setattr(M, "LOW_MEMORY", low_memory)
    model, processor = M.load_mango_detector()

    # model.safetensors is tried first; the repository has none, so pytorch_model.bin is fetched instead.
    assert [c[1][-1] for c in calls] == ["model.safetensors", "pytorch_model.bin"]
    assert all(c[0] == M.MANGO_DETECTOR_MODEL_ID for c in calls)
    assert (snapshot / "pytorch_model.bin").exists() and not (snapshot / "tf_model.h5").exists()

    if low_memory:
        probs = model.probs(sample_image)
    else:
        from mango_disease_ai.inference import MANGO_LABELS
        inputs = processor(text=list(MANGO_LABELS), images=sample_image, return_tensors="pt", padding=True)
        with torch.no_grad():
            probs = model(**inputs).logits_per_image.softmax(dim=-1).squeeze(0)
    assert probs.shape[-1] == len(__import__("mango_disease_ai.inference", fromlist=["x"]).MANGO_LABELS)
    assert float(probs.sum()) == pytest.approx(1.0, abs=1e-4)
