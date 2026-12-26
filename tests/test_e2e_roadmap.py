"""Headless Chrome E2E acceptance tests for the M6 Competition Status Map roadmaps."""
from __future__ import annotations

import functools
import http.server
import json
import os
import pathlib
import socketserver
import threading
from typing import Iterator

import pytest
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "competitions.json"
DOCS_DIR = ROOT / "docs"
CHROME_EXECUTABLE = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

REQUIRED_SECTION_MARKERS = (
    "Requirements",
    "Problem Meaning",
    "Frontier",
    "Hypothesis A",
    "Fallback",
    "Discrepancy",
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


def _load_active_ids() -> list[str]:
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    active = [it["id"] for it in payload["items"] if it.get("is_active_ai_competition") is True]
    assert len(active) == 12, f"Expected 12 active competitions in competitions.json, got {len(active)}"
    return active


def test_e2e_roadmaps_render_and_filter(target_url: str) -> None:
    active_ids = _load_active_ids()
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

        response = page.goto(target_url, wait_until="networkidle", timeout=30000)
        assert response is not None, "Navigation returned None response"
        assert response.status == 200, f"Expected HTTP 200 for {target_url}, got {response.status}"

        assert request_failed == [], f"Failed requests: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 subresources: {http_error_responses}"
        assert console_errors == [], f"Console errors on initial load: {console_errors}"
        assert page_errors == [], f"Page errors on initial load: {page_errors}"

        # Initial load ('All'): all 12 #roadmap-<id> panels are rendered, visible, with fishbone SVG and 6 sections
        assert page.locator("#roadmaps-empty").is_hidden()
        for iid in active_ids:
            panel = page.locator(f"#roadmap-{iid}")
            assert panel.count() == 1, f"Missing #roadmap-{iid} in DOM"
            assert panel.is_visible(), f"#roadmap-{iid} is not visible on initial load"

            svg = panel.locator("svg.fishbone-svg")
            assert svg.count() == 1, f"Missing fishbone <svg> in #roadmap-{iid}"
            assert svg.is_visible(), f"Fishbone <svg> not visible in #roadmap-{iid}"
            box = svg.bounding_box()
            assert box is not None and box["width"] > 0 and box["height"] > 0, (
                f"Zero-sized fishbone <svg> in #roadmap-{iid}: {box}"
            )

            panel_text = panel.inner_text()
            for marker in REQUIRED_SECTION_MARKERS:
                assert marker in panel_text, f"#roadmap-{iid} missing required section marker {marker!r}"

        # Click "Active Roadmaps (12)" filter pill
        active_pill = page.locator('button.pill[data-filter="active_roadmap"]')
        assert "Active Roadmaps (12)" in active_pill.inner_text()
        active_pill.click()

        assert page.locator("#grid .card").count() == 12
        assert page.locator("#roadmaps-empty").is_hidden()
        for iid in active_ids:
            assert page.locator(f"#roadmap-{iid}").is_visible(), (
                f"#roadmap-{iid} should be visible under Active Roadmaps (12)"
            )

        # Click "Grants" filter pill
        page.locator('button.pill[data-filter="grant"]').click()
        assert page.locator("#grid .card").count() >= 1
        assert page.locator("#roadmaps-empty").is_visible()
        visible_roadmaps_under_grants = sum(
            1 for iid in active_ids if page.locator(f"#roadmap-{iid}").is_visible()
        )
        assert visible_roadmaps_under_grants == 0

        # Restore "All" and search "frontieror"
        page.locator('button.pill[data-filter="all"]').click()
        search_box = page.locator("#search")
        search_box.fill("frontieror")

        payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        expected_frontieror_cards = sum(
            1
            for it in payload["items"]
            if "frontieror"
            in (
                f"{it.get('name', '')} {it.get('project', '')} {it.get('notes', '')} "
                f"{it.get('platform', '')} {it.get('kb_slug', '')} {it.get('director_slug', '')}"
            ).lower()
        )
        assert page.locator("#grid .card").count() == expected_frontieror_cards
        assert page.locator("#roadmap-frontieror-challenge").is_visible()
        visible_after_search = [
            iid for iid in active_ids if page.locator(f"#roadmap-{iid}").is_visible()
        ]
        assert visible_after_search == ["frontieror-challenge"]
        assert page.locator("#roadmaps-empty").is_hidden()

        # Clear search -> restores all 12 roadmaps and all cards
        search_box.fill("")
        assert page.locator("#grid .card").count() == len(payload["items"])
        assert page.locator("#roadmaps-empty").is_hidden()
        for iid in active_ids:
            assert page.locator(f"#roadmap-{iid}").is_visible(), (
                f"#roadmap-{iid} did not restore after clearing search"
            )

        assert console_errors == [], f"Console errors after interactions: {console_errors}"
        assert page_errors == [], f"Page errors after interactions: {page_errors}"
        assert request_failed == [], f"Failed requests after interactions: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 responses after interactions: {http_error_responses}"

        context.close()
        browser.close()


def test_e2e_mobile_viewport_no_horizontal_overflow(target_url: str) -> None:
    active_ids = _load_active_ids()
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

        response = page.goto(target_url, wait_until="networkidle", timeout=30000)
        assert response is not None, "Navigation returned None response"
        assert response.status == 200, f"Expected HTTP 200 for {target_url}, got {response.status}"

        assert request_failed == [], f"Failed requests on mobile: {request_failed}"
        assert http_error_responses == [], f"HTTP >=400 subresources on mobile: {http_error_responses}"
        assert console_errors == [], f"Console errors on mobile: {console_errors}"
        assert page_errors == [], f"Page errors on mobile: {page_errors}"

        for iid in active_ids:
            assert page.locator(f"#roadmap-{iid}").is_visible(), (
                f"#roadmap-{iid} not visible on mobile viewport"
            )

        scroll_width = page.evaluate("document.documentElement.scrollWidth")
        client_width = page.evaluate("document.documentElement.clientWidth")
        assert scroll_width <= 390, (
            f"Mobile horizontal overflow detected: scrollWidth={scroll_width} > 390 (clientWidth={client_width})"
        )

        context.close()
        browser.close()
