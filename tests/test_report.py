# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Arpon Paul Amit, Saiful Islam Oni, Md Ibtihazzaman, SM Fahim Shahriar, Md. Saef Ullah Miah
"""PDF report generation."""
import pytest

from mango_disease_ai import generate_pdf


def test_pdf_english(fake_result):
    pdf = generate_pdf(fake_result, user_name="Test User")
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 1000


def test_pdf_rejects_non_mango(fake_result):
    fake_result["is_mango"] = False
    with pytest.raises(ValueError):
        generate_pdf(fake_result, user_name="Test User")


def test_pdf_bangla(fake_result):
    pytest.importorskip("uharfbuzz")
    pdf = generate_pdf(fake_result, user_name="Test User", lang="bn")
    assert pdf[:5] == b"%PDF-"


def test_pdf_rounds_attention_share_like_the_web_app(fake_result):
    """8.5 % is reported as about 9 % in the PDF, as in the web app (half up, not half to even)."""
    pypdf = pytest.importorskip("pypdf")
    import io

    fake_result["affected_percent"] = 8.5
    text = pypdf.PdfReader(io.BytesIO(generate_pdf(fake_result, user_name="Test User"))).pages[0].extract_text()
    assert "about 9%" in " ".join(text.split())
