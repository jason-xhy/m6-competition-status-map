#!/usr/bin/env python3
"""Cross-repo parity gate: m6-competition-status-map <-> Compete-Forge KB <-> compete-director maze_state."""
from __future__ import annotations

import argparse
import json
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

        # (d) maze_state.json existence & parity
        maze_file = director_root / "competitions" / director_slug / "maze_state.json"
        item_maze = (item.get("roadmap") or {}).get("maze_state") or {}
        if not director_slug or not maze_file.exists():
            errors.append(f"missing maze_state.json: {maze_file}")
        else:
            try:
                maze_data = json.loads(maze_file.read_text(encoding="utf-8"))
                expected_node = item_maze.get("current_node")
                actual_node = maze_data.get("current_node")
                if actual_node != expected_node:
                    errors.append(
                        f"maze current_node mismatch: {actual_node!r} != {expected_node!r}"
                    )

                expected_branch = item_maze.get("active_branch")
                actual_branch = maze_data.get("active_branch") or maze_data.get("active_edge_id")
                if actual_branch != expected_branch:
                    errors.append(
                        f"maze active_branch/active_edge_id mismatch: {actual_branch!r} != {expected_branch!r}"
                    )
                if (
                    "active_branch" in maze_data
                    and "active_edge_id" in maze_data
                    and maze_data["active_branch"] != maze_data["active_edge_id"]
                ):
                    errors.append(
                        f"maze_state.json internal inconsistency: active_branch={maze_data['active_branch']!r} != active_edge_id={maze_data['active_edge_id']!r}"
                    )
            except Exception as exc:
                errors.append(f"maze_state.json parse error: {exc}")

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
