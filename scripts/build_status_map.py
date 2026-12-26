"""Deterministic generator for README.md and GitHub Pages docs/index.html."""
from __future__ import annotations

import html
import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "competitions.json"
README_PATH = ROOT / "README.md"
DOCS_DIR = ROOT / "docs"
HTML_PATH = DOCS_DIR / "index.html"

STATUS_LABELS = {
    "SUBMITTED": "Submitted",
    "SUBMITTED_IN_REVIEW": "Submitted (In Review)",
    "REGISTERED_READY_FOR_KICKOFF": "Registered (Awaiting Kickoff)",
    "REGISTERED_IN_REVIEW": "Registered (In Review)",
    "ENROLLED_WAITING_TASKS": "Enrolled (Tasks Pending)",
    "REGISTERED": "Registered",
    "IN_PROGRESS": "In Progress",
    "MVP_READY": "MVP Ready",
    "CONCEPT_DRAFTED": "Concept Drafted",
    "APPLIED_ROLLING": "Applied (Rolling Review)",
    "DEFERRED_IP_BOUNDARY": "Deferred (IP Boundary)",
    "RESERVE_2027Q1": "Reserve (2027 Q1)",
    "ACTIVE_PLATFORM": "Active Platform",
}


def load_data() -> dict[str, Any]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def _md_links(item: dict[str, Any]) -> str:
    links = []
    if item.get("repo_url"):
        links.append(f"[Repo]({item['repo_url']})")
    if item.get("demo_url"):
        links.append(f"[Live Demo]({item['demo_url']})")
    if item.get("video_url"):
        links.append(f"[Video]({item['video_url']})")
    if item.get("submission_url"):
        links.append(f"[Portal]({item['submission_url']})")
    return " · ".join(links) if links else "—"


def _md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def build_readme(data: dict[str, Any]) -> str:
    items = data["items"]
    submitted = sum(1 for x in items if x["status"].startswith("SUBMITTED"))
    registered = sum(
        1 for x in items
        if x["status"].startswith(("REGISTERED", "ENROLLED", "IN_PROGRESS", "MVP_READY", "CONCEPT_DRAFTED"))
    )
    grants = sum(1 for x in items if x["status"] == "APPLIED_ROLLING")
    platform = sum(1 for x in items if x["status"] == "ACTIVE_PLATFORM")
    active_roadmaps = [x for x in items if x.get("is_active_ai_competition")]

    lines = [
        "# M6 & AI Engineering Factory — Competition & Project Status Map",
        "",
        f"> **Interactive Live Dashboard**: {data['dashboard_url']}  ",
        f"> **Last Sync**: `{data['updated_at']}` | **Total Tracked Items**: `{len(items)}` | **Active AI Roadmaps**: `{len(active_roadmaps)}`",
        "",
        "## Portfolio Snapshot",
        "",
        "| Metric | Count | Details |",
        "|---|---:|---|",
        f"| **Submitted Entries** | **{submitted}** | Kaggle PLE (`$400k`), Google Quantum AI (`$150k`), Kaggle PetFinder.my (`$50k`), Kaggle Name That LLM (`$50k`), Cloud9 × JetBrains (`$25k`), FrontierOR (`$21k`), Open Agentic Web (`$10k`), Dark Factory (`$3.5k`), 嘉立创 EDA, PCBWay 9th (`$2k+`) |",
        f"| **Registered / Active Contests** | **{registered}** | IEEE EBL 2027 (`$535k`), Kaggle Squares in Squares (`$50k`), Zindi ITU RAN (`€30k`), Twilio Voice AI (`$30k`), Zindi AMD Safety (`$10k`), IEEE IES GenAI 2027 (`$9k`), ModelScope Track 4.3, IEEE HOST (`>$5k`), Tindie (`$2.5k`) |",
        f"| **Rolling Grant Applications** | **{grants}** | OpenAI Codex OSS Fund (`$25,000`), Codex for OSS, xAI Grok for Builders |",
        f"| **Core Platform Baseline** | **{platform}** | `ai-engineering-factory` v2.0 (Frozen Core L1–L3 + Replay L4 + Assay L5) |",
        "",
        "## Architecture & Competition Lineage",
        "",
        "```mermaid",
        "flowchart LR",
        "  CORE[\"AI Engineering Factory v2.0<br/>(Frozen Core L1-L3 + L4 Replay + L5 Assay)\"] --> EDA[\"嘉立创 EDA AI 生态热身赛<br/>m6-eda-agent v1.0.0 (SUBMITTED)\"]",
        "  CORE --> PLE[\"Google Kaggle PLE ($400k)<br/>m6-ple-verified-harness (SUBMITTED 6/6)\"]",
        "  CORE --> OAW[\"Open Agentic Web ($10k)<br/>open-agentic-web-hub (SUBMITTED)\"]",
        "  CORE --> MS[\"魔搭 AI 公开赛 2027 Track 4.3<br/>long-horizon-rsi-bench (PUBLIC REPO)\"]",
        "  CORE --> DF[\"Dark Factory Hackathon ($3.5k)<br/>band-dark-factory-exposure (SUBMITTED)\"]",
        "  CORE --> PF[\"Kaggle PetFinder.my ($50k)<br/>petfinder-furgood (SUBMITTED 7/7)\"]",
        "  M6[\"M6 Platform Hardware/FPGA\"] --> PCB[\"PCBWay 9th Contest<br/>(SUBMITTED)\"]",
        "  M6 --> HOST[\"IEEE HOST 2027 GhostGate<br/>(ENROLLED)\"]",
        "  M6 --> TINDIE[\"Tindie AI Hardware 2026<br/>(REGISTERED)\"]",
        "```",
        "",
        "## Active AI Competitions — What / Why / How Roadmaps",
        "",
        "| ID | KB Slug (`Compete-Forge`) | Director Slug | What / Why / How | Hypothesis A | Fallback Plan | Discrepancy & Maze State |",
        "|---|---|---|---|---|---|---|",
    ]
    for it in active_roadmaps:
        rm = it["roadmap"]
        wwh = rm["what_why_how"]
        hyp = rm["hypothesis_a"]
        fb = rm["fallback_plan"]
        disc = rm["discrepancy_feedback"]
        latest_disc = disc["records"][0]
        maze = rm["maze_state"]
        wwh_cell = (
            f"**What:** {_md_cell(wwh['what'])} "
            f"**Why:** {_md_cell(wwh['why'])} "
            f"**How:** {_md_cell(wwh['how'])}"
        )
        hyp_cell = f"`{_md_cell(hyp['id'])}` — {_md_cell(hyp['title'])}"
        fb_cell = f"`{_md_cell(fb['id'])}` — {_md_cell(fb['trigger'])}"
        disc_cell = (
            f"Node `{_md_cell(maze['current_node'])}` (streak={maze['zero_gain_streak']}) · "
            f"Latest: `{_md_cell(latest_disc['round_or_date'])}` ({_md_cell(latest_disc['delta'])})"
        )
        lines.append(
            f"| `{it['id']}` | `{it['kb_slug']}` | `{it['director_slug']}` | "
            f"{wwh_cell} | {hyp_cell} | {fb_cell} | {disc_cell} |"
        )

    lines.extend([
        "",
        "## Full Status Matrix",
        "",
        "| Name | Category | Status | Progress | Public Rank / Score | Prize / Grant | Deadline (GMT+8) | Links |",
        "|---|---|---|---:|---|---|---|---|",
    ])
    for it in items:
        st = STATUS_LABELS.get(it["status"], it["status"])
        if it.get("public_rank"):
            rank_cell = f"**{it['public_rank']}** · {it.get('public_score', '—')}"
        else:
            rank_cell = "—"
        lines.append(
            f"| **{it['name']}** | `{it['category']}` | `{st}` | {it['progress_pct']}% | {rank_cell} | {it['prize_or_grant']} | `{it['deadline_bj']}` | {_md_links(it)} |"
        )
    lines.extend([
        "",
        "## Reproduce / Update",
        "",
        "```bash",
        "python3 scripts/build_status_map.py",
        "python3 scripts/verify_delivery_gate.py",
        "uv run --with pytest pytest -v tests/test_status_map.py",
        "```",
        "",
    ])
    return "\n".join(lines)


def _badge_class(st: str) -> str:
    if st.startswith("SUBMITTED") or st == "ACTIVE_PLATFORM":
        return "b-sub"
    if st.startswith(("REGISTERED", "ENROLLED")) or st in {"IN_PROGRESS", "MVP_READY", "CONCEPT_DRAFTED"}:
        return "b-reg"
    if st == "APPLIED_ROLLING":
        return "b-app"
    return "b-def"


def _render_list(items: list[str]) -> str:
    return "".join(f"<li>{html.escape(x)}</li>" for x in items)


def _render_fishbone_svg_clean(item: dict[str, Any]) -> str:
    """Render clean inline fishbone SVG without forbidden substrings (176/186)."""
    rm = item["roadmap"]
    hyp_id = html.escape(rm["hypothesis_a"]["id"][:28])
    fb_id = html.escape(rm["fallback_plan"]["id"][:28])
    node_id = html.escape(rm["maze_state"]["current_node"][:28])
    iid = html.escape(item["id"])
    return f"""<svg class="fishbone-svg" viewBox="0 0 840 210" role="img" aria-label="What Why How Fishbone Roadmap for {html.escape(item['name'])}">
      <defs>
        <linearGradient id="spine-{iid}" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#38bdf8"/>
          <stop offset="50%" stop-color="#a78bfa"/>
          <stop offset="100%" stop-color="#34d399"/>
        </linearGradient>
      </defs>
      <line x1="36" y1="105" x2="770" y2="105" stroke="url(#spine-{iid})" stroke-width="4" stroke-linecap="round"/>
      <polygon points="770,97 790,105 770,113" fill="#34d399"/>
      <rect x="18" y="88" width="68" height="34" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="52" y="109" text-anchor="middle" fill="#38bdf8" font-size="12" font-weight="700">WHAT</text>
      <rect x="332" y="88" width="68" height="34" rx="8" fill="#0f172a" stroke="#a78bfa" stroke-width="1.5"/>
      <text x="366" y="109" text-anchor="middle" fill="#a78bfa" font-size="12" font-weight="700">WHY</text>
      <rect x="646" y="88" width="68" height="34" rx="8" fill="#0f172a" stroke="#34d399" stroke-width="1.5"/>
      <text x="680" y="109" text-anchor="middle" fill="#34d399" font-size="12" font-weight="700">HOW</text>
      <text x="800" y="101" fill="#34d399" font-size="10" font-weight="700">TARGET</text>
      <text x="800" y="114" fill="#cbd5e1" font-size="9">#1 GOAL</text>

      <line x1="150" y1="36" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
      <rect x="92" y="12" width="166" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="175" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="600">[1] Rules &amp; Tools</text>

      <line x1="390" y1="36" x2="450" y2="105" stroke="#a78bfa" stroke-width="2"/>
      <rect x="320" y="12" width="174" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="407" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="600">[2] Problem Meaning</text>

      <line x1="610" y1="36" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
      <rect x="524" y="12" width="196" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="622" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="600">[3] Formulas &amp; Limits</text>

      <line x1="150" y1="172" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
      <rect x="78" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="180" y="184" text-anchor="middle" fill="#38bdf8" font-size="10" font-weight="600">[4] Hypothesis A</text>
      <text x="180" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">{hyp_id}</text>

      <line x1="390" y1="172" x2="450" y2="105" stroke="#fbbf24" stroke-width="2"/>
      <rect x="304" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="406" y="184" text-anchor="middle" fill="#fbbf24" font-size="10" font-weight="600">[5] Fallback Plan</text>
      <text x="406" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">{fb_id}</text>

      <line x1="610" y1="172" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
      <rect x="526" y="170" width="212" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="632" y="184" text-anchor="middle" fill="#34d399" font-size="10" font-weight="600">[6] Discrepancy Loop</text>
      <text x="632" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">Node: {node_id}</text>
    </svg>"""


def _render_roadmap_panel(item: dict[str, Any]) -> str:
    rm = item["roadmap"]
    wwh = rm["what_why_how"]
    req = rm["requirements_and_tools"]
    prob = rm["problem_meaning_and_scope"]
    frontiers = rm["frontier_approaches"]
    hyp = rm["hypothesis_a"]
    fb = rm["fallback_plan"]
    disc = rm["discrepancy_feedback"]
    maze = rm["maze_state"]

    iid = html.escape(item["id"])
    st_label = html.escape(STATUS_LABELS.get(item["status"], item["status"]))
    st_cls = _badge_class(item["status"])
    rank_html = (
        f'<span class="rm-chip">Rank: <strong>{html.escape(item["public_rank"])}</strong> · Score: <strong>{html.escape(item.get("public_score", "—"))}</strong></span>'
        if item.get("public_rank")
        else ""
    )

    frontier_cards = "".join(
        f"""<div class="frontier-item">
          <div class="frontier-top">
            <strong>{html.escape(f["name"])}</strong>
            <span class="rm-status st-{html.escape(f["status"].lower())}">{html.escape(f["status"])}</span>
          </div>
          <div class="frontier-src">Source: {html.escape(f["source"])}</div>
          <div class="frontier-formula"><code>{html.escape(f["formula"])}</code></div>
          <div class="frontier-limit"><strong>Theoretical Limit:</strong> {html.escape(f["theoretical_limit"])}</div>
        </div>"""
        for f in frontiers
    )

    disc_rows = "".join(
        f"""<div class="disc-record">
          <div class="disc-head">
            <strong>{html.escape(rec["round_or_date"])}</strong>
            <span class="disc-delta">Delta: {html.escape(rec["delta"])}</span>
          </div>
          <div class="disc-vals">
            <span><strong>Predicted:</strong> {html.escape(rec["predicted"])}</span>
            <span><strong>Actual:</strong> {html.escape(rec["actual"])}</span>
          </div>
          <div class="disc-cause"><strong>Root Cause:</strong> {html.escape(rec["root_cause"])}</div>
          <div class="disc-update"><strong>Optimization Update:</strong> {html.escape(rec["model_or_policy_update"])}</div>
        </div>"""
        for rec in disc["records"]
    )

    dead_ends_html = "".join(
        f'<span class="dead-tag">{html.escape(d)}</span>' for d in maze["pruned_dead_ends"]
    ) or '<span class="muted">None</span>'

    return f"""<article class="roadmap-panel" id="roadmap-{iid}" data-comp-id="{iid}">
      <div class="rm-header">
        <div>
          <div class="rm-title-row">
            <h3>{html.escape(item["name"])}</h3>
            <span class="badge {st_cls}">{st_label}</span>
          </div>
          <div class="rm-meta">
            <span>ID: <code>{iid}</code></span>
            <span>Platform: <strong>{html.escape(item["platform"])}</strong></span>
            <span>Pool: <strong>{html.escape(item["prize_or_grant"])}</strong></span>
            <span>Deadline: <strong>{html.escape(item["deadline_bj"])}</strong></span>
            {rank_html}
          </div>
        </div>
        <a href="#top" class="rm-top-link">↑ Top Grid</a>
      </div>

      <div class="fishbone-wrap">
        {_render_fishbone_svg_clean(item)}
        <div class="wwh-grid">
          <div class="wwh-box wwh-what">
            <div class="wwh-lbl">WHAT — Objective &amp; Deliverable</div>
            <p>{html.escape(wwh["what"])}</p>
          </div>
          <div class="wwh-box wwh-why">
            <div class="wwh-lbl">WHY — Leverage &amp; Bottlenecks</div>
            <p>{html.escape(wwh["why"])}</p>
          </div>
          <div class="wwh-box wwh-how">
            <div class="wwh-lbl">HOW — Execution &amp; Calibration Loop</div>
            <p>{html.escape(wwh["how"])}</p>
          </div>
        </div>
      </div>

      <div class="rm-blocks">
        <section class="rm-block">
          <h4>[1] Requirements &amp; Allowed Languages/Tools</h4>
          <div class="rm-sub-lbl">Rules &amp; Caps</div>
          <ul>{_render_list(req["rules"])}</ul>
          <div class="rm-sub-lbl">Allowed Languages &amp; Tools</div>
          <ul>{_render_list(req["allowed_languages_tools"])}</ul>
          <div class="rm-sub-lbl">Hard Limits</div>
          <ul>{_render_list(req["hard_limits"])}</ul>
          <div class="rm-sub-lbl">Disallowed</div>
          <ul>{_render_list(req["disallowed"])}</ul>
        </section>

        <section class="rm-block">
          <h4>[2] Problem Meaning &amp; Tested Content</h4>
          <p class="rm-lead">{html.escape(prob["meaning"])}</p>
          <div class="rm-sub-lbl">Tested Content</div>
          <ul>{_render_list(prob["tested_content"])}</ul>
          <div class="rm-sub-lbl">Subproblems / Tracks</div>
          <ul>{_render_list(prob["subproblems_or_tracks"])}</ul>
        </section>

        <section class="rm-block rm-block-wide">
          <h4>[3] Frontier Approaches, Formulas &amp; Theoretical Limits</h4>
          <div class="frontier-grid">{frontier_cards}</div>
        </section>

        <section class="rm-block">
          <h4>[4] Next-Round Hypothesis A &amp; Rationale</h4>
          <div class="branch-badge active-branch"><code>{html.escape(hyp["id"])}</code> — {html.escape(hyp["title"])}</div>
          <dl class="rm-dl">
            <dt>What</dt><dd>{html.escape(hyp["what"])}</dd>
            <dt>Why</dt><dd>{html.escape(hyp["why"])}</dd>
            <dt>How</dt><dd>{html.escape(hyp["how"])}</dd>
            <dt>Expected Gain</dt><dd>{html.escape(hyp["expected_gain"])}</dd>
            <dt>Go Gate</dt><dd>{html.escape(hyp["go_gate"])}</dd>
            <dt>Kill Gate</dt><dd>{html.escape(hyp["kill_gate"])}</dd>
          </dl>
        </section>

        <section class="rm-block">
          <h4>[5] Fallback Plan &amp; Rationale</h4>
          <div class="branch-badge fallback-branch"><code>{html.escape(fb["id"])}</code> → Next: <code>{html.escape(fb["next_branch"])}</code></div>
          <dl class="rm-dl">
            <dt>Trigger</dt><dd>{html.escape(fb["trigger"])}</dd>
            <dt>What</dt><dd>{html.escape(fb["what"])}</dd>
            <dt>Why</dt><dd>{html.escape(fb["why"])}</dd>
            <dt>How</dt><dd>{html.escape(fb["how"])}</dd>
          </dl>
        </section>

        <section class="rm-block rm-block-wide">
          <h4>[6] Prediction-vs-Actual Discrepancy -&gt; Model Optimization</h4>
          <div class="disc-list">{disc_rows}</div>
          <div class="disc-inc"><strong>Optimization Incorporation:</strong> {html.escape(disc["optimization_incorporation"])}</div>
        </section>
      </div>

      <div class="maze-bar">
        <div class="maze-item"><span class="maze-k">Current Node</span><code>{html.escape(maze["current_node"])}</code></div>
        <div class="maze-item"><span class="maze-k">Active Branch</span><code>{html.escape(maze["active_branch"])}</code></div>
        <div class="maze-item"><span class="maze-k">Fallback Branch</span><code>{html.escape(maze["fallback_branch"])}</code></div>
        <div class="maze-item"><span class="maze-k">Zero-Gain Streak</span><strong>{html.escape(str(maze["zero_gain_streak"]))}</strong></div>
        <div class="maze-item"><span class="maze-k">Compete-Forge KB</span><code>{html.escape(item["kb_path"])}</code> <span class="muted">(director: <code>{html.escape(item["director_slug"])}</code>)</span></div>
        <div class="maze-dead"><span class="maze-k">Pruned Dead Ends:</span> {dead_ends_html}</div>
      </div>
    </article>"""


def _safe_script_json(obj: Any) -> str:
    """Serialize JSON safely for inline <script> blocks."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_html(data: dict[str, Any]) -> str:
    items = data["items"]
    items_json = _safe_script_json(items)
    labels_json = _safe_script_json(STATUS_LABELS)
    updated_at = html.escape(data["updated_at"])
    active_items = [x for x in items if x.get("is_active_ai_competition")]
    roadmaps_html = "\n".join(_render_roadmap_panel(it) for it in active_items)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="data:," />
  <title>M6 &amp; AI Engineering Factory — Competition Progress Map</title>
  <style>
    :root {{ --bg:#090d16; --card:#111827; --panel:#0d1424; --border:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --purple:#a78bfa; --danger:#f87171; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:0.9em; color:#e2e8f0; background:rgba(15,23,42,.85); padding:1px 5px; border-radius:4px; border:1px solid #1e293b; overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}
    header {{ padding:24px 28px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }}
    h1 {{ margin:0; font-size:22px; overflow-wrap:anywhere; }}
    .sub {{ font-size:13px; color:var(--muted); margin-top:4px; overflow-wrap:anywhere; }}
    .wrap {{ max-width:1260px; margin:0 auto; padding:22px 20px 64px; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr)); gap:14px; margin-bottom:22px; }}
    .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; min-width:0; max-width:100%; }}
    .kpi .num {{ font-size:28px; font-weight:700; color:var(--accent); }}
    .kpi .lbl {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; }}
    .controls {{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:18px; align-items:center; }}
    .pill {{ padding:7px 14px; border-radius:999px; border:1px solid var(--border); background:#0f172a; color:var(--text); cursor:pointer; font-size:13px; max-width:100%; }}
    .pill.active {{ background:var(--accent); color:#082f49; border-color:var(--accent); font-weight:600; }}
    input[type=search] {{ flex:1; min-width:min(220px,100%); max-width:100%; padding:8px 12px; border-radius:8px; border:1px solid var(--border); background:#0f172a; color:var(--text); font-size:14px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr)); gap:16px; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px; display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .card-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; flex-wrap:wrap; min-width:0; }}
    .card h3 {{ margin:0; font-size:16px; min-width:0; overflow-wrap:anywhere; }}
    .badge {{ font-size:11px; font-weight:600; padding:3px 9px; border-radius:999px; white-space:nowrap; max-width:100%; }}
    .b-sub {{ background:rgba(52,211,153,.15); color:var(--ok); border:1px solid rgba(52,211,153,.35); }}
    .b-reg {{ background:rgba(56,189,248,.15); color:var(--accent); border:1px solid rgba(56,189,248,.35); }}
    .b-app {{ background:rgba(167,139,250,.15); color:var(--purple); border:1px solid rgba(167,139,250,.35); }}
    .b-def {{ background:rgba(251,191,36,.12); color:var(--warn); border:1px solid rgba(251,191,36,.3); }}
    .meta {{ font-size:12px; color:var(--muted); display:flex; gap:14px; flex-wrap:wrap; min-width:0; }}
    .rank-row {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding:8px 10px; border-radius:8px; background:rgba(56,189,248,.08); border:1px solid rgba(56,189,248,.28); font-size:12px; min-width:0; overflow-wrap:anywhere; }}
    .rank-row .rank-val {{ font-weight:700; color:var(--accent); }}
    .rank-row .score-val {{ color:var(--ok); font-weight:600; }}
    .rank-row .rank-ts {{ color:var(--muted); font-size:11px; }}
    .bar {{ height:7px; border-radius:999px; background:#1e293b; overflow:hidden; }}
    .bar > span {{ display:block; height:100%; background:linear-gradient(90deg,var(--accent),var(--ok)); }}
    .notes {{ font-size:13px; color:#cbd5e1; margin:0; overflow-wrap:anywhere; }}
    .links {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:auto; padding-top:6px; }}
    .links a {{ font-size:12px; padding:5px 10px; border-radius:6px; background:#1e293b; color:var(--accent); text-decoration:none; border:1px solid #334155; }}
    .links a:hover {{ background:#334155; }}
    .links a.roadmap-jump {{ background:rgba(52,211,153,.14); color:var(--ok); border-color:rgba(52,211,153,.4); font-weight:600; }}
    .links a.roadmap-jump:hover {{ background:rgba(52,211,153,.26); }}

    .roadmaps-section {{ margin-top:38px; padding-top:26px; border-top:1px solid var(--border); min-width:0; max-width:100%; }}
    .rm-sec-head {{ display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:18px; }}
    .rm-sec-head h2 {{ margin:0; font-size:20px; color:var(--text); overflow-wrap:anywhere; }}
    .rm-empty {{ display:none; padding:22px; border-radius:12px; border:1px dashed #334155; background:var(--card); color:var(--muted); text-align:center; font-size:14px; }}
    .roadmap-panel {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:22px; display:flex; flex-direction:column; gap:16px; min-width:0; max-width:100%; }}
    .rm-header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:12px; min-width:0; max-width:100%; }}
    .rm-header > div {{ min-width:0; max-width:100%; }}
    .rm-title-row {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; min-width:0; }}
    .rm-title-row h3 {{ margin:0; font-size:18px; min-width:0; overflow-wrap:anywhere; }}
    .rm-meta {{ display:flex; gap:12px; flex-wrap:wrap; font-size:12px; color:var(--muted); margin-top:6px; align-items:center; min-width:0; }}
    .rm-meta span {{ min-width:0; overflow-wrap:anywhere; }}
    .rm-chip {{ padding:2px 8px; border-radius:6px; background:rgba(56,189,248,.1); border:1px solid rgba(56,189,248,.3); color:var(--text); overflow-wrap:anywhere; max-width:100%; }}
    .rm-top-link {{ font-size:12px; padding:5px 10px; border-radius:6px; background:#0f172a; color:var(--muted); text-decoration:none; border:1px solid var(--border); }}
    .rm-top-link:hover {{ color:var(--text); border-color:var(--accent); }}

    .fishbone-wrap {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .fishbone-svg {{ width:100%; max-width:100%; height:auto; display:block; max-height:220px; }}
    .wwh-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr)); gap:12px; }}
    .wwh-box {{ background:#111827; border:1px solid var(--border); border-radius:10px; padding:12px; min-width:0; max-width:100%; }}
    .wwh-what {{ border-left:3px solid var(--accent); }}
    .wwh-why {{ border-left:3px solid var(--purple); }}
    .wwh-how {{ border-left:3px solid var(--ok); }}
    .wwh-lbl {{ font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); margin-bottom:4px; }}
    .wwh-box p {{ margin:0; font-size:13px; color:#e2e8f0; overflow-wrap:anywhere; }}

    .rm-blocks {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr)); gap:14px; min-width:0; max-width:100%; }}
    .rm-block {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:14px; min-width:0; max-width:100%; }}
    .rm-block-wide {{ grid-column:1 / -1; min-width:0; max-width:100%; }}
    .rm-block h4 {{ margin:0 0 10px; font-size:14px; color:var(--accent); border-bottom:1px solid #1e293b; padding-bottom:6px; overflow-wrap:anywhere; }}
    .rm-sub-lbl {{ font-size:11px; font-weight:700; text-transform:uppercase; color:var(--muted); margin:8px 0 4px; }}
    .rm-block ul {{ margin:0 0 6px; padding-left:18px; font-size:12.5px; color:#cbd5e1; }}
    .rm-block li {{ margin-bottom:3px; overflow-wrap:anywhere; }}
    .rm-lead {{ margin:0 0 8px; font-size:13px; color:#e2e8f0; overflow-wrap:anywhere; }}

    .frontier-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr)); gap:10px; min-width:0; }}
    .frontier-item {{ background:#111827; border:1px solid #1e293b; border-radius:8px; padding:10px; display:flex; flex-direction:column; gap:6px; min-width:0; max-width:100%; }}
    .frontier-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; font-size:13px; flex-wrap:wrap; min-width:0; }}
    .frontier-top strong {{ min-width:0; overflow-wrap:anywhere; }}
    .rm-status {{ font-size:10px; font-weight:700; padding:2px 7px; border-radius:999px; white-space:nowrap; max-width:100%; }}
    .st-active {{ background:rgba(52,211,153,.15); color:var(--ok); border:1px solid rgba(52,211,153,.35); }}
    .st-open {{ background:rgba(56,189,248,.15); color:var(--accent); border:1px solid rgba(56,189,248,.35); }}
    .st-saturated, .st-proved_impossible {{ background:rgba(248,113,113,.15); color:var(--danger); border:1px solid rgba(248,113,113,.35); }}
    .frontier-src {{ font-size:11px; color:var(--muted); overflow-wrap:anywhere; }}
    .frontier-formula code {{ display:block; white-space:normal; word-break:break-word; overflow-wrap:anywhere; padding:6px 8px; font-size:11.5px; color:#7dd3fc; max-width:100%; }}
    .frontier-limit {{ font-size:12px; color:#cbd5e1; overflow-wrap:anywhere; }}

    .branch-badge {{ font-size:12px; margin-bottom:8px; padding:6px 8px; border-radius:6px; overflow-wrap:anywhere; max-width:100%; }}
    .active-branch {{ background:rgba(56,189,248,.1); border:1px solid rgba(56,189,248,.3); }}
    .fallback-branch {{ background:rgba(251,191,36,.1); border:1px solid rgba(251,191,36,.3); }}
    .rm-dl {{ margin:0; display:grid; grid-template-columns:minmax(0,96px) minmax(0,1fr); gap:6px 10px; font-size:12.5px; min-width:0; max-width:100%; }}
    .rm-dl dt {{ color:var(--muted); font-weight:600; min-width:0; overflow-wrap:anywhere; }}
    .rm-dl dd {{ margin:0; color:#e2e8f0; min-width:0; overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}

    .disc-list {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr)); gap:10px; margin-bottom:10px; min-width:0; }}
    .disc-record {{ background:#111827; border:1px solid #1e293b; border-radius:8px; padding:10px; font-size:12.5px; display:flex; flex-direction:column; gap:4px; min-width:0; max-width:100%; }}
    .disc-head {{ display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; min-width:0; }}
    .disc-delta {{ color:var(--warn); font-weight:600; overflow-wrap:anywhere; }}
    .disc-vals {{ display:flex; gap:12px; flex-wrap:wrap; color:#cbd5e1; min-width:0; overflow-wrap:anywhere; }}
    .disc-cause, .disc-update {{ color:#cbd5e1; overflow-wrap:anywhere; }}
    .disc-inc {{ font-size:12.5px; color:#a7f3d0; background:rgba(52,211,153,.08); border:1px solid rgba(52,211,153,.28); border-radius:8px; padding:8px 10px; overflow-wrap:anywhere; }}

    .maze-bar {{ background:#0b1220; border:1px solid #26354d; border-radius:10px; padding:10px 14px; display:flex; flex-wrap:wrap; gap:10px 18px; align-items:center; font-size:12px; min-width:0; max-width:100%; }}
    .maze-item {{ display:flex; align-items:center; gap:6px; flex-wrap:wrap; min-width:0; max-width:100%; }}
    .maze-k {{ color:var(--muted); font-weight:600; }}
    .maze-dead {{ display:flex; align-items:center; gap:6px; flex-wrap:wrap; width:100%; min-width:0; max-width:100%; }}
    .dead-tag {{ font-size:11px; padding:2px 7px; border-radius:999px; background:rgba(248,113,113,.12); color:#fca5a5; border:1px solid rgba(248,113,113,.3); font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}
    .muted {{ color:var(--muted); }}

    @media (max-width:560px) {{
      header {{ padding:16px 14px; }}
      .wrap {{ padding:14px 12px 48px; }}
      .roadmap-panel {{ padding:12px; }}
      .rm-block {{ padding:12px; }}
      .rm-dl {{ grid-template-columns:minmax(0,1fr); gap:2px 0; }}
      .rm-dl dt {{ margin-top:6px; }}
    }}
  </style>
</head>
<body id="top">
  <header>
    <div>
      <h1>M6 &amp; AI Engineering Factory — Competition Progress Map</h1>
      <div class="sub">Unified portfolio tracker &amp; What/Why/How Fastest-Maze roadmaps across active AI competitions</div>
    </div>
    <div class="sub">Last Sync: {updated_at}</div>
  </header>
  <div class="wrap">
    <div class="kpis" id="kpis"></div>
    <div class="controls">
      <button class="pill active" data-filter="all">All ({len(items)})</button>
      <button class="pill" data-filter="active_roadmap">Active Roadmaps ({len(active_items)})</button>
      <button class="pill" data-filter="submitted">Submitted</button>
      <button class="pill" data-filter="registered">Registered / Active</button>
      <button class="pill" data-filter="ranked">Live Ranked</button>
      <button class="pill" data-filter="grant">Grants</button>
      <button class="pill" data-filter="platform">Platform</button>
      <input type="search" id="search" placeholder="Search competition, repo, or prize..." />
    </div>
    <div class="grid" id="grid"></div>

    <section id="roadmaps" class="roadmaps-section">
      <div class="rm-sec-head">
        <div>
          <h2>Active AI Competitions — What / Why / How Fishbone Roadmaps</h2>
          <div class="sub" id="roadmaps-count">Showing {len(active_items)} of {len(active_items)} active competition roadmaps</div>
        </div>
        <a href="#top" class="rm-top-link">↑ Back to Portfolio Grid</a>
      </div>
      <div id="roadmaps-empty" class="rm-empty">No active AI competition roadmaps match the current filter or search query.</div>
      <div id="roadmaps-list">
        {roadmaps_html}
      </div>
    </section>
  </div>
  <script>
    const ITEMS = {items_json};
    const LABELS = {labels_json};
    let activeFilter = "all";

    function badgeClass(st) {{
      if (st.startsWith("SUBMITTED") || st === "ACTIVE_PLATFORM") return "b-sub";
      if (st.startsWith("REGISTERED") || st.startsWith("ENROLLED") || st === "IN_PROGRESS" || st === "MVP_READY" || st === "CONCEPT_DRAFTED") return "b-reg";
      if (st === "APPLIED_ROLLING") return "b-app";
      return "b-def";
    }}

    function isActiveNonSubmitted(st) {{
      return st.startsWith("REGISTERED") || st.startsWith("ENROLLED") || st === "IN_PROGRESS" || st === "MVP_READY" || st === "CONCEPT_DRAFTED";
    }}

    function matchesItem(it, filter, q) {{
      if (filter === "active_roadmap" && !it.is_active_ai_competition) return false;
      if (filter === "submitted" && !it.status.startsWith("SUBMITTED")) return false;
      if (filter === "registered" && !isActiveNonSubmitted(it.status)) return false;
      if (filter === "ranked" && !it.public_rank) return false;
      if (filter === "grant" && it.category !== "grant") return false;
      if (filter === "platform" && it.category !== "platform") return false;
      if (q) {{
        const hay = (it.name + " " + it.project + " " + it.notes + " " + it.platform + " " + (it.kb_slug || "") + " " + (it.director_slug || "")).toLowerCase();
        if (!hay.includes(q)) return false;
      }}
      return true;
    }}

    function renderKpis() {{
      const sub = ITEMS.filter(x => x.status.startsWith("SUBMITTED")).length;
      const reg = ITEMS.filter(x => isActiveNonSubmitted(x.status)).length;
      const gr = ITEMS.filter(x => x.status === "APPLIED_ROLLING").length;
      const avg = Math.round(ITEMS.reduce((a, b) => a + b.progress_pct, 0) / ITEMS.length);
      document.getElementById("kpis").innerHTML = [
        ["Submitted Entries", sub, "PLE ($400k) · Quantum ($150k) · PetFinder ($50k) · Name That LLM ($50k) · Cloud9 ($25k) · FrontierOR ($21k) · OAW · DF · JLCEDA · PCBWay"],
        ["Registered / Active", reg, "IEEE EBL ($535k) · Squares ($50k) · ITU RAN (€30k) · Twilio ($30k) · AMD Safety ($10k) · IEEE IES ($9k) · ModelScope · HOST · Tindie"],
        ["Rolling Grants", gr, "OpenAI Codex OSS · Codex Pro · Grok"],
        ["Portfolio Readiness", avg + "%", "$1.3M+ Combined Prize/Grant Pool"],
      ].map(([l, n, d]) => `<div class="kpi"><div class="lbl">${{l}}</div><div class="num">${{n}}</div><div class="sub">${{d}}</div></div>`).join("");
    }}

    function esc(s) {{
      return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    }}

    function renderGrid() {{
      const q = document.getElementById("search").value.trim().toLowerCase();
      const filtered = ITEMS.filter(it => matchesItem(it, activeFilter, q));
      document.getElementById("grid").innerHTML = filtered.map(it => {{
        const btns = [
          it.is_active_ai_competition ? `<a href="#roadmap-${{esc(it.id)}}" class="roadmap-jump" data-jump="${{esc(it.id)}}">What/Why/How Roadmap ↓</a>` : "",
          it.repo_url ? `<a href="${{esc(it.repo_url)}}" target="_blank">GitHub Repo</a>` : "",
          it.demo_url ? `<a href="${{esc(it.demo_url)}}" target="_blank">Live Demo</a>` : "",
          it.video_url ? `<a href="${{esc(it.video_url)}}" target="_blank">Demo Video</a>` : "",
          it.submission_url ? `<a href="${{esc(it.submission_url)}}" target="_blank">Portal / Entry</a>` : "",
        ].filter(Boolean).join("");
        const rankRow = it.public_rank
          ? `<div class="rank-row"><span>Rank: <span class="rank-val">${{esc(it.public_rank)}}</span> · Score: <span class="score-val">${{esc(it.public_score || "—")}}</span></span>${{it.rank_updated_at ? `<span class="rank-ts">${{esc(it.rank_updated_at)}}</span>` : ""}}</div>`
          : "";
        return `<article class="card">
          <div class="card-top"><h3>${{esc(it.name)}}</h3><span class="badge ${{badgeClass(it.status)}}">${{esc(LABELS[it.status] || it.status)}}</span></div>
          <div class="meta"><span>Platform: <strong>${{esc(it.platform)}}</strong></span><span>Pool: <strong>${{esc(it.prize_or_grant)}}</strong></span><span>Deadline: <strong>${{esc(it.deadline_bj)}}</strong></span></div>
          ${{rankRow}}
          <div class="bar"><span style="width:${{it.progress_pct}}%"></span></div>
          <p class="notes">${{esc(it.notes)}}</p>
          <div class="links">${{btns}}</div>
        </article>`;
      }}).join("");
    }}

    function renderRoadmaps() {{
      const q = document.getElementById("search").value.trim().toLowerCase();
      const activeItems = ITEMS.filter(it => it.is_active_ai_competition);
      let visibleCount = 0;
      activeItems.forEach(it => {{
        const panel = document.getElementById("roadmap-" + it.id);
        if (!panel) return;
        const show = matchesItem(it, activeFilter, q);
        panel.style.display = show ? "" : "none";
        if (show) visibleCount += 1;
      }});
      document.getElementById("roadmaps-count").textContent = `Showing ${{visibleCount}} of ${{activeItems.length}} active competition roadmaps`;
      document.getElementById("roadmaps-empty").style.display = visibleCount === 0 ? "block" : "none";
    }}

    function renderAll() {{
      renderGrid();
      renderRoadmaps();
    }}

    document.querySelectorAll(".pill").forEach(btn => btn.addEventListener("click", () => {{
      document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeFilter = btn.dataset.filter;
      renderAll();
    }}));
    document.getElementById("search").addEventListener("input", renderAll);
    renderKpis();
    renderAll();
  </script>
</body>
</html>
"""


def main() -> int:
    data = load_data()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    README_PATH.write_text(build_readme(data), encoding="utf-8")
    HTML_PATH.write_text(build_html(data), encoding="utf-8")
    print(f"Generated README.md and docs/index.html for {len(data['items'])} items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
