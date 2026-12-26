"""Deterministic generator for README.md and bilingual GitHub Pages docs/index.html."""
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

STATUS_LABELS: dict[str, dict[str, str]] = {
    "zh": {
        "SUBMITTED": "已提交",
        "SUBMITTED_IN_REVIEW": "已提交（审核中）",
        "REGISTERED_READY_FOR_KICKOFF": "已报名（待开赛）",
        "REGISTERED_IN_REVIEW": "已报名（审核中）",
        "ENROLLED_WAITING_TASKS": "已入围（待发题）",
        "REGISTERED": "已报名",
        "IN_PROGRESS": "推进中",
        "MVP_READY": "MVP 已就绪",
        "CONCEPT_DRAFTED": "概念稿已拟定",
        "APPLIED_ROLLING": "已申请（滚动评审）",
        "DEFERRED_IP_BOUNDARY": "已暂缓（IP 边界保护）",
        "RESERVE_2027Q1": "2027 Q1 储备",
        "ACTIVE_PLATFORM": "现役平台",
    },
    "en": {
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
    },
}

NODE_STATUS_LABELS: dict[str, dict[str, str]] = {
    "zh": {
        "ACTIVE": "进行中",
        "VERIFIED_ADVANCE": "已验证推进",
        "TRIED_HOLD": "已尝试暂保留",
        "OPEN": "待探索",
        "BACKTRACKED": "已回退",
        "PRUNED_DEAD_END": "已剪枝死路",
        "SATURATED": "已饱和",
        "PROVED_IMPOSSIBLE": "已证伪不可行",
    },
    "en": {
        "ACTIVE": "Active",
        "VERIFIED_ADVANCE": "Verified Advance",
        "TRIED_HOLD": "Tried Hold",
        "OPEN": "Open",
        "BACKTRACKED": "Backtracked",
        "PRUNED_DEAD_END": "Pruned Dead End",
        "SATURATED": "Saturated",
        "PROVED_IMPOSSIBLE": "Proved Impossible",
    },
}

I18N: dict[str, dict[str, Any]] = {
    "zh": {
        "pageTitle": "M6 与 AI 工程工厂 — 竞赛与项目进度总览",
        "headerTitle": "M6 与 AI 工程工厂 — 竞赛与项目进度总览",
        "headerSub": "28 项全量组合追踪与 12 场现役 AI 竞赛交互式路线图 · Fastest-Maze 迭代看板",
        "lastSync": "最近同步",
        "kpi": {
            "submitted": "已提交参赛",
            "submittedDesc": "Kaggle PLE ($400k) · Quantum ($150k) · PetFinder ($50k) · Name That LLM ($50k) · Cloud9 ($25k) · FrontierOR ($21k) · OAW · DF · 嘉立创 · PCBWay",
            "registered": "已报名·进行中",
            "registeredDesc": "IEEE EBL ($535k) · Squares ($50k) · ITU RAN (€30k) · Twilio ($30k) · AMD Safety ($10k) · IEEE IES ($9k) · ModelScope · HOST · Tindie",
            "grants": "滚动资助",
            "grantsDesc": "OpenAI Codex OSS · Codex Pro · xAI Grok",
            "readiness": "组合就绪度",
            "readinessDesc": "累计 $1.3M+ 奖金与资助池",
        },
        "filters": {
            "all": "全部",
            "active_roadmap": "现役竞赛路线图",
            "submitted": "已提交",
            "registered": "已报名·进行中",
            "ranked": "有实时排名",
            "grant": "资助",
            "platform": "平台",
        },
        "searchPlaceholder": "搜索竞赛、仓库或奖金...",
        "card": {
            "platform": "平台",
            "pool": "奖金/资助",
            "deadline": "截止时间",
            "rank": "排名",
            "score": "得分",
            "roadmapJump": "路线图与迷宫 ↓",
            "repo": "代码仓库",
            "demo": "在线演示",
            "video": "演示视频",
            "portal": "赛事入口",
        },
        "roadmaps": {
            "sectionTitle": "现役 AI 竞赛 — 交互式技术路线图与 Fastest-Maze 迭代看板",
            "sectionSub": "点击任意路线节点可展开查看问题分析、技术路线、瓶颈、理论上下界、实测结果与原因分析",
            "countTpl": "当前显示 {v} / {t} 场现役竞赛路线图",
            "backTop": "↑ 返回组合总览",
            "topShort": "↑ 回到顶部",
            "empty": "当前筛选或搜索条件下没有匹配的现役 AI 竞赛路线图。",
            "expandAll": "全部展开",
            "collapseAll": "全部收起",
            "expandNode": "展开详情",
            "collapseNode": "收起详情",
            "triedBadge": "已尝试",
            "untriedBadge": "未尝试",
            "triedLaneTitle": "已尝试路径（当前主线 / 已验证 / 已回退 / 已剪枝）",
            "untriedLaneTitle": "未尝试与备选路径（待探索队列）",
            "roadmapFlowTitle": "交互式技术路线图（点击节点展开 6 维详情）",
            "noUntried": "当前无待探索的未尝试分支",
            "noTried": "暂无已尝试记录",
            "stagePrefix": "阶段",
            "legendTriedGroup": "已尝试（tried）",
            "legendUntriedGroup": "未尝试（untried）",
            "legendTriedActive": "进行中",
            "legendTriedVerified": "已验证推进 / 暂保留",
            "legendTriedBacktracked": "已回退",
            "legendTriedPruned": "剪枝死路 / 饱和 / 不可行",
            "legendUntriedOpen": "待探索 / 备选",
            "metaId": "编号",
            "metaKb": "知识库",
            "metaDirector": "导演器",
        },
        "wwh": {
            "what": "WHAT — 参赛目标与交付物",
            "why": "WHY — 关键杠杆与核心瓶颈",
            "how": "HOW — 执行路线与校准闭环",
        },
        "ctx": {
            "ctx1Title": "[1] 赛制要求与允许工具",
            "rules": "规则与提交上限",
            "tools": "允许语言与工具",
            "hardLimits": "硬性限制",
            "disallowed": "禁止事项",
            "ctx2Title": "[2] 赛题含义与考察内容",
            "tested": "考察内容",
            "tracks": "子问题 / 赛道",
        },
        "details": {
            "problem_analysis": "问题分析",
            "approach_route": "技术路线",
            "difficulties_bottlenecks": "难点与瓶颈",
            "theoretical_bounds": "理论上下界",
            "results": "实测结果",
            "reasons": "原因分析",
            "linkedMath": "关联数学原理（通俗解读）",
        },
        "maze": {
            "title": "Fastest-Maze 迭代状态机与分支管理",
            "step1Title": "1. 前沿评估",
            "step1Sub": "A* 优先度排序",
            "step2Title": "2. 执行假设 A",
            "step2Sub": "主力分支执行",
            "step3Title": "3. 实测与偏差校准",
            "step3Sub": "实测偏差 + EWMA 校准",
            "step4Title": "4. 状态决策出口",
            "step4Advance": "节点推进",
            "step4Backtrack": "剪枝并回退",
            "step4Reopen": "重开 Phase-0",
            "actionBannerTitle": "当前迭代动作",
            "advisoryTitle": "策略提醒",
            "reopenWarning": "建议重开 Phase-0：可行前沿已耗尽或触发阶段重开条件",
            "currentNode": "当前节点",
            "activeBranch": "主力分支",
            "fallbackBranch": "备选分支",
            "direction": "优化方向",
            "dirHigher": "越高越好 (higher)",
            "dirLower": "越低越好 (lower)",
            "bestTarget": "已验证最优 → 目标",
            "mode": "运行模式",
            "modeTier1": "Tier-1 账本约束",
            "modeTier2": "Tier-2 状态映射",
            "streak": "零增益连续轮次",
            "noneVal": "无（待定）",
            "updatedAt": "状态更新时间",
            "edgesTitle": "分支优先度矩阵（按 A* 优先级与状态排序）",
            "fallbackBadge": "备选",
            "priority": "优先度 Priority",
            "deltaSCal": "校准增益 ΔS_cal",
            "cost": "预计代价 Cost",
            "risk": "风险惩罚 Risk",
            "goGate": "推进门槛",
            "killGate": "熔断门槛",
            "pruneReason": "剪枝原因",
            "discTitle": "预测 vs 实测偏差与 EWMA 校准",
            "noDisc": "当前暂无已记录的偏差事件，基线校准偏移为 0。",
            "predicted": "预测值",
            "actual": "实测值",
            "signedDelta": "实测偏差",
            "rootCause": "根因",
            "policyUpdate": "策略更新",
            "ewmaBias": "族系 EWMA 校准偏移",
            "legendSummary": "看不懂术语？点此展开 Fastest-Maze 通俗说明",
            "legendItems": [
                "优先度 (Priority)：综合考虑预期得分提升、开发/算力成本、风险惩罚与距目标的差距；分越高越先执行。",
                "实测偏差 (signed_delta)：真实线上/验证分数减去本地预测分数（越低越好的赛道则反过来算）。负数说明本地代理指标偏乐观。",
                "EWMA 校准偏移：对历史实测偏差按近期权重 0.5 做指数平滑，自动下调后续同类方法的高估预期。",
                "K=2 防空转熔断：同一主线连续 2 轮没有拿到严格更优的真实可验证成绩时，自动剪枝该分支并切换到备选路线（或建议重开 Phase-0）。",
            ],
        },
        "math": {
            "title": "核心数学原理与理论边界（通俗解读）",
            "plainMeaning": "通俗解释",
            "whyItMatters": "为什么重要",
        },
        "svg": {
            "what": "目标 WHAT",
            "why": "瓶颈 WHY",
            "how": "执行 HOW",
            "target": "冲刺目标",
            "goal": "#1 第一名",
            "b1": "[1] 规则与工具",
            "b2": "[2] 赛题与赛道",
            "b3": "[3] 路线图节点",
            "b4": "[4] 主力假设 A",
            "b5": "[5] 备选方案",
            "b6": "[6] 迷宫与校准",
            "nodePrefix": "节点: ",
            "ariaPrefix": "竞赛路线图总览：",
        },
    },
    "en": {
        "pageTitle": "M6 & AI Engineering Factory — Competition Progress Map",
        "headerTitle": "M6 & AI Engineering Factory — Competition Progress Map",
        "headerSub": "Unified portfolio tracker & interactive Fastest-Maze roadmaps across active AI competitions",
        "lastSync": "Last Sync",
        "kpi": {
            "submitted": "Submitted Entries",
            "submittedDesc": "PLE ($400k) · Quantum ($150k) · PetFinder ($50k) · Name That LLM ($50k) · Cloud9 ($25k) · FrontierOR ($21k) · OAW · DF · JLCEDA · PCBWay",
            "registered": "Registered / Active",
            "registeredDesc": "IEEE EBL ($535k) · Squares ($50k) · ITU RAN (€30k) · Twilio ($30k) · AMD Safety ($10k) · IEEE IES ($9k) · ModelScope · HOST · Tindie",
            "grants": "Rolling Grants",
            "grantsDesc": "OpenAI Codex OSS · Codex Pro · Grok",
            "readiness": "Portfolio Readiness",
            "readinessDesc": "$1.3M+ Combined Prize/Grant Pool",
        },
        "filters": {
            "all": "All",
            "active_roadmap": "Active Roadmaps",
            "submitted": "Submitted",
            "registered": "Registered / Active",
            "ranked": "Live Ranked",
            "grant": "Grants",
            "platform": "Platform",
        },
        "searchPlaceholder": "Search competition, repo, or prize...",
        "card": {
            "platform": "Platform",
            "pool": "Pool",
            "deadline": "Deadline",
            "rank": "Rank",
            "score": "Score",
            "roadmapJump": "Roadmap & Maze ↓",
            "repo": "GitHub Repo",
            "demo": "Live Demo",
            "video": "Demo Video",
            "portal": "Portal / Entry",
        },
        "roadmaps": {
            "sectionTitle": "Active AI Competitions — Interactive Roadmaps & Fastest-Maze",
            "sectionSub": "Click any roadmap node to expand its problem analysis, route, bottlenecks, theoretical bounds, results, and reasons",
            "countTpl": "Showing {v} of {t} active competition roadmaps",
            "backTop": "↑ Back to Portfolio Grid",
            "topShort": "↑ Top Grid",
            "empty": "No active AI competition roadmaps match the current filter or search query.",
            "expandAll": "Expand All",
            "collapseAll": "Collapse All",
            "expandNode": "Expand",
            "collapseNode": "Collapse",
            "triedBadge": "Tried",
            "untriedBadge": "Untried",
            "triedLaneTitle": "Tried Approaches (Active / Verified / Backtracked / Pruned)",
            "untriedLaneTitle": "Untried & Fallback Approaches (Queued Frontier)",
            "roadmapFlowTitle": "Interactive Approach Roadmap (Click Node for 6-Field Details)",
            "noUntried": "No queued untried branches remaining",
            "noTried": "No tried approaches recorded yet",
            "stagePrefix": "Stage",
            "legendTriedGroup": "Tried",
            "legendUntriedGroup": "Untried",
            "legendTriedActive": "Active",
            "legendTriedVerified": "Verified Advance / Hold",
            "legendTriedBacktracked": "Backtracked",
            "legendTriedPruned": "Pruned / Saturated / Impossible",
            "legendUntriedOpen": "Open / Fallback",
            "metaId": "ID",
            "metaKb": "KB",
            "metaDirector": "Director",
        },
        "wwh": {
            "what": "WHAT — Objective & Deliverable",
            "why": "WHY — Leverage & Bottlenecks",
            "how": "HOW — Execution & Calibration Loop",
        },
        "ctx": {
            "ctx1Title": "[1] Requirements & Allowed Languages/Tools",
            "rules": "Rules & Caps",
            "tools": "Allowed Languages & Tools",
            "hardLimits": "Hard Limits",
            "disallowed": "Disallowed",
            "ctx2Title": "[2] Problem Meaning & Tested Content",
            "tested": "Tested Content",
            "tracks": "Subproblems / Tracks",
        },
        "details": {
            "problem_analysis": "Problem Analysis",
            "approach_route": "Approach Route",
            "difficulties_bottlenecks": "Difficulties & Bottlenecks",
            "theoretical_bounds": "Theoretical Upper & Lower Bounds",
            "results": "Results",
            "reasons": "Reasons",
            "linkedMath": "Linked Math Principles (Plain English)",
        },
        "maze": {
            "title": "Fastest-Maze Iteration State Machine & Branch Management",
            "step1Title": "1. Frontier Scoring",
            "step1Sub": "A* Priority Ranking",
            "step2Title": "2. Active Execution",
            "step2Sub": "Running Hypothesis A",
            "step3Title": "3. Verify & Calibrate",
            "step3Sub": "signed_delta + EWMA",
            "step4Title": "4. Decision Outcome",
            "step4Advance": "Advance",
            "step4Backtrack": "Backtrack & Prune",
            "step4Reopen": "Reopen Phase 0",
            "actionBannerTitle": "What Fastest-Maze Is Doing Right Now",
            "advisoryTitle": "Advisory",
            "reopenWarning": "Reopen Phase 0 recommended: feasible frontier exhausted or gate triggered",
            "currentNode": "Current Node",
            "activeBranch": "Active Branch",
            "fallbackBranch": "Fallback Branch",
            "direction": "Direction",
            "dirHigher": "Higher is better (higher)",
            "dirLower": "Lower is better (lower)",
            "bestTarget": "Best Verified → Target",
            "mode": "Mode",
            "modeTier1": "Tier-1 Ledger",
            "modeTier2": "Tier-2 Status-Map",
            "streak": "Zero-Gain Streak",
            "noneVal": "None",
            "updatedAt": "Updated",
            "edgesTitle": "Branch Priority Cards",
            "fallbackBadge": "FALLBACK",
            "priority": "Priority",
            "deltaSCal": "Calibrated Gain ΔS_cal",
            "cost": "Cost",
            "risk": "Risk",
            "goGate": "Go Gate",
            "killGate": "Kill Gate",
            "pruneReason": "Prune Reason",
            "discTitle": "Discrepancy & EWMA Calibration",
            "noDisc": "No prediction-vs-actual discrepancy events recorded yet (calibration bias = 0).",
            "predicted": "Predicted",
            "actual": "Actual",
            "signedDelta": "Signed Delta",
            "rootCause": "Root Cause",
            "policyUpdate": "Policy Update",
            "ewmaBias": "Family EWMA Calibration Bias",
            "legendSummary": "Plain-Language Fastest-Maze Glossary (Click to Expand)",
            "legendItems": [
                "Priority: Combines expected score gain, time/compute cost, risk penalty, and remaining distance to target; higher priority branches execute first.",
                "signed_delta: Real verified score minus predicted score (flipped when lower is better). Negative values mean our local proxy was overly optimistic.",
                "EWMA Bias: An exponentially weighted average (alpha = 0.5) of historical signed_delta errors per method family, automatically discounting future optimistic estimates.",
                "K=2 Circuit Breaker: If the active paradigm fails to beat the best verified score for 2 consecutive rounds, Fastest-Maze prunes it and pivots to Fallback (or reopens Phase 0).",
            ],
        },
        "math": {
            "title": "Key Math Concepts & Theoretical Bounds (Plain English)",
            "plainMeaning": "What This Means in Plain English",
            "whyItMatters": "Why It Matters",
        },
        "svg": {
            "what": "WHAT",
            "why": "WHY",
            "how": "HOW",
            "target": "TARGET",
            "goal": "#1 GOAL",
            "b1": "[1] Rules & Tools",
            "b2": "[2] Problem Meaning",
            "b3": "[3] Approach Nodes",
            "b4": "[4] Hypothesis A",
            "b5": "[5] Fallback Plan",
            "b6": "[6] Maze & Calibration",
            "nodePrefix": "Node: ",
            "ariaPrefix": "What Why How Fishbone Roadmap for ",
        },
    },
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


def _md_cell(text: Any) -> str:
    return str(text if text is not None else "—").replace("|", "\\|").replace("\n", " ")


def build_readme(data: dict[str, Any]) -> str:
    items = data["items"]
    en_labels = STATUS_LABELS["en"]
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
        disc = rm.get("discrepancy_feedback", {})
        records = disc.get("records") or [{"round_or_date": "—", "delta": "—"}]
        latest_disc = records[0]
        maze = rm["maze_state"]
        wwh_cell = (
            f"**What:** {_md_cell(wwh['what'])} "
            f"**Why:** {_md_cell(wwh['why'])} "
            f"**How:** {_md_cell(wwh['how'])}"
        )
        hyp_cell = f"`{_md_cell(hyp['id'])}` — {_md_cell(hyp['title'])}"
        fb_cell = f"`{_md_cell(fb['id'])}` — {_md_cell(fb['trigger'])}"
        disc_cell = (
            f"Node `{_md_cell(maze.get('current_node') or '—')}` (streak={maze.get('zero_gain_streak', 0)}) · "
            f"Latest: `{_md_cell(latest_disc.get('round_or_date', '—'))}` ({_md_cell(latest_disc.get('delta', '—'))})"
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
        st = en_labels.get(it["status"], it["status"])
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


def _loc(val: Any, lang: str, fallback: str = "") -> str:
    if isinstance(val, dict):
        chosen = val.get(lang)
        if chosen is None or chosen == "":
            chosen = val.get("en") if lang == "zh" else val.get("zh")
        if chosen is None or chosen == "":
            chosen = val.get("zh") or val.get("en") or fallback
        return str(chosen) if chosen is not None else fallback
    if val is None or val == "":
        return fallback
    return str(val)


def _item_field(item: dict[str, Any], field: str, lang: str) -> str:
    i18n = item.get("i18n")
    if isinstance(i18n, dict):
        lang_map = i18n.get(lang)
        if isinstance(lang_map, dict) and lang_map.get(field):
            return str(lang_map[field])
    return str(item.get(field) or "")


def _render_list(items: list[str]) -> str:
    return "".join(f"<li>{html.escape(str(x))}</li>" for x in items)


def _fmt_num(val: Any, digits: int = 4) -> str:
    if val is None or val == "":
        return "—"
    if isinstance(val, (int, float)):
        return f"{val:.{digits}f}".rstrip("0").rstrip(".") if isinstance(val, float) else str(val)
    return str(val)


def _synthesize_nodes_fallback(item: dict[str, Any]) -> list[dict[str, Any]]:
    """Graceful fallback when legacy competitions.json lacks roadmap.nodes."""
    rm = item["roadmap"]
    hyp = rm["hypothesis_a"]
    fb = rm["fallback_plan"]
    maze = rm["maze_state"]
    disc = rm.get("discrepancy_feedback", {})
    recs = disc.get("records") or []
    rec0 = recs[0] if recs else {}
    frontiers = rm.get("frontier_approaches") or []
    f0 = frontiers[0] if frontiers else {}

    nodes: list[dict[str, Any]] = [
        {
            "id": hyp["id"],
            "edge_id": hyp["id"],
            "stage_order": 1,
            "tried": True,
            "status": "ACTIVE",
            "title": {"zh": hyp["title"], "en": hyp["title"]},
            "short_summary": {"zh": hyp["what"], "en": hyp["what"]},
            "details": {
                "problem_analysis": {"zh": hyp["why"], "en": hyp["why"]},
                "approach_route": {"zh": hyp["how"], "en": hyp["how"]},
                "difficulties_bottlenecks": {"zh": rec0.get("root_cause", hyp["kill_gate"]), "en": rec0.get("root_cause", hyp["kill_gate"])},
                "theoretical_bounds": {"zh": f0.get("theoretical_limit", hyp["expected_gain"]), "en": f0.get("theoretical_limit", hyp["expected_gain"])},
                "results": {"zh": rec0.get("actual", hyp["go_gate"]), "en": rec0.get("actual", hyp["go_gate"])},
                "reasons": {"zh": disc.get("optimization_incorporation", hyp["why"]), "en": disc.get("optimization_incorporation", hyp["why"])},
            },
            "formula_refs": ["math_0"] if f0 else [],
        },
        {
            "id": fb["id"],
            "edge_id": fb["id"],
            "stage_order": 2,
            "tried": False,
            "status": "OPEN",
            "title": {"zh": fb["id"], "en": fb["id"]},
            "short_summary": {"zh": fb["what"], "en": fb["what"]},
            "details": {
                "problem_analysis": {"zh": fb["trigger"], "en": fb["trigger"]},
                "approach_route": {"zh": fb["how"], "en": fb["how"]},
                "difficulties_bottlenecks": {"zh": fb["trigger"], "en": fb["trigger"]},
                "theoretical_bounds": {"zh": f0.get("theoretical_limit", fb["why"]), "en": f0.get("theoretical_limit", fb["why"])},
                "results": {"zh": f"待触发（未尝试）：{fb['trigger']}", "en": f"Queued (untried): {fb['trigger']}"},
                "reasons": {"zh": fb["why"], "en": fb["why"]},
            },
            "formula_refs": [],
        },
    ]
    for idx, dead_id in enumerate(maze.get("pruned_dead_ends", []), start=3):
        if isinstance(dead_id, dict):
            did = str(dead_id.get("edge_id") or f"PRUNED_{idx}")
        else:
            did = str(dead_id)
        nodes.append(
            {
                "id": did,
                "edge_id": did,
                "stage_order": idx,
                "tried": True,
                "status": "PRUNED_DEAD_END",
                "title": {"zh": did, "en": did},
                "short_summary": {"zh": "已剪枝的失效路径", "en": "Pruned dead-end branch"},
                "details": {
                    "problem_analysis": {"zh": rec0.get("root_cause", did), "en": rec0.get("root_cause", did)},
                    "approach_route": {"zh": did, "en": did},
                    "difficulties_bottlenecks": {"zh": rec0.get("root_cause", "未能突破瓶颈"), "en": rec0.get("root_cause", "Failed gate")},
                    "theoretical_bounds": {"zh": f0.get("theoretical_limit", "受限于问题边界"), "en": f0.get("theoretical_limit", "Bounded")},
                    "results": {"zh": rec0.get("actual", "已剪枝淘汰"), "en": rec0.get("actual", "Pruned")},
                    "reasons": {"zh": rec0.get("model_or_policy_update", "触发剪枝"), "en": rec0.get("model_or_policy_update", "Pruned")},
                },
                "formula_refs": [],
            }
        )
    return nodes


def _synthesize_math_fallback(item: dict[str, Any]) -> list[dict[str, Any]]:
    frontiers = item["roadmap"].get("frontier_approaches") or []
    out: list[dict[str, Any]] = []
    for idx, f in enumerate(frontiers):
        out.append(
            {
                "id": f"math_{idx}",
                "concept": {"zh": f.get("name", f"Formula {idx + 1}"), "en": f.get("name", f"Formula {idx + 1}")},
                "formula": f.get("formula", ""),
                "plain_meaning": {"zh": f.get("theoretical_limit", ""), "en": f.get("theoretical_limit", "")},
                "why_it_matters": {"zh": f.get("source", ""), "en": f.get("source", "")},
            }
        )
    return out


def _synthesize_maze_edges_fallback(item: dict[str, Any]) -> list[dict[str, Any]]:
    rm = item["roadmap"]
    maze = rm["maze_state"]
    hyp = rm["hypothesis_a"]
    fb = rm["fallback_plan"]
    edges = [
        {
            "edge_id": maze.get("active_branch") or hyp["id"],
            "description": hyp["title"],
            "description_i18n": {"zh": hyp["title"], "en": hyp["title"]},
            "status": "ACTIVE",
            "expected_gain": 1.0,
            "estimated_cost": 1.0,
            "risk_penalty": 0.0,
            "calibration_bias": 0.0,
            "delta_s_cal": 1.0,
            "priority": 1.0,
            "go_gate": hyp.get("go_gate", ""),
            "kill_gate": hyp.get("kill_gate", ""),
        }
    ]
    if maze.get("fallback_branch"):
        edges.append(
            {
                "edge_id": maze["fallback_branch"],
                "description": fb["what"],
                "description_i18n": {"zh": fb["what"], "en": fb["what"]},
                "status": "OPEN",
                "expected_gain": 0.7,
                "estimated_cost": 1.5,
                "risk_penalty": 0.15,
                "calibration_bias": 0.0,
                "delta_s_cal": 0.7,
                "priority": 0.4,
                "go_gate": fb.get("trigger", ""),
                "kill_gate": "",
            }
        )
    for d in maze.get("pruned_dead_ends", []):
        did = d["edge_id"] if isinstance(d, dict) else str(d)
        edges.append(
            {
                "edge_id": did,
                "description": did,
                "description_i18n": {"zh": did, "en": did},
                "status": "PRUNED_DEAD_END",
                "expected_gain": 0.0,
                "estimated_cost": 1.0,
                "risk_penalty": 1.0,
                "calibration_bias": 0.0,
                "delta_s_cal": 0.0,
                "priority": -1.0,
                "go_gate": "",
                "kill_gate": "",
            }
        )
    return edges


def _render_fishbone_svg_clean(item: dict[str, Any], lang: str = "zh") -> str:
    """Render clean localized inline fishbone SVG without forbidden substrings (176/186)."""
    rm = item["roadmap"]
    maze = rm["maze_state"]
    svg_t = I18N[lang]["svg"]
    hyp_id = html.escape(str(maze.get("active_edge_id") or maze.get("active_branch") or rm["hypothesis_a"]["id"])[:28])
    fb_id = html.escape(str(maze.get("fallback_edge_id") or maze.get("fallback_branch") or rm["fallback_plan"]["id"])[:28])
    node_id = html.escape(str(maze.get("current_node") or "—")[:26])
    iid = html.escape(item["id"])
    comp_name = html.escape(_item_field(item, "name", lang))
    return f"""<svg class="fishbone-svg" viewBox="0 0 840 210" role="img" aria-label="{html.escape(svg_t['ariaPrefix'])}{comp_name}">
      <defs>
        <linearGradient id="spine-{iid}" gradientUnits="userSpaceOnUse" x1="36" y1="105" x2="770" y2="105">
          <stop offset="0%" stop-color="#38bdf8"/>
          <stop offset="50%" stop-color="#a78bfa"/>
          <stop offset="100%" stop-color="#34d399"/>
        </linearGradient>
      </defs>
      <line x1="36" y1="105" x2="770" y2="105" stroke="url(#spine-{iid})" stroke-width="4" stroke-linecap="round"/>
      <polygon points="770,97 790,105 770,113" fill="#34d399"/>
      <rect x="14" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="56" y="109" text-anchor="middle" fill="#38bdf8" font-size="11.5" font-weight="700">{html.escape(svg_t['what'])}</text>
      <rect x="328" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#a78bfa" stroke-width="1.5"/>
      <text x="370" y="109" text-anchor="middle" fill="#a78bfa" font-size="11.5" font-weight="700">{html.escape(svg_t['why'])}</text>
      <rect x="642" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#34d399" stroke-width="1.5"/>
      <text x="684" y="109" text-anchor="middle" fill="#34d399" font-size="11.5" font-weight="700">{html.escape(svg_t['how'])}</text>
      <text x="800" y="101" fill="#34d399" font-size="10" font-weight="700">{html.escape(svg_t['target'])}</text>
      <text x="800" y="114" fill="#cbd5e1" font-size="9">{html.escape(svg_t['goal'])}</text>

      <line x1="150" y1="36" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
      <rect x="92" y="12" width="166" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="175" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">{html.escape(svg_t['b1'])}</text>

      <line x1="390" y1="36" x2="450" y2="105" stroke="#a78bfa" stroke-width="2"/>
      <rect x="320" y="12" width="174" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="407" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">{html.escape(svg_t['b2'])}</text>

      <line x1="610" y1="36" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
      <rect x="524" y="12" width="196" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="622" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">{html.escape(svg_t['b3'])}</text>

      <line x1="150" y1="172" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
      <rect x="78" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="180" y="184" text-anchor="middle" fill="#38bdf8" font-size="10.5" font-weight="600">{html.escape(svg_t['b4'])}</text>
      <text x="180" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">{hyp_id}</text>

      <line x1="390" y1="172" x2="450" y2="105" stroke="#fbbf24" stroke-width="2"/>
      <rect x="304" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="406" y="184" text-anchor="middle" fill="#fbbf24" font-size="10.5" font-weight="600">{html.escape(svg_t['b5'])}</text>
      <text x="406" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">{fb_id}</text>

      <line x1="610" y1="172" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
      <rect x="526" y="170" width="212" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
      <text x="632" y="184" text-anchor="middle" fill="#34d399" font-size="10.5" font-weight="600">{html.escape(svg_t['b6'])}</text>
      <text x="632" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">{html.escape(svg_t['nodePrefix'])}{node_id}</text>
    </svg>"""


def _render_node_card(
    comp_id: str,
    node: dict[str, Any],
    math_map: dict[str, dict[str, Any]],
    lang: str,
) -> str:
    t = I18N[lang]
    rm_t = t["roadmaps"]
    det_t = t["details"]
    ns_labels = NODE_STATUS_LABELS[lang]
    nid = str(node["id"])
    status = str(node.get("status") or "OPEN")
    tried_bool = bool(node.get("tried"))
    tried_str = "true" if tried_bool else "false"
    tried_lbl = rm_t["triedBadge"] if tried_bool else rm_t["untriedBadge"]
    status_lbl = ns_labels.get(status, status)
    title = _loc(node.get("title"), lang, nid)
    summary = _loc(node.get("short_summary"), lang, "")
    stage = node.get("stage_order", 1)
    body_id = f"node-body-{comp_id}-{nid}"

    details = node.get("details") or {}
    detail_fields = [
        ("problem_analysis", det_t["problem_analysis"]),
        ("approach_route", det_t["approach_route"]),
        ("difficulties_bottlenecks", det_t["difficulties_bottlenecks"]),
        ("theoretical_bounds", det_t["theoretical_bounds"]),
        ("results", det_t["results"]),
        ("reasons", det_t["reasons"]),
    ]
    detail_items_html = "".join(
        f"""<div class="rm-detail-item">
          <dt>{html.escape(label)}</dt>
          <dd>{html.escape(_loc(details.get(key), lang, "—"))}</dd>
        </div>"""
        for key, label in detail_fields
    )

    refs = [str(r) for r in (node.get("formula_refs") or []) if str(r) in math_map]
    math_chips_html = ""
    if refs:
        chips = "".join(
            f"""<div class="rm-math-chip">
              <div class="rm-math-chip-head">
                <strong>{html.escape(_loc(math_map[r].get("concept"), lang, r))}</strong>
                <code>{html.escape(str(math_map[r].get("formula") or ""))}</code>
              </div>
              <p>{html.escape(_loc(math_map[r].get("plain_meaning"), lang, ""))}</p>
            </div>"""
            for r in refs
        )
        math_chips_html = f"""<div class="rm-linked-math">
          <div class="rm-sub-lbl">{html.escape(det_t["linkedMath"])}</div>
          <div class="rm-math-chips">{chips}</div>
        </div>"""

    return f"""<div class="rm-node status-{html.escape(status)} tried-{tried_str}" data-node-id="{html.escape(nid)}" data-status="{html.escape(status)}">
      <button type="button" class="rm-node-toggle" aria-expanded="false" aria-controls="{html.escape(body_id)}" data-comp-id="{html.escape(comp_id)}" data-node-id="{html.escape(nid)}">
        <span class="rm-node-head">
          <span class="rm-node-badges">
            <span class="rm-stage-badge">{html.escape(rm_t["stagePrefix"])} {html.escape(str(stage))}</span>
            <span class="rm-tried-badge tried-{tried_str}">{html.escape(tried_lbl)}</span>
            <span class="rm-node-status st-{html.escape(status.lower())}">{html.escape(status_lbl)}</span>
          </span>
          <span class="rm-node-action">{html.escape(rm_t["expandNode"])} +</span>
        </span>
        <span class="rm-node-title">{html.escape(title)}</span>
        <span class="rm-node-summary">{html.escape(summary)}</span>
      </button>
      <div id="{html.escape(body_id)}" class="rm-node-body" hidden>
        <dl class="rm-node-details">{detail_items_html}</dl>
        {math_chips_html}
      </div>
    </div>"""


def _render_maze_section(item: dict[str, Any], lang: str) -> str:
    t = I18N[lang]
    mt = t["maze"]
    ns_labels = NODE_STATUS_LABELS[lang]
    rm = item["roadmap"]
    maze = rm["maze_state"]
    comp_id = item["id"]
    dir_slug = str(maze.get("slug") or item.get("director_slug") or comp_id)
    current_node = str(maze.get("current_node") or "—")
    active_edge = maze.get("active_edge_id") if "active_edge_id" in maze else maze.get("active_branch")
    fallback_edge = maze.get("fallback_edge_id") if "fallback_edge_id" in maze else maze.get("fallback_branch")
    direction = str(maze.get("direction") or "higher")
    reopen_rec = bool(maze.get("reopen_phase0_recommended"))
    ledger_backed = bool(maze.get("ledger_backed"))
    streak = int(maze.get("zero_gain_streak") or 0)
    target_score = maze.get("target_score")
    best_score = maze.get("best_verified_score")
    updated_at = str(maze.get("updated_at") or "")

    action_summary = _loc(
        maze.get("current_action_summary"),
        lang,
        (
            f"{mt['activeBranch']}: {active_edge or mt['noneVal']} · {mt['fallbackBranch']}: {fallback_edge or mt['noneVal']}"
        ),
    )
    advisory_text = _loc(maze.get("advisory_i18n"), lang, "") or str(maze.get("advisory") or "")

    edges = maze.get("edges")
    if not isinstance(edges, list) or not edges:
        edges = _synthesize_maze_edges_fallback(item)

    pruned_reasons: dict[str, str] = {}
    for pd in maze.get("pruned_dead_end_details") or []:
        if isinstance(pd, dict) and pd.get("edge_id"):
            pruned_reasons[str(pd["edge_id"])] = _loc(pd.get("reason_i18n"), lang, str(pd.get("reason") or ""))

    discrepancies = maze.get("discrepancies") or []
    calib = maze.get("calibration_by_family") or {}
    has_backtracked = any(str(e.get("status") or "") == "BACKTRACKED" for e in edges)

    # Sort edges for clear priority view
    status_order = {"ACTIVE": 0, "OPEN": 1, "VERIFIED_ADVANCE": 2, "BACKTRACKED": 3, "PRUNED_DEAD_END": 4}
    sorted_edges = sorted(
        edges,
        key=lambda e: (
            status_order.get(str(e.get("status") or "OPEN"), 9),
            0 if str(e.get("edge_id") or "") == str(fallback_edge or "") else 1,
            -float(e.get("priority") or 0.0),
        ),
    )

    edge_cards_html = "".join(
        _render_maze_edge_card(e, fallback_edge, pruned_reasons, mt, ns_labels, lang)
        for e in sorted_edges
    )

    if discrepancies:
        disc_html = "".join(
            f"""<div class="maze-disc-row">
              <div class="maze-disc-head">
                <strong>{html.escape(str(d.get("round_id") or d.get("edge_id") or "—"))}</strong>
                <code>{html.escape(str(d.get("edge_id") or ""))}</code>
                <span class="disc-delta">{html.escape(mt["signedDelta"])}: {html.escape(_fmt_num(d.get("signed_delta"), 6))}</span>
              </div>
              <div class="maze-disc-nums">
                <span>{html.escape(mt["predicted"])}: <strong>{html.escape(_fmt_num(d.get("predicted_score"), 6))}</strong></span>
                <span>{html.escape(mt["actual"])}: <strong>{html.escape(_fmt_num(d.get("actual_score"), 6))}</strong></span>
              </div>
              <div><strong>{html.escape(mt["rootCause"])}:</strong> {html.escape(_loc(d.get("root_cause_i18n"), lang, str(d.get("root_cause") or "—")))}</div>
              <div><strong>{html.escape(mt["policyUpdate"])}:</strong> {html.escape(_loc(d.get("policy_update_i18n"), lang, str(d.get("policy_update") or "—")))}</div>
            </div>"""
            for d in discrepancies
        )
    else:
        disc_html = f'<div class="maze-empty-disc">{html.escape(mt["noDisc"])}</div>'

    calib_html = ""
    if isinstance(calib, dict) and calib:
        calib_pills = "".join(
            f'<span class="calib-pill"><code>{html.escape(str(fam))}</code>: bias={html.escape(_fmt_num(info.get("bias"), 6))} (n={html.escape(str(info.get("count", 1)))}, α={html.escape(_fmt_num(info.get("alpha", 0.5), 2))})</span>'
            for fam, info in calib.items()
            if isinstance(info, dict)
        )
        if calib_pills:
            calib_html = f'<div class="maze-calib-row"><span class="maze-k">{html.escape(mt["ewmaBias"])}:</span> {calib_pills}</div>'

    dir_text = mt["dirLower"] if direction == "lower" else mt["dirHigher"]
    mode_text = mt["modeTier1"] if ledger_backed else mt["modeTier2"]
    active_disp = f'<code>{html.escape(str(active_edge))}</code>' if active_edge else f'<span class="muted">{html.escape(mt["noneVal"])}</span>'
    fallback_disp = f'<code>{html.escape(str(fallback_edge))}</code>' if fallback_edge else f'<span class="muted">{html.escape(mt["noneVal"])}</span>'
    score_disp = f"{_fmt_num(best_score, 6)} → {_fmt_num(target_score, 6)}"
    streak_cls = "streak-alert" if streak >= 2 else ("streak-warn" if streak == 1 else "")

    step2_cls = "is-active" if active_edge else "is-muted"
    step3_cls = "is-calibrated" if discrepancies else ""
    adv_cls = "out-active" if (not reopen_rec and streak == 0 and active_edge) else ""
    bt_cls = "out-warn" if (streak >= 1 or has_backtracked) else ""
    reopen_cls = "out-alert" if reopen_rec else ""

    advisory_html = (
        f'<div class="maze-advisory"><strong>{html.escape(mt["advisoryTitle"])}:</strong> {html.escape(advisory_text)}</div>'
        if advisory_text
        else ""
    )
    reopen_banner_html = (
        f'<div class="maze-reopen-alert">{html.escape(mt["reopenWarning"])}</div>'
        if reopen_rec
        else ""
    )
    legend_lis = "".join(f"<li>{html.escape(x)}</li>" for x in mt["legendItems"])

    return f"""<section class="maze-panel" id="maze-{html.escape(comp_id)}" data-director-slug="{html.escape(dir_slug)}" data-current-node="{html.escape(current_node)}" data-active-branch="{html.escape(str(active_edge or ''))}" data-fallback-branch="{html.escape(str(fallback_edge or ''))}" data-direction="{html.escape(direction)}" data-reopen-phase0="{'true' if reopen_rec else 'false'}">
      <div class="maze-head">
        <h4>{html.escape(mt["title"])}</h4>
        <div class="maze-head-meta">
          <span class="maze-mode-pill">{html.escape(mode_text)}</span>
          {f'<span class="muted">{html.escape(mt["updatedAt"])}: {html.escape(updated_at)}</span>' if updated_at else ''}
        </div>
      </div>

      <div class="maze-pipeline">
        <div class="maze-step is-done">
          <div class="maze-step-title">{html.escape(mt["step1Title"])}</div>
          <div class="maze-step-sub">{html.escape(mt["step1Sub"])} ({len(edges)})</div>
        </div>
        <div class="maze-step {step2_cls}">
          <div class="maze-step-title">{html.escape(mt["step2Title"])}</div>
          <div class="maze-step-sub">{active_disp}</div>
        </div>
        <div class="maze-step {step3_cls}">
          <div class="maze-step-title">{html.escape(mt["step3Title"])}</div>
          <div class="maze-step-sub">{html.escape(mt["step3Sub"])} ({len(discrepancies)})</div>
        </div>
        <div class="maze-step maze-step-outcome">
          <div class="maze-step-title">{html.escape(mt["step4Title"])}</div>
          <div class="maze-outcomes">
            <span class="maze-out-pill {adv_cls}">{html.escape(mt["step4Advance"])}</span>
            <span class="maze-out-pill {bt_cls}">{html.escape(mt["step4Backtrack"])}</span>
            <span class="maze-out-pill {reopen_cls}">{html.escape(mt["step4Reopen"])}</span>
          </div>
        </div>
      </div>

      <div class="maze-action-banner {'is-reopen' if reopen_rec else ''}">
        <div class="maze-action-lbl">{html.escape(mt["actionBannerTitle"])}</div>
        <p class="maze-action-text">{html.escape(action_summary)}</p>
        {reopen_banner_html}
        {advisory_html}
      </div>

      <div class="maze-telemetry">
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["currentNode"])}</span><code>{html.escape(current_node)}</code></div>
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["activeBranch"])}</span>{active_disp}</div>
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["fallbackBranch"])}</span>{fallback_disp}</div>
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["direction"])}</span><strong>{html.escape(dir_text)}</strong></div>
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["bestTarget"])}</span><code>{html.escape(score_disp)}</code></div>
        <div class="maze-tel-item"><span class="maze-k">{html.escape(mt["mode"])}</span><span>{html.escape(mode_text)}</span></div>
        <div class="maze-tel-item {streak_cls}"><span class="maze-k">{html.escape(mt["streak"])}</span><strong>{streak} / 2</strong></div>
      </div>

      <div class="maze-edges-block">
        <div class="rm-sub-lbl">{html.escape(mt["edgesTitle"])}</div>
        <div class="maze-edges-grid">{edge_cards_html}</div>
      </div>

      <div class="maze-calib-block">
        <div class="rm-sub-lbl">{html.escape(mt["discTitle"])}</div>
        {disc_html}
        {calib_html}
      </div>

      <details class="maze-legend">
        <summary>{html.escape(mt["legendSummary"])}</summary>
        <ul>{legend_lis}</ul>
      </details>
    </section>"""


def _render_maze_edge_card(
    edge: dict[str, Any],
    fallback_edge: Any,
    pruned_reasons: dict[str, str],
    mt: dict[str, Any],
    ns_labels: dict[str, str],
    lang: str,
) -> str:
    eid = str(edge.get("edge_id") or "")
    status = str(edge.get("status") or "OPEN")
    desc = _loc(edge.get("description_i18n"), lang, str(edge.get("description") or eid))
    is_fb = bool(fallback_edge and eid == str(fallback_edge))
    status_text = ns_labels.get(status, status)
    go_gate = _loc(edge.get("go_gate_i18n"), lang, str(edge.get("go_gate") or ""))
    kill_gate = _loc(edge.get("kill_gate_i18n"), lang, str(edge.get("kill_gate") or ""))
    prune_reason = pruned_reasons.get(eid, "")

    fb_html = f'<span class="maze-fb-badge">{html.escape(mt["fallbackBadge"])}</span>' if is_fb else ""
    go_html = f'<div class="maze-gate"><strong>{html.escape(mt["goGate"])}:</strong> {html.escape(go_gate)}</div>' if go_gate else ""
    kill_html = f'<div class="maze-gate"><strong>{html.escape(mt["killGate"])}:</strong> {html.escape(kill_gate)}</div>' if kill_gate else ""
    prune_html = f'<div class="maze-prune-reason"><strong>{html.escape(mt["pruneReason"])}:</strong> {html.escape(prune_reason)}</div>' if (status == "PRUNED_DEAD_END" and prune_reason) else ""

    return f"""<div class="maze-edge-card edge-status-{html.escape(status)}" data-edge-id="{html.escape(eid)}" data-edge-status="{html.escape(status)}">
      <div class="maze-edge-top">
        <code class="maze-edge-id">{html.escape(eid)}</code>
        <div class="maze-edge-badges">
          {fb_html}
          <span class="maze-edge-status st-{html.escape(status.lower())}">{html.escape(status_text)} <code class="st-code">{html.escape(status)}</code></span>
        </div>
      </div>
      <p class="maze-edge-desc">{html.escape(desc)}</p>
      <div class="maze-edge-metrics">
        <span>{html.escape(mt["priority"])}: <strong>{html.escape(_fmt_num(edge.get("priority"), 4))}</strong></span>
        <span>{html.escape(mt["deltaSCal"])}: <strong>{html.escape(_fmt_num(edge.get("delta_s_cal", edge.get("expected_gain")), 4))}</strong></span>
        <span>{html.escape(mt["cost"])}: <strong>{html.escape(_fmt_num(edge.get("estimated_cost"), 2))}</strong></span>
        <span>{html.escape(mt["risk"])}: <strong>{html.escape(_fmt_num(edge.get("risk_penalty"), 2))}</strong></span>
      </div>
      {go_html}
      {kill_html}
      {prune_html}
    </div>"""


def _render_math_section(comp_id: str, math_list: list[dict[str, Any]], lang: str) -> str:
    mt = I18N[lang]["math"]
    cards_html = "".join(
        f"""<div class="math-card" data-math-id="{html.escape(str(m.get("id") or ""))}">
          <div class="math-card-title">{html.escape(_loc(m.get("concept"), lang, str(m.get("id") or "")))}</div>
          <div class="math-formula"><code>{html.escape(str(m.get("formula") or ""))}</code></div>
          <div class="math-row">
            <div class="math-lbl">{html.escape(mt["plainMeaning"])}</div>
            <p>{html.escape(_loc(m.get("plain_meaning"), lang, "—"))}</p>
          </div>
          <div class="math-row">
            <div class="math-lbl">{html.escape(mt["whyItMatters"])}</div>
            <p>{html.escape(_loc(m.get("why_it_matters"), lang, "—"))}</p>
          </div>
        </div>"""
        for m in math_list
    )
    return f"""<section class="math-panel" id="math-{html.escape(comp_id)}">
      <h4>{html.escape(mt["title"])}</h4>
      <div class="math-grid">{cards_html}</div>
    </section>"""


def _render_roadmap_panel(item: dict[str, Any], lang: str = "zh") -> str:
    t = I18N[lang]
    rm_t = t["roadmaps"]
    card_t = t["card"]
    wwh_t = t["wwh"]
    ctx_t = t["ctx"]

    rm = item["roadmap"]
    wwh_map = (rm.get("what_why_how_i18n") or {}).get(lang) or rm["what_why_how"]
    ctx_map = (rm.get("context_i18n") or {}).get(lang)
    if not isinstance(ctx_map, dict):
        req = rm["requirements_and_tools"]
        prob = rm["problem_meaning_and_scope"]
        ctx_map = {
            "meaning": prob["meaning"],
            "rules": req["rules"],
            "allowed_languages_tools": req["allowed_languages_tools"],
            "hard_limits": req["hard_limits"],
            "disallowed": req["disallowed"],
            "tested_content": prob["tested_content"],
            "subproblems_or_tracks": prob["subproblems_or_tracks"],
        }

    iid = html.escape(item["id"])
    name_str = _item_field(item, "name", lang)
    platform_str = _item_field(item, "platform", lang)
    prize_str = _item_field(item, "prize_or_grant", lang)
    deadline_str = _item_field(item, "deadline_bj", lang)
    st_label = html.escape(STATUS_LABELS[lang].get(item["status"], item["status"]))
    st_cls = _badge_class(item["status"])

    pub_rank = _item_field(item, "public_rank", lang)
    pub_score = _item_field(item, "public_score", lang)
    rank_html = (
        f'<span class="rm-chip">{html.escape(card_t["rank"])}: <strong>{html.escape(pub_rank)}</strong> · {html.escape(card_t["score"])}: <strong>{html.escape(pub_score or "—")}</strong></span>'
        if pub_rank
        else ""
    )

    math_list = rm.get("math_explainers") or _synthesize_math_fallback(item)
    math_map = {str(m.get("id") or ""): m for m in math_list}

    nodes = rm.get("nodes") or _synthesize_nodes_fallback(item)
    tried_nodes = sorted([n for n in nodes if bool(n.get("tried"))], key=lambda n: int(n.get("stage_order") or 0))
    untried_nodes = sorted([n for n in nodes if not bool(n.get("tried"))], key=lambda n: int(n.get("stage_order") or 0))

    tried_html = (
        "".join(_render_node_card(item["id"], n, math_map, lang) for n in tried_nodes)
        or f'<div class="rm-lane-empty">{html.escape(rm_t["noTried"])}</div>'
    )
    untried_html = (
        "".join(_render_node_card(item["id"], n, math_map, lang) for n in untried_nodes)
        or f'<div class="rm-lane-empty">{html.escape(rm_t["noUntried"])}</div>'
    )

    return f"""<article class="roadmap-panel" id="roadmap-{iid}" data-comp-id="{iid}">
      <div class="rm-header">
        <div>
          <div class="rm-title-row">
            <h3>{html.escape(name_str)}</h3>
            <span class="badge {st_cls}">{st_label}</span>
          </div>
          <div class="rm-meta">
            <span>{html.escape(rm_t["metaId"])}: <code>{iid}</code></span>
            <span>{html.escape(card_t["platform"])}: <strong>{html.escape(platform_str)}</strong></span>
            <span>{html.escape(card_t["pool"])}: <strong>{html.escape(prize_str)}</strong></span>
            <span>{html.escape(card_t["deadline"])}: <strong>{html.escape(deadline_str)}</strong></span>
            <span>{html.escape(rm_t["metaKb"])}: <code>{html.escape(str(item.get("kb_path") or ""))}</code></span>
            <span>{html.escape(rm_t["metaDirector"])}: <code>{html.escape(str(item.get("director_slug") or ""))}</code></span>
            {rank_html}
          </div>
        </div>
        <a href="#top" class="rm-top-link">{html.escape(rm_t["topShort"])}</a>
      </div>

      <div class="fishbone-wrap">
        {_render_fishbone_svg_clean(item, lang)}
        <div class="wwh-grid">
          <div class="wwh-box wwh-what">
            <div class="wwh-lbl">{html.escape(wwh_t["what"])}</div>
            <p>{html.escape(str(wwh_map.get("what") or ""))}</p>
          </div>
          <div class="wwh-box wwh-why">
            <div class="wwh-lbl">{html.escape(wwh_t["why"])}</div>
            <p>{html.escape(str(wwh_map.get("why") or ""))}</p>
          </div>
          <div class="wwh-box wwh-how">
            <div class="wwh-lbl">{html.escape(wwh_t["how"])}</div>
            <p>{html.escape(str(wwh_map.get("how") or ""))}</p>
          </div>
        </div>
      </div>

      <div class="rm-blocks">
        <section class="rm-block">
          <h4>{html.escape(ctx_t["ctx1Title"])}</h4>
          <div class="rm-sub-lbl">{html.escape(ctx_t["rules"])}</div>
          <ul>{_render_list(ctx_map.get("rules") or [])}</ul>
          <div class="rm-sub-lbl">{html.escape(ctx_t["tools"])}</div>
          <ul>{_render_list(ctx_map.get("allowed_languages_tools") or [])}</ul>
          <div class="rm-sub-lbl">{html.escape(ctx_t["hardLimits"])}</div>
          <ul>{_render_list(ctx_map.get("hard_limits") or [])}</ul>
          <div class="rm-sub-lbl">{html.escape(ctx_t["disallowed"])}</div>
          <ul>{_render_list(ctx_map.get("disallowed") or [])}</ul>
        </section>

        <section class="rm-block">
          <h4>{html.escape(ctx_t["ctx2Title"])}</h4>
          <p class="rm-lead">{html.escape(str(ctx_map.get("meaning") or ""))}</p>
          <div class="rm-sub-lbl">{html.escape(ctx_t["tested"])}</div>
          <ul>{_render_list(ctx_map.get("tested_content") or [])}</ul>
          <div class="rm-sub-lbl">{html.escape(ctx_t["tracks"])}</div>
          <ul>{_render_list(ctx_map.get("subproblems_or_tracks") or [])}</ul>
        </section>
      </div>

      <section class="rm-flow-section" id="flow-{iid}">
        <div class="rm-flow-toolbar">
          <div class="rm-flow-head">
            <h4>{html.escape(rm_t["roadmapFlowTitle"])}</h4>
            <div class="rm-legend">
              <span class="rm-leg-grp"><strong>{html.escape(rm_t["legendTriedGroup"])}:</strong>
                <span class="rm-leg-item"><i class="leg-dot st-active"></i>{html.escape(rm_t["legendTriedActive"])}</span>
                <span class="rm-leg-item"><i class="leg-dot st-verified_advance"></i>{html.escape(rm_t["legendTriedVerified"])}</span>
                <span class="rm-leg-item"><i class="leg-dot st-backtracked"></i>{html.escape(rm_t["legendTriedBacktracked"])}</span>
                <span class="rm-leg-item"><i class="leg-dot st-pruned_dead_end"></i>{html.escape(rm_t["legendTriedPruned"])}</span>
              </span>
              <span class="rm-leg-grp"><strong>{html.escape(rm_t["legendUntriedGroup"])}:</strong>
                <span class="rm-leg-item"><i class="leg-dot st-open"></i>{html.escape(rm_t["legendUntriedOpen"])}</span>
              </span>
            </div>
          </div>
          <button type="button" class="rm-toggle-all" data-comp-id="{iid}">{html.escape(rm_t["expandAll"])}</button>
        </div>

        <div class="rm-lanes">
          <div class="rm-lane rm-lane-tried">
            <div class="rm-lane-title">{html.escape(rm_t["triedLaneTitle"])} ({len(tried_nodes)})</div>
            <div class="rm-track">{tried_html}</div>
          </div>
          <div class="rm-lane rm-lane-untried">
            <div class="rm-lane-title">{html.escape(rm_t["untriedLaneTitle"])} ({len(untried_nodes)})</div>
            <div class="rm-track rm-track-dashed">{untried_html}</div>
          </div>
        </div>
      </section>

      {_render_maze_section(item, lang)}
      {_render_math_section(item["id"], math_list, lang)}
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
    status_labels_json = _safe_script_json(STATUS_LABELS)
    node_status_labels_json = _safe_script_json(NODE_STATUS_LABELS)
    i18n_json = _safe_script_json(I18N)
    updated_at = html.escape(data["updated_at"])
    active_items = [x for x in items if x.get("is_active_ai_competition")]
    zh = I18N["zh"]
    zh_flt = zh["filters"]
    zh_rm = zh["roadmaps"]
    roadmaps_html = "\n".join(_render_roadmap_panel(it, lang="zh") for it in active_items)
    count_init = zh_rm["countTpl"].format(v=len(active_items), t=len(active_items))

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="data:," />
  <title>{html.escape(zh["pageTitle"])}</title>
  <style>
    :root {{ --bg:#090d16; --card:#111827; --panel:#0d1424; --border:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --purple:#a78bfa; --danger:#f87171; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:0.88em; color:#e2e8f0; background:rgba(15,23,42,.85); padding:1px 5px; border-radius:4px; border:1px solid #1e293b; overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}
    header {{ padding:20px 28px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px; }}
    .hdr-right {{ display:flex; align-items:center; gap:14px; flex-wrap:wrap; }}
    h1 {{ margin:0; font-size:22px; overflow-wrap:anywhere; }}
    .sub {{ font-size:13px; color:var(--muted); margin-top:4px; overflow-wrap:anywhere; }}
    .lang-toggle {{ display:inline-flex; background:#0f172a; border:1px solid #334155; border-radius:999px; padding:3px; gap:2px; }}
    .lang-btn {{ border:none; background:transparent; color:var(--muted); font-size:12.5px; font-weight:600; padding:5px 12px; border-radius:999px; cursor:pointer; transition:all .15s ease; }}
    .lang-btn.active {{ background:var(--accent); color:#082f49; }}
    .wrap {{ max-width:1280px; margin:0 auto; padding:22px 20px 64px; }}
    .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr)); gap:14px; margin-bottom:22px; }}
    .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; min-width:0; max-width:100%; }}
    .kpi .num {{ font-size:28px; font-weight:700; color:var(--accent); }}
    .kpi .lbl {{ font-size:12px; color:var(--muted); letter-spacing:.03em; font-weight:600; }}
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
    .roadmap-panel {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:24px; display:flex; flex-direction:column; gap:16px; min-width:0; max-width:100%; }}
    .rm-header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:12px; min-width:0; max-width:100%; }}
    .rm-header > div {{ min-width:0; max-width:100%; }}
    .rm-title-row {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; min-width:0; }}
    .rm-title-row h3 {{ margin:0; font-size:18px; min-width:0; overflow-wrap:anywhere; }}
    .rm-meta {{ display:flex; gap:10px 14px; flex-wrap:wrap; font-size:12px; color:var(--muted); margin-top:6px; align-items:center; min-width:0; }}
    .rm-meta span {{ min-width:0; overflow-wrap:anywhere; }}
    .rm-chip {{ padding:2px 8px; border-radius:6px; background:rgba(56,189,248,.1); border:1px solid rgba(56,189,248,.3); color:var(--text); overflow-wrap:anywhere; max-width:100%; }}
    .rm-top-link {{ font-size:12px; padding:5px 10px; border-radius:6px; background:#0f172a; color:var(--muted); text-decoration:none; border:1px solid var(--border); white-space:nowrap; }}
    .rm-top-link:hover {{ color:var(--text); border-color:var(--accent); }}

    .fishbone-wrap {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .fishbone-svg {{ width:100%; max-width:100%; height:auto; display:block; max-height:220px; }}
    .wwh-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr)); gap:12px; }}
    .wwh-box {{ background:#111827; border:1px solid var(--border); border-radius:10px; padding:12px; min-width:0; max-width:100%; }}
    .wwh-what {{ border-left:3px solid var(--accent); }}
    .wwh-why {{ border-left:3px solid var(--purple); }}
    .wwh-how {{ border-left:3px solid var(--ok); }}
    .wwh-lbl {{ font-size:11px; font-weight:700; letter-spacing:.03em; color:var(--muted); margin-bottom:4px; }}
    .wwh-box p {{ margin:0; font-size:13px; color:#e2e8f0; overflow-wrap:anywhere; }}

    .rm-blocks {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr)); gap:14px; min-width:0; max-width:100%; }}
    .rm-block {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:14px; min-width:0; max-width:100%; }}
    .rm-block h4 {{ margin:0 0 10px; font-size:14px; color:var(--accent); border-bottom:1px solid #1e293b; padding-bottom:6px; overflow-wrap:anywhere; }}
    .rm-sub-lbl {{ font-size:11.5px; font-weight:700; color:var(--muted); margin:8px 0 4px; }}
    .rm-block ul {{ margin:0 0 6px; padding-left:18px; font-size:12.5px; color:#cbd5e1; }}
    .rm-block li {{ margin-bottom:3px; overflow-wrap:anywhere; }}
    .rm-lead {{ margin:0 0 8px; font-size:13px; color:#e2e8f0; overflow-wrap:anywhere; }}

    /* R2 Interactive Roadmap Flow & Nodes */
    .rm-flow-section {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:14px; min-width:0; max-width:100%; }}
    .rm-flow-toolbar {{ display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:12px; min-width:0; }}
    .rm-flow-head {{ display:flex; flex-direction:column; gap:8px; min-width:0; flex:1; }}
    .rm-flow-head h4 {{ margin:0; font-size:15px; color:var(--text); overflow-wrap:anywhere; }}
    .rm-legend {{ display:flex; flex-wrap:wrap; gap:8px 16px; font-size:11.5px; color:var(--muted); align-items:center; }}
    .rm-leg-grp {{ display:inline-flex; flex-wrap:wrap; gap:6px 10px; align-items:center; }}
    .rm-leg-item {{ display:inline-flex; align-items:center; gap:5px; }}
    .leg-dot {{ width:9px; height:9px; border-radius:50%; display:inline-block; flex-shrink:0; }}
    .leg-dot.st-active {{ background:var(--ok); }}
    .leg-dot.st-verified_advance {{ background:#22d3ee; }}
    .leg-dot.st-backtracked {{ background:var(--warn); }}
    .leg-dot.st-pruned_dead_end {{ background:var(--danger); }}
    .leg-dot.st-open {{ background:var(--accent); border:1px dashed #bae6fd; }}
    .rm-toggle-all {{ padding:6px 12px; border-radius:8px; border:1px solid #334155; background:#0f172a; color:var(--accent); font-size:12.5px; font-weight:600; cursor:pointer; white-space:nowrap; }}
    .rm-toggle-all:hover {{ background:#1e293b; border-color:var(--accent); }}

    .rm-lanes {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; min-width:0; }}
    .rm-lane {{ background:rgba(15,23,42,.55); border:1px solid #1e293b; border-radius:10px; padding:12px; display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .rm-lane-tried {{ border-top:3px solid var(--ok); }}
    .rm-lane-untried {{ border-top:3px dashed var(--accent); }}
    .rm-lane-title {{ font-size:12.5px; font-weight:700; color:#e2e8f0; overflow-wrap:anywhere; }}
    .rm-track {{ display:flex; flex-direction:column; gap:10px; position:relative; padding-left:14px; border-left:2px solid #334155; min-width:0; }}
    .rm-track-dashed {{ border-left-style:dashed; border-left-color:rgba(56,189,248,.45); }}
    .rm-lane-empty {{ font-size:12.5px; color:var(--muted); padding:8px 0; }}

    .rm-node {{ background:#111827; border:1px solid #26354d; border-radius:10px; position:relative; min-width:0; max-width:100%; transition:border-color .15s ease; }}
    .rm-node::before {{ content:""; position:absolute; left:-20px; top:18px; width:10px; height:10px; border-radius:50%; background:var(--muted); border:2px solid var(--panel); }}
    .rm-node.status-ACTIVE {{ border-color:rgba(52,211,153,.55); }}
    .rm-node.status-ACTIVE::before {{ background:var(--ok); }}
    .rm-node.status-VERIFIED_ADVANCE {{ border-color:rgba(34,211,238,.55); }}
    .rm-node.status-VERIFIED_ADVANCE::before {{ background:#22d3ee; }}
    .rm-node.status-TRIED_HOLD {{ border-color:rgba(167,139,250,.5); }}
    .rm-node.status-TRIED_HOLD::before {{ background:var(--purple); }}
    .rm-node.status-BACKTRACKED {{ border-color:rgba(251,191,36,.5); }}
    .rm-node.status-BACKTRACKED::before {{ background:var(--warn); }}
    .rm-node.status-PRUNED_DEAD_END, .rm-node.status-SATURATED, .rm-node.status-PROVED_IMPOSSIBLE {{ border-color:rgba(248,113,113,.45); }}
    .rm-node.status-PRUNED_DEAD_END::before, .rm-node.status-SATURATED::before, .rm-node.status-PROVED_IMPOSSIBLE::before {{ background:var(--danger); }}
    .rm-node.status-OPEN {{ border-style:dashed; border-color:rgba(56,189,248,.48); }}
    .rm-node.status-OPEN::before {{ background:var(--accent); }}

    .rm-node-toggle {{ width:100%; text-align:left; background:transparent; border:none; color:inherit; padding:12px; cursor:pointer; display:flex; flex-direction:column; gap:6px; min-width:0; font:inherit; }}
    .rm-node-toggle:hover {{ background:rgba(30,41,59,.45); border-radius:9px; }}
    .rm-node-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; width:100%; min-width:0; }}
    .rm-node-badges {{ display:flex; gap:6px; flex-wrap:wrap; align-items:center; min-width:0; }}
    .rm-stage-badge {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:6px; background:#0f172a; color:#cbd5e1; border:1px solid #334155; }}
    .rm-tried-badge {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; }}
    .rm-tried-badge.tried-true {{ background:rgba(167,139,250,.15); color:#c4b5fd; border:1px solid rgba(167,139,250,.35); }}
    .rm-tried-badge.tried-false {{ background:rgba(56,189,248,.12); color:#7dd3fc; border:1px dashed rgba(56,189,248,.45); }}
    .rm-node-status {{ font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; }}
    .st-active {{ background:rgba(52,211,153,.15); color:var(--ok); border:1px solid rgba(52,211,153,.35); }}
    .st-verified_advance {{ background:rgba(34,211,238,.15); color:#22d3ee; border:1px solid rgba(34,211,238,.35); }}
    .st-tried_hold {{ background:rgba(167,139,250,.15); color:var(--purple); border:1px solid rgba(167,139,250,.35); }}
    .st-open {{ background:rgba(56,189,248,.14); color:var(--accent); border:1px solid rgba(56,189,248,.35); }}
    .st-backtracked {{ background:rgba(251,191,36,.15); color:var(--warn); border:1px solid rgba(251,191,36,.35); }}
    .st-pruned_dead_end, .st-saturated, .st-proved_impossible {{ background:rgba(248,113,113,.15); color:var(--danger); border:1px solid rgba(248,113,113,.35); }}
    .rm-node-action {{ font-size:11.5px; color:var(--accent); font-weight:600; white-space:nowrap; }}
    .rm-node-title {{ font-size:13.5px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .rm-node-summary {{ font-size:12.5px; color:#cbd5e1; overflow-wrap:anywhere; }}

    .rm-node-body {{ border-top:1px solid #1e293b; padding:12px; display:flex; flex-direction:column; gap:10px; min-width:0; }}
    .rm-node-body[hidden] {{ display:none; }}
    .rm-node-details {{ margin:0; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; min-width:0; }}
    .rm-detail-item {{ background:#0b1220; border:1px solid #1e293b; border-radius:8px; padding:9px 10px; min-width:0; max-width:100%; }}
    .rm-detail-item dt {{ font-size:11px; font-weight:700; color:var(--accent); margin-bottom:4px; overflow-wrap:anywhere; }}
    .rm-detail-item dd {{ margin:0; font-size:12.5px; color:#e2e8f0; overflow-wrap:anywhere; word-break:break-word; }}
    .rm-linked-math {{ display:flex; flex-direction:column; gap:6px; min-width:0; }}
    .rm-math-chips {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr)); gap:8px; }}
    .rm-math-chip {{ background:rgba(56,189,248,.07); border:1px solid rgba(56,189,248,.25); border-radius:8px; padding:8px 10px; min-width:0; }}
    .rm-math-chip-head {{ display:flex; flex-direction:column; gap:4px; font-size:12px; margin-bottom:4px; }}
    .rm-math-chip-head code {{ font-size:11px; color:#7dd3fc; white-space:normal; }}
    .rm-math-chip p {{ margin:0; font-size:12px; color:#cbd5e1; overflow-wrap:anywhere; }}

    /* R3 Fastest-Maze View */
    .maze-panel {{ background:#0b1220; border:1px solid #26354d; border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:14px; min-width:0; max-width:100%; }}
    .maze-head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; border-bottom:1px solid #1e293b; padding-bottom:10px; }}
    .maze-head h4 {{ margin:0; font-size:15px; color:#34d399; overflow-wrap:anywhere; }}
    .maze-head-meta {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:12px; }}
    .maze-mode-pill {{ font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; background:rgba(167,139,250,.14); color:#c4b5fd; border:1px solid rgba(167,139,250,.35); }}

    .maze-pipeline {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; min-width:0; }}
    .maze-step {{ background:#111827; border:1px solid #1e293b; border-radius:9px; padding:10px; min-width:0; display:flex; flex-direction:column; gap:5px; }}
    .maze-step.is-done {{ border-left:3px solid var(--accent); }}
    .maze-step.is-active {{ border-left:3px solid var(--ok); background:rgba(52,211,153,.06); }}
    .maze-step.is-calibrated {{ border-left:3px solid var(--purple); }}
    .maze-step-title {{ font-size:12px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .maze-step-sub {{ font-size:11.5px; color:var(--muted); overflow-wrap:anywhere; }}
    .maze-outcomes {{ display:flex; flex-wrap:wrap; gap:5px; }}
    .maze-out-pill {{ font-size:10.5px; padding:2px 7px; border-radius:6px; background:#0f172a; color:var(--muted); border:1px solid #334155; }}
    .maze-out-pill.out-active {{ background:rgba(52,211,153,.15); color:var(--ok); border-color:rgba(52,211,153,.4); font-weight:700; }}
    .maze-out-pill.out-warn {{ background:rgba(251,191,36,.15); color:var(--warn); border-color:rgba(251,191,36,.4); font-weight:700; }}
    .maze-out-pill.out-alert {{ background:rgba(248,113,113,.2); color:#fca5a5; border-color:var(--danger); font-weight:700; }}

    .maze-action-banner {{ background:rgba(56,189,248,.09); border:1px solid rgba(56,189,248,.35); border-radius:10px; padding:12px 14px; display:flex; flex-direction:column; gap:6px; min-width:0; }}
    .maze-action-banner.is-reopen {{ background:rgba(248,113,113,.1); border-color:rgba(248,113,113,.5); }}
    .maze-action-lbl {{ font-size:11.5px; font-weight:700; color:var(--accent); }}
    .maze-action-banner.is-reopen .maze-action-lbl {{ color:#fca5a5; }}
    .maze-action-text {{ margin:0; font-size:13.5px; font-weight:600; color:var(--text); overflow-wrap:anywhere; }}
    .maze-reopen-alert {{ font-size:12px; font-weight:700; color:#fca5a5; background:rgba(248,113,113,.14); border:1px solid rgba(248,113,113,.35); padding:6px 9px; border-radius:6px; overflow-wrap:anywhere; }}
    .maze-advisory {{ font-size:12px; color:#fde68a; background:rgba(251,191,36,.1); border:1px solid rgba(251,191,36,.3); padding:6px 9px; border-radius:6px; overflow-wrap:anywhere; }}

    .maze-telemetry {{ display:flex; flex-wrap:wrap; gap:10px 18px; background:#111827; border:1px solid #1e293b; border-radius:9px; padding:10px 12px; font-size:12px; min-width:0; }}
    .maze-tel-item {{ display:flex; align-items:center; gap:6px; flex-wrap:wrap; min-width:0; max-width:100%; }}
    .maze-k {{ color:var(--muted); font-weight:600; }}
    .streak-warn strong {{ color:var(--warn); }}
    .streak-alert strong {{ color:var(--danger); }}

    .maze-edges-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr)); gap:10px; min-width:0; }}
    .maze-edge-card {{ background:#111827; border:1px solid #1e293b; border-radius:9px; padding:11px; display:flex; flex-direction:column; gap:7px; min-width:0; max-width:100%; }}
    .maze-edge-card.edge-status-ACTIVE {{ border-color:rgba(52,211,153,.55); }}
    .maze-edge-card.edge-status-OPEN {{ border-style:dashed; border-color:rgba(56,189,248,.45); }}
    .maze-edge-card.edge-status-PRUNED_DEAD_END {{ border-color:rgba(248,113,113,.38); opacity:.92; }}
    .maze-edge-card.edge-status-BACKTRACKED {{ border-color:rgba(251,191,36,.45); }}
    .maze-edge-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap; min-width:0; }}
    .maze-edge-id {{ font-size:11.5px; color:#7dd3fc; }}
    .maze-edge-badges {{ display:flex; gap:5px; align-items:center; flex-wrap:wrap; }}
    .maze-fb-badge {{ font-size:10px; font-weight:700; padding:2px 6px; border-radius:6px; background:rgba(251,191,36,.15); color:var(--warn); border:1px solid rgba(251,191,36,.38); }}
    .maze-edge-status {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; display:inline-flex; align-items:center; gap:4px; flex-wrap:wrap; }}
    .maze-edge-status .st-code {{ font-size:9.5px; padding:0 4px; background:rgba(9,13,22,.6); border:none; color:inherit; }}
    .maze-edge-desc {{ margin:0; font-size:12.5px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .maze-edge-metrics {{ display:flex; flex-wrap:wrap; gap:6px 12px; font-size:11.5px; color:var(--muted); }}
    .maze-edge-metrics strong {{ color:var(--text); }}
    .maze-gate {{ font-size:11.5px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .maze-prune-reason {{ font-size:11.5px; color:#fca5a5; background:rgba(248,113,113,.09); border-radius:6px; padding:5px 8px; overflow-wrap:anywhere; }}

    .maze-calib-block {{ display:flex; flex-direction:column; gap:8px; min-width:0; }}
    .maze-disc-row {{ background:#111827; border:1px solid #1e293b; border-radius:8px; padding:10px; font-size:12px; display:flex; flex-direction:column; gap:4px; min-width:0; }}
    .maze-disc-head {{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; }}
    .disc-delta {{ color:var(--warn); font-weight:700; }}
    .maze-disc-nums {{ display:flex; gap:14px; flex-wrap:wrap; color:#cbd5e1; }}
    .maze-empty-disc {{ font-size:12px; color:var(--muted); }}
    .maze-calib-row {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:12px; }}
    .calib-pill {{ background:#111827; border:1px solid #334155; border-radius:6px; padding:3px 8px; overflow-wrap:anywhere; }}
    .maze-legend {{ background:#111827; border:1px solid #1e293b; border-radius:8px; padding:8px 12px; font-size:12px; color:#cbd5e1; }}
    .maze-legend summary {{ cursor:pointer; font-weight:600; color:var(--accent); }}
    .maze-legend ul {{ margin:8px 0 2px; padding-left:18px; }}
    .maze-legend li {{ margin-bottom:4px; overflow-wrap:anywhere; }}

    /* R4 Plain-Language Math Section */
    .math-panel {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .math-panel h4 {{ margin:0; font-size:15px; color:var(--purple); overflow-wrap:anywhere; }}
    .math-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr)); gap:12px; min-width:0; }}
    .math-card {{ background:#111827; border:1px solid #1e293b; border-radius:10px; padding:12px; display:flex; flex-direction:column; gap:8px; min-width:0; max-width:100%; }}
    .math-card-title {{ font-size:13.5px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .math-formula code {{ display:block; padding:6px 8px; font-size:11.5px; color:#7dd3fc; white-space:normal; word-break:break-word; }}
    .math-row {{ display:flex; flex-direction:column; gap:2px; }}
    .math-lbl {{ font-size:11px; font-weight:700; color:var(--ok); }}
    .math-row p {{ margin:0; font-size:12.5px; color:#cbd5e1; overflow-wrap:anywhere; }}

    .muted {{ color:var(--muted); }}

    @media (max-width:760px) {{
      .rm-lanes {{ grid-template-columns:1fr; }}
      .rm-node-details {{ grid-template-columns:1fr; }}
      .maze-pipeline {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
    }}
    @media (max-width:560px) {{
      header {{ padding:16px 14px; }}
      .wrap {{ padding:14px 12px 48px; }}
      .roadmap-panel {{ padding:12px; }}
      .rm-block, .rm-flow-section, .maze-panel, .math-panel {{ padding:12px; }}
      .maze-pipeline {{ grid-template-columns:1fr; }}
    }}
  </style>
</head>
<body id="top">
  <header>
    <div>
      <h1 id="hdr-title">{html.escape(zh["headerTitle"])}</h1>
      <div class="sub" id="hdr-sub">{html.escape(zh["headerSub"])}</div>
    </div>
    <div class="hdr-right">
      <div class="sub"><span id="hdr-sync-lbl">{html.escape(zh["lastSync"])}</span>: {updated_at}</div>
      <div class="lang-toggle" id="lang-toggle" role="group" aria-label="Language toggle">
        <button type="button" class="lang-btn active" data-lang="zh" aria-pressed="true">中文</button>
        <button type="button" class="lang-btn" data-lang="en" aria-pressed="false">EN</button>
      </div>
    </div>
  </header>
  <div class="wrap">
    <div class="kpis" id="kpis"></div>
    <div class="controls" id="controls">
      <button type="button" class="pill active" data-filter="all">{html.escape(zh_flt["all"])} ({len(items)})</button>
      <button type="button" class="pill" data-filter="active_roadmap">{html.escape(zh_flt["active_roadmap"])} ({len(active_items)})</button>
      <button type="button" class="pill" data-filter="submitted">{html.escape(zh_flt["submitted"])}</button>
      <button type="button" class="pill" data-filter="registered">{html.escape(zh_flt["registered"])}</button>
      <button type="button" class="pill" data-filter="ranked">{html.escape(zh_flt["ranked"])}</button>
      <button type="button" class="pill" data-filter="grant">{html.escape(zh_flt["grant"])}</button>
      <button type="button" class="pill" data-filter="platform">{html.escape(zh_flt["platform"])}</button>
      <input type="search" id="search" placeholder="{html.escape(zh["searchPlaceholder"])}" />
    </div>
    <div class="grid" id="grid"></div>

    <section id="roadmaps" class="roadmaps-section">
      <div class="rm-sec-head">
        <div>
          <h2 id="rm-sec-title">{html.escape(zh_rm["sectionTitle"])}</h2>
          <div class="sub" id="rm-sec-sub">{html.escape(zh_rm["sectionSub"])}</div>
          <div class="sub" id="roadmaps-count">{html.escape(count_init)}</div>
        </div>
        <a href="#top" class="rm-top-link" id="rm-back-top">{html.escape(zh_rm["backTop"])}</a>
      </div>
      <div id="roadmaps-empty" class="rm-empty">{html.escape(zh_rm["empty"])}</div>
      <div id="roadmaps-list">
        {roadmaps_html}
      </div>
    </section>
  </div>
  <script>
    const ITEMS = {items_json};
    const STATUS_LABELS = {status_labels_json};
    const NODE_STATUS_LABELS = {node_status_labels_json};
    const I18N = {i18n_json};

    let currentLang = "zh";
    let renderedRoadmapsLang = "zh";
    let activeFilter = "all";
    const expandedNodes = new Set();

    function esc(s) {{
      return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    }}

    function loc(val, lang, fallback = "") {{
      if (val && typeof val === "object" && !Array.isArray(val)) {{
        const chosen = val[lang] || (lang === "zh" ? val.en : val.zh) || val.zh || val.en;
        return (chosen !== undefined && chosen !== null && chosen !== "") ? String(chosen) : fallback;
      }}
      return (val !== undefined && val !== null && val !== "") ? String(val) : fallback;
    }}

    function itemField(it, field, lang) {{
      if (it.i18n && it.i18n[lang] && it.i18n[lang][field]) {{
        return String(it.i18n[lang][field]);
      }}
      return String(it[field] ?? "");
    }}

    function fmtNum(val, digits = 4) {{
      if (val === null || val === undefined || val === "") return "—";
      if (typeof val === "number") {{
        return Number.isInteger(val) ? String(val) : val.toFixed(digits).replace(/\\.?0+$/, "");
      }}
      return String(val);
    }}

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
        const parts = [
          it.id, it.name, it.project, it.notes, it.platform, it.prize_or_grant,
          it.kb_slug || "", it.director_slug || "",
          it.i18n && it.i18n.zh ? (it.i18n.zh.name + " " + it.i18n.zh.project + " " + it.i18n.zh.notes + " " + it.i18n.zh.platform) : "",
          it.i18n && it.i18n.en ? (it.i18n.en.name + " " + it.i18n.en.project + " " + it.i18n.en.notes + " " + it.i18n.en.platform) : "",
        ];
        if (!parts.join(" ").toLowerCase().includes(q)) return false;
      }}
      return true;
    }}

    function renderChrome() {{
      const t = I18N[currentLang];
      const activeTotal = ITEMS.filter(x => x.is_active_ai_competition).length;
      document.documentElement.lang = currentLang === "zh" ? "zh-CN" : "en";
      document.title = t.pageTitle;
      document.getElementById("hdr-title").textContent = t.headerTitle;
      document.getElementById("hdr-sub").textContent = t.headerSub;
      document.getElementById("hdr-sync-lbl").textContent = t.lastSync;

      document.querySelectorAll("#lang-toggle .lang-btn").forEach(btn => {{
        const isOn = btn.dataset.lang === currentLang;
        btn.classList.toggle("active", isOn);
        btn.setAttribute("aria-pressed", isOn ? "true" : "false");
      }});

      const flt = t.filters;
      const pillText = {{
        all: `${{flt.all}} (${{ITEMS.length}})`,
        active_roadmap: `${{flt.active_roadmap}} (${{activeTotal}})`,
        submitted: flt.submitted,
        registered: flt.registered,
        ranked: flt.ranked,
        grant: flt.grant,
        platform: flt.platform,
      }};
      document.querySelectorAll(".pill").forEach(btn => {{
        const key = btn.dataset.filter;
        if (pillText[key]) btn.textContent = pillText[key];
      }});

      document.getElementById("search").placeholder = t.searchPlaceholder;
      document.getElementById("rm-sec-title").textContent = t.roadmaps.sectionTitle;
      document.getElementById("rm-sec-sub").textContent = t.roadmaps.sectionSub;
      document.getElementById("rm-back-top").textContent = t.roadmaps.backTop;
      document.getElementById("roadmaps-empty").textContent = t.roadmaps.empty;
    }}

    function renderKpis() {{
      const kt = I18N[currentLang].kpi;
      const sub = ITEMS.filter(x => x.status.startsWith("SUBMITTED")).length;
      const reg = ITEMS.filter(x => isActiveNonSubmitted(x.status)).length;
      const gr = ITEMS.filter(x => x.status === "APPLIED_ROLLING").length;
      const avg = Math.round(ITEMS.reduce((a, b) => a + b.progress_pct, 0) / ITEMS.length);
      document.getElementById("kpis").innerHTML = [
        [kt.submitted, sub, kt.submittedDesc],
        [kt.registered, reg, kt.registeredDesc],
        [kt.grants, gr, kt.grantsDesc],
        [kt.readiness, avg + "%", kt.readinessDesc],
      ].map(([l, n, d]) => `<div class="kpi"><div class="lbl">${{esc(l)}}</div><div class="num">${{esc(n)}}</div><div class="sub">${{esc(d)}}</div></div>`).join("");
    }}

    function renderGrid() {{
      const t = I18N[currentLang];
      const ct = t.card;
      const labels = STATUS_LABELS[currentLang];
      const q = document.getElementById("search").value.trim().toLowerCase();
      const filtered = ITEMS.filter(it => matchesItem(it, activeFilter, q));
      document.getElementById("grid").innerHTML = filtered.map(it => {{
        const name = itemField(it, "name", currentLang);
        const platform = itemField(it, "platform", currentLang);
        const prize = itemField(it, "prize_or_grant", currentLang);
        const deadline = itemField(it, "deadline_bj", currentLang);
        const notes = itemField(it, "notes", currentLang);
        const pubRank = itemField(it, "public_rank", currentLang);
        const pubScore = itemField(it, "public_score", currentLang);
        const btns = [
          it.is_active_ai_competition ? `<a href="#roadmap-${{esc(it.id)}}" class="roadmap-jump" data-jump="${{esc(it.id)}}">${{esc(ct.roadmapJump)}}</a>` : "",
          it.repo_url ? `<a href="${{esc(it.repo_url)}}" target="_blank" rel="noopener">${{esc(ct.repo)}}</a>` : "",
          it.demo_url ? `<a href="${{esc(it.demo_url)}}" target="_blank" rel="noopener">${{esc(ct.demo)}}</a>` : "",
          it.video_url ? `<a href="${{esc(it.video_url)}}" target="_blank" rel="noopener">${{esc(ct.video)}}</a>` : "",
          it.submission_url ? `<a href="${{esc(it.submission_url)}}" target="_blank" rel="noopener">${{esc(ct.portal)}}</a>` : "",
        ].filter(Boolean).join("");
        const rankRow = pubRank
          ? `<div class="rank-row"><span>${{esc(ct.rank)}}: <span class="rank-val">${{esc(pubRank)}}</span> · ${{esc(ct.score)}}: <span class="score-val">${{esc(pubScore || "—")}}</span></span>${{it.rank_updated_at ? `<span class="rank-ts">${{esc(it.rank_updated_at)}}</span>` : ""}}</div>`
          : "";
        return `<article class="card">
          <div class="card-top"><h3>${{esc(name)}}</h3><span class="badge ${{badgeClass(it.status)}}">${{esc(labels[it.status] || it.status)}}</span></div>
          <div class="meta"><span>${{esc(ct.platform)}}: <strong>${{esc(platform)}}</strong></span><span>${{esc(ct.pool)}}: <strong>${{esc(prize)}}</strong></span><span>${{esc(ct.deadline)}}: <strong>${{esc(deadline)}}</strong></span></div>
          ${{rankRow}}
          <div class="bar"><span style="width:${{it.progress_pct}}%"></span></div>
          <p class="notes">${{esc(notes)}}</p>
          <div class="links">${{btns}}</div>
        </article>`;
      }}).join("");
    }}

    function synthNodesFallback(it) {{
      const rm = it.roadmap;
      const hyp = rm.hypothesis_a;
      const fb = rm.fallback_plan;
      const maze = rm.maze_state;
      const recs = (rm.discrepancy_feedback && rm.discrepancy_feedback.records) || [];
      const rec0 = recs[0] || {{}};
      const f0 = (rm.frontier_approaches && rm.frontier_approaches[0]) || {{}};
      const nodes = [
        {{
          id: hyp.id, edge_id: hyp.id, stage_order: 1, tried: true, status: "ACTIVE",
          title: {{ zh: hyp.title, en: hyp.title }},
          short_summary: {{ zh: hyp.what, en: hyp.what }},
          details: {{
            problem_analysis: {{ zh: hyp.why, en: hyp.why }},
            approach_route: {{ zh: hyp.how, en: hyp.how }},
            difficulties_bottlenecks: {{ zh: rec0.root_cause || hyp.kill_gate, en: rec0.root_cause || hyp.kill_gate }},
            theoretical_bounds: {{ zh: f0.theoretical_limit || hyp.expected_gain, en: f0.theoretical_limit || hyp.expected_gain }},
            results: {{ zh: rec0.actual || hyp.go_gate, en: rec0.actual || hyp.go_gate }},
            reasons: {{ zh: (rm.discrepancy_feedback && rm.discrepancy_feedback.optimization_incorporation) || hyp.why, en: (rm.discrepancy_feedback && rm.discrepancy_feedback.optimization_incorporation) || hyp.why }},
          }},
          formula_refs: f0.formula ? ["math_0"] : [],
        }},
        {{
          id: fb.id, edge_id: fb.id, stage_order: 2, tried: false, status: "OPEN",
          title: {{ zh: fb.id, en: fb.id }},
          short_summary: {{ zh: fb.what, en: fb.what }},
          details: {{
            problem_analysis: {{ zh: fb.trigger, en: fb.trigger }},
            approach_route: {{ zh: fb.how, en: fb.how }},
            difficulties_bottlenecks: {{ zh: fb.trigger, en: fb.trigger }},
            theoretical_bounds: {{ zh: f0.theoretical_limit || fb.why, en: f0.theoretical_limit || fb.why }},
            results: {{ zh: "待触发（未尝试）：" + fb.trigger, en: "Queued (untried): " + fb.trigger }},
            reasons: {{ zh: fb.why, en: fb.why }},
          }},
          formula_refs: [],
        }},
      ];
      (maze.pruned_dead_ends || []).forEach((d, idx) => {{
        const did = (d && typeof d === "object") ? String(d.edge_id || ("PRUNED_" + idx)) : String(d);
        nodes.push({{
          id: did, edge_id: did, stage_order: idx + 3, tried: true, status: "PRUNED_DEAD_END",
          title: {{ zh: did, en: did }},
          short_summary: {{ zh: "已剪枝的失效路径", en: "Pruned dead-end branch" }},
          details: {{
            problem_analysis: {{ zh: rec0.root_cause || did, en: rec0.root_cause || did }},
            approach_route: {{ zh: did, en: did }},
            difficulties_bottlenecks: {{ zh: rec0.root_cause || "未能突破瓶颈", en: rec0.root_cause || "Failed gate" }},
            theoretical_bounds: {{ zh: f0.theoretical_limit || "受限于问题边界", en: f0.theoretical_limit || "Bounded" }},
            results: {{ zh: rec0.actual || "已剪枝淘汰", en: rec0.actual || "Pruned" }},
            reasons: {{ zh: rec0.model_or_policy_update || "触发剪枝", en: rec0.model_or_policy_update || "Pruned" }},
          }},
          formula_refs: [],
        }});
      }});
      return nodes;
    }}

    function synthMathFallback(it) {{
      return (it.roadmap.frontier_approaches || []).map((f, idx) => ({{
        id: "math_" + idx,
        concept: {{ zh: f.name || ("Formula " + (idx + 1)), en: f.name || ("Formula " + (idx + 1)) }},
        formula: f.formula || "",
        plain_meaning: {{ zh: f.theoretical_limit || "", en: f.theoretical_limit || "" }},
        why_it_matters: {{ zh: f.source || "", en: f.source || "" }},
      }}));
    }}

    function synthEdgesFallback(it) {{
      const rm = it.roadmap;
      const maze = rm.maze_state;
      const hyp = rm.hypothesis_a;
      const fb = rm.fallback_plan;
      const edges = [{{
        edge_id: maze.active_branch || hyp.id,
        description_i18n: {{ zh: hyp.title, en: hyp.title }},
        status: "ACTIVE", expected_gain: 1.0, estimated_cost: 1.0, risk_penalty: 0.0,
        delta_s_cal: 1.0, priority: 1.0, go_gate: hyp.go_gate || "", kill_gate: hyp.kill_gate || "",
      }}];
      if (maze.fallback_branch) {{
        edges.push({{
          edge_id: maze.fallback_branch,
          description_i18n: {{ zh: fb.what, en: fb.what }},
          status: "OPEN", expected_gain: 0.7, estimated_cost: 1.5, risk_penalty: 0.15,
          delta_s_cal: 0.7, priority: 0.4, go_gate: fb.trigger || "", kill_gate: "",
        }});
      }}
      (maze.pruned_dead_ends || []).forEach(d => {{
        const did = (d && typeof d === "object") ? String(d.edge_id || "") : String(d);
        edges.push({{
          edge_id: did, description_i18n: {{ zh: did, en: did }},
          status: "PRUNED_DEAD_END", expected_gain: 0.0, estimated_cost: 1.0, risk_penalty: 1.0,
          delta_s_cal: 0.0, priority: -1.0, go_gate: "", kill_gate: "",
        }});
      }});
      return edges;
    }}

    function renderFishboneSvg(it, lang) {{
      const rm = it.roadmap;
      const maze = rm.maze_state;
      const svgT = I18N[lang].svg;
      const hypId = esc(String(maze.active_edge_id || maze.active_branch || rm.hypothesis_a.id).slice(0, 28));
      const fbId = esc(String(maze.fallback_edge_id || maze.fallback_branch || rm.fallback_plan.id).slice(0, 28));
      const nodeId = esc(String(maze.current_node || "—").slice(0, 26));
      const iid = esc(it.id);
      const compName = esc(itemField(it, "name", lang));
      return `<svg class="fishbone-svg is-dyn" viewBox="0 0 840 210" role="img" aria-label="${{esc(svgT.ariaPrefix)}}${{compName}}">
        <defs>
          <linearGradient id="spine-${{iid}}" gradientUnits="userSpaceOnUse" x1="36" y1="105" x2="770" y2="105">
            <stop offset="0%" stop-color="#38bdf8"/>
            <stop offset="50%" stop-color="#a78bfa"/>
            <stop offset="100%" stop-color="#34d399"/>
          </linearGradient>
        </defs>
        <line x1="36" y1="105" x2="770" y2="105" stroke="url(#spine-${{iid}})" stroke-width="4" stroke-linecap="round"/>
        <polygon points="770,97 790,105 770,113" fill="#34d399"/>
        <rect x="14" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
        <text x="56" y="109" text-anchor="middle" fill="#38bdf8" font-size="11.5" font-weight="700">${{esc(svgT.what)}}</text>
        <rect x="328" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#a78bfa" stroke-width="1.5"/>
        <text x="370" y="109" text-anchor="middle" fill="#a78bfa" font-size="11.5" font-weight="700">${{esc(svgT.why)}}</text>
        <rect x="642" y="88" width="84" height="34" rx="8" fill="#0f172a" stroke="#34d399" stroke-width="1.5"/>
        <text x="684" y="109" text-anchor="middle" fill="#34d399" font-size="11.5" font-weight="700">${{esc(svgT.how)}}</text>
        <text x="800" y="101" fill="#34d399" font-size="10" font-weight="700">${{esc(svgT.target)}}</text>
        <text x="800" y="114" fill="#cbd5e1" font-size="9">${{esc(svgT.goal)}}</text>
        <line x1="150" y1="36" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
        <rect x="92" y="12" width="166" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="175" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">${{esc(svgT.b1)}}</text>
        <line x1="390" y1="36" x2="450" y2="105" stroke="#a78bfa" stroke-width="2"/>
        <rect x="320" y="12" width="174" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="407" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">${{esc(svgT.b2)}}</text>
        <line x1="610" y1="36" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
        <rect x="524" y="12" width="196" height="28" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="622" y="30" text-anchor="middle" fill="#e2e8f0" font-size="10.5" font-weight="600">${{esc(svgT.b3)}}</text>
        <line x1="150" y1="172" x2="210" y2="105" stroke="#38bdf8" stroke-width="2"/>
        <rect x="78" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="180" y="184" text-anchor="middle" fill="#38bdf8" font-size="10.5" font-weight="600">${{esc(svgT.b4)}}</text>
        <text x="180" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">${{hypId}}</text>
        <line x1="390" y1="172" x2="450" y2="105" stroke="#fbbf24" stroke-width="2"/>
        <rect x="304" y="170" width="204" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="406" y="184" text-anchor="middle" fill="#fbbf24" font-size="10.5" font-weight="600">${{esc(svgT.b5)}}</text>
        <text x="406" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">${{fbId}}</text>
        <line x1="610" y1="172" x2="670" y2="105" stroke="#34d399" stroke-width="2"/>
        <rect x="526" y="170" width="212" height="32" rx="6" fill="#0f172a" stroke="#334155"/>
        <text x="632" y="184" text-anchor="middle" fill="#34d399" font-size="10.5" font-weight="600">${{esc(svgT.b6)}}</text>
        <text x="632" y="197" text-anchor="middle" fill="#94a3b8" font-size="8.5">${{esc(svgT.nodePrefix)}}${{nodeId}}</text>
      </svg>`;
    }}

    function renderNodeCard(compId, node, mathMap, lang) {{
      const t = I18N[lang];
      const rmT = t.roadmaps;
      const detT = t.details;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const nid = String(node.id);
      const status = String(node.status || "OPEN");
      const triedBool = Boolean(node.tried);
      const triedStr = triedBool ? "true" : "false";
      const triedLbl = triedBool ? rmT.triedBadge : rmT.untriedBadge;
      const statusLbl = nsLabels[status] || status;
      const title = loc(node.title, lang, nid);
      const summary = loc(node.short_summary, lang, "");
      const stage = node.stage_order || 1;
      const bodyId = `node-body-${{compId}}-${{nid}}`;
      const isExp = expandedNodes.has(`${{compId}}::${{nid}}`);
      const actText = isExp ? (rmT.collapseNode + " −") : (rmT.expandNode + " +");

      const details = node.details || {{}};
      const fields = [
        ["problem_analysis", detT.problem_analysis],
        ["approach_route", detT.approach_route],
        ["difficulties_bottlenecks", detT.difficulties_bottlenecks],
        ["theoretical_bounds", detT.theoretical_bounds],
        ["results", detT.results],
        ["reasons", detT.reasons],
      ];
      const detailsHtml = fields.map(([k, lbl]) => `
        <div class="rm-detail-item">
          <dt>${{esc(lbl)}}</dt>
          <dd>${{esc(loc(details[k], lang, "—"))}}</dd>
        </div>`).join("");

      const refs = (node.formula_refs || []).map(String).filter(r => Boolean(mathMap[r]));
      const mathHtml = refs.length ? `
        <div class="rm-linked-math">
          <div class="rm-sub-lbl">${{esc(detT.linkedMath)}}</div>
          <div class="rm-math-chips">${{refs.map(r => `
            <div class="rm-math-chip">
              <div class="rm-math-chip-head">
                <strong>${{esc(loc(mathMap[r].concept, lang, r))}}</strong>
                <code>${{esc(String(mathMap[r].formula || ""))}}</code>
              </div>
              <p>${{esc(loc(mathMap[r].plain_meaning, lang, ""))}}</p>
            </div>`).join("")}}
          </div>
        </div>` : "";

      return `<div class="rm-node status-${{esc(status)}} tried-${{triedStr}}" data-node-id="${{esc(nid)}}" data-status="${{esc(status)}}">
        <button type="button" class="rm-node-toggle" aria-expanded="${{isExp ? "true" : "false"}}" aria-controls="${{esc(bodyId)}}" data-comp-id="${{esc(compId)}}" data-node-id="${{esc(nid)}}">
          <span class="rm-node-head">
            <span class="rm-node-badges">
              <span class="rm-stage-badge">${{esc(rmT.stagePrefix)}} ${{esc(stage)}}</span>
              <span class="rm-tried-badge tried-${{triedStr}}">${{esc(triedLbl)}}</span>
              <span class="rm-node-status st-${{esc(status.toLowerCase())}}">${{esc(statusLbl)}}</span>
            </span>
            <span class="rm-node-action">${{esc(actText)}}</span>
          </span>
          <span class="rm-node-title">${{esc(title)}}</span>
          <span class="rm-node-summary">${{esc(summary)}}</span>
        </button>
        <div id="${{esc(bodyId)}}" class="rm-node-body"${{isExp ? "" : " hidden"}}>
          <dl class="rm-node-details">${{detailsHtml}}</dl>
          ${{mathHtml}}
        </div>
      </div>`;
    }}

    function renderMazeSection(it, lang) {{
      const mt = I18N[lang].maze;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const maze = it.roadmap.maze_state;
      const compId = it.id;
      const dirSlug = String(maze.slug || it.director_slug || compId);
      const currentNode = String(maze.current_node || "—");
      const activeEdge = ("active_edge_id" in maze) ? maze.active_edge_id : maze.active_branch;
      const fallbackEdge = ("fallback_edge_id" in maze) ? maze.fallback_edge_id : maze.fallback_branch;
      const direction = String(maze.direction || "higher");
      const reopenRec = Boolean(maze.reopen_phase0_recommended);
      const ledgerBacked = Boolean(maze.ledger_backed);
      const streak = Number(maze.zero_gain_streak || 0);
      const updatedAt = String(maze.updated_at || "");

      const actionSummary = loc(
        maze.current_action_summary,
        lang,
        `${{mt.activeBranch}}: ${{activeEdge || mt.noneVal}} · ${{mt.fallbackBranch}}: ${{fallbackEdge || mt.noneVal}}`
      );
      const advisoryText = loc(maze.advisory_i18n, lang, "") || String(maze.advisory || "");

      const edges = (Array.isArray(maze.edges) && maze.edges.length) ? maze.edges : synthEdgesFallback(it);
      const prunedReasons = {{}};
      (maze.pruned_dead_end_details || []).forEach(pd => {{
        if (pd && pd.edge_id) {{
          prunedReasons[String(pd.edge_id)] = loc(pd.reason_i18n, lang, String(pd.reason || ""));
        }}
      }});
      const discrepancies = maze.discrepancies || [];
      const calib = maze.calibration_by_family || {{}};
      const hasBacktracked = edges.some(e => String(e.status || "") === "BACKTRACKED");

      const statusOrder = {{ ACTIVE: 0, OPEN: 1, VERIFIED_ADVANCE: 2, BACKTRACKED: 3, PRUNED_DEAD_END: 4 }};
      const sortedEdges = [...edges].sort((a, b) => {{
        const sa = statusOrder[String(a.status || "OPEN")] ?? 9;
        const sb = statusOrder[String(b.status || "OPEN")] ?? 9;
        if (sa !== sb) return sa - sb;
        const fa = (fallbackEdge && String(a.edge_id) === String(fallbackEdge)) ? 0 : 1;
        const fb = (fallbackEdge && String(b.edge_id) === String(fallbackEdge)) ? 0 : 1;
        if (fa !== fb) return fa - fb;
        return Number(b.priority || 0) - Number(a.priority || 0);
      }});

      const edgeCardsHtml = sortedEdges.map(e => {{
        const eid = String(e.edge_id || "");
        const st = String(e.status || "OPEN");
        const desc = loc(e.description_i18n, lang, String(e.description || eid));
        const isFb = Boolean(fallbackEdge && eid === String(fallbackEdge));
        const stTxt = nsLabels[st] || st;
        const goGate = loc(e.go_gate_i18n, lang, String(e.go_gate || ""));
        const killGate = loc(e.kill_gate_i18n, lang, String(e.kill_gate || ""));
        const pReason = prunedReasons[eid] || "";
        return `<div class="maze-edge-card edge-status-${{esc(st)}}" data-edge-id="${{esc(eid)}}" data-edge-status="${{esc(st)}}">
          <div class="maze-edge-top">
            <code class="maze-edge-id">${{esc(eid)}}</code>
            <div class="maze-edge-badges">
              ${{isFb ? `<span class="maze-fb-badge">${{esc(mt.fallbackBadge)}}</span>` : ""}}
              <span class="maze-edge-status st-${{esc(st.toLowerCase())}}">${{esc(stTxt)}} <code class="st-code">${{esc(st)}}</code></span>
            </div>
          </div>
          <p class="maze-edge-desc">${{esc(desc)}}</p>
          <div class="maze-edge-metrics">
            <span>${{esc(mt.priority)}}: <strong>${{esc(fmtNum(e.priority, 4))}}</strong></span>
            <span>${{esc(mt.deltaSCal)}}: <strong>${{esc(fmtNum(("delta_s_cal" in e) ? e.delta_s_cal : e.expected_gain, 4))}}</strong></span>
            <span>${{esc(mt.cost)}}: <strong>${{esc(fmtNum(e.estimated_cost, 2))}}</strong></span>
            <span>${{esc(mt.risk)}}: <strong>${{esc(fmtNum(e.risk_penalty, 2))}}</strong></span>
          </div>
          ${{goGate ? `<div class="maze-gate"><strong>${{esc(mt.goGate)}}:</strong> ${{esc(goGate)}}</div>` : ""}}
          ${{killGate ? `<div class="maze-gate"><strong>${{esc(mt.killGate)}}:</strong> ${{esc(killGate)}}</div>` : ""}}
          ${{(st === "PRUNED_DEAD_END" && pReason) ? `<div class="maze-prune-reason"><strong>${{esc(mt.pruneReason)}}:</strong> ${{esc(pReason)}}</div>` : ""}}
        </div>`;
      }}).join("");

      const discHtml = discrepancies.length ? discrepancies.map(d => `
        <div class="maze-disc-row">
          <div class="maze-disc-head">
            <strong>${{esc(String(d.round_id || d.edge_id || "—"))}}</strong>
            <code>${{esc(String(d.edge_id || ""))}}</code>
            <span class="disc-delta">${{esc(mt.signedDelta)}}: ${{esc(fmtNum(d.signed_delta, 6))}}</span>
          </div>
          <div class="maze-disc-nums">
            <span>${{esc(mt.predicted)}}: <strong>${{esc(fmtNum(d.predicted_score, 6))}}</strong></span>
            <span>${{esc(mt.actual)}}: <strong>${{esc(fmtNum(d.actual_score, 6))}}</strong></span>
          </div>
          <div><strong>${{esc(mt.rootCause)}}:</strong> ${{esc(loc(d.root_cause_i18n, lang, String(d.root_cause || "—")))}}</div>
          <div><strong>${{esc(mt.policyUpdate)}}:</strong> ${{esc(loc(d.policy_update_i18n, lang, String(d.policy_update || "—")))}}</div>
        </div>`).join("") : `<div class="maze-empty-disc">${{esc(mt.noDisc)}}</div>`;

      const calibEntries = Object.entries(calib).filter(([, v]) => v && typeof v === "object");
      const calibHtml = calibEntries.length ? `<div class="maze-calib-row"><span class="maze-k">${{esc(mt.ewmaBias)}}:</span> ${{calibEntries.map(([fam, info]) => `<span class="calib-pill"><code>${{esc(fam)}}</code>: bias=${{esc(fmtNum(info.bias, 6))}} (n=${{esc(info.count ?? 1)}}, α=${{esc(fmtNum(info.alpha ?? 0.5, 2))}})</span>`).join("")}}</div>` : "";

      const dirText = direction === "lower" ? mt.dirLower : mt.dirHigher;
      const modeText = ledgerBacked ? mt.modeTier1 : mt.modeTier2;
      const activeDisp = activeEdge ? `<code>${{esc(activeEdge)}}</code>` : `<span class="muted">${{esc(mt.noneVal)}}</span>`;
      const fallbackDisp = fallbackEdge ? `<code>${{esc(fallbackEdge)}}</code>` : `<span class="muted">${{esc(mt.noneVal)}}</span>`;
      const scoreDisp = `${{fmtNum(maze.best_verified_score, 6)}} → ${{fmtNum(maze.target_score, 6)}}`;
      const streakCls = streak >= 2 ? "streak-alert" : (streak === 1 ? "streak-warn" : "");

      const step2Cls = activeEdge ? "is-active" : "is-muted";
      const step3Cls = discrepancies.length ? "is-calibrated" : "";
      const advCls = (!reopenRec && streak === 0 && activeEdge) ? "out-active" : "";
      const btCls = (streak >= 1 || hasBacktracked) ? "out-warn" : "";
      const reopenCls = reopenRec ? "out-alert" : "";

      return `<section class="maze-panel is-dyn" id="maze-${{esc(compId)}}" data-director-slug="${{esc(dirSlug)}}" data-current-node="${{esc(currentNode)}}" data-active-branch="${{esc(activeEdge || "")}}" data-fallback-branch="${{esc(fallbackEdge || "")}}" data-direction="${{esc(direction)}}" data-reopen-phase0="${{reopenRec ? "true" : "false"}}">
        <div class="maze-head">
          <h4>${{esc(mt.title)}}</h4>
          <div class="maze-head-meta">
            <span class="maze-mode-pill">${{esc(modeText)}}</span>
            ${{updatedAt ? `<span class="muted">${{esc(mt.updatedAt)}}: ${{esc(updatedAt)}}</span>` : ""}}
          </div>
        </div>
        <div class="maze-pipeline">
          <div class="maze-step is-done">
            <div class="maze-step-title">${{esc(mt.step1Title)}}</div>
            <div class="maze-step-sub">${{esc(mt.step1Sub)}} (${{edges.length}})</div>
          </div>
          <div class="maze-step ${{step2Cls}}">
            <div class="maze-step-title">${{esc(mt.step2Title)}}</div>
            <div class="maze-step-sub">${{activeDisp}}</div>
          </div>
          <div class="maze-step ${{step3Cls}}">
            <div class="maze-step-title">${{esc(mt.step3Title)}}</div>
            <div class="maze-step-sub">${{esc(mt.step3Sub)}} (${{discrepancies.length}})</div>
          </div>
          <div class="maze-step maze-step-outcome">
            <div class="maze-step-title">${{esc(mt.step4Title)}}</div>
            <div class="maze-outcomes">
              <span class="maze-out-pill ${{advCls}}">${{esc(mt.step4Advance)}}</span>
              <span class="maze-out-pill ${{btCls}}">${{esc(mt.step4Backtrack)}}</span>
              <span class="maze-out-pill ${{reopenCls}}">${{esc(mt.step4Reopen)}}</span>
            </div>
          </div>
        </div>
        <div class="maze-action-banner ${{reopenRec ? "is-reopen" : ""}}">
          <div class="maze-action-lbl">${{esc(mt.actionBannerTitle)}}</div>
          <p class="maze-action-text">${{esc(actionSummary)}}</p>
          ${{reopenRec ? `<div class="maze-reopen-alert">${{esc(mt.reopenWarning)}}</div>` : ""}}
          ${{advisoryText ? `<div class="maze-advisory"><strong>${{esc(mt.advisoryTitle)}}:</strong> ${{esc(advisoryText)}}</div>` : ""}}
        </div>
        <div class="maze-telemetry">
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.currentNode)}}</span><code>${{esc(currentNode)}}</code></div>
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.activeBranch)}}</span>${{activeDisp}}</div>
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.fallbackBranch)}}</span>${{fallbackDisp}}</div>
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.direction)}}</span><strong>${{esc(dirText)}}</strong></div>
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.bestTarget)}}</span><code>${{esc(scoreDisp)}}</code></div>
          <div class="maze-tel-item"><span class="maze-k">${{esc(mt.mode)}}</span><span>${{esc(modeText)}}</span></div>
          <div class="maze-tel-item ${{streakCls}}"><span class="maze-k">${{esc(mt.streak)}}</span><strong>${{streak}} / 2</strong></div>
        </div>
        <div class="maze-edges-block">
          <div class="rm-sub-lbl">${{esc(mt.edgesTitle)}}</div>
          <div class="maze-edges-grid">${{edgeCardsHtml}}</div>
        </div>
        <div class="maze-calib-block">
          <div class="rm-sub-lbl">${{esc(mt.discTitle)}}</div>
          ${{discHtml}}
          ${{calibHtml}}
        </div>
        <details class="maze-legend">
          <summary>${{esc(mt.legendSummary)}}</summary>
          <ul>${{mt.legendItems.map(x => `<li>${{esc(x)}}</li>`).join("")}}</ul>
        </details>
      </section>`;
    }}

    function renderMathSection(compId, mathList, lang) {{
      const mt = I18N[lang].math;
      return `<section class="math-panel is-dyn" id="math-${{esc(compId)}}">
        <h4>${{esc(mt.title)}}</h4>
        <div class="math-grid">${{mathList.map(m => `
          <div class="math-card" data-math-id="${{esc(m.id || "")}}">
            <div class="math-card-title">${{esc(loc(m.concept, lang, String(m.id || "")))}}</div>
            <div class="math-formula"><code>${{esc(String(m.formula || ""))}}</code></div>
            <div class="math-row"><div class="math-lbl">${{esc(mt.plainMeaning)}}</div><p>${{esc(loc(m.plain_meaning, lang, "—"))}}</p></div>
            <div class="math-row"><div class="math-lbl">${{esc(mt.whyItMatters)}}</div><p>${{esc(loc(m.why_it_matters, lang, "—"))}}</p></div>
          </div>`).join("")}}
        </div>
      </section>`;
    }}

    function renderRoadmapPanel(it, lang) {{
      const t = I18N[lang];
      const rmT = t.roadmaps;
      const cardT = t.card;
      const wwhT = t.wwh;
      const ctxT = t.ctx;
      const rm = it.roadmap;
      const wwh = (rm.what_why_how_i18n && rm.what_why_how_i18n[lang]) || rm.what_why_how;
      const ctx = (rm.context_i18n && rm.context_i18n[lang]) || {{
        meaning: rm.problem_meaning_and_scope.meaning,
        rules: rm.requirements_and_tools.rules,
        allowed_languages_tools: rm.requirements_and_tools.allowed_languages_tools,
        hard_limits: rm.requirements_and_tools.hard_limits,
        disallowed: rm.requirements_and_tools.disallowed,
        tested_content: rm.problem_meaning_and_scope.tested_content,
        subproblems_or_tracks: rm.problem_meaning_and_scope.subproblems_or_tracks,
      }};

      const iid = it.id;
      const nameStr = itemField(it, "name", lang);
      const platformStr = itemField(it, "platform", lang);
      const prizeStr = itemField(it, "prize_or_grant", lang);
      const deadlineStr = itemField(it, "deadline_bj", lang);
      const stLabel = STATUS_LABELS[lang][it.status] || it.status;
      const pubRank = itemField(it, "public_rank", lang);
      const pubScore = itemField(it, "public_score", lang);
      const rankHtml = pubRank
        ? `<span class="rm-chip">${{esc(cardT.rank)}}: <strong>${{esc(pubRank)}}</strong> · ${{esc(cardT.score)}}: <strong>${{esc(pubScore || "—")}}</strong></span>`
        : "";

      const mathList = (Array.isArray(rm.math_explainers) && rm.math_explainers.length) ? rm.math_explainers : synthMathFallback(it);
      const mathMap = Object.fromEntries(mathList.map(m => [String(m.id || ""), m]));

      const nodes = (Array.isArray(rm.nodes) && rm.nodes.length) ? rm.nodes : synthNodesFallback(it);
      const triedNodes = nodes.filter(n => Boolean(n.tried)).sort((a, b) => (a.stage_order || 0) - (b.stage_order || 0));
      const untriedNodes = nodes.filter(n => !Boolean(n.tried)).sort((a, b) => (a.stage_order || 0) - (b.stage_order || 0));

      const triedHtml = triedNodes.length
        ? triedNodes.map(n => renderNodeCard(iid, n, mathMap, lang)).join("")
        : `<div class="rm-lane-empty">${{esc(rmT.noTried)}}</div>`;
      const untriedHtml = untriedNodes.length
        ? untriedNodes.map(n => renderNodeCard(iid, n, mathMap, lang)).join("")
        : `<div class="rm-lane-empty">${{esc(rmT.noUntried)}}</div>`;

      const allExpanded = nodes.length > 0 && nodes.every(n => expandedNodes.has(`${{iid}}::${{n.id}}`));
      const toggleAllLbl = allExpanded ? rmT.collapseAll : rmT.expandAll;
      const ul = arr => (arr || []).map(x => `<li>${{esc(x)}}</li>`).join("");

      return `<article class="roadmap-panel" id="roadmap-${{esc(iid)}}" data-comp-id="${{esc(iid)}}">
        <div class="rm-header">
          <div>
            <div class="rm-title-row">
              <h3>${{esc(nameStr)}}</h3>
              <span class="badge ${{badgeClass(it.status)}}">${{esc(stLabel)}}</span>
            </div>
            <div class="rm-meta">
              <span>${{esc(rmT.metaId)}}: <code>${{esc(iid)}}</code></span>
              <span>${{esc(cardT.platform)}}: <strong>${{esc(platformStr)}}</strong></span>
              <span>${{esc(cardT.pool)}}: <strong>${{esc(prizeStr)}}</strong></span>
              <span>${{esc(cardT.deadline)}}: <strong>${{esc(deadlineStr)}}</strong></span>
              <span>${{esc(rmT.metaKb)}}: <code>${{esc(it.kb_path || "")}}</code></span>
              <span>${{esc(rmT.metaDirector)}}: <code>${{esc(it.director_slug || "")}}</code></span>
              ${{rankHtml}}
            </div>
          </div>
          <a href="#top" class="rm-top-link">${{esc(rmT.topShort)}}</a>
        </div>
        <div class="fishbone-wrap">
          ${{renderFishboneSvg(it, lang)}}
          <div class="wwh-grid">
            <div class="wwh-box wwh-what"><div class="wwh-lbl">${{esc(wwhT.what)}}</div><p>${{esc(wwh.what || "")}}</p></div>
            <div class="wwh-box wwh-why"><div class="wwh-lbl">${{esc(wwhT.why)}}</div><p>${{esc(wwh.why || "")}}</p></div>
            <div class="wwh-box wwh-how"><div class="wwh-lbl">${{esc(wwhT.how)}}</div><p>${{esc(wwh.how || "")}}</p></div>
          </div>
        </div>
        <div class="rm-blocks">
          <section class="rm-block">
            <h4>${{esc(ctxT.ctx1Title)}}</h4>
            <div class="rm-sub-lbl">${{esc(ctxT.rules)}}</div><ul>${{ul(ctx.rules)}}</ul>
            <div class="rm-sub-lbl">${{esc(ctxT.tools)}}</div><ul>${{ul(ctx.allowed_languages_tools)}}</ul>
            <div class="rm-sub-lbl">${{esc(ctxT.hardLimits)}}</div><ul>${{ul(ctx.hard_limits)}}</ul>
            <div class="rm-sub-lbl">${{esc(ctxT.disallowed)}}</div><ul>${{ul(ctx.disallowed)}}</ul>
          </section>
          <section class="rm-block">
            <h4>${{esc(ctxT.ctx2Title)}}</h4>
            <p class="rm-lead">${{esc(ctx.meaning || "")}}</p>
            <div class="rm-sub-lbl">${{esc(ctxT.tested)}}</div><ul>${{ul(ctx.tested_content)}}</ul>
            <div class="rm-sub-lbl">${{esc(ctxT.tracks)}}</div><ul>${{ul(ctx.subproblems_or_tracks)}}</ul>
          </section>
        </div>
        <section class="rm-flow-section" id="flow-${{esc(iid)}}">
          <div class="rm-flow-toolbar">
            <div class="rm-flow-head">
              <h4>${{esc(rmT.roadmapFlowTitle)}}</h4>
              <div class="rm-legend">
                <span class="rm-leg-grp"><strong>${{esc(rmT.legendTriedGroup)}}:</strong>
                  <span class="rm-leg-item"><i class="leg-dot st-active"></i>${{esc(rmT.legendTriedActive)}}</span>
                  <span class="rm-leg-item"><i class="leg-dot st-verified_advance"></i>${{esc(rmT.legendTriedVerified)}}</span>
                  <span class="rm-leg-item"><i class="leg-dot st-backtracked"></i>${{esc(rmT.legendTriedBacktracked)}}</span>
                  <span class="rm-leg-item"><i class="leg-dot st-pruned_dead_end"></i>${{esc(rmT.legendTriedPruned)}}</span>
                </span>
                <span class="rm-leg-grp"><strong>${{esc(rmT.legendUntriedGroup)}}:</strong>
                  <span class="rm-leg-item"><i class="leg-dot st-open"></i>${{esc(rmT.legendUntriedOpen)}}</span>
                </span>
              </div>
            </div>
            <button type="button" class="rm-toggle-all" data-comp-id="${{esc(iid)}}">${{esc(toggleAllLbl)}}</button>
          </div>
          <div class="rm-lanes">
            <div class="rm-lane rm-lane-tried">
              <div class="rm-lane-title">${{esc(rmT.triedLaneTitle)}} (${{triedNodes.length}})</div>
              <div class="rm-track">${{triedHtml}}</div>
            </div>
            <div class="rm-lane rm-lane-untried">
              <div class="rm-lane-title">${{esc(rmT.untriedLaneTitle)}} (${{untriedNodes.length}})</div>
              <div class="rm-track rm-track-dashed">${{untriedHtml}}</div>
            </div>
          </div>
        </section>
        ${{renderMazeSection(it, lang)}}
        ${{renderMathSection(iid, mathList, lang)}}
      </article>`;
    }}

    function updateToggleAllLabel(compId) {{
      const panel = document.getElementById("roadmap-" + compId);
      if (!panel) return;
      const btn = panel.querySelector(".rm-toggle-all");
      if (!btn) return;
      const toggles = Array.from(panel.querySelectorAll(".rm-node-toggle"));
      const allOpen = toggles.length > 0 && toggles.every(t => t.getAttribute("aria-expanded") === "true");
      btn.textContent = allOpen ? I18N[currentLang].roadmaps.collapseAll : I18N[currentLang].roadmaps.expandAll;
    }}

    function renderRoadmaps(forceRebuild = false) {{
      const q = document.getElementById("search").value.trim().toLowerCase();
      const activeItems = ITEMS.filter(it => it.is_active_ai_competition);
      if (forceRebuild || renderedRoadmapsLang !== currentLang) {{
        document.getElementById("roadmaps-list").innerHTML = activeItems.map(it => renderRoadmapPanel(it, currentLang)).join("");
        renderedRoadmapsLang = currentLang;
      }}
      let visibleCount = 0;
      activeItems.forEach(it => {{
        const panel = document.getElementById("roadmap-" + it.id);
        if (!panel) return;
        const show = matchesItem(it, activeFilter, q);
        panel.style.display = show ? "" : "none";
        if (show) visibleCount += 1;
      }});
      document.getElementById("roadmaps-count").textContent = I18N[currentLang].roadmaps.countTpl
        .replace("{{v}}", String(visibleCount))
        .replace("{{t}}", String(activeItems.length));
      document.getElementById("roadmaps-empty").style.display = visibleCount === 0 ? "block" : "none";
    }}

    function renderAll(forceRebuild = false) {{
      renderChrome();
      renderKpis();
      renderGrid();
      renderRoadmaps(forceRebuild);
    }}

    function setLanguage(lang) {{
      const next = lang === "en" ? "en" : "zh";
      currentLang = next;
      try {{ localStorage.setItem("m6_lang", next); }} catch (_e) {{}}
      renderAll(true);
    }}

    document.getElementById("lang-toggle").addEventListener("click", ev => {{
      const btn = ev.target.closest(".lang-btn");
      if (!btn) return;
      if (btn.dataset.lang && btn.dataset.lang !== currentLang) {{
        setLanguage(btn.dataset.lang);
      }}
    }});

    document.querySelectorAll(".pill").forEach(btn => btn.addEventListener("click", () => {{
      document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeFilter = btn.dataset.filter;
      renderGrid();
      renderRoadmaps(false);
    }}));

    document.getElementById("search").addEventListener("input", () => {{
      renderGrid();
      renderRoadmaps(false);
    }});

    document.getElementById("roadmaps-list").addEventListener("click", ev => {{
      const toggleBtn = ev.target.closest(".rm-node-toggle");
      if (toggleBtn) {{
        const compId = toggleBtn.dataset.compId;
        const nodeId = toggleBtn.dataset.nodeId;
        const bodyId = toggleBtn.getAttribute("aria-controls");
        const bodyEl = bodyId ? document.getElementById(bodyId) : null;
        if (!bodyEl) return;
        const willExpand = toggleBtn.getAttribute("aria-expanded") !== "true";
        toggleBtn.setAttribute("aria-expanded", willExpand ? "true" : "false");
        bodyEl.hidden = !willExpand;
        const key = `${{compId}}::${{nodeId}}`;
        if (willExpand) expandedNodes.add(key);
        else expandedNodes.delete(key);
        const actionEl = toggleBtn.querySelector(".rm-node-action");
        if (actionEl) {{
          const rmT = I18N[currentLang].roadmaps;
          actionEl.textContent = willExpand ? (rmT.collapseNode + " −") : (rmT.expandNode + " +");
        }}
        updateToggleAllLabel(compId);
        return;
      }}

      const allBtn = ev.target.closest(".rm-toggle-all");
      if (allBtn) {{
        const compId = allBtn.dataset.compId;
        const panel = document.getElementById("roadmap-" + compId);
        if (!panel) return;
        const toggles = Array.from(panel.querySelectorAll(".rm-node-toggle"));
        const allOpen = toggles.length > 0 && toggles.every(t => t.getAttribute("aria-expanded") === "true");
        const willExpand = !allOpen;
        const rmT = I18N[currentLang].roadmaps;
        toggles.forEach(t => {{
          const nid = t.dataset.nodeId;
          const bId = t.getAttribute("aria-controls");
          const bEl = bId ? document.getElementById(bId) : null;
          t.setAttribute("aria-expanded", willExpand ? "true" : "false");
          if (bEl) bEl.hidden = !willExpand;
          const key = `${{compId}}::${{nid}}`;
          if (willExpand) expandedNodes.add(key);
          else expandedNodes.delete(key);
          const actionEl = t.querySelector(".rm-node-action");
          if (actionEl) {{
            actionEl.textContent = willExpand ? (rmT.collapseNode + " −") : (rmT.expandNode + " +");
          }}
        }});
        updateToggleAllLabel(compId);
      }}
    }});

    (function init() {{
      let saved = null;
      try {{ saved = localStorage.getItem("m6_lang"); }} catch (_e) {{}}
      currentLang = saved === "en" ? "en" : "zh";
      renderAll(currentLang !== renderedRoadmapsLang);
    }})();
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
