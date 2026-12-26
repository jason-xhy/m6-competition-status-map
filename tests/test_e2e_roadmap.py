"""Headless Chrome E2E acceptance tests for the bilingual M6 Competition Status Map, interactive roadmaps, Fastest-Maze view, and plain-language math."""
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

# Phrases that indicate legacy English-only HTML or untranslated English UI in zh mode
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
          const selectors = '.card, .roadmap-panel, .rm-node, .rm-node-toggle, .rm-node-body, .maze-panel, .math-panel';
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


def _verify_all_nodes_expand_collapse(page: Page, active_items: list[dict[str, Any]], lang: str) -> None:
    for item in active_items:
        iid = item["id"]
        panel = page.locator(f"#roadmap-{iid}")
        nodes_data = item["roadmap"]["nodes"]
        nodes_by_id = {n["id"]: n for n in nodes_data}

        toggles = panel.locator(".rm-node-toggle")
        toggle_count = toggles.count()
        assert toggle_count == len(nodes_data), (
            f"[{lang}] #roadmap-{iid}: expected {len(nodes_data)} node toggles, got {toggle_count}"
        )

        # Verify both tried and untried nodes render with distinct status classes/badges
        tried_nodes = panel.locator(".rm-node.tried-true")
        untried_nodes = panel.locator(".rm-node.tried-false")
        assert tried_nodes.count() >= 1, f"[{lang}] #roadmap-{iid}: expected >= 1 tried node"
        assert untried_nodes.count() >= 1, f"[{lang}] #roadmap-{iid}: expected >= 1 untried node"

        for idx in range(toggle_count):
            toggle = toggles.nth(idx)
            node_el = toggle.locator("xpath=ancestor::*[contains(@class,'rm-node')][1]")
            node_id = node_el.get_attribute("data-node-id")
            assert node_id in nodes_by_id, f"[{lang}] #roadmap-{iid}: unknown data-node-id={node_id!r}"

            controls_id = toggle.get_attribute("aria-controls")
            assert controls_id, f"[{lang}] #roadmap-{iid}.{node_id}: missing aria-controls"
            body = page.locator(f"#{controls_id}")
            assert body.count() == 1, f"[{lang}] #roadmap-{iid}.{node_id}: missing #{controls_id}"

            assert toggle.get_attribute("aria-expanded") == "false"
            assert not body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body should start collapsed"

            # Expand
            toggle.click()
            assert toggle.get_attribute("aria-expanded") == "true"
            assert body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body did not expand"
            body_text = body.inner_text()
            assert body_text.strip(), f"[{lang}] #roadmap-{iid}.{node_id}: empty expanded body"

            expected_details = nodes_by_id[node_id]["details"]
            for dk in NODE_DETAIL_KEYS:
                expected_val = expected_details[dk][lang].strip()
                assert expected_val in body_text, (
                    f"[{lang}] #roadmap-{iid}.{node_id}: missing {dk}[{lang}] in expanded body"
                )

            # Collapse
            toggle.click()
            assert toggle.get_attribute("aria-expanded") == "false"
            assert not body.is_visible(), f"[{lang}] #roadmap-{iid}.{node_id}: body did not collapse"


def _verify_maze_panels_against_source(page: Page, active_items: list[dict[str, Any]], lang: str) -> None:
    for item in active_items:
        iid = item["id"]
        maze_el = page.locator(f"#maze-{iid}")
        assert maze_el.count() == 1, f"[{lang}] Missing #maze-{iid}"
        assert maze_el.is_visible(), f"[{lang}] #maze-{iid} not visible"

        expected_maze = _load_expected_maze(item)
        maze_text = maze_el.inner_text()

        assert expected_maze["current_node"] in maze_text, (
            f"[{lang}] #maze-{iid}: missing current_node {expected_maze['current_node']!r}"
        )
        if expected_maze.get("active_branch"):
            assert expected_maze["active_branch"] in maze_text, (
                f"[{lang}] #maze-{iid}: missing active_branch {expected_maze['active_branch']!r}"
            )
        if expected_maze.get("fallback_branch"):
            assert expected_maze["fallback_branch"] in maze_text, (
                f"[{lang}] #maze-{iid}: missing fallback_branch {expected_maze['fallback_branch']!r}"
            )

        direction = expected_maze["direction"]
        if lang == "en":
            assert direction in maze_text.lower(), f"[en] #maze-{iid}: missing direction {direction!r}"
        else:
            expected_zh_dir = "高" if direction == "higher" else "低"
            assert expected_zh_dir in maze_text, f"[zh] #maze-{iid}: missing zh direction {expected_zh_dir!r}"

        edges = expected_maze["edges"]
        edge_iter = edges.values() if isinstance(edges, dict) else edges
        for edge in edge_iter:
            eid = edge["edge_id"]
            assert eid in maze_text, f"[{lang}] #maze-{iid}: missing edge_id {eid!r}"
            edge_card = maze_el.locator(f'[data-edge-id="{eid}"]')
            if edge_card.count() == 1:
                assert edge_card.get_attribute("data-edge-status") == edge["status"], (
                    f"[{lang}] #maze-{iid}.{eid}: status attribute mismatch"
                )
            else:
                assert edge["status"] in maze_text, (
                    f"[{lang}] #maze-{iid}.{eid}: status {edge['status']!r} not visible"
                )


def test_e2e_bilingual_roadmaps_maze_math_desktop(target_url: str) -> None:
    active_items = _load_active_items()
    payload = _load_payload()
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

        # Verify all 12 roadmaps, maze panels, and math panels render in zh
        assert page.locator("#roadmaps-empty").is_hidden()
        zh_snapshots: dict[str, tuple[str, str, str]] = {}
        for it in active_items:
            iid = it["id"]
            panel = page.locator(f"#roadmap-{iid}")
            maze_el = page.locator(f"#maze-{iid}")
            math_el = page.locator(f"#math-{iid}")
            assert panel.is_visible(), f"#roadmap-{iid} not visible in zh"
            assert maze_el.is_visible(), f"#maze-{iid} not visible in zh"
            assert math_el.is_visible(), f"#math-{iid} not visible in zh"
            p_txt = panel.inner_text()
            m_txt = maze_el.inner_text()
            g_txt = math_el.inner_text()
            assert CJK_RE.search(p_txt) and CJK_RE.search(m_txt) and CJK_RE.search(g_txt)
            zh_snapshots[iid] = (p_txt, m_txt, g_txt)

        # 2. Verify Fastest-Maze parity & expand/collapse every node across all 12 in zh
        _verify_maze_panels_against_source(page, active_items, "zh")
        _verify_all_nodes_expand_collapse(page, active_items, "zh")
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

        _verify_maze_panels_against_source(page, active_items, "en")
        _verify_all_nodes_expand_collapse(page, active_items, "en")
        _assert_no_overflow_or_overlap(page, 1440)

        # 4. Filter pills & search in English mode, then switch back to zh
        page.locator('button.pill[data-filter="active_roadmap"]').click()
        assert page.locator("#grid .card").count() == 12
        assert page.locator("#roadmaps-empty").is_hidden()

        page.locator('button.pill[data-filter="grant"]').click()
        assert page.locator("#grid .card").count() >= 1
        assert page.locator("#roadmaps-empty").is_visible()
        assert sum(1 for it in active_items if page.locator(f"#roadmap-{it['id']}").is_visible()) == 0

        page.locator('button.pill[data-filter="all"]').click()
        search_box = page.locator("#search")
        search_box.fill("frontieror")
        assert page.locator("#roadmap-frontieror-challenge").is_visible()
        visible_after_search = [
            it["id"] for it in active_items if page.locator(f"#roadmap-{it['id']}").is_visible()
        ]
        assert visible_after_search == ["frontieror-challenge"]
        search_box.fill("")
        assert page.locator("#grid .card").count() == len(payload["items"])

        # 5. Switch cleanly back to Chinese
        zh_btn.click()
        assert page.evaluate("document.documentElement.lang") == "zh-CN"
        assert "Active Roadmaps (12)" not in page.locator("body").inner_text()
        for it in active_items:
            assert page.locator(f"#roadmap-{it['id']}").is_visible()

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
        context = browser.new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        _attach_error_listeners(page, console_errors, page_errors, request_failed, http_error_responses)

        response = page.goto(target_url, wait_until="networkidle", timeout=30000)
        assert response is not None and response.status == 200

        assert page.evaluate("document.documentElement.lang") == "zh-CN"
        for it in active_items:
            assert page.locator(f"#roadmap-{it['id']}").is_visible()

        _assert_no_overflow_or_overlap(page, 390)

        # Expand first node of first active competition on mobile in zh & en and verify zero overflow
        first_toggle = page.locator(f"#roadmap-{active_items[0]['id']} .rm-node-toggle").first
        first_toggle.click()
        assert first_toggle.get_attribute("aria-expanded") == "true"
        _assert_no_overflow_or_overlap(page, 390)

        page.locator('#lang-toggle button[data-lang="en"]').click()
        assert page.evaluate("document.documentElement.lang") == "en"
        _assert_no_overflow_or_overlap(page, 390)

        first_toggle.click()
        assert first_toggle.get_attribute("aria-expanded") == "false"

        assert request_failed == [], f"Failed requests on mobile: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 responses on mobile: {http_error_responses}"
        assert console_errors == [], f"Console errors on mobile: {console_errors}"
        assert page_errors == [], f"Page errors on mobile: {page_errors}"

        context.close()
        browser.close()
