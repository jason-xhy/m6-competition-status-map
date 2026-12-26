"""Tests for competition status map schema, bilingual roadmaps, Fastest-Maze parity, PII/IP hygiene, and deterministic build."""
from __future__ import annotations

import copy
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_status_map import build_html, build_readme, load_data
from scripts.verify_delivery_gate import check_delivery_gate

DIRECTOR_ROOT = pathlib.Path.home() / ".local" / "share" / "compete-director"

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

VALID_NODE_STATUSES = {
    "ACTIVE",
    "VERIFIED_ADVANCE",
    "TRIED_HOLD",
    "OPEN",
    "BACKTRACKED",
    "PRUNED_DEAD_END",
    "SATURATED",
    "PROVED_IMPOSSIBLE",
}
VALID_EDGE_STATUSES = {"OPEN", "ACTIVE", "VERIFIED_ADVANCE", "BACKTRACKED", "PRUNED_DEAD_END"}
NODE_DETAIL_KEYS = (
    "problem_analysis",
    "approach_route",
    "difficulties_bottlenecks",
    "theoretical_bounds",
    "results",
    "reasons",
)
IP_FILENAME_RE = re.compile(r"\b[\w-]+\.(?:v|sv|vhd|gbr|epro|bit)\b")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _assert_localized_text(val: object, ctx: str, *, require_cjk_in_zh: bool = True) -> None:
    assert isinstance(val, dict), f"{ctx}: expected LocalizedText dict, got {type(val).__name__}"
    for lang in ("zh", "en"):
        s = val.get(lang)
        assert isinstance(s, str) and s.strip(), f"{ctx}.{lang}: must be non-empty string"
    if require_cjk_in_zh:
        assert CJK_RE.search(val["zh"]), f"{ctx}.zh: expected Chinese text, got {val['zh']!r}"


def test_status_map_integrity_and_no_pii():
    data = load_data()
    items = data["items"]
    assert len(items) == 28
    ids = [it["id"] for it in items]
    assert len(set(ids)) == 28
    for required_id in (
        "frontieror-challenge",
        "cloud9-jetbrains-2026",
        "kaggle-quantum-circuit",
        "kaggle-petfinder-ai-fur-good",
        "kaggle-name-that-llm",
        "kaggle-squares-in-squares",
        "kaggle-santa-2026",
        "kaggle-generalist-gaming-agent",
        "kaggle-novartis-breastcancer",
        "zindi-amd-physical-ai-safety",
        "zindi-itu-ai-agents-ran",
        "twilio-voice-ai-hackathon",
        "ieee-ebl-2027",
        "ieee-ies-genai-2027",
    ):
        assert required_id in ids

    for it in items:
        assert 0 <= it["progress_pct"] <= 100
        assert it["status"]

    assert (ROOT / "docs" / ".nojekyll").exists(), "Missing docs/.nojekyll for GitHub Pages"

    raw_json = (ROOT / "data" / "competitions.json").read_text(encoding="utf-8")
    readme = build_readme(data)
    html = build_html(data)
    assert (ROOT / "README.md").read_text(encoding="utf-8") == readme
    assert (ROOT / "docs" / "index.html").read_text(encoding="utf-8") == html

    for forbidden in ("/Users/", "@gmail.com", "176", "186"):
        assert forbidden not in raw_json, f"Forbidden {forbidden!r} in data/competitions.json"
        assert forbidden not in readme, f"Forbidden {forbidden!r} in README.md"
        assert forbidden not in html, f"Forbidden {forbidden!r} in docs/index.html"

    assert IP_FILENAME_RE.findall(raw_json) == []
    assert IP_FILENAME_RE.findall(readme) == []
    assert IP_FILENAME_RE.findall(html) == []

    for expected in ("#162 / 1,109", "1.034134", "1.83875", "33.81753", "#9,011 / 11,557"):
        assert expected in readme
        assert expected in html


def test_all_28_items_have_bilingual_i18n():
    data = load_data()
    items = data["items"]
    assert len(items) == 28

    for it in items:
        iid = it["id"]
        i18n = it.get("i18n")
        assert isinstance(i18n, dict), f"{iid}: missing i18n dict"
        for lang in ("zh", "en"):
            loc = i18n.get(lang)
            assert isinstance(loc, dict), f"{iid}: missing i18n.{lang}"
            for key in ("name", "platform", "prize_or_grant", "deadline_bj", "project", "notes"):
                val = loc.get(key)
                assert isinstance(val, str) and val.strip(), f"{iid}: empty i18n.{lang}.{key}"
            if it.get("public_rank"):
                assert isinstance(loc.get("public_rank"), str) and loc["public_rank"].strip(), (
                    f"{iid}: empty i18n.{lang}.public_rank"
                )
        assert CJK_RE.search(i18n["zh"]["notes"]), f"{iid}: i18n.zh.notes should contain Chinese text"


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

        # Backwards-compatible legacy fields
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

        # Bilingual roadmap summaries (R1)
        wwh_i18n = rm.get("what_why_how_i18n")
        assert isinstance(wwh_i18n, dict), f"{iid}: missing what_why_how_i18n"
        for lang in ("zh", "en"):
            loc = wwh_i18n.get(lang)
            assert isinstance(loc, dict), f"{iid}: missing what_why_how_i18n.{lang}"
            for k in ("what", "why", "how"):
                assert isinstance(loc.get(k), str) and loc[k].strip(), f"{iid}: empty what_why_how_i18n.{lang}.{k}"
                if lang == "zh":
                    assert CJK_RE.search(loc[k]), f"{iid}: what_why_how_i18n.zh.{k} must contain Chinese text"

        ctx_i18n = rm.get("context_i18n")
        assert isinstance(ctx_i18n, dict), f"{iid}: missing context_i18n"
        for lang in ("zh", "en"):
            ctx = ctx_i18n.get(lang)
            assert isinstance(ctx, dict), f"{iid}: missing context_i18n.{lang}"
            assert isinstance(ctx.get("meaning"), str) and ctx["meaning"].strip(), f"{iid}: empty context_i18n.{lang}.meaning"
            if lang == "zh":
                assert CJK_RE.search(ctx["meaning"]), f"{iid}: context_i18n.zh.meaning must contain Chinese text"
            for list_k in (
                "rules",
                "allowed_languages_tools",
                "hard_limits",
                "disallowed",
                "tested_content",
                "subproblems_or_tracks",
            ):
                lst = ctx.get(list_k)
                assert isinstance(lst, list) and len(lst) > 0, f"{iid}: empty context_i18n.{lang}.{list_k}"
                assert all(isinstance(x, str) and x.strip() for x in lst), f"{iid}: blank entry in context_i18n.{lang}.{list_k}"

        # Plain-language math explainers (R4)
        explainers = rm.get("math_explainers")
        assert isinstance(explainers, list) and len(explainers) >= 2, f"{iid}: expected >= 2 math_explainers"
        explainer_ids: set[str] = set()
        for ex in explainers:
            ex_id = ex.get("id")
            assert isinstance(ex_id, str) and ex_id.strip(), f"{iid}: math_explainer missing id"
            assert ex_id not in explainer_ids, f"{iid}: duplicate math_explainer id {ex_id!r}"
            explainer_ids.add(ex_id)
            assert isinstance(ex.get("formula"), str) and ex["formula"].strip(), f"{iid}: {ex_id} missing formula"
            _assert_localized_text(ex.get("concept"), f"{iid}.math_explainers[{ex_id}].concept")
            _assert_localized_text(ex.get("plain_meaning"), f"{iid}.math_explainers[{ex_id}].plain_meaning")
            _assert_localized_text(ex.get("why_it_matters"), f"{iid}.math_explainers[{ex_id}].why_it_matters")

        # Interactive roadmap nodes (R2)
        nodes = rm.get("nodes")
        assert isinstance(nodes, list) and len(nodes) >= 4, f"{iid}: expected >= 4 nodes"
        node_ids: set[str] = set()
        tried_count = 0
        untried_count = 0
        nodes_by_edge_id: dict[str, dict] = {}
        for node in nodes:
            nid = node.get("id")
            assert isinstance(nid, str) and nid.strip(), f"{iid}: node missing id"
            assert nid not in node_ids, f"{iid}: duplicate node id {nid!r}"
            node_ids.add(nid)

            status = node.get("status")
            assert status in VALID_NODE_STATUSES, f"{iid}.{nid}: invalid node status {status!r}"
            tried = node.get("tried")
            assert isinstance(tried, bool), f"{iid}.{nid}: tried must be bool"
            if status == "BACKTRACKED":
                assert tried is True, f"{iid}.{nid}: BACKTRACKED node must have tried=True"
            if status == "OPEN":
                assert tried is False, f"{iid}.{nid}: OPEN node must have tried=False"
            else:
                assert tried is True, f"{iid}.{nid}: only OPEN nodes may have tried=False (got status={status!r})"
            if tried:
                tried_count += 1
            else:
                untried_count += 1

            _assert_localized_text(node.get("title"), f"{iid}.nodes[{nid}].title", require_cjk_in_zh=False)
            assert CJK_RE.search(node["title"]["zh"]), f"{iid}.nodes[{nid}].title.zh must contain Chinese text"
            _assert_localized_text(node.get("short_summary"), f"{iid}.nodes[{nid}].short_summary")

            details = node.get("details")
            assert isinstance(details, dict), f"{iid}.{nid}: missing details dict"
            for dk in NODE_DETAIL_KEYS:
                _assert_localized_text(details.get(dk), f"{iid}.nodes[{nid}].details.{dk}")

            for ref in node.get("formula_refs") or []:
                assert ref in explainer_ids, f"{iid}.{nid}: unknown formula_ref {ref!r}"

            edge_id = node.get("edge_id")
            if edge_id is not None:
                assert isinstance(edge_id, str) and edge_id.strip()
                nodes_by_edge_id[edge_id] = node

        assert tried_count >= 1, f"{iid}: expected >= 1 tried node"
        assert untried_count >= 1, f"{iid}: expected >= 1 untried node"

        # Fastest-Maze synced state (R3)
        maze = rm["maze_state"]
        assert maze.get("current_node")
        if not maze.get("reopen_phase0_recommended"):
            assert maze.get("active_branch")
            assert maze.get("active_edge_id")
        assert isinstance(maze.get("pruned_dead_ends"), list)
        assert isinstance(maze.get("zero_gain_streak"), int)
        assert maze.get("slug") == it["director_slug"]
        assert isinstance(maze.get("ledger_backed"), bool)
        assert maze.get("direction") in {"higher", "lower"}
        assert isinstance(maze.get("reopen_phase0_recommended"), bool)
        assert isinstance(maze.get("updated_at"), str) and maze["updated_at"].strip()
        _assert_localized_text(maze.get("current_action_summary"), f"{iid}.maze_state.current_action_summary")
        if maze.get("advisory"):
            _assert_localized_text(maze.get("advisory_i18n"), f"{iid}.maze_state.advisory_i18n")

        edges = maze.get("edges")
        assert isinstance(edges, list) and len(edges) > 0, f"{iid}: maze_state.edges must be non-empty"
        edges_by_id: dict[str, dict] = {}
        for edge in edges:
            eid = edge.get("edge_id")
            assert isinstance(eid, str) and eid.strip()
            edges_by_id[eid] = edge
            assert edge.get("status") in VALID_EDGE_STATUSES, f"{iid}.{eid}: invalid edge status"
            _assert_localized_text(edge.get("description_i18n"), f"{iid}.edges[{eid}].description_i18n")
            if edge.get("go_gate"):
                _assert_localized_text(edge.get("go_gate_i18n"), f"{iid}.edges[{eid}].go_gate_i18n")
            if edge.get("kill_gate"):
                _assert_localized_text(edge.get("kill_gate_i18n"), f"{iid}.edges[{eid}].kill_gate_i18n")
            for num_k in (
                "expected_gain",
                "estimated_cost",
                "risk_penalty",
                "calibration_bias",
                "delta_s_cal",
                "h_rem",
                "eff_gain",
                "priority",
            ):
                assert isinstance(edge.get(num_k), (int, float)) and not isinstance(edge.get(num_k), bool), (
                    f"{iid}.edges[{eid}].{num_k} must be numeric"
                )
            # Reconcile edge -> node
            assert eid in nodes_by_edge_id, f"{iid}: maze edge {eid!r} missing corresponding node in roadmap.nodes"
            matched_node = nodes_by_edge_id[eid]
            if edge["status"] == "OPEN":
                assert matched_node["status"] == "OPEN" and matched_node["tried"] is False
            else:
                assert matched_node["tried"] is True
                if edge["status"] != "PRUNED_DEAD_END":
                    assert matched_node["status"] == edge["status"]
                else:
                    assert matched_node["status"] in {"PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE"}

        for d_rec in maze.get("discrepancies") or []:
            _assert_localized_text(d_rec.get("root_cause_i18n"), f"{iid}.maze_state.discrepancies.root_cause_i18n")
            _assert_localized_text(d_rec.get("policy_update_i18n"), f"{iid}.maze_state.discrepancies.policy_update_i18n")

        for p_rec in maze.get("pruned_dead_end_details") or []:
            _assert_localized_text(p_rec.get("reason_i18n"), f"{iid}.maze_state.pruned_dead_end_details.reason_i18n")

        if iid in TIER1_MAZE_EXPECTED:
            for k, v in TIER1_MAZE_EXPECTED[iid].items():
                assert maze[k] == v, f"{iid}: maze_state.{k} expected {v!r}, got {maze[k]!r}"
        else:
            assert maze["active_branch"] == hyp["id"]
            assert maze["fallback_branch"] == fb["id"]
            assert maze["zero_gain_streak"] == 0

        # Live parity check against local compete-director maze_state.json when available
        live_maze_file = DIRECTOR_ROOT / "competitions" / it["director_slug"] / "maze_state.json"
        if live_maze_file.exists():
            live_maze = json.loads(live_maze_file.read_text(encoding="utf-8"))
            for key in (
                "slug",
                "ledger_backed",
                "direction",
                "current_node",
                "target_score",
                "best_verified_score",
                "active_edge_id",
                "fallback_edge_id",
                "active_branch",
                "fallback_branch",
                "reopen_phase0_recommended",
            ):
                assert maze.get(key) == live_maze.get(key), (
                    f"{iid}: synced maze_state.{key}={maze.get(key)!r} != live {live_maze.get(key)!r}"
                )
            live_edges = live_maze.get("edges") or {}
            assert set(edges_by_id.keys()) == set(live_edges.keys()), f"{iid}: edge IDs out of sync with live maze_state.json"
            for eid, live_e in live_edges.items():
                assert edges_by_id[eid]["status"] == live_e["status"], f"{iid}.{eid}: edge status out of sync"
            assert len(maze.get("discrepancies") or []) == len(live_maze.get("discrepancies") or [])
            assert maze.get("calibration_by_family") == (live_maze.get("calibration_by_family") or {})


def test_rendered_html_and_readme_roadmaps():
    data = load_data()
    html = build_html(data)
    readme = build_readme(data)

    assert '<html lang="zh-CN">' in html
    assert 'id="lang-toggle"' in html
    assert 'data-lang="zh"' in html
    assert 'data-lang="en"' in html
    assert 'data-filter="active_roadmap"' in html
    assert "(12)" in html
    assert '<section id="roadmaps"' in html
    assert "<script src=" not in html.lower()
    assert 'rel="stylesheet"' not in html.lower()

    for marker in ("rm-node", "rm-node-toggle", "rm-node-body", "maze-panel", "math-panel"):
        assert marker in html, f"Expected UI marker {marker!r} in docs/index.html"

    # Legacy English-only [3]-[6] section headings must not be pre-rendered in initial HTML
    for legacy_heading in (
        "<h4>[1] Requirements &amp; Allowed Languages/Tools</h4>",
        "<h4>[2] Problem Meaning &amp; Tested Content</h4>",
        "<h4>[3] Frontier Approaches, Formulas &amp; Theoretical Limits</h4>",
        "<h4>[4] Next-Round Hypothesis A &amp; Rationale</h4>",
        "<h4>[5] Fallback Plan &amp; Rationale</h4>",
        "<h4>[6] Prediction-vs-Actual Discrepancy -&gt; Model Optimization</h4>",
    ):
        assert legacy_heading not in html, f"Legacy English heading leaked into HTML: {legacy_heading}"

    for iid in EXPECTED_ACTIVE_IDS:
        assert f'"{iid}"' in html
        assert f"`{iid}`" in readme

    assert "## Active AI Competitions — What / Why / How Roadmaps" in readme


def test_inline_script_json_escapes_script_breakout():
    data = copy.deepcopy(load_data())
    payload = "</script><script>window.__XSS=1;</script>"
    target = next(it for it in data["items"] if it.get("is_active_ai_competition"))
    target["roadmap"]["what_why_how"]["what"] = f"Objective {payload}"
    target["notes"] = f"Notes {payload}"
    if isinstance(target.get("i18n"), dict) and isinstance(target["i18n"].get("zh"), dict):
        target["i18n"]["zh"]["notes"] = f"中文备注 {payload}"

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
