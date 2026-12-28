# CPU footprint of mango-disease-ai

Run of `scripts/benchmark_cpu.py examples/sample_mango.jpg --runs 20` (through the laptop
notebook) with mango-disease-ai 0.2.2.

**Hardware and software:** AMD Ryzen 5 5500U (6 cores, 12 threads), 16 GB RAM (15.3 GB usable),
Windows 11, Python 3.12.6, PyTorch 2.16.0 (CPU build), 6 PyTorch threads. No GPU was used.

| Stage (mean ± sd of 20 runs, one image) | Time per image |
|---|---|
| AA-ENet classification | 0.083 ± 0.041 s |
| AA-ENet classification + Grad-CAM++ | 0.216 ± 0.027 s |
| CLIP mango check | 0.464 ± 0.113 s |
| Full `analyze()` with Grad-CAM++ | 0.616 ± 0.050 s |
| Full `analyze()` without Grad-CAM++ | 0.623 ± 0.273 s |

| One-off cost / size | Value |
|---|---|
| AA-ENet weights (shipped in the package) | 18.6 MB |
| Loading AA-ENet | 0.41 s |
| First CLIP call (model loading) | 7.9 s |
| CLIP model, downloaded once on first use | about 600 MB (safetensors) |
| Peak memory of the process | 1,151 MB |

The CLIP mango check accounts for most of the time of a full `analyze()` call, so skipping
Grad-CAM++ (`include_gradcam=False`) changes the total little on this machine; on its own,
Grad-CAM++ adds about 0.13 s to the classification.

`examples/quick_start.py` on the same machine reproduces Listing 1 of the article:
Bacterial Canker, confidence 95.40 %.

## Reproduce

```bash
pip install -e ".[dev]"
python scripts/benchmark_cpu.py examples/sample_mango.jpg --runs 20
python examples/quick_start.py
```

or open `notebooks/Laptop_CPU_Benchmark.ipynb` in VS Code or Jupyter (Python 3.10–3.12) and
run all cells: it installs only the missing packages, runs both commands on the CPU and saves
the results in `benchmark_results/`.
