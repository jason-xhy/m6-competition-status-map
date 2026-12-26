"""Tests for competition status map schema, roadmaps, PII/IP hygiene, and deterministic build."""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_status_map import build_html, build_readme, load_data
from scripts.verify_delivery_gate import check_delivery_gate

EXPECTED_ACTIVE_IDS = {
    "frontieror-challenge",
    "kaggle-quantum-circuit",
    "kaggle-name-that-llm",
    "kaggle-squares-in-squares",
    "zindi-amd-physical-ai-safety",
    "zindi-itu-ai-agents-ran",
    "twilio-voice-ai-hackathon",
    "ieee-ebl-2027",
    "ieee-ies-genai-2027",
    "modelscope-2027",
    "ieee-host-2027",
    "tindie-ai-hardware-2026",
}

TIER1_MAZE_EXPECTED = {
    "frontieror-challenge": {
        "current_node": "R30_P_OPENEVOLVE_PIVOT",
        "active_branch": "P_OPENEVOLVE_OR_HEURISTIC",
        "fallback_branch": "P_PHASE0_R32_INSTANCE_DECOMP",
        "zero_gain_streak": 1,
    },
    "kaggle-quantum-circuit": {
        "current_node": "R42_P_DQI_EVOLVE_PIVOT",
        "active_branch": "P_DQI_EVOLVE_SYNTHESIS",
        "fallback_branch": "P_DQI_ORBITAL_FOLDING_CONVERTER",
        "zero_gain_streak": 1,
    },
    "kaggle-name-that-llm": {
        "current_node": "R19_BICLUSTER_STACK",
        "active_branch": "P_BICLUSTER_MULTI_READER_STACK",
        "fallback_branch": "P_RELATIONAL_CROSS_RESPONSE_SET_TRANSFORMER",
        "zero_gain_streak": 0,
    },
}

IP_FILENAME_RE = re.compile(r"\b[\w-]+\.(?:v|sv|vhd|gbr|epro|bit)\b")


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
        assert forbidden not in readme, f"Forbidden {forbidden!r} in README.md"
        assert forbidden not in html, f"Forbidden {forbidden!r} in docs/index.html"

    assert IP_FILENAME_RE.findall(readme) == []
    assert IP_FILENAME_RE.findall(html) == []

    for expected in ("#162 / 1,109", "1.034134", "1.83875", "33.81753", "#9,011 / 11,557"):
        assert expected in readme
        assert expected in html


def test_active_ai_competitions_roadmaps_and_maze_parity():
    data = load_data()
    items = data["items"]

    derived_active = [
        it
        for it in items
        if it["category"] == "competition"
        and it["progress_pct"] < 100
        and it["status"] not in {"DEFERRED_IP_BOUNDARY", "RESERVE_2027Q1"}
    ]
    flagged_active = [it for it in items if it.get("is_active_ai_competition")]

    assert len(derived_active) == 12
    assert len(flagged_active) == 12
    assert {it["id"] for it in flagged_active} == EXPECTED_ACTIVE_IDS
    assert {it["id"] for it in derived_active} == EXPECTED_ACTIVE_IDS

    for it in flagged_active:
        iid = it["id"]
        assert it.get("kb_slug")
        assert it.get("kb_path") == f"competitions/{it['kb_slug']}.md"
        assert it.get("director_slug")

        rm = it.get("roadmap")
        assert isinstance(rm, dict), f"Missing roadmap on {iid}"

        wwh = rm["what_why_how"]
        for k in ("what", "why", "how"):
            assert wwh.get(k), f"{iid}: empty what_why_how.{k}"

        req = rm["requirements_and_tools"]
        for k in ("rules", "allowed_languages_tools", "hard_limits", "disallowed"):
            assert isinstance(req.get(k), list) and len(req[k]) > 0, f"{iid}: empty requirements_and_tools.{k}"

        prob = rm["problem_meaning_and_scope"]
        assert prob.get("meaning")
        assert isinstance(prob.get("tested_content"), list) and len(prob["tested_content"]) > 0
        assert isinstance(prob.get("subproblems_or_tracks"), list) and len(prob["subproblems_or_tracks"]) > 0

        frontiers = rm["frontier_approaches"]
        assert isinstance(frontiers, list) and len(frontiers) > 0
        for f in frontiers:
            assert f.get("name") and f.get("source") and f.get("formula") and f.get("theoretical_limit") and f.get("status")

        hyp = rm["hypothesis_a"]
        for k in ("id", "title", "what", "why", "how", "expected_gain", "go_gate", "kill_gate"):
            assert hyp.get(k), f"{iid}: empty hypothesis_a.{k}"

        fb = rm["fallback_plan"]
        for k in ("id", "trigger", "what", "why", "how", "next_branch"):
            assert fb.get(k), f"{iid}: empty fallback_plan.{k}"

        disc = rm["discrepancy_feedback"]
        assert isinstance(disc.get("records"), list) and len(disc["records"]) > 0
        for rec in disc["records"]:
            for k in ("round_or_date", "predicted", "actual", "delta", "root_cause", "model_or_policy_update"):
                assert rec.get(k), f"{iid}: empty discrepancy record.{k}"
        assert disc.get("optimization_incorporation")

        maze = rm["maze_state"]
        assert maze.get("current_node")
        assert maze.get("active_branch")
        assert maze.get("fallback_branch")
        assert isinstance(maze.get("pruned_dead_ends"), list)
        assert isinstance(maze.get("zero_gain_streak"), int)

        if iid in TIER1_MAZE_EXPECTED:
            for k, v in TIER1_MAZE_EXPECTED[iid].items():
                assert maze[k] == v, f"{iid}: maze_state.{k} expected {v!r}, got {maze[k]!r}"
        else:
            assert maze["active_branch"] == hyp["id"]
            assert maze["fallback_branch"] == fb["id"]
            assert maze["zero_gain_streak"] == 0


def test_rendered_html_and_readme_roadmaps():
    data = load_data()
    html = build_html(data)
    readme = build_readme(data)

    assert "Active Roadmaps (12)" in html
    assert 'data-filter="active_roadmap"' in html
    assert '<section id="roadmaps"' in html
    assert "<script src=" not in html.lower()
    assert 'rel="stylesheet"' not in html.lower()

    for iid in EXPECTED_ACTIVE_IDS:
        assert f'id="roadmap-{iid}"' in html
        assert f"`{iid}`" in readme

    assert html.count('class="fishbone-svg"') == 12
    assert html.count("[1] Requirements &amp; Allowed Languages/Tools") == 12
    assert html.count("[2] Problem Meaning &amp; Tested Content") == 12
    assert html.count("[3] Frontier Approaches, Formulas &amp; Theoretical Limits") == 12
    assert html.count("[4] Next-Round Hypothesis A &amp; Rationale") == 12
    assert html.count("[5] Fallback Plan &amp; Rationale") == 12
    assert html.count("[6] Prediction-vs-Actual Discrepancy -&gt; Model Optimization") == 12
    assert "## Active AI Competitions — What / Why / How Roadmaps" in readme
    assert "minmax(min(360px,100%),1fr)" in html
    assert "minmax(min(340px,100%),1fr)" in html
    assert "minmax(min(320px,100%),1fr)" in html


def test_inline_script_json_escapes_script_breakout():
    import copy

    data = copy.deepcopy(load_data())
    payload = "</script><script>window.__XSS=1;</script>"
    target = next(it for it in data["items"] if it.get("is_active_ai_competition"))
    target["roadmap"]["what_why_how"]["what"] = f"Objective {payload}"
    target["notes"] = f"Notes {payload}"

    rendered = build_html(data)
    script_start = rendered.index("<script>")
    script_end = rendered.rindex("</script>")
    script_body = rendered[script_start + len("<script>") : script_end]

    assert "</script>" not in script_body.lower()
    assert "\\u003c/script\\u003e" in script_body
    assert "window.__XSS=1;" in script_body  # still present as JSON string data, never unescaped tag
    assert rendered.count("<script>") == 1
    assert rendered.count("</script>") == 1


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
