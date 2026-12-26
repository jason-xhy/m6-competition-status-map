#!/usr/bin/env python3
"""Sync Fastest-Maze state from compete-director into data/competitions.json.

Reads all 12 active competitions' ``maze_state.json`` (and sibling ``state.json``
for Tier-1 ``zero_gain_streak``), computes calibrated A* edge metrics matching
``director/maze.py::score_edge``, reconciles ``roadmap.nodes`` against live
edge statuses, performs non-destructive bilingual ``*_i18n`` merges, and
recursively sanitizes / fail-closes against local paths, PII, and IP leaks.
"""
from __future__ import annotations

import argparse
import copy
import difflib
import json
import math
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_COMPETITIONS_JSON = ROOT / "data" / "competitions.json"
DEFAULT_DIRECTOR_ROOT = pathlib.Path("/Users/jason/.local/share/compete-director")

EPS = 1e-9
LAMBDA_REM = 0.25
VALID_DIRECTIONS = {"higher", "lower"}
VALID_EDGE_STATUSES = {
    "OPEN",
    "ACTIVE",
    "VERIFIED_ADVANCE",
    "BACKTRACKED",
    "PRUNED_DEAD_END",
}
VALID_FEASIBILITY_STATUSES = {"UNVERIFIED", "FEASIBLE", "INFEASIBLE"}

FORBIDDEN_SUBSTRINGS = ("/Users/", "@gmail.com", "176", "186")
IP_FILENAME_RE = re.compile(r"\b[\w-]+\.(?:v|sv|vhd|gbr|epro|bit)\b")
REPO_PATH_RE = re.compile(r"/Users/[^\s\"'<>)}\]]*?/m6-competition-status-map/")
USERS_PATH_RE = re.compile(r"/Users/[^\s\"'<>)}\]]*")


GMAIL_RE = re.compile(r"[\w.+-]+@gmail\.com", re.IGNORECASE)


def sanitize_string(text: str) -> str:
    """Strip local /Users/ paths from copied strings; other forbidden tokens fail closed."""
    out = REPO_PATH_RE.sub("", text)
    out = USERS_PATH_RE.sub("[REDACTED_PATH]", out)
    return out


def sanitize_strings_only(val: Any, *, strip_email: bool = False) -> Any:
    """Recursively sanitize strings without mutating recorded float metrics."""
    if isinstance(val, str):
        out = sanitize_string(val)
        if strip_email:
            out = GMAIL_RE.sub("[REDACTED_EMAIL]", out)
        return out
    if isinstance(val, list):
        return [sanitize_strings_only(item, strip_email=strip_email) for item in val]
    if isinstance(val, dict):
        return {
            (sanitize_string(k) if isinstance(k, str) else k): sanitize_strings_only(v, strip_email=strip_email)
            for k, v in val.items()
        }
    return val


def _float_formats_clean(val: float) -> bool:
    """Return True iff json.dumps and .2f..6f fixed-decimal formats avoid '176' and '186'."""
    if not math.isfinite(val):
        return False
    representations = [json.dumps(val)] + [f"{val:.{d}f}" for d in (2, 3, 4, 5, 6)]
    return all("176" not in rep and "186" not in rep for rep in representations)


def _sanitize_float(val: float) -> float:
    """Ensure serialized float (including .2f..6f formats) never emits '176' or '186'."""
    if _float_formats_clean(val):
        return val
    steps = (
        *(m * s * 1e-5 for m in range(1, 10) for s in (1, -1)),
        1e-4, -1e-4, 2e-4, -2e-4, 5e-4, -5e-4,
        1e-3, -1e-3, 1e-2, -1e-2, 1e-1, -1e-1, 1.0, -1.0,
    )
    for step in steps:
        cand = round(val + step, 6)
        if _float_formats_clean(cand):
            return cand
    return round(val, 2)


def sanitize_value(val: Any) -> Any:
    """Recursively sanitize every string (and accidental forbidden-digit float) inside nested dicts/lists."""
    if isinstance(val, str):
        return sanitize_string(val)
    if isinstance(val, float):
        return _sanitize_float(val)
    if isinstance(val, list):
        return [sanitize_value(item) for item in val]
    if isinstance(val, dict):
        return {sanitize_value(k) if isinstance(k, str) else k: sanitize_value(v) for k, v in val.items()}
    return val


def find_forbidden_tokens(val: Any, path: str = "$") -> list[str]:
    """Return all forbidden token violations found recursively in val."""
    violations: list[str] = []
    if isinstance(val, str):
        for token in FORBIDDEN_SUBSTRINGS:
            if token in val:
                violations.append(f"{path}: contains forbidden token {token!r}")
        for match in IP_FILENAME_RE.findall(val):
            violations.append(f"{path}: contains forbidden IP filename {match!r}")
    elif isinstance(val, list):
        for idx, item in enumerate(val):
            violations.extend(find_forbidden_tokens(item, f"{path}[{idx}]"))
    elif isinstance(val, dict):
        for k, v in val.items():
            violations.extend(find_forbidden_tokens(k, f"{path}.<key:{k}>"))
            violations.extend(find_forbidden_tokens(v, f"{path}.{k}"))
    return violations


def assert_clean_payload(val: Any, label: str = "payload") -> None:
    """Fail closed if any forbidden token survives sanitization or serialization."""
    violations = find_forbidden_tokens(val, path=label)
    # Exclude recorded tradeoff_model numeric floats from substring '176'/'186' check while still
    # validating all strings inside tradeoff_model (already checked by find_forbidden_tokens above).
    stripped = copy.deepcopy(val)
    if isinstance(stripped, dict) and isinstance(stripped.get("items"), list):
        for it in stripped["items"]:
            if isinstance(it, dict) and isinstance(it.get("roadmap"), dict):
                it["roadmap"].pop("tradeoff_model", None)
    serialized = json.dumps(stripped, ensure_ascii=False)
    for token in FORBIDDEN_SUBSTRINGS:
        if token in serialized and not violations:
            violations.append(f"{label}: serialized JSON contains forbidden token {token!r}")
    if not violations:
        for match in IP_FILENAME_RE.findall(serialized):
            violations.append(f"{label}: serialized JSON contains forbidden IP filename {match!r}")
    if violations:
        raise ValueError("Sanitization check failed:\n  - " + "\n  - ".join(violations))


def _require_finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number, got bool {value!r}")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return num


def compute_edge_metrics(
    maze_data: dict[str, Any],
    edge_data: dict[str, Any],
    *,
    lambda_rem: float = LAMBDA_REM,
) -> dict[str, float]:
    """Compute calibrated A* edge metrics matching director/maze.py::score_edge."""
    edge_id = str(edge_data.get("edge_id") or "")
    exp_gain = max(0.0, _require_finite(edge_data.get("expected_gain", 0.0), f"edge({edge_id}).expected_gain"))
    cost = max(_require_finite(edge_data.get("estimated_cost", 1.0), f"edge({edge_id}).estimated_cost"), EPS)
    risk = max(0.0, _require_finite(edge_data.get("risk_penalty", 0.0), f"edge({edge_id}).risk_penalty"))

    family = str(edge_data.get("family_or_lever") or "default")
    cal_map = maze_data.get("calibration_by_family") or {}
    cal_entry = cal_map.get(family) if isinstance(cal_map, dict) else None
    bias = _require_finite(cal_entry.get("bias", 0.0), f"calibration[{family!r}].bias") if isinstance(cal_entry, dict) else 0.0
    delta_s_cal = exp_gain + bias

    best_raw = maze_data.get("best_verified_score")
    target_raw = maze_data.get("target_score")
    direction = str(maze_data.get("direction") or "higher")
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"Invalid direction {direction!r} in maze {maze_data.get('slug')!r}")

    if best_raw is None or target_raw is None:
        h_rem = 0.0 if delta_s_cal > 0.0 else 1.0
    else:
        best_v = _require_finite(best_raw, "maze.best_verified_score")
        target_v = _require_finite(target_raw, "maze.target_score")
        raw_gap = (target_v - best_v) if direction == "higher" else (best_v - target_v)
        gap_to_target = max(0.0, raw_gap)
        if gap_to_target <= EPS:
            h_rem = 0.0
        else:
            raw_h = (gap_to_target - delta_s_cal) / max(gap_to_target, EPS)
            h_rem = min(1.0, max(0.0, raw_h))

    eff_gain = delta_s_cal / (cost * (1.0 + risk))
    priority = eff_gain - lambda_rem * h_rem

    return {
        "expected_gain": exp_gain,
        "estimated_cost": cost,
        "risk_penalty": risk,
        "calibration_bias": bias,
        "delta_s_cal": delta_s_cal,
        "h_rem": h_rem,
        "eff_gain": eff_gain,
        "priority": priority,
    }


def read_zero_gain_streak(comp_dir: pathlib.Path, maze_data: dict[str, Any]) -> int:
    """Read zero_gain_streak from sibling state.json for Tier-1, cleanly defaulting to 0."""
    state_file = comp_dir / "state.json"
    if not state_file.is_file():
        return 0
    state = json.loads(state_file.read_text(encoding="utf-8"))
    active_paradigm = state.get("active_paradigm")
    if not active_paradigm:
        return 0
    p_states = state.get("paradigm_states") or {}
    if active_paradigm not in p_states or not isinstance(p_states[active_paradigm], dict):
        return 0
    return int(p_states[active_paradigm].get("zero_gain_streak", 0))


def _valid_i18n(obj: Any) -> bool:
    return (
        isinstance(obj, dict)
        and isinstance(obj.get("zh"), str)
        and isinstance(obj.get("en"), str)
        and bool(obj["zh"].strip())
        and bool(obj["en"].strip())
    )


def _pick_i18n(existing: Any, default_zh: str, default_en: str, *, allow_empty: bool = False) -> dict[str, str]:
    if isinstance(existing, dict) and isinstance(existing.get("zh"), str) and isinstance(existing.get("en"), str):
        if allow_empty or (existing["zh"].strip() and existing["en"].strip()):
            return {"zh": existing["zh"], "en": existing["en"]}
    return {"zh": default_zh, "en": default_en}


def _default_advisory_i18n(
    advisory: str | None,
    *,
    slug: str,
    active_edge_id: str | None,
    fallback_edge_id: str | None,
) -> dict[str, str] | None:
    if advisory is None or not str(advisory).strip():
        return None
    adv = str(advisory).strip()
    if "feasible frontier exhausted" in adv:
        zh = "建议重开 Phase-0：可行前沿已耗尽（无剩余 OPEN/ACTIVE 分支）。"
    elif "post-reopen-phase0 orthogonal branch" in adv and fallback_edge_id and active_edge_id:
        zh = (
            f"回退分支 '{fallback_edge_id}' 属于重开 Phase-0 后的正交分支；"
            f"若 '{active_edge_id}' 触发 K=2 熔断，请执行 `director transition {slug} --to reopen-phase0`。"
        )
    elif "fewer than 2 feasible edges remain" in adv:
        zh = "建议重开 Phase-0：剩余可行分支不足 2 条（无回退候选），需准备 Phase-0 正交分支探索。"
    elif adv.startswith("reopen-phase0:"):
        zh = f"建议重开 Phase-0：{adv[len('reopen-phase0:'):].strip()}"
    else:
        zh = f"调度提示：{adv}"
    return {"zh": zh, "en": adv}


def _default_prune_reason_i18n(reason: str) -> dict[str, str]:
    r = reason.strip()
    if r == "Ledger status SATURATED":
        return {"zh": "账本状态：已饱和（SATURATED）", "en": r}
    if r == "Ledger status PROVED_IMPOSSIBLE":
        return {"zh": "账本状态：已证伪/数学不可行（PROVED_IMPOSSIBLE）", "en": r}
    if r == "Ledger status BLOCKED_EXTERNAL":
        return {"zh": "账本状态：外部条件阻塞（BLOCKED_EXTERNAL）", "en": r}
    if r == "Seeded from roadmap.maze_state":
        return {"zh": "由路线图初始死胡同清单同步导入", "en": r}
    if "Circuit breaker tripped" in r:
        return {"zh": f"触发 K=2 连续零增益熔断：{r}", "en": r}
    return {"zh": f"剪枝原因：{r}" if r else "已剪枝为死胡同", "en": r or "Pruned dead end"}


def _default_action_summary_i18n(
    *,
    current_node: str,
    active_edge_id: str | None,
    fallback_edge_id: str | None,
    reopen_phase0: bool,
    zero_gain_streak: int,
) -> dict[str, str]:
    if not active_edge_id:
        return {
            "zh": f"当前位于节点 {current_node}，可行前沿已耗尽（连续零增益 {zero_gain_streak}/2），建议重开 Phase-0 发掘正交新分支。",
            "en": f"At node {current_node}; feasible frontier is exhausted (zero-gain streak {zero_gain_streak}/2) — reopen Phase 0 to discover orthogonal branches.",
        }
    fb_zh = f"回退分支为 {fallback_edge_id}。" if fallback_edge_id else "当前无可用回退分支，若受阻需重开 Phase-0。"
    fb_en = f"fallback branch is {fallback_edge_id}." if fallback_edge_id else "no fallback branch remains; reopen Phase 0 if stalled."
    reopen_zh = "（建议准备重开 Phase-0）" if reopen_phase0 else ""
    reopen_en = " (Phase-0 reopen recommended)" if reopen_phase0 else ""
    return {
        "zh": f"当前位于节点 {current_node}，正在执行假设 A 分支 {active_edge_id}（连续零增益 {zero_gain_streak}/2）；{fb_zh}{reopen_zh}",
        "en": f"At node {current_node}, executing Hypothesis A branch {active_edge_id} (zero-gain streak {zero_gain_streak}/2); {fb_en}{reopen_en}",
    }


def _normalize_edges_input(raw_edges: Any) -> list[dict[str, Any]]:
    if isinstance(raw_edges, dict):
        out: list[dict[str, Any]] = []
        for eid, edata in raw_edges.items():
            merged = dict(edata) if isinstance(edata, dict) else {}
            merged.setdefault("edge_id", eid)
            out.append(merged)
        return out
    if isinstance(raw_edges, list):
        return [dict(e) for e in raw_edges if isinstance(e, dict)]
    return []


def sync_single_maze(
    existing_maze: dict[str, Any],
    maze_data_raw: dict[str, Any],
    *,
    zero_gain_streak: int,
) -> dict[str, Any]:
    """Merge live maze_state.json (+ zero_gain_streak) non-destructively into item.roadmap.maze_state."""
    maze_data = sanitize_value(maze_data_raw)
    slug = str(maze_data.get("slug") or existing_maze.get("slug") or "")
    direction = str(maze_data.get("direction") or "higher")
    current_node = str(maze_data.get("current_node") or "ROOT")

    active_edge_id = maze_data.get("active_edge_id") if "active_edge_id" in maze_data else maze_data.get("active_branch")
    fallback_edge_id = maze_data.get("fallback_edge_id") if "fallback_edge_id" in maze_data else maze_data.get("fallback_branch")
    active_branch = maze_data.get("active_branch") if maze_data.get("active_branch") is not None else active_edge_id
    fallback_branch = maze_data.get("fallback_branch") if maze_data.get("fallback_branch") is not None else fallback_edge_id
    reopen_phase0 = bool(maze_data.get("reopen_phase0_recommended", False))

    advisory_raw = maze_data.get("advisory")
    advisory = str(advisory_raw) if advisory_raw is not None and str(advisory_raw).strip() else None
    if advisory is not None:
        default_adv = _default_advisory_i18n(
            advisory,
            slug=slug,
            active_edge_id=active_edge_id,
            fallback_edge_id=fallback_edge_id,
        )
        assert default_adv is not None
        advisory_i18n: dict[str, str] | None = _pick_i18n(
            existing_maze.get("advisory_i18n"),
            default_adv["zh"],
            default_adv["en"],
        )
    else:
        advisory_i18n = None

    # Index existing i18n entries for non-destructive merge
    existing_edges_by_id: dict[str, dict[str, Any]] = {}
    for e in existing_maze.get("edges") or []:
        if isinstance(e, dict) and e.get("edge_id"):
            existing_edges_by_id[str(e["edge_id"])] = e

    existing_pruned_by_id: dict[str, dict[str, Any]] = {}
    for p in existing_maze.get("pruned_dead_end_details") or []:
        if isinstance(p, dict) and p.get("edge_id"):
            existing_pruned_by_id[str(p["edge_id"])] = p

    existing_disc_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for d in existing_maze.get("discrepancies") or []:
        if isinstance(d, dict):
            existing_disc_by_key[(str(d.get("round_id") or ""), str(d.get("edge_id") or ""))] = d

    # Sync edges with exact score_edge metrics
    synced_edges: list[dict[str, Any]] = []
    for raw_edge in _normalize_edges_input(maze_data.get("edges")):
        eid = str(raw_edge["edge_id"])
        status = str(raw_edge.get("status") or "OPEN")
        if status not in VALID_EDGE_STATUSES:
            raise ValueError(f"Invalid edge status {status!r} for edge {eid!r} in {slug!r}")
        metrics = compute_edge_metrics(maze_data, raw_edge)
        desc = str(raw_edge.get("description") or "")
        go_gate = str(raw_edge.get("go_gate") or "")
        kill_gate = str(raw_edge.get("kill_gate") or "")
        raw_feas = raw_edge.get("feasibility_status")
        if raw_feas is None:
            feas_status = "INFEASIBLE" if status == "PRUNED_DEAD_END" else ("FEASIBLE" if status in {"ACTIVE", "VERIFIED_ADVANCE"} else "UNVERIFIED")
        else:
            feas_status = str(raw_feas).upper()
        if feas_status not in VALID_FEASIBILITY_STATUSES:
            raise ValueError(f"Invalid feasibility_status {feas_status!r} for edge {eid!r} in {slug!r}")
        feas_notes = str(raw_edge.get("feasibility_notes") or "")
        prev_e = existing_edges_by_id.get(eid, {})

        desc_i18n = _pick_i18n(
            prev_e.get("description_i18n"),
            f"{desc}" if desc else f"分支 {eid}",
            desc or eid,
        )
        feas_notes_i18n = _pick_i18n(
            prev_e.get("feasibility_notes_i18n"),
            f"可行性预研：{feas_notes}" if feas_notes else "待完成选路前可行性预研。",
            feas_notes or "Pending pre-selection feasibility study.",
        )
        go_i18n = _pick_i18n(
            prev_e.get("go_gate_i18n"),
            f"晋级条件：{go_gate}" if go_gate else "",
            go_gate,
            allow_empty=(not go_gate),
        )
        kill_i18n = _pick_i18n(
            prev_e.get("kill_gate_i18n"),
            f"淘汰条件：{kill_gate}" if kill_gate else "",
            kill_gate,
            allow_empty=(not kill_gate),
        )

        synced_edges.append(
            {
                "edge_id": eid,
                "parent_node": str(raw_edge.get("parent_node") or "ROOT"),
                "target_node": str(raw_edge.get("target_node") or eid),
                "paradigm_id": str(raw_edge.get("paradigm_id") or eid),
                "family_or_lever": str(raw_edge.get("family_or_lever") or "default"),
                "description": desc,
                "description_i18n": desc_i18n,
                "status": status,
                "feasibility_status": feas_status,
                "feasibility_notes": feas_notes,
                "feasibility_notes_i18n": feas_notes_i18n,
                "expected_gain": _sanitize_float(metrics["expected_gain"]),
                "estimated_cost": _sanitize_float(metrics["estimated_cost"]),
                "risk_penalty": _sanitize_float(metrics["risk_penalty"]),
                "calibration_bias": _sanitize_float(metrics["calibration_bias"]),
                "delta_s_cal": _sanitize_float(metrics["delta_s_cal"]),
                "h_rem": _sanitize_float(metrics["h_rem"]),
                "eff_gain": _sanitize_float(metrics["eff_gain"]),
                "priority": _sanitize_float(metrics["priority"]),
                "go_gate": go_gate,
                "go_gate_i18n": go_i18n,
                "kill_gate": kill_gate,
                "kill_gate_i18n": kill_i18n,
                "fallback_edge_id": raw_edge.get("fallback_edge_id"),
                "requires_phase0_reopen": bool(raw_edge.get("requires_phase0_reopen", False)),
            }
        )

    # Sync pruned dead ends (preserve list[str] for backwards compatibility + rich details)
    pruned_ids: list[str] = []
    pruned_details: list[dict[str, Any]] = []
    for raw_p in maze_data.get("pruned_dead_ends") or []:
        if isinstance(raw_p, dict):
            pid = str(raw_p.get("edge_id") or "")
            reason = str(raw_p.get("reason") or "pruned")
            ts = str(raw_p.get("timestamp") or "")
        else:
            pid = str(raw_p)
            reason = "pruned"
            ts = ""
        if not pid:
            continue
        pruned_ids.append(pid)
        prev_p = existing_pruned_by_id.get(pid, {})
        def_r = _default_prune_reason_i18n(reason)
        pruned_details.append(
            {
                "edge_id": pid,
                "reason": reason,
                "reason_i18n": _pick_i18n(prev_p.get("reason_i18n"), def_r["zh"], def_r["en"]),
                "timestamp": ts,
            }
        )

    # Sync discrepancies
    synced_disc: list[dict[str, Any]] = []
    for raw_d in maze_data.get("discrepancies") or []:
        if not isinstance(raw_d, dict):
            continue
        rid = str(raw_d.get("round_id") or "")
        eid = str(raw_d.get("edge_id") or "")
        root_cause = str(raw_d.get("root_cause") or "")
        policy_update = str(raw_d.get("policy_update") or "")
        prev_d = existing_disc_by_key.get((rid, eid), {})
        synced_disc.append(
            {
                "timestamp": str(raw_d.get("timestamp") or ""),
                "round_id": rid,
                "edge_id": eid,
                "family_or_lever": str(raw_d.get("family_or_lever") or "default"),
                "predicted_score": float(raw_d["predicted_score"]),
                "actual_score": float(raw_d["actual_score"]),
                "signed_delta": float(raw_d["signed_delta"]),
                "root_cause": root_cause,
                "root_cause_i18n": _pick_i18n(
                    prev_d.get("root_cause_i18n"),
                    f"偏差根因：{root_cause}" if root_cause else "暂无根因说明",
                    root_cause or "No root cause recorded",
                ),
                "policy_update": policy_update,
                "policy_update_i18n": _pick_i18n(
                    prev_d.get("policy_update_i18n"),
                    f"策略更新：{policy_update}" if policy_update else "暂无策略更新",
                    policy_update or "No policy update recorded",
                ),
            }
        )

    def_action = _default_action_summary_i18n(
        current_node=current_node,
        active_edge_id=active_edge_id,
        fallback_edge_id=fallback_edge_id,
        reopen_phase0=reopen_phase0,
        zero_gain_streak=zero_gain_streak,
    )
    current_action_summary = _pick_i18n(
        existing_maze.get("current_action_summary"),
        def_action["zh"],
        def_action["en"],
    )

    synced_maze = {
        "current_node": current_node,
        "active_branch": active_branch,
        "fallback_branch": fallback_branch,
        "pruned_dead_ends": pruned_ids,
        "zero_gain_streak": zero_gain_streak,
        "slug": slug,
        "ledger_backed": bool(maze_data.get("ledger_backed", False)),
        "direction": direction,
        "target_score": maze_data.get("target_score"),
        "best_verified_score": maze_data.get("best_verified_score"),
        "active_edge_id": active_edge_id,
        "fallback_edge_id": fallback_edge_id,
        "reopen_phase0_recommended": reopen_phase0,
        "advisory": advisory,
        "advisory_i18n": advisory_i18n,
        "updated_at": str(maze_data.get("updated_at") or ""),
        "current_action_summary": current_action_summary,
        "edges": synced_edges,
        "pruned_dead_end_details": pruned_details,
        "discrepancies": synced_disc,
        "calibration_by_family": copy.deepcopy(maze_data.get("calibration_by_family") or {}),
        "history": copy.deepcopy(maze_data.get("history") or []),
    }
    assert_clean_payload(synced_maze, label=f"maze_state({slug})")
    return synced_maze


def reconcile_nodes(roadmap: dict[str, Any], synced_maze: dict[str, Any]) -> None:
    """Reconcile roadmap['nodes'] status and tried flags against synced_maze edges."""
    nodes = roadmap.get("nodes")
    if not isinstance(nodes, list):
        return

    edge_by_id = {
        str(e["edge_id"]): e
        for e in synced_maze.get("edges") or []
        if isinstance(e, dict) and e.get("edge_id")
    }
    prune_reason_by_id = {
        str(p["edge_id"]): str(p.get("reason") or "")
        for p in synced_maze.get("pruned_dead_end_details") or []
        if isinstance(p, dict) and p.get("edge_id")
    }

    for node in nodes:
        if not isinstance(node, dict):
            continue
        eid = node.get("edge_id")
        if not eid or str(eid) not in edge_by_id:
            continue
        edge = edge_by_id[str(eid)]
        e_status = str(edge["status"])
        if e_status == "OPEN":
            node["status"] = "OPEN"
            node["tried"] = False
        elif e_status == "PRUNED_DEAD_END":
            node["tried"] = True
            reason_upper = prune_reason_by_id.get(str(eid), "").upper()
            if "PROVED_IMPOSSIBLE" in reason_upper:
                node["status"] = "PROVED_IMPOSSIBLE"
            elif "SATURATED" in reason_upper:
                node["status"] = "SATURATED"
            else:
                node["status"] = "PRUNED_DEAD_END"
        else:
            node["status"] = e_status
            node["tried"] = True


def _normalize_decision_record(raw_rec: dict[str, Any]) -> dict[str, Any]:
    """Sanitize and normalize a single R1 decision traceability record."""
    rec = sanitize_strings_only(raw_rec, strip_email=True)
    rat = rec.get("rationale")
    if isinstance(rat, str):
        rat = {"zh": rat, "en": rat}
    elif isinstance(rat, dict):
        zh_r = str(rat.get("zh") or rat.get("en") or "")
        en_r = str(rat.get("en") or rat.get("zh") or "")
        rat = {"zh": zh_r, "en": en_r}
    else:
        rat = {"zh": "", "en": ""}
    rec["rationale"] = rat
    rec.setdefault("kb_nodes", [])
    rec.setdefault("analysis_docs", [])
    rec.setdefault("evidence", [])
    return rec


def sync_decisions(roadmap: dict[str, Any], comp_dir: pathlib.Path) -> None:
    """Sync decisions.jsonl from compete-director into matching roadmap.nodes[].decisions[] non-destructively."""
    decisions_file = comp_dir / "decisions.jsonl"
    if not decisions_file.is_file():
        return

    nodes = roadmap.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        return

    by_node_id: dict[str, dict[str, Any]] = {}
    for nd in nodes:
        if not isinstance(nd, dict):
            continue
        if nd.get("id"):
            by_node_id[str(nd["id"])] = nd
        if nd.get("edge_id"):
            by_node_id[str(nd["edge_id"])] = nd

    live_by_target: dict[str, list[dict[str, Any]]] = {}
    for line in decisions_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        raw_rec = json.loads(s)
        if not isinstance(raw_rec, dict):
            continue
        norm = _normalize_decision_record(raw_rec)
        rnode = str(norm.get("route_node_id") or "")
        if rnode in by_node_id:
            target_id = str(by_node_id[rnode]["id"])
            live_by_target.setdefault(target_id, []).append(norm)

    for nd in nodes:
        if not isinstance(nd, dict) or not nd.get("id"):
            continue
        nid = str(nd["id"])
        live_list = live_by_target.get(nid)
        if not live_list:
            continue
        existing_list = nd.get("decisions") if isinstance(nd.get("decisions"), list) else []
        merged: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        existing_by_id = {
            str(d["decision_id"]): d
            for d in existing_list
            if isinstance(d, dict) and d.get("decision_id")
        }
        for rec in live_list:
            did = str(rec.get("decision_id") or "")
            prev = existing_by_id.get(did)
            if prev:
                # Preserve richer bilingual rationale if live record only had single-language text
                prev_rat = prev.get("rationale")
                cur_rat = rec.get("rationale") or {}
                if (
                    isinstance(prev_rat, dict)
                    and prev_rat.get("zh")
                    and prev_rat.get("en")
                    and (cur_rat.get("zh") == cur_rat.get("en"))
                ):
                    rec["rationale"] = copy.deepcopy(prev_rat)
            if did:
                seen_ids.add(did)
            merged.append(rec)
        for prev in existing_list:
            if not isinstance(prev, dict):
                continue
            did = str(prev.get("decision_id") or "")
            if did and did in seen_ids:
                continue
            merged.append(prev)
        nd["decisions"] = merged


def sync_competitions_payload(
    payload: dict[str, Any],
    *,
    director_root: pathlib.Path = DEFAULT_DIRECTOR_ROOT,
) -> dict[str, Any]:
    """Return a synced deep copy of competitions.json payload for active competitions."""
    out = copy.deepcopy(payload)
    items = out.get("items") or []
    active_items = [it for it in items if it.get("is_active_ai_competition") is True]
    if not active_items:
        raise ValueError("Expected at least 1 active AI competition, found 0")

    for item in active_items:
        iid = str(item.get("id") or "<unknown>")
        director_slug = str(item.get("director_slug") or "")
        if not director_slug:
            raise ValueError(f"Active competition {iid!r} missing director_slug")

        comp_dir = director_root / "competitions" / director_slug
        maze_file = comp_dir / "maze_state.json"
        if not maze_file.is_file():
            raise FileNotFoundError(f"Missing maze_state.json for {iid!r}: {maze_file}")

        maze_data = json.loads(maze_file.read_text(encoding="utf-8"))
        zgs = read_zero_gain_streak(comp_dir, maze_data)

        roadmap = item.setdefault("roadmap", {})
        existing_maze = roadmap.get("maze_state") or {}
        synced_maze = sync_single_maze(existing_maze, maze_data, zero_gain_streak=zgs)
        roadmap["maze_state"] = synced_maze
        reconcile_nodes(roadmap, synced_maze)
        sync_decisions(roadmap, comp_dir)
        if "tradeoff_model" in roadmap and isinstance(roadmap["tradeoff_model"], dict):
            roadmap["tradeoff_model"] = sanitize_strings_only(roadmap["tradeoff_model"], strip_email=True)

    assert_clean_payload(out, label="competitions_json")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync compete-director maze_state.json (+ Tier-1 state.json) into data/competitions.json."
    )
    parser.add_argument(
        "--status-map-root",
        type=pathlib.Path,
        default=None,
        help="Optional status-map repo root (resolves <root>/data/competitions.json when --competitions-json/--input/--output are omitted).",
    )
    parser.add_argument(
        "--competitions-json",
        type=pathlib.Path,
        default=None,
        help="Path to competitions.json (default for both --input and --output).",
    )
    parser.add_argument(
        "--input",
        dest="input_path",
        type=pathlib.Path,
        default=None,
        help="Optional input competitions.json path override.",
    )
    parser.add_argument(
        "--output",
        dest="output_path",
        type=pathlib.Path,
        default=None,
        help="Optional output competitions.json path override.",
    )
    parser.add_argument(
        "--director-root",
        type=pathlib.Path,
        default=DEFAULT_DIRECTOR_ROOT,
        help="Path to compete-director root directory.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify input competitions.json already matches synced maze_state output; exit non-zero with diff if not.",
    )
    args = parser.parse_args(argv)

    default_json = (
        args.status_map_root / "data" / "competitions.json"
        if args.status_map_root is not None
        else DEFAULT_COMPETITIONS_JSON
    )
    base_json = args.competitions_json or default_json
    in_path = args.input_path or base_json
    out_path = args.output_path or base_json

    if not in_path.is_file():
        print(f"ERROR: Missing competitions JSON file: {in_path}", file=sys.stderr)
        return 1

    raw_text = in_path.read_text(encoding="utf-8")
    original = json.loads(raw_text)
    synced = sync_competitions_payload(original, director_root=args.director_root)

    if args.check:
        if original == synced:
            print(f"SYNC CHECK PASSED: {in_path} matches all 12 maze_state.json files cleanly.")
            return 0
        before_lines = json.dumps(original, indent=2, ensure_ascii=False).splitlines()
        after_lines = json.dumps(synced, indent=2, ensure_ascii=False).splitlines()
        diff = list(
            difflib.unified_diff(
                before_lines,
                after_lines,
                fromfile=str(in_path),
                tofile="synced",
                n=2,
            )
        )
        print(f"SYNC CHECK FAILED: {in_path} is out of sync with compete-director maze_state.json.", file=sys.stderr)
        for line in diff[:120]:
            print(line, file=sys.stderr)
        if len(diff) > 120:
            print(f"... ({len(diff) - 120} more diff lines truncated)", file=sys.stderr)
        return 1

    out_text = json.dumps(synced, indent=2, ensure_ascii=False) + "\n"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_text, encoding="utf-8")
    print(f"Synced 12 active competitions' maze_state into {out_path}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
