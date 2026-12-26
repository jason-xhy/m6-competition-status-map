#!/usr/bin/env python3
"""Cross-repo parity gate: m6-competition-status-map <-> Compete-Forge KB <-> compete-director maze_state."""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from typing import Any

DEFAULT_STATUS_MAP_ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_KB_ROOT = pathlib.Path("/Users/jason/Documents/Obsidian Vault/Compete-Forge")
DEFAULT_DIRECTOR_ROOT = pathlib.Path("/Users/jason/.local/share/compete-director")

CANONICAL_HEADINGS: list[tuple[int, str]] = [
    (1, "1. 赛制要求与允许语言/工具"),
    (2, "2. 题目物理/业务含义与考察内容"),
    (3, "3. 前沿方法、显式公式与理论极限"),
    (4, "4. 下一轮假设 A 及依据"),
    (5, "5. 假设 A 失败回退方案及依据"),
    (6, "6. 预测与实际偏差追踪及模型优化闭环"),
    (7, "7. Fastest-Maze 状态与分支指针"),
]

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


def _strip_yaml_scalar(raw: str) -> Any:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in {"null", "~"}:
        return None
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return float(val)
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Extract YAML frontmatter and markdown body without requiring third-party PyYAML."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    fm_text = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :])

    try:
        import yaml  # type: ignore

        parsed = yaml.safe_load(fm_text)
        if not isinstance(parsed, dict):
            raise ValueError("Frontmatter did not parse to a mapping")
        return parsed, body
    except ModuleNotFoundError:
        pass

    data: dict[str, Any] = {}
    current_list_key: str | None = None
    for raw_line in lines[1:end_idx]:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            data[current_list_key].append(_strip_yaml_scalar(stripped[2:]))
            continue
        if ":" in raw_line and not raw_line.startswith((" ", "\t")):
            key, rest = raw_line.split(":", 1)
            key = key.strip()
            rest_stripped = rest.strip()
            if not rest_stripped:
                data[key] = []
                current_list_key = key
            elif rest_stripped.startswith("[") and rest_stripped.endswith("]"):
                inner = rest_stripped[1:-1].strip()
                data[key] = [_strip_yaml_scalar(x) for x in inner.split(",") if x.strip()] if inner else []
                current_list_key = None
            else:
                data[key] = _strip_yaml_scalar(rest_stripped)
                current_list_key = None
        else:
            current_list_key = None
    return data, body


def extract_numbered_sections(body: str) -> dict[str, tuple[int, str]]:
    """Return mapping from exact heading text (for ## / ### headings) to (level, body_text)."""
    lines = body.splitlines()
    matches: list[tuple[int, int, str]] = []
    in_fence = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            matches.append((i, level, title))

    sections: dict[str, tuple[int, str]] = {}
    for idx, (line_no, level, title) in enumerate(matches):
        if level not in (2, 3):
            continue
        end_line = len(lines)
        for next_line_no, next_level, _ in matches[idx + 1 :]:
            if next_level <= level:
                end_line = next_line_no
                break
        section_body = "\n".join(lines[line_no + 1 : end_line]).strip()
        sections[title] = (level, section_body)
    return sections


def _scores_equal(a: Any, b: Any) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if isinstance(a, bool) or isinstance(b, bool):
        return False
    try:
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    except (TypeError, ValueError):
        return False


def _expected_zero_gain_streak(comp_dir: pathlib.Path) -> int:
    state_file = comp_dir / "state.json"
    if not state_file.is_file():
        return 0
    state_data = json.loads(state_file.read_text(encoding="utf-8"))
    active_paradigm = state_data.get("active_paradigm")
    if not active_paradigm:
        return 0
    p_states = state_data.get("paradigm_states") or {}
    if active_paradigm not in p_states or not isinstance(p_states[active_paradigm], dict):
        return 0
    return int(p_states[active_paradigm].get("zero_gain_streak", 0))


def _extract_maze_edge_statuses(raw_edges: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(raw_edges, dict):
        for eid, edata in raw_edges.items():
            status = edata.get("status", "OPEN") if isinstance(edata, dict) else "OPEN"
            out[str(eid)] = str(status)
    elif isinstance(raw_edges, list):
        for edata in raw_edges:
            if isinstance(edata, dict) and edata.get("edge_id"):
                out[str(edata["edge_id"])] = str(edata.get("status") or "OPEN")
    return out


def _extract_maze_edge_feasibility(raw_edges: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(raw_edges, dict):
        for eid, edata in raw_edges.items():
            if not isinstance(edata, dict):
                continue
            status = str(edata.get("status") or "OPEN")
            feas = edata.get("feasibility_status")
            if feas is None:
                feas = "INFEASIBLE" if status == "PRUNED_DEAD_END" else ("FEASIBLE" if status in {"ACTIVE", "VERIFIED_ADVANCE"} else "UNVERIFIED")
            out[str(eid)] = str(feas).upper()
    elif isinstance(raw_edges, list):
        for edata in raw_edges:
            if isinstance(edata, dict) and edata.get("edge_id"):
                status = str(edata.get("status") or "OPEN")
                feas = edata.get("feasibility_status")
                if feas is None:
                    feas = "INFEASIBLE" if status == "PRUNED_DEAD_END" else ("FEASIBLE" if status in {"ACTIVE", "VERIFIED_ADVANCE"} else "UNVERIFIED")
                out[str(edata["edge_id"])] = str(feas).upper()
    return out


def _extract_pruned_ids(raw_pruned: Any) -> list[str]:
    out: list[str] = []
    for entry in raw_pruned or []:
        if isinstance(entry, dict):
            eid = entry.get("edge_id")
            if eid:
                out.append(str(eid))
        elif entry is not None:
            s = str(entry)
            if s:
                out.append(s)
    return out


def check_deep_maze_parity(
    item_maze: dict[str, Any],
    maze_data: dict[str, Any],
    comp_dir: pathlib.Path,
) -> list[str]:
    """Validate deep Fastest-Maze parity between competitions.json and compete-director."""
    errors: list[str] = []

    if maze_data.get("current_node") != item_maze.get("current_node"):
        errors.append(
            f"maze current_node mismatch: {maze_data.get('current_node')!r} != {item_maze.get('current_node')!r}"
        )

    actual_active = (
        maze_data.get("active_branch")
        if maze_data.get("active_branch") is not None
        else maze_data.get("active_edge_id")
    )
    if (
        "active_branch" in maze_data
        and "active_edge_id" in maze_data
        and maze_data["active_branch"] != maze_data["active_edge_id"]
    ):
        errors.append(
            f"maze_state.json internal inconsistency: active_branch={maze_data['active_branch']!r} != active_edge_id={maze_data['active_edge_id']!r}"
        )
    if actual_active != item_maze.get("active_branch"):
        errors.append(
            f"maze active_branch mismatch: {actual_active!r} != {item_maze.get('active_branch')!r}"
        )
    if "active_edge_id" not in item_maze or item_maze.get("active_edge_id") != maze_data.get("active_edge_id"):
        errors.append(
            f"maze active_edge_id mismatch: {maze_data.get('active_edge_id')!r} != {item_maze.get('active_edge_id')!r}"
        )

    actual_fallback = (
        maze_data.get("fallback_branch")
        if maze_data.get("fallback_branch") is not None
        else maze_data.get("fallback_edge_id")
    )
    if (
        "fallback_branch" in maze_data
        and "fallback_edge_id" in maze_data
        and maze_data["fallback_branch"] != maze_data["fallback_edge_id"]
    ):
        errors.append(
            f"maze_state.json internal inconsistency: fallback_branch={maze_data['fallback_branch']!r} != fallback_edge_id={maze_data['fallback_edge_id']!r}"
        )
    if actual_fallback != item_maze.get("fallback_branch"):
        errors.append(
            f"maze fallback_branch mismatch: {actual_fallback!r} != {item_maze.get('fallback_branch')!r}"
        )
    if "fallback_edge_id" not in item_maze or item_maze.get("fallback_edge_id") != maze_data.get("fallback_edge_id"):
        errors.append(
            f"maze fallback_edge_id mismatch: {maze_data.get('fallback_edge_id')!r} != {item_maze.get('fallback_edge_id')!r}"
        )

    if item_maze.get("direction") != maze_data.get("direction"):
        errors.append(
            f"maze direction mismatch: {maze_data.get('direction')!r} != {item_maze.get('direction')!r}"
        )

    if "target_score" not in item_maze or not _scores_equal(item_maze.get("target_score"), maze_data.get("target_score")):
        errors.append(
            f"maze target_score mismatch: {maze_data.get('target_score')!r} != {item_maze.get('target_score')!r}"
        )

    if "best_verified_score" not in item_maze or not _scores_equal(
        item_maze.get("best_verified_score"), maze_data.get("best_verified_score")
    ):
        errors.append(
            f"maze best_verified_score mismatch: {maze_data.get('best_verified_score')!r} != {item_maze.get('best_verified_score')!r}"
        )

    if not isinstance(item_maze.get("reopen_phase0_recommended"), bool) or item_maze.get("reopen_phase0_recommended") != bool(
        maze_data.get("reopen_phase0_recommended", False)
    ):
        errors.append(
            f"maze reopen_phase0_recommended mismatch: {bool(maze_data.get('reopen_phase0_recommended', False))!r} != {item_maze.get('reopen_phase0_recommended')!r}"
        )

    expected_zgs = _expected_zero_gain_streak(comp_dir)
    if item_maze.get("zero_gain_streak") != expected_zgs:
        errors.append(
            f"maze zero_gain_streak mismatch: {expected_zgs!r} != {item_maze.get('zero_gain_streak')!r}"
        )

    expected_pruned = _extract_pruned_ids(maze_data.get("pruned_dead_ends"))
    actual_item_pruned = item_maze.get("pruned_dead_ends")
    if not isinstance(actual_item_pruned, list) or actual_item_pruned != expected_pruned:
        errors.append(
            f"maze pruned_dead_ends mismatch: {expected_pruned!r} != {actual_item_pruned!r}"
        )

    expected_edges = _extract_maze_edge_statuses(maze_data.get("edges"))
    raw_item_edges = item_maze.get("edges")
    if not isinstance(raw_item_edges, list):
        errors.append(f"maze edges must be a list, got {type(raw_item_edges).__name__}")
    else:
        item_edges: dict[str, str] = {}
        duplicate_edges: list[str] = []
        for edge in raw_item_edges:
            if not isinstance(edge, dict) or not edge.get("edge_id"):
                errors.append("maze edges contains invalid entry missing edge_id")
                continue
            eid = str(edge["edge_id"])
            if eid in item_edges:
                duplicate_edges.append(eid)
            item_edges[eid] = str(edge.get("status") or "")
        if duplicate_edges:
            errors.append(f"maze edges contains duplicates: {duplicate_edges!r}")
        if item_edges != expected_edges:
            errors.append(
                f"maze edges status map mismatch: {expected_edges!r} != {item_edges!r}"
            )
        expected_feas = _extract_maze_edge_feasibility(maze_data.get("edges"))
        item_feas = _extract_maze_edge_feasibility(raw_item_edges)
        if item_feas != expected_feas:
            errors.append(
                f"maze edges feasibility_status mismatch: {expected_feas!r} != {item_feas!r}"
            )

    expected_disc_count = len(maze_data.get("discrepancies") or [])
    item_disc = item_maze.get("discrepancies")
    if not isinstance(item_disc, list) or len(item_disc) != expected_disc_count:
        actual_count = len(item_disc) if isinstance(item_disc, list) else f"non-list({type(item_disc).__name__})"
        errors.append(
            f"maze discrepancies count mismatch: {expected_disc_count} != {actual_count}"
        )

    return errors


def check_parity(
    status_map_root: pathlib.Path,
    kb_root: pathlib.Path,
    director_root: pathlib.Path,
) -> tuple[bool, list[str]]:
    competitions_json = status_map_root / "data" / "competitions.json"
    if not competitions_json.exists():
        return False, [f"MISSING_FILE: {competitions_json}"]

    payload = json.loads(competitions_json.read_text(encoding="utf-8"))
    active_items = [it for it in payload.get("items", []) if it.get("is_active_ai_competition") is True]

    lines: list[str] = []
    if len(active_items) != 12:
        lines.append(f"ERROR: Expected 12 active AI competitions, found {len(active_items)}")
        return False, lines

    passed_count = 0
    for item in active_items:
        iid = item.get("id", "<unknown>")
        kb_slug = item.get("kb_slug", "")
        director_slug = item.get("director_slug", "")
        errors: list[str] = []

        # (a) KB file existence
        kb_file = kb_root / "competitions" / f"{kb_slug}.md"
        if not kb_slug or not kb_file.exists():
            errors.append(f"missing KB file: {kb_file}")
        else:
            kb_text = kb_file.read_text(encoding="utf-8")
            # (b) Frontmatter parity
            try:
                fm, body = parse_frontmatter(kb_text)
                if fm.get("dashboard_id") != iid:
                    errors.append(
                        f"frontmatter dashboard_id mismatch: {fm.get('dashboard_id')!r} != {iid!r}"
                    )
                if fm.get("slug") != kb_slug:
                    errors.append(f"frontmatter slug mismatch: {fm.get('slug')!r} != {kb_slug!r}")
                if fm.get("director_slug") != director_slug:
                    errors.append(
                        f"frontmatter director_slug mismatch: {fm.get('director_slug')!r} != {director_slug!r}"
                    )
            except Exception as exc:
                errors.append(f"frontmatter parse error: {exc}")
                body = ""

            # (c) 7 canonical numbered headings with non-empty bodies
            if body:
                sections = extract_numbered_sections(body)
                for _, expected_title in CANONICAL_HEADINGS:
                    if expected_title not in sections:
                        errors.append(f"missing canonical heading '##/### {expected_title}'")
                    else:
                        _, sec_body = sections[expected_title]
                        if not sec_body.strip():
                            errors.append(f"empty body for heading '{expected_title}'")

        # (d) maze_state.json + state.json deep parity
        comp_dir = director_root / "competitions" / director_slug
        maze_file = comp_dir / "maze_state.json"
        item_maze = (item.get("roadmap") or {}).get("maze_state") or {}
        if not director_slug or not maze_file.exists():
            errors.append(f"missing maze_state.json: {maze_file}")
        else:
            try:
                maze_data = json.loads(maze_file.read_text(encoding="utf-8"))
                errors.extend(check_deep_maze_parity(item_maze, maze_data, comp_dir))
            except Exception as exc:
                errors.append(f"maze_state.json parse/parity error: {exc}")

        if errors:
            lines.append(f"[FAIL] {iid} (kb={kb_slug}, director={director_slug}): " + "; ".join(errors))
        else:
            passed_count += 1
            lines.append(
                f"[PASS] {iid} -> kb={kb_slug}.md | director={director_slug} | node={item_maze.get('current_node')} | active={item_maze.get('active_branch')}"
            )

    all_ok = passed_count == 12
    lines.append(f"Parity Summary: {passed_count}/12 active competitions aligned.")
    return all_ok, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify 12/12 parity across status map, Compete-Forge KB, and compete-director.")
    parser.add_argument("--status-map-root", type=pathlib.Path, default=DEFAULT_STATUS_MAP_ROOT)
    parser.add_argument("--kb-root", type=pathlib.Path, default=DEFAULT_KB_ROOT)
    parser.add_argument("--director-root", type=pathlib.Path, default=DEFAULT_DIRECTOR_ROOT)
    args = parser.parse_args(argv)

    ok, lines = check_parity(args.status_map_root, args.kb_root, args.director_root)
    for line in lines:
        print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
