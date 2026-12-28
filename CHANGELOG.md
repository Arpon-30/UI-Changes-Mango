# Changelog

All notable changes to `mango-disease-ai` are listed here. Versions follow
[Semantic Versioning](https://semver.org/).

## [0.2.2] - 2026-12-XX

Version described in the revised SoftwareX article.

### Changed
- Scope aligned with the article and the training data (mango **fruit**): "a photo of a mango
  leaf" is now a negative CLIP prompt, and the upload prompts of the API and web app ask for a
  fruit photo. Healthy-class text describes fruit.
- Disease guidance now lists its public sources (`disease_info["sources"]`); the bacterial canker
  antibiotic and the post-harvest hot-water recommendations follow the cited guidance.
- The Grad-CAM++ outline and `affected_percent` are described as an attention region, not a
  lesion measurement, in the API schema, web app and PDF report.
- CLIP is downloaded once into the Hugging Face cache with a single copy of its weights (about
  600 MB instead of about 1.1 GB) and loaded from that local folder, so the first load no longer
  depends on the on-line safetensors conversion service of `transformers`.
- Faster scans on small cloud hosts such as Streamlit Community Cloud: the Streamlit app
  runs PyTorch with one thread, and the low-memory CLIP vision encoder can run in float32
  (`MANGO_CLIP_DTYPE=float32`, used by `streamlit_app.py`). Results are unchanged.

### Added
- `low_confidence` field in `analyze()` and `POST /api/analyze` (confidence < 0.70).
- SPDX MIT licence header in every source file.
- Tests for both mango-gate rejection paths and the low-confidence flag (stub CLIP, offline),
  and an exact parameter-count test (4,572,733).
- `scripts/benchmark_cpu.py`, `scripts/evaluate_gate.py`, `scripts/check_duplicates.py`,
  `scripts/finetune.py`; `MODEL_CARD.md`; `docs/DATA.md`.

### Fixed
- Training notebook: title and augmentation notes say fruit; hyper-parameters described as
  manually fixed; failed SHAP cell and the LIME/SHAP claim removed; data source documented.

## [0.2.1] - 2026-11-04

Version described in the SoftwareX article.

### Changed
- Affiliation text on the API welcome page, the bundled guide (`/guide`), `LICENSE` and
  `README.md` now reads American International University-Bangladesh.
- The bundled guide shows the current version number.

No changes to the model, the analysis results or the API.

## [0.2.0] - 2026-11-04

First release built from https://github.com/Arpon-30/mango-disease-ai (then named UI-Changes-Mango).

### Added
- Bangla PDF reports: `generate_pdf(result, lang="bn")` and the `lang=en|bn` form field
  of `POST /api/report` (bundled Hind Siliguri font, needs `uharfbuzz`).
- Likely affected area outlined on the photo (`marked_base64`) and its share of the image
  (`affected_percent`); not produced for Healthy.
- `create_app(web_root=...)` so a website can be served on top of the REST API.
- Low-memory mode (`MANGO_LOW_MEMORY=1`) for small hosts such as Streamlit Community Cloud.
- Stricter mango check: a second gate combining the CLIP and AA-ENet confidences.

## [0.1.3] - 2026-09-20

Earlier release on [PyPI](https://pypi.org/project/mango-disease-ai/0.1.3/).

### Features
- `analyze()`: CLIP zero-shot mango validation, AA-ENet classification of 7 classes with
  all class probabilities, Grad-CAM++ heatmap and disease information.
- `generate_pdf()`: one-page English PDF diagnosis report.
- FastAPI REST API (`mango-api`): `GET /api/health`, `GET /api/diseases`,
  `POST /api/analyze`, `POST /api/report`, Swagger UI at `/docs`.
- Trained AA-ENet weights bundled in the package.

## [0.1.0] - [0.1.2]

Earlier PyPI releases of the same toolkit.
