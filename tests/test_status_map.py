"""Tests for competition status map schema, PII hygiene, and deterministic build."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_status_map import build_html, build_readme, load_data
from scripts.verify_delivery_gate import check_delivery_gate


def test_status_map_integrity_and_no_pii():
    data = load_data()
    items = data["items"]
    assert len(items) == 28
    ids = [it["id"] for it in items]
    assert len(set(ids)) == 28
    assert "frontieror-challenge" in ids
    assert "cloud9-jetbrains-2026" in ids
    assert "kaggle-quantum-circuit" in ids
    assert "kaggle-petfinder-ai-fur-good" in ids
    assert "kaggle-name-that-llm" in ids
    assert "kaggle-squares-in-squares" in ids
    assert "kaggle-santa-2026" in ids
    assert "kaggle-generalist-gaming-agent" in ids
    assert "kaggle-novartis-breastcancer" in ids
    assert "zindi-amd-physical-ai-safety" in ids
    assert "zindi-itu-ai-agents-ran" in ids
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

    for expected in ("#162 / 1,109", "1.034134", "1.83875", "33.81753", "#9,011 / 11,557"):
        assert expected in readme
        assert expected in html


def test_delivery_gate_blocks_unbacked_claim():
    sample = {
        "items": [
            {
                "id": "kaggle-ple",
                "status": "SUBMITTED",
                "repo_url": "https://github.com/jason-xhy/m6-ple-verified-harness",
                "notes": "Submitted [Factory v2.1: 142.8x-848.7x CPU]",
            }
        ]
    }
    violations = check_delivery_gate(sample, repo_map={})
    assert len(violations) == 1
    assert violations[0].startswith("UNBACKED_BENCHMARK_CLAIM:")


def test_delivery_gate_allows_explicit_sandbox_scope():
    sample = {
        "items": [
            {
                "id": "kaggle-ple",
                "status": "SUBMITTED",
                "repo_url": "https://github.com/jason-xhy/m6-ple-verified-harness",
                "factory_delivery_scope": "sandbox_only",
                "notes": "Submitted [Factory v2.1 sandbox: 142.8x-848.7x CPU]",
            }
        ]
    }
    violations = check_delivery_gate(sample, repo_map={})
    assert violations == []


def test_delivery_gate_detects_unpushed_commits(tmp_path):
    import subprocess

    bare = tmp_path / "remote.git"
    local = tmp_path / "local"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(["git", "clone", str(bare), str(local)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(local), "config", "user.email", "test@example.com"], check=True)
    subprocess.run(["git", "-C", str(local), "config", "user.name", "Test"], check=True)
    (local / "a.txt").write_text("v1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(local), "add", "a.txt"], check=True)
    subprocess.run(["git", "-C", str(local), "commit", "-m", "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(local), "push", "-u", "origin", "HEAD"], check=True, capture_output=True)

    # Create 1 unpushed commit
    (local / "a.txt").write_text("v2\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(local), "commit", "-am", "unpushed"], check=True, capture_output=True)

    sample = {
        "items": [
            {
                "id": "kaggle-ple",
                "status": "SUBMITTED",
                "repo_url": "https://github.com/jason-xhy/m6-ple-verified-harness",
                "factory_delivery_scope": "sandbox_only",
                "notes": "Submitted [Factory v2.1 sandbox: 142.8x-848.7x CPU]",
            }
        ]
    }
    violations = check_delivery_gate(sample, repo_map={"kaggle-ple": local})
    assert len(violations) == 1
    assert violations[0].startswith("UNPUSHED_COMMITS:")
