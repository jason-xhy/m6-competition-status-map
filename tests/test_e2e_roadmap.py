"""Headless Chrome E2E acceptance tests for the bilingual M6 Competition Status Map, bespoke zoomable Fishbone SVGs, 7-state Fastest-Maze FSM, sanitized KB reader pages, and deduplicated math."""
from __future__ import annotations

import functools
import http.server
import json
import os
import pathlib
import re
import socketserver
import threading
from typing import Any, Iterator

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "competitions.json"
DOCS_DIR = ROOT / "docs"
DIRECTOR_ROOT = pathlib.Path.home() / ".local" / "share" / "compete-director"
CHROME_EXECUTABLE = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

NODE_DETAIL_KEYS = (
    "problem_analysis",
    "approach_route",
    "difficulties_bottlenecks",
    "theoretical_bounds",
    "results",
    "reasons",
)

FORBIDDEN_ENGLISH_UI_IN_ZH = (
    "Requirements & Allowed Languages/Tools",
    "Problem Meaning & Tested Content",
    "Frontier Approaches, Formulas & Theoretical Limits",
    "Next-Round Hypothesis A & Rationale",
    "Fallback Plan & Rationale",
    "Prediction-vs-Actual Discrepancy",
    "Active Roadmaps (12)",
    "Submitted Entries",
    "Portfolio Readiness",
    "What/Why/How Roadmap",
    "What This Means in Plain English",
    "Why It Matters",
)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


@pytest.fixture(scope="module")
def target_url() -> Iterator[str]:
    env_url = os.environ.get("STATUS_MAP_URL", "").strip()
    if env_url:
        yield env_url
        return

    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    server = _ReusableTCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/index.html"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _load_payload() -> dict[str, Any]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def _load_active_items() -> list[dict[str, Any]]:
    payload = _load_payload()
    active = [it for it in payload["items"] if it.get("is_active_ai_competition") is True]
    assert len(active) == 12, f"Expected 12 active competitions in competitions.json, got {len(active)}"
    return active


def _load_expected_maze(item: dict[str, Any]) -> dict[str, Any]:
    slug = item["director_slug"]
    live_file = DIRECTOR_ROOT / "competitions" / slug / "maze_state.json"
    if live_file.exists():
        return json.loads(live_file.read_text(encoding="utf-8"))
    return item["roadmap"]["maze_state"]


def _attach_error_listeners(
    page: Page,
    console_errors: list[str],
    page_errors: list[str],
    request_failed: list[str],
    http_error_responses: list[str],
) -> None:
    page.on(
        "console",
        lambda msg: console_errors.append(f"{msg.type}: {msg.text}") if msg.type == "error" else None,
    )
    page.on("pageerror", lambda exc: page_errors.append(str(exc)))
    page.on(
        "requestfailed",
        lambda req: request_failed.append(f"{req.method} {req.url}: {req.failure}"),
    )
    page.on(
        "response",
        lambda resp: http_error_responses.append(f"{resp.status} {resp.url}")
        if resp.status >= 400
        else None,
    )


def _assert_no_overflow_or_overlap(page: Page, viewport_width: int) -> None:
    scroll_width = page.evaluate("document.documentElement.scrollWidth")
    client_width = page.evaluate("document.documentElement.clientWidth")
    assert scroll_width <= client_width and scroll_width <= viewport_width, (
        f"Horizontal overflow: scrollWidth={scroll_width}, clientWidth={client_width}, viewport={viewport_width}"
    )

    clipping_issues = page.evaluate(
        """() => {
          const issues = [];
          const selectors = '.card, .roadmap-panel, .board-zone, .svg-stage-wrap, .rt-inspector, .fsm-inspector, .rm-node, .rm-node-toggle, .rm-node-body, .tradeoff-panel, .maze-panel, .math-panel, .portal-section';
          document.querySelectorAll(selectors).forEach(el => {
            const st = getComputedStyle(el);
            if (st.display === 'none' || st.visibility === 'hidden' || el.offsetParent === null) return;
            if (el.scrollWidth > el.clientWidth + 2) {
              issues.push({
                cls: el.className,
                id: el.id || '',
                scrollWidth: el.scrollWidth,
                clientWidth: el.clientWidth,
              });
            }
          });
          return issues.slice(0, 10);
        }"""
    )
    assert clipping_issues == [], f"Clipped/overflowing containers at {viewport_width}px: {clipping_issues}"

    overlap_issues = page.evaluate(
        """() => {
          const overlaps = [];
          document.querySelectorAll('.roadmap-panel').forEach(panel => {
            if (getComputedStyle(panel).display === 'none') return;
            const nodes = Array.from(panel.querySelectorAll('.rm-node')).filter(n => n.offsetParent !== null);
            const rects = nodes.map(n => ({ id: n.dataset.nodeId || '', r: n.getBoundingClientRect() }));
            for (let i = 0; i < rects.length; i++) {
              for (let j = i + 1; j < rects.length; j++) {
                const a = rects[i].r;
                const b = rects[j].r;
                const xOverlap = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                const yOverlap = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                if (xOverlap > 2 && yOverlap > 2) {
                  overlaps.push({ panel: panel.id, a: rects[i].id, b: rects[j].id, xOverlap, yOverlap });
                }
              }
            }
          });
          return overlaps;
        }"""
    )
    assert overlap_issues == [], f"Overlapping .rm-node cards at {viewport_width}px: {overlap_issues}"

    # Verify SVG internal boxes (.fb-card-bg inside each fishbone & .fsm-box inside each FSM) never overlap
    svg_box_overlaps = page.evaluate(
        """() => {
          const bad = [];
          function checkBoxes(svgSelector, boxSelector) {
            document.querySelectorAll(svgSelector).forEach(svg => {
              if (svg.offsetParent === null) return;
              const boxes = Array.from(svg.querySelectorAll(boxSelector));
              const rects = boxes.map((el, idx) => ({ idx, r: el.getBoundingClientRect() }));
              for (let i = 0; i < rects.length; i++) {
                for (let j = i + 1; j < rects.length; j++) {
                  const a = rects[i].r, b = rects[j].r;
                  const xo = Math.min(a.right, b.right) - Math.max(a.left, b.left);
                  const yo = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
                  if (xo > 1.5 && yo > 1.5) {
                    bad.push({ comp: svg.dataset.compId || '', kind: svgSelector, i, j, xo, yo });
                  }
                }
              }
            });
          }
          checkBoxes('svg.route-tree-svg', '.rt-card-bg');
          checkBoxes('svg.maze-fsm-svg', '.fsm-box');
          return bad;
        }"""
    )
    assert svg_box_overlaps == [], f"Overlapping SVG cards detected: {svg_box_overlaps}"


def _verify_3zone_structure(page: Page, active_items: list[dict[str, Any]], lang: str) -> None:
    for item in active_items:
        iid = item["id"]
        panel = page.locator(f"#roadmap-{iid}")
        zones = panel.locator(":scope > section.board-zone")
        assert zones.count() == 3, f"[{lang}] #roadmap-{iid}: expected strictly 3 .board-zone children, got {zones.count()}"
        assert zones.nth(0).get_attribute("data-zone-index") == "1"
        assert zones.nth(0).get_attribute("data-zone-key") == "rules-and-problem"
        assert zones.nth(1).get_attribute("data-zone-index") == "2"
        assert zones.nth(1).get_attribute("data-zone-key") == "route-tree"
        assert zones.nth(2).get_attribute("data-zone-index") == "3"
        assert zones.nth(2).get_attribute("data-zone-key") == "state-machine"

        # Zero stray top-level sections outside the 3 zones
        stray = panel.evaluate(
            """el => Array.from(el.children)
              .filter(c => !c.classList.contains('rm-header') && !c.classList.contains('board-zone'))
              .map(c => c.className)"""
        )
        assert stray == [], f"[{lang}] #roadmap-{iid}: stray top-level children outside 3 zones: {stray}"


def _verify_all_nodes_expand_collapse(page: Page, active_items: list[dict[str, Any]], lang: str) -> None:
    for item in active_items:
        iid = item["id"]
        panel = page.locator(f"#roadmap-{iid}")
        nodes_data = item["roadmap"]["nodes"]
        nodes_by_id = {n["id"]: n for n in nodes_data}

        # Verify every roadmap node is plotted inside this competition's how-only route-tree SVG
        rt_svg = panel.locator("svg.route-tree-svg")
        assert rt_svg.count() == 1
        assert rt_svg.get_attribute("data-tree-semantics") == "how-only"
        rt_nodes = rt_svg.locator(".rt-node")
        assert rt_nodes.count() == len(nodes_data), (
            f"[{lang}] #roadmap-{iid}: expected {len(nodes_data)} route-tree SVG nodes, got {rt_nodes.count()}"
        )

        toggles = panel.locator(".rm-node-toggle")
        toggle_count = toggles.count()
        assert toggle_count == len(nodes_data), (
            f"[{lang}] #roadmap-{iid}: expected {len(nodes_data)} node toggles, got {toggle_count}"
        )

        tried_nodes = panel.locator(".rm-node.tried-true")
        untried_nodes = panel.locator(".rm-node.tried-false")
        assert tried_nodes.count() >= 1, f"[{lang}] #roadmap-{iid}: expected >= 1 tried node"
        if not bool((item["roadmap"].get("maze_state") or {}).get("reopen_phase0_recommended")):
            assert untried_nodes.count() >= 1, f"[{lang}] #roadmap-{iid}: expected >= 1 untried node"

        for idx in range(toggle_count):
            toggle = toggles.nth(idx)
            node_el = toggle.locator("xpath=ancestor::*[contains(@class,'rm-node')][1]")
            node_id = node_el.get_attribute("data-node-id")
            assert node_id in nodes_by_id, f"[{lang}] #roadmap-{iid}: unknown data-node-id={node_id!r}"

            controls_id = toggle.get_attribute("aria-controls")
            assert controls_id
            body = page.locator(f"#{controls_id}")
            assert body.count() == 1

            assert toggle.get_attribute("aria-expanded") == "false"
            assert not body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body should start collapsed"

            toggle.click()
            assert toggle.get_attribute("aria-expanded") == "true"
            assert body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body did not expand"
            body_text = body.inner_text()
            assert body_text.strip()

            node_obj = nodes_by_id[node_id]
            expected_details = node_obj["details"]
            for dk in NODE_DETAIL_KEYS:
                expected_val = expected_details[dk][lang].strip()
                assert expected_val in body_text, (
                    f"[{lang}] #roadmap-{iid}.{node_id}: missing {dk}[{lang}] in expanded body"
                )
            expected_feas = node_obj["feasibility_study"][lang].strip()
            assert expected_feas in body_text, (
                f"[{lang}] #roadmap-{iid}.{node_id}: missing feasibility_study[{lang}] in expanded body"
            )

            toggle.click()
            assert toggle.get_attribute("aria-expanded") == "false"
            assert not body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body did not collapse"


def _verify_maze_panels_against_source(page: Page, active_items: list[dict[str, Any]], lang: str) -> None:
    for item in active_items:
        iid = item["id"]
        maze_el = page.locator(f"#maze-{iid}")
        assert maze_el.count() == 1
        assert maze_el.is_visible()

        # Must contain interactive 7-state FSM SVG with S1 Feasibility Gate
        fsm_svg = maze_el.locator("svg.maze-fsm-svg")
        assert fsm_svg.count() == 1 and fsm_svg.is_visible()
        assert fsm_svg.locator('.fsm-node[data-fsm-state="S1"]').count() == 1

        expected_maze = _load_expected_maze(item)
        maze_text = maze_el.inner_text()

        assert expected_maze["current_node"] in maze_text
        if expected_maze.get("active_branch"):
            assert expected_maze["active_branch"] in maze_text
        if expected_maze.get("fallback_branch"):
            assert expected_maze["fallback_branch"] in maze_text

        direction = expected_maze["direction"]
        if lang == "en":
            assert direction in maze_text.lower()
        else:
            expected_zh_dir = "高" if direction == "higher" else "低"
            assert expected_zh_dir in maze_text

        edges = expected_maze["edges"]
        edge_iter = edges.values() if isinstance(edges, dict) else edges
        for edge in edge_iter:
            eid = edge["edge_id"]
            assert eid in maze_text
            edge_card = maze_el.locator(f'[data-edge-id="{eid}"]')
            if edge_card.count() >= 1:
                assert edge_card.first.get_attribute("data-edge-status") == edge["status"]


def _verify_route_tree_fsm_zoom_and_lightbox(page: Page, frontier_item: dict[str, Any], lang: str) -> None:
    iid = frontier_item["id"]
    panel = page.locator(f"#roadmap-{iid}")
    nodes = frontier_item["roadmap"]["nodes"]
    math_by_id = {m["id"]: m for m in frontier_item["roadmap"]["math_explainers"]}

    # 1. Click a tried route & a second distinct route (untried when available) directly on the how-only Route Tree SVG
    tried_node = next(n for n in nodes if n["tried"])
    second_node = next((n for n in nodes if not n["tried"]), next(n for n in nodes if n["id"] != tried_node["id"]))
    rt_insp = page.locator(f"#rt-inspector-{iid}")

    for target_node in (tried_node, second_node):
        nid = target_node["id"]
        svg_node = panel.locator(f'svg.route-tree-svg .rt-node[data-rt-node-id="{nid}"]')
        svg_node.click()
        assert rt_insp.get_attribute("data-selected-node") == nid
        insp_text = rt_insp.inner_text()
        # All details, feasibility, R1 decisions[], evidence_entries[] & unique math principle must appear
        for dk in NODE_DETAIL_KEYS:
            assert target_node["details"][dk][lang].strip() in insp_text
        assert target_node["feasibility_study"][lang].strip() in insp_text
        first_dec = target_node["decisions"][0]
        assert first_dec["step"] in insp_text
        assert first_dec["session_id"] in insp_text
        assert target_node["evidence_entries"][0]["citation"] in insp_text
        assert rt_insp.locator("a.trace-kb-link").count() >= 1
        ref_id = target_node["formula_refs"][0]
        assert math_by_id[ref_id]["concept"][lang].strip() in insp_text

        # Card list below must have synced-expanded
        card_toggle = panel.locator(f'.rm-node-toggle[data-node-id="{nid}"]')
        assert card_toggle.get_attribute("aria-expanded") == "true"
        card_toggle.click()
        assert card_toggle.get_attribute("aria-expanded") == "false"

    rt_insp.locator("[data-close-rt-insp]").click()
    assert rt_insp.get_attribute("data-selected-node") == ""

    # 2. Zoom controls (+ / - / reset) on inline Route Tree stage & FSM stage
    for stage_sel in (".rt-stage-wrap", ".fsm-stage-wrap"):
        stage = panel.locator(stage_sel)
        readout = stage.locator("[data-zoom-readout]")
        assert readout.inner_text() == "100%"
        stage.locator('[data-zoom-act="in"]').click()
        assert readout.inner_text() == "125%"
        stage.locator('[data-zoom-act="out"]').click()
        stage.locator('[data-zoom-act="out"]').click()
        assert readout.inner_text() == "75%"
        stage.locator('[data-zoom-act="reset"]').click()
        assert readout.inner_text() == "100%"

    # 3. Click S1, S3, S4, S5 on Fastest-Maze State Machine SVG
    fsm_insp = page.locator(f"#fsm-inspector-{iid}")
    panel.locator('svg.maze-fsm-svg .fsm-node[data-fsm-state="S1"]').click()
    assert fsm_insp.get_attribute("data-active-state") == "S1"
    assert tried_node["feasibility_study"][lang][:20] in fsm_insp.inner_text()

    expected_maze = _load_expected_maze(frontier_item)
    panel.locator('svg.maze-fsm-svg .fsm-node[data-fsm-state="S3"]').click()
    assert fsm_insp.get_attribute("data-active-state") == "S3"
    assert expected_maze["active_branch"] in fsm_insp.inner_text()
    assert f"{int(expected_maze.get('zero_gain_streak', 0))} / 2" in fsm_insp.inner_text()

    panel.locator('svg.maze-fsm-svg .fsm-node[data-fsm-state="S4"]').click()
    assert fsm_insp.get_attribute("data-active-state") == "S4"
    assert "-0.004866" in fsm_insp.inner_text()

    panel.locator('svg.maze-fsm-svg .fsm-node[data-fsm-state="S5"]').click()
    assert fsm_insp.get_attribute("data-active-state") == "S5"
    assert tried_node["verdict_tag"][lang] in fsm_insp.inner_text()

    # 4. Fullscreen Lightbox Modal on BOTH Route Tree SVG and State Machine SVG
    lb = page.locator("#diagram-lightbox")
    assert lb.is_hidden()

    panel.locator('.rt-stage-wrap [data-zoom-act="fullscreen"]').click()
    assert lb.is_visible()
    assert lb.locator("#lightbox-canvas svg.route-tree-svg").count() == 1
    lb.locator('[data-lb-zoom="in"]').click()
    assert lb.locator("#lightbox-zoom-readout").inner_text() == "125%"
    lb.locator(f'#lightbox-canvas .rt-node[data-rt-node-id="{tried_node["id"]}"]').click()
    assert tried_node["feasibility_study"][lang][:20] in lb.locator("#lightbox-inspector").inner_text()
    page.keyboard.press("Escape")
    assert lb.is_hidden()
    synced_toggle = panel.locator(f'.rm-node-toggle[data-node-id="{tried_node["id"]}"]')
    if synced_toggle.get_attribute("aria-expanded") == "true":
        synced_toggle.click()
    if rt_insp.locator("[data-close-rt-insp]").count() > 0:
        rt_insp.locator("[data-close-rt-insp]").click()

    panel.locator('.fsm-stage-wrap [data-zoom-act="fullscreen"]').click()
    assert lb.is_visible()
    assert lb.locator("#lightbox-canvas svg.maze-fsm-svg").count() == 1
    lb.locator('#lightbox-canvas .fsm-node[data-fsm-state="S1"]').click()
    assert tried_node["feasibility_study"][lang][:20] in lb.locator("#lightbox-inspector").inner_text()
    lb.locator("#lightbox-close").click()
    assert lb.is_hidden()


def _verify_tradeoff_interaction(page: Page, frontier_item: dict[str, Any]) -> None:
    iid = frontier_item["id"]
    to_panel = page.locator(f"#tradeoff-{iid}")
    assert to_panel.count() == 1 and to_panel.is_visible()
    assert to_panel.locator("svg.tradeoff-svg").count() == 1
    tbl = to_panel.locator(f"#to-table-{iid}")
    before_rows = tbl.locator("tbody tr").count()
    assert before_rows >= 2

    # Adjust first weight slider via input event and verify readout updates
    first_slider = to_panel.locator(".to-weight-slider").first
    var_id = first_slider.get_attribute("data-var-id")
    first_slider.fill("95")
    first_slider.dispatch_event("input")
    assert to_panel.locator(f'[data-weight-readout="{var_id}"]').inner_text() == "95%"
    assert tbl.locator('tbody tr[data-is-best="true"]').count() == 1

    # Switch Y axis variable
    y_sel = to_panel.locator(".to-axis-y")
    first_val = y_sel.locator("option").first.get_attribute("value")
    if first_val:
        y_sel.select_option(first_val)
    assert to_panel.locator("svg.tradeoff-svg").count() == 1

    # Toggle a method chip off and back on
    chips = to_panel.locator(".to-method-chip")
    if chips.count() >= 2:
        second_chip = chips.nth(1)
        second_chip.click()
        after_rows = tbl.locator("tbody tr").count()
        assert after_rows <= before_rows
        second_chip.click()
        assert tbl.locator("tbody tr").count() == before_rows

    to_panel.locator(".to-reset-weights").click()


def _verify_u20x_and_tools_ui(page: Page) -> None:
    u20x = page.locator("#u20x-control-plane")
    assert u20x.is_visible()
    # In standalone local HTTP server (/index.html), must render static card with zero iframe 404s
    assert u20x.locator("#u20x-standalone-card").is_visible()
    assert u20x.locator("#u20x-embed-frame").count() == 0

    tools = page.locator("#tools-downloads")
    assert tools.is_visible()
    for plat in ("linux", "mac", "windows"):
        col = tools.locator(f'.tools-plat-col[data-platform="{plat}"]')
        assert col.count() == 1 and col.is_visible()
        col_txt = col.inner_text()
        assert "Clash Verge" in col_txt and "RustDesk" in col_txt and "TwinDesk" in col_txt
        assert col.locator(f'a.tool-dl-btn[href^="/tools/{plat}/"]').count() == 3


def test_e2e_bilingual_roadmaps_maze_math_and_kb_desktop(target_url: str) -> None:
    active_items = _load_active_items()
    payload = _load_payload()
    frontier_item = next(it for it in active_items if it["id"] == "frontieror-challenge")
    assert pathlib.Path(CHROME_EXECUTABLE).exists(), f"Chrome not found at {CHROME_EXECUTABLE}"

    console_errors: list[str] = []
    page_errors: list[str] = []
    request_failed: list[str] = []
    http_error_responses: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXECUTABLE,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        _attach_error_listeners(page, console_errors, page_errors, request_failed, http_error_responses)

        response = page.goto(target_url, wait_until="networkidle", timeout=30000)
        assert response is not None and response.status == 200, f"HTTP failure loading {target_url}"

        assert request_failed == [], f"Failed requests: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 responses: {http_error_responses}"
        assert console_errors == [], f"Console errors on initial load: {console_errors}"
        assert page_errors == [], f"Page errors on initial load: {page_errors}"

        # 1. Fresh load defaults to zh with zero English UI leak
        assert page.evaluate("document.documentElement.lang") == "zh-CN"
        zh_btn = page.locator('#lang-toggle button[data-lang="zh"]')
        en_btn = page.locator('#lang-toggle button[data-lang="en"]')
        assert zh_btn.count() == 1 and en_btn.count() == 1
        assert "active" in (zh_btn.get_attribute("class") or "")

        body_zh = page.locator("body").inner_text()
        assert CJK_RE.search(page.locator("header").inner_text())
        assert CJK_RE.search(page.locator("#kpis").inner_text())
        for leaked in FORBIDDEN_ENGLISH_UI_IN_ZH:
            assert leaked not in body_zh, f"Untranslated English UI marker leaked in zh mode: {leaked!r}"

        # Verify all 12 roadmaps, maze panels, math panels, and clickable KB links render in zh
        assert page.locator("#roadmaps-empty").is_hidden()
        zh_snapshots: dict[str, tuple[str, str, str]] = {}
        for it in active_items:
            iid = it["id"]
            kb_slug = it["kb_slug"]
            panel = page.locator(f"#roadmap-{iid}")
            maze_el = page.locator(f"#maze-{iid}")
            math_el = page.locator(f"#math-{iid}")
            assert panel.is_visible()
            assert maze_el.is_visible()
            assert math_el.is_visible()
            assert panel.locator(f'.rm-header a.kb-link[href="./kb/{kb_slug}.html"]').count() == 1
            assert panel.locator('.rm-header a.kb-obs-link[href^="obsidian://open?vault=Obsidian%20Vault"]').count() == 1
            p_txt = panel.inner_text()
            m_txt = maze_el.inner_text()
            g_txt = math_el.inner_text()
            assert CJK_RE.search(p_txt) and CJK_RE.search(m_txt) and CJK_RE.search(g_txt)
            zh_snapshots[iid] = (p_txt, m_txt, g_txt)

        # 2. Verify 3-Zone DOM, Fastest-Maze parity, node expand/collapse, Route Tree/FSM/Trade-off/u20x/Tools in zh
        _verify_3zone_structure(page, active_items, "zh")
        _verify_maze_panels_against_source(page, active_items, "zh")
        _verify_all_nodes_expand_collapse(page, active_items, "zh")
        _verify_route_tree_fsm_zoom_and_lightbox(page, frontier_item, "zh")
        _verify_tradeoff_interaction(page, frontier_item)
        _verify_u20x_and_tools_ui(page)
        _assert_no_overflow_or_overlap(page, 1440)

        # 3. Switch to English via #lang-toggle button[data-lang="en"]
        en_btn.click()
        assert page.evaluate("document.documentElement.lang") == "en"
        assert "active" in (en_btn.get_attribute("class") or "")
        assert "Active Roadmaps (12)" in page.locator('button.pill[data-filter="active_roadmap"]').inner_text()
        assert "Submitted Entries" in page.locator("#kpis").inner_text()

        for it in active_items:
            iid = it["id"]
            p_en = page.locator(f"#roadmap-{iid}").inner_text()
            m_en = page.locator(f"#maze-{iid}").inner_text()
            g_en = page.locator(f"#math-{iid}").inner_text()
            assert p_en != zh_snapshots[iid][0], f"#roadmap-{iid} did not switch to en"
            assert m_en != zh_snapshots[iid][1], f"#maze-{iid} did not switch to en"
            assert g_en != zh_snapshots[iid][2], f"#math-{iid} did not switch to en"

        _verify_3zone_structure(page, active_items, "en")
        _verify_maze_panels_against_source(page, active_items, "en")
        _verify_all_nodes_expand_collapse(page, active_items, "en")
        _verify_route_tree_fsm_zoom_and_lightbox(page, frontier_item, "en")
        _verify_tradeoff_interaction(page, frontier_item)
        _verify_u20x_and_tools_ui(page)
        _assert_no_overflow_or_overlap(page, 1440)

        # 4. Filter pills & search in English mode, then switch back to zh
        page.locator('button.pill[data-filter="active_roadmap"]').click()
        assert page.locator("#grid .card").count() == 12
        assert page.locator("#roadmaps-empty").is_hidden()

        page.locator('button.pill[data-filter="grant"]').click()
        assert page.locator("#grid .card").count() >= 1
        assert page.locator("#roadmaps-empty").is_visible()

        page.locator('button.pill[data-filter="all"]').click()
        search_box = page.locator("#search")
        search_box.fill("frontieror")
        assert page.locator("#roadmap-frontieror-challenge").is_visible()
        search_box.fill("")
        assert page.locator("#grid .card").count() == len(payload["items"])

        # 5. Switch cleanly back to Chinese and navigate into sanitized KB reader page & back
        zh_btn.click()
        assert page.evaluate("document.documentElement.lang") == "zh-CN"

        # Click a trace KB link inside Route Tree inspector and verify it navigates with HTTP 200 (zero 404s)
        page.locator('#roadmap-frontieror-challenge svg.route-tree-svg .rt-node').first.click()
        trace_kb_link = page.locator('#rt-inspector-frontieror-challenge a.trace-kb-link').first
        assert trace_kb_link.count() == 1
        trace_kb_link.click()
        page.wait_for_load_state("networkidle")
        assert "/kb/" in page.url
        page.locator("a.kb-back").click()
        page.wait_for_load_state("networkidle")

        kb_link = page.locator('#roadmap-frontieror-challenge a.kb-link[href="./kb/frontieror-challenge.html"]').first
        kb_link.click()
        page.wait_for_load_state("networkidle")
        assert "kb/frontieror-challenge.html" in page.url
        kb_body = page.locator("body").inner_text()
        assert "FrontierOR" in kb_body and CJK_RE.search(kb_body)
        for forbidden in ("/Users/", "@gmail.com", "176", "186"):
            assert forbidden not in page.content(), f"Forbidden {forbidden!r} on live KB page"
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")

        # Navigate to KB index & Fastest-Maze methodology page, then back to main roadmap
        page.locator('a[href="./index.html"]').click()
        page.wait_for_load_state("networkidle")
        assert "kb/index.html" in page.url
        page.locator('a[href="./Fastest-Maze-Competition-Iteration.html"]').first.click()
        page.wait_for_load_state("networkidle")
        assert "Fastest-Maze-Competition-Iteration.html" in page.url
        maze_math = page.evaluate(
            """() => {
              const maths = Array.from(document.querySelectorAll('.kb-article math'));
              const boxes = maths.map(m => m.getBoundingClientRect());
              return {
                count: maths.length,
                nonZeroBoxes: boxes.filter(r => r.width > 0 && r.height > 0).length,
                hasMtable: !!document.querySelector('.kb-article math mtable'),
                hasMfrac: !!document.querySelector('.kb-article math mfrac'),
                rawDollarDollar: document.body.innerText.includes('$$'),
                rawCases: document.body.innerText.includes('\\\\begin{cases}'),
              };
            }"""
        )
        assert maze_math["count"] >= 14 and maze_math["nonZeroBoxes"] == maze_math["count"], f"Bad MathML boxes: {maze_math}"
        assert maze_math["hasMtable"] and maze_math["hasMfrac"], f"Missing mtable/mfrac in Fastest-Maze: {maze_math}"
        assert not maze_math["rawDollarDollar"] and not maze_math["rawCases"], f"Raw TeX leaked in Fastest-Maze: {maze_math}"
        page.locator("a.kb-back").click()
        page.wait_for_load_state("networkidle")
        assert page.locator("#roadmap-frontieror-challenge").is_visible()

        assert console_errors == [], f"Console errors after interactions: {console_errors}"
        assert page_errors == [], f"Page errors after interactions: {page_errors}"
        assert request_failed == [], f"Failed requests after interactions: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 responses after interactions: {http_error_responses}"

        context.close()
        browser.close()


def test_e2e_mobile_viewport_bilingual_and_no_overflow(target_url: str) -> None:
    active_items = _load_active_items()
    assert pathlib.Path(CHROME_EXECUTABLE).exists(), f"Chrome not found at {CHROME_EXECUTABLE}"

    console_errors: list[str] = []
    page_errors: list[str] = []
    request_failed: list[str] = []
    http_error_responses: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXECUTABLE,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        for vp_w, vp_h in ((390, 844), (360, 800)):
            context = browser.new_context(viewport={"width": vp_w, "height": vp_h}, is_mobile=True, has_touch=True)
            page = context.new_page()
            _attach_error_listeners(page, console_errors, page_errors, request_failed, http_error_responses)

            response = page.goto(target_url, wait_until="networkidle", timeout=30000)
            assert response is not None and response.status == 200

            assert page.evaluate("document.documentElement.lang") == "zh-CN"
            for it in active_items:
                assert page.locator(f"#roadmap-{it['id']}").is_visible()

            _assert_no_overflow_or_overlap(page, vp_w)

            # Mobile UX checks: 2-col KPIs, readable scrollable SVG, >=16px inputs, quick jump
            mobile_ux = page.evaluate(
                """() => {
                  const kpiLefts = new Set(Array.from(document.querySelectorAll('.kpi')).map(e => Math.round(e.getBoundingClientRect().left)));
                  const rtCanvas = document.querySelector('.rt-stage-wrap .svg-canvas');
                  const rtSvg = document.querySelector('svg.route-tree-svg');
                  const searchFs = parseFloat(getComputedStyle(document.querySelector('#search')).fontSize);
                  const axisFs = parseFloat(getComputedStyle(document.querySelector('.to-axis-x')).fontSize);
                  return {
                    kpiCols: kpiLefts.size,
                    rtCanvasW: rtCanvas ? Math.round(rtCanvas.getBoundingClientRect().width) : 0,
                    rtSvgW: rtSvg ? Math.round(rtSvg.getBoundingClientRect().width) : 0,
                    searchFs,
                    axisFs,
                  };
                }"""
            )
            assert mobile_ux["kpiCols"] == 2, f"Expected 2-col KPI grid at {vp_w}px: {mobile_ux}"
            assert mobile_ux["rtSvgW"] >= 700, f"Route tree SVG too tiny at {vp_w}px: {mobile_ux}"
            assert mobile_ux["searchFs"] >= 16 and mobile_ux["axisFs"] >= 16, f"Input font <16px at {vp_w}px: {mobile_ux}"

            # Quick-jump selector works on mobile
            second_id = active_items[1]["id"]
            page.locator("#comp-quick-jump").select_option(second_id)
            assert page.locator(f"#roadmap-{second_id}").is_visible()

            # Click Route Tree node & zoom in on mobile, verifying zero page overflow
            first_id = active_items[0]["id"]
            page.locator(f'#roadmap-{first_id} svg.route-tree-svg .rt-node').first.click()
            assert page.locator(f"#rt-inspector-{first_id}").get_attribute("data-selected-node") != ""
            page.locator(f'#roadmap-{first_id} .rt-stage-wrap [data-zoom-act="in"]').click()
            _assert_no_overflow_or_overlap(page, vp_w)

            first_toggle = page.locator(f"#roadmap-{first_id} .rm-node-toggle").first
            if first_toggle.get_attribute("aria-expanded") != "true":
                first_toggle.click()
            assert first_toggle.get_attribute("aria-expanded") == "true"
            _assert_no_overflow_or_overlap(page, vp_w)

            page.locator('#lang-toggle button[data-lang="en"]').click()
            assert page.evaluate("document.documentElement.lang") == "en"
            _assert_no_overflow_or_overlap(page, vp_w)

            first_toggle.click()
            assert first_toggle.get_attribute("aria-expanded") == "false"

            # Verify Fastest-Maze KB page on mobile viewport: compact topbar, MathML rendered, zero horizontal overflow
            kb_url = target_url.rsplit("/", 1)[0] + "/kb/Fastest-Maze-Competition-Iteration.html"
            kb_resp = page.goto(kb_url, wait_until="networkidle", timeout=30000)
            assert kb_resp is not None and kb_resp.status == 200
            kb_mob = page.evaluate(
                """() => {
                  const tb = document.querySelector('.kb-topbar').getBoundingClientRect();
                  const maths = Array.from(document.querySelectorAll('.kb-article math'));
                  return {
                    scrollW: document.documentElement.scrollWidth,
                    clientW: document.documentElement.clientWidth,
                    topbarH: Math.round(tb.height),
                    mathCount: maths.length,
                    hasMtable: !!document.querySelector('.kb-article math mtable'),
                    hasMfrac: !!document.querySelector('.kb-article math mfrac'),
                    rawDD: document.body.innerText.includes('$$'),
                    rawCases: document.body.innerText.includes('\\\\begin{cases}'),
                  };
                }"""
            )
            assert kb_mob["scrollW"] <= kb_mob["clientW"] and kb_mob["scrollW"] <= vp_w, f"KB overflow at {vp_w}px: {kb_mob}"
            assert kb_mob["topbarH"] <= 75, f"KB sticky topbar too tall at {vp_w}px: {kb_mob}"
            assert kb_mob["mathCount"] >= 14 and kb_mob["hasMtable"] and kb_mob["hasMfrac"], f"KB MathML issue at {vp_w}px: {kb_mob}"
            assert not kb_mob["rawDD"] and not kb_mob["rawCases"], f"Raw TeX on mobile KB at {vp_w}px: {kb_mob}"

            context.close()

        assert request_failed == [], f"Failed requests on mobile: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 responses on mobile: {http_error_responses}"
        assert console_errors == [], f"Console errors on mobile: {console_errors}"
        assert page_errors == [], f"Page errors on mobile: {page_errors}"

        browser.close()
