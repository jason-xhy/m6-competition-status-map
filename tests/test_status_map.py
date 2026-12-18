"""Tests for competition status map schema, PII hygiene, and deterministic build."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_status_map import build_html, build_readme, load_data


def test_status_map_integrity_and_no_pii():
    data = load_data()
    items = data["items"]
    assert len(items) == 22
    ids = [it["id"] for it in items]
    assert len(set(ids)) == 22
    assert "frontieror-challenge" in ids
    assert "cloud9-jetbrains-2026" in ids
    assert "kaggle-quantum-circuit" in ids
    assert "kaggle-petfinder-ai-fur-good" in ids
    assert "kaggle-name-that-llm" in ids
    assert "twilio-voice-ai-hackathon" in ids
    assert "ieee-ebl-2027" in ids
    assert "ieee-ies-genai-2027" in ids
    for it in items:
        assert 0 <= it["progress_pct"] <= 100
        assert it["status"]

    readme = build_readme(data)
    html = build_html(data)
    assert (ROOT / "README.md").read_text(encoding="utf-8") == readme
    assert (ROOT / "docs" / "index.html").read_text(encoding="utf-8") == html

    for forbidden in ("/Users/", "@gmail.com", "176", "186"):
        assert forbidden not in readme
        assert forbidden not in html
