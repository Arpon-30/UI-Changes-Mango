# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""CPU footprint benchmark for mango-disease-ai.

Reports model file size, per-image latency of each pipeline stage (CLIP gate,
AA-ENet classification, Grad-CAM++) and of the full analyze() call with and
without Grad-CAM++, and the peak resident memory of the process.

Usage:
    python scripts/benchmark_cpu.py IMAGE [--runs 20] [--threads N] [--skip-clip]

--skip-clip measures the AA-ENet stages only (no network needed); without it the
CLIP model is downloaded from Hugging Face on first use.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import time


def _peak_rss_mb() -> float:
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak / 1024.0 if platform.system() != "Darwin" else peak / (1024.0 * 1024.0)
    except ImportError:  # Windows
        import psutil
        return psutil.Process().memory_info().peak_wset / (1024.0 * 1024.0)


def _time(fn, runs: int) -> dict:
    fn()  # warm-up (first call loads weights)
    vals = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        vals.append(time.perf_counter() - t0)
    return {"mean_s": round(statistics.mean(vals), 4),
            "sd_s": round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
            "runs": runs}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--skip-clip", action="store_true")
    args = ap.parse_args()

    import torch
    from PIL import Image
    if args.threads:
        torch.set_num_threads(args.threads)

    from mango_disease_ai.model import MODEL_PATH, load_model
    from mango_disease_ai.inference import classify_image, generate_gradcam

    img = Image.open(args.image).convert("RGB")
    out = {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
        "torch_threads": torch.get_num_threads(),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "aaenet_weights_MB": round(os.path.getsize(MODEL_PATH) / 1e6, 2),
    }

    t0 = time.perf_counter()
    load_model()
    out["aaenet_load_s"] = round(time.perf_counter() - t0, 3)
    out["aaenet_classify"] = _time(lambda: classify_image(img), args.runs)
    out["aaenet_classify_plus_gradcampp"] = _time(
        lambda: (classify_image(img), generate_gradcam(img)), args.runs)

    if not args.skip_clip:
        from mango_disease_ai import analyze
        from mango_disease_ai.inference import is_mango
        t0 = time.perf_counter()
        is_mango(img)
        out["clip_first_call_s"] = round(time.perf_counter() - t0, 3)
        out["clip_gate"] = _time(lambda: is_mango(img), args.runs)
        out["analyze_with_gradcampp"] = _time(lambda: analyze(img), args.runs)
        out["analyze_without_gradcampp"] = _time(lambda: analyze(img, include_gradcam=False), args.runs)

    out["peak_rss_MB"] = round(_peak_rss_mb(), 1)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
