# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""The web app (static/js/diseases.js) shows the same symptoms and advice as the package and its PDF reports."""
import json
import re
from pathlib import Path

import pytest

from mango_disease_ai.model import DISEASE_INFO

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "static" / "js" / "diseases.js"
BN = json.loads((ROOT / "mango_disease_ai" / "disease_info_bn.json").read_text(encoding="utf-8"))


def _web_lists(cls, field):
    """The en and bn string lists of one field of one class in diseases.js."""
    text = WEB.read_text(encoding="utf-8")
    start = text.index(f'key: "{cls}"')
    end = text.find('key: "', start + 5)
    block = text[start:end if end > 0 else len(text)]
    m = re.search(field + r':\s*\{\s*en:\s*(\[.*?\]),\s*bn:\s*(\[.*?\])', block, re.S)
    return [json.loads(re.sub(r",\s*\]$", "]", arr)) for arr in m.groups()]


pytestmark = pytest.mark.skipif(not WEB.exists(), reason="web app files are not part of the installed package")


@pytest.mark.parametrize("cls", list(DISEASE_INFO))
@pytest.mark.parametrize("field", ["symptoms", "remedies"])
def test_web_app_matches_package(cls, field):
    en, bn = _web_lists(cls, field)
    assert en == DISEASE_INFO[cls][field]
    assert bn == BN[cls][field]


@pytest.mark.parametrize("cls", list(DISEASE_INFO))
def test_symptoms_start_with_the_fruit(cls):
    """The classifier sees fruit, so every symptom list starts with what the fruit shows (EN and BN)."""
    first_en, first_bn = DISEASE_INFO[cls]["symptoms"][0], BN[cls]["symptoms"][0]
    if cls == "Healthy":
        assert "fruit" in first_en and "ফল" in first_bn
    else:
        assert first_en.startswith("On fruit:") and first_bn.startswith("ফলে:")
