"""Black-box acceptance tests for scripts/sync_maze_state.py."""
from __future__ import annotations

import copy
import json
import math
import pathlib
import re
import subprocess
import sys
from typing import Any

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SYNC_SCRIPT = ROOT / "scripts" / "sync_maze_state.py"
REAL_COMPETITIONS_JSON = ROOT / "data" / "competitions.json"
REAL_DIRECTOR_ROOT = pathlib.Path.home() / ".local" / "share" / "compete-director"

IP_FILENAME_RE = re.compile(r"\b[\w-]+\.(?:v|sv|vhd|gbr|epro|bit)\b")


def _run_sync(
    competitions_json: pathlib.Path,
    director_root: pathlib.Path,
    *,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(SYNC_SCRIPT),
        "--competitions-json",
        str(competitions_json),
        "--director-root",
        str(director_root),
    ]
    if check:
        cmd.append("--check")
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _base_maze(
    *,
    slug: str = "frontieror",
    ledger_backed: bool = True,
    direction: str = "higher",
    current_node: str = "NODE_0",
    target_score: float | None = 1.045,
    best_verified_score: float | None = 1.0341,
    active_edge_id: str | None = "EDGE_ACTIVE",
    fallback_edge_id: str | None = "EDGE_OPEN",
    reopen_phase0_recommended: bool = False,
    advisory: str | None = None,
    edges: dict[str, Any] | None = None,
    discrepancies: list[dict[str, Any]] | None = None,
    calibration_by_family: dict[str, Any] | None = None,
    pruned_dead_ends: list[dict[str, Any]] | None = None,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if edges is None:
        edges = {
            "EDGE_ACTIVE": {
                "edge_id": "EDGE_ACTIVE",
                "parent_node": current_node,
                "target_node": "TARGET_ACTIVE",
                "paradigm_id": "EDGE_ACTIVE",
                "family_or_lever": "fam_a",
                "description": "Active hypothesis edge",
                "expected_gain": 0.015,
                "estimated_cost": 1.0,
                "risk_penalty": 0.0,
                "status": "ACTIVE",
                "go_gate": "CV > 1.04",
                "kill_gate": "CV < 1.03",
                "fallback_edge_id": fallback_edge_id,
                "evidence_refs": ["R1"],
                "requires_phase0_reopen": False,
            },
            "EDGE_OPEN": {
                "edge_id": "EDGE_OPEN",
                "parent_node": current_node,
                "target_node": "TARGET_OPEN",
                "paradigm_id": "EDGE_OPEN",
                "family_or_lever": "fam_b",
                "description": "Queued fallback edge",
                "expected_gain": 0.012,
                "estimated_cost": 2.0,
                "risk_penalty": 0.25,
                "status": "OPEN",
                "go_gate": "Primary stalls",
                "kill_gate": "",
                "fallback_edge_id": None,
                "evidence_refs": [],
                "requires_phase0_reopen": reopen_phase0_recommended,
            },
        }
    return {
        "schema_version": 1,
        "slug": slug,
        "ledger_backed": ledger_backed,
        "direction": direction,
        "current_node": current_node,
        "target_score": target_score,
        "best_verified_score": best_verified_score,
        "active_edge_id": active_edge_id,
        "fallback_edge_id": fallback_edge_id,
        "active_branch": active_edge_id,
        "fallback_branch": fallback_edge_id,
        "reopen_phase0_recommended": reopen_phase0_recommended,
        "advisory": advisory,
        "edges": edges,
        "discrepancies": discrepancies or [],
        "calibration_by_family": calibration_by_family or {},
        "pruned_dead_ends": pruned_dead_ends or [],
        "history": history or [{"timestamp": "2026-12-26T10:00:00Z", "event": "init"}],
        "updated_at": "2026-12-26T10:24:06Z",
    }


def _write_director_fixture(
    director_root: pathlib.Path,
    slug: str,
    maze_data: dict[str, Any],
    state_data: dict[str, Any] | None = None,
) -> None:
    comp_dir = director_root / "competitions" / slug
    comp_dir.mkdir(parents=True, exist_ok=True)
    (comp_dir / "maze_state.json").write_text(json.dumps(maze_data, indent=2), encoding="utf-8")
    if state_data is not None:
        (comp_dir / "state.json").write_text(json.dumps(state_data, indent=2), encoding="utf-8")


def _setup_temp_env(
    tmp_path: pathlib.Path,
    *,
    target_comp_id: str = "frontieror-challenge",
    nodes: list[dict[str, Any]] | None = None,
    maze_state_overrides: dict[str, Any] | None = None,
    item_mutator: Any = None,
) -> tuple[pathlib.Path, pathlib.Path, dict[str, Any]]:
    """Create a temp copy of all 28 items (12 active) and seeded director fixtures for all 12 slugs."""
    payload = copy.deepcopy(json.loads(REAL_COMPETITIONS_JSON.read_text(encoding="utf-8")))
    dir_root = tmp_path / "director"

    target_item: dict[str, Any] | None = None
    for it in payload["items"]:
        if not it.get("is_active_ai_competition"):
            continue
        slug = it["director_slug"]
        _write_director_fixture(
            dir_root,
            slug,
            _base_maze(slug=slug, ledger_backed=(slug in {"frontieror", "quantumai", "name-that-llm"})),
            state_data=(
                {"active_paradigm": "EDGE_ACTIVE", "paradigm_states": {"EDGE_ACTIVE": {"status": "ACTIVE", "zero_gain_streak": 0}}}
                if slug in {"frontieror", "quantumai", "name-that-llm"}
                else None
            ),
        )
        if it["id"] == target_comp_id:
            target_item = it
            if nodes is not None:
                it["roadmap"]["nodes"] = nodes
            if maze_state_overrides:
                it["roadmap"]["maze_state"].update(maze_state_overrides)
            if item_mutator is not None:
                item_mutator(it)

    assert target_item is not None
    comp_file = tmp_path / "competitions.json"
    comp_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return comp_file, dir_root, payload


def _get_item(comp_file: pathlib.Path, comp_id: str) -> dict[str, Any]:
    data = json.loads(comp_file.read_text(encoding="utf-8"))
    return next(it for it in data["items"] if it["id"] == comp_id)


def test_tier1_zero_gain_streak_extraction_and_fallbacks(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(tmp_path, target_comp_id="frontieror-challenge")

    # 1. Tier-1 active_paradigm present in state.json -> extracts exact zero_gain_streak
    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(),
        state_data={
            "active_paradigm": "EDGE_ACTIVE",
            "paradigm_states": {
                "EDGE_ACTIVE": {"status": "ACTIVE", "zero_gain_streak": 2},
            },
        },
    )
    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    assert _get_item(comp_file, "frontieror-challenge")["roadmap"]["maze_state"]["zero_gain_streak"] == 2

    # 2. Tier-1 active_paradigm is None -> fallback cleanly to 0 without KeyError
    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(active_edge_id=None, fallback_edge_id=None, reopen_phase0_recommended=True, edges={}),
        state_data={
            "active_paradigm": None,
            "paradigm_states": {"EDGE_ACTIVE": {"status": "STALLED", "zero_gain_streak": 2}},
        },
    )
    res2 = _run_sync(comp_file, dir_root)
    assert res2.returncode == 0, res2.stderr
    assert _get_item(comp_file, "frontieror-challenge")["roadmap"]["maze_state"]["zero_gain_streak"] == 0

    # 3. Tier-2 (ledger_backed=False, no state.json) -> fallback cleanly to 0
    _write_director_fixture(
        dir_root,
        "squares-in-squares",
        _base_maze(slug="squares-in-squares", ledger_backed=False, direction="lower", target_score=23.5, best_verified_score=24.5),
        state_data=None,
    )
    res3 = _run_sync(comp_file, dir_root)
    assert res3.returncode == 0, res3.stderr
    assert _get_item(comp_file, "kaggle-squares-in-squares")["roadmap"]["maze_state"]["zero_gain_streak"] == 0


def test_score_edge_priority_higher_vs_lower_and_null_scores(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(tmp_path)

    # Case A: direction == "higher" with calibration bias
    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(
            slug="frontieror",
            direction="higher",
            target_score=1.050,
            best_verified_score=1.030,  # raw_gap = 0.020
            calibration_by_family={"fam_a": {"bias": -0.005, "count": 1, "last_delta": -0.005, "alpha": 0.5}},
            edges={
                "EDGE_A": {
                    "edge_id": "EDGE_A",
                    "parent_node": "N0",
                    "target_node": "N1",
                    "paradigm_id": "EDGE_A",
                    "family_or_lever": "fam_a",
                    "description": "Higher test",
                    "expected_gain": 0.015,  # delta_s_cal = 0.015 - 0.005 = 0.010
                    "estimated_cost": 2.0,
                    "risk_penalty": 0.25,  # eff_gain = 0.010 / (2.0 * 1.25) = 0.004
                    "status": "ACTIVE",
                    "go_gate": "",
                    "kill_gate": "",
                    "fallback_edge_id": None,
                    "evidence_refs": [],
                    "requires_phase0_reopen": False,
                }
            },
        ),
    )

    # Case B: direction == "lower" (lower is better, raw_gap = best_verified_score - target_score)
    _write_director_fixture(
        dir_root,
        "squares-in-squares",
        _base_maze(
            slug="squares-in-squares",
            ledger_backed=False,
            direction="lower",
            target_score=20.0,
            best_verified_score=24.0,  # raw_gap = 24.0 - 20.0 = 4.0
            calibration_by_family={"fam_lo": {"bias": 0.5, "count": 1, "last_delta": 0.5, "alpha": 0.5}},
            discrepancies=[
                {
                    "timestamp": "2026-12-26T10:00:00Z",
                    "round_id": "R1",
                    "edge_id": "EDGE_LO",
                    "family_or_lever": "fam_lo",
                    "predicted_score": 21.0,
                    "actual_score": 22.0,
                    "signed_delta": -1.0,
                    "root_cause": "Proxy underestimated overlaps",
                    "policy_update": "Apply interval gate",
                }
            ],
            edges={
                "EDGE_LO": {
                    "edge_id": "EDGE_LO",
                    "parent_node": "N0",
                    "target_node": "N1",
                    "paradigm_id": "EDGE_LO",
                    "family_or_lever": "fam_lo",
                    "description": "Lower test",
                    "expected_gain": 2.5,  # delta_s_cal = 2.5 + 0.5 = 3.0
                    "estimated_cost": 1.0,
                    "risk_penalty": 0.0,  # eff_gain = 3.0
                    "status": "ACTIVE",
                    "go_gate": "",
                    "kill_gate": "",
                    "fallback_edge_id": None,
                    "evidence_refs": [],
                    "requires_phase0_reopen": False,
                },
            },
        ),
    )

    # Case C: best_verified_score / target_score is None -> h_rem = 0.0 if delta_s_cal > 0 else 1.0
    _write_director_fixture(
        dir_root,
        "modelscope-2027",
        _base_maze(
            slug="modelscope-2027",
            ledger_backed=False,
            direction="higher",
            target_score=None,
            best_verified_score=None,
            edges={
                "E_POS": {
                    "edge_id": "E_POS",
                    "parent_node": "N0",
                    "target_node": "N1",
                    "paradigm_id": "E_POS",
                    "family_or_lever": "f1",
                    "description": "pos",
                    "expected_gain": 1.0,
                    "estimated_cost": 1.0,
                    "risk_penalty": 0.0,
                    "status": "ACTIVE",
                    "go_gate": "",
                    "kill_gate": "",
                    "fallback_edge_id": None,
                    "evidence_refs": [],
                    "requires_phase0_reopen": False,
                },
                "E_ZERO": {
                    "edge_id": "E_ZERO",
                    "parent_node": "N0",
                    "target_node": "N2",
                    "paradigm_id": "E_ZERO",
                    "family_or_lever": "f2",
                    "description": "zero",
                    "expected_gain": 0.0,
                    "estimated_cost": 1.0,
                    "risk_penalty": 0.0,
                    "status": "OPEN",
                    "go_gate": "",
                    "kill_gate": "",
                    "fallback_edge_id": None,
                    "evidence_refs": [],
                    "requires_phase0_reopen": False,
                },
            },
        ),
    )

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr

    edge_hi = _get_item(comp_file, "frontieror-challenge")["roadmap"]["maze_state"]["edges"][0]
    assert math.isclose(edge_hi["calibration_bias"], -0.005, rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(edge_hi["delta_s_cal"], 0.010, rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(edge_hi["h_rem"], 0.5, rel_tol=1e-7, abs_tol=1e-7)
    assert math.isclose(edge_hi["eff_gain"], 0.004, rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(edge_hi["priority"], 0.004 - 0.25 * 0.5, rel_tol=1e-7, abs_tol=1e-7)

    maze_lo = _get_item(comp_file, "kaggle-squares-in-squares")["roadmap"]["maze_state"]
    e_lo = maze_lo["edges"][0]
    assert math.isclose(e_lo["delta_s_cal"], 3.0, rel_tol=1e-9)
    assert math.isclose(e_lo["h_rem"], 0.25, rel_tol=1e-7)
    assert math.isclose(e_lo["eff_gain"], 3.0, rel_tol=1e-9)
    assert math.isclose(e_lo["priority"], 3.0 - 0.25 * 0.25, rel_tol=1e-7)
    assert maze_lo["discrepancies"][0]["signed_delta"] == -1.0

    edges_none = {
        e["edge_id"]: e for e in _get_item(comp_file, "modelscope-2027")["roadmap"]["maze_state"]["edges"]
    }
    assert edges_none["E_POS"]["h_rem"] == 0.0
    assert edges_none["E_ZERO"]["h_rem"] == 1.0


def test_null_active_and_fallback_edges_reopen_phase0(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(tmp_path, target_comp_id="frontieror-challenge")
    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(
            active_edge_id=None,
            fallback_edge_id=None,
            reopen_phase0_recommended=True,
            advisory="Feasible frontier exhausted; run reopen-phase0.",
            edges={
                "DEAD_E": {
                    "edge_id": "DEAD_E",
                    "parent_node": "NODE_0",
                    "target_node": "DEAD_T",
                    "paradigm_id": "DEAD_E",
                    "family_or_lever": "fam_dead",
                    "description": "Dead edge",
                    "expected_gain": 0.0,
                    "estimated_cost": 1.0,
                    "risk_penalty": 1.0,
                    "status": "PRUNED_DEAD_END",
                    "go_gate": "",
                    "kill_gate": "",
                    "fallback_edge_id": None,
                    "evidence_refs": [],
                    "requires_phase0_reopen": False,
                }
            },
            pruned_dead_ends=[{"edge_id": "DEAD_E", "reason": "STALLED", "timestamp": "2026-12-26T10:00:00Z"}],
        ),
    )

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    maze = _get_item(comp_file, "frontieror-challenge")["roadmap"]["maze_state"]
    assert maze["active_edge_id"] is None
    assert maze["fallback_edge_id"] is None
    assert maze["active_branch"] is None
    assert maze["fallback_branch"] is None
    assert maze["reopen_phase0_recommended"] is True
    assert maze["zero_gain_streak"] == 0


def test_recursive_sanitization_strips_paths_and_fails_closed_on_forbidden_tokens(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(tmp_path, target_comp_id="frontieror-challenge")

    # 1. Local /Users/... paths across history, advisory, discrepancies, pruned_dead_ends, edges must be stripped
    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(
            advisory="Read /Users/alice/private/note.md before retry",
            history=[
                {
                    "timestamp": "2026-12-26T10:00:00Z",
                    "event": "init_from_status_map",
                    "source": "/Users/alice/Documents/js/m6-competition-status-map/data/competitions.json",
                }
            ],
            discrepancies=[
                {
                    "timestamp": "2026-12-26T10:01:00Z",
                    "round_id": "R1",
                    "edge_id": "EDGE_ACTIVE",
                    "family_or_lever": "fam_a",
                    "predicted_score": 1.04,
                    "actual_score": 1.03,
                    "signed_delta": -0.01,
                    "root_cause": "Log at /Users/alice/tmp/run.log showed timeout",
                    "policy_update": "Moved config to /Users/alice/config.yaml",
                }
            ],
            pruned_dead_ends=[
                {
                    "edge_id": "EDGE_DEAD",
                    "reason": "Failed per /Users/alice/report.txt",
                    "timestamp": "2026-12-26T10:02:00Z",
                }
            ],
        ),
    )

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    raw_out = comp_file.read_text(encoding="utf-8")
    assert "/Users/" not in raw_out, "sync_maze_state.py leaked /Users/ path into competitions.json"

    # 2. Forbidden tokens (@gmail.com, 176, 186, hardware IP filenames) must fail closed
    for label, bad_text in (
        ("email", "contact dev@gmail.com for key"),
        ("num176", "port 176 unreachable"),
        ("num186", "node 186 failed"),
        ("ip_file", "secret_alu_core.v failed synthesis"),
    ):
        before = comp_file.read_text(encoding="utf-8")
        _write_director_fixture(
            dir_root,
            "frontieror",
            _base_maze(advisory=bad_text),
        )
        bad_res = _run_sync(comp_file, dir_root)
        assert bad_res.returncode != 0, f"Expected fail-closed non-zero exit for {label} ({bad_text!r})"
        assert comp_file.read_text(encoding="utf-8") == before, (
            f"competitions.json was modified despite fail-closed error for {label}"
        )


def test_preserves_i18n_and_reconciles_nodes_against_edge_statuses(tmp_path: pathlib.Path) -> None:
    preset_nodes = [
        {
            "id": "E_OPEN",
            "edge_id": "E_OPEN",
            "stage_order": 1,
            "tried": True,  # deliberately stale -> should become False for OPEN
            "status": "ACTIVE",
            "title": {"zh": "开放节点", "en": "Open Node"},
            "short_summary": {"zh": "摘要", "en": "Summary"},
            "details": {
                "problem_analysis": {"zh": "分析", "en": "Analysis"},
                "approach_route": {"zh": "路线", "en": "Route"},
                "difficulties_bottlenecks": {"zh": "瓶颈", "en": "Bottlenecks"},
                "theoretical_bounds": {"zh": "上下界", "en": "Bounds"},
                "results": {"zh": "结果", "en": "Results"},
                "reasons": {"zh": "原因", "en": "Reasons"},
            },
        },
        {
            "id": "E_ACTIVE",
            "edge_id": "E_ACTIVE",
            "stage_order": 2,
            "tried": False,  # deliberately stale -> should become True for ACTIVE
            "status": "OPEN",
            "title": {"zh": "当前节点", "en": "Active Node"},
            "short_summary": {"zh": "摘要", "en": "Summary"},
            "details": {
                "problem_analysis": {"zh": "分析", "en": "Analysis"},
                "approach_route": {"zh": "路线", "en": "Route"},
                "difficulties_bottlenecks": {"zh": "瓶颈", "en": "Bottlenecks"},
                "theoretical_bounds": {"zh": "上下界", "en": "Bounds"},
                "results": {"zh": "结果", "en": "Results"},
                "reasons": {"zh": "原因", "en": "Reasons"},
            },
        },
        {
            "id": "E_VERIFIED",
            "edge_id": "E_VERIFIED",
            "stage_order": 3,
            "tried": False,
            "status": "OPEN",
            "title": {"zh": "已验证推进", "en": "Verified Advance"},
            "short_summary": {"zh": "摘要", "en": "Summary"},
            "details": {
                "problem_analysis": {"zh": "分析", "en": "Analysis"},
                "approach_route": {"zh": "路线", "en": "Route"},
                "difficulties_bottlenecks": {"zh": "瓶颈", "en": "Bottlenecks"},
                "theoretical_bounds": {"zh": "上下界", "en": "Bounds"},
                "results": {"zh": "结果", "en": "Results"},
                "reasons": {"zh": "原因", "en": "Reasons"},
            },
        },
        {
            "id": "E_BACKTRACKED",
            "edge_id": "E_BACKTRACKED",
            "stage_order": 4,
            "tried": False,
            "status": "OPEN",
            "title": {"zh": "已回退节点", "en": "Backtracked Node"},
            "short_summary": {"zh": "摘要", "en": "Summary"},
            "details": {
                "problem_analysis": {"zh": "分析", "en": "Analysis"},
                "approach_route": {"zh": "路线", "en": "Route"},
                "difficulties_bottlenecks": {"zh": "瓶颈", "en": "Bottlenecks"},
                "theoretical_bounds": {"zh": "上下界", "en": "Bounds"},
                "results": {"zh": "结果", "en": "Results"},
                "reasons": {"zh": "原因", "en": "Reasons"},
            },
        },
        {
            "id": "E_PRUNED",
            "edge_id": "E_PRUNED",
            "stage_order": 5,
            "tried": False,
            "status": "OPEN",
            "title": {"zh": "已剪枝节点", "en": "Pruned Node"},
            "short_summary": {"zh": "摘要", "en": "Summary"},
            "details": {
                "problem_analysis": {"zh": "分析", "en": "Analysis"},
                "approach_route": {"zh": "路线", "en": "Route"},
                "difficulties_bottlenecks": {"zh": "瓶颈", "en": "Bottlenecks"},
                "theoretical_bounds": {"zh": "上下界", "en": "Bounds"},
                "results": {"zh": "结果", "en": "Results"},
                "reasons": {"zh": "原因", "en": "Reasons"},
            },
        },
    ]

    def _mutate_item(it: dict[str, Any]) -> None:
        it["i18n"] = {"zh": {"notes": "中文备注"}, "en": {"notes": "EN notes"}}
        it["roadmap"]["what_why_how_i18n"] = {
            "zh": {"what": "目标", "why": "原因", "how": "方法"},
            "en": {"what": "What", "why": "Why", "how": "How"},
        }

    comp_file, dir_root, _ = _setup_temp_env(
        tmp_path,
        target_comp_id="frontieror-challenge",
        nodes=preset_nodes,
        maze_state_overrides={
            "current_action_summary": {"zh": "保留中文动作摘要", "en": "Preserve EN action summary"},
            "advisory_i18n": {"zh": "保留中文提醒", "en": "Preserve EN advisory"},
            "edges": [
                {
                    "edge_id": "E_ACTIVE",
                    "description_i18n": {"zh": "自定义中文描述", "en": "Custom EN desc"},
                    "go_gate_i18n": {"zh": "自定义推进条件", "en": "Custom EN go gate"},
                    "kill_gate_i18n": {"zh": "自定义终止条件", "en": "Custom EN kill gate"},
                }
            ],
            "discrepancies": [
                {
                    "timestamp": "2026-12-26T10:00:00Z",
                    "round_id": "R10",
                    "edge_id": "E_BACKTRACKED",
                    "root_cause_i18n": {"zh": "保留中文根因", "en": "Preserve EN root cause"},
                    "policy_update_i18n": {"zh": "保留中文策略更新", "en": "Preserve EN policy update"},
                }
            ],
            "pruned_dead_end_details": [
                {
                    "edge_id": "E_PRUNED",
                    "reason_i18n": {"zh": "保留中文剪枝原因", "en": "Preserve EN prune reason"},
                }
            ],
        },
        item_mutator=_mutate_item,
    )

    def _edge(eid: str, st: str) -> dict[str, Any]:
        return {
            "edge_id": eid,
            "parent_node": "NODE_0",
            "target_node": f"T_{eid}",
            "paradigm_id": eid,
            "family_or_lever": "fam",
            "description": f"Desc {eid}",
            "expected_gain": 0.01,
            "estimated_cost": 1.0,
            "risk_penalty": 0.0,
            "status": st,
            "go_gate": "Go" if eid == "E_ACTIVE" else "",
            "kill_gate": "Kill" if eid == "E_ACTIVE" else "",
            "fallback_edge_id": None,
            "evidence_refs": [],
            "requires_phase0_reopen": False,
        }

    _write_director_fixture(
        dir_root,
        "frontieror",
        _base_maze(
            active_edge_id="E_ACTIVE",
            fallback_edge_id="E_OPEN",
            advisory="Advisory text",
            edges={
                "E_OPEN": _edge("E_OPEN", "OPEN"),
                "E_ACTIVE": _edge("E_ACTIVE", "ACTIVE"),
                "E_VERIFIED": _edge("E_VERIFIED", "VERIFIED_ADVANCE"),
                "E_BACKTRACKED": _edge("E_BACKTRACKED", "BACKTRACKED"),
                "E_PRUNED": _edge("E_PRUNED", "PRUNED_DEAD_END"),
            },
            discrepancies=[
                {
                    "timestamp": "2026-12-26T10:00:00Z",
                    "round_id": "R10",
                    "edge_id": "E_BACKTRACKED",
                    "family_or_lever": "fam",
                    "predicted_score": 1.04,
                    "actual_score": 1.03,
                    "signed_delta": -0.01,
                    "root_cause": "Root cause text",
                    "policy_update": "Policy update text",
                }
            ],
            pruned_dead_ends=[
                {"edge_id": "E_PRUNED", "reason": "Circuit breaker tripped", "timestamp": "2026-12-26T10:00:00Z"}
            ],
        ),
    )

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    synced_item = _get_item(comp_file, "frontieror-challenge")

    # Pre-existing item/roadmap i18n preserved
    assert synced_item["i18n"]["zh"]["notes"] == "中文备注"
    assert synced_item["roadmap"]["what_why_how_i18n"]["zh"]["what"] == "目标"

    maze = synced_item["roadmap"]["maze_state"]
    assert maze["current_action_summary"] == {"zh": "保留中文动作摘要", "en": "Preserve EN action summary"}
    assert maze["advisory_i18n"] == {"zh": "保留中文提醒", "en": "Preserve EN advisory"}

    edges_by_id = {e["edge_id"]: e for e in maze["edges"]}
    assert edges_by_id["E_ACTIVE"]["description_i18n"] == {"zh": "自定义中文描述", "en": "Custom EN desc"}
    assert edges_by_id["E_ACTIVE"]["go_gate_i18n"] == {"zh": "自定义推进条件", "en": "Custom EN go gate"}
    assert edges_by_id["E_ACTIVE"]["kill_gate_i18n"] == {"zh": "自定义终止条件", "en": "Custom EN kill gate"}

    assert maze["discrepancies"][0]["root_cause_i18n"] == {"zh": "保留中文根因", "en": "Preserve EN root cause"}
    assert maze["discrepancies"][0]["policy_update_i18n"] == {"zh": "保留中文策略更新", "en": "Preserve EN policy update"}
    assert maze["pruned_dead_end_details"][0]["reason_i18n"] == {"zh": "保留中文剪枝原因", "en": "Preserve EN prune reason"}

    # Reconciled nodes
    nodes_by_id = {n["id"]: n for n in synced_item["roadmap"]["nodes"]}
    assert nodes_by_id["E_OPEN"]["status"] == "OPEN" and nodes_by_id["E_OPEN"]["tried"] is False
    assert nodes_by_id["E_ACTIVE"]["status"] == "ACTIVE" and nodes_by_id["E_ACTIVE"]["tried"] is True
    assert nodes_by_id["E_VERIFIED"]["status"] == "VERIFIED_ADVANCE" and nodes_by_id["E_VERIFIED"]["tried"] is True
    assert nodes_by_id["E_BACKTRACKED"]["status"] == "BACKTRACKED" and nodes_by_id["E_BACKTRACKED"]["tried"] is True
    assert nodes_by_id["E_PRUNED"]["status"] == "PRUNED_DEAD_END" and nodes_by_id["E_PRUNED"]["tried"] is True

    # --check exits 0 when in sync, non-zero when drifted
    chk_ok = _run_sync(comp_file, dir_root, check=True)
    assert chk_ok.returncode == 0, chk_ok.stderr

    # Introduce drift in maze_state.json -> --check exits non-zero
    drifted = json.loads((dir_root / "competitions" / "frontieror" / "maze_state.json").read_text(encoding="utf-8"))
    drifted["current_node"] = "DRIFTED_NODE"
    (dir_root / "competitions" / "frontieror" / "maze_state.json").write_text(json.dumps(drifted), encoding="utf-8")
    chk_drift = _run_sync(comp_file, dir_root, check=True)
    assert chk_drift.returncode != 0


@pytest.mark.skipif(not REAL_DIRECTOR_ROOT.exists(), reason="Local compete-director directory absent")
def test_sync_against_all_12_live_director_competitions(tmp_path: pathlib.Path) -> None:
    comp_file = tmp_path / "competitions.json"
    comp_file.write_text(REAL_COMPETITIONS_JSON.read_text(encoding="utf-8"), encoding="utf-8")

    res = _run_sync(comp_file, REAL_DIRECTOR_ROOT)
    assert res.returncode == 0, res.stderr

    chk = _run_sync(comp_file, REAL_DIRECTOR_ROOT, check=True)
    assert chk.returncode == 0, chk.stderr

    raw = comp_file.read_text(encoding="utf-8")
    for forbidden in ("/Users/", "@gmail.com", "176", "186"):
        assert forbidden not in raw
    assert IP_FILENAME_RE.findall(raw) == []


def test_sync_feasibility_status_notes_and_fail_closed_validation(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(
        tmp_path,
        target_comp_id="frontieror-challenge",
        maze_state_overrides={
            "edges": [
                {
                    "edge_id": "EDGE_ACTIVE",
                    "feasibility_notes_i18n": {
                        "zh": "自定义中文可行性结论",
                        "en": "Custom EN feasibility note",
                    },
                }
            ]
        },
    )

    maze_payload = _base_maze()
    maze_payload["edges"]["EDGE_ACTIVE"]["feasibility_status"] = "FEASIBLE"
    maze_payload["edges"]["EDGE_ACTIVE"]["feasibility_notes"] = "Verified via /Users/alice/bench/log.txt"
    maze_payload["edges"]["EDGE_OPEN"]["feasibility_status"] = "UNVERIFIED"
    maze_payload["edges"]["EDGE_OPEN"]["feasibility_notes"] = ""
    _write_director_fixture(dir_root, "frontieror", maze_payload)

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    synced_edges = {
        e["edge_id"]: e
        for e in _get_item(comp_file, "frontieror-challenge")["roadmap"]["maze_state"]["edges"]
    }
    assert synced_edges["EDGE_ACTIVE"]["feasibility_status"] == "FEASIBLE"
    assert "/Users/" not in synced_edges["EDGE_ACTIVE"]["feasibility_notes"]
    assert synced_edges["EDGE_ACTIVE"]["feasibility_notes_i18n"] == {
        "zh": "自定义中文可行性结论",
        "en": "Custom EN feasibility note",
    }
    assert synced_edges["EDGE_OPEN"]["feasibility_status"] == "UNVERIFIED"
    assert synced_edges["EDGE_OPEN"]["feasibility_notes_i18n"]["zh"] == "待完成选路前可行性预研。"

    # Invalid feasibility_status must fail closed without corrupting competitions.json
    before = comp_file.read_text(encoding="utf-8")
    maze_payload["edges"]["EDGE_OPEN"]["feasibility_status"] = "BOGUS_STATUS"
    _write_director_fixture(dir_root, "frontieror", maze_payload)
    bad = _run_sync(comp_file, dir_root)
    assert bad.returncode != 0
    assert comp_file.read_text(encoding="utf-8") == before


def test_sync_decisions_jsonl_and_preserves_tradeoff_floats(tmp_path: pathlib.Path) -> None:
    comp_file, dir_root, _ = _setup_temp_env(tmp_path, target_comp_id="frontieror-challenge")
    # Inject a node + recorded tradeoff_model metric containing 0.1768 to verify non-mutation
    data = json.loads(comp_file.read_text(encoding="utf-8"))
    item = next(it for it in data["items"] if it["id"] == "frontieror-challenge")
    item["roadmap"]["nodes"] = [
        {
            "id": "EDGE_ACTIVE",
            "decisions": [],
        }
    ]
    item["roadmap"]["tradeoff_model"] = {
        "data_tier": "recorded_runs_and_proofs",
        "subproblem_variables": [{"id": "score", "direction": "higher", "min": 0.0, "max": 1.0, "default_weight": 1.0}],
        "solutions": [
            {
                "solution_id": "SOL_RECORDED",
                "method_id": "EDGE_ACTIVE",
                "label": "Recorded Run",
                "metrics": {"score": 0.1768},
                "aggregate_score": 0.1768,
                "data_tier": "recorded_runs_and_proofs",
                "source_ref": "runs/test_exact.json",
            }
        ],
    }
    comp_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    _write_director_fixture(dir_root, "frontieror", _base_maze())
    dec_jsonl = dir_root / "competitions" / "frontieror" / "decisions.jsonl"
    dec_jsonl.write_text(
        json.dumps(
            {
                "decision_id": "DEC-frontieror-TEST-001",
                "timestamp": "2026-12-26T12:00:00Z",
                "competition_slug": "frontieror",
                "round_id": "R99",
                "step": "Verify decision merge",
                "route_node_id": "EDGE_ACTIVE",
                "decision": "KEEP_ACTIVE",
                "outcome": "Verified from /Users/jason/run.json by ops@gmail.com",
                "rationale": {"zh": "实测有效", "en": "Verified gain"},
                "session_id": "sess-test-99",
                "source": "antigravity",
                "kb_nodes": ["competitions/frontieror-challenge.md"],
                "analysis_docs": ["dr:FrontierOR_DR_R31_CrossVerification_20261226.md"],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    res = _run_sync(comp_file, dir_root)
    assert res.returncode == 0, res.stderr
    synced = _get_item(comp_file, "frontieror-challenge")
    # Tradeoff numeric precision preserved verbatim
    assert synced["roadmap"]["tradeoff_model"]["solutions"][0]["metrics"]["score"] == 0.1768
    # Decisions merged and sanitized
    decs = synced["roadmap"]["nodes"][0]["decisions"]
    assert len(decs) == 1
    assert decs[0]["decision_id"] == "DEC-frontieror-TEST-001"
    assert "/Users/" not in decs[0]["outcome"]
    assert "@gmail.com" not in decs[0]["outcome"]
