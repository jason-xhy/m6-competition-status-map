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


def build_readme(data: dict[str, Any]) -> str:
    items = data["items"]
    submitted = sum(1 for x in items if x["status"].startswith("SUBMITTED"))
    registered = sum(
        1 for x in items
        if x["status"].startswith(("REGISTERED", "ENROLLED", "IN_PROGRESS", "MVP_READY", "CONCEPT_DRAFTED"))
    )
    grants = sum(1 for x in items if x["status"] == "APPLIED_ROLLING")
    platform = sum(1 for x in items if x["status"] == "ACTIVE_PLATFORM")

    lines = [
        "# M6 & AI Engineering Factory — Competition & Project Status Map",
        "",
        f"> **Interactive Live Dashboard**: {data['dashboard_url']}  ",
        f"> **Last Sync**: `{data['updated_at']}` | **Total Tracked Items**: `{len(items)}`",
        "",
        "## Portfolio Snapshot",
        "",
        "| Metric | Count | Details |",
        "|---|---:|---|",
        f"| **Submitted Entries** | **{submitted}** | Kaggle PLE (`$400k`), Google Quantum AI (`$150k`), Kaggle PetFinder.my (`$50k`), Cloud9 × JetBrains (`$25k`), FrontierOR (`$21k`), Open Agentic Web (`$10k`), Dark Factory (`$3.5k`), 嘉立创 EDA, PCBWay 9th (`$2k+`) |",
        f"| **Registered / Active Contests** | **{registered}** | IEEE EBL 2027 (`$535k`), Kaggle Name That LLM (`$50k`), Kaggle Squares in Squares (`$50k`), Zindi ITU RAN (`€30k`), Twilio Voice AI (`$30k`), Zindi AMD Safety (`$10k`), IEEE IES GenAI 2027 (`$9k`), ModelScope Track 4.3, IEEE HOST (`>$5k`), Tindie (`$2.5k`) |",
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
        "## Full Status Matrix",
        "",
        "| Name | Category | Status | Progress | Public Rank / Score | Prize / Grant | Deadline (GMT+8) | Links |",
        "|---|---|---|---:|---|---|---|---|",
    ]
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
        "uv run --with pytest pytest -v tests/test_status_map.py",
        "```",
        "",
    ])
    return "\n".join(lines)


def build_html(data: dict[str, Any]) -> str:
    items_json = json.dumps(data["items"], ensure_ascii=False)
    updated_at = html.escape(data["updated_at"])
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>M6 &amp; AI Engineering Factory — Competition Progress Map</title>
  <style>
    :root {{ --bg:#090d16; --card:#111827; --border:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --purple:#a78bfa; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }}
    header {{ padding:24px 28px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }}
    h1 {{ margin:0; font-size:22px; }}
    .sub {{ font-size:13px; color:var(--muted); margin-top:4px; }}
    .wrap {{ max-width:1240px; margin:0 auto; padding:22px 20px 48px; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:14px; margin-bottom:22px; }}
    .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; }}
    .kpi .num {{ font-size:28px; font-weight:700; color:var(--accent); }}
    .kpi .lbl {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; }}
    .controls {{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:18px; align-items:center; }}
    .pill {{ padding:7px 14px; border-radius:999px; border:1px solid var(--border); background:#0f172a; color:var(--text); cursor:pointer; font-size:13px; }}
    .pill.active {{ background:var(--accent); color:#082f49; border-color:var(--accent); font-weight:600; }}
    input[type=search] {{ flex:1; min-width:220px; padding:8px 12px; border-radius:8px; border:1px solid var(--border); background:#0f172a; color:var(--text); font-size:14px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:16px; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px; display:flex; flex-direction:column; gap:10px; }}
    .card-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; }}
    .card h3 {{ margin:0; font-size:16px; }}
    .badge {{ font-size:11px; font-weight:600; padding:3px 9px; border-radius:999px; white-space:nowrap; }}
    .b-sub {{ background:rgba(52,211,153,.15); color:var(--ok); border:1px solid rgba(52,211,153,.35); }}
    .b-reg {{ background:rgba(56,189,248,.15); color:var(--accent); border:1px solid rgba(56,189,248,.35); }}
    .b-app {{ background:rgba(167,139,250,.15); color:var(--purple); border:1px solid rgba(167,139,250,.35); }}
    .b-def {{ background:rgba(251,191,36,.12); color:var(--warn); border:1px solid rgba(251,191,36,.3); }}
    .meta {{ font-size:12px; color:var(--muted); display:flex; gap:14px; flex-wrap:wrap; }}
    .rank-row {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; padding:8px 10px; border-radius:8px; background:rgba(56,189,248,.08); border:1px solid rgba(56,189,248,.28); font-size:12px; }}
    .rank-row .rank-val {{ font-weight:700; color:var(--accent); }}
    .rank-row .score-val {{ color:var(--ok); font-weight:600; }}
    .rank-row .rank-ts {{ color:var(--muted); font-size:11px; }}
    .bar {{ height:7px; border-radius:999px; background:#1e293b; overflow:hidden; }}
    .bar > span {{ display:block; height:100%; background:linear-gradient(90deg,var(--accent),var(--ok)); }}
    .notes {{ font-size:13px; color:#cbd5e1; margin:0; }}
    .links {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:auto; padding-top:6px; }}
    .links a {{ font-size:12px; padding:5px 10px; border-radius:6px; background:#1e293b; color:var(--accent); text-decoration:none; border:1px solid #334155; }}
    .links a:hover {{ background:#334155; }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>M6 &amp; AI Engineering Factory — Competition Progress Map</h1>
      <div class="sub">Unified portfolio tracker across competitions, developer grants, and autonomous engineering infrastructure</div>
    </div>
    <div class="sub">Last Sync: {updated_at}</div>
  </header>
  <div class="wrap">
    <div class="kpis" id="kpis"></div>
    <div class="controls">
      <button class="pill active" data-filter="all">All ({len(data["items"])})</button>
      <button class="pill" data-filter="submitted">Submitted</button>
      <button class="pill" data-filter="registered">Registered / Active</button>
      <button class="pill" data-filter="ranked">Live Ranked</button>
      <button class="pill" data-filter="grant">Grants</button>
      <button class="pill" data-filter="platform">Platform</button>
      <input type="search" id="search" placeholder="Search competition, repo, or prize..." />
    </div>
    <div class="grid" id="grid"></div>
  </div>
  <script>
    const ITEMS = {items_json};
    const LABELS = {json.dumps(STATUS_LABELS, ensure_ascii=False)};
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

    function renderKpis() {{
      const sub = ITEMS.filter(x => x.status.startsWith("SUBMITTED")).length;
      const reg = ITEMS.filter(x => isActiveNonSubmitted(x.status)).length;
      const gr = ITEMS.filter(x => x.status === "APPLIED_ROLLING").length;
      const avg = Math.round(ITEMS.reduce((a, b) => a + b.progress_pct, 0) / ITEMS.length);
      document.getElementById("kpis").innerHTML = [
        ["Submitted Entries", sub, "PLE ($400k) · Quantum ($150k) · PetFinder ($50k) · Cloud9 ($25k) · FrontierOR ($21k) · OAW · DF · JLCEDA · PCBWay"],
        ["Registered / Active", reg, "IEEE EBL ($535k) · Name That LLM ($50k) · Squares ($50k) · ITU RAN (€30k) · Twilio ($30k) · AMD Safety ($10k) · IEEE IES ($9k) · ModelScope · HOST · Tindie"],
        ["Rolling Grants", gr, "OpenAI Codex OSS · Codex Pro · Grok"],
        ["Portfolio Readiness", avg + "%", "$1.3M+ Combined Prize/Grant Pool"],
      ].map(([l, n, d]) => `<div class="kpi"><div class="lbl">${{l}}</div><div class="num">${{n}}</div><div class="sub">${{d}}</div></div>`).join("");
    }}

    function esc(s) {{
      return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    }}

    function renderGrid() {{
      const q = document.getElementById("search").value.trim().toLowerCase();
      const filtered = ITEMS.filter(it => {{
        if (activeFilter === "submitted" && !it.status.startsWith("SUBMITTED")) return false;
        if (activeFilter === "registered" && !isActiveNonSubmitted(it.status)) return false;
        if (activeFilter === "ranked" && !it.public_rank) return false;
        if (activeFilter === "grant" && it.category !== "grant") return false;
        if (activeFilter === "platform" && it.category !== "platform") return false;
        if (q && !(it.name + " " + it.project + " " + it.notes + " " + it.platform).toLowerCase().includes(q)) return false;
        return true;
      }});
      document.getElementById("grid").innerHTML = filtered.map(it => {{
        const btns = [
          it.repo_url ? `<a href="${{it.repo_url}}" target="_blank">GitHub Repo</a>` : "",
          it.demo_url ? `<a href="${{it.demo_url}}" target="_blank">Live Demo</a>` : "",
          it.video_url ? `<a href="${{it.video_url}}" target="_blank">Demo Video</a>` : "",
          it.submission_url ? `<a href="${{it.submission_url}}" target="_blank">Portal / Entry</a>` : "",
        ].filter(Boolean).join("");
        const rankRow = it.public_rank
          ? `<div class="rank-row"><span>Rank: <span class="rank-val">${{esc(it.public_rank)}}</span> · Score: <span class="score-val">${{esc(it.public_score || "—")}}</span></span>${{it.rank_updated_at ? `<span class="rank-ts">${{esc(it.rank_updated_at)}}</span>` : ""}}</div>`
          : "";
        return `<article class="card">
          <div class="card-top"><h3>${{it.name}}</h3><span class="badge ${{badgeClass(it.status)}}">${{LABELS[it.status] || it.status}}</span></div>
          <div class="meta"><span>Platform: <strong>${{it.platform}}</strong></span><span>Pool: <strong>${{it.prize_or_grant}}</strong></span><span>Deadline: <strong>${{it.deadline_bj}}</strong></span></div>
          ${{rankRow}}
          <div class="bar"><span style="width:${{it.progress_pct}}%"></span></div>
          <p class="notes">${{it.notes}}</p>
          <div class="links">${{btns}}</div>
        </article>`;
      }}).join("");
    }}

    document.querySelectorAll(".pill").forEach(btn => btn.addEventListener("click", () => {{
      document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeFilter = btn.dataset.filter;
      renderGrid();
    }}));
    document.getElementById("search").addEventListener("input", renderGrid);
    renderKpis();
    renderGrid();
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
