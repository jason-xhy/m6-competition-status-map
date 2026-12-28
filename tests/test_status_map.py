"""Tests for competition status map schema, bespoke interactive SVGs, feasibility gate, math deduplication, KB reader pages, PII/IP hygiene, and deterministic build."""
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

from scripts.build_status_map import (
    FORBIDDEN_SUBSTRINGS,
    MAZE_TECH_SLUG,
    _kb_rel_to_html_name,
    build_html,
    build_kb_pages,
    build_readme,
    load_daily_summaries,
    load_data,
    load_tools_manifest,
)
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

FORBIDDEN_AXIS_RE = re.compile(r"(?:^|[\s_/:-])(why|what)(?:$|[\s_/:-])", re.IGNORECASE)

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
VALID_NODE_FEASIBILITY_VERDICTS = {
    "FEASIBLE",
    "INFEASIBLE",
    "SATURATED",
    "NEEDS_CHECK",
    "UNVERIFIED",
}
VALID_EDGE_STATUSES = {"OPEN", "ACTIVE", "VERIFIED_ADVANCE", "BACKTRACKED", "PRUNED_DEAD_END"}
VALID_EDGE_FEASIBILITY = {"UNVERIFIED", "FEASIBLE", "INFEASIBLE"}
NODE_DETAIL_KEYS = (
    "problem_analysis",
    "approach_route",
    "difficulties_bottlenecks",
    "theoretical_bounds",
    "results",
    "reasons",
)
SOLUTION_CLICHE_PREFIXES_ZH = (
    "手工联动",
    "手工修改",
    "改用",
    "采用",
    "接入",
    "通过接入",
    "将系统升级为",
    "把策略改为",
)
SOLUTION_CLICHE_PREFIXES_EN = (
    "Manually update",
    "Upgrade `",
    "Implement ",
    "Wire live ",
    "Switch to ",
    "Replace ",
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


def test_status_map_integrity_kb_pages_and_no_pii():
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
    kb_pages = build_kb_pages(data)

    assert (ROOT / "README.md").read_text(encoding="utf-8") == readme
    assert (ROOT / "docs" / "index.html").read_text(encoding="utf-8") == html

    # Verify all static KB pages (12 competitions + index + Fastest-Maze + referenced kb_nodes/analysis_docs) exist on disk
    kb_dir = ROOT / "docs" / "kb"
    assert kb_dir.is_dir(), "Missing docs/kb directory"
    active_items = [it for it in items if it.get("is_active_ai_competition")]
    expected_kb_files = {f"{it['kb_slug']}.html" for it in active_items} | {
        "index.html",
        f"{MAZE_TECH_SLUG}.html",
    }
    for it in active_items:
        for nd in (it.get("roadmap") or {}).get("nodes") or []:
            for dec in nd.get("decisions") or []:
                for rel in dec.get("kb_nodes") or []:
                    expected_kb_files.add(_kb_rel_to_html_name(str(rel)))
                for doc_ref in dec.get("analysis_docs") or []:
                    ds = str(doc_ref).strip()
                    if ds.endswith(".md") and not ds.startswith("dr:"):
                        expected_kb_files.add(_kb_rel_to_html_name(ds))
    assert expected_kb_files.issubset(set(kb_pages.keys()))
    for fname, expected_content in kb_pages.items():
        disk_path = kb_dir / fname
        assert disk_path.is_file(), f"Missing generated KB HTML file: {disk_path}"
        assert disk_path.read_text(encoding="utf-8") == expected_content
    static_html = html.split("<script>", 1)[0]
    for href in re.findall(r'href="\./kb/([^"#?]+)"', static_html):
        assert (kb_dir / href).is_file(), f"Dangling ./kb/{href} link in docs/index.html"

    # Strict PII, local path, forbidden digit, IP filename, and legacy cliché check across ALL artifacts
    artifacts_to_check: dict[str, str] = {
        "data/competitions.json": raw_json,
        "README.md": readme,
        "docs/index.html": html,
    }
    for kb_file in sorted(kb_dir.glob("*.html")):
        artifacts_to_check[f"docs/kb/{kb_file.name}"] = kb_file.read_text(encoding="utf-8")

    for label, content in artifacts_to_check.items():
        for forbidden in FORBIDDEN_SUBSTRINGS:
            assert forbidden not in content, f"Forbidden {forbidden!r} leaked in {label}"
        assert IP_FILENAME_RE.findall(content) == [], f"Forbidden hardware IP filename leaked in {label}"
        assert "手工联动修改" not in content, f"Legacy generic cliché '手工联动修改' leaked in {label}"

    for expected in ("#162 / 1,109", "1.0345437", "1.83875", "33.81753", "0.766"):
        assert expected in readme
        assert expected in html


def test_daily_summaries_schema_rendering_and_hygiene():
    raw_daily = (ROOT / "data" / "daily_summaries.json").read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_SUBSTRINGS:
        assert forbidden not in raw_daily, f"Forbidden {forbidden!r} leaked in data/daily_summaries.json"
    assert IP_FILENAME_RE.findall(raw_daily) == []

    daily = load_daily_summaries()
    entries = daily.get("entries") or []
    assert len(entries) >= 1
    dates = [str(e.get("date") or "") for e in entries]
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) for d in dates)
    assert dates == sorted(dates, reverse=True)
    assert "2026-12-28" in dates
    for entry in entries:
        _assert_localized_text(entry.get("headline"), f"daily[{entry['date']}].headline")
        _assert_localized_text(entry.get("overview"), f"daily[{entry['date']}].overview")
        assert isinstance(entry.get("competitions"), list) and len(entry["competitions"]) >= 1

    html_doc = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert 'id="daily-summaries"' in html_doc
    assert 'id="hdr-daily"' in html_doc
    assert 'data-daily-date="2026-12-28"' in html_doc
    assert "const DAILY_SUMMARIES =" in html_doc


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


def test_active_ai_competitions_roadmaps_feasibility_semantic_separation_and_math_dedup():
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

    all_wwh_zh: set[str] = set()
    for it in flagged_active:
        iid = it["id"]
        assert it.get("kb_slug")
        assert it.get("kb_path") == f"competitions/{it['kb_slug']}.md"
        assert it.get("director_slug")

        rm = it.get("roadmap")
        assert isinstance(rm, dict), f"Missing roadmap on {iid}"

        # Concrete What / Why / How + Fishbone Spine
        wwh_i18n = rm.get("what_why_how_i18n")
        assert isinstance(wwh_i18n, dict), f"{iid}: missing what_why_how_i18n"
        for lang in ("zh", "en"):
            loc = wwh_i18n.get(lang)
            assert isinstance(loc, dict), f"{iid}: missing what_why_how_i18n.{lang}"
            for k in ("what", "why", "how"):
                assert isinstance(loc.get(k), str) and len(loc[k].strip()) >= 25, (
                    f"{iid}: what_why_how_i18n.{lang}.{k} too generic or empty"
                )
                if lang == "zh":
                    assert CJK_RE.search(loc[k]), f"{iid}: what_why_how_i18n.zh.{k} must contain Chinese text"
        wwh_sig = f"{wwh_i18n['zh']['what']}|{wwh_i18n['zh']['why']}|{wwh_i18n['zh']['how']}"
        assert wwh_sig not in all_wwh_zh, f"{iid}: duplicate what_why_how_i18n across competitions"
        all_wwh_zh.add(wwh_sig)

        assert "fishbone_spine" not in rm, f"{iid}: legacy fishbone_spine must be removed"
        rt = rm.get("route_tree")
        assert isinstance(rt, dict), f"{iid}: missing roadmap.route_tree"
        assert rt.get("semantics") in (None, "how-only")
        axes = rt.get("axes")
        assert isinstance(axes, list) and len(axes) >= 2, f"{iid}: route_tree.axes must have >=2 how axes"
        mapped_rt_nodes: set[str] = set()
        for ax in axes:
            ax_id = str(ax.get("axis_id") or "")
            disc = str(ax.get("discipline") or "")
            _assert_localized_text(ax.get("label"), f"{iid}.route_tree.axes[{ax_id}].label")
            for chk in (ax_id, disc, ax["label"]["zh"], ax["label"]["en"]):
                assert not FORBIDDEN_AXIS_RE.search(chk), (
                    f"{iid}: route_tree axis {ax_id!r} violates how-only semantics: {chk!r}"
                )
            for rnid in ax.get("node_ids") or []:
                mapped_rt_nodes.add(str(rnid))

        tm = rm.get("tradeoff_model")
        assert isinstance(tm, dict), f"{iid}: missing roadmap.tradeoff_model"
        assert len(tm.get("subproblem_variables") or []) >= 2
        assert len(tm.get("solutions") or []) >= 2
        for sol in tm.get("solutions") or []:
            assert sol.get("data_tier") in {"recorded_runs_and_proofs", "recorded_ledger_and_maze_edges"}
            assert str(sol.get("source_ref") or "").strip()

        se = rm.get("structured_evidence")
        assert isinstance(se, dict), f"{iid}: missing roadmap.structured_evidence"
        for dim in ("problem_analysis", "approach_route", "theoretical_bounds", "difficulties_bottlenecks"):
            entries = se.get(dim)
            assert isinstance(entries, list) and len(entries) >= 1, (
                f"{iid}: structured_evidence missing {dim}"
            )
            for ev in entries:
                cit = str(ev.get("citation") or "")
                lnk = str(ev.get("derivation_or_empirical_link") or "")
                assert not re.search(r"\.md#[A-Z0-9_]+", cit), f"{iid}: non-existent #NODE_ID citation {cit!r}"
                assert not lnk.startswith(("Synced from ", "Mapped to route_tree axis")), (
                    f"{iid}: boilerplate structured_evidence link {lnk!r}"
                )

        # Plain-language math explainers
        explainers = rm.get("math_explainers")
        assert isinstance(explainers, list) and len(explainers) >= 4, f"{iid}: expected >= 4 math_explainers"
        explainer_ids: list[str] = []
        explainer_concepts_zh: set[str] = set()
        for ex in explainers:
            ex_id = ex.get("id")
            assert isinstance(ex_id, str) and ex_id.strip(), f"{iid}: math_explainer missing id"
            assert ex_id not in explainer_ids, f"{iid}: duplicate math_explainer id {ex_id!r}"
            explainer_ids.append(ex_id)
            assert isinstance(ex.get("formula"), str) and ex["formula"].strip(), f"{iid}: {ex_id} missing formula"
            _assert_localized_text(ex.get("concept"), f"{iid}.math_explainers[{ex_id}].concept")
            _assert_localized_text(ex.get("plain_meaning"), f"{iid}.math_explainers[{ex_id}].plain_meaning")
            _assert_localized_text(ex.get("why_it_matters"), f"{iid}.math_explainers[{ex_id}].why_it_matters")
            c_zh = ex["concept"]["zh"].strip()
            assert c_zh not in explainer_concepts_zh, f"{iid}: duplicate math concept title {c_zh!r}"
            explainer_concepts_zh.add(c_zh)

        # Interactive roadmap nodes: feasibility pre-study, verdict_tag, semantic separation, 0-duplicate formula_refs
        nodes = rm.get("nodes")
        assert isinstance(nodes, list) and len(nodes) >= 4, f"{iid}: expected >= 4 nodes"
        node_ids: set[str] = set()
        tried_count = 0
        untried_count = 0
        nodes_by_edge_id: dict[str, dict] = {}
        all_node_formula_refs: list[str] = []

        for node in nodes:
            nid = node.get("id")
            assert isinstance(nid, str) and nid.strip(), f"{iid}: node missing id"
            assert nid not in node_ids, f"{iid}: duplicate node id {nid!r}"
            node_ids.add(nid)

            status = node.get("status")
            assert status in VALID_NODE_STATUSES, f"{iid}.{nid}: invalid node status {status!r}"
            tried = node.get("tried")
            assert isinstance(tried, bool), f"{iid}.{nid}: tried must be bool"
            if status == "OPEN":
                assert tried is False, f"{iid}.{nid}: OPEN node must have tried=False"
            else:
                assert tried is True, f"{iid}.{nid}: non-OPEN node must have tried=True"
            if tried:
                tried_count += 1
            else:
                untried_count += 1

            _assert_localized_text(node.get("title"), f"{iid}.nodes[{nid}].title")
            _assert_localized_text(node.get("short_summary"), f"{iid}.nodes[{nid}].short_summary")

            # Requirement 6: concise intuitive verdict_tag
            vtag = node.get("verdict_tag")
            _assert_localized_text(vtag, f"{iid}.nodes[{nid}].verdict_tag")
            assert len(vtag["zh"]) <= 45 and len(vtag["en"]) <= 60, f"{iid}.{nid}: verdict_tag too verbose"

            # Requirement 7: pre-selection feasibility_study on every node
            fstudy = node.get("feasibility_study")
            assert isinstance(fstudy, dict), f"{iid}.{nid}: missing feasibility_study"
            assert fstudy.get("verdict") in VALID_NODE_FEASIBILITY_VERDICTS, (
                f"{iid}.{nid}: invalid feasibility_study.verdict {fstudy.get('verdict')!r}"
            )
            _assert_localized_text(fstudy, f"{iid}.nodes[{nid}].feasibility_study")

            # Requirement 5: strict semantic separation across all 6 detail fields
            details = node.get("details")
            assert isinstance(details, dict), f"{iid}.{nid}: missing details dict"
            seen_zh_vals: dict[str, str] = {}
            seen_en_vals: dict[str, str] = {}
            for dk in NODE_DETAIL_KEYS:
                _assert_localized_text(details.get(dk), f"{iid}.nodes[{nid}].details.{dk}")
                zh_v = details[dk]["zh"].strip()
                en_v = details[dk]["en"].strip()
                assert zh_v not in seen_zh_vals, (
                    f"{iid}.{nid}: duplicate zh text between details.{dk} and details.{seen_zh_vals[zh_v]}"
                )
                assert en_v not in seen_en_vals, (
                    f"{iid}.{nid}: duplicate en text between details.{dk} and details.{seen_en_vals[en_v]}"
                )
                seen_zh_vals[zh_v] = dk
                seen_en_vals[en_v] = dk

            pa_zh = details["problem_analysis"]["zh"].strip()
            pa_en = details["problem_analysis"]["en"].strip()
            for bad_p in SOLUTION_CLICHE_PREFIXES_ZH:
                assert not pa_zh.startswith(bad_p), (
                    f"{iid}.{nid}: problem_analysis.zh starts with solution action cliché {bad_p!r}: {pa_zh!r}"
                )
            for bad_p in SOLUTION_CLICHE_PREFIXES_EN:
                assert not pa_en.startswith(bad_p), (
                    f"{iid}.{nid}: problem_analysis.en starts with solution action cliché {bad_p!r}: {pa_en!r}"
                )

            # Requirement 8: strict 1-to-1 non-overlapping formula_refs per node
            refs = node.get("formula_refs")
            assert isinstance(refs, list) and len(refs) >= 1, f"{iid}.{nid}: expected >= 1 formula_ref"
            for ref in refs:
                assert ref in explainer_ids, f"{iid}.{nid}: unknown formula_ref {ref!r}"
                all_node_formula_refs.append(ref)

            assert isinstance(node.get("decisions"), list) and len(node["decisions"]) >= 1, (
                f"{iid}.{nid}: missing R1 decisions[]"
            )
            for dec in node["decisions"]:
                rat_zh = str((dec.get("rationale") or {}).get("zh") or "")
                assert CJK_RE.search(rat_zh), f"{iid}.{nid}: rationale.zh missing Chinese prose: {rat_zh!r}"
            evs = node.get("evidence_entries")
            assert isinstance(evs, list) and len(evs) >= 4, f"{iid}.{nid}: missing 4-dim evidence_entries[]"
            assert {"problem_analysis", "approach_route", "theoretical_bounds", "difficulties_bottlenecks"}.issubset(
                {str(ev.get("dimension") or "") for ev in evs}
            )
            for ev in evs:
                cit = str(ev.get("citation") or "")
                lnk = str(ev.get("derivation_or_empirical_link") or "")
                assert not re.search(r"\.md#[A-Z0-9_]+", cit), f"{iid}.{nid}: non-existent #NODE_ID citation {cit!r}"
                assert not lnk.startswith(("Synced from ", "Mapped to route_tree axis")), (
                    f"{iid}.{nid}: boilerplate evidence link {lnk!r}"
                )
                assert len(lnk.strip()) >= 20, f"{iid}.{nid}: terse derivation_or_empirical_link {lnk!r}"
                if ev.get("basis") == "official_verifier_code":
                    assert re.search(r"(\.py|\.so|\.json|verifier|kickmix|bench)", cit, re.IGNORECASE), (
                        f"{iid}.{nid}: official_verifier_code without script/verifier citation {cit!r}"
                    )

            edge_id = node.get("edge_id")
            if edge_id is not None:
                nodes_by_edge_id[str(edge_id)] = node

        assert node_ids.issubset(mapped_rt_nodes), (
            f"{iid}: unmapped nodes in route_tree: {sorted(node_ids - mapped_rt_nodes)}"
        )

        assert len(all_node_formula_refs) == len(set(all_node_formula_refs)), (
            f"{iid}: duplicate formula_refs shared across different stages: {all_node_formula_refs}"
        )
        assert tried_count >= 1
        if not bool((rm.get("maze_state") or {}).get("reopen_phase0_recommended")):
            assert untried_count >= 1

        # Fastest-Maze synced state & feasibility parity
        maze = rm["maze_state"]
        edges = maze.get("edges")
        assert isinstance(edges, list) and len(edges) > 0
        edges_by_id: dict[str, dict] = {}
        for edge in edges:
            eid = edge["edge_id"]
            edges_by_id[eid] = edge
            assert edge.get("status") in VALID_EDGE_STATUSES
            assert edge.get("feasibility_status") in VALID_EDGE_FEASIBILITY, (
                f"{iid}.{eid}: missing/invalid feasibility_status {edge.get('feasibility_status')!r}"
            )
            assert isinstance(edge.get("feasibility_notes"), str)
            _assert_localized_text(
                edge.get("feasibility_notes_i18n"),
                f"{iid}.edges[{eid}].feasibility_notes_i18n",
            )
            assert eid in nodes_by_edge_id

        live_maze_file = DIRECTOR_ROOT / "competitions" / it["director_slug"] / "maze_state.json"
        if live_maze_file.exists():
            live_maze = json.loads(live_maze_file.read_text(encoding="utf-8"))
            assert maze.get("current_node") == live_maze.get("current_node")
            live_act = live_maze.get("active_branch") if "active_branch" in live_maze else live_maze.get("active_edge_id")
            live_fb = live_maze.get("fallback_branch") if "fallback_branch" in live_maze else live_maze.get("fallback_edge_id")
            assert maze.get("active_branch") == live_act
            assert maze.get("fallback_branch") == live_fb
            live_edges = live_maze.get("edges") or {}
            assert set(edges_by_id.keys()) == set(live_edges.keys())
            for eid, live_e in live_edges.items():
                assert edges_by_id[eid]["status"] == live_e["status"]
                assert edges_by_id[eid]["feasibility_status"] == live_e.get("feasibility_status")

        live_dec_file = DIRECTOR_ROOT / "competitions" / it["director_slug"] / "decisions.jsonl"
        if live_dec_file.exists():
            sot_ids = {
                json.loads(ln)["decision_id"]
                for ln in live_dec_file.read_text(encoding="utf-8").splitlines()
                if ln.strip()
            }
            json_ids = {
                dec["decision_id"]
                for nd in nodes
                for dec in nd.get("decisions") or []
            }
            assert json_ids == sot_ids, (
                f"{iid}: decisions.jsonl SoT mismatch (missing={sorted(sot_ids - json_ids)}, orphan={sorted(json_ids - sot_ids)})"
            )


def test_3zone_route_tree_tradeoff_tools_u20x_and_clickable_kb_links():
    data = load_data()
    tools_manifest = load_tools_manifest()
    html = build_html(data, tools_manifest=tools_manifest)
    readme = build_readme(data)
    active_items = [it for it in data["items"] if it.get("is_active_ai_competition")]

    assert '<html lang="zh-CN">' in html
    assert 'id="diagram-lightbox"' in html
    assert 'id="u20x-control-plane"' in html
    assert 'id="tools-downloads"' in html
    assert 'href="./kb/index.html"' in html
    assert f'href="./kb/{MAZE_TECH_SLUG}.html"' in html
    assert "<script src=" not in html.lower()
    assert 'rel="stylesheet"' not in html.lower()
    assert "fishbone-svg" not in html

    # Verify 3-platform tools manifest has Linux / Mac / Windows with 3 tools each
    plats = tools_manifest.get("platforms") or {}
    for plat_key in ("linux", "mac", "windows"):
        assert plat_key in plats
        names = " ".join(str(t.get("name") or "") for t in plats[plat_key].get("tools") or [])
        assert "Clash Verge" in names and "RustDesk" in names and "TwinDesk" in names
        for t in plats[plat_key].get("tools") or []:
            assert str(t.get("url") or "").startswith(f"/tools/{plat_key}/")

    full_route_trees = re.findall(
        r'(<svg class="route-tree-svg" data-comp-id="[^"]+"[^>]*>.*?</svg>)',
        html,
        flags=re.DOTALL,
    )
    assert len(full_route_trees) == 12
    assert len(set(full_route_trees)) == 12, "Route-Tree SVGs are not uniquely tailored across all 12 competitions!"

    full_tradeoffs = re.findall(
        r'(<svg class="tradeoff-svg" data-comp-id="[^"]+"[^>]*>.*?</svg>)',
        html,
        flags=re.DOTALL,
    )
    assert len(full_tradeoffs) == 12

    full_fsms = re.findall(
        r'(<svg class="maze-fsm-svg" data-comp-id="[^"]+"[^>]*>.*?</svg>)',
        html,
        flags=re.DOTALL,
    )
    assert len(full_fsms) == 12
    assert len(set(full_fsms)) == 12, "Maze State Machine SVGs must reflect per-competition live state!"

    rt_by_comp = {
        re.search(r'data-comp-id="([^"]+)"', svg).group(1): svg  # type: ignore[union-attr]
        for svg in full_route_trees
    }
    fsm_by_comp = {
        re.search(r'data-comp-id="([^"]+)"', svg).group(1): svg  # type: ignore[union-attr]
        for svg in full_fsms
    }

    for it in active_items:
        iid = it["id"]
        kb_slug = it["kb_slug"]
        assert iid in rt_by_comp
        assert iid in fsm_by_comp

        # Strict how-only multi-axis route tree SVG containing every roadmap node
        rt_svg = rt_by_comp[iid]
        assert 'data-tree-semantics="how-only"' in rt_svg
        for node in it["roadmap"]["nodes"]:
            nid = node["id"]
            assert f'data-rt-node-id="{nid}"' in rt_svg, (
                f"{iid}: node {nid!r} missing from how-only route-tree SVG"
            )

        # Every FSM SVG must include S0..S6 including S1 Feasibility Gate
        fsm_svg = fsm_by_comp[iid]
        for state_code in ("S0", "S1", "S2", "S3", "S4", "S5", "S6"):
            assert f'data-fsm-state="{state_code}"' in fsm_svg, (
                f"{iid}: state {state_code} missing from maze-fsm-svg"
            )

        # Clickable web KB link + Obsidian deep link must exist in docs/index.html & README.md
        assert f'href="./kb/{kb_slug}.html"' in html, f"{iid}: missing clickable ./kb/{kb_slug}.html link"
        assert f"Compete-Forge%2Fcompetitions%2F{kb_slug}" in html, f"{iid}: missing Obsidian deep link"
        assert f"docs/kb/{kb_slug}.html" in readme, f"{iid}: missing KB link in README.md"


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
    assert "window.__XSS=1;" in script_body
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


def test_kb_mathml_rendering_nested_lists_and_table_pipes():
    """All generated KB HTML pages must emit valid MathML Core without raw $$/LaTeX leaks or broken table pipes."""
    kb_dir = ROOT / "docs" / "kb"
    raw_latex_re = re.compile(
        r"\\(?:begin|end|frac|hat|Delta|alpha|varepsilon|epsilon|sum|min|max|cdot|leftarrow|le|ge|in\b|Omega|text|texttt|left|right|big|quad|qquad|circ)\b"
    )
    pages = sorted(kb_dir.glob("*.html"))
    assert len(pages) >= 14

    total_math = 0
    for page in pages:
        txt = page.read_text(encoding="utf-8")
        body = txt.split('<article class="kb-article">', 1)[1].split("</article>", 1)[0]
        body_no_code = re.sub(r"<pre[\s\S]*?</pre>", "", body)
        body_no_code = re.sub(r"<code>[\s\S]*?</code>", "", body_no_code)
        total_math += len(re.findall(r"<math\b", body_no_code))
        assert "$$" not in body_no_code, f"Raw $$ leaked in {page.name}"
        assert raw_latex_re.findall(body_no_code) == [], (
            f"Raw LaTeX leaked in {page.name}: {raw_latex_re.findall(body_no_code)[:5]}"
        )
        assert "kb-math-fallback" not in body_no_code, f"Unexpected fallback math in {page.name}"
        assert "$1.0$" not in body_no_code, f"Unrendered numeric inline math $1.0$ in {page.name}"

    assert total_math >= 200

    # Fastest-Maze specific assertions: piecewise cases mtable, fractions mfrac, and unified numbered Section 2 list
    maze_html = (kb_dir / f"{MAZE_TECH_SLUG}.html").read_text(encoding="utf-8")
    assert "<mtable>" in maze_html
    assert "<mfrac>" in maze_html
    assert maze_html.count('class="kb-math-block"') == 4
    sec2 = maze_html.split("<h2>2.", 1)[1].split("<h2>3.", 1)[0]
    assert sec2.count("<ol>") == 1, f"Section 2 must be a single <ol>, got {sec2.count('<ol>')}"
    assert sec2.count("<li>") == 3, f"Section 2 must have 3 <li> items, got {sec2.count('<li>')}"
    assert "<ul>" in maze_html and "<li><code>self_built_tool_performance</code>" in maze_html

    # Table pipe inside |$...$| math in ieee-ies-genai-2027.html must not split row into extra <td> cells
    ies_html = (kb_dir / "ieee-ies-genai-2027.html").read_text(encoding="utf-8")
    for tr in re.findall(r"<tr>[\s\S]*?</tr>", ies_html):
        if "surr" in tr:
            tds = re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr)
            assert len(tds) == 6, f"Pipe inside math split table row into {len(tds)} cells"
            assert any("<math" in td for td in tds)
            break
    else:
        raise AssertionError("Expected surrogate formula table row in ieee-ies-genai-2027.html")

    # Mobile & offline self-containment checks on docs/index.html
    index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "<script src=" not in index_html.lower()
    assert 'rel="stylesheet"' not in index_html.lower()
    assert 'id="comp-quick-jump"' in index_html
    assert 'id="fab-top"' in index_html
    for tok in FORBIDDEN_SUBSTRINGS:
        assert tok not in index_html
        assert tok not in maze_html
