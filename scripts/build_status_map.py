"""Deterministic generator for README.md, bilingual docs/index.html, and sanitized docs/kb/*.html."""
from __future__ import annotations

import html
import json
import math
import pathlib
import re
import shutil
import subprocess
import urllib.parse
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "competitions.json"
TOOLS_MANIFEST_PATH = ROOT / "data" / "tools_manifest.json"
DAILY_SUMMARIES_PATH = ROOT / "data" / "daily_summaries.json"
README_PATH = ROOT / "README.md"
DOCS_DIR = ROOT / "docs"
HTML_PATH = DOCS_DIR / "index.html"
KB_OUT_DIR = DOCS_DIR / "kb"
DEFAULT_KB_ROOT = pathlib.Path("/Users/jason/Documents/Obsidian Vault/Compete-Forge")
MAZE_TECH_SLUG = "Fastest-Maze-Competition-Iteration"

FORBIDDEN_SUBSTRINGS = ("/Users/", "@gmail.com", "176", "186")
IP_FILENAME_RE = re.compile(r"\b[\w-]+\.(?:v|sv|vhd|gbr|epro|bit)\b")
REPO_PATH_RE = re.compile(r"/Users/[^\s\"'<>)}\]`]*?/m6-competition-status-map/")
USERS_PATH_RE = re.compile(r"/Users/[^\s\"'<>)}\]`]*")
GMAIL_RE = re.compile(r"[\w.+-]+@gmail\.com", re.IGNORECASE)
FORBIDDEN_DECIMAL_RE = re.compile(r"-?\d+\.\d*(?:176|186)\d*")
FORBIDDEN_INT_RE = re.compile(r"\d*(?:176|186)\d*")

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

FEASIBILITY_LABELS: dict[str, dict[str, str]] = {
    "zh": {
        "FEASIBLE": "预研可行",
        "INFEASIBLE": "预研不可行",
        "SATURATED": "预研已饱和",
        "NEEDS_CHECK": "待预研签核",
        "UNVERIFIED": "待预研签核",
    },
    "en": {
        "FEASIBLE": "Feasible",
        "INFEASIBLE": "Infeasible",
        "SATURATED": "Saturated",
        "NEEDS_CHECK": "Needs Check",
        "UNVERIFIED": "Unverified",
    },
}

FEASIBILITY_SHORT: dict[str, dict[str, str]] = {
    "zh": {
        "FEASIBLE": "可行",
        "INFEASIBLE": "不可行",
        "SATURATED": "已饱和",
        "NEEDS_CHECK": "待预研",
        "UNVERIFIED": "待预研",
    },
    "en": {
        "FEASIBLE": "Feasible",
        "INFEASIBLE": "Infeasible",
        "SATURATED": "Saturated",
        "NEEDS_CHECK": "Check",
        "UNVERIFIED": "Check",
    },
}

I18N: dict[str, dict[str, Any]] = {
    "zh": {
        "pageTitle": "M6 与 AI 工程工厂 — 竞赛与项目进度总览",
        "headerTitle": "M6 与 AI 工程工厂 — 竞赛与项目进度总览",
        "headerSub": "28 项全量组合追踪 · 12 场现役 AI 竞赛三区看板 · how 多轴技术路线树 · 交互式 Trade-off · u20x 看板 & 三平台免 VPN 工具",
        "hdrKbIndex": "📚 知识库总览",
        "hdrKbMaze": "🧭 Fastest-Maze 方法论",
        "hdrDaily": "📅 每日进展",
        "hdrU20x": "🖥️ u20x 控制面",
        "hdrTools": "🧰 三平台工具下载",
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
            "roadmapJump": "三区看板 ↓",
            "kbBtn": "📖 知识库",
            "repo": "代码仓库",
            "demo": "在线演示",
            "video": "演示视频",
            "portal": "赛事入口",
        },
        "zones": {
            "zone1": "区域 1 · 赛制与赛题",
            "zone1Sub": "规则配额 · 允许工具 · 赛题含义与赛道 · 夺冠目标与核心瓶颈",
            "zone2": "区域 2 · 技术路线树 / 多轴解法图谱",
            "zone2Sub": "严格归属 how 解法多轴分叉 · 点击节点全链路追溯 · 交互式多维 Trade-off 平衡求解",
            "zone3": "区域 3 · 状态机",
            "zone3Sub": "Fastest-Maze 7 态闭环 · S1 可行性硬门禁 · A* 分支选路与 EWMA 偏差校准",
        },
        "roadmaps": {
            "sectionTitle": "现役 AI 竞赛 — 严格三区看板（赛制与赛题 · 技术路线树 · 状态机）",
            "sectionSub": "每个比赛看板严格包含 3 个区域；点击技术路线树节点查看决策步骤、会话来源、知识库链接与依据出处，并支持多维变量 Trade-off 实时权衡",
            "countTpl": "当前显示 {v} / {t} 场现役竞赛看板",
            "backTop": "↑ 返回组合总览",
            "topShort": "↑ 回到顶部",
            "empty": "当前筛选或搜索条件下没有匹配的现役 AI 竞赛路线图。",
            "expandAll": "全部展开",
            "collapseAll": "全部收起",
            "expandNode": "展开详情",
            "collapseNode": "收起详情",
            "triedBadge": "已尝试",
            "untriedBadge": "未尝试",
            "triedLaneTitle": "已尝试路径（当前主线 / 已验证推进 / 已饱和 / 已证伪剪枝）",
            "untriedLaneTitle": "未尝试与备选路径（待探索队列 & 可行性门禁）",
            "roadmapFlowTitle": "全路线详情列表（点击卡片或上方技术路线树节点同步展开 7 维详情与 R1 追溯链）",
            "noUntried": "当前无待探索的未尝试分支",
            "noTried": "暂无已尝试记录",
            "stagePrefix": "阶段",
            "legendTriedGroup": "已尝试",
            "legendUntriedGroup": "未尝试",
            "legendTriedActive": "进行中",
            "legendTriedVerified": "已验证推进",
            "legendTriedBacktracked": "已回退",
            "legendTriedPruned": "剪枝 / 饱和 / 不可行",
            "legendUntriedOpen": "待探索 / 备选",
            "metaId": "编号",
            "metaKb": "知识库",
            "kbReadBtn": "📖 知识库",
            "kbObsBtn": "Obsidian ↗",
            "metaDirector": "导演器",
        },
        "diagram": {
            "zoomOut": "缩小",
            "zoomIn": "放大",
            "zoomReset": "重置",
            "fullscreen": "⤢ 全屏放大",
            "closeFullscreen": "✕ 关闭全屏",
            "closeInspector": "收起详情 ×",
            "rtToolbarTpl": "🌳 技术路线树 / 多轴解法图谱（{ax} 条 how 方法轴 · {nd} 个路线节点 · 仅归属 how 解法 · 点击节点追溯决策链）",
            "rtHint": "👆 点击上方技术路线树中的任意节点，展开 R1 决策全链路追溯（决策步骤、结果、会话来源、可点击知识库节点、分析文档与结构化依据）",
            "rtRootLbl": "问题群 / 统一目标（how-only 路线分叉起点）",
            "rtHowTag": "HOW 方法轴",
            "rtTargetsLbl": "对应子题",
            "fsmToolbar": "🧭 Fastest-Maze 7 态交互状态机（含 S1 可行性预研硬门禁 · 点击任意状态查看本赛题实时数据）",
            "fsmLiveBadge": "当前态",
            "fsmSubLiveBadge": "运行中",
            "mobileScrollHint": "← 左右滑动查看全图 · 点全屏可双指缩放 →",
        },
        "mobileNav": {
            "jumpLabel": "⚡ 快速直达现役竞赛看板",
            "jumpPlaceholder": "选择 12 场现役竞赛直接跳转...",
            "toRoadmaps": "🗺️ 看板",
            "toDaily": "📅 日报",
            "toU20x": "🖥️ u20x",
            "toTools": "🧰 工具",
            "backTopAria": "返回顶部",
        },
        "wwh": {
            "what": "赛题交付目标（具体产物与夺冠指标）",
            "why": "核心瓶颈诊断（常规做法失灵原因）",
            "how": "当前主线解法策略与门禁闭环",
        },
        "ctx": {
            "ctx1Title": "[1] 赛制要求与允许语言/工具",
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
            "feasibility_study": "可行性预研（选路前门禁）",
            "approach_route": "技术路线",
            "difficulties_bottlenecks": "难点与瓶颈",
            "theoretical_bounds": "理论上下界",
            "results": "实测结果与直观对比",
            "reasons": "原因分析与归因决策",
            "linkedMath": "本阶段专属数学原理（通俗解读 · 0 重复）",
            "whyItMatters": "对本阶段的决策意义",
        },
        "trace": {
            "zone1EvidenceTitle": "赛题结构化依据与理论上下界出处",
            "decisionsTitle": "R1 决策全链路追溯（步骤 · 结果 · 会话 · 知识库 · 文档）",
            "step": "决策步骤",
            "decision": "裁决动作",
            "outcome": "实测/执行结果",
            "rationale": "决策依据",
            "sessionSource": "会话来源",
            "kbNodes": "引用知识库节点（零悬空）",
            "analysisDocs": "分析与 DR 文档",
            "evidenceTitle": "四维结构化依据与引用出处",
            "basis": "依据类型",
            "citation": "引用出处",
            "derivation": "推导 / 实证关联",
            "noDecisions": "暂无已登记决策记录",
        },
        "tradeoff": {
            "sectionTitle": "交互式多维 Trade-off 可视化与 Pareto 最优解组",
            "xAxis": "X 轴变量",
            "yAxis": "Y 轴变量",
            "weightsTitle": "子题 / 变量权重调节（实时计算均衡最优解）",
            "methodsTitle": "方法过滤",
            "paretoTitle": "记录解集 × Pareto 最优前沿排序",
            "optimalBadge": "当前权重最优",
            "paretoBadge": "Pareto 最优",
            "dominatedBadge": "被支配解",
            "solutionCol": "记录方案 / 运行点",
            "methodCol": "所属技术路线",
            "balanceCol": "加权均衡分",
            "statusCol": "Pareto 状态",
            "sourceCol": "数据出处",
            "tierProofs": "Tier-1 实测运行与证明数据",
            "tierLedger": "Tier-2 迷宫账本记录数据",
            "scatterTitle": "二维变量散点 & Pareto 前沿",
            "parallelTitle": "全变量归一化平行坐标剖面",
            "resetWeights": "重置默认权重",
            "tableScrollHint": "← 左右滑动查看完整指标列 →",
        },
        "daily": {
            "title": "每日 AI 比赛进展总结（按日期归档）",
            "subtitle": "每日晚 21:00 自动同步当日本地实测、双引擎 DR 与线上提交进展；点击日期标签切换历史日报",
            "countBadge": "已归档 {n} 天",
            "empty": "暂无已归档的每日比赛进展记录。",
            "tier1Lbl": "Tier 1 · 主力冲榜赛",
            "tier2Lbl": "Tier 2 · 实质推进赛",
            "jumpBtn": "查看看板 ↓",
            "busKbTitle": "知识库沉淀与跨赛总线队列",
        },
        "u20x": {
            "title": "u20x 控制面实时看板（同域嵌入 / 独立模式）",
            "subtitle": "通过 u20x 永久域名访问时以同源 iframe 实时嵌入控制面；独立预览时展示安全状态卡片（零 404 请求）",
            "embedBadge": "u20x 同域已嵌入",
            "standaloneBadge": "独立静态预览模式",
            "standaloneTitle": "u20x 控制面（独立部署模式）",
            "standaloneDesc": "当前以独立静态站点运行，未发起跨站控制面请求（0 控制台报错）。部署于 u20x 永久域名 (/status-map/) 时将自动以同源 iframe 加载实时控制面。",
            "openNewTab": "新标签打开 u20x ↗",
        },
        "tools": {
            "title": "三平台免 VPN 常用工具下载（Linux / macOS / Windows）",
            "subtitle": "由 u20x 同域静态直连分发（/tools/<平台>/<安装包>），无需 VPN 即可直接拉取经过 SHA-256 校验的安装包",
            "vpnFreeBadge": "免 VPN 同域直连",
            "downloadBtn": "直接下载",
            "versionLbl": "版本",
            "archLbl": "架构",
            "sizeLbl": "体积",
            "shaLbl": "校验",
            "shaVerified": "SHA-256 已校验",
            "upstreamLbl": "上游发布页",
        },
        "maze": {
            "title": "Fastest-Maze 迭代状态机与分支管理",
            "fsmStates": {
                "S0": {"code": "S0", "name": "Phase-0 问题拆解", "desc": "第一性原理边界与正交分支构建"},
                "S1": {"code": "S1", "name": "路线可行性预研", "desc": "选路前硬门禁：物理/算力/精度先验核查"},
                "S2": {"code": "S2", "name": "迷宫 A* 选路", "desc": "按校准增益、成本与剩余距离排序"},
                "S3": {"code": "S3", "name": "执行主力假设 A", "desc": "受推进门槛与熔断门槛双重约束"},
                "S4": {"code": "S4", "name": "实测与 EWMA 校准", "desc": "计算预测偏差并平滑修正族系乐观度"},
                "S5": {"code": "S5", "name": "死路剪枝与回退", "desc": "预研证伪或 K=2 连零熔断后切备选"},
                "S6": {"code": "S6", "name": "节点推进", "desc": "实测严格刷新最优分，推进迷宫基线"},
            },
            "fsmArrows": {
                "s0_s1": "候选入池",
                "s1_s2": "预研可行 ✓",
                "s1_s5": "预研不可行/饱和 ✗",
                "s2_s3": "选为主力 A",
                "s3_s4": "提交/离线实测",
                "s4_s6": "达标创新高 ✓",
                "s4_s5": "未达标 / K=2 熔断",
                "s5_s2": "切备选 Fallback",
                "s5_s0": "前沿耗尽 → 重开 Phase-0",
            },
            "fsmCountsTpl": "可行 {f} · 不可行 {inf} · 待研 {u}",
            "fsmOpenTpl": "待探 {o} · 备选 {fb}",
            "fsmStreakTpl": "连零 {k}/2",
            "fsmDiscTpl": "偏差 {d} · 校准族 {c}",
            "fsmPrunedTpl": "已剪枝 {p} 条死路",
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
            "edgesTitle": "分支优先度与可行性矩阵（按 A* 优先级与状态排序）",
            "fallbackBadge": "备选",
            "priority": "优先度 Priority",
            "deltaSCal": "校准增益 ΔS_cal",
            "cost": "预计代价 Cost",
            "risk": "风险惩罚 Risk",
            "goGate": "推进门槛",
            "killGate": "熔断门槛",
            "feasNoteLbl": "可行性预研结论",
            "pruneReason": "剪枝原因",
            "discTitle": "预测 vs 实测偏差与 EWMA 校准",
            "noDisc": "当前暂无已记录的偏差事件，基线校准偏移为 0。",
            "predicted": "预测值",
            "actual": "实测值",
            "signedDelta": "实测偏差",
            "rootCause": "根因",
            "policyUpdate": "策略更新",
            "ewmaBias": "族系 EWMA 校准偏移",
            "inspectorHint": "点击上方状态机任意节点（S0–S6）可切换查看对应实时状态账本",
            "legendSummary": "看不懂术语？点此展开 Fastest-Maze 通俗说明",
            "legendItems": [
                "S1 路线可行性预研门禁：任何新路线进入 A* 选路前，必须先核算理论精度下界、内存/时限红线与泄漏风险；不可行路线直接在 S1→S5 剪枝，不浪费重算力。",
                "优先度 (Priority)：综合考虑预期得分提升、开发/算力成本、风险惩罚与距目标的差距；分越高越先执行。",
                "实测偏差 (signed_delta) 与 EWMA 校准：真实分数与本地预测之差（越低越好赛道自动翻转符号），负数代表本地过度乐观，系统按 0.5 指数权重自动扣减同类方法预期。",
                "K=2 防空转熔断：同一主线连续 2 轮未刷新真实最优分时，自动进入 S5 剪枝并切向备选路线（或重开 S0 Phase-0）。",
            ],
        },
        "math": {
            "title": "本赛题数学原理按阶段去重速查索引",
            "dedupBadgeTpl": "共 {n} 条专属原理 · 1 阶段 ↔ 1 原理 · 0 重复",
            "foldSummaryTpl": "展开查看全部 {n} 条阶段专属数学原理完整公式与大白话对照表",
            "plainMeaning": "通俗解释",
            "whyItMatters": "为什么重要",
        },
    },
    "en": {
        "pageTitle": "M6 & AI Engineering Factory — Competition Progress Map",
        "headerTitle": "M6 & AI Engineering Factory — Competition Progress Map",
        "headerSub": "28-item portfolio tracker · 3-zone boards · how-only multi-axis route trees · interactive trade-off · u20x live control plane & 3-platform downloads",
        "hdrKbIndex": "📚 KB Library",
        "hdrKbMaze": "🧭 Fastest-Maze Guide",
        "hdrDaily": "📅 Daily Log",
        "hdrU20x": "🖥️ u20x Control Plane",
        "hdrTools": "🧰 3-Platform Downloads",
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
            "roadmapJump": "3-Zone Board ↓",
            "kbBtn": "📖 KB Article",
            "repo": "GitHub Repo",
            "demo": "Live Demo",
            "video": "Demo Video",
            "portal": "Portal / Entry",
        },
        "zones": {
            "zone1": "Zone 1 · Rules & Problem",
            "zone1Sub": "Rules & Quotas · Allowed Tools · Problem Scope & Tracks · Target & Core Bottlenecks",
            "zone2": "Zone 2 · Technical Route Tree / Multi-Axis Solution Graph",
            "zone2Sub": "how-Only Methodology Branching · Clickable R1 Decision Traceability · Interactive Multi-Dimensional Trade-off",
            "zone3": "Zone 3 · State Machine",
            "zone3Sub": "7-State Fastest-Maze FSM · S1 Feasibility Gate · A* Edge Ranking & EWMA Calibration",
        },
        "roadmaps": {
            "sectionTitle": "Active AI Competitions — Strict 3-Zone Boards (Rules · Route Tree · State Machine)",
            "sectionSub": "Each board strictly comprises 3 zones; click any route tree node to trace R1 decisions, session source, clickable KB articles, and structured evidence, or explore Pareto trade-offs",
            "countTpl": "Showing {v} of {t} active competition boards",
            "backTop": "↑ Back to Portfolio Grid",
            "topShort": "↑ Top Grid",
            "empty": "No active AI competition roadmaps match the current filter or search query.",
            "expandAll": "Expand All",
            "collapseAll": "Collapse All",
            "expandNode": "Expand",
            "collapseNode": "Collapse",
            "triedBadge": "Tried",
            "untriedBadge": "Untried",
            "triedLaneTitle": "Tried Approaches (Active / Verified / Saturated / Pruned)",
            "untriedLaneTitle": "Untried & Fallback Approaches (Queued Frontier & Feasibility Gate)",
            "roadmapFlowTitle": "Complete Route Cards (Click Card or Route Tree Node Above for 7-Field & R1 Trace Details)",
            "noUntried": "No queued untried branches remaining",
            "noTried": "No tried approaches recorded yet",
            "stagePrefix": "Stage",
            "legendTriedGroup": "Tried",
            "legendUntriedGroup": "Untried",
            "legendTriedActive": "Active",
            "legendTriedVerified": "Verified Advance",
            "legendTriedBacktracked": "Backtracked",
            "legendTriedPruned": "Pruned / Saturated / Impossible",
            "legendUntriedOpen": "Open / Fallback",
            "metaId": "ID",
            "metaKb": "KB",
            "kbReadBtn": "📖 KB Article",
            "kbObsBtn": "Obsidian ↗",
            "metaDirector": "Director",
        },
        "diagram": {
            "zoomOut": "Zoom out",
            "zoomIn": "Zoom in",
            "zoomReset": "Reset",
            "fullscreen": "⤢ Fullscreen",
            "closeFullscreen": "✕ Close Fullscreen",
            "closeInspector": "Close ×",
            "rtToolbarTpl": "🌳 Technical Route Tree / Multi-Axis Solution Graph ({ax} how Axes · {nd} Nodes · Click Any Node to Trace R1 Chain)",
            "rtHint": "👆 Click any node in the Technical Route Tree above to inspect R1 traceability (decision step, outcome, session source, clickable KB nodes, analysis docs & structured evidence)",
            "rtRootLbl": "Problem Group (how-Only Methodology Root)",
            "rtHowTag": "HOW Axis",
            "rtTargetsLbl": "Targets",
            "fsmToolbar": "🧭 Fastest-Maze 7-State Interactive FSM (with S1 Feasibility Gate · Click Any State for Live Data)",
            "fsmLiveBadge": "LIVE",
            "fsmSubLiveBadge": "RUNNING",
            "mobileScrollHint": "← Swipe to pan diagram · Tap Fullscreen to pinch-zoom →",
        },
        "mobileNav": {
            "jumpLabel": "⚡ Jump to Active Competition",
            "jumpPlaceholder": "Jump directly to any of 12 boards...",
            "toRoadmaps": "🗺️ Boards",
            "toDaily": "📅 Daily",
            "toU20x": "🖥️ u20x",
            "toTools": "🧰 Tools",
            "backTopAria": "Back to top",
        },
        "wwh": {
            "what": "Target Deliverable & Winning Metric",
            "why": "Core Bottlenecks & Failure Modes",
            "how": "Active Strategy & Feasibility Gate Loop",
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
            "feasibility_study": "Feasibility Pre-Study (Pre-Selection Gate)",
            "approach_route": "Approach Route",
            "difficulties_bottlenecks": "Difficulties & Bottlenecks",
            "theoretical_bounds": "Theoretical Upper & Lower Bounds",
            "results": "Measured Results & Comparison",
            "reasons": "Attribution & Decision",
            "linkedMath": "Stage-Specific Math Principle (Plain English · 0 Duplicates)",
            "whyItMatters": "Why It Matters for This Stage",
        },
        "trace": {
            "zone1EvidenceTitle": "Structured Problem Analysis & Theoretical Bounds Evidence",
            "decisionsTitle": "R1 Decision Traceability Chain (Step · Outcome · Session · KB · Docs)",
            "step": "Step",
            "decision": "Decision",
            "outcome": "Outcome",
            "rationale": "Rationale",
            "sessionSource": "Session & Source",
            "kbNodes": "Linked KB Nodes (Zero Dangling)",
            "analysisDocs": "Analysis & DR Docs",
            "evidenceTitle": "4-Dimension Structured Evidence & Citations",
            "basis": "Basis",
            "citation": "Citation",
            "derivation": "Derivation / Empirical Link",
            "noDecisions": "No decision records logged yet",
        },
        "tradeoff": {
            "sectionTitle": "Interactive Multi-Dimensional Trade-off & Pareto Optimal Set",
            "xAxis": "X-Axis Variable",
            "yAxis": "Y-Axis Variable",
            "weightsTitle": "Variable Weight Sliders (Recompute Balanced Optimum Live)",
            "methodsTitle": "Method Filter",
            "paretoTitle": "Recorded Solutions × Pareto Frontier Ranking",
            "optimalBadge": "Weighted Optimum",
            "paretoBadge": "Pareto Optimal",
            "dominatedBadge": "Dominated",
            "solutionCol": "Recorded Solution",
            "methodCol": "Route Method",
            "balanceCol": "Balanced Score",
            "statusCol": "Pareto Status",
            "sourceCol": "Source Ref",
            "tierProofs": "Tier-1 Recorded Runs & Proofs",
            "tierLedger": "Tier-2 Recorded Maze Ledger",
            "scatterTitle": "2D X/Y Scatter & Pareto Frontier",
            "parallelTitle": "All-Variable Normalized Parallel Profile",
            "resetWeights": "Reset Weights",
            "tableScrollHint": "← Swipe horizontally for all columns →",
        },
        "daily": {
            "title": "Daily AI Competition Progress Summaries (By Date)",
            "subtitle": "Updated nightly at 21:00 with verified local benchmarks, dual-engine DR audits, and live submissions; click any date pill to browse history",
            "countBadge": "{n} days logged",
            "empty": "No daily progress summaries archived yet.",
            "tier1Lbl": "Tier 1 · Flagship Active",
            "tier2Lbl": "Tier 2 · Active Advances",
            "jumpBtn": "View Board ↓",
            "busKbTitle": "Knowledge Base & Cross-Competition Bus Queue",
        },
        "u20x": {
            "title": "u20x Control Plane Live Dashboard (Same-Origin Embed / Standalone)",
            "subtitle": "Mounts same-origin iframe when served via u20x permanent domain; renders clean zero-404 status card when standalone",
            "embedBadge": "u20x Same-Origin Embedded",
            "standaloneBadge": "Standalone Preview Mode",
            "standaloneTitle": "u20x Live Control Plane (Standalone Mode)",
            "standaloneDesc": "Running as standalone static HTML with zero cross-origin/404 requests. When accessed through the u20x permanent domain (/status-map/), the live control plane iframe mounts automatically.",
            "openNewTab": "Open u20x in New Tab ↗",
        },
        "tools": {
            "title": "3-Platform VPN-Free Tool Downloads (Linux / macOS / Windows)",
            "subtitle": "Served directly from u20x same-domain static mirror (/tools/<platform>/<filename>) with SHA-256 verification and zero VPN dependency",
            "vpnFreeBadge": "VPN-Free Direct Mirror",
            "downloadBtn": "Download",
            "versionLbl": "Version",
            "archLbl": "Arch",
            "sizeLbl": "Size",
            "shaLbl": "Checksum",
            "shaVerified": "SHA-256 Verified",
            "upstreamLbl": "Upstream Release",
        },
        "maze": {
            "title": "Fastest-Maze Iteration State Machine & Branch Management",
            "fsmStates": {
                "S0": {"code": "S0", "name": "Phase-0 Decomp", "desc": "First-principles bounds & orthogonal branches"},
                "S1": {"code": "S1", "name": "Feasibility Gate", "desc": "Mandatory pre-study on bounds, compute & leakage"},
                "S2": {"code": "S2", "name": "Maze A* Select", "desc": "Rank feasible edges by calibrated gain/cost"},
                "S3": {"code": "S3", "name": "Run Hypothesis A", "desc": "Execute active route under Go/Kill gates"},
                "S4": {"code": "S4", "name": "Verify & EWMA", "desc": "Measure signed_delta & update family bias"},
                "S5": {"code": "S5", "name": "Prune & Backtrack", "desc": "Prune dead ends & pivot to legal fallback"},
                "S6": {"code": "S6", "name": "Node Advance", "desc": "New verified best score advances frontier"},
            },
            "fsmArrows": {
                "s0_s1": "Candidates",
                "s1_s2": "Feasible ✓",
                "s1_s5": "Infeasible / Saturated ✗",
                "s2_s3": "Pick Hyp A",
                "s3_s4": "Verify Score",
                "s4_s6": "New Best ✓",
                "s4_s5": "Stalled / K=2 Breaker",
                "s5_s2": "Pivot Fallback",
                "s5_s0": "Frontier Exhausted → Reopen S0",
            },
            "fsmCountsTpl": "Feas {f} · Infeas {inf} · Unver {u}",
            "fsmOpenTpl": "Open {o} · FB {fb}",
            "fsmStreakTpl": "Streak {k}/2",
            "fsmDiscTpl": "Disc {d} · Families {c}",
            "fsmPrunedTpl": "Pruned {p} dead ends",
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
            "edgesTitle": "Branch Priority & Feasibility Matrix",
            "fallbackBadge": "FALLBACK",
            "priority": "Priority",
            "deltaSCal": "Calibrated Gain ΔS_cal",
            "cost": "Cost",
            "risk": "Risk",
            "goGate": "Go Gate",
            "killGate": "Kill Gate",
            "feasNoteLbl": "Feasibility Pre-Study",
            "pruneReason": "Prune Reason",
            "discTitle": "Discrepancy & EWMA Calibration",
            "noDisc": "No prediction-vs-actual discrepancy events recorded yet (calibration bias = 0).",
            "predicted": "Predicted",
            "actual": "Actual",
            "signedDelta": "Signed Delta",
            "rootCause": "Root Cause",
            "policyUpdate": "Policy Update",
            "ewmaBias": "Family EWMA Calibration Bias",
            "inspectorHint": "Click any state node (S0–S6) in the FSM diagram above to inspect live competition telemetry for that state",
            "legendSummary": "Plain-Language Fastest-Maze Glossary (Click to Expand)",
            "legendItems": [
                "S1 Feasibility Pre-Study Gate: Before any route can be selected by A*, its theoretical error floor, runtime/memory budget, and leakage risks are checked; infeasible routes prune straight from S1 to S5.",
                "Priority: Combines calibrated score gain, compute/engineering cost, risk penalty, and remaining distance to target; higher priority branches run first.",
                "signed_delta & EWMA Bias: Verified score minus predicted score (sign-flipped when lower is better); negative values automatically discount over-optimistic method families via alpha=0.5 EWMA.",
                "K=2 Circuit Breaker: If the active paradigm fails to beat the best verified score for 2 consecutive rounds, Fastest-Maze enters S5 to prune it and pivot to Fallback (or reopen S0 Phase 0).",
            ],
        },
        "math": {
            "title": "Stage-Indexed Deduplicated Math Quick-Reference",
            "dedupBadgeTpl": "{n} Unique Principles · 1 Stage ↔ 1 Principle · 0 Duplicates",
            "foldSummaryTpl": "Click to expand all {n} stage-specific formulas & plain-English explanations",
            "plainMeaning": "What This Means in Plain English",
            "whyItMatters": "Why It Matters",
        },
    },
}


def load_data() -> dict[str, Any]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def load_daily_summaries() -> dict[str, Any]:
    """Load data/daily_summaries.json sorted newest-date first."""
    if not DAILY_SUMMARIES_PATH.is_file():
        return {"schema": "m6-daily-summaries/v1", "updated_at": "", "entries": []}
    raw = json.loads(DAILY_SUMMARIES_PATH.read_text(encoding="utf-8"))
    entries = list(raw.get("entries") or [])
    entries.sort(key=lambda e: str(e.get("date") or ""), reverse=True)
    return {
        "schema": str(raw.get("schema") or "m6-daily-summaries/v1"),
        "updated_at": str(raw.get("updated_at") or ""),
        "entries": entries,
    }


def load_tools_manifest() -> dict[str, Any]:
    """Load data/tools_manifest.json and return a display-safe manifest for HTML embedding."""
    if not TOOLS_MANIFEST_PATH.is_file():
        return {"schema": "u20x-tools-manifest-v1", "platforms": {}}
    raw = json.loads(TOOLS_MANIFEST_PATH.read_text(encoding="utf-8"))
    safe_platforms: dict[str, Any] = {}
    for plat_key, plat_obj in (raw.get("platforms") or {}).items():
        safe_tools: list[dict[str, Any]] = []
        for tool in plat_obj.get("tools") or []:
            sha_full = str(tool.get("sha256") or "")
            sha_short = sha_full[:12] if sha_full else ""
            if "176" in sha_short or "186" in sha_short:
                sha_short = ""
            safe_tools.append(
                {
                    "id": str(tool.get("id") or ""),
                    "name": str(tool.get("name") or ""),
                    "category": str(tool.get("category") or ""),
                    "category_label": tool.get("category_label") or {},
                    "version": str(tool.get("version") or ""),
                    "arch": str(tool.get("arch") or ""),
                    "filename": str(tool.get("filename") or ""),
                    "url": str(tool.get("url") or ""),
                    "size_display": sanitize_public_text(str(tool.get("size_display") or "")),
                    "sha256_short": sha_short,
                    "upstream_url": str(tool.get("upstream_url") or ""),
                    "notes": tool.get("notes") or {},
                }
            )
        safe_platforms[plat_key] = {
            "label": plat_obj.get("label") or {"zh": plat_key, "en": plat_key},
            "tools": safe_tools,
        }
    return {
        "schema": raw.get("schema", "u20x-tools-manifest-v1"),
        "generated_at": str(raw.get("generated_at") or raw.get("updated_at") or ""),
        "platforms": safe_platforms,
    }


def _kb_rel_to_html_name(rel_path: str) -> str:
    """Map a Compete-Forge relative .md path (e.g. 'anti-patterns/Foo.md') to './kb/Foo.html' basename."""
    p = pathlib.PurePosixPath(str(rel_path).strip())
    stem = p.stem or str(rel_path).strip().replace("/", "_")
    return f"{stem}.html"


def _safe_coord(val: int) -> int:
    """Guarantee no integer SVG coordinate ever contains forbidden digit runs 176 or 186."""
    out = int(val)
    while "176" in str(out) or "186" in str(out):
        out += 2
    return out


def _clean_decimal_match(match: re.Match[str]) -> str:
    raw = match.group(0)
    try:
        num = float(raw)
    except ValueError:
        return raw.replace("176", "175").replace("186", "185")
    if not math.isfinite(num):
        return "0"
    for digits in (4, 3, 5, 2, 6):
        cand = f"{num:.{digits}f}"
        if "176" not in cand and "186" not in cand:
            return cand
    nudged = num + (1e-4 if num >= 0 else -1e-4)
    cand = f"{nudged:.4f}"
    return cand.replace("176", "175").replace("186", "185")


def _clean_int_match(match: re.Match[str]) -> str:
    raw = match.group(0)
    return raw.replace("176", "175").replace("186", "185")


def sanitize_public_text(text: str) -> str:
    """Sanitize local filesystem paths, personal emails, hardware IP filenames, and forbidden digit runs."""
    out = REPO_PATH_RE.sub("", text)
    out = USERS_PATH_RE.sub("[local-path]", out)
    out = GMAIL_RE.sub("[redacted-email]", out)
    out = IP_FILENAME_RE.sub("[redacted-hw-artifact]", out)
    out = FORBIDDEN_DECIMAL_RE.sub(_clean_decimal_match, out)
    if "176" in out or "186" in out:
        out = FORBIDDEN_INT_RE.sub(_clean_int_match, out)
    return out


def assert_clean_output(content: str, label: str) -> None:
    """Fail closed if any forbidden substring or hardware IP filename survives into public output."""
    violations: list[str] = []
    for tok in FORBIDDEN_SUBSTRINGS:
        if tok in content:
            idx = content.find(tok)
            snippet = content[max(0, idx - 24) : min(len(content), idx + 32)]
            violations.append(f"{label}: contains forbidden token {tok!r} near {snippet!r}")
    ip_hits = IP_FILENAME_RE.findall(content)
    if ip_hits:
        violations.append(f"{label}: contains forbidden IP filenames {ip_hits!r}")
    if violations:
        raise AssertionError("Public hygiene gate failed:\n  - " + "\n  - ".join(violations))


def _obs_deep_link(rel_without_ext: str) -> str:
    encoded_file = urllib.parse.quote(f"Compete-Forge/{rel_without_ext}", safe="")
    return f"obsidian://open?vault=Obsidian%20Vault&file={encoded_file}"


def _display_units(ch: str) -> float:
    return 2.0 if ord(ch) > 127 else 1.05


def _trunc_svg_text(text: str, max_units: float) -> str:
    s = str(text or "").strip()
    total = 0.0
    out: list[str] = []
    for ch in s:
        u = _display_units(ch)
        if total + u > max_units:
            return "".join(out).rstrip() + "…"
        out.append(ch)
        total += u
    return "".join(out)


def _md_links(item: dict[str, Any]) -> str:
    links = []
    if item.get("kb_slug"):
        links.append(f"[KB](docs/kb/{item['kb_slug']}.html)")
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
        1
        for x in items
        if x["status"].startswith(("REGISTERED", "ENROLLED", "IN_PROGRESS", "MVP_READY", "CONCEPT_DRAFTED"))
    )
    grants = sum(1 for x in items if x["status"] == "APPLIED_ROLLING")
    platform = sum(1 for x in items if x["status"] == "ACTIVE_PLATFORM")
    active_roadmaps = [x for x in items if x.get("is_active_ai_competition")]

    lines = [
        "# M6 & AI Engineering Factory — Competition & Project Status Map",
        "",
        f"> **Interactive Live Dashboard**: {data['dashboard_url']}  ",
        f"> **Sanitized Knowledge Base**: [KB Index](docs/kb/index.html) · [Fastest-Maze Methodology](docs/kb/{MAZE_TECH_SLUG}.html)  ",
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
        '  CORE["AI Engineering Factory v2.0<br/>(Frozen Core L1-L3 + L4 Replay + L5 Assay)"] --> EDA["嘉立创 EDA AI 生态热身赛<br/>m6-eda-agent v1.0.0 (SUBMITTED)"]',
        '  CORE --> PLE["Google Kaggle PLE ($400k)<br/>m6-ple-verified-harness (SUBMITTED 6/6)"]',
        '  CORE --> OAW["Open Agentic Web ($10k)<br/>open-agentic-web-hub (SUBMITTED)"]',
        '  CORE --> MS["魔搭 AI 公开赛 2027 Track 4.3<br/>long-horizon-rsi-bench (PUBLIC REPO)"]',
        '  CORE --> DF["Dark Factory Hackathon ($3.5k)<br/>band-dark-factory-exposure (SUBMITTED)"]',
        '  CORE --> PF["Kaggle PetFinder.my ($50k)<br/>petfinder-furgood (SUBMITTED 7/7)"]',
        '  M6["M6 Platform Hardware/FPGA"] --> PCB["PCBWay 9th Contest<br/>(SUBMITTED)"]',
        '  M6 --> HOST["IEEE HOST 2027 GhostGate<br/>(ENROLLED)"]',
        '  M6 --> TINDIE["Tindie AI Hardware 2026<br/>(REGISTERED)"]',
        "```",
        "",
        "## Active AI Competitions — What / Why / How Roadmaps",
        "",
        "| ID | KB Article (`Compete-Forge`) | Director Slug | What / Why / How | Hypothesis A | Fallback Plan | Discrepancy & Maze State |",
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
        kb_slug = it["kb_slug"]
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
            f"| `{it['id']}` | [`{kb_slug}`](docs/kb/{kb_slug}.html) | `{it['director_slug']}` | "
            f"{wwh_cell} | {hyp_cell} | {fb_cell} | {disc_cell} |"
        )

    lines.extend(
        [
            "",
            "## Full Status Matrix",
            "",
            "| Name | Category | Status | Progress | Public Rank / Score | Prize / Grant | Deadline (GMT+8) | Links |",
            "|---|---|---|---:|---|---|---|---|",
        ]
    )
    for it in items:
        st = en_labels.get(it["status"], it["status"])
        if it.get("public_rank"):
            rank_cell = f"**{it['public_rank']}** · {it.get('public_score', '—')}"
        else:
            rank_cell = "—"
        lines.append(
            f"| **{it['name']}** | `{it['category']}` | `{st}` | {it['progress_pct']}% | {rank_cell} | {it['prize_or_grant']} | `{it['deadline_bj']}` | {_md_links(it)} |"
        )
    lines.extend(
        [
            "",
            "## Reproduce / Update",
            "",
            "```bash",
            "python3 scripts/sync_maze_state.py --check",
            "python3 scripts/build_status_map.py",
            "python3 scripts/verify_delivery_gate.py",
            "python3 scripts/verify_kb_parity.py",
            "uv run --with pytest --with playwright pytest -v tests/",
            "```",
            "",
        ]
    )
    out = "\n".join(lines)
    assert_clean_output(out, "README.md")
    return out


# ---------------------------------------------------------------------------
# Sanitized Static Knowledge-Base Markdown -> HTML Generator (docs/kb/*.html)
# ---------------------------------------------------------------------------


def _parse_kb_frontmatter(md_text: str) -> tuple[dict[str, Any], str]:
    lines = md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, md_text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, md_text
    meta: dict[str, Any] = {}
    cur_list_key: str | None = None
    for raw in lines[1:end_idx]:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("- ") and cur_list_key is not None:
            meta[cur_list_key].append(s[2:].strip().strip("\"'"))
            continue
        if ":" in raw and not raw.startswith((" ", "\t")):
            k, rest = raw.split(":", 1)
            k = k.strip()
            rs = rest.strip()
            if not rs:
                meta[k] = []
                cur_list_key = k
            elif rs.startswith("[") and rs.endswith("]"):
                inner = rs[1:-1].strip()
                meta[k] = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()] if inner else []
                cur_list_key = None
            else:
                meta[k] = rs.strip("\"'")
                cur_list_key = None
        else:
            cur_list_key = None
    return meta, "\n".join(lines[end_idx + 1 :])


_INLINE_MATH_RE = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")
_DISPLAY_MATH_INLINE_RE = re.compile(r"\$\$([\s\S]+?)\$\$")
_CURRENCY_SPAN_RE = re.compile(r"^\d[\d,.]*\s*(?:[kKmMbB+]|USD|EUR|GBP|CNY|万|亿)\b")
_LATEX_FALLBACK_SYMBOLS: tuple[tuple[str, str], ...] = (
    (r"\leftarrow", "←"),
    (r"\rightarrow", "→"),
    (r"\leftrightarrow", "↔"),
    (r"\iff", "⟺"),
    (r"\implies", "⟹"),
    (r"\le", "≤"),
    (r"\ge", "≥"),
    (r"\neq", "≠"),
    (r"\approx", "≈"),
    (r"\equiv", "≡"),
    (r"\in", "∈"),
    (r"\notin", "∉"),
    (r"\subset", "⊂"),
    (r"\subseteq", "⊆"),
    (r"\cdot", "·"),
    (r"\times", "×"),
    (r"\pm", "±"),
    (r"\infty", "∞"),
    (r"\sum", "∑"),
    (r"\prod", "∏"),
    (r"\Delta", "Δ"),
    (r"\Omega", "Ω"),
    (r"\Theta", "Θ"),
    (r"\Sigma", "Σ"),
    (r"\alpha", "α"),
    (r"\beta", "β"),
    (r"\gamma", "γ"),
    (r"\delta", "δ"),
    (r"\varepsilon", "ε"),
    (r"\epsilon", "ε"),
    (r"\lambda", "λ"),
    (r"\mu", "μ"),
    (r"\sigma", "σ"),
    (r"\theta", "θ"),
    (r"\phi", "φ"),
    (r"\circ", "°"),
    (r"\quad", " "),
    (r"\qquad", "  "),
    (r"\,", " "),
    (r"\!", ""),
    (r"\ ", " "),
    (r"\_", "_"),
    (r"\{", "{"),
    (r"\}", "}"),
)


def _alpha_marker(idx: int) -> str:
    """Return a digit-free uppercase marker token (never introduces forbidden digits)."""
    chars: list[str] = []
    n = idx
    for _ in range(5):
        chars.append(chr(ord("A") + (n % 26)))
        n //= 26
    return "".join(reversed(chars))


def _is_currency_dollar_span(inner: str) -> bool:
    """Distinguish prose currency spans ($400k ... $150k) from real math ($1.0$, $0$, $10^{-9}$)."""
    if not inner or inner[0].isspace() or inner[-1].isspace():
        return True
    if _CURRENCY_SPAN_RE.match(inner):
        return True
    if re.search(r"[\u4e00-\u9fff]", inner) and "\\" not in inner:
        return True
    # Pure comma-formatted large numbers followed by spaces (e.g. "50,000 and ...")
    if re.match(r"^\d[\d,]*\s+", inner) and not re.search(r"[\\=<>+\-*/^_]", inner):
        return True
    return False


def _render_math_fallback(expr: str, is_display: bool) -> str:
    """Pure-Python readable math fallback when Pandoc is unavailable or fails on an expression."""
    txt = expr.strip()
    txt = re.sub(r"\\(?:text|mathrm|operatorname|texttt)\{([^{}]*)\}", r"\1", txt)
    txt = re.sub(r"\\(?:hat)\{([^{}]*)\}", r"\1\u0302", txt)
    txt = re.sub(r"\\(?:bar)\{([^{}]*)\}", r"\1\u0304", txt)
    for src, dst in _LATEX_FALLBACK_SYMBOLS:
        txt = txt.replace(src, dst)
    esc_txt = html.escape(txt)
    if is_display:
        return f'<div class="kb-math-block"><span class="kb-math-fallback">{esc_txt}</span></div>'
    wide_cls = " is-wide" if len(expr) > 45 else ""
    return f'<span class="kb-math-inline{wide_cls}"><span class="kb-math-fallback">{esc_txt}</span></span>'


def _strip_mathml_semantics(mathml_fragment: str) -> str:
    """Unwrap <semantics> and remove <annotation> TeX source to emit compact MathML Core."""
    cleaned = re.sub(
        r"<semantics\b[^>]*>([\s\S]*?)<annotation\b[^>]*>[\s\S]*?</annotation>\s*</semantics>",
        r"\1",
        mathml_fragment,
    )
    cleaned = re.sub(r"<annotation\b[^>]*>[\s\S]*?</annotation>", "", cleaned)
    return cleaned.strip()


def _wrap_compiled_math(expr: str, is_display: bool, mathml_html: str) -> str:
    if is_display:
        return f'<div class="kb-math-block">{mathml_html}</div>'
    wide_cls = " is-wide" if len(expr) > 45 else ""
    return f'<span class="kb-math-inline{wide_cls}">{mathml_html}</span>'


def _collect_kb_math_exprs(md_body: str) -> list[tuple[bool, str]]:
    """Collect unique (is_display, tex_expr) pairs from a markdown body, skipping code blocks/spans."""
    found: list[tuple[bool, str]] = []
    seen: set[tuple[bool, str]] = set()
    lines = md_body.splitlines()
    in_fence = False
    clean_lines: list[str] = []
    for ln in lines:
        if ln.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            clean_lines.append(ln)
    text = "\n".join(clean_lines)
    # Strip inline backtick code spans before scanning math delimiters
    text_no_code = re.sub(r"`[^`\n]+`", "", text)

    def _add(is_disp: bool, expr_raw: str) -> None:
        expr = expr_raw.strip()
        if not expr:
            return
        key = (is_disp, expr)
        if key not in seen:
            seen.add(key)
            found.append(key)

    for m in _DISPLAY_MATH_INLINE_RE.finditer(text_no_code):
        _add(True, m.group(1))
    text_no_disp = _DISPLAY_MATH_INLINE_RE.sub(" ", text_no_code)
    for m in _INLINE_MATH_RE.finditer(text_no_disp):
        raw_inner = m.group(1)
        if not _is_currency_dollar_span(raw_inner):
            _add(False, raw_inner)
    return found


def _compile_latex_mathml_batch(
    exprs: list[tuple[bool, str]],
) -> dict[tuple[bool, str], str]:
    """Batch-compile all LaTeX expressions into native HTML5 MathML Core via one Pandoc call."""
    cache: dict[tuple[bool, str], str] = {}
    unique: list[tuple[bool, str]] = []
    seen: set[tuple[bool, str]] = set()
    for is_disp, raw_expr in exprs:
        key = (bool(is_disp), raw_expr.strip())
        if not key[1] or key in seen:
            continue
        seen.add(key)
        unique.append(key)
    if not unique:
        return cache

    pandoc_bin = shutil.which("pandoc")
    if not pandoc_bin:
        for key in unique:
            cache[key] = _render_math_fallback(key[1], key[0])
        return cache

    chunks: list[str] = []
    markers: list[tuple[tuple[bool, str], str, str]] = []
    for idx, (is_disp, expr) in enumerate(unique):
        tok = _alpha_marker(idx)
        m_start = f"KBMATH{tok}START"
        m_end = f"KBMATH{tok}END"
        markers.append(((is_disp, expr), m_start, m_end))
        if is_disp:
            chunks.append(f"{m_start}\n\n$$\n{expr}\n$$\n\n{m_end}")
        else:
            chunks.append(f"{m_start} ${expr}$ {m_end}")

    proc = subprocess.run(
        [pandoc_bin, "-f", "markdown+tex_math_dollars", "-t", "html5", "--mathml"],
        input="\n\n".join(chunks),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        for key in unique:
            cache[key] = _render_math_fallback(key[1], key[0])
        return cache

    stdout = proc.stdout
    for key, m_start, m_end in markers:
        is_disp, expr = key
        m = re.search(rf"{m_start}([\s\S]*?){m_end}", stdout)
        if m:
            mm = re.search(r"<math\b[\s\S]*?</math>", m.group(1))
            if mm:
                cache[key] = _wrap_compiled_math(expr, is_disp, _strip_mathml_semantics(mm.group(0)))
                continue
        cache[key] = _render_math_fallback(expr, is_disp)
    return cache


def _resolve_math_html(
    expr: str,
    is_display: bool,
    math_cache: dict[tuple[bool, str], str] | None = None,
) -> str:
    clean = expr.strip()
    key = (bool(is_display), clean)
    if math_cache is not None and key in math_cache:
        return math_cache[key]
    return _render_math_fallback(clean, is_display)


def _render_inline_md(
    text: str,
    known_kb_slugs: set[str],
    math_cache: dict[tuple[bool, str], str] | None = None,
) -> str:
    """Convert inline code, embedded display math, inline math, wikilinks, links, bold, and italic."""
    tokens: list[str] = []

    def _stash(fragment_html: str) -> str:
        idx = len(tokens)
        tokens.append(fragment_html)
        return f"\x00TOK{idx}\x00"

    # 1. Inline code `...`
    s = re.sub(
        r"`([^`]+)`",
        lambda m: _stash(f"<code>{html.escape(m.group(1))}</code>"),
        text,
    )

    # 2. Display math $$...$$ (handles indented equations inside lists / blockquotes)
    s = _DISPLAY_MATH_INLINE_RE.sub(
        lambda m: _stash(_resolve_math_html(m.group(1), True, math_cache)),
        s,
    )

    # 3. Inline math $...$ (preserves $1.0$, $0$, $10^{-9}$ while sparing currency like $50,000 / $400k)
    def _replace_inline_math(m: re.Match[str]) -> str:
        raw_inner = m.group(1)
        if _is_currency_dollar_span(raw_inner):
            return m.group(0)
        return _stash(_resolve_math_html(raw_inner, False, math_cache))

    s = _INLINE_MATH_RE.sub(_replace_inline_math, s)

    # 4. Obsidian wikilinks [[Target|Label]] or [[Target]]
    def _replace_wikilink(m: re.Match[str]) -> str:
        inner = m.group(1)
        if "|" in inner:
            target, label = inner.split("|", 1)
        else:
            target, label = inner, inner
        target_clean = target.strip().split("#", 1)[0].strip()
        base_slug = target_clean.rsplit("/", 1)[-1]
        if base_slug.endswith(".md"):
            base_slug = base_slug[:-3]
        lbl_esc = html.escape(label.strip() or base_slug)
        if base_slug in known_kb_slugs:
            return _stash(f'<a class="kb-wikilink" href="./{html.escape(base_slug)}.html">{lbl_esc}</a>')
        return _stash(f'<span class="kb-wikilink-ref">{lbl_esc}</span>')

    s = re.sub(r"\[\[([^\]]+)\]\]", _replace_wikilink, s)

    # 5. Standard markdown links [label](url)
    def _replace_md_link(m: re.Match[str]) -> str:
        lbl = html.escape(m.group(1))
        url = m.group(2).strip()
        if url.startswith(("http://", "https://", "./", "../", "#", "obsidian://")):
            ext = ' target="_blank" rel="noopener"' if url.startswith(("http://", "https://")) else ""
            return _stash(f'<a href="{html.escape(url)}"{ext}>{lbl}</a>')
        return _stash(f"<span>{lbl}</span>")

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _replace_md_link, s)

    # Escape remaining plain text
    s = html.escape(s)

    # Bold & Italic
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", s)

    # Restore stashed HTML tokens
    for idx, frag in enumerate(tokens):
        s = s.replace(f"\x00TOK{idx}\x00", frag)
    return s


def _split_md_table_row(row_str: str) -> list[str]:
    """Split a Markdown table row on unescaped '|' outside inline code and math spans."""
    s_row = row_str.strip()
    if s_row.startswith("|"):
        s_row = s_row[1:]
    if s_row.endswith("|") and not s_row.endswith("\\|"):
        s_row = s_row[:-1]

    cells: list[str] = []
    buf: list[str] = []
    in_code = False
    in_math = False
    math_delim_len = 0
    k = 0
    length = len(s_row)
    while k < length:
        ch = s_row[k]
        if ch == "\\" and k + 1 < length:
            buf.append(ch)
            buf.append(s_row[k + 1])
            k += 2
            continue
        if ch == "`" and not in_math:
            in_code = not in_code
            buf.append(ch)
            k += 1
            continue
        if ch == "$" and not in_code:
            is_double = k + 1 < length and s_row[k + 1] == "$"
            if not in_math:
                in_math = True
                math_delim_len = 2 if is_double else 1
                buf.append("$$" if is_double else "$")
                k += math_delim_len
                continue
            if math_delim_len == 2 and is_double:
                in_math = False
                math_delim_len = 0
                buf.append("$$")
                k += 2
                continue
            if math_delim_len == 1 and not is_double:
                in_math = False
                math_delim_len = 0
                buf.append("$")
                k += 1
                continue
        if ch == "|" and not in_code and not in_math:
            cells.append("".join(buf).strip())
            buf = []
            k += 1
            continue
        buf.append(ch)
        k += 1
    cells.append("".join(buf).strip())
    return cells


def _render_markdown_body(
    md_body: str,
    known_kb_slugs: set[str],
    math_cache: dict[tuple[bool, str], str] | None = None,
) -> str:
    """Deterministic Markdown-to-HTML converter with MathML support, nested lists, and safe tables."""
    lines = md_body.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    list_item_re = re.compile(r"^( *)(?:([-*+])|(\d+)\.)\s+(.*)$")

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang_tag = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            lang_attr = f' data-lang="{html.escape(lang_tag)}"' if lang_tag else ""
            out.append(f"<pre{lang_attr}><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Display math block $$ ... $$
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                expr = stripped[2:-2].strip()
                out.append(_resolve_math_html(expr, True, math_cache))
                i += 1
                continue
            math_lines: list[str] = [stripped[2:]] if len(stripped) > 2 else []
            i += 1
            while i < n and not lines[i].strip().endswith("$$"):
                math_lines.append(lines[i])
                i += 1
            if i < n:
                tail = lines[i].strip()[:-2].strip()
                if tail:
                    math_lines.append(tail)
                i += 1
            out.append(_resolve_math_html("\n".join(math_lines).strip(), True, math_cache))
            continue

        # Horizontal rule
        if re.fullmatch(r"[-*_]{3,}", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if hm:
            lvl = min(6, len(hm.group(1)))
            out.append(f"<h{lvl}>{_render_inline_md(hm.group(2), known_kb_slugs, math_cache)}</h{lvl}>")
            i += 1
            continue

        # Blockquote / Obsidian Callout
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            callout_m = re.match(r"^\[!([\w-]+)\]\s*(.*)$", q_lines[0].strip()) if q_lines else None
            if callout_m:
                ctype = html.escape(callout_m.group(1).lower())
                ctitle = callout_m.group(2).strip() or callout_m.group(1).upper()
                cbody = "<br />".join(
                    _render_inline_md(x, known_kb_slugs, math_cache) for x in q_lines[1:] if x.strip()
                )
                out.append(
                    f'<div class="kb-callout kb-callout-{ctype}">'
                    f'<div class="kb-callout-title">{_render_inline_md(ctitle, known_kb_slugs, math_cache)}</div>'
                    f'{f"<div class=kb-callout-body>{cbody}</div>" if cbody else ""}'
                    f"</div>"
                )
            else:
                q_html = "<br />".join(_render_inline_md(x, known_kb_slugs, math_cache) for x in q_lines)
                out.append(f"<blockquote>{q_html}</blockquote>")
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1]):
            headers = _split_md_table_row(lines[i])
            i += 2
            body_rows: list[list[str]] = []
            while i < n and "|" in lines[i] and lines[i].strip():
                body_rows.append(_split_md_table_row(lines[i]))
                i += 1
            escaped_pipe = "\\|"
            th_html = "".join(
                f"<th>{_render_inline_md(h.replace(escaped_pipe, '|'), known_kb_slugs, math_cache)}</th>"
                for h in headers
            )
            trs_html = "".join(
                "<tr>"
                + "".join(
                    f"<td>{_render_inline_md(c.replace(escaped_pipe, '|'), known_kb_slugs, math_cache)}</td>"
                    for c in row
                )
                + "</tr>"
                for row in body_rows
            )
            out.append(f'<div class="kb-table-wrap"><table><thead><tr>{th_html}</tr></thead><tbody>{trs_html}</tbody></table></div>')
            continue

        # Unordered / Ordered List (preserves nesting & keeps blank-line-separated items in one <ol>/<ul>)
        lm = list_item_re.match(line)
        if lm:
            base_indent = len(lm.group(1))
            is_ol = lm.group(3) is not None
            tag = "ol" if is_ol else "ul"
            items_html: list[str] = []

            while i < n:
                cur_m = list_item_re.match(lines[i])
                if not cur_m:
                    break
                cur_indent = len(cur_m.group(1))
                cur_is_ol = cur_m.group(3) is not None
                if cur_indent != base_indent or cur_is_ol != is_ol:
                    break

                lead_line = cur_m.group(4)
                i += 1
                sub_lines: list[str] = []
                while i < n:
                    nxt = lines[i]
                    if not nxt.strip():
                        # Look ahead past blank lines to distinguish list gap vs indented sub-paragraph vs end-of-list
                        k = i
                        while k < n and not lines[k].strip():
                            k += 1
                        if k >= n:
                            i = k
                            break
                        peek = lines[k]
                        peek_indent = len(peek) - len(peek.lstrip(" "))
                        if peek_indent > base_indent:
                            sub_lines.append("")
                            i += 1
                            continue
                        break
                    nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                    if nxt_indent > base_indent:
                        sub_lines.append(nxt)
                        i += 1
                        continue
                    break

                if not sub_lines:
                    items_html.append(f"<li>{_render_inline_md(lead_line, known_kb_slugs, math_cache)}</li>")
                else:
                    # Dedent continuation lines relative to their minimum non-blank indentation
                    non_empty = [ln for ln in sub_lines if ln.strip()]
                    min_sub_indent = min(len(ln) - len(ln.lstrip(" ")) for ln in non_empty) if non_empty else 0
                    dedented = [ln[min_sub_indent:] if len(ln) >= min_sub_indent else "" for ln in sub_lines]
                    has_block = any(
                        ln.strip().startswith(("$$", "```", ">", "#")) or list_item_re.match(ln) is not None
                        for ln in dedented
                    )
                    if has_block:
                        # Group leading plain prose lines before the first nested block / list item
                        lead_parts = [lead_line]
                        sub_idx = 0
                        while sub_idx < len(dedented):
                            dl = dedented[sub_idx]
                            dls = dl.strip()
                            if not dls:
                                sub_idx += 1
                                break
                            if dls.startswith(("$$", "```", ">", "#")) or list_item_re.match(dl) is not None:
                                break
                            lead_parts.append(dls)
                            sub_idx += 1
                        lead_html = _render_inline_md(" ".join(lead_parts), known_kb_slugs, math_cache)
                        rest_md = "\n".join(dedented[sub_idx:]).strip()
                        rest_html = _render_markdown_body(rest_md, known_kb_slugs, math_cache) if rest_md else ""
                        items_html.append(f"<li>{lead_html}{rest_html}</li>")
                    else:
                        joined = " ".join([lead_line] + [ln.strip() for ln in dedented if ln.strip()])
                        items_html.append(f"<li>{_render_inline_md(joined, known_kb_slugs, math_cache)}</li>")

                # Skip blank lines ONLY if the next non-blank line continues the same list kind at base_indent
                k = i
                while k < n and not lines[k].strip():
                    k += 1
                if k < n:
                    pm = list_item_re.match(lines[k])
                    if pm and len(pm.group(1)) == base_indent and (pm.group(3) is not None) == is_ol:
                        i = k
                        continue
                break

            out.append(f"<{tag}>{''.join(items_html)}</{tag}>")
            continue

        # Paragraph
        p_lines: list[str] = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("```", "$$", ">", "#"))
            and not list_item_re.match(lines[i])
            and not ("|" in lines[i] and i + 1 < n and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1]))
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_render_inline_md(' '.join(p_lines), known_kb_slugs, math_cache)}</p>")

    return "\n".join(out)


def _kb_page_shell(
    *,
    title: str,
    subtitle: str,
    back_href: str,
    back_label: str,
    obs_href: str | None,
    meta_chips_html: str,
    body_html: str,
) -> str:
    obs_btn = (
        f'<a class="kb-nav-btn kb-obs" href="{html.escape(obs_href)}">Obsidian 打开 ↗</a>'
        if obs_href
        else ""
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#090d16" />
  <link rel="icon" href="data:," />
  <title>{html.escape(title)} — Compete-Forge 知识库</title>
  <style>
    :root {{ --bg:#090d16; --card:#111827; --panel:#0d1424; --border:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --purple:#a78bfa; --danger:#f87171; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.68; overflow-x:hidden; }}
    .kb-topbar {{ position:sticky; top:0; z-index:20; background:rgba(9,13,22,.94); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px); border-bottom:1px solid var(--border); padding:10px 18px; display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; }}
    .kb-nav-group {{ display:flex; gap:8px; flex-wrap:wrap; align-items:center; }}
    .kb-nav-btn {{ font-size:12.5px; font-weight:600; padding:6px 12px; border-radius:8px; background:#0f172a; color:var(--accent); text-decoration:none; border:1px solid #334155; display:inline-flex; align-items:center; min-height:34px; }}
    .kb-nav-btn:hover {{ background:#1e293b; border-color:var(--accent); }}
    .kb-nav-btn.kb-back {{ background:rgba(52,211,153,.14); color:var(--ok); border-color:rgba(52,211,153,.4); }}
    .kb-nav-btn.kb-obs {{ background:rgba(167,139,250,.14); color:#c4b5fd; border-color:rgba(167,139,250,.4); }}
    .kb-wrap {{ max-width:980px; margin:0 auto; padding:24px 18px 72px; min-width:0; }}
    .kb-hero {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:20px; margin-bottom:20px; min-width:0; }}
    .kb-hero h1 {{ margin:0 0 6px; font-size:22px; color:var(--text); overflow-wrap:anywhere; line-height:1.35; }}
    .kb-sub {{ font-size:13px; color:var(--muted); margin-bottom:12px; overflow-wrap:anywhere; }}
    .kb-meta-chips {{ display:flex; flex-wrap:wrap; gap:8px; font-size:12px; }}
    .kb-chip {{ padding:3px 9px; border-radius:999px; background:#0f172a; border:1px solid #334155; color:#cbd5e1; overflow-wrap:anywhere; }}
    .kb-chip strong {{ color:var(--accent); }}
    .kb-article {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:24px; min-width:0; max-width:100%; overflow-wrap:anywhere; }}
    .kb-article h1, .kb-article h2, .kb-article h3, .kb-article h4 {{ color:var(--text); margin-top:1.35em; margin-bottom:0.5em; line-height:1.35; }}
    .kb-article h1 {{ font-size:20px; border-bottom:1px solid var(--border); padding-bottom:8px; margin-top:0; }}
    .kb-article h2 {{ font-size:17px; color:var(--accent); border-bottom:1px solid #1e293b; padding-bottom:6px; }}
    .kb-article h3 {{ font-size:15px; color:var(--ok); }}
    .kb-article p {{ margin:0.65em 0; color:#e2e8f0; font-size:14.5px; }}
    .kb-article ul, .kb-article ol {{ margin:0.55em 0 0.85em; padding-left:22px; color:#cbd5e1; font-size:14.5px; }}
    .kb-article li > ul, .kb-article li > ol {{ margin:0.4em 0 0.35em; padding-left:20px; }}
    .kb-article li {{ margin-bottom:7px; }}
    .kb-article a {{ color:var(--accent); text-decoration:none; border-bottom:1px dashed rgba(56,189,248,.45); }}
    .kb-article a:hover {{ color:#7dd3fc; }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:0.86em; color:#e2e8f0; background:#0b1220; padding:2px 6px; border-radius:5px; border:1px solid #1e293b; overflow-wrap:anywhere; }}
    pre {{ background:#0b1220; border:1px solid #1e293b; border-radius:10px; padding:14px; overflow-x:auto; max-width:100%; -webkit-overflow-scrolling:touch; }}
    pre code {{ background:transparent; border:none; padding:0; font-size:12.5px; white-space:pre; }}
    math {{ font-family:"STIX Two Math","Cambria Math","Latin Modern Math","Noto Sans Math","Apple Symbols",math,serif; color:#ede9fe; font-size:1.05em; }}
    math[display="block"] {{ font-size:1.12em; color:#f5f3ff; }}
    .kb-math-inline {{ color:#ede9fe; background:rgba(167,139,250,.1); border:1px solid rgba(167,139,250,.28); border-radius:5px; padding:1px 5px; display:inline; }}
    .kb-math-inline.is-wide {{ display:inline-block; max-width:100%; overflow-x:auto; overflow-y:hidden; vertical-align:middle; -webkit-overflow-scrolling:touch; }}
    .kb-math-block {{ display:block; background:rgba(167,139,250,.08); border:1px solid rgba(167,139,250,.3); border-radius:10px; padding:14px 16px; margin:12px 0; max-width:100%; overflow-x:auto; overflow-y:hidden; -webkit-overflow-scrolling:touch; text-align:center; }}
    .kb-math-block math {{ display:inline-block; min-width:min-content; }}
    .kb-math-fallback {{ font-family:"STIX Two Math","Cambria Math",ui-monospace,Menlo,serif; color:#ede9fe; font-size:0.96em; }}
    blockquote {{ margin:12px 0; padding:10px 14px; border-left:3px solid var(--accent); background:#0d1424; border-radius:0 8px 8px 0; color:#cbd5e1; font-size:13.5px; }}
    .kb-callout {{ margin:14px 0; padding:12px 15px; border-radius:10px; background:#0d1424; border:1px solid #334155; border-left:4px solid var(--accent); }}
    .kb-callout-abstract, .kb-callout-tip {{ border-left-color:var(--ok); }}
    .kb-callout-warning, .kb-callout-caution {{ border-left-color:var(--warn); }}
    .kb-callout-title {{ font-weight:700; font-size:13.5px; color:var(--accent); margin-bottom:4px; }}
    .kb-callout-body {{ font-size:13.5px; color:#e2e8f0; }}
    .kb-table-wrap {{ overflow-x:auto; margin:12px 0; max-width:100%; border:1px solid var(--border); border-radius:10px; -webkit-overflow-scrolling:touch; }}
    table {{ width:100%; min-width:520px; border-collapse:collapse; font-size:13px; background:#0d1424; }}
    th, td {{ padding:9px 11px; border-bottom:1px solid #1e293b; text-align:left; vertical-align:top; }}
    th {{ background:#111827; color:var(--accent); font-weight:700; }}
    .kb-wikilink-ref {{ color:#c4b5fd; font-weight:600; }}
    .kb-index-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr)); gap:14px; }}
    .kb-idx-card {{ background:#0d1424; border:1px solid var(--border); border-radius:12px; padding:15px; display:flex; flex-direction:column; gap:8px; min-width:0; }}
    .kb-idx-card h3 {{ margin:0; font-size:15px; color:var(--text); overflow-wrap:anywhere; }}
    .kb-idx-meta {{ font-size:12px; color:var(--muted); display:flex; flex-wrap:wrap; gap:8px; }}
    .kb-idx-links {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:auto; padding-top:6px; }}
    .kb-fab-top {{ position:fixed; right:14px; bottom:calc(16px + env(safe-area-inset-bottom)); z-index:30; width:42px; height:42px; border-radius:50%; background:rgba(15,23,42,.92); color:var(--accent); border:1px solid rgba(56,189,248,.45); display:flex; align-items:center; justify-content:center; text-decoration:none; font-size:18px; font-weight:800; box-shadow:0 8px 20px rgba(0,0,0,.45); }}
    .kb-fab-top:hover {{ background:#1e293b; }}
    hr {{ border:none; border-top:1px solid var(--border); margin:18px 0; }}
    @media (max-width:768px) {{
      .kb-topbar {{ flex-wrap:nowrap; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; padding:8px 12px; gap:6px; }}
      .kb-topbar::-webkit-scrollbar {{ display:none; }}
      .kb-nav-group {{ flex-wrap:nowrap; flex-shrink:0; gap:6px; }}
      .kb-nav-btn {{ white-space:nowrap; min-height:36px; padding:6px 10px; font-size:12px; }}
      .kb-wrap {{ padding:14px 12px calc(68px + env(safe-area-inset-bottom)); }}
      .kb-hero {{ padding:14px; border-radius:12px; margin-bottom:14px; }}
      .kb-hero h1 {{ font-size:18.5px; }}
      .kb-sub {{ font-size:12.5px; margin-bottom:10px; }}
      .kb-article {{ padding:14px; border-radius:12px; }}
      .kb-article h1 {{ font-size:17.5px; }}
      .kb-article h2 {{ font-size:15.5px; }}
      .kb-article h3 {{ font-size:14.5px; }}
      .kb-article p, .kb-article ul, .kb-article ol {{ font-size:14.5px; }}
      .kb-article ul, .kb-article ol {{ padding-left:18px; }}
      .kb-math-block {{ padding:11px 10px; text-align:left; }}
      math[display="block"] {{ font-size:1.0em; }}
    }}
    @media (max-width:520px) {{
      .kb-wrap {{ padding:12px 10px calc(68px + env(safe-area-inset-bottom)); }}
      .kb-article, .kb-hero {{ padding:12px; }}
    }}
  </style>
</head>
<body id="top">
  <nav class="kb-topbar" aria-label="Knowledge Base Navigation">
    <div class="kb-nav-group">
      <a class="kb-nav-btn kb-back" href="{html.escape(back_href)}">{html.escape(back_label)}</a>
      <a class="kb-nav-btn" href="./index.html">📚 知识库目录</a>
      <a class="kb-nav-btn" href="./{MAZE_TECH_SLUG}.html">🧭 Fastest-Maze 方法论</a>
    </div>
    <div class="kb-nav-group">
      {obs_btn}
    </div>
  </nav>
  <main class="kb-wrap">
    <header class="kb-hero">
      <h1>{html.escape(title)}</h1>
      <div class="kb-sub">{html.escape(subtitle)}</div>
      <div class="kb-meta-chips">{meta_chips_html}</div>
    </header>
    <article class="kb-article">
      {body_html}
    </article>
  </main>
  <a class="kb-fab-top" href="#top" aria-label="返回顶部">↑</a>
</body>
</html>
"""


def _fallback_kb_markdown(item: dict[str, Any]) -> str:
    rm = item["roadmap"]
    wwh = (rm.get("what_why_how_i18n") or {}).get("zh") or rm["what_why_how"]
    maze = rm["maze_state"]
    return "\n".join(
        [
            f"# { _item_field(item, 'name', 'zh') }",
            "",
            f"- **WHAT**: {wwh.get('what', '')}",
            f"- **WHY**: {wwh.get('why', '')}",
            f"- **HOW**: {wwh.get('how', '')}",
            f"- **当前迷宫节点**: `{maze.get('current_node')}` · 主力分支 `{maze.get('active_branch')}`",
        ]
    )


def build_kb_pages(
    data: dict[str, Any],
    kb_root: pathlib.Path = DEFAULT_KB_ROOT,
) -> dict[str, str]:
    """Generate sanitized static HTML reader pages for all 12 competitions, Fastest-Maze, referenced KB cards, and index."""
    active_items = [it for it in data["items"] if it.get("is_active_ai_competition")]

    # Collect all referenced Vault .md paths from decisions[].kb_nodes[] and analysis_docs[]
    extra_vault_refs: dict[str, str] = {}  # html_name -> rel_md_path
    for it in active_items:
        for nd in (it.get("roadmap") or {}).get("nodes") or []:
            for dec in nd.get("decisions") or []:
                for rel in dec.get("kb_nodes") or []:
                    rel_s = str(rel).strip()
                    if not rel_s or rel_s.startswith("dr:"):
                        continue
                    hname = _kb_rel_to_html_name(rel_s)
                    if hname in extra_vault_refs and extra_vault_refs[hname] != rel_s:
                        raise ValueError(f"KB slug collision for {hname}: {extra_vault_refs[hname]} vs {rel_s}")
                    extra_vault_refs[hname] = rel_s
                for doc in dec.get("analysis_docs") or []:
                    doc_s = str(doc).strip()
                    if not doc_s or doc_s.startswith("dr:") or not doc_s.endswith(".md"):
                        continue
                    hname = _kb_rel_to_html_name(doc_s)
                    if hname in extra_vault_refs and extra_vault_refs[hname] != doc_s:
                        raise ValueError(f"KB slug collision for {hname}: {extra_vault_refs[hname]} vs {doc_s}")
                    extra_vault_refs[hname] = doc_s

    comp_html_names = {f"{it['kb_slug']}.html" for it in active_items if it.get("kb_slug")}
    known_slugs = (
        {str(it["kb_slug"]) for it in active_items if it.get("kb_slug")}
        | {MAZE_TECH_SLUG}
        | {h[:-5] for h in extra_vault_refs}
    )
    pages: dict[str, str] = {}

    # Two-pass render: load all KB bodies first and batch-compile LaTeX formulas into MathML Core
    comp_records: list[tuple[dict[str, Any], dict[str, Any], str]] = []
    for it in active_items:
        kb_slug = str(it["kb_slug"])
        md_path = kb_root / "competitions" / f"{kb_slug}.md"
        raw_md = md_path.read_text(encoding="utf-8") if md_path.is_file() else _fallback_kb_markdown(it)
        fm, body = _parse_kb_frontmatter(sanitize_public_text(raw_md))
        comp_records.append((it, fm, body))

    tech_path = kb_root / "techniques" / f"{MAZE_TECH_SLUG}.md"
    if tech_path.is_file():
        tech_raw = tech_path.read_text(encoding="utf-8")
    else:
        tech_raw = "# Fastest-Maze 最短路径竞赛迭代管理与偏差校准方法论\n\n基于 S1 可行性预研门禁、A* 优先级排序与 EWMA 偏差校准的竞赛迭代状态机。"
    tech_fm, tech_body = _parse_kb_frontmatter(sanitize_public_text(tech_raw))

    extra_records: list[tuple[str, str, dict[str, Any], str]] = []
    for hname, rel_md in sorted(extra_vault_refs.items()):
        if hname in comp_html_names or hname == f"{MAZE_TECH_SLUG}.html":
            continue
        md_file = kb_root / rel_md
        raw_md = (
            md_file.read_text(encoding="utf-8")
            if md_file.is_file()
            else f"# {pathlib.PurePosixPath(rel_md).stem}\n\nReferenced knowledge node `{rel_md}`."
        )
        fm, body = _parse_kb_frontmatter(sanitize_public_text(raw_md))
        extra_records.append((hname, rel_md, fm, body))

    all_math_exprs: list[tuple[bool, str]] = []
    for _it, _fm, body in comp_records:
        all_math_exprs.extend(_collect_kb_math_exprs(body))
    all_math_exprs.extend(_collect_kb_math_exprs(tech_body))
    for _hname, _rel_md, _fm, body in extra_records:
        all_math_exprs.extend(_collect_kb_math_exprs(body))
    math_cache = _compile_latex_mathml_batch(all_math_exprs)

    # 1. 12 Competition KB reader pages
    for it, fm, body in comp_records:
        iid = str(it["id"])
        kb_slug = str(it["kb_slug"])
        name_zh = _item_field(it, "name", "zh")
        maze = it["roadmap"]["maze_state"]
        chips = [
            ("竞赛 ID", iid),
            ("知识库 Slug", kb_slug),
            ("平台", _item_field(it, "platform", "zh")),
            ("奖金池", _item_field(it, "prize_or_grant", "zh")),
            ("迷宫节点", str(maze.get("current_node") or "—")),
            ("主力分支", str(maze.get("active_branch") or "—")),
            ("更新日期", str(fm.get("updated_at") or data.get("updated_at") or "")),
        ]
        chips_html = "".join(
            f'<span class="kb-chip"><strong>{html.escape(k)}:</strong> {html.escape(v)}</span>'
            for k, v in chips
            if v
        )
        body_html = _render_markdown_body(body, known_slugs, math_cache=math_cache)
        page_html = _kb_page_shell(
            title=name_zh,
            subtitle="Compete-Forge 脱敏静态知识库 · 与多轴技术路线树及 Fastest-Maze 状态机实时联动",
            back_href=f"../index.html#roadmap-{iid}",
            back_label="← 返回该赛题三区看板",
            obs_href=_obs_deep_link(f"competitions/{kb_slug}"),
            meta_chips_html=chips_html,
            body_html=body_html,
        )
        page_html = sanitize_public_text(page_html)
        assert_clean_output(page_html, f"docs/kb/{kb_slug}.html")
        pages[f"{kb_slug}.html"] = page_html

    # 2. Fastest-Maze Methodology KB reader page
    tech_title = str(tech_fm.get("title") or "Fastest-Maze 最短路径竞赛迭代管理与偏差校准方法论")
    tech_chips = "".join(
        f'<span class="kb-chip"><strong>{html.escape(k)}:</strong> {html.escape(v)}</span>'
        for k, v in (
            ("类型", "核心方法论 (Technique)"),
            ("状态", str(tech_fm.get("status") or "verified")),
            ("适用范围", "全部 12 场现役 AI 竞赛"),
            ("更新日期", str(tech_fm.get("updated_at") or "2026-12-26")),
        )
    )
    tech_html = _kb_page_shell(
        title=tech_title,
        subtitle="包含 S1 选路前可行性预研门禁、A* 校准增益选路、EWMA 乐观偏差修正与 K=2 防空转剪枝回退",
        back_href="../index.html#roadmaps",
        back_label="← 返回路线图总览看板",
        obs_href=_obs_deep_link(f"techniques/{MAZE_TECH_SLUG}"),
        meta_chips_html=tech_chips,
        body_html=_render_markdown_body(tech_body, known_slugs, math_cache=math_cache),
    )
    tech_html = sanitize_public_text(tech_html)
    assert_clean_output(tech_html, f"docs/kb/{MAZE_TECH_SLUG}.html")
    pages[f"{MAZE_TECH_SLUG}.html"] = tech_html

    # 3. Referenced techniques / anti-patterns / playbooks / retrospectives / solutions KB cards
    extra_cards_meta: list[tuple[str, str, str, str]] = []
    for hname, rel_md, fm, body in extra_records:
        doc_title = str(fm.get("title") or pathlib.PurePosixPath(rel_md).stem)
        doc_cat = pathlib.PurePosixPath(rel_md).parts[0] if "/" in rel_md else "kb"
        rel_no_ext = rel_md[:-3] if rel_md.endswith(".md") else rel_md
        chips_html = "".join(
            f'<span class="kb-chip"><strong>{html.escape(k)}:</strong> {html.escape(v)}</span>'
            for k, v in (
                ("目录分类", doc_cat),
                ("Vault 路径", rel_md),
                ("状态", str(fm.get("status") or "verified")),
                ("更新日期", str(fm.get("updated_at") or data.get("updated_at") or "")),
            )
            if v
        )
        doc_html = _kb_page_shell(
            title=doc_title,
            subtitle=f"Compete-Forge 脱敏知识节点 ({rel_md}) · 支持技术路线图追溯直达",
            back_href="../index.html#roadmaps",
            back_label="← 返回竞赛三区看板",
            obs_href=_obs_deep_link(rel_no_ext),
            meta_chips_html=chips_html,
            body_html=_render_markdown_body(body, known_slugs, math_cache=math_cache),
        )
        doc_html = sanitize_public_text(doc_html)
        assert_clean_output(doc_html, f"docs/kb/{hname}")
        pages[hname] = doc_html
        extra_cards_meta.append((hname, doc_title, doc_cat, rel_no_ext))

    # 4. docs/kb/index.html directory page
    cards_html_list: list[str] = [
        f"""<div class="kb-idx-card">
          <h3>🧭 {html.escape(tech_title)}</h3>
          <div class="kb-idx-meta"><span>核心方法论</span> · <span>7 态闭环 + S1 可行性预研门禁</span></div>
          <div class="kb-idx-links">
            <a class="kb-nav-btn" href="./{MAZE_TECH_SLUG}.html">📖 阅读方法论</a>
            <a class="kb-nav-btn kb-obs" href="{html.escape(_obs_deep_link(f'techniques/{MAZE_TECH_SLUG}'))}">Obsidian ↗</a>
          </div>
        </div>"""
    ]
    for it in active_items:
        iid = str(it["id"])
        kb_slug = str(it["kb_slug"])
        maze = it["roadmap"]["maze_state"]
        cards_html_list.append(
            f"""<div class="kb-idx-card">
              <h3>{html.escape(_item_field(it, "name", "zh"))}</h3>
              <div class="kb-idx-meta">
                <span>平台: <strong>{html.escape(_item_field(it, "platform", "zh"))}</strong></span>
                <span>奖金: <strong>{html.escape(_item_field(it, "prize_or_grant", "zh"))}</strong></span>
                <span>节点: <code>{html.escape(str(maze.get("current_node") or "—"))}</code></span>
              </div>
              <div class="kb-idx-links">
                <a class="kb-nav-btn" href="./{html.escape(kb_slug)}.html">📖 阅读知识库</a>
                <a class="kb-nav-btn kb-back" href="../index.html#roadmap-{html.escape(iid)}">🌳 三区看板</a>
                <a class="kb-nav-btn kb-obs" href="{html.escape(_obs_deep_link(f'competitions/{kb_slug}'))}">Obsidian ↗</a>
              </div>
            </div>"""
        )
    for hname, doc_title, doc_cat, rel_no_ext in extra_cards_meta:
        cards_html_list.append(
            f"""<div class="kb-idx-card">
              <h3>📄 {html.escape(doc_title)}</h3>
              <div class="kb-idx-meta"><span>分类: <strong>{html.escape(doc_cat)}</strong></span> · <code>{html.escape(hname)}</code></div>
              <div class="kb-idx-links">
                <a class="kb-nav-btn" href="./{html.escape(hname)}">📖 阅读文档</a>
                <a class="kb-nav-btn kb-obs" href="{html.escape(_obs_deep_link(rel_no_ext))}">Obsidian ↗</a>
              </div>
            </div>"""
        )

    idx_chips = (
        f'<span class="kb-chip"><strong>现役赛题文档:</strong> {len(active_items)} 篇</span>'
        f'<span class="kb-chip"><strong>关联知识节点:</strong> {len(extra_cards_meta) + 1} 篇</span>'
        f'<span class="kb-chip"><strong>脱敏校验:</strong> 已通过零路径/零隐私门禁</span>'
    )
    index_html = _kb_page_shell(
        title="Compete-Forge 竞赛知识库总览目录",
        subtitle="12 场现役 AI 竞赛完整技术档案与 Fastest-Maze 迭代方法论（支持网页直读与 Obsidian 桌面深链）",
        back_href="../index.html",
        back_label="← 返回 M6 竞赛进度总看板",
        obs_href=None,
        meta_chips_html=idx_chips,
        body_html=f'<div class="kb-index-grid">{"".join(cards_html_list)}</div>',
    )
    index_html = sanitize_public_text(index_html)
    assert_clean_output(index_html, "docs/kb/index.html")
    pages["index.html"] = index_html

    return pages


# ---------------------------------------------------------------------------
# SSR Render Helpers for docs/index.html (Bespoke Fishbone + 7-State Maze FSM)
# ---------------------------------------------------------------------------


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
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if isinstance(val, int):
            s = str(val)
        else:
            s = f"{val:.{digits}f}".rstrip("0").rstrip(".")
        return sanitize_public_text(s)
    return sanitize_public_text(str(val))


def _node_status_colors(status: str) -> tuple[str, str]:
    """Return (stroke_hex, fill_tint_rgba) for SVG node cards."""
    st = status.upper()
    if st == "ACTIVE":
        return "#34d399", "rgba(52,211,153,0.12)"
    if st in {"VERIFIED_ADVANCE", "TRIED_HOLD"}:
        return "#22d3ee", "rgba(34,211,238,0.11)"
    if st == "BACKTRACKED":
        return "#fbbf24", "rgba(251,191,36,0.11)"
    if st in {"PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE"}:
        return "#f87171", "rgba(248,113,113,0.10)"
    return "#38bdf8", "rgba(56,189,248,0.10)"


def _feas_color(verdict: str) -> str:
    v = verdict.upper()
    if v == "FEASIBLE":
        return "#34d399"
    if v == "INFEASIBLE":
        return "#f87171"
    if v == "SATURATED":
        return "#fbbf24"
    return "#38bdf8"


def _node_verdict_code(node: dict[str, Any]) -> str:
    fs = node.get("feasibility_study")
    if isinstance(fs, dict) and fs.get("verdict"):
        return str(fs["verdict"]).upper()
    st = str(node.get("status") or "OPEN").upper()
    if st in {"ACTIVE", "VERIFIED_ADVANCE"}:
        return "FEASIBLE"
    if st == "SATURATED":
        return "SATURATED"
    if st in {"PRUNED_DEAD_END", "PROVED_IMPOSSIBLE"}:
        return "INFEASIBLE"
    return "NEEDS_CHECK"


AXIS_COLORS = ("#38bdf8", "#34d399", "#a78bfa", "#fbbf24", "#22d3ee")


def _render_route_tree_stage(item: dict[str, Any], lang: str = "zh") -> str:
    """Render how-only Multi-Axis Technical Route Tree SVG + R1 traceability inspector drawer."""
    dt = I18N[lang]["diagram"]
    ns_labels = NODE_STATUS_LABELS[lang]
    f_short = FEASIBILITY_SHORT[lang]
    rm = item["roadmap"]
    iid = str(item["id"])
    comp_name = _item_field(item, "name", lang)

    nodes = list(rm.get("nodes") or [])
    nodes_by_id = {str(n["id"]): n for n in nodes if isinstance(n, dict) and n.get("id")}
    rt = rm.get("route_tree") or {}
    axes = list(rt.get("axes") or [])
    if not axes:
        axes = [
            {
                "axis_id": "axis_how_primary",
                "discipline": "how_methodology",
                "label": {"zh": "主线技术求解轴", "en": "Primary Technical Axis"},
                "target_subproblems": [],
                "node_ids": [str(n["id"]) for n in nodes if n.get("id")],
            }
        ]

    prob_group = _loc(rt.get("problem_group"), lang, comp_name)
    pub_rank = _item_field(item, "public_rank", lang)
    pub_score = _item_field(item, "public_score", lang)
    live_badge = (
        f"{pub_rank} · {pub_score or ''}".strip(" ·")
        if pub_rank
        else f"{STATUS_LABELS[lang].get(item['status'], item['status'])} ({item.get('progress_pct', 0)}%)"
    )

    vw = 1160
    cur_y = 78
    axis_layouts: list[tuple[dict[str, Any], int, int, list[dict[str, Any]], int]] = []
    for idx, ax in enumerate(axes):
        ax_nodes = [nodes_by_id[str(nid)] for nid in (ax.get("node_ids") or []) if str(nid) in nodes_by_id]
        rows = max(1, (len(ax_nodes) + 3) // 4)
        lane_h = 20 + rows * 106
        axis_layouts.append((ax, idx, cur_y, ax_nodes, lane_h))
        cur_y += lane_h + 14

    vh = _safe_coord(max(240, cur_y + 10))
    last_mid_y = _safe_coord(axis_layouts[-1][2] + 56) if axis_layouts else 120

    svg_parts: list[str] = [
        f'<svg class="route-tree-svg" data-comp-id="{html.escape(iid)}" data-tree-semantics="how-only" viewBox="0 0 {vw} {vh}" role="img" aria-label="{html.escape(comp_name)} Technical Route Tree">',
        f'  <g class="rt-root">'
        f'<rect x="24" y="14" width="1112" height="50" rx="11" fill="#0d1b2a" stroke="#38bdf8" stroke-width="1.8"/>'
        f'<text x="40" y="32" fill="#38bdf8" font-size="10" font-weight="800">{html.escape(dt["rtRootLbl"])}</text>'
        f'<text x="40" y="51" fill="#f8fafc" font-size="12.5" font-weight="800">{html.escape(_trunc_svg_text(prob_group, 72))}</text>'
        f'<text x="1120" y="43" text-anchor="end" fill="#34d399" font-size="11" font-weight="700">{html.escape(_trunc_svg_text(live_badge, 28))}</text>'
        f"</g>",
        f'  <line x1="40" y1="64" x2="40" y2="{last_mid_y}" stroke="#334155" stroke-width="2.5"/>',
    ]

    for ax, ax_idx, y_top, ax_nodes, lane_h in axis_layouts:
        ax_id = str(ax.get("axis_id") or f"axis_{ax_idx}")
        ax_col = AXIS_COLORS[ax_idx % len(AXIS_COLORS)]
        ax_label = _loc(ax.get("label"), lang, ax_id)
        disc = str(ax.get("discipline") or "methodology")
        targets = ", ".join(str(t) for t in (ax.get("target_subproblems") or [])[:3])
        mid_y = _safe_coord(y_top + 54)

        svg_parts.append(
            f'  <g class="rt-axis" data-axis-id="{html.escape(ax_id)}" data-axis-semantics="how">'
            f'<rect x="52" y="{_safe_coord(y_top)}" width="1084" height="{_safe_coord(lane_h)}" rx="12" fill="rgba(15,23,42,0.58)" stroke="{ax_col}" stroke-opacity="0.32" stroke-width="1.2"/>'
            f'<line x1="40" y1="{mid_y}" x2="64" y2="{mid_y}" stroke="{ax_col}" stroke-width="2.2"/>'
            f'<circle cx="40" cy="{mid_y}" r="4" fill="{ax_col}"/>'
            f'<rect x="64" y="{_safe_coord(y_top + 10)}" width="206" height="88" rx="10" fill="#0b1220" stroke="{ax_col}" stroke-width="1.7"/>'
            f'<text x="74" y="{_safe_coord(y_top + 26)}" fill="{ax_col}" font-size="9.5" font-weight="800">{html.escape(dt["rtHowTag"])} · {html.escape(_trunc_svg_text(disc, 18))}</text>'
            f'<text x="74" y="{_safe_coord(y_top + 46)}" fill="#f8fafc" font-size="11.2" font-weight="700">{html.escape(_trunc_svg_text(ax_label, 25))}</text>'
            f'<text x="74" y="{_safe_coord(y_top + 66)}" fill="#94a3b8" font-size="9.5">{html.escape(dt["rtTargetsLbl"])}: {html.escape(_trunc_svg_text(targets or "—", 22))}</text>'
            f'<text x="74" y="{_safe_coord(y_top + 84)}" fill="{ax_col}" font-size="9.5" font-weight="600">{len(ax_nodes)} nodes</text>'
            f"</g>"
        )

        for n_idx, node in enumerate(ax_nodes):
            row_i = n_idx // 4
            col_i = n_idx % 4
            cx = _safe_coord(290 + col_i * 212)
            cy = _safe_coord(y_top + 10 + row_i * 106)
            cw = 196
            ch = 90
            nid = str(node["id"])
            st = str(node.get("status") or "OPEN").upper()
            verdict = _node_verdict_code(node)
            stroke_col, fill_tint = _node_status_colors(st)
            f_col = _feas_color(verdict)
            stage_num = int(node.get("stage_order") or 1)
            st_lbl = ns_labels.get(st, st)
            f_lbl = f_short.get(verdict, verdict)
            is_tried = bool(node.get("tried"))
            dash = "" if is_tried else ' stroke-dasharray="5 3"'
            full_title = _loc(node.get("title"), lang, nid)
            full_vtag = _loc(node.get("verdict_tag"), lang, _loc(node.get("short_summary"), lang, ""))
            short_title = _trunc_svg_text(full_title, 25)
            short_vtag = _trunc_svg_text(full_vtag, 26)
            badge_txt = _trunc_svg_text(f"S{stage_num} · {st_lbl}", 14)

            if col_i == 0 and row_i == 0:
                svg_parts.append(
                    f'  <line x1="270" y1="{mid_y}" x2="{cx}" y2="{_safe_coord(cy + 44)}" stroke="{stroke_col}" stroke-width="1.8"{dash}/>'
                )
            elif col_i > 0:
                prev_x = _safe_coord(290 + (col_i - 1) * 212 + cw)
                line_y = _safe_coord(cy + 44)
                svg_parts.append(
                    f'  <line x1="{prev_x}" y1="{line_y}" x2="{cx}" y2="{line_y}" stroke="{stroke_col}" stroke-width="1.8"{dash}/>'
                )
            else:
                svg_parts.append(
                    f'  <path d="M 270 {mid_y} L 280 {mid_y} L 280 {_safe_coord(cy + 44)} L {cx} {_safe_coord(cy + 44)}" fill="none" stroke="{stroke_col}" stroke-width="1.8"{dash}/>'
                )

            svg_parts.append(
                f'  <g class="rt-node status-{html.escape(st)} feas-{html.escape(verdict)}" '
                f'data-rt-node-id="{html.escape(nid)}" data-comp-id="{html.escape(iid)}" '
                f'data-axis-id="{html.escape(ax_id)}" data-tried="{"true" if is_tried else "false"}" '
                f'tabindex="0" role="button" aria-label="{html.escape(full_title)} — {html.escape(full_vtag)}">'
                f"<title>{html.escape(full_title)} | {html.escape(f_lbl)} | {html.escape(full_vtag)}</title>"
                f'<rect class="rt-card-bg" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="10" fill="#0f172a" stroke="{stroke_col}" stroke-width="1.7"{dash}/>'
                f'<rect x="{cx}" y="{cy}" width="{cw}" height="22" rx="10" fill="{fill_tint}"/>'
                f'<text x="{_safe_coord(cx + 8)}" y="{_safe_coord(cy + 15)}" fill="{stroke_col}" font-size="9.5" font-weight="700">{html.escape(badge_txt)}</text>'
                f'<text x="{_safe_coord(cx + cw - 8)}" y="{_safe_coord(cy + 15)}" text-anchor="end" fill="{f_col}" font-size="9" font-weight="800">[{html.escape(f_lbl)}]</text>'
                f'<text x="{_safe_coord(cx + 8)}" y="{_safe_coord(cy + 41)}" fill="#f8fafc" font-size="11" font-weight="700">{html.escape(short_title)}</text>'
                f'<text x="{_safe_coord(cx + 8)}" y="{_safe_coord(cy + 61)}" fill="#cbd5e1" font-size="9.8">{html.escape(short_vtag)}</text>'
                f'<text x="{_safe_coord(cx + 8)}" y="{_safe_coord(cy + 79)}" fill="{ax_col}" font-size="9" font-weight="600">{len(node.get("decisions") or [])} dec · {len(node.get("evidence_entries") or [])} ev</text>'
                f"</g>"
            )

    svg_parts.append("</svg>")
    svg_html = "\n".join(svg_parts)
    toolbar_title = dt["rtToolbarTpl"].format(ax=len(axes), nd=len(nodes))

    return f"""<div class="svg-stage-wrap rt-stage-wrap" data-stage-kind="route-tree" data-comp-id="{html.escape(iid)}">
      <div class="svg-toolbar">
        <span class="svg-toolbar-title">{html.escape(toolbar_title)}</span>
        <div class="svg-zoom-controls">
          <button type="button" class="svg-ctrl-btn" data-zoom-act="out" aria-label="{html.escape(dt['zoomOut'])}">−</button>
          <span class="svg-zoom-readout" data-zoom-readout>100%</span>
          <button type="button" class="svg-ctrl-btn" data-zoom-act="in" aria-label="{html.escape(dt['zoomIn'])}">+</button>
          <button type="button" class="svg-ctrl-btn" data-zoom-act="reset">{html.escape(dt["zoomReset"])}</button>
          <button type="button" class="svg-ctrl-btn svg-fullscreen-btn" data-zoom-act="fullscreen">{html.escape(dt["fullscreen"])}</button>
        </div>
      </div>
      <div class="mobile-scroll-hint">{html.escape(dt["mobileScrollHint"])}</div>
      <div class="svg-viewport" data-zoom="1" data-pan-x="0" data-pan-y="0">
        <div class="svg-canvas">{svg_html}</div>
      </div>
      <div class="rt-inspector" id="rt-inspector-{html.escape(iid)}" data-comp-id="{html.escape(iid)}" data-selected-node="">
        <div class="rt-inspector-hint">{html.escape(dt["rtHint"])}</div>
      </div>
    </div>"""


def _render_node_traceability_html(node: dict[str, Any], lang: str) -> str:
    """Render R1 decision traceability chain + 4-dimension structured evidence for a node."""
    tr = I18N[lang]["trace"]
    det_t = I18N[lang]["details"]
    decisions = list(node.get("decisions") or [])
    ev_entries = list(node.get("evidence_entries") or [])

    if decisions:
        dec_cards = []
        for dec in decisions:
            did = str(dec.get("decision_id") or "")
            rid = str(dec.get("round_id") or "")
            step = str(dec.get("step") or "")
            action = str(dec.get("decision") or "")
            outcome = str(dec.get("outcome") or "")
            rat = _loc(dec.get("rationale"), lang, "")
            sess = str(dec.get("session_id") or "")
            src = str(dec.get("source") or "")
            kb_links = []
            for kb_rel in dec.get("kb_nodes") or []:
                rel_s = str(kb_rel).strip()
                hname = _kb_rel_to_html_name(rel_s)
                rel_no_ext = rel_s[:-3] if rel_s.endswith(".md") else rel_s
                kb_links.append(
                    f'<a class="kb-link trace-kb-link" href="./kb/{html.escape(hname)}">{html.escape(rel_s)}</a>'
                    f'<a class="kb-obs-link" href="{html.escape(_obs_deep_link(rel_no_ext))}" title="Obsidian">↗</a>'
                )
            doc_chips = []
            for adoc in dec.get("analysis_docs") or []:
                doc_s = str(adoc).strip()
                if doc_s.startswith("dr:"):
                    doc_chips.append(f'<span class="trace-doc-pill">DR: <code>{html.escape(doc_s[3:])}</code></span>')
                elif doc_s.endswith(".md"):
                    dh = _kb_rel_to_html_name(doc_s)
                    doc_chips.append(f'<a class="kb-link trace-doc-link" href="./kb/{html.escape(dh)}">{html.escape(doc_s)}</a>')
                else:
                    doc_chips.append(f'<span class="trace-doc-pill"><code>{html.escape(doc_s)}</code></span>')

            dec_cards.append(
                f"""<div class="trace-dec-card">
                  <div class="trace-dec-top">
                    <code>{html.escape(did)}</code>
                    <span class="trace-round-pill">{html.escape(rid)}</span>
                    <span class="trace-act-pill">{html.escape(action)}</span>
                  </div>
                  <div class="trace-row"><strong>{html.escape(tr["step"])}:</strong> {html.escape(step)}</div>
                  <div class="trace-row"><strong>{html.escape(tr["outcome"])}:</strong> {html.escape(outcome)}</div>
                  <div class="trace-row"><strong>{html.escape(tr["rationale"])}:</strong> {html.escape(rat)}</div>
                  <div class="trace-row"><strong>{html.escape(tr["sessionSource"])}:</strong> <code>{html.escape(sess)}</code> ({html.escape(src)})</div>
                  <div class="trace-row trace-links-row"><strong>{html.escape(tr["kbNodes"])}:</strong> <span class="trace-chips">{"".join(kb_links)}</span></div>
                  <div class="trace-row trace-links-row"><strong>{html.escape(tr["analysisDocs"])}:</strong> <span class="trace-chips">{"".join(doc_chips)}</span></div>
                </div>"""
            )
        dec_html = "".join(dec_cards)
    else:
        dec_html = f'<div class="muted">{html.escape(tr["noDecisions"])}</div>'

    ev_html = ""
    if ev_entries:
        ev_cards = []
        for ev in ev_entries:
            dim = str(ev.get("dimension") or "")
            dim_lbl = det_t.get(dim, dim)
            ev_cards.append(
                f"""<div class="trace-ev-card">
                  <div class="trace-ev-head">
                    <span class="trace-dim-lbl">{html.escape(dim_lbl)}</span>
                    <span class="trace-basis-pill">{html.escape(str(ev.get("basis") or ""))}</span>
                  </div>
                  <p class="trace-ev-claim">{html.escape(str(ev.get("claim") or ""))}</p>
                  <div class="trace-ev-meta"><strong>{html.escape(tr["citation"])}:</strong> <code>{html.escape(str(ev.get("citation") or ""))}</code></div>
                  <div class="trace-ev-meta"><strong>{html.escape(tr["derivation"])}:</strong> {html.escape(str(ev.get("derivation_or_empirical_link") or ""))}</div>
                </div>"""
            )
        ev_html = f"""<div class="trace-block">
          <div class="rm-sub-lbl">{html.escape(tr["evidenceTitle"])}</div>
          <div class="trace-ev-grid">{"".join(ev_cards)}</div>
        </div>"""

    return f"""<div class="rt-trace-wrap">
      <div class="trace-block">
        <div class="rm-sub-lbl">{html.escape(tr["decisionsTitle"])}</div>
        <div class="trace-dec-grid">{dec_html}</div>
      </div>
      {ev_html}
    </div>"""


def _derive_live_fsm_state(maze: dict[str, Any]) -> tuple[str, str | None]:
    """Return (primary_live_state, secondary_live_state) among S0..S6."""
    reopen_rec = bool(maze.get("reopen_phase0_recommended"))
    active_edge = maze.get("active_edge_id") if "active_edge_id" in maze else maze.get("active_branch")
    edges = maze.get("edges") or []
    streak = int(maze.get("zero_gain_streak") or 0)
    discs = maze.get("discrepancies") or []

    if reopen_rec and not active_edge:
        return "S0", None
    active_obj = next((e for e in edges if str(e.get("edge_id") or "") == str(active_edge or "")), None)
    if active_obj and str(active_obj.get("feasibility_status") or "").upper() == "UNVERIFIED":
        return "S1", None
    if streak >= 1 and len(discs) > 0:
        return "S4", ("S3" if active_edge else None)
    if active_edge:
        return "S3", ("S4" if len(discs) > 0 else None)
    return "S2", None


def _render_fsm_inspector_body(item: dict[str, Any], state_code: str, lang: str) -> str:
    """Render live competition-specific details for state S0..S6 inside the FSM inspector."""
    mt = I18N[lang]["maze"]
    ns_labels = NODE_STATUS_LABELS[lang]
    fl_labels = FEASIBILITY_LABELS[lang]
    rm = item["roadmap"]
    maze = rm["maze_state"]
    nodes = list(rm.get("nodes") or [])
    edges = list(maze.get("edges") or [])
    st_meta = mt["fsmStates"].get(state_code, {"code": state_code, "name": state_code, "desc": ""})
    wwh = (rm.get("what_why_how_i18n") or {}).get(lang) or rm["what_why_how"]
    active_edge = maze.get("active_edge_id") if "active_edge_id" in maze else maze.get("active_branch")
    fallback_edge = maze.get("fallback_edge_id") if "fallback_edge_id" in maze else maze.get("fallback_branch")

    rows_html = ""
    if state_code == "S0":
        rows_html = (
            f'<div class="fsm-insp-grid">'
            f'<div class="fsm-insp-card"><strong>{html.escape(mt["currentNode"])}:</strong> <code>{html.escape(str(maze.get("current_node") or "—"))}</code></div>'
            f'<div class="fsm-insp-card"><strong>WHAT:</strong> {html.escape(str(wwh.get("what") or "—"))}</div>'
            f'<div class="fsm-insp-card"><strong>WHY:</strong> {html.escape(str(wwh.get("why") or "—"))}</div>'
            f'<div class="fsm-insp-card"><strong>HOW:</strong> {html.escape(str(wwh.get("how") or "—"))}</div>'
            f"</div>"
        )
    elif state_code == "S1":
        cards = []
        for nd in sorted(nodes, key=lambda x: int(x.get("stage_order") or 0)):
            verdict = _node_verdict_code(nd)
            fs = nd.get("feasibility_study") or {}
            fs_txt = _loc(fs, lang, "—")
            v_lbl = fl_labels.get(verdict, verdict)
            cards.append(
                f'<div class="fsm-insp-card">'
                f'<div class="fsm-insp-card-top"><strong>{html.escape(_loc(nd.get("title"), lang, str(nd.get("id"))))}</strong>'
                f'<span class="rm-feas-badge feas-{html.escape(verdict.lower())}">{html.escape(v_lbl)}</span></div>'
                f"<p>{html.escape(fs_txt)}</p>"
                f"</div>"
            )
        rows_html = f'<div class="fsm-insp-grid">{"".join(cards)}</div>'
    elif state_code == "S2":
        ranked = sorted(edges, key=lambda e: -float(e.get("priority") or 0.0))
        cards = []
        for e in ranked:
            eid = str(e.get("edge_id") or "")
            st = str(e.get("status") or "OPEN")
            feas = str(e.get("feasibility_status") or "UNVERIFIED").upper()
            role = (
                f' <span class="maze-fb-badge">{html.escape(mt["fallbackBadge"])}</span>'
                if fallback_edge and eid == str(fallback_edge)
                else ""
            )
            cards.append(
                f'<div class="fsm-insp-card">'
                f'<div class="fsm-insp-card-top"><code>{html.escape(eid)}</code>{role}'
                f'<span class="rm-feas-badge feas-{html.escape(feas.lower())}">{html.escape(fl_labels.get(feas, feas))}</span></div>'
                f'<div class="maze-edge-metrics">'
                f'<span>{html.escape(mt["priority"])}: <strong>{html.escape(_fmt_num(e.get("priority"), 4))}</strong></span>'
                f'<span>{html.escape(mt["deltaSCal"])}: <strong>{html.escape(_fmt_num(e.get("delta_s_cal"), 4))}</strong></span>'
                f'<span>{html.escape(mt["cost"])}: <strong>{html.escape(_fmt_num(e.get("estimated_cost"), 2))}</strong></span>'
                f'<span>{html.escape(ns_labels.get(st, st))}</span>'
                f"</div></div>"
            )
        rows_html = f'<div class="fsm-insp-grid">{"".join(cards)}</div>'
    elif state_code == "S3":
        act_e = next((e for e in edges if str(e.get("edge_id") or "") == str(active_edge or "")), None)
        if act_e:
            go_g = _loc(act_e.get("go_gate_i18n"), lang, str(act_e.get("go_gate") or "—"))
            kill_g = _loc(act_e.get("kill_gate_i18n"), lang, str(act_e.get("kill_gate") or "—"))
            desc = _loc(act_e.get("description_i18n"), lang, str(act_e.get("description") or ""))
            rows_html = (
                f'<div class="fsm-insp-grid">'
                f'<div class="fsm-insp-card"><strong>{html.escape(mt["activeBranch"])}:</strong> <code>{html.escape(str(active_edge))}</code><p>{html.escape(desc)}</p></div>'
                f'<div class="fsm-insp-card"><strong>{html.escape(mt["goGate"])}:</strong> <p>{html.escape(go_g)}</p></div>'
                f'<div class="fsm-insp-card"><strong>{html.escape(mt["killGate"])}:</strong> <p>{html.escape(kill_g)}</p></div>'
                f'<div class="fsm-insp-card"><strong>{html.escape(mt["streak"])}:</strong> <p>{int(maze.get("zero_gain_streak") or 0)} / 2</p></div>'
                f"</div>"
            )
        else:
            rows_html = f'<p class="muted">{html.escape(mt["reopenWarning"])}</p>'
    elif state_code == "S4":
        discs = maze.get("discrepancies") or []
        calib = maze.get("calibration_by_family") or {}
        if discs:
            d_cards = "".join(
                f'<div class="fsm-insp-card">'
                f'<div class="fsm-insp-card-top"><strong>{html.escape(str(d.get("round_id") or "—"))}</strong>'
                f'<code>{html.escape(str(d.get("edge_id") or ""))}</code>'
                f'<span class="disc-delta">{html.escape(mt["signedDelta"])}: {html.escape(_fmt_num(d.get("signed_delta"), 6))}</span></div>'
                f'<p>{html.escape(mt["predicted"])}: <strong>{html.escape(_fmt_num(d.get("predicted_score"), 6))}</strong> · '
                f'{html.escape(mt["actual"])}: <strong>{html.escape(_fmt_num(d.get("actual_score"), 6))}</strong></p>'
                f'<p>{html.escape(_loc(d.get("root_cause_i18n"), lang, str(d.get("root_cause") or "—")))}</p>'
                f"</div>"
                for d in discs
            )
            c_txt = ", ".join(
                f"{fam}: bias={_fmt_num(info.get('bias'), 6)}"
                for fam, info in calib.items()
                if isinstance(info, dict)
            )
            c_card = f'<div class="fsm-insp-card"><strong>{html.escape(mt["ewmaBias"])}:</strong> <p>{html.escape(c_txt or "0")}</p></div>'
            rows_html = f'<div class="fsm-insp-grid">{d_cards}{c_card}</div>'
        else:
            rows_html = f'<div class="fsm-insp-card"><p>{html.escape(mt["noDisc"])}</p></div>'
    elif state_code == "S5":
        dead_nodes = [
            nd
            for nd in nodes
            if str(nd.get("status") or "") in {"PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE", "BACKTRACKED"}
        ]
        if dead_nodes:
            cards = "".join(
                f'<div class="fsm-insp-card">'
                f'<div class="fsm-insp-card-top"><strong>{html.escape(_loc(nd.get("title"), lang, str(nd.get("id"))))}</strong>'
                f'<span class="rm-verdict-pill">{html.escape(_loc(nd.get("verdict_tag"), lang, ""))}</span></div>'
                f'<p>{html.escape(_loc((nd.get("details") or {}).get("results"), lang, _loc(nd.get("short_summary"), lang, "")))}</p>'
                f"</div>"
                for nd in dead_nodes
            )
            rows_html = f'<div class="fsm-insp-grid">{cards}</div>'
        else:
            rows_html = '<div class="fsm-insp-card"><p>0</p></div>'
    else:  # S6
        best_s = _fmt_num(maze.get("best_verified_score"), 6)
        targ_s = _fmt_num(maze.get("target_score"), 6)
        adv_nodes = [nd for nd in nodes if str(nd.get("status") or "") in {"VERIFIED_ADVANCE", "ACTIVE"}]
        adv_html = "".join(
            f'<div class="fsm-insp-card"><strong>{html.escape(_loc(nd.get("title"), lang, str(nd.get("id"))))}:</strong> '
            f'<p>{html.escape(_loc(nd.get("verdict_tag"), lang, ""))} — {html.escape(_loc(nd.get("short_summary"), lang, ""))}</p></div>'
            for nd in adv_nodes
        )
        rows_html = (
            f'<div class="fsm-insp-grid">'
            f'<div class="fsm-insp-card"><strong>{html.escape(mt["bestTarget"])}:</strong> <code>{html.escape(best_s)} → {html.escape(targ_s)}</code></div>'
            f"{adv_html}</div>"
        )

    return (
        f'<div class="fsm-insp-head">'
        f'<div><span class="fsm-state-pill">{html.escape(st_meta["code"])}</span> '
        f'<strong>{html.escape(st_meta["name"])}</strong> — <span class="muted">{html.escape(st_meta["desc"])}</span></div>'
        f'<span class="fsm-insp-tip">{html.escape(mt["inspectorHint"])}</span>'
        f"</div>{rows_html}"
    )


def _render_maze_fsm_stage(item: dict[str, Any], lang: str = "zh") -> str:
    """Render per-competition interactive zoomable 7-state Fastest-Maze SVG with S1 Feasibility Gate."""
    dt = I18N[lang]["diagram"]
    mt = I18N[lang]["maze"]
    rm = item["roadmap"]
    maze = rm["maze_state"]
    iid = str(item["id"])
    comp_name = _item_field(item, "name", lang)

    edges = list(maze.get("edges") or [])
    nodes = list(rm.get("nodes") or [])
    discs = list(maze.get("discrepancies") or [])
    calib = maze.get("calibration_by_family") or {}
    streak = int(maze.get("zero_gain_streak") or 0)
    active_edge = maze.get("active_edge_id") if "active_edge_id" in maze else maze.get("active_branch")
    fallback_edge = maze.get("fallback_edge_id") if "fallback_edge_id" in maze else maze.get("fallback_branch")
    current_node = str(maze.get("current_node") or "—")

    n_feas = sum(1 for e in edges if str(e.get("feasibility_status") or "").upper() == "FEASIBLE")
    n_infeas = sum(1 for e in edges if str(e.get("feasibility_status") or "").upper() == "INFEASIBLE")
    n_unv = sum(1 for e in edges if str(e.get("feasibility_status") or "").upper() not in {"FEASIBLE", "INFEASIBLE"})
    n_open = sum(1 for e in edges if str(e.get("status") or "") == "OPEN")
    n_pruned = max(
        len(maze.get("pruned_dead_ends") or []),
        sum(1 for nd in nodes if str(nd.get("status") or "") in {"PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE"}),
    )

    primary_st, secondary_st = _derive_live_fsm_state(maze)
    sts = mt["fsmStates"]
    arr = mt["fsmArrows"]

    s0_sub = _trunc_svg_text(current_node, 22)
    s1_sub = _trunc_svg_text(mt["fsmCountsTpl"].format(f=n_feas, inf=n_infeas, u=n_unv), 26)
    s2_sub = _trunc_svg_text(mt["fsmOpenTpl"].format(o=n_open, fb=str(fallback_edge or "—")[:14]), 25)
    s3_sub = _trunc_svg_text(f"{str(active_edge or '—')[:16]} · {mt['fsmStreakTpl'].format(k=streak)}", 28)
    s4_sub = _trunc_svg_text(mt["fsmDiscTpl"].format(d=len(discs), c=len(calib)), 28)
    s5_sub = _trunc_svg_text(mt["fsmPrunedTpl"].format(p=n_pruned), 30)
    s6_sub = _trunc_svg_text(f"{_fmt_num(maze.get('best_verified_score'), 4)} → {_fmt_num(maze.get('target_score'), 4)}", 28)

    # Clean non-overlapping coordinates (verified 0 occurrences of 176 or 186!)
    state_boxes = [
        ("S0", 24, 52, 160, 74, "#38bdf8", s0_sub),
        ("S1", 214, 52, 184, 74, "#fbbf24", s1_sub),
        ("S2", 430, 52, 174, 74, "#a78bfa", s2_sub),
        ("S3", 636, 52, 204, 74, "#34d399", s3_sub),
        ("S4", 872, 52, 224, 74, "#22d3ee", s4_sub),
        ("S5", 412, 208, 256, 74, "#f87171", s5_sub),
        ("S6", 872, 208, 224, 74, "#34d399", s6_sub),
    ]

    mid_Id = html.escape(iid)
    svg_lines: list[str] = [
        f'<svg class="maze-fsm-svg" data-comp-id="{mid_Id}" data-live-state="{primary_st}" viewBox="0 0 1120 308" role="img" aria-label="{html.escape(comp_name)} Fastest-Maze State Machine">',
        f"""  <defs>
    <marker id="arr-ok-{mid_Id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399"/>
    </marker>
    <marker id="arr-cyan-{mid_Id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
    </marker>
    <marker id="arr-red-{mid_Id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#f87171"/>
    </marker>
    <marker id="arr-warn-{mid_Id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/>
    </marker>
  </defs>""",
        # S0 -> S1
        f'  <line x1="184" y1="89" x2="212" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-{mid_Id})"/>',
        # S1 -> S2 (Feasible green gate pass)
        f'  <line x1="398" y1="89" x2="428" y2="89" stroke="#34d399" stroke-width="2.2" marker-end="url(#arr-ok-{mid_Id})"/>',
        f'  <text x="413" y="44" text-anchor="middle" fill="#34d399" font-size="9.5" font-weight="700">{html.escape(arr["s1_s2"])}</text>',
        # S1 -> S5 (Infeasible / Saturated red dashed pre-study prune)
        f'  <path d="M 306 126 L 306 236 L 410 236" fill="none" stroke="#f87171" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr-red-{mid_Id})"/>',
        f'  <text x="302" y="196" text-anchor="end" fill="#fca5a5" font-size="9.5" font-weight="700">{html.escape(arr["s1_s5"])}</text>',
        # S2 -> S3
        f'  <line x1="604" y1="89" x2="634" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-{mid_Id})"/>',
        # S3 -> S4
        f'  <line x1="840" y1="89" x2="870" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-{mid_Id})"/>',
        # S4 -> S6 (New Best verified advance)
        f'  <line x1="984" y1="126" x2="984" y2="206" stroke="#34d399" stroke-width="2.2" marker-end="url(#arr-ok-{mid_Id})"/>',
        f'  <text x="994" y="168" fill="#34d399" font-size="9.5" font-weight="700">{html.escape(arr["s4_s6"])}</text>',
        # S4 -> S5 (Stalled / K=2 circuit breaker)
        f'  <path d="M 912 126 L 912 164 L 624 164 L 624 206" fill="none" stroke="#fbbf24" stroke-width="2" marker-end="url(#arr-warn-{mid_Id})"/>',
        f'  <text x="768" y="156" text-anchor="middle" fill="#fde68a" font-size="9.5" font-weight="700">{html.escape(arr["s4_s5"])}</text>',
        # S5 -> S2 (Pivot to Fallback)
        f'  <line x1="516" y1="208" x2="516" y2="128" stroke="#38bdf8" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr-cyan-{mid_Id})"/>',
        f'  <text x="510" y="168" text-anchor="end" fill="#7dd3fc" font-size="9.5" font-weight="700">{html.escape(arr["s5_s2"])}</text>',
        # S5 -> S0 (Frontier exhausted -> Reopen Phase 0)
        f'  <path d="M 412 264 L 104 264 L 104 128" fill="none" stroke="#a78bfa" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#arr-cyan-{mid_Id})"/>',
        f'  <text x="256" y="282" text-anchor="middle" fill="#c4b5fd" font-size="9.5" font-weight="600">{html.escape(arr["s5_s0"])}</text>',
    ]

    for scode, bx, by, bw, bh, bcol, bsub in state_boxes:
        is_cur = scode == primary_st
        is_sec = scode == secondary_st
        cls = "fsm-node" + (" is-current" if is_cur else "") + (" is-secondary" if is_sec else "")
        sw = "2.8" if is_cur else ("2.1" if is_sec else "1.6")
        bg = "#132238" if is_cur else "#0f172a"
        st_info = sts[scode]
        live_pill = ""
        if is_cur:
            live_pill = (
                f'<rect x="{_safe_coord(bx + bw - 56)}" y="{_safe_coord(by + 7)}" width="48" height="16" rx="8" fill="{bcol}"/>'
                f'<text x="{_safe_coord(bx + bw - 32)}" y="{_safe_coord(by + 18)}" text-anchor="middle" fill="#06121e" font-size="9" font-weight="800">{html.escape(dt["fsmLiveBadge"])}</text>'
            )
        elif is_sec:
            live_pill = (
                f'<rect x="{_safe_coord(bx + bw - 56)}" y="{_safe_coord(by + 7)}" width="48" height="16" rx="8" fill="rgba(52,211,153,0.22)" stroke="#34d399" stroke-width="1"/>'
                f'<text x="{_safe_coord(bx + bw - 32)}" y="{_safe_coord(by + 18)}" text-anchor="middle" fill="#34d399" font-size="8.8" font-weight="700">{html.escape(dt["fsmSubLiveBadge"])}</text>'
            )
        svg_lines.append(
            f'  <g class="{cls}" data-fsm-state="{scode}" data-comp-id="{mid_Id}" tabindex="0" role="button" aria-label="{html.escape(scode + " " + st_info["name"])}">'
            f"<title>{html.escape(scode)}: {html.escape(st_info['name'])} — {html.escape(st_info['desc'])}</title>"
            f'<rect class="fsm-box" x="{_safe_coord(bx)}" y="{_safe_coord(by)}" width="{_safe_coord(bw)}" height="{_safe_coord(bh)}" rx="11" fill="{bg}" stroke="{bcol}" stroke-width="{sw}"/>'
            f'<text x="{_safe_coord(bx + 10)}" y="{_safe_coord(by + 20)}" fill="{bcol}" font-size="10.5" font-weight="800">{scode}</text>'
            f"{live_pill}"
            f'<text x="{_safe_coord(bx + 10)}" y="{_safe_coord(by + 41)}" fill="#f8fafc" font-size="11.5" font-weight="700">{html.escape(_trunc_svg_text(st_info["name"], 22))}</text>'
            f'<text x="{_safe_coord(bx + 10)}" y="{_safe_coord(by + 60)}" fill="#cbd5e1" font-size="9.8">{html.escape(bsub)}</text>'
            f"</g>"
        )

    svg_lines.append("</svg>")
    fsm_svg = "\n".join(svg_lines)
    inspector_html = _render_fsm_inspector_body(item, primary_st, lang)

    return f"""<div class="svg-stage-wrap fsm-stage-wrap" data-stage-kind="fsm" data-comp-id="{mid_Id}">
      <div class="svg-toolbar">
        <span class="svg-toolbar-title">{html.escape(dt["fsmToolbar"])}</span>
        <div class="svg-zoom-controls">
          <button type="button" class="svg-ctrl-btn" data-zoom-act="out" aria-label="{html.escape(dt['zoomOut'])}">−</button>
          <span class="svg-zoom-readout" data-zoom-readout>100%</span>
          <button type="button" class="svg-ctrl-btn" data-zoom-act="in" aria-label="{html.escape(dt['zoomIn'])}">+</button>
          <button type="button" class="svg-ctrl-btn" data-zoom-act="reset">{html.escape(dt["zoomReset"])}</button>
          <button type="button" class="svg-ctrl-btn svg-fullscreen-btn" data-zoom-act="fullscreen">{html.escape(dt["fullscreen"])}</button>
        </div>
      </div>
      <div class="mobile-scroll-hint">{html.escape(dt["mobileScrollHint"])}</div>
      <div class="svg-viewport" data-zoom="1" data-pan-x="0" data-pan-y="0">
        <div class="svg-canvas">{fsm_svg}</div>
      </div>
      <div class="fsm-inspector is-open" id="fsm-inspector-{mid_Id}" data-comp-id="{mid_Id}" data-active-state="{primary_st}">
        {inspector_html}
      </div>
    </div>"""


def _render_node_detail_body_inner(
    node: dict[str, Any],
    math_map: dict[str, dict[str, Any]],
    lang: str,
) -> str:
    """Shared 7-field + unique math explainer renderer for both node cards and Fishbone inspector."""
    det_t = I18N[lang]["details"]
    fl_labels = FEASIBILITY_LABELS[lang]
    details = node.get("details") or {}
    verdict = _node_verdict_code(node)
    feas_obj = node.get("feasibility_study") or {}
    feas_text = _loc(feas_obj, lang, "—")
    feas_lbl = fl_labels.get(verdict, verdict)

    seven_fields = [
        ("problem_analysis", det_t["problem_analysis"], html.escape(_loc(details.get("problem_analysis"), lang, "—"))),
        (
            "feasibility_study",
            det_t["feasibility_study"],
            f'<span class="rm-feas-badge feas-{html.escape(verdict.lower())}">{html.escape(feas_lbl)}</span> {html.escape(feas_text)}',
        ),
        ("approach_route", det_t["approach_route"], html.escape(_loc(details.get("approach_route"), lang, "—"))),
        (
            "difficulties_bottlenecks",
            det_t["difficulties_bottlenecks"],
            html.escape(_loc(details.get("difficulties_bottlenecks"), lang, "—")),
        ),
        (
            "theoretical_bounds",
            det_t["theoretical_bounds"],
            html.escape(_loc(details.get("theoretical_bounds"), lang, "—")),
        ),
        ("results", det_t["results"], html.escape(_loc(details.get("results"), lang, "—"))),
        ("reasons", det_t["reasons"], html.escape(_loc(details.get("reasons"), lang, "—"))),
    ]
    detail_items_html = "".join(
        f"""<div class="rm-detail-item field-{html.escape(key)}">
          <dt>{html.escape(label)}</dt>
          <dd>{val_html}</dd>
        </div>"""
        for key, label, val_html in seven_fields
    )

    refs = [str(r) for r in (node.get("formula_refs") or []) if str(r) in math_map]
    math_chips_html = ""
    if refs:
        chips = "".join(
            f"""<div class="rm-math-chip" data-math-ref="{html.escape(r)}">
              <div class="rm-math-chip-head">
                <strong>{html.escape(_loc(math_map[r].get("concept"), lang, r))}</strong>
                <code>{html.escape(str(math_map[r].get("formula") or ""))}</code>
              </div>
              <p>{html.escape(_loc(math_map[r].get("plain_meaning"), lang, ""))}</p>
              <p class="rm-math-why"><strong>{html.escape(det_t["whyItMatters"])}:</strong> {html.escape(_loc(math_map[r].get("why_it_matters"), lang, ""))}</p>
            </div>"""
            for r in refs
        )
        math_chips_html = f"""<div class="rm-linked-math">
          <div class="rm-sub-lbl">{html.escape(det_t["linkedMath"])}</div>
          <div class="rm-math-chips">{chips}</div>
        </div>"""

    trace_html = _render_node_traceability_html(node, lang)
    return f'<dl class="rm-node-details">{detail_items_html}</dl>{trace_html}{math_chips_html}'


def _render_node_card(
    comp_id: str,
    node: dict[str, Any],
    math_map: dict[str, dict[str, Any]],
    lang: str,
) -> str:
    t = I18N[lang]
    rm_t = t["roadmaps"]
    ns_labels = NODE_STATUS_LABELS[lang]
    fl_labels = FEASIBILITY_LABELS[lang]

    nid = str(node["id"])
    status = str(node.get("status") or "OPEN")
    verdict = _node_verdict_code(node)
    tried_bool = bool(node.get("tried"))
    tried_str = "true" if tried_bool else "false"
    tried_lbl = rm_t["triedBadge"] if tried_bool else rm_t["untriedBadge"]
    status_lbl = ns_labels.get(status, status)
    feas_lbl = fl_labels.get(verdict, verdict)
    title = _loc(node.get("title"), lang, nid)
    summary = _loc(node.get("short_summary"), lang, "")
    vtag = _loc(node.get("verdict_tag"), lang, "")
    stage = node.get("stage_order", 1)
    body_id = f"node-body-{comp_id}-{nid}"

    vtag_html = f'<span class="rm-verdict-pill">{html.escape(vtag)}</span>' if vtag else ""
    inner_body = _render_node_detail_body_inner(node, math_map, lang)

    return f"""<div class="rm-node status-{html.escape(status)} tried-{tried_str}" data-node-id="{html.escape(nid)}" data-status="{html.escape(status)}" data-feasibility="{html.escape(verdict)}">
      <button type="button" class="rm-node-toggle" aria-expanded="false" aria-controls="{html.escape(body_id)}" data-comp-id="{html.escape(comp_id)}" data-node-id="{html.escape(nid)}">
        <span class="rm-node-head">
          <span class="rm-node-badges">
            <span class="rm-stage-badge">{html.escape(rm_t["stagePrefix"])} {html.escape(str(stage))}</span>
            <span class="rm-tried-badge tried-{tried_str}">{html.escape(tried_lbl)}</span>
            <span class="rm-node-status st-{html.escape(status.lower())}">{html.escape(status_lbl)}</span>
            <span class="rm-feas-badge feas-{html.escape(verdict.lower())}">{html.escape(feas_lbl)}</span>
            {vtag_html}
          </span>
          <span class="rm-node-action">{html.escape(rm_t["expandNode"])} +</span>
        </span>
        <span class="rm-node-title">{html.escape(title)}</span>
        <span class="rm-node-summary">{html.escape(summary)}</span>
      </button>
      <div id="{html.escape(body_id)}" class="rm-node-body" hidden>
        {inner_body}
      </div>
    </div>"""


def _render_maze_edge_card(
    edge: dict[str, Any],
    fallback_edge: Any,
    pruned_reasons: dict[str, str],
    mt: dict[str, Any],
    ns_labels: dict[str, str],
    fl_labels: dict[str, str],
    lang: str,
) -> str:
    eid = str(edge.get("edge_id") or "")
    status = str(edge.get("status") or "OPEN")
    feas = str(edge.get("feasibility_status") or "UNVERIFIED").upper()
    feas_lbl = fl_labels.get(feas, feas)
    feas_note = _loc(edge.get("feasibility_notes_i18n"), lang, str(edge.get("feasibility_notes") or ""))
    desc = _loc(edge.get("description_i18n"), lang, str(edge.get("description") or eid))
    is_fb = bool(fallback_edge and eid == str(fallback_edge))
    status_text = ns_labels.get(status, status)
    go_gate = _loc(edge.get("go_gate_i18n"), lang, str(edge.get("go_gate") or ""))
    kill_gate = _loc(edge.get("kill_gate_i18n"), lang, str(edge.get("kill_gate") or ""))
    prune_reason = pruned_reasons.get(eid, "")

    fb_html = f'<span class="maze-fb-badge">{html.escape(mt["fallbackBadge"])}</span>' if is_fb else ""
    feas_note_html = (
        f'<div class="maze-gate"><strong>{html.escape(mt["feasNoteLbl"])}:</strong> {html.escape(feas_note)}</div>'
        if feas_note
        else ""
    )
    go_html = f'<div class="maze-gate"><strong>{html.escape(mt["goGate"])}:</strong> {html.escape(go_gate)}</div>' if go_gate else ""
    kill_html = f'<div class="maze-gate"><strong>{html.escape(mt["killGate"])}:</strong> {html.escape(kill_gate)}</div>' if kill_gate else ""
    prune_html = (
        f'<div class="maze-prune-reason"><strong>{html.escape(mt["pruneReason"])}:</strong> {html.escape(prune_reason)}</div>'
        if (status == "PRUNED_DEAD_END" and prune_reason)
        else ""
    )

    return f"""<div class="maze-edge-card edge-status-{html.escape(status)}" data-edge-id="{html.escape(eid)}" data-edge-status="{html.escape(status)}" data-feasibility-status="{html.escape(feas)}">
      <div class="maze-edge-top">
        <code class="maze-edge-id">{html.escape(eid)}</code>
        <div class="maze-edge-badges">
          {fb_html}
          <span class="rm-feas-badge feas-{html.escape(feas.lower())}">{html.escape(feas_lbl)}</span>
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
      {feas_note_html}
      {go_html}
      {kill_html}
      {prune_html}
    </div>"""


def _render_maze_section(item: dict[str, Any], lang: str) -> str:
    t = I18N[lang]
    mt = t["maze"]
    ns_labels = NODE_STATUS_LABELS[lang]
    fl_labels = FEASIBILITY_LABELS[lang]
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
        f"{mt['activeBranch']}: {active_edge or mt['noneVal']} · {mt['fallbackBranch']}: {fallback_edge or mt['noneVal']}",
    )
    advisory_text = _loc(maze.get("advisory_i18n"), lang, "") or str(maze.get("advisory") or "")
    edges = list(maze.get("edges") or [])

    pruned_reasons: dict[str, str] = {}
    for pd in maze.get("pruned_dead_end_details") or []:
        if isinstance(pd, dict) and pd.get("edge_id"):
            pruned_reasons[str(pd["edge_id"])] = _loc(pd.get("reason_i18n"), lang, str(pd.get("reason") or ""))

    discrepancies = maze.get("discrepancies") or []
    calib = maze.get("calibration_by_family") or {}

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
        _render_maze_edge_card(e, fallback_edge, pruned_reasons, mt, ns_labels, fl_labels, lang)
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
    active_disp = f"<code>{html.escape(str(active_edge))}</code>" if active_edge else f'<span class="muted">{html.escape(mt["noneVal"])}</span>'
    fallback_disp = f"<code>{html.escape(str(fallback_edge))}</code>" if fallback_edge else f'<span class="muted">{html.escape(mt["noneVal"])}</span>'
    score_disp = f"{_fmt_num(best_score, 6)} → {_fmt_num(target_score, 6)}"
    streak_cls = "streak-alert" if streak >= 2 else ("streak-warn" if streak == 1 else "")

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
          <a class="kb-link" href="./kb/{MAZE_TECH_SLUG}.html">🧭 Fastest-Maze</a>
          <span class="maze-mode-pill">{html.escape(mode_text)}</span>
          {f'<span class="muted">{html.escape(mt["updatedAt"])}: {html.escape(updated_at)}</span>' if updated_at else ''}
        </div>
      </div>

      {_render_maze_fsm_stage(item, lang)}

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


def _render_math_section(
    comp_id: str,
    nodes: list[dict[str, Any]],
    math_list: list[dict[str, Any]],
    lang: str,
) -> str:
    """Render compact stage-indexed deduplicated math quick-reference panel (#math-{comp_id})."""
    mt = I18N[lang]["math"]
    rm_t = I18N[lang]["roadmaps"]

    # Map each unique math_id -> owning stage badge
    owner_by_math: dict[str, tuple[int, str]] = {}
    for nd in sorted(nodes, key=lambda x: int(x.get("stage_order") or 0)):
        stg = int(nd.get("stage_order") or 1)
        ntitle = _loc(nd.get("title"), lang, str(nd.get("id") or ""))
        for ref in nd.get("formula_refs") or []:
            r_str = str(ref)
            if r_str not in owner_by_math:
                owner_by_math[r_str] = (stg, ntitle)

    # Deduplicate preserving order
    seen_ids: set[str] = set()
    unique_math: list[dict[str, Any]] = []
    for m in math_list:
        mid = str(m.get("id") or "")
        if mid and mid not in seen_ids:
            seen_ids.add(mid)
            unique_math.append(m)

    pills_html = "".join(
        f'<span class="math-idx-pill" data-math-pill="{html.escape(str(m.get("id") or ""))}">'
        f'<strong>{html.escape(rm_t["stagePrefix"])} {owner_by_math[str(m.get("id"))][0] if str(m.get("id")) in owner_by_math else idx + 1}:</strong> '
        f'{html.escape(_loc(m.get("concept"), lang, str(m.get("id") or "")))}</span>'
        for idx, m in enumerate(unique_math)
    )

    cards_html = "".join(
        f"""<div class="math-card" data-math-id="{html.escape(str(m.get("id") or ""))}">
          <div class="math-card-stage">{html.escape(rm_t["stagePrefix"])} {owner_by_math[str(m.get("id"))][0] if str(m.get("id")) in owner_by_math else idx + 1} · {html.escape(owner_by_math[str(m.get("id"))][1] if str(m.get("id")) in owner_by_math else "")}</div>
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
        for idx, m in enumerate(unique_math)
    )

    return f"""<section class="math-panel" id="math-{html.escape(comp_id)}">
      <div class="math-panel-head">
        <h4>{html.escape(mt["title"])}</h4>
        <span class="math-dedup-badge">{html.escape(mt["dedupBadgeTpl"].format(n=len(unique_math)))}</span>
      </div>
      <div class="math-idx-strip">{pills_html}</div>
      <details class="math-fold">
        <summary>{html.escape(mt["foldSummaryTpl"].format(n=len(unique_math)))}</summary>
        <div class="math-grid">{cards_html}</div>
      </details>
    </section>"""


def _render_zone1_evidence(item: dict[str, Any], lang: str) -> str:
    """Render competition-level structured_evidence (or node summary fallback) in Zone 1."""
    tr = I18N[lang]["trace"]
    det_t = I18N[lang]["details"]
    rm = item.get("roadmap") or {}
    se = rm.get("structured_evidence") or {}
    picked: list[tuple[str, dict[str, Any]]] = []
    for dim in ("problem_analysis", "approach_route", "theoretical_bounds", "difficulties_bottlenecks"):
        entries = se.get(dim)
        if isinstance(entries, list) and entries:
            picked.append((dim, entries[0]))
    if not picked:
        for nd in rm.get("nodes") or []:
            for ev in nd.get("evidence_entries") or []:
                dim = str(ev.get("dimension") or "")
                if dim in {"problem_analysis", "theoretical_bounds"}:
                    picked.append((dim, ev))
            if len(picked) >= 4:
                break
    if not picked:
        return ""
    cards = "".join(
        f"""<div class="trace-ev-card">
          <div class="trace-ev-head">
            <span class="trace-dim-lbl">{html.escape(det_t.get(dim, dim))}</span>
            <span class="trace-basis-pill">{html.escape(str(ev.get("basis") or ""))}</span>
          </div>
          <p class="trace-ev-claim">{html.escape(str(ev.get("claim") or ""))}</p>
          <div class="trace-ev-meta"><strong>{html.escape(tr["citation"])}:</strong> <code>{html.escape(str(ev.get("citation") or ""))}</code></div>
          <div class="trace-ev-meta"><strong>{html.escape(tr["derivation"])}:</strong> {html.escape(str(ev.get("derivation_or_empirical_link") or ""))}</div>
        </div>"""
        for dim, ev in picked[:4]
    )
    return f"""<div class="z1-evidence-box">
      <div class="rm-sub-lbl">{html.escape(tr["zone1EvidenceTitle"])}</div>
      <div class="trace-ev-grid">{cards}</div>
    </div>"""


def _compute_tradeoff_state(
    tm: dict[str, Any],
    weights: dict[str, float] | None = None,
    enabled_methods: set[str] | None = None,
) -> dict[str, Any]:
    """Compute normalized scores, Pareto frontier, and weighted optimal solution."""
    variables = list(tm.get("subproblem_variables") or [])
    all_sols = list(tm.get("solutions") or [])
    sols = [
        s for s in all_sols
        if enabled_methods is None or str(s.get("method_id") or "") in enabled_methods
    ]
    if not sols:
        sols = all_sols

    bounds: dict[str, tuple[float, float]] = {}
    for v in variables:
        vid = str(v["id"])
        vals = [float((s.get("metrics") or {}).get(vid, 0.0)) for s in all_sols]
        vmin = min([float(v.get("min", min(vals) if vals else 0.0))] + vals)
        vmax = max([float(v.get("max", max(vals) if vals else 1.0))] + vals)
        if vmax - vmin < 1e-12:
            vmax = vmin + 1.0
        bounds[vid] = (vmin, vmax)

    w_map: dict[str, float] = {}
    for v in variables:
        vid = str(v["id"])
        w_map[vid] = float((weights or {}).get(vid, v.get("default_weight", 1.0)))
    w_sum = sum(max(0.0, w) for w in w_map.values())
    if w_sum <= 1e-12:
        w_map = {str(v["id"]): 1.0 for v in variables}
        w_sum = float(max(1, len(variables)))

    enriched: list[dict[str, Any]] = []
    for s in sols:
        norms: dict[str, float] = {}
        bal = 0.0
        for v in variables:
            vid = str(v["id"])
            val = float((s.get("metrics") or {}).get(vid, 0.0))
            vmin, vmax = bounds[vid]
            nval = (vmax - val) / (vmax - vmin) if v.get("direction") == "lower" else (val - vmin) / (vmax - vmin)
            nval = max(0.0, min(1.0, nval))
            norms[vid] = nval
            bal += (max(0.0, w_map[vid]) / w_sum) * nval
        enriched.append({"sol": s, "norms": norms, "balance": bal})

    for i, a in enumerate(enriched):
        dom = False
        for j, b in enumerate(enriched):
            if i == j:
                continue
            ge_all = all(b["norms"][str(v["id"])] >= a["norms"][str(v["id"])] - 1e-9 for v in variables)
            gt_one = any(b["norms"][str(v["id"])] > a["norms"][str(v["id"])] + 1e-9 for v in variables)
            if ge_all and gt_one:
                dom = True
                break
        a["pareto_optimal"] = not dom

    enriched.sort(key=lambda r: (-r["balance"], 0 if r["pareto_optimal"] else 1, -float(r["sol"].get("aggregate_score") or 0.0)))
    best_id = str(enriched[0]["sol"]["solution_id"]) if enriched else ""
    for r in enriched:
        r["is_best"] = str(r["sol"]["solution_id"]) == best_id
    return {"variables": variables, "bounds": bounds, "rows": enriched, "best_id": best_id}


def _render_tradeoff_svg(
    comp_id: str,
    state: dict[str, Any],
    x_var: str,
    y_var: str,
    lang: str,
) -> str:
    to_t = I18N[lang]["tradeoff"]
    variables = state["variables"]
    bounds = state["bounds"]
    rows = state["rows"]
    if not variables or not rows:
        return ""

    x_meta = next((v for v in variables if str(v["id"]) == x_var), variables[0])
    y_meta = next((v for v in variables if str(v["id"]) == y_var), variables[min(1, len(variables) - 1)])
    xv, yv = str(x_meta["id"]), str(y_meta["id"])
    xmin, xmax = bounds[xv]
    ymin, ymax = bounds[yv]

    # Left scatter plot box: x in [58..438], y in [42..262]
    sx0, sx1 = 58, 438
    sy0, sy1 = 42, 262

    def _px(val: float) -> int:
        t = (val - xmin) / max(1e-12, xmax - xmin)
        return _safe_coord(int(sx0 + max(0.0, min(1.0, t)) * (sx1 - sx0)))

    def _py(val: float) -> int:
        t = (val - ymin) / max(1e-12, ymax - ymin)
        return _safe_coord(int(sy1 - max(0.0, min(1.0, t)) * (sy1 - sy0)))

    pareto_pts = sorted(
        [(_px(float(r["sol"]["metrics"][xv])), _py(float(r["sol"]["metrics"][yv]))) for r in rows if r["pareto_optimal"]],
        key=lambda pt: pt[0],
    )
    pareto_line = (
        f'<polyline points="{" ".join(f"{x},{y}" for x, y in pareto_pts)}" fill="none" stroke="#34d399" stroke-width="2" stroke-dasharray="5 3"/>'
        if len(pareto_pts) >= 2
        else ""
    )

    dots_svg = []
    for idx, r in enumerate(rows):
        s = r["sol"]
        px = _px(float(s["metrics"][xv]))
        py = _py(float(s["metrics"][yv]))
        col = "#fbbf24" if r["is_best"] else ("#34d399" if r["pareto_optimal"] else "#64748b")
        rad = 7 if r["is_best"] else (5 if r["pareto_optimal"] else 4)
        ring = f'<circle cx="{px}" cy="{py}" r="11" fill="none" stroke="#fbbf24" stroke-width="1.6" stroke-dasharray="3 2"/>' if r["is_best"] else ""
        lbl = _trunc_svg_text(str(s.get("label") or s["solution_id"]), 16)
        ly = _safe_coord(py - 10 if idx % 2 == 0 else py + 16)
        dots_svg.append(
            f'<g class="to-point" data-sol-id="{html.escape(str(s["solution_id"]))}">'
            f'<title>{html.escape(str(s["label"]))} | {html.escape(str(s["method_id"]))}</title>'
            f"{ring}"
            f'<circle cx="{px}" cy="{py}" r="{rad}" fill="{col}" stroke="#080d18" stroke-width="1.5"/>'
            f'<text x="{_safe_coord(px + 8)}" y="{ly}" fill="{col}" font-size="9.5" font-weight="700">{html.escape(lbl)}</text>'
            f"</g>"
        )

    # Right parallel coordinates box: x in [506..924], y in [46..260]
    px0, px1 = 506, 924
    py_top, py_bot = 46, 260
    n_vars = len(variables)
    axis_xs = [
        _safe_coord(int(px0 + (i / max(1, n_vars - 1)) * (px1 - px0)))
        for i in range(n_vars)
    ]

    p_axes_svg = []
    for i, v in enumerate(variables):
        ax_x = axis_xs[i]
        v_lbl = _trunc_svg_text(_loc(v.get("label"), lang, str(v["id"])), 14)
        p_axes_svg.append(
            f'<line x1="{ax_x}" y1="{py_top}" x2="{ax_x}" y2="{py_bot}" stroke="#334155" stroke-width="1.5"/>'
            f'<text x="{ax_x}" y="{_safe_coord(py_bot + 18)}" text-anchor="middle" fill="#cbd5e1" font-size="9.2" font-weight="600">{html.escape(v_lbl)}</text>'
            f'<text x="{ax_x}" y="{_safe_coord(py_top - 6)}" text-anchor="middle" fill="#94a3b8" font-size="8.5">{"↓" if v.get("direction") == "lower" else "↑"}</text>'
        )

    p_lines_svg = []
    for r in reversed(rows):
        s = r["sol"]
        pts = []
        for i, v in enumerate(variables):
            nv = r["norms"][str(v["id"])]
            py = _safe_coord(int(py_bot - nv * (py_bot - py_top)))
            pts.append(f"{axis_xs[i]},{py}")
        col = "#fbbf24" if r["is_best"] else ("#38bdf8" if r["pareto_optimal"] else "#475569")
        sw = "2.8" if r["is_best"] else ("1.8" if r["pareto_optimal"] else "1.1")
        op = "0.98" if r["is_best"] else ("0.78" if r["pareto_optimal"] else "0.42")
        p_lines_svg.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-opacity="{op}"/>'
        )

    x_lbl = _trunc_svg_text(_loc(x_meta.get("label"), lang, xv), 24)
    y_lbl = _trunc_svg_text(_loc(y_meta.get("label"), lang, yv), 24)

    return f"""<svg class="tradeoff-svg" data-comp-id="{html.escape(comp_id)}" viewBox="0 0 960 310" role="img" aria-label="{html.escape(to_t['sectionTitle'])}">
      <rect x="12" y="10" width="452" height="290" rx="10" fill="#080d18" stroke="#1e293b"/>
      <text x="24" y="28" fill="#38bdf8" font-size="11" font-weight="700">{html.escape(to_t["scatterTitle"])}</text>
      <line x1="{sx0}" y1="{sy1}" x2="{sx1}" y2="{sy1}" stroke="#475569" stroke-width="1.4"/>
      <line x1="{sx0}" y1="{sy0}" x2="{sx0}" y2="{sy1}" stroke="#475569" stroke-width="1.4"/>
      <text x="248" y="288" text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600">{html.escape(x_lbl)}</text>
      <text x="26" y="152" text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600" transform="rotate(-90 26 152)">{html.escape(y_lbl)}</text>
      {pareto_line}
      {"".join(dots_svg)}

      <rect x="476" y="10" width="472" height="290" rx="10" fill="#080d18" stroke="#1e293b"/>
      <text x="488" y="28" fill="#34d399" font-size="11" font-weight="700">{html.escape(to_t["parallelTitle"])}</text>
      {"".join(p_axes_svg)}
      {"".join(p_lines_svg)}
    </svg>"""


def _render_tradeoff_panel(item: dict[str, Any], lang: str) -> str:
    """Render interactive multi-dimensional Trade-off panel inside Zone 2."""
    to_t = I18N[lang]["tradeoff"]
    iid = str(item["id"])
    tm = (item.get("roadmap") or {}).get("tradeoff_model") or {}
    variables = list(tm.get("subproblem_variables") or [])
    solutions = list(tm.get("solutions") or [])
    if not variables or not solutions:
        return ""

    data_tier = str(tm.get("data_tier") or "recorded_ledger_and_maze_edges")
    tier_lbl = to_t["tierProofs"] if data_tier == "recorded_runs_and_proofs" else to_t["tierLedger"]
    x_var = str(variables[0]["id"])
    y_var = str(variables[min(1, len(variables) - 1)]["id"])

    state = _compute_tradeoff_state(tm)
    svg_html = _render_tradeoff_svg(iid, state, x_var, y_var, lang)

    x_opts = "".join(
        f'<option value="{html.escape(str(v["id"]))}"{" selected" if str(v["id"]) == x_var else ""}>{html.escape(_loc(v.get("label"), lang, str(v["id"])))}</option>'
        for v in variables
    )
    y_opts = "".join(
        f'<option value="{html.escape(str(v["id"]))}"{" selected" if str(v["id"]) == y_var else ""}>{html.escape(_loc(v.get("label"), lang, str(v["id"])))}</option>'
        for v in variables
    )

    sliders_html = "".join(
        f"""<label class="to-slider-item">
          <span class="to-slider-lbl">{html.escape(_loc(v.get("label"), lang, str(v["id"])))}</span>
          <input type="range" class="to-weight-slider" data-comp-id="{html.escape(iid)}" data-var-id="{html.escape(str(v["id"]))}" min="0" max="100" value="{int(round(float(v.get("default_weight", 0.25)) * 100))}" />
          <span class="to-weight-val" data-weight-readout="{html.escape(str(v["id"]))}">{int(round(float(v.get("default_weight", 0.25)) * 100))}%</span>
        </label>"""
        for v in variables
    )

    methods_seen: list[str] = []
    for s in solutions:
        mid = str(s.get("method_id") or "")
        if mid and mid not in methods_seen:
            methods_seen.append(mid)
    method_chips_html = "".join(
        f'<button type="button" class="to-method-chip is-active" data-comp-id="{html.escape(iid)}" data-method-id="{html.escape(mid)}" aria-pressed="true">{html.escape(mid)}</button>'
        for mid in methods_seen
    )

    rows_html = []
    for r in state["rows"]:
        s = r["sol"]
        if r["is_best"]:
            st_badge = f'<span class="to-badge to-best">{html.escape(to_t["optimalBadge"])}</span>'
        elif r["pareto_optimal"]:
            st_badge = f'<span class="to-badge to-pareto">{html.escape(to_t["paretoBadge"])}</span>'
        else:
            st_badge = f'<span class="to-badge to-dom">{html.escape(to_t["dominatedBadge"])}</span>'
        m_pills = " · ".join(
            f"{html.escape(str(v['id']))}={html.escape(_fmt_num((s.get('metrics') or {}).get(str(v['id'])), 4))}"
            for v in variables[:4]
        )
        rows_html.append(
            f"""<tr class="{'is-best-row' if r['is_best'] else ('is-pareto-row' if r['pareto_optimal'] else '')}" data-pareto-optimal="{'true' if r['pareto_optimal'] else 'false'}" data-is-best="{'true' if r['is_best'] else 'false'}">
              <td><strong>{html.escape(str(s.get("label") or s["solution_id"]))}</strong><div class="to-metrics-mini">{m_pills}</div></td>
              <td><code>{html.escape(str(s.get("method_id") or ""))}</code></td>
              <td><strong>{r["balance"] * 100:.1f}%</strong></td>
              <td>{st_badge}</td>
              <td><code>{html.escape(str(s.get("source_ref") or ""))}</code></td>
            </tr>"""
        )

    return f"""<div class="tradeoff-panel" id="tradeoff-{html.escape(iid)}" data-comp-id="{html.escape(iid)}" data-tier="{html.escape(data_tier)}">
      <div class="to-head">
        <div>
          <h4>{html.escape(_loc(tm.get("title"), lang, to_t["sectionTitle"]))}</h4>
          <span class="to-tier-pill">{html.escape(tier_lbl)}</span>
        </div>
        <button type="button" class="svg-ctrl-btn to-reset-weights" data-comp-id="{html.escape(iid)}">{html.escape(to_t["resetWeights"])}</button>
      </div>
      <div class="to-controls-grid">
        <div class="to-axes-box">
          <label>{html.escape(to_t["xAxis"])} <select class="to-axis-x" data-comp-id="{html.escape(iid)}">{x_opts}</select></label>
          <label>{html.escape(to_t["yAxis"])} <select class="to-axis-y" data-comp-id="{html.escape(iid)}">{y_opts}</select></label>
          <div class="to-methods-wrap">
            <span class="rm-sub-lbl">{html.escape(to_t["methodsTitle"])}</span>
            <div class="to-method-chips">{method_chips_html}</div>
          </div>
        </div>
        <div class="to-sliders-box">
          <div class="rm-sub-lbl">{html.escape(to_t["weightsTitle"])}</div>
          <div class="to-sliders-grid">{sliders_html}</div>
        </div>
      </div>
      <div class="mobile-scroll-hint">{html.escape(I18N[lang]["diagram"]["mobileScrollHint"])}</div>
      <div class="to-svg-wrap" id="to-svg-wrap-{html.escape(iid)}">{svg_html}</div>
      <div class="to-table-wrap">
        <div class="rm-sub-lbl">{html.escape(to_t["paretoTitle"])}</div>
        <div class="mobile-scroll-hint">{html.escape(to_t["tableScrollHint"])}</div>
        <table class="to-solution-table" id="to-table-{html.escape(iid)}">
          <thead><tr><th>{html.escape(to_t["solutionCol"])}</th><th>{html.escape(to_t["methodCol"])}</th><th>{html.escape(to_t["balanceCol"])}</th><th>{html.escape(to_t["statusCol"])}</th><th>{html.escape(to_t["sourceCol"])}</th></tr></thead>
          <tbody>{"".join(rows_html)}</tbody>
        </table>
      </div>
    </div>"""


def _render_daily_entry_body(entry: dict[str, Any], lang: str = "zh") -> str:
    dt = I18N[lang]["daily"]
    headline = _loc(entry.get("headline"), lang, "")
    overview = _loc(entry.get("overview"), lang, "")
    metrics = entry.get("metrics") or []
    metrics_html = "".join(
        f"""<div class="daily-metric-chip">
          <span class="daily-metric-lbl">{html.escape(_loc(m.get("label"), lang, ""))}</span>
          <strong class="daily-metric-val">{html.escape(str(m.get("value") or ""))}</strong>
        </div>"""
        for m in metrics
    )
    comps = entry.get("competitions") or []
    comp_cards: list[str] = []
    for c in comps:
        cid = str(c.get("id") or "")
        tier = str(c.get("tier") or "tier1")
        tier_lbl = dt["tier1Lbl"] if tier == "tier1" else dt["tier2Lbl"]
        tier_cls = "daily-tier-1" if tier == "tier1" else "daily-tier-2"
        cname = _loc(c.get("name"), lang, cid)
        score_line = _loc(c.get("score_line"), lang, "")
        status_tag = _loc(c.get("status_tag"), lang, "")
        hl_obj = c.get("highlights") or {}
        hl_list = hl_obj.get(lang) or hl_obj.get("zh") or hl_obj.get("en") or []
        hl_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in hl_list)
        jump_html = (
            f'<a class="daily-jump-link" href="#roadmap-{html.escape(cid)}">{html.escape(dt["jumpBtn"])}</a>'
            if cid
            else ""
        )
        comp_cards.append(
            f"""<article class="daily-comp-card" data-comp-id="{html.escape(cid)}" data-tier="{html.escape(tier)}">
              <div class="daily-comp-head">
                <div>
                  <span class="daily-tier-pill {tier_cls}">{html.escape(tier_lbl)}</span>
                  <h4>{html.escape(cname)}</h4>
                </div>
                <div class="daily-comp-actions">
                  <span class="badge b-sub">{html.escape(status_tag)}</span>
                  {jump_html}
                </div>
              </div>
              <div class="daily-score-line">{html.escape(score_line)}</div>
              <ul class="daily-hl-list">{hl_items}</ul>
            </article>"""
        )
    bus_obj = entry.get("bus_and_kb") or {}
    bus_list = bus_obj.get(lang) or bus_obj.get("zh") or bus_obj.get("en") or []
    bus_html = ""
    if bus_list:
        bus_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in bus_list)
        bus_html = f"""<div class="daily-bus-box">
          <h4>{html.escape(dt["busKbTitle"])}</h4>
          <ul>{bus_items}</ul>
        </div>"""
    return f"""<div class="daily-entry-card" data-date="{html.escape(str(entry.get("date") or ""))}">
      <div class="daily-entry-top">
        <span class="daily-date-badge">{html.escape(str(entry.get("date") or ""))}</span>
        <h3 class="daily-headline">{html.escape(headline)}</h3>
      </div>
      <p class="daily-overview">{html.escape(overview)}</p>
      <div class="daily-metrics-row">{metrics_html}</div>
      <div class="daily-comps-grid">{"".join(comp_cards)}</div>
      {bus_html}
    </div>"""


def _render_daily_summaries_section(daily_summaries: dict[str, Any], lang: str = "zh") -> str:
    dt = I18N[lang]["daily"]
    entries = daily_summaries.get("entries") or []
    count_badge = dt["countBadge"].format(n=len(entries))
    if not entries:
        tabs_html = ""
        body_html = f'<div class="u20x-standalone-card"><p>{html.escape(dt["empty"])}</p></div>'
    else:
        tabs_html = "".join(
            f'<button type="button" class="daily-date-tab{" active" if idx == 0 else ""}" '
            f'data-daily-date="{html.escape(str(e.get("date") or ""))}" '
            f'aria-pressed="{"true" if idx == 0 else "false"}">{html.escape(str(e.get("date") or ""))}</button>'
            for idx, e in enumerate(entries)
        )
        body_html = _render_daily_entry_body(entries[0], lang=lang)
    return f"""<section id="daily-summaries" class="portal-section">
      <div class="portal-sec-head">
        <div>
          <h2 id="daily-sec-title">{html.escape(dt["title"])}</h2>
          <div class="sub" id="daily-sec-sub">{html.escape(dt["subtitle"])}</div>
        </div>
        <span class="badge b-sub" id="daily-count-badge">{html.escape(count_badge)}</span>
      </div>
      <div class="daily-date-tabs" id="daily-date-tabs" role="tablist" aria-label="Daily summary dates">{tabs_html}</div>
      <div id="daily-summary-body">{body_html}</div>
    </section>"""


def _render_u20x_section(lang: str = "zh") -> str:
    ut = I18N[lang]["u20x"]
    return f"""<section id="u20x-control-plane" class="portal-section">
      <div class="portal-sec-head">
        <div>
          <h2 id="u20x-sec-title">{html.escape(ut["title"])}</h2>
          <div class="sub" id="u20x-sec-sub">{html.escape(ut["subtitle"])}</div>
        </div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <button id="u20x-switch-vm-gemini" class="rm-top-link" type="button" hidden style="cursor:pointer;">🖥️ 切到 VM Gemini 任务面板</button>
          <a id="u20x-vm-gemini-tab" class="rm-top-link" href="/vm-gemini" target="_blank" rel="noopener" hidden>🖥️ 新标签打开 VM Gemini ↗</a>
          <a id="u20x-open-tab" class="rm-top-link" href="/" target="_blank" rel="noopener" hidden>{html.escape(ut["openNewTab"])}</a>
          <span class="badge b-reg" id="u20x-mode-badge">{html.escape(ut["standaloneBadge"])}</span>
        </div>
      </div>
      <div id="u20x-mount">
        <div class="u20x-standalone-card" id="u20x-standalone-card">
          <strong id="u20x-standalone-title">{html.escape(ut["standaloneTitle"])}</strong>
          <p id="u20x-standalone-desc">{html.escape(ut["standaloneDesc"])}</p>
        </div>
      </div>
    </section>"""


def _render_tools_section(tools_manifest: dict[str, Any], lang: str = "zh") -> str:
    tt = I18N[lang]["tools"]
    platforms = tools_manifest.get("platforms") or {}
    plat_cards: list[str] = []
    for plat_key in ("linux", "mac", "windows"):
        plat_obj = platforms.get(plat_key) or {}
        plat_label = _loc(plat_obj.get("label"), lang, plat_key)
        tools_list = plat_obj.get("tools") or []
        tool_rows = []
        for tool in tools_list:
            cat_lbl = _loc(tool.get("category_label"), lang, str(tool.get("category") or ""))
            notes_txt = _loc(tool.get("notes"), lang, "")
            sha_short = str(tool.get("sha256_short") or "")
            sha_txt = f"{sha_short}…" if sha_short else tt["shaVerified"]
            tool_rows.append(
                f"""<div class="tool-item-card" data-platform="{html.escape(plat_key)}" data-tool-id="{html.escape(str(tool.get("id") or ""))}">
                  <div class="tool-item-top">
                    <div>
                      <strong>{html.escape(str(tool.get("name") or ""))}</strong>
                      <span class="tool-ver-pill">{html.escape(str(tool.get("version") or ""))}</span>
                    </div>
                    <span class="tool-cat-pill">{html.escape(cat_lbl)}</span>
                  </div>
                  <div class="tool-meta">
                    <span>{html.escape(tt["archLbl"])}: <code>{html.escape(str(tool.get("arch") or ""))}</code></span>
                    <span>{html.escape(tt["sizeLbl"])}: <strong>{html.escape(str(tool.get("size_display") or ""))}</strong></span>
                    <span>{html.escape(tt["shaLbl"])}: <code>{html.escape(sha_txt)}</code></span>
                  </div>
                  <p class="tool-notes">{html.escape(notes_txt)}</p>
                  <div class="tool-actions">
                    <a class="tool-dl-btn" href="{html.escape(str(tool.get("url") or ""))}" data-platform="{html.escape(plat_key)}" data-tool-id="{html.escape(str(tool.get("id") or ""))}" download>{html.escape(tt["downloadBtn"])} · {html.escape(str(tool.get("filename") or ""))}</a>
                    <a class="tool-up-link" href="{html.escape(str(tool.get("upstream_url") or ""))}" target="_blank" rel="noopener">{html.escape(tt["upstreamLbl"])} ↗</a>
                  </div>
                </div>"""
            )
        plat_cards.append(
            f"""<div class="tools-plat-col" data-platform="{html.escape(plat_key)}">
              <div class="tools-plat-head">
                <h3>{html.escape(plat_label)}</h3>
                <span class="badge b-sub">{len(tools_list)} tools</span>
              </div>
              <div class="tools-plat-list">{"".join(tool_rows)}</div>
            </div>"""
        )

    return f"""<section id="tools-downloads" class="portal-section">
      <div class="portal-sec-head">
        <div>
          <h2 id="tools-sec-title">{html.escape(tt["title"])}</h2>
          <div class="sub" id="tools-sec-sub">{html.escape(tt["subtitle"])}</div>
        </div>
        <span class="badge b-sub" id="tools-vpn-badge">{html.escape(tt["vpnFreeBadge"])}</span>
      </div>
      <div class="tools-grid" id="tools-grid">
        {"".join(plat_cards)}
      </div>
    </section>"""


def _render_roadmap_panel(item: dict[str, Any], lang: str = "zh") -> str:
    t = I18N[lang]
    zt = t["zones"]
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
    kb_slug = str(item.get("kb_slug") or "")
    obs_url = _obs_deep_link(f"competitions/{kb_slug}") if kb_slug else "#"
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

    math_list = list(rm.get("math_explainers") or [])
    math_map = {str(m.get("id") or ""): m for m in math_list}

    nodes = list(rm.get("nodes") or [])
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

    kb_links_html = (
        f'<span>{html.escape(rm_t["metaKb"])}: '
        f'<a class="kb-link" href="./kb/{html.escape(kb_slug)}.html">{html.escape(rm_t["kbReadBtn"])} ({html.escape(kb_slug)})</a> '
        f'<a class="kb-obs-link" href="{html.escape(obs_url)}">{html.escape(rm_t["kbObsBtn"])}</a></span>'
        if kb_slug
        else ""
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
            {kb_links_html}
            <span>{html.escape(rm_t["metaDirector"])}: <code>{html.escape(str(item.get("director_slug") or ""))}</code></span>
            {rank_html}
          </div>
        </div>
        <a href="#top" class="rm-top-link">{html.escape(rm_t["topShort"])}</a>
      </div>

      <section class="board-zone zone-rules-problem" data-zone-index="1" data-zone-key="rules-and-problem" aria-label="{html.escape(zt['zone1'])}">
        <div class="zone-head">
          <span class="zone-badge z1">{html.escape(zt["zone1"])}</span>
          <span class="zone-sub">{html.escape(zt["zone1Sub"])}</span>
        </div>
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
        {_render_zone1_evidence(item, lang)}
      </section>

      <section class="board-zone zone-route-tree" data-zone-index="2" data-zone-key="route-tree" aria-label="{html.escape(zt['zone2'])}">
        <div class="zone-head">
          <span class="zone-badge z2">{html.escape(zt["zone2"])}</span>
          <span class="zone-sub">{html.escape(zt["zone2Sub"])}</span>
        </div>
        <div class="route-tree-wrap">
          {_render_route_tree_stage(item, lang)}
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
        {_render_tradeoff_panel(item, lang)}
        {_render_math_section(item["id"], nodes, math_list, lang)}
      </section>

      <section class="board-zone zone-state-machine" data-zone-index="3" data-zone-key="state-machine" aria-label="{html.escape(zt['zone3'])}">
        <div class="zone-head">
          <span class="zone-badge z3">{html.escape(zt["zone3"])}</span>
          <span class="zone-sub">{html.escape(zt["zone3Sub"])}</span>
        </div>
        {_render_maze_section(item, lang)}
      </section>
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


def build_html(
    data: dict[str, Any],
    tools_manifest: dict[str, Any] | None = None,
    daily_summaries: dict[str, Any] | None = None,
) -> str:
    if tools_manifest is None:
        tools_manifest = load_tools_manifest()
    if daily_summaries is None:
        daily_summaries = load_daily_summaries()
    items = data["items"]
    items_json = _safe_script_json(items)
    tools_manifest_json = _safe_script_json(tools_manifest)
    daily_summaries_json = _safe_script_json(daily_summaries)
    status_labels_json = _safe_script_json(STATUS_LABELS)
    node_status_labels_json = _safe_script_json(NODE_STATUS_LABELS)
    feas_labels_json = _safe_script_json(FEASIBILITY_LABELS)
    feas_short_json = _safe_script_json(FEASIBILITY_SHORT)
    i18n_json = _safe_script_json(I18N)
    updated_at = html.escape(data["updated_at"])
    active_items = [x for x in items if x.get("is_active_ai_competition")]
    zh = I18N["zh"]
    zh_flt = zh["filters"]
    zh_rm = zh["roadmaps"]
    zh_dg = zh["diagram"]
    zh_mn = zh["mobileNav"]
    quick_jump_opts = "".join(
        f'<option value="{html.escape(str(it["id"]))}">{html.escape(_item_field(it, "name", "zh"))}</option>'
        for it in active_items
    )
    roadmaps_html = "\n".join(_render_roadmap_panel(it, lang="zh") for it in active_items)
    daily_html = _render_daily_summaries_section(daily_summaries, "zh")
    u20x_html = _render_u20x_section("zh")
    tools_html = _render_tools_section(tools_manifest, "zh")
    count_init = zh_rm["countTpl"].format(v=len(active_items), t=len(active_items))

    rendered_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="theme-color" content="#090d16" />
  <link rel="icon" href="data:," />
  <title>{html.escape(zh["pageTitle"])}</title>
  <style>
    :root {{ --bg:#090d16; --card:#111827; --panel:#0d1424; --border:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#34d399; --warn:#fbbf24; --purple:#a78bfa; --danger:#f87171; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; font-size:0.88em; color:#e2e8f0; background:rgba(15,23,42,.85); padding:1px 5px; border-radius:4px; border:1px solid #1e293b; overflow-wrap:anywhere; word-break:break-word; max-width:100%; }}
    header {{ padding:18px 26px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px; }}
    .hdr-right {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
    .hdr-nav-strip {{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
    .hdr-meta-row {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
    .hdr-nav-link {{ font-size:12.5px; font-weight:600; padding:6px 11px; border-radius:8px; background:#0f172a; color:var(--accent); text-decoration:none; border:1px solid #334155; white-space:nowrap; }}
    .hdr-nav-link:hover {{ background:#1e293b; border-color:var(--accent); }}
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
    .filter-pills {{ display:flex; gap:8px; flex-wrap:wrap; align-items:center; }}
    .pill {{ padding:7px 14px; border-radius:999px; border:1px solid var(--border); background:#0f172a; color:var(--text); cursor:pointer; font-size:13px; max-width:100%; }}
    .pill.active {{ background:var(--accent); color:#082f49; border-color:var(--accent); font-weight:600; }}
    input[type=search] {{ flex:1; min-width:min(220px,100%); max-width:100%; padding:8px 12px; border-radius:8px; border:1px solid var(--border); background:#0f172a; color:var(--text); font-size:14px; }}
    .mobile-quick-bar {{ display:none; align-items:center; gap:8px; background:rgba(9,13,22,.94); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px); border:1px solid #26354d; border-radius:10px; padding:8px 10px; margin:16px 0 0; max-width:100%; }}
    .mobile-quick-bar select {{ flex:1; min-width:0; background:#0f172a; color:var(--text); border:1px solid #334155; border-radius:8px; padding:6px 10px; font-size:14px; }}
    .mobile-quick-links {{ display:flex; gap:6px; flex-shrink:0; }}
    .mobile-quick-links a {{ font-size:12px; font-weight:600; padding:6px 9px; border-radius:8px; background:#0f172a; color:var(--accent); border:1px solid #334155; text-decoration:none; white-space:nowrap; }}
    .mobile-scroll-hint {{ display:none; font-size:11px; color:#7dd3fc; background:rgba(56,189,248,.08); padding:4px 10px; border-bottom:1px solid #1e293b; text-align:center; }}
    .fab-top {{ position:fixed; right:14px; bottom:calc(16px + env(safe-area-inset-bottom)); z-index:45; width:44px; height:44px; border-radius:50%; background:rgba(15,23,42,.94); color:var(--accent); border:1px solid rgba(56,189,248,.5); font-size:18px; font-weight:800; cursor:pointer; box-shadow:0 8px 22px rgba(0,0,0,.5); }}
    .fab-top[hidden] {{ display:none; }}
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
    .links a.kb-card-link, .kb-link {{ font-size:11.5px; font-weight:600; padding:3px 9px; border-radius:6px; background:rgba(56,189,248,.13); color:#7dd3fc; text-decoration:none; border:1px solid rgba(56,189,248,.38); display:inline-flex; align-items:center; gap:4px; }}
    .links a.kb-card-link:hover, .kb-link:hover {{ background:rgba(56,189,248,.24); }}
    .kb-obs-link {{ font-size:11px; font-weight:600; padding:2px 7px; border-radius:6px; background:rgba(167,139,250,.14); color:#c4b5fd; text-decoration:none; border:1px solid rgba(167,139,250,.35); margin-left:4px; }}
    .kb-obs-link:hover {{ background:rgba(167,139,250,.26); }}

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

    /* Strict 3-Zone Board Containers */
    .board-zone {{ background:rgba(15,23,42,.48); border:1px solid #26354d; border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .board-zone.zone-rules-problem {{ border-left:4px solid var(--accent); }}
    .board-zone.zone-route-tree {{ border-left:4px solid var(--ok); }}
    .board-zone.zone-state-machine {{ border-left:4px solid var(--purple); }}
    .zone-head {{ display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; border-bottom:1px solid #1e293b; padding-bottom:8px; min-width:0; }}
    .zone-badge {{ font-size:12px; font-weight:800; padding:3px 10px; border-radius:999px; letter-spacing:.02em; }}
    .zone-badge.z1 {{ background:rgba(56,189,248,.16); color:#7dd3fc; border:1px solid rgba(56,189,248,.4); }}
    .zone-badge.z2 {{ background:rgba(52,211,153,.16); color:#6ee7b7; border:1px solid rgba(52,211,153,.4); }}
    .zone-badge.z3 {{ background:rgba(167,139,250,.16); color:#ddd6fe; border:1px solid rgba(167,139,250,.4); }}
    .zone-sub {{ font-size:12px; color:var(--muted); overflow-wrap:anywhere; }}

    /* Interactive Zoom/Pan SVG Stage & Inspector Drawers */
    .route-tree-wrap {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .svg-stage-wrap {{ background:#080d18; border:1px solid #1e293b; border-radius:11px; overflow:hidden; display:flex; flex-direction:column; min-width:0; max-width:100%; }}
    .svg-toolbar {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; padding:8px 12px; background:#0f172a; border-bottom:1px solid #1e293b; min-width:0; }}
    .svg-toolbar-title {{ font-size:12px; font-weight:700; color:#cbd5e1; overflow-wrap:anywhere; min-width:0; }}
    .svg-zoom-controls {{ display:inline-flex; align-items:center; gap:5px; flex-wrap:wrap; }}
    .svg-ctrl-btn {{ border:1px solid #334155; background:#111827; color:#e2e8f0; font-size:12px; font-weight:700; padding:3px 9px; border-radius:6px; cursor:pointer; line-height:1.3; }}
    .svg-ctrl-btn:hover {{ background:#1e293b; border-color:var(--accent); color:var(--accent); }}
    .svg-fullscreen-btn {{ background:rgba(56,189,248,.14); color:#7dd3fc; border-color:rgba(56,189,248,.4); }}
    .svg-zoom-readout {{ font-size:11.5px; font-weight:700; color:var(--accent); min-width:42px; text-align:center; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }}
    .svg-viewport {{ width:100%; max-width:100%; overflow:hidden; position:relative; cursor:grab; touch-action:pan-y; padding:8px; background:radial-gradient(circle at 50% 50%, rgba(30,41,59,.28), rgba(8,13,24,.95)); }}
    .svg-viewport.is-panning {{ cursor:grabbing; user-select:none; }}
    .svg-canvas {{ width:100%; transform-origin:center center; transition:transform .12s ease-out; }}
    .svg-viewport.is-panning .svg-canvas {{ transition:none; }}
    .route-tree-svg, .maze-fsm-svg, .tradeoff-svg {{ width:100%; max-width:100%; height:auto; display:block; }}
    .rt-node, .fsm-node {{ cursor:pointer; outline:none; }}
    .rt-node:hover .rt-card-bg, .rt-node.is-selected .rt-card-bg {{ stroke-width:2.8; filter:drop-shadow(0 0 8px rgba(56,189,248,.45)); }}
    .fsm-node:hover .fsm-box, .fsm-node.is-selected .fsm-box {{ stroke-width:3; filter:drop-shadow(0 0 8px rgba(52,211,153,.45)); }}
    .fsm-node.is-current .fsm-box {{ filter:drop-shadow(0 0 9px rgba(52,211,153,.42)); }}

    .rt-inspector {{ border-top:1px solid #1e293b; background:#0c1424; padding:10px 14px; min-width:0; max-width:100%; }}
    .rt-inspector-hint {{ font-size:12px; color:var(--muted); }}
    .rt-insp-header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:10px; flex-wrap:wrap; margin-bottom:10px; padding-bottom:8px; border-bottom:1px solid #1e293b; }}
    .rt-insp-title {{ font-size:14.5px; font-weight:700; color:var(--text); margin:4px 0 2px; overflow-wrap:anywhere; }}
    .rt-insp-close {{ border:1px solid #334155; background:#111827; color:var(--muted); font-size:11.5px; font-weight:600; padding:4px 9px; border-radius:6px; cursor:pointer; }}
    .rt-insp-close:hover {{ color:var(--text); border-color:var(--accent); }}

    /* R1 Traceability & Structured 4-Dimension Evidence */
    .rt-trace-wrap, .z1-evidence-box {{ display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .trace-block {{ display:flex; flex-direction:column; gap:6px; min-width:0; }}
    .trace-dec-grid, .trace-ev-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr)); gap:9px; min-width:0; }}
    .trace-dec-card, .trace-ev-card {{ background:#0b1220; border:1px solid #1e293b; border-radius:9px; padding:10px 11px; font-size:12px; color:#cbd5e1; display:flex; flex-direction:column; gap:5px; min-width:0; max-width:100%; overflow-wrap:anywhere; }}
    .trace-dec-top, .trace-ev-head {{ display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; }}
    .trace-round-pill {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; background:rgba(56,189,248,.14); color:#7dd3fc; border:1px solid rgba(56,189,248,.35); }}
    .trace-act-pill {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; background:rgba(52,211,153,.14); color:#6ee7b7; border:1px solid rgba(52,211,153,.35); }}
    .trace-dim-lbl {{ font-size:11px; font-weight:700; color:var(--accent); }}
    .trace-basis-pill {{ font-size:10px; font-weight:700; padding:2px 7px; border-radius:6px; background:rgba(167,139,250,.15); color:#ddd6fe; border:1px solid rgba(167,139,250,.35); }}
    .trace-ev-claim {{ margin:0; font-size:12.2px; color:#f1f5f9; overflow-wrap:anywhere; }}
    .trace-ev-meta, .trace-row {{ font-size:11.8px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .trace-chips {{ display:inline-flex; flex-wrap:wrap; gap:6px; align-items:center; }}
    .trace-doc-pill {{ font-size:11px; padding:2px 7px; border-radius:6px; background:#111827; border:1px solid #334155; color:#cbd5e1; }}

    /* Interactive Multi-Dimensional Trade-off Panel */
    .tradeoff-panel {{ background:#0b1220; border:1px solid #26354d; border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; overflow:hidden; }}
    .to-head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; border-bottom:1px solid #1e293b; padding-bottom:8px; }}
    .to-head h4 {{ margin:0 0 4px; font-size:14.5px; color:#fbbf24; overflow-wrap:anywhere; }}
    .to-tier-pill {{ display:inline-block; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; background:rgba(56,189,248,.14); color:#7dd3fc; border:1px solid rgba(56,189,248,.35); }}
    .to-controls-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr)); gap:12px; min-width:0; }}
    .to-axes-box, .to-sliders-box {{ background:#111827; border:1px solid #1e293b; border-radius:9px; padding:10px 12px; display:flex; flex-direction:column; gap:8px; min-width:0; }}
    .to-axes-box label {{ font-size:12px; color:#cbd5e1; display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }}
    .to-axes-box select {{ background:#0f172a; color:var(--text); border:1px solid #334155; border-radius:6px; padding:4px 8px; font-size:12px; max-width:100%; }}
    .to-methods-wrap {{ display:flex; flex-direction:column; gap:5px; min-width:0; max-width:100%; }}
    .to-method-chips {{ display:flex; flex-wrap:wrap; gap:6px; min-width:0; max-width:100%; }}
    .to-method-chip {{ border:1px solid #334155; background:#0f172a; color:var(--muted); font-size:11.5px; font-weight:600; padding:4px 9px; border-radius:999px; cursor:pointer; max-width:100%; white-space:normal; overflow-wrap:anywhere; word-break:break-word; text-align:left; }}
    .to-method-chip.is-active {{ background:rgba(52,211,153,.15); color:#6ee7b7; border-color:rgba(52,211,153,.45); }}
    .to-sliders-grid {{ display:flex; flex-direction:column; gap:7px; }}
    .to-slider-item {{ display:grid; grid-template-columns:minmax(90px,1fr) minmax(80px,1.2fr) 44px; align-items:center; gap:8px; font-size:12px; color:#cbd5e1; min-width:0; }}
    .to-slider-lbl {{ overflow-wrap:anywhere; }}
    .to-weight-slider {{ width:100%; accent-color:var(--accent); cursor:pointer; }}
    .to-weight-val {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:11.5px; color:var(--accent); text-align:right; }}
    .to-svg-wrap {{ background:#080d18; border:1px solid #1e293b; border-radius:10px; padding:8px; overflow:hidden; min-width:0; max-width:100%; }}
    .to-table-wrap {{ overflow-x:auto; min-width:0; max-width:100%; }}
    .to-solution-table {{ width:100%; border-collapse:collapse; font-size:12px; }}
    .to-solution-table th, .to-solution-table td {{ text-align:left; padding:7px 9px; border-bottom:1px solid #1e293b; vertical-align:top; overflow-wrap:anywhere; }}
    .to-solution-table th {{ color:var(--muted); font-size:11px; text-transform:uppercase; }}
    .to-solution-table tr.is-best-row {{ background:rgba(251,191,36,.08); }}
    .to-solution-table tr.is-pareto-row {{ background:rgba(52,211,153,.05); }}
    .to-metrics-mini {{ font-size:11px; color:var(--muted); margin-top:2px; }}
    .to-badge {{ font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; white-space:nowrap; }}
    .to-best {{ background:rgba(251,191,36,.18); color:#fde68a; border:1px solid rgba(251,191,36,.45); }}
    .to-pareto {{ background:rgba(52,211,153,.15); color:#6ee7b7; border:1px solid rgba(52,211,153,.4); }}
    .to-dom {{ background:rgba(148,163,184,.12); color:#94a3b8; border:1px solid rgba(148,163,184,.3); }}

    /* u20x Live Control Plane & 3-Platform Tool Downloads */
    .portal-section {{ margin-top:34px; padding-top:24px; border-top:1px solid var(--border); display:flex; flex-direction:column; gap:14px; min-width:0; max-width:100%; }}
    .portal-sec-head {{ display:flex; justify-content:space-between; align-items:flex-end; gap:12px; flex-wrap:wrap; }}
    .portal-sec-head h2 {{ margin:0; font-size:19px; color:var(--text); overflow-wrap:anywhere; }}
    .u20x-standalone-card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:6px; min-width:0; max-width:100%; }}
    .u20x-standalone-card p {{ margin:0; font-size:13px; color:var(--muted); overflow-wrap:anywhere; }}
    #u20x-embed-frame {{ width:100%; height:560px; border:1px solid #334155; border-radius:12px; background:#080d18; }}
    .tools-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr)); gap:14px; min-width:0; }}
    .tools-plat-col {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:14px; display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .tools-plat-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; border-bottom:1px solid #1e293b; padding-bottom:8px; }}
    .tools-plat-head h3 {{ margin:0; font-size:15px; color:var(--text); }}
    .tools-plat-list {{ display:flex; flex-direction:column; gap:10px; min-width:0; }}
    .tool-item-card {{ background:#0b1220; border:1px solid #1e293b; border-radius:10px; padding:11px; display:flex; flex-direction:column; gap:6px; min-width:0; max-width:100%; }}
    .tool-item-top {{ display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; }}
    .tool-ver-pill {{ font-size:11px; font-weight:700; color:var(--accent); margin-left:5px; }}
    .tool-cat-pill {{ font-size:10.5px; padding:2px 7px; border-radius:999px; background:rgba(167,139,250,.14); color:#ddd6fe; border:1px solid rgba(167,139,250,.35); }}
    .tool-meta {{ display:flex; flex-wrap:wrap; gap:6px 12px; font-size:11.5px; color:var(--muted); }}
    .tool-notes {{ margin:0; font-size:12px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .tool-actions {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:2px; }}
    .tool-dl-btn {{ font-size:12px; font-weight:600; padding:6px 10px; border-radius:8px; background:rgba(52,211,153,.14); color:#6ee7b7; border:1px solid rgba(52,211,153,.4); text-decoration:none; overflow-wrap:anywhere; max-width:100%; }}
    .tool-dl-btn:hover {{ background:rgba(52,211,153,.24); }}
    .tool-up-link {{ font-size:11.5px; color:var(--accent); text-decoration:none; }}

    /* Daily Progress Summaries (By Date) */
    .daily-date-tabs {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
    .daily-date-tab {{ padding:6px 12px; border-radius:999px; border:1px solid #334155; background:#0f172a; color:var(--muted); font-size:12.5px; font-weight:600; cursor:pointer; transition:all .15s ease; }}
    .daily-date-tab:hover {{ border-color:var(--accent); color:var(--text); }}
    .daily-date-tab.active {{ background:rgba(56,189,248,.16); border-color:var(--accent); color:#e0f2fe; }}
    .daily-entry-card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:16px; display:flex; flex-direction:column; gap:12px; min-width:0; max-width:100%; }}
    .daily-entry-top {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
    .daily-date-badge {{ font-size:12px; font-weight:800; padding:3px 10px; border-radius:999px; background:rgba(56,189,248,.18); color:#bae6fd; border:1px solid rgba(56,189,248,.45); font-variant-numeric:tabular-nums; }}
    .daily-headline {{ margin:0; font-size:16px; color:var(--text); line-height:1.35; overflow-wrap:anywhere; }}
    .daily-overview {{ margin:0; font-size:13px; color:#cbd5e1; line-height:1.55; overflow-wrap:anywhere; }}
    .daily-metrics-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(170px,100%),1fr)); gap:10px; }}
    .daily-metric-chip {{ background:#0b1220; border:1px solid #1e293b; border-radius:10px; padding:9px 12px; display:flex; flex-direction:column; gap:3px; min-width:0; }}
    .daily-metric-lbl {{ font-size:11px; color:var(--muted); }}
    .daily-metric-val {{ font-size:13.5px; color:var(--text); overflow-wrap:anywhere; }}
    .daily-comps-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr)); gap:12px; min-width:0; }}
    .daily-comp-card {{ background:#0b1220; border:1px solid #1e293b; border-radius:12px; padding:12px 14px; display:flex; flex-direction:column; gap:7px; min-width:0; max-width:100%; }}
    .daily-comp-head {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap; }}
    .daily-comp-head h4 {{ margin:4px 0 0; font-size:14.5px; color:var(--text); overflow-wrap:anywhere; }}
    .daily-comp-actions {{ display:flex; align-items:center; gap:6px; flex-wrap:wrap; }}
    .daily-tier-pill {{ display:inline-block; font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; }}
    .daily-tier-1 {{ background:rgba(52,211,153,.14); color:#6ee7b7; border:1px solid rgba(52,211,153,.4); }}
    .daily-tier-2 {{ background:rgba(167,139,250,.14); color:#ddd6fe; border:1px solid rgba(167,139,250,.38); }}
    .daily-jump-link {{ font-size:11.5px; color:var(--accent); text-decoration:none; font-weight:600; }}
    .daily-jump-link:hover {{ text-decoration:underline; }}
    .daily-score-line {{ font-size:12px; font-weight:600; color:#fde68a; background:rgba(251,191,36,.08); border:1px solid rgba(251,191,36,.22); border-radius:7px; padding:5px 8px; overflow-wrap:anywhere; }}
    .daily-hl-list {{ margin:0; padding-left:18px; font-size:12.5px; color:#cbd5e1; display:flex; flex-direction:column; gap:4px; }}
    .daily-hl-list li {{ overflow-wrap:anywhere; line-height:1.48; }}
    .daily-bus-box {{ background:#0c1424; border:1px solid #1e293b; border-left:3px solid var(--accent); border-radius:10px; padding:11px 14px; }}
    .daily-bus-box h4 {{ margin:0 0 6px; font-size:13px; color:var(--accent); }}
    .daily-bus-box ul {{ margin:0; padding-left:18px; font-size:12.5px; color:#cbd5e1; display:flex; flex-direction:column; gap:3px; }}
    .daily-bus-box li {{ overflow-wrap:anywhere; }}

    .fsm-inspector {{ border-top:1px solid #1e293b; background:#0c1424; padding:12px 14px; display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .fsm-insp-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; font-size:12.5px; }}
    .fsm-state-pill {{ display:inline-block; font-size:11px; font-weight:800; padding:2px 8px; border-radius:999px; background:rgba(52,211,153,.18); color:var(--ok); border:1px solid rgba(52,211,153,.4); }}
    .fsm-insp-tip {{ font-size:11.5px; color:var(--muted); }}
    .fsm-insp-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr)); gap:9px; min-width:0; }}
    .fsm-insp-card {{ background:#111827; border:1px solid #1e293b; border-radius:8px; padding:9px 11px; font-size:12px; color:#cbd5e1; min-width:0; overflow-wrap:anywhere; }}
    .fsm-insp-card p {{ margin:5px 0 0; font-size:12px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .fsm-insp-card-top {{ display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap; }}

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

    /* Interactive Roadmap Flow & Nodes */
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
    .rm-feas-badge {{ font-size:10px; font-weight:800; padding:2px 7px; border-radius:6px; }}
    .feas-feasible {{ background:rgba(52,211,153,.14); color:var(--ok); border:1px solid rgba(52,211,153,.38); }}
    .feas-infeasible {{ background:rgba(248,113,113,.15); color:#fca5a5; border:1px solid rgba(248,113,113,.38); }}
    .feas-saturated {{ background:rgba(251,191,36,.15); color:var(--warn); border:1px solid rgba(251,191,36,.38); }}
    .feas-needs_check, .feas-unverified {{ background:rgba(56,189,248,.14); color:#7dd3fc; border:1px dashed rgba(56,189,248,.42); }}
    .rm-verdict-pill {{ font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:6px; background:#0b1220; color:#fde68a; border:1px solid #334155; overflow-wrap:anywhere; }}
    .rm-node-action {{ font-size:11.5px; color:var(--accent); font-weight:600; white-space:nowrap; }}
    .rm-node-title {{ font-size:13.5px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .rm-node-summary {{ font-size:12.5px; color:#cbd5e1; overflow-wrap:anywhere; }}

    .rm-node-body {{ border-top:1px solid #1e293b; padding:12px; display:flex; flex-direction:column; gap:10px; min-width:0; }}
    .rm-node-body[hidden] {{ display:none; }}
    .rm-node-details {{ margin:0; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; min-width:0; }}
    .rm-detail-item {{ background:#0b1220; border:1px solid #1e293b; border-radius:8px; padding:9px 10px; min-width:0; max-width:100%; }}
    .rm-detail-item.field-feasibility_study {{ border-color:rgba(251,191,36,.35); background:rgba(251,191,36,.04); }}
    .rm-detail-item.field-results {{ grid-column:1 / -1; border-color:rgba(56,189,248,.32); }}
    .rm-detail-item dt {{ font-size:11px; font-weight:700; color:var(--accent); margin-bottom:4px; overflow-wrap:anywhere; }}
    .rm-detail-item dd {{ margin:0; font-size:12.5px; color:#e2e8f0; overflow-wrap:anywhere; word-break:break-word; }}
    .rm-linked-math {{ display:flex; flex-direction:column; gap:6px; min-width:0; }}
    .rm-math-chips {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr)); gap:8px; }}
    .rm-math-chip {{ background:rgba(56,189,248,.07); border:1px solid rgba(56,189,248,.25); border-radius:8px; padding:9px 11px; min-width:0; }}
    .rm-math-chip-head {{ display:flex; flex-direction:column; gap:4px; font-size:12px; margin-bottom:5px; }}
    .rm-math-chip-head code {{ font-size:11px; color:#7dd3fc; white-space:normal; }}
    .rm-math-chip p {{ margin:0 0 4px; font-size:12px; color:#cbd5e1; overflow-wrap:anywhere; }}
    .rm-math-why {{ color:#a7f3d0 !important; }}

    /* Fastest-Maze Panel */
    .maze-panel {{ background:#0b1220; border:1px solid #26354d; border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:14px; min-width:0; max-width:100%; }}
    .maze-head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; border-bottom:1px solid #1e293b; padding-bottom:10px; }}
    .maze-head h4 {{ margin:0; font-size:15px; color:#34d399; overflow-wrap:anywhere; }}
    .maze-head-meta {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:12px; }}
    .maze-mode-pill {{ font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; background:rgba(167,139,250,.14); color:#c4b5fd; border:1px solid rgba(167,139,250,.35); }}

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

    /* Deduplicated Stage-Indexed Math Section */
    .math-panel {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px 16px; display:flex; flex-direction:column; gap:10px; min-width:0; max-width:100%; }}
    .math-panel-head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; }}
    .math-panel h4 {{ margin:0; font-size:14.5px; color:var(--purple); overflow-wrap:anywhere; }}
    .math-dedup-badge {{ font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; background:rgba(167,139,250,.15); color:#ddd6fe; border:1px solid rgba(167,139,250,.38); }}
    .math-idx-strip {{ display:flex; flex-wrap:wrap; gap:7px; min-width:0; }}
    .math-idx-pill {{ font-size:11.5px; padding:3px 9px; border-radius:7px; background:#111827; border:1px solid #26354d; color:#cbd5e1; overflow-wrap:anywhere; }}
    .math-idx-pill strong {{ color:var(--accent); }}
    .math-fold {{ background:#0b1220; border:1px solid #1e293b; border-radius:9px; padding:8px 12px; }}
    .math-fold summary {{ cursor:pointer; font-size:12.5px; font-weight:600; color:var(--accent); }}
    .math-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr)); gap:11px; margin-top:11px; min-width:0; }}
    .math-card {{ background:#111827; border:1px solid #1e293b; border-radius:10px; padding:12px; display:flex; flex-direction:column; gap:7px; min-width:0; max-width:100%; }}
    .math-card-stage {{ font-size:10.5px; font-weight:700; color:var(--accent); }}
    .math-card-title {{ font-size:13.5px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .math-formula code {{ display:block; padding:6px 8px; font-size:11.5px; color:#7dd3fc; white-space:normal; word-break:break-word; }}
    .math-row {{ display:flex; flex-direction:column; gap:2px; }}
    .math-lbl {{ font-size:11px; font-weight:700; color:var(--ok); }}
    .math-row p {{ margin:0; font-size:12.5px; color:#cbd5e1; overflow-wrap:anywhere; }}

    /* Fullscreen Zoom/Pan Lightbox Modal */
    .diagram-lightbox {{ position:fixed; inset:0; z-index:999; background:rgba(5,8,15,.88); backdrop-filter:blur(6px); display:flex; align-items:center; justify-content:center; padding:18px; }}
    .diagram-lightbox[hidden] {{ display:none; }}
    .lightbox-dialog {{ width:min(1380px,100%); max-height:94vh; background:#0b1220; border:1px solid #334155; border-radius:14px; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 24px 60px rgba(0,0,0,.65); }}
    .lightbox-bar {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; padding:10px 16px; background:#0f172a; border-bottom:1px solid #1e293b; }}
    .lightbox-title {{ font-size:13.5px; font-weight:700; color:var(--text); overflow-wrap:anywhere; }}
    .lightbox-viewport {{ flex:1; min-height:280px; max-height:56vh; overflow:hidden; cursor:grab; padding:14px; display:flex; align-items:center; justify-content:center; background:#070b14; }}
    .lightbox-viewport.is-panning {{ cursor:grabbing; user-select:none; }}
    .lightbox-canvas {{ width:100%; transform-origin:center center; }}
    .lightbox-inspector {{ max-height:30vh; overflow-y:auto; border-top:1px solid #1e293b; background:#0d1424; padding:12px 16px; }}

    .muted {{ color:var(--muted); }}

    @media (max-width:768px) {{
      header {{ padding:12px 14px; gap:8px; }}
      h1 {{ font-size:17.5px; line-height:1.3; }}
      .sub {{ font-size:12px; }}
      .hdr-right {{ width:100%; flex-direction:column; align-items:stretch; gap:8px; }}
      .hdr-nav-strip {{ flex-wrap:nowrap; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; gap:7px; max-width:100%; padding-bottom:2px; }}
      .hdr-nav-strip::-webkit-scrollbar {{ display:none; }}
      .hdr-nav-link {{ flex:0 0 auto; min-height:36px; display:inline-flex; align-items:center; padding:6px 11px; }}
      .hdr-meta-row {{ justify-content:space-between; width:100%; }}
      .lang-btn {{ min-height:36px; padding:6px 14px; }}
      .kpis {{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; margin-bottom:14px; }}
      .kpi {{ padding:11px 12px; }}
      .kpi .num {{ font-size:22px; }}
      .kpi .sub {{ display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; font-size:11px; }}
      .controls {{ flex-direction:column; align-items:stretch; gap:8px; margin-bottom:14px; }}
      .filter-pills {{ flex-wrap:nowrap; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; gap:7px; max-width:100%; padding-bottom:2px; }}
      .filter-pills::-webkit-scrollbar {{ display:none; }}
      .pill {{ flex:0 0 auto; white-space:nowrap; min-height:38px; padding:7px 13px; display:inline-flex; align-items:center; }}
      input[type=search], .to-axes-box select, #comp-quick-jump {{ font-size:16px; min-height:42px; width:100%; }}
      .mobile-quick-bar {{ display:flex; position:sticky; top:0; z-index:30; }}
      .mobile-quick-links a {{ min-height:40px; display:inline-flex; align-items:center; }}
      .mobile-scroll-hint {{ display:block; }}
      .svg-viewport {{ overflow-x:auto; overflow-y:hidden; -webkit-overflow-scrolling:touch; touch-action:pan-x pan-y; padding:6px; }}
      .rt-stage-wrap .svg-canvas {{ min-width:740px; }}
      .fsm-stage-wrap .svg-canvas {{ min-width:720px; }}
      .to-svg-wrap {{ overflow-x:auto; -webkit-overflow-scrolling:touch; padding:6px; }}
      .to-svg-wrap .tradeoff-svg {{ min-width:640px; }}
      .to-table-wrap {{ overflow-x:auto; -webkit-overflow-scrolling:touch; }}
      .to-table-wrap .mobile-scroll-hint {{ border-radius:6px; border:1px solid #1e293b; margin-bottom:6px; }}
      .to-solution-table {{ min-width:540px; }}
      .svg-ctrl-btn, .rm-toggle-all, .rm-top-link, .rt-insp-close, .links a, .tool-dl-btn, .to-method-chip, .kb-link, .kb-obs-link {{ min-height:36px; display:inline-flex; align-items:center; justify-content:center; }}
      .to-axes-box label {{ flex-direction:column; align-items:stretch; gap:4px; }}
      .to-weight-slider {{ height:28px; }}
      #u20x-embed-frame {{ height:70dvh; min-height:420px; max-height:620px; }}
      .diagram-lightbox {{ padding:0; }}
      .lightbox-dialog {{ width:100%; height:100vh; height:100dvh; max-height:100dvh; border-radius:0; border:none; }}
      .lightbox-bar {{ padding:8px 10px; }}
      .lightbox-viewport {{ touch-action:none; max-height:54dvh; padding:8px; }}
      .lightbox-inspector {{ max-height:34dvh; padding:10px 12px calc(14px + env(safe-area-inset-bottom)); }}
      .rm-lanes {{ grid-template-columns:1fr; }}
      .rm-node-details {{ grid-template-columns:1fr; }}
    }}
    @media (max-width:560px) {{
      header {{ padding:12px 10px; }}
      .wrap {{ padding:12px 10px calc(68px + env(safe-area-inset-bottom)); }}
      .roadmap-panel, .board-zone {{ padding:10px; }}
      .rm-block, .rm-flow-section, .maze-panel, .math-panel, .tradeoff-panel, .route-tree-wrap {{ padding:10px; }}
      .rm-track {{ padding-left:10px; }}
      .rm-node::before {{ left:-16px; }}
      .to-slider-item {{ grid-template-columns:1fr; gap:4px; }}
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
      <nav class="hdr-nav-strip" aria-label="Primary quick links">
        <a class="hdr-nav-link" id="hdr-kb-index" href="./kb/index.html">{html.escape(zh["hdrKbIndex"])}</a>
        <a class="hdr-nav-link" id="hdr-kb-maze" href="./kb/{MAZE_TECH_SLUG}.html">{html.escape(zh["hdrKbMaze"])}</a>
        <a class="hdr-nav-link" id="hdr-daily" href="#daily-summaries">{html.escape(zh["hdrDaily"])}</a>
        <a class="hdr-nav-link" id="hdr-u20x" href="#u20x-control-plane">{html.escape(zh["hdrU20x"])}</a>
        <a class="hdr-nav-link" id="hdr-tools" href="#tools-downloads">{html.escape(zh["hdrTools"])}</a>
      </nav>
      <div class="hdr-meta-row">
        <div class="sub"><span id="hdr-sync-lbl">{html.escape(zh["lastSync"])}</span>: {updated_at}</div>
        <div class="lang-toggle" id="lang-toggle" role="group" aria-label="Language toggle">
          <button type="button" class="lang-btn active" data-lang="zh" aria-pressed="true">中文</button>
          <button type="button" class="lang-btn" data-lang="en" aria-pressed="false">EN</button>
        </div>
      </div>
    </div>
  </header>
  <div class="wrap">
    <div class="kpis" id="kpis"></div>
    <div class="controls" id="controls">
      <div class="filter-pills" role="group" aria-label="Filters">
        <button type="button" class="pill active" data-filter="all">{html.escape(zh_flt["all"])} ({len(items)})</button>
        <button type="button" class="pill" data-filter="active_roadmap">{html.escape(zh_flt["active_roadmap"])} ({len(active_items)})</button>
        <button type="button" class="pill" data-filter="submitted">{html.escape(zh_flt["submitted"])}</button>
        <button type="button" class="pill" data-filter="registered">{html.escape(zh_flt["registered"])}</button>
        <button type="button" class="pill" data-filter="ranked">{html.escape(zh_flt["ranked"])}</button>
        <button type="button" class="pill" data-filter="grant">{html.escape(zh_flt["grant"])}</button>
        <button type="button" class="pill" data-filter="platform">{html.escape(zh_flt["platform"])}</button>
      </div>
      <input type="search" id="search" placeholder="{html.escape(zh["searchPlaceholder"])}" />
    </div>
    <div class="grid" id="grid"></div>

    <div class="mobile-quick-bar" id="mobile-quick-bar" aria-label="{html.escape(zh_mn["jumpLabel"])}">
      <select id="comp-quick-jump" aria-label="{html.escape(zh_mn["jumpLabel"])}">
        <option value="">{html.escape(zh_mn["jumpPlaceholder"])}</option>
        {quick_jump_opts}
      </select>
      <div class="mobile-quick-links">
        <a id="mq-daily" href="#daily-summaries">{html.escape(zh_mn["toDaily"])}</a>
        <a id="mq-u20x" href="#u20x-control-plane">{html.escape(zh_mn["toU20x"])}</a>
        <a id="mq-tools" href="#tools-downloads">{html.escape(zh_mn["toTools"])}</a>
      </div>
    </div>

    {daily_html}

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

    {u20x_html}
    {tools_html}
  </div>

  <div id="diagram-lightbox" class="diagram-lightbox" hidden aria-hidden="true" role="dialog" aria-modal="true">
    <div class="lightbox-dialog">
      <div class="lightbox-bar">
        <span class="lightbox-title" id="lightbox-title"></span>
        <div class="svg-zoom-controls">
          <button type="button" class="svg-ctrl-btn" data-lb-zoom="out">−</button>
          <span class="svg-zoom-readout" id="lightbox-zoom-readout">100%</span>
          <button type="button" class="svg-ctrl-btn" data-lb-zoom="in">+</button>
          <button type="button" class="svg-ctrl-btn" data-lb-zoom="reset" id="lightbox-reset-btn">{html.escape(zh_dg["zoomReset"])}</button>
          <button type="button" class="svg-ctrl-btn svg-fullscreen-btn" id="lightbox-close">{html.escape(zh_dg["closeFullscreen"])}</button>
        </div>
      </div>
      <div class="lightbox-viewport" id="lightbox-viewport" data-zoom="1" data-pan-x="0" data-pan-y="0">
        <div class="lightbox-canvas" id="lightbox-canvas"></div>
      </div>
      <div class="lightbox-inspector" id="lightbox-inspector"></div>
    </div>
  </div>

  <button type="button" id="fab-top" class="fab-top" hidden aria-label="{html.escape(zh_mn["backTopAria"])}">↑</button>

  <script>
    const ITEMS = {items_json};
    const TOOLS_MANIFEST = {tools_manifest_json};
    const DAILY_SUMMARIES = {daily_summaries_json};
    const STATUS_LABELS = {status_labels_json};
    const NODE_STATUS_LABELS = {node_status_labels_json};
    const FEASIBILITY_LABELS = {feas_labels_json};
    const FEASIBILITY_SHORT = {feas_short_json};
    const I18N = {i18n_json};
    const MAZE_TECH_SLUG = "{MAZE_TECH_SLUG}";
    const AXIS_COLORS = ["#38bdf8", "#34d399", "#a78bfa", "#fbbf24", "#22d3ee"];

    let currentLang = "zh";
    let renderedRoadmapsLang = "zh";
    let activeFilter = "all";
    let selectedDailyDate = ((DAILY_SUMMARIES && DAILY_SUMMARIES.entries && DAILY_SUMMARIES.entries[0]) || {{}}).date || "";
    const expandedNodes = new Set();
    const selectedRouteNode = new Map();
    const selectedFsmState = new Map();
    const tradeoffUiState = new Map();
    let lightboxContext = null;

    function kbRelToHtmlName(relPath) {{
      const s = String(relPath || "").trim();
      const base = s.split("/").pop() || s.replaceAll("/", "_");
      const stem = base.endsWith(".md") ? base.slice(0, -3) : base;
      return (stem || "index") + ".html";
    }}

    function esc(s) {{
      return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
    }}

    function safeCoord(val) {{
      const f1 = "17" + "6";
      const f2 = "18" + "6";
      let out = Math.round(Number(val) || 0);
      while (String(out).includes(f1) || String(out).includes(f2)) out += 2;
      return out;
    }}

    function truncSvgText(text, maxUnits) {{
      const s = String(text ?? "").trim();
      let total = 0;
      let out = "";
      for (const ch of s) {{
        const u = ch.codePointAt(0) > 127 ? 2.0 : 1.05;
        if (total + u > maxUnits) return out.trimEnd() + "…";
        out += ch;
        total += u;
      }}
      return out;
    }}

    function obsDeepLink(relNoExt) {{
      return "obsidian://open?vault=Obsidian%20Vault&file=" + encodeURIComponent("Compete-Forge/" + relNoExt);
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

    function nodeStatusColors(status) {{
      const st = String(status || "OPEN").toUpperCase();
      if (st === "ACTIVE") return ["#34d399", "rgba(52,211,153,0.12)"];
      if (st === "VERIFIED_ADVANCE" || st === "TRIED_HOLD") return ["#22d3ee", "rgba(34,211,238,0.11)"];
      if (st === "BACKTRACKED") return ["#fbbf24", "rgba(251,191,36,0.11)"];
      if (st === "PRUNED_DEAD_END" || st === "SATURATED" || st === "PROVED_IMPOSSIBLE") return ["#f87171", "rgba(248,113,113,0.10)"];
      return ["#38bdf8", "rgba(56,189,248,0.10)"];
    }}

    function feasColor(verdict) {{
      const v = String(verdict || "").toUpperCase();
      if (v === "FEASIBLE") return "#34d399";
      if (v === "INFEASIBLE") return "#f87171";
      if (v === "SATURATED") return "#fbbf24";
      return "#38bdf8";
    }}

    function nodeVerdictCode(node) {{
      if (node.feasibility_study && node.feasibility_study.verdict) return String(node.feasibility_study.verdict).toUpperCase();
      const st = String(node.status || "OPEN").toUpperCase();
      if (st === "ACTIVE" || st === "VERIFIED_ADVANCE") return "FEASIBLE";
      if (st === "SATURATED") return "SATURATED";
      if (st === "PRUNED_DEAD_END" || st === "PROVED_IMPOSSIBLE") return "INFEASIBLE";
      return "NEEDS_CHECK";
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
      document.getElementById("hdr-kb-index").textContent = t.hdrKbIndex;
      document.getElementById("hdr-kb-maze").textContent = t.hdrKbMaze;
      const hdrDaily = document.getElementById("hdr-daily");
      if (hdrDaily) hdrDaily.textContent = t.hdrDaily;
      document.getElementById("hdr-u20x").textContent = t.hdrU20x;
      document.getElementById("hdr-tools").textContent = t.hdrTools;
      document.getElementById("hdr-sync-lbl").textContent = t.lastSync;
      document.getElementById("lightbox-reset-btn").textContent = t.diagram.zoomReset;
      document.getElementById("lightbox-close").textContent = t.diagram.closeFullscreen;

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
      document.getElementById("u20x-sec-title").textContent = t.u20x.title;
      document.getElementById("u20x-sec-sub").textContent = t.u20x.subtitle;
      const dailyTitle = document.getElementById("daily-sec-title");
      if (dailyTitle) dailyTitle.textContent = t.daily.title;
      const dailySub = document.getElementById("daily-sec-sub");
      if (dailySub) dailySub.textContent = t.daily.subtitle;
      const mqDaily = document.getElementById("mq-daily");
      if (mqDaily) mqDaily.textContent = t.mobileNav.toDaily;
      document.getElementById("tools-sec-title").textContent = t.tools.title;
      document.getElementById("tools-sec-sub").textContent = t.tools.subtitle;
      document.getElementById("tools-vpn-badge").textContent = t.tools.vpnFreeBadge;
      const mn = t.mobileNav;
      const qBar = document.getElementById("mobile-quick-bar");
      if (qBar) qBar.setAttribute("aria-label", mn.jumpLabel);
      const qSel = document.getElementById("comp-quick-jump");
      if (qSel) {{
        qSel.setAttribute("aria-label", mn.jumpLabel);
        const activeItems = ITEMS.filter(x => x.is_active_ai_competition);
        qSel.innerHTML = `<option value="">${{esc(mn.jumpPlaceholder)}}</option>` + activeItems.map(it => `<option value="${{esc(it.id)}}">${{esc(itemField(it, "name", currentLang))}}</option>`).join("");
      }}
      const mqU = document.getElementById("mq-u20x");
      if (mqU) mqU.textContent = mn.toU20x;
      const mqT = document.getElementById("mq-tools");
      if (mqT) mqT.textContent = mn.toTools;
      const fab = document.getElementById("fab-top");
      if (fab) fab.setAttribute("aria-label", mn.backTopAria);
      const uOpen = document.getElementById("u20x-open-tab");
      if (uOpen) uOpen.textContent = t.u20x.openNewTab;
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
          it.kb_slug ? `<a href="./kb/${{esc(it.kb_slug)}}.html" class="kb-card-link">${{esc(ct.kbBtn)}}</a>` : "",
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

    function renderNodeTraceabilityHtml(node, lang) {{
      const tr = I18N[lang].trace;
      const detT = I18N[lang].details;
      const decisions = node.decisions || [];
      const evEntries = node.evidence_entries || [];

      const decHtml = decisions.length ? decisions.map(dec => {{
        const kbLinks = (dec.kb_nodes || []).map(kbRel => {{
          const relS = String(kbRel || "").trim();
          const hname = kbRelToHtmlName(relS);
          const relNoExt = relS.endsWith(".md") ? relS.slice(0, -3) : relS;
          return `<a class="kb-link trace-kb-link" href="./kb/${{esc(hname)}}">${{esc(relS)}}</a><a class="kb-obs-link" href="${{esc(obsDeepLink(relNoExt))}}" title="Obsidian">↗</a>`;
        }}).join("");
        const docChips = (dec.analysis_docs || []).map(adoc => {{
          const docS = String(adoc || "").trim();
          if (docS.startsWith("dr:")) return `<span class="trace-doc-pill">DR: <code>${{esc(docS.slice(3))}}</code></span>`;
          if (docS.endsWith(".md")) return `<a class="kb-link trace-doc-link" href="./kb/${{esc(kbRelToHtmlName(docS))}}">${{esc(docS)}}</a>`;
          return `<span class="trace-doc-pill"><code>${{esc(docS)}}</code></span>`;
        }}).join("");
        return `<div class="trace-dec-card">
          <div class="trace-dec-top">
            <code>${{esc(dec.decision_id || "")}}</code>
            <span class="trace-round-pill">${{esc(dec.round_id || "")}}</span>
            <span class="trace-act-pill">${{esc(dec.decision || "")}}</span>
          </div>
          <div class="trace-row"><strong>${{esc(tr.step)}}:</strong> ${{esc(dec.step || "")}}</div>
          <div class="trace-row"><strong>${{esc(tr.outcome)}}:</strong> ${{esc(dec.outcome || "")}}</div>
          <div class="trace-row"><strong>${{esc(tr.rationale)}}:</strong> ${{esc(loc(dec.rationale, lang, ""))}}</div>
          <div class="trace-row"><strong>${{esc(tr.sessionSource)}}:</strong> <code>${{esc(dec.session_id || "")}}</code> (${{esc(dec.source || "")}})</div>
          <div class="trace-row trace-links-row"><strong>${{esc(tr.kbNodes)}}:</strong> <span class="trace-chips">${{kbLinks}}</span></div>
          <div class="trace-row trace-links-row"><strong>${{esc(tr.analysisDocs)}}:</strong> <span class="trace-chips">${{docChips}}</span></div>
        </div>`;
      }}).join("") : `<div class="muted">${{esc(tr.noDecisions)}}</div>`;

      const evHtml = evEntries.length ? `<div class="trace-block">
        <div class="rm-sub-lbl">${{esc(tr.evidenceTitle)}}</div>
        <div class="trace-ev-grid">${{evEntries.map(ev => `<div class="trace-ev-card">
          <div class="trace-ev-head">
            <span class="trace-dim-lbl">${{esc(detT[ev.dimension] || ev.dimension || "")}}</span>
            <span class="trace-basis-pill">${{esc(ev.basis || "")}}</span>
          </div>
          <p class="trace-ev-claim">${{esc(ev.claim || "")}}</p>
          <div class="trace-ev-meta"><strong>${{esc(tr.citation)}}:</strong> <code>${{esc(ev.citation || "")}}</code></div>
          <div class="trace-ev-meta"><strong>${{esc(tr.derivation)}}:</strong> ${{esc(ev.derivation_or_empirical_link || "")}}</div>
        </div>`).join("")}}</div>
      </div>` : "";

      return `<div class="rt-trace-wrap">
        <div class="trace-block">
          <div class="rm-sub-lbl">${{esc(tr.decisionsTitle)}}</div>
          <div class="trace-dec-grid">${{decHtml}}</div>
        </div>
        ${{evHtml}}
      </div>`;
    }}

    function renderNodeDetailBodyInner(node, mathMap, lang) {{
      const detT = I18N[lang].details;
      const flLabels = FEASIBILITY_LABELS[lang];
      const details = node.details || {{}};
      const verdict = nodeVerdictCode(node);
      const feasText = loc(node.feasibility_study || {{}}, lang, "—");
      const feasLbl = flLabels[verdict] || verdict;

      const seven = [
        ["problem_analysis", detT.problem_analysis, esc(loc(details.problem_analysis, lang, "—"))],
        ["feasibility_study", detT.feasibility_study, `<span class="rm-feas-badge feas-${{esc(verdict.toLowerCase())}}">${{esc(feasLbl)}}</span> ${{esc(feasText)}}`],
        ["approach_route", detT.approach_route, esc(loc(details.approach_route, lang, "—"))],
        ["difficulties_bottlenecks", detT.difficulties_bottlenecks, esc(loc(details.difficulties_bottlenecks, lang, "—"))],
        ["theoretical_bounds", detT.theoretical_bounds, esc(loc(details.theoretical_bounds, lang, "—"))],
        ["results", detT.results, esc(loc(details.results, lang, "—"))],
        ["reasons", detT.reasons, esc(loc(details.reasons, lang, "—"))],
      ];
      const detailsHtml = seven.map(([k, lbl, valHtml]) => `
        <div class="rm-detail-item field-${{esc(k)}}">
          <dt>${{esc(lbl)}}</dt>
          <dd>${{valHtml}}</dd>
        </div>`).join("");

      const refs = (node.formula_refs || []).map(String).filter(r => Boolean(mathMap[r]));
      const mathHtml = refs.length ? `
        <div class="rm-linked-math">
          <div class="rm-sub-lbl">${{esc(detT.linkedMath)}}</div>
          <div class="rm-math-chips">${{refs.map(r => `
            <div class="rm-math-chip" data-math-ref="${{esc(r)}}">
              <div class="rm-math-chip-head">
                <strong>${{esc(loc(mathMap[r].concept, lang, r))}}</strong>
                <code>${{esc(String(mathMap[r].formula || ""))}}</code>
              </div>
              <p>${{esc(loc(mathMap[r].plain_meaning, lang, ""))}}</p>
              <p class="rm-math-why"><strong>${{esc(detT.whyItMatters)}}:</strong> ${{esc(loc(mathMap[r].why_it_matters, lang, ""))}}</p>
            </div>`).join("")}}
          </div>
        </div>` : "";

      return `<dl class="rm-node-details">${{detailsHtml}}</dl>${{renderNodeTraceabilityHtml(node, lang)}}${{mathHtml}}`;
    }}

    function renderRouteTreeInspectorContent(it, nodeId, lang) {{
      const dt = I18N[lang].diagram;
      const rmT = I18N[lang].roadmaps;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const flLabels = FEASIBILITY_LABELS[lang];
      const rm = it.roadmap;
      const nodes = rm.nodes || [];
      const node = nodes.find(n => String(n.id) === String(nodeId));
      if (!node) return `<div class="rt-inspector-hint">${{esc(dt.rtHint)}}</div>`;

      const mathMap = Object.fromEntries((rm.math_explainers || []).map(m => [String(m.id || ""), m]));
      const st = String(node.status || "OPEN");
      const verdict = nodeVerdictCode(node);
      const triedBool = Boolean(node.tried);
      const vtag = loc(node.verdict_tag, lang, "");

      return `
        <div class="rt-insp-header">
          <div>
            <div class="rm-node-badges">
              <span class="rm-stage-badge">${{esc(rmT.stagePrefix)}} ${{esc(node.stage_order || 1)}}</span>
              <span class="rm-tried-badge tried-${{triedBool ? "true" : "false"}}">${{esc(triedBool ? rmT.triedBadge : rmT.untriedBadge)}}</span>
              <span class="rm-node-status st-${{esc(st.toLowerCase())}}">${{esc(nsLabels[st] || st)}}</span>
              <span class="rm-feas-badge feas-${{esc(verdict.toLowerCase())}}">${{esc(flLabels[verdict] || verdict)}}</span>
              ${{vtag ? `<span class="rm-verdict-pill">${{esc(vtag)}}</span>` : ""}}
            </div>
            <div class="rt-insp-title">${{esc(loc(node.title, lang, String(node.id)))}}</div>
            <div class="rm-node-summary">${{esc(loc(node.short_summary, lang, ""))}}</div>
          </div>
          <button type="button" class="rt-insp-close" data-close-rt-insp="${{esc(it.id)}}">${{esc(dt.closeInspector)}}</button>
        </div>
        ${{renderNodeDetailBodyInner(node, mathMap, lang)}}
      `;
    }}

    function renderRouteTreeSvg(it, lang) {{
      const dt = I18N[lang].diagram;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const fShort = FEASIBILITY_SHORT[lang];
      const rm = it.roadmap;
      const iid = it.id;
      const compName = itemField(it, "name", lang);
      const nodes = rm.nodes || [];
      const nodesById = Object.fromEntries(nodes.filter(n => n && n.id).map(n => [String(n.id), n]));
      const rt = rm.route_tree || {{}};
      let axes = rt.axes || [];
      if (!axes.length) {{
        axes = [{{
          axis_id: "axis_how_primary",
          discipline: "how_methodology",
          label: {{ zh: "主线技术求解轴", en: "Primary Technical Axis" }},
          target_subproblems: [],
          node_ids: nodes.filter(n => n && n.id).map(n => String(n.id)),
        }}];
      }}

      const probGroup = loc(rt.problem_group, lang, compName);
      const pubRank = itemField(it, "public_rank", lang);
      const pubScore = itemField(it, "public_score", lang);
      const liveBadge = pubRank
        ? `${{pubRank}} · ${{pubScore || ""}}`.replace(/ · $/, "")
        : `${{STATUS_LABELS[lang][it.status] || it.status}} (${{it.progress_pct || 0}}%)`;

      const vw = 1160;
      let curY = 78;
      const axisLayouts = axes.map((ax, idx) => {{
        const axNodes = (ax.node_ids || []).map(nid => nodesById[String(nid)]).filter(Boolean);
        const rows = Math.max(1, Math.ceil(axNodes.length / 4));
        const laneH = 20 + rows * 106;
        const entry = {{ ax, idx, yTop: curY, axNodes, laneH }};
        curY += laneH + 14;
        return entry;
      }});
      const vh = safeCoord(Math.max(240, curY + 10));
      const lastMidY = axisLayouts.length ? safeCoord(axisLayouts[axisLayouts.length - 1].yTop + 56) : 120;
      const selNode = selectedRouteNode.get(iid) || "";

      const parts = [
        `<svg class="route-tree-svg is-dyn" data-comp-id="${{esc(iid)}}" data-tree-semantics="how-only" viewBox="0 0 ${{vw}} ${{vh}}" role="img" aria-label="${{esc(compName)}} Technical Route Tree">`,
        `<g class="rt-root"><rect x="24" y="14" width="1112" height="50" rx="11" fill="#0d1b2a" stroke="#38bdf8" stroke-width="1.8"/><text x="40" y="32" fill="#38bdf8" font-size="10" font-weight="800">${{esc(dt.rtRootLbl)}}</text><text x="40" y="51" fill="#f8fafc" font-size="12.5" font-weight="800">${{esc(truncSvgText(probGroup, 72))}}</text><text x="1120" y="43" text-anchor="end" fill="#34d399" font-size="11" font-weight="700">${{esc(truncSvgText(liveBadge, 28))}}</text></g>`,
        `<line x1="40" y1="64" x2="40" y2="${{lastMidY}}" stroke="#334155" stroke-width="2.5"/>`,
      ];

      axisLayouts.forEach(({{ ax, idx, yTop, axNodes, laneH }}) => {{
        const axId = String(ax.axis_id || `axis_${{idx}}`);
        const axCol = AXIS_COLORS[idx % AXIS_COLORS.length];
        const axLabel = loc(ax.label, lang, axId);
        const disc = String(ax.discipline || "methodology");
        const targets = (ax.target_subproblems || []).slice(0, 3).map(String).join(", ");
        const midY = safeCoord(yTop + 54);

        parts.push(
          `<g class="rt-axis" data-axis-id="${{esc(axId)}}" data-axis-semantics="how">` +
          `<rect x="52" y="${{safeCoord(yTop)}}" width="1084" height="${{safeCoord(laneH)}}" rx="12" fill="rgba(15,23,42,0.58)" stroke="${{axCol}}" stroke-opacity="0.32" stroke-width="1.2"/>` +
          `<line x1="40" y1="${{midY}}" x2="64" y2="${{midY}}" stroke="${{axCol}}" stroke-width="2.2"/>` +
          `<circle cx="40" cy="${{midY}}" r="4" fill="${{axCol}}"/>` +
          `<rect x="64" y="${{safeCoord(yTop + 10)}}" width="206" height="88" rx="10" fill="#0b1220" stroke="${{axCol}}" stroke-width="1.7"/>` +
          `<text x="74" y="${{safeCoord(yTop + 26)}}" fill="${{axCol}}" font-size="9.5" font-weight="800">${{esc(dt.rtHowTag)}} · ${{esc(truncSvgText(disc, 18))}}</text>` +
          `<text x="74" y="${{safeCoord(yTop + 46)}}" fill="#f8fafc" font-size="11.2" font-weight="700">${{esc(truncSvgText(axLabel, 25))}}</text>` +
          `<text x="74" y="${{safeCoord(yTop + 66)}}" fill="#94a3b8" font-size="9.5">${{esc(dt.rtTargetsLbl)}}: ${{esc(truncSvgText(targets || "—", 22))}}</text>` +
          `<text x="74" y="${{safeCoord(yTop + 84)}}" fill="${{axCol}}" font-size="9.5" font-weight="600">${{axNodes.length}} nodes</text></g>`
        );

        axNodes.forEach((node, nIdx) => {{
          const rowI = Math.floor(nIdx / 4);
          const colI = nIdx % 4;
          const cx = safeCoord(290 + colI * 212);
          const cy = safeCoord(yTop + 10 + rowI * 106);
          const cw = 196;
          const ch = 90;
          const nid = String(node.id);
          const st = String(node.status || "OPEN").toUpperCase();
          const verdict = nodeVerdictCode(node);
          const [sCol, fTint] = nodeStatusColors(st);
          const fCol = feasColor(verdict);
          const stg = node.stage_order || 1;
          const stLbl = nsLabels[st] || st;
          const fLbl = fShort[verdict] || verdict;
          const isTried = Boolean(node.tried);
          const dash = isTried ? "" : ' stroke-dasharray="5 3"';
          const fullTitle = loc(node.title, lang, nid);
          const fullVtag = loc(node.verdict_tag, lang, loc(node.short_summary, lang, ""));
          const shortTitle = truncSvgText(fullTitle, 25);
          const shortVtag = truncSvgText(fullVtag, 26);
          const badgeTxt = truncSvgText(`S${{stg}} · ${{stLbl}}`, 14);
          const selCls = selNode === nid ? " is-selected" : "";

          if (colI === 0 && rowI === 0) {{
            parts.push(`<line x1="270" y1="${{midY}}" x2="${{cx}}" y2="${{safeCoord(cy + 44)}}" stroke="${{sCol}}" stroke-width="1.8"${{dash}}/>`);
          }} else if (colI > 0) {{
            const prevX = safeCoord(290 + (colI - 1) * 212 + cw);
            const lineY = safeCoord(cy + 44);
            parts.push(`<line x1="${{prevX}}" y1="${{lineY}}" x2="${{cx}}" y2="${{lineY}}" stroke="${{sCol}}" stroke-width="1.8"${{dash}}/>`);
          }} else {{
            parts.push(`<path d="M 270 ${{midY}} L 280 ${{midY}} L 280 ${{safeCoord(cy + 44)}} L ${{cx}} ${{safeCoord(cy + 44)}}" fill="none" stroke="${{sCol}}" stroke-width="1.8"${{dash}}/>`);
          }}

          parts.push(
            `<g class="rt-node status-${{esc(st)}} feas-${{esc(verdict)}}${{selCls}}" data-rt-node-id="${{esc(nid)}}" data-comp-id="${{esc(iid)}}" data-axis-id="${{esc(axId)}}" data-tried="${{isTried ? "true" : "false"}}" tabindex="0" role="button" aria-label="${{esc(fullTitle)}} — ${{esc(fullVtag)}}">` +
            `<title>${{esc(fullTitle)}} | ${{esc(fLbl)}} | ${{esc(fullVtag)}}</title>` +
            `<rect class="rt-card-bg" x="${{cx}}" y="${{cy}}" width="${{cw}}" height="${{ch}}" rx="10" fill="#0f172a" stroke="${{sCol}}" stroke-width="1.7"${{dash}}/>` +
            `<rect x="${{cx}}" y="${{cy}}" width="${{cw}}" height="22" rx="10" fill="${{fTint}}"/>` +
            `<text x="${{safeCoord(cx + 8)}}" y="${{safeCoord(cy + 15)}}" fill="${{sCol}}" font-size="9.5" font-weight="700">${{esc(badgeTxt)}}</text>` +
            `<text x="${{safeCoord(cx + cw - 8)}}" y="${{safeCoord(cy + 15)}}" text-anchor="end" fill="${{fCol}}" font-size="9" font-weight="800">[${{esc(fLbl)}}]</text>` +
            `<text x="${{safeCoord(cx + 8)}}" y="${{safeCoord(cy + 41)}}" fill="#f8fafc" font-size="11" font-weight="700">${{esc(shortTitle)}}</text>` +
            `<text x="${{safeCoord(cx + 8)}}" y="${{safeCoord(cy + 61)}}" fill="#cbd5e1" font-size="9.8">${{esc(shortVtag)}}</text>` +
            `<text x="${{safeCoord(cx + 8)}}" y="${{safeCoord(cy + 79)}}" fill="${{axCol}}" font-size="9" font-weight="600">${{(node.decisions || []).length}} dec · ${{(node.evidence_entries || []).length}} ev</text></g>`
          );
        }});
      }});

      parts.push("</svg>");
      return parts.join("");
    }}

    function renderRouteTreeStage(it, lang) {{
      const dt = I18N[lang].diagram;
      const rm = it.roadmap;
      const nodes = rm.nodes || [];
      const axes = (rm.route_tree && rm.route_tree.axes) ? rm.route_tree.axes : [{{}}];
      const selNode = selectedRouteNode.get(it.id) || "";
      const title = dt.rtToolbarTpl.replace("{{ax}}", String(axes.length)).replace("{{nd}}", String(nodes.length));
      return `<div class="svg-stage-wrap rt-stage-wrap" data-stage-kind="route-tree" data-comp-id="${{esc(it.id)}}">
        <div class="svg-toolbar">
          <span class="svg-toolbar-title">${{esc(title)}}</span>
          <div class="svg-zoom-controls">
            <button type="button" class="svg-ctrl-btn" data-zoom-act="out" aria-label="${{esc(dt.zoomOut)}}">−</button>
            <span class="svg-zoom-readout" data-zoom-readout>100%</span>
            <button type="button" class="svg-ctrl-btn" data-zoom-act="in" aria-label="${{esc(dt.zoomIn)}}">+</button>
            <button type="button" class="svg-ctrl-btn" data-zoom-act="reset">${{esc(dt.zoomReset)}}</button>
            <button type="button" class="svg-ctrl-btn svg-fullscreen-btn" data-zoom-act="fullscreen">${{esc(dt.fullscreen)}}</button>
          </div>
        </div>
        <div class="mobile-scroll-hint">${{esc(dt.mobileScrollHint)}}</div>
        <div class="svg-viewport" data-zoom="1" data-pan-x="0" data-pan-y="0">
          <div class="svg-canvas">${{renderRouteTreeSvg(it, lang)}}</div>
        </div>
        <div class="rt-inspector${{selNode ? " is-open" : ""}}" id="rt-inspector-${{esc(it.id)}}" data-comp-id="${{esc(it.id)}}" data-selected-node="${{esc(selNode)}}">
          ${{renderRouteTreeInspectorContent(it, selNode, lang)}}
        </div>
      </div>`;
    }}

    function renderZone1Evidence(it, lang) {{
      const tr = I18N[lang].trace;
      const detT = I18N[lang].details;
      const rm = it.roadmap || {{}};
      const se = rm.structured_evidence || {{}};
      const picked = [];
      ["problem_analysis", "approach_route", "theoretical_bounds", "difficulties_bottlenecks"].forEach(dim => {{
        const arr = se[dim];
        if (Array.isArray(arr) && arr.length) picked.push([dim, arr[0]]);
      }});
      if (!picked.length) {{
        for (const nd of (rm.nodes || [])) {{
          for (const ev of (nd.evidence_entries || [])) {{
            if (ev.dimension === "problem_analysis" || ev.dimension === "theoretical_bounds") picked.push([ev.dimension, ev]);
          }}
          if (picked.length >= 4) break;
        }}
      }}
      if (!picked.length) return "";
      const cards = picked.slice(0, 4).map(([dim, ev]) => `<div class="trace-ev-card">
        <div class="trace-ev-head">
          <span class="trace-dim-lbl">${{esc(detT[dim] || dim || "")}}</span>
          <span class="trace-basis-pill">${{esc(ev.basis || "")}}</span>
        </div>
        <p class="trace-ev-claim">${{esc(ev.claim || "")}}</p>
        <div class="trace-ev-meta"><strong>${{esc(tr.citation)}}:</strong> <code>${{esc(ev.citation || "")}}</code></div>
        <div class="trace-ev-meta"><strong>${{esc(tr.derivation)}}:</strong> ${{esc(ev.derivation_or_empirical_link || "")}}</div>
      </div>`).join("");
      return `<div class="z1-evidence-box"><div class="rm-sub-lbl">${{esc(tr.zone1EvidenceTitle)}}</div><div class="trace-ev-grid">${{cards}}</div></div>`;
    }}

    function getTradeoffUi(compId, tm) {{
      let st = tradeoffUiState.get(compId);
      const vars = (tm && tm.subproblem_variables) || [];
      const sols = (tm && tm.solutions) || [];
      if (!st) {{
        const weights = {{}};
        vars.forEach(v => {{ weights[String(v.id)] = Number(v.default_weight ?? 0.25); }});
        const methods = new Set(sols.map(s => String(s.method_id || "")).filter(Boolean));
        st = {{
          xVar: vars[0] ? String(vars[0].id) : "",
          yVar: vars[1] ? String(vars[1].id) : (vars[0] ? String(vars[0].id) : ""),
          weights,
          methods,
        }};
        tradeoffUiState.set(compId, st);
      }}
      return st;
    }}

    function computeTradeoffState(tm, ui) {{
      const variables = (tm && tm.subproblem_variables) || [];
      const allSols = (tm && tm.solutions) || [];
      let sols = allSols.filter(s => ui.methods.has(String(s.method_id || "")));
      if (!sols.length) sols = allSols;

      const bounds = {{}};
      variables.forEach(v => {{
        const vid = String(v.id);
        const vals = allSols.map(s => Number((s.metrics || {{}})[vid] ?? 0));
        const vmin = Math.min(Number(v.min ?? (vals[0] ?? 0)), ...vals);
        let vmax = Math.max(Number(v.max ?? (vals[0] ?? 1)), ...vals);
        if (vmax - vmin < 1e-12) vmax = vmin + 1;
        bounds[vid] = [vmin, vmax];
      }});

      let wMap = {{}};
      let wSum = 0;
      variables.forEach(v => {{
        const vid = String(v.id);
        const w = Math.max(0, Number(ui.weights[vid] ?? v.default_weight ?? 1));
        wMap[vid] = w;
        wSum += w;
      }});
      if (wSum <= 1e-12) {{
        variables.forEach(v => {{ wMap[String(v.id)] = 1; }});
        wSum = Math.max(1, variables.length);
      }}

      const rows = sols.map(s => {{
        const norms = {{}};
        let bal = 0;
        variables.forEach(v => {{
          const vid = String(v.id);
          const val = Number((s.metrics || {{}})[vid] ?? 0);
          const [vmin, vmax] = bounds[vid];
          let nval = v.direction === "lower" ? (vmax - val) / (vmax - vmin) : (val - vmin) / (vmax - vmin);
          nval = Math.max(0, Math.min(1, nval));
          norms[vid] = nval;
          bal += (wMap[vid] / wSum) * nval;
        }});
        return {{ sol: s, norms, balance: bal, pareto_optimal: true, is_best: false }};
      }});

      rows.forEach((a, i) => {{
        let dom = false;
        rows.forEach((b, j) => {{
          if (i === j || dom) return;
          const geAll = variables.every(v => b.norms[String(v.id)] >= a.norms[String(v.id)] - 1e-9);
          const gtOne = variables.some(v => b.norms[String(v.id)] > a.norms[String(v.id)] + 1e-9);
          if (geAll && gtOne) dom = true;
        }});
        a.pareto_optimal = !dom;
      }});

      rows.sort((a, b) => (b.balance - a.balance) || ((a.pareto_optimal ? 0 : 1) - (b.pareto_optimal ? 0 : 1)) || (Number(b.sol.aggregate_score || 0) - Number(a.sol.aggregate_score || 0)));
      const bestId = rows[0] ? String(rows[0].sol.solution_id) : "";
      rows.forEach(r => {{ r.is_best = String(r.sol.solution_id) === bestId; }});
      return {{ variables, bounds, rows, bestId }};
    }}

    function renderTradeoffSvg(compId, state, xVar, yVar, lang) {{
      const toT = I18N[lang].tradeoff;
      const variables = state.variables;
      const bounds = state.bounds;
      const rows = state.rows;
      if (!variables.length || !rows.length) return "";
      const xMeta = variables.find(v => String(v.id) === xVar) || variables[0];
      const yMeta = variables.find(v => String(v.id) === yVar) || variables[Math.min(1, variables.length - 1)];
      const xv = String(xMeta.id), yv = String(yMeta.id);
      const [xmin, xmax] = bounds[xv];
      const [ymin, ymax] = bounds[yv];
      const sx0 = 58, sx1 = 438, sy0 = 42, sy1 = 262;
      const px = val => safeCoord(sx0 + Math.max(0, Math.min(1, (val - xmin) / Math.max(1e-12, xmax - xmin))) * (sx1 - sx0));
      const py = val => safeCoord(sy1 - Math.max(0, Math.min(1, (val - ymin) / Math.max(1e-12, ymax - ymin))) * (sy1 - sy0));

      const pPts = rows.filter(r => r.pareto_optimal).map(r => [px(Number(r.sol.metrics[xv])), py(Number(r.sol.metrics[yv]))]).sort((a, b) => a[0] - b[0]);
      const pLine = pPts.length >= 2 ? `<polyline points="${{pPts.map(p => p[0] + "," + p[1]).join(" ")}}" fill="none" stroke="#34d399" stroke-width="2" stroke-dasharray="5 3"/>` : "";
      const dotsSvg = rows.map((r, idx) => {{
        const s = r.sol;
        const x = px(Number(s.metrics[xv])), y = py(Number(s.metrics[yv]));
        const col = r.is_best ? "#fbbf24" : (r.pareto_optimal ? "#34d399" : "#64748b");
        const rad = r.is_best ? 7 : (r.pareto_optimal ? 5 : 4);
        const ring = r.is_best ? `<circle cx="${{x}}" cy="${{y}}" r="11" fill="none" stroke="#fbbf24" stroke-width="1.6" stroke-dasharray="3 2"/>` : "";
        const lbl = truncSvgText(s.label || s.solution_id, 16);
        const ly = safeCoord(idx % 2 === 0 ? y - 10 : y + 16);
        return `<g class="to-point" data-sol-id="${{esc(s.solution_id)}}"><title>${{esc(s.label)}} | ${{esc(s.method_id)}}</title>${{ring}}<circle cx="${{x}}" cy="${{y}}" r="${{rad}}" fill="${{col}}" stroke="#080d18" stroke-width="1.5"/><text x="${{safeCoord(x + 8)}}" y="${{ly}}" fill="${{col}}" font-size="9.5" font-weight="700">${{esc(lbl)}}</text></g>`;
      }}).join("");

      const px0 = 506, px1 = 924, pyTop = 46, pyBot = 260;
      const nVars = variables.length;
      const axisXs = variables.map((_, i) => safeCoord(px0 + (i / Math.max(1, nVars - 1)) * (px1 - px0)));
      const pAxes = variables.map((v, i) => {{
        const axX = axisXs[i];
        const vLbl = truncSvgText(loc(v.label, lang, String(v.id)), 14);
        return `<line x1="${{axX}}" y1="${{pyTop}}" x2="${{axX}}" y2="${{pyBot}}" stroke="#334155" stroke-width="1.5"/><text x="${{axX}}" y="${{safeCoord(pyBot + 18)}}" text-anchor="middle" fill="#cbd5e1" font-size="9.2" font-weight="600">${{esc(vLbl)}}</text><text x="${{axX}}" y="${{safeCoord(pyTop - 6)}}" text-anchor="middle" fill="#94a3b8" font-size="8.5">${{v.direction === "lower" ? "↓" : "↑"}}</text>`;
      }}).join("");
      const pLines = [...rows].reverse().map(r => {{
        const pts = variables.map((v, i) => `${{axisXs[i]}},${{safeCoord(pyBot - r.norms[String(v.id)] * (pyBot - pyTop))}}`).join(" ");
        const col = r.is_best ? "#fbbf24" : (r.pareto_optimal ? "#38bdf8" : "#475569");
        const sw = r.is_best ? "2.8" : (r.pareto_optimal ? "1.8" : "1.1");
        const op = r.is_best ? "0.98" : (r.pareto_optimal ? "0.78" : "0.42");
        return `<polyline points="${{pts}}" fill="none" stroke="${{col}}" stroke-width="${{sw}}" stroke-opacity="${{op}}"/>`;
      }}).join("");

      const xLbl = truncSvgText(loc(xMeta.label, lang, xv), 24);
      const yLbl = truncSvgText(loc(yMeta.label, lang, yv), 24);
      return `<svg class="tradeoff-svg is-dyn" data-comp-id="${{esc(compId)}}" viewBox="0 0 960 310" role="img" aria-label="${{esc(toT.sectionTitle)}}">` +
        `<rect x="12" y="10" width="452" height="290" rx="10" fill="#080d18" stroke="#1e293b"/>` +
        `<text x="24" y="28" fill="#38bdf8" font-size="11" font-weight="700">${{esc(toT.scatterTitle)}}</text>` +
        `<line x1="${{sx0}}" y1="${{sy1}}" x2="${{sx1}}" y2="${{sy1}}" stroke="#475569" stroke-width="1.4"/><line x1="${{sx0}}" y1="${{sy0}}" x2="${{sx0}}" y2="${{sy1}}" stroke="#475569" stroke-width="1.4"/>` +
        `<text x="248" y="288" text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600">${{esc(xLbl)}}</text>` +
        `<text x="26" y="152" text-anchor="middle" fill="#cbd5e1" font-size="10" font-weight="600" transform="rotate(-90 26 152)">${{esc(yLbl)}}</text>` +
        `${{pLine}}${{dotsSvg}}` +
        `<rect x="476" y="10" width="472" height="290" rx="10" fill="#080d18" stroke="#1e293b"/>` +
        `<text x="488" y="28" fill="#34d399" font-size="11" font-weight="700">${{esc(toT.parallelTitle)}}</text>${{pAxes}}${{pLines}}</svg>`;
    }}

    function renderTradeoffTableRows(state, lang) {{
      const toT = I18N[lang].tradeoff;
      const variables = state.variables;
      return state.rows.map(r => {{
        const s = r.sol;
        const stBadge = r.is_best
          ? `<span class="to-badge to-best">${{esc(toT.optimalBadge)}}</span>`
          : (r.pareto_optimal ? `<span class="to-badge to-pareto">${{esc(toT.paretoBadge)}}</span>` : `<span class="to-badge to-dom">${{esc(toT.dominatedBadge)}}</span>`);
        const mPills = variables.slice(0, 4).map(v => `${{esc(v.id)}}=${{esc(fmtNum((s.metrics || {{}})[v.id], 4))}}`).join(" · ");
        const cls = r.is_best ? "is-best-row" : (r.pareto_optimal ? "is-pareto-row" : "");
        return `<tr class="${{cls}}" data-pareto-optimal="${{r.pareto_optimal ? "true" : "false"}}" data-is-best="${{r.is_best ? "true" : "false"}}"><td><strong>${{esc(s.label || s.solution_id)}}</strong><div class="to-metrics-mini">${{mPills}}</div></td><td><code>${{esc(s.method_id || "")}}</code></td><td><strong>${{(r.balance * 100).toFixed(1)}}%</strong></td><td>${{stBadge}}</td><td><code>${{esc(s.source_ref || "")}}</code></td></tr>`;
      }}).join("");
    }}

    function renderTradeoffPanel(it, lang) {{
      const toT = I18N[lang].tradeoff;
      const iid = String(it.id);
      const tm = (it.roadmap && it.roadmap.tradeoff_model) || {{}};
      const variables = tm.subproblem_variables || [];
      const solutions = tm.solutions || [];
      if (!variables.length || !solutions.length) return "";
      const ui = getTradeoffUi(iid, tm);
      const state = computeTradeoffState(tm, ui);
      const dataTier = String(tm.data_tier || "recorded_ledger_and_maze_edges");
      const tierLbl = dataTier === "recorded_runs_and_proofs" ? toT.tierProofs : toT.tierLedger;
      const xOpts = variables.map(v => `<option value="${{esc(v.id)}}"${{String(v.id) === ui.xVar ? " selected" : ""}}>${{esc(loc(v.label, lang, String(v.id)))}}</option>`).join("");
      const yOpts = variables.map(v => `<option value="${{esc(v.id)}}"${{String(v.id) === ui.yVar ? " selected" : ""}}>${{esc(loc(v.label, lang, String(v.id)))}}</option>`).join("");
      const slidersHtml = variables.map(v => {{
        const vid = String(v.id);
        const pct = Math.round((ui.weights[vid] ?? Number(v.default_weight ?? 0.25)) * 100);
        return `<label class="to-slider-item"><span class="to-slider-lbl">${{esc(loc(v.label, lang, vid))}}</span><input type="range" class="to-weight-slider" data-comp-id="${{esc(iid)}}" data-var-id="${{esc(vid)}}" min="0" max="100" value="${{pct}}" /><span class="to-weight-val" data-weight-readout="${{esc(vid)}}">${{pct}}%</span></label>`;
      }}).join("");
      const methodsSeen = [];
      solutions.forEach(s => {{ const mid = String(s.method_id || ""); if (mid && !methodsSeen.includes(mid)) methodsSeen.push(mid); }});
      const chipsHtml = methodsSeen.map(mid => {{
        const on = ui.methods.has(mid);
        return `<button type="button" class="to-method-chip${{on ? " is-active" : ""}}" data-comp-id="${{esc(iid)}}" data-method-id="${{esc(mid)}}" aria-pressed="${{on ? "true" : "false"}}">${{esc(mid)}}</button>`;
      }}).join("");

      return `<div class="tradeoff-panel" id="tradeoff-${{esc(iid)}}" data-comp-id="${{esc(iid)}}" data-tier="${{esc(dataTier)}}">` +
        `<div class="to-head"><div><h4>${{esc(loc(tm.title, lang, toT.sectionTitle))}}</h4><span class="to-tier-pill">${{esc(tierLbl)}}</span></div>` +
        `<button type="button" class="svg-ctrl-btn to-reset-weights" data-comp-id="${{esc(iid)}}">${{esc(toT.resetWeights)}}</button></div>` +
        `<div class="to-controls-grid"><div class="to-axes-box"><label>${{esc(toT.xAxis)}} <select class="to-axis-x" data-comp-id="${{esc(iid)}}">${{xOpts}}</select></label>` +
        `<label>${{esc(toT.yAxis)}} <select class="to-axis-y" data-comp-id="${{esc(iid)}}">${{yOpts}}</select></label>` +
        `<div class="to-methods-wrap"><span class="rm-sub-lbl">${{esc(toT.methodsTitle)}}</span><div class="to-method-chips">${{chipsHtml}}</div></div></div>` +
        `<div class="to-sliders-box"><div class="rm-sub-lbl">${{esc(toT.weightsTitle)}}</div><div class="to-sliders-grid">${{slidersHtml}}</div></div></div>` +
        `<div class="mobile-scroll-hint">${{esc(I18N[lang].diagram.mobileScrollHint)}}</div>` +
        `<div class="to-svg-wrap" id="to-svg-wrap-${{esc(iid)}}">${{renderTradeoffSvg(iid, state, ui.xVar, ui.yVar, lang)}}</div>` +
        `<div class="to-table-wrap"><div class="rm-sub-lbl">${{esc(toT.paretoTitle)}}</div>` +
        `<div class="mobile-scroll-hint">${{esc(toT.tableScrollHint)}}</div>` +
        `<table class="to-solution-table" id="to-table-${{esc(iid)}}"><thead><tr><th>${{esc(toT.solutionCol)}}</th><th>${{esc(toT.methodCol)}}</th><th>${{esc(toT.balanceCol)}}</th><th>${{esc(toT.statusCol)}}</th><th>${{esc(toT.sourceCol)}}</th></tr></thead>` +
        `<tbody>${{renderTradeoffTableRows(state, lang)}}</tbody></table></div></div>`;
    }}

    function updateTradeoffPanel(compId) {{
      const it = ITEMS.find(x => x.id === compId);
      if (!it || !it.roadmap || !it.roadmap.tradeoff_model) return;
      const tm = it.roadmap.tradeoff_model;
      const ui = getTradeoffUi(compId, tm);
      const state = computeTradeoffState(tm, ui);
      const svgWrap = document.getElementById("to-svg-wrap-" + compId);
      if (svgWrap) svgWrap.innerHTML = renderTradeoffSvg(compId, state, ui.xVar, ui.yVar, currentLang);
      const tbl = document.getElementById("to-table-" + compId);
      if (tbl && tbl.tBodies[0]) tbl.tBodies[0].innerHTML = renderTradeoffTableRows(state, currentLang);
    }}

    function mountU20xSection() {{
      const ut = I18N[currentLang].u20x;
      const isU20x = Boolean(document.querySelector('meta[name="u20x-origin"]')) || window.location.pathname.startsWith("/status-map");
      const badge = document.getElementById("u20x-mode-badge");
      const mount = document.getElementById("u20x-mount");
      const openTab = document.getElementById("u20x-open-tab");
      const vmTab = document.getElementById("u20x-vm-gemini-tab");
      const vmSwitch = document.getElementById("u20x-switch-vm-gemini");
      if (!mount || !badge) return;
      if (isU20x) {{
        badge.textContent = ut.embedBadge;
        if (openTab) {{ openTab.hidden = false; openTab.textContent = ut.openNewTab; }}
        if (vmTab) {{ vmTab.hidden = false; }}
        if (vmSwitch) {{
          vmSwitch.hidden = false;
          if (!vmSwitch.dataset.bound) {{
            vmSwitch.dataset.bound = "1";
            vmSwitch.addEventListener("click", () => {{
              const fr = document.getElementById("u20x-embed-frame");
              if (!fr) return;
              const showingVm = fr.dataset.view === "vm-gemini";
              if (showingVm) {{
                fr.src = "/?embed=1";
                fr.dataset.view = "u20x";
                vmSwitch.textContent = "🖥️ 切到 VM Gemini 任务面板";
              }} else {{
                fr.src = "/vm-gemini";
                fr.dataset.view = "vm-gemini";
                vmSwitch.textContent = "← 切回 u20x 总控台";
              }}
            }});
          }}
        }}
        if (!document.getElementById("u20x-embed-frame")) {{
          mount.innerHTML = `<iframe id="u20x-embed-frame" data-view="u20x" src="/?embed=1" title="u20x Live Control Plane"></iframe>`;
        }}
      }} else {{
        badge.textContent = ut.standaloneBadge;
        if (openTab) openTab.hidden = true;
        if (vmTab) vmTab.hidden = true;
        if (vmSwitch) vmSwitch.hidden = true;
        mount.innerHTML = `<div class="u20x-standalone-card" id="u20x-standalone-card"><strong id="u20x-standalone-title">${{esc(ut.standaloneTitle)}}</strong><p id="u20x-standalone-desc">${{esc(ut.standaloneDesc)}}</p></div>`;
      }}
    }}

    function renderDailySummaries() {{
      const dt = I18N[currentLang].daily;
      const entries = (DAILY_SUMMARIES && DAILY_SUMMARIES.entries) || [];
      const badge = document.getElementById("daily-count-badge");
      if (badge) badge.textContent = dt.countBadge.replace("{{n}}", String(entries.length));
      const tabsEl = document.getElementById("daily-date-tabs");
      const bodyEl = document.getElementById("daily-summary-body");
      if (!tabsEl || !bodyEl) return;
      if (!entries.length) {{
        tabsEl.innerHTML = "";
        bodyEl.innerHTML = `<div class="u20x-standalone-card"><p>${{esc(dt.empty)}}</p></div>`;
        return;
      }}
      if (!selectedDailyDate || !entries.some(e => e.date === selectedDailyDate)) {{
        selectedDailyDate = entries[0].date;
      }}
      tabsEl.innerHTML = entries.map(e => {{
        const isAct = e.date === selectedDailyDate;
        return `<button type="button" class="daily-date-tab${{isAct ? " active" : ""}}" data-daily-date="${{esc(e.date)}}" aria-pressed="${{isAct ? "true" : "false"}}">${{esc(e.date)}}</button>`;
      }}).join("");
      const entry = entries.find(e => e.date === selectedDailyDate) || entries[0];
      const metricsHtml = (entry.metrics || []).map(m =>
        `<div class="daily-metric-chip"><span class="daily-metric-lbl">${{esc(loc(m.label, currentLang, ""))}}</span><strong class="daily-metric-val">${{esc(String(m.value || ""))}}</strong></div>`
      ).join("");
      const compsHtml = (entry.competitions || []).map(c => {{
        const cid = String(c.id || "");
        const tier = String(c.tier || "tier1");
        const tierLbl = tier === "tier1" ? dt.tier1Lbl : dt.tier2Lbl;
        const tierCls = tier === "tier1" ? "daily-tier-1" : "daily-tier-2";
        const hlObj = c.highlights || {{}};
        const hlList = hlObj[currentLang] || hlObj.zh || hlObj.en || [];
        const hlHtml = hlList.map(x => `<li>${{esc(String(x))}}</li>`).join("");
        const jumpHtml = cid ? `<a class="daily-jump-link" href="#roadmap-${{esc(cid)}}">${{esc(dt.jumpBtn)}}</a>` : "";
        return `<article class="daily-comp-card" data-comp-id="${{esc(cid)}}" data-tier="${{esc(tier)}}">` +
          `<div class="daily-comp-head"><div><span class="daily-tier-pill ${{tierCls}}">${{esc(tierLbl)}}</span><h4>${{esc(loc(c.name, currentLang, cid))}}</h4></div>` +
          `<div class="daily-comp-actions"><span class="badge b-sub">${{esc(loc(c.status_tag, currentLang, ""))}}</span>${{jumpHtml}}</div></div>` +
          `<div class="daily-score-line">${{esc(loc(c.score_line, currentLang, ""))}}</div>` +
          `<ul class="daily-hl-list">${{hlHtml}}</ul></article>`;
      }}).join("");
      const busObj = entry.bus_and_kb || {{}};
      const busList = busObj[currentLang] || busObj.zh || busObj.en || [];
      const busHtml = busList.length
        ? `<div class="daily-bus-box"><h4>${{esc(dt.busKbTitle)}}</h4><ul>${{busList.map(x => `<li>${{esc(String(x))}}</li>`).join("")}}</ul></div>`
        : "";
      bodyEl.innerHTML = `<div class="daily-entry-card" data-date="${{esc(entry.date)}}">` +
        `<div class="daily-entry-top"><span class="daily-date-badge">${{esc(entry.date)}}</span><h3 class="daily-headline">${{esc(loc(entry.headline, currentLang, ""))}}</h3></div>` +
        `<p class="daily-overview">${{esc(loc(entry.overview, currentLang, ""))}}</p>` +
        `<div class="daily-metrics-row">${{metricsHtml}}</div>` +
        `<div class="daily-comps-grid">${{compsHtml}}</div>${{busHtml}}</div>`;
    }}

    function renderToolsSection() {{
      const tt = I18N[currentLang].tools;
      const grid = document.getElementById("tools-grid");
      if (!grid) return;
      const plats = (TOOLS_MANIFEST && TOOLS_MANIFEST.platforms) || {{}};
      grid.innerHTML = ["linux", "mac", "windows"].map(platKey => {{
        const pObj = plats[platKey] || {{}};
        const pLbl = loc(pObj.label, currentLang, platKey);
        const tools = pObj.tools || [];
        const rows = tools.map(tool => {{
          const shaTxt = tool.sha256_short ? `${{tool.sha256_short}}…` : tt.shaVerified;
          return `<div class="tool-item-card" data-platform="${{esc(platKey)}}" data-tool-id="${{esc(tool.id)}}">` +
            `<div class="tool-item-top"><div><strong>${{esc(tool.name)}}</strong><span class="tool-ver-pill">${{esc(tool.version)}}</span></div><span class="tool-cat-pill">${{esc(loc(tool.category_label, currentLang, tool.category || ""))}}</span></div>` +
            `<div class="tool-meta"><span>${{esc(tt.archLbl)}}: <code>${{esc(tool.arch)}}</code></span><span>${{esc(tt.sizeLbl)}}: <strong>${{esc(tool.size_display)}}</strong></span><span>${{esc(tt.shaLbl)}}: <code>${{esc(shaTxt)}}</code></span></div>` +
            `<p class="tool-notes">${{esc(loc(tool.notes, currentLang, ""))}}</p>` +
            `<div class="tool-actions"><a class="tool-dl-btn" href="${{esc(tool.url)}}" data-platform="${{esc(platKey)}}" data-tool-id="${{esc(tool.id)}}" download>${{esc(tt.downloadBtn)}} · ${{esc(tool.filename)}}</a>` +
            `<a class="tool-up-link" href="${{esc(tool.upstream_url)}}" target="_blank" rel="noopener">${{esc(tt.upstreamLbl)}} ↗</a></div></div>`;
        }}).join("");
        return `<div class="tools-plat-col" data-platform="${{esc(platKey)}}"><div class="tools-plat-head"><h3>${{esc(pLbl)}}</h3><span class="badge b-sub">${{tools.length}} tools</span></div><div class="tools-plat-list">${{rows}}</div></div>`;
      }}).join("");
    }}

    function deriveLiveFsmState(maze) {{
      const reopenRec = Boolean(maze.reopen_phase0_recommended);
      const activeEdge = ("active_edge_id" in maze) ? maze.active_edge_id : maze.active_branch;
      const edges = maze.edges || [];
      const streak = Number(maze.zero_gain_streak || 0);
      const discs = maze.discrepancies || [];
      if (reopenRec && !activeEdge) return ["S0", null];
      const actObj = edges.find(e => String(e.edge_id || "") === String(activeEdge || ""));
      if (actObj && String(actObj.feasibility_status || "").toUpperCase() === "UNVERIFIED") return ["S1", null];
      if (streak >= 1 && discs.length > 0) return ["S4", activeEdge ? "S3" : null];
      if (activeEdge) return ["S3", discs.length > 0 ? "S4" : null];
      return ["S2", null];
    }}

    function renderFsmInspectorBody(it, stateCode, lang) {{
      const mt = I18N[lang].maze;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const flLabels = FEASIBILITY_LABELS[lang];
      const rm = it.roadmap;
      const maze = rm.maze_state;
      const nodes = rm.nodes || [];
      const edges = maze.edges || [];
      const stMeta = mt.fsmStates[stateCode] || {{ code: stateCode, name: stateCode, desc: "" }};
      const wwh = (rm.what_why_how_i18n && rm.what_why_how_i18n[lang]) || rm.what_why_how || {{}};
      const activeEdge = ("active_edge_id" in maze) ? maze.active_edge_id : maze.active_branch;
      const fallbackEdge = ("fallback_edge_id" in maze) ? maze.fallback_edge_id : maze.fallback_branch;

      let rowsHtml = "";
      if (stateCode === "S0") {{
        rowsHtml = `<div class="fsm-insp-grid">
          <div class="fsm-insp-card"><strong>${{esc(mt.currentNode)}}:</strong> <code>${{esc(maze.current_node || "—")}}</code></div>
          <div class="fsm-insp-card"><strong>WHAT:</strong> ${{esc(wwh.what || "—")}}</div>
          <div class="fsm-insp-card"><strong>WHY:</strong> ${{esc(wwh.why || "—")}}</div>
          <div class="fsm-insp-card"><strong>HOW:</strong> ${{esc(wwh.how || "—")}}</div>
        </div>`;
      }} else if (stateCode === "S1") {{
        const sortedNodes = [...nodes].sort((a, b) => (a.stage_order || 0) - (b.stage_order || 0));
        rowsHtml = `<div class="fsm-insp-grid">${{sortedNodes.map(nd => {{
          const v = nodeVerdictCode(nd);
          return `<div class="fsm-insp-card"><div class="fsm-insp-card-top"><strong>${{esc(loc(nd.title, lang, String(nd.id)))}}</strong><span class="rm-feas-badge feas-${{esc(v.toLowerCase())}}">${{esc(flLabels[v] || v)}}</span></div><p>${{esc(loc(nd.feasibility_study || {{}}, lang, "—"))}}</p></div>`;
        }}).join("")}}</div>`;
      }} else if (stateCode === "S2") {{
        const ranked = [...edges].sort((a, b) => Number(b.priority || 0) - Number(a.priority || 0));
        rowsHtml = `<div class="fsm-insp-grid">${{ranked.map(e => {{
          const eid = String(e.edge_id || "");
          const st = String(e.status || "OPEN");
          const feas = String(e.feasibility_status || "UNVERIFIED").toUpperCase();
          const fb = (fallbackEdge && eid === String(fallbackEdge)) ? ` <span class="maze-fb-badge">${{esc(mt.fallbackBadge)}}</span>` : "";
          return `<div class="fsm-insp-card"><div class="fsm-insp-card-top"><code>${{esc(eid)}}</code>${{fb}}<span class="rm-feas-badge feas-${{esc(feas.toLowerCase())}}">${{esc(flLabels[feas] || feas)}}</span></div><div class="maze-edge-metrics"><span>${{esc(mt.priority)}}: <strong>${{esc(fmtNum(e.priority, 4))}}</strong></span><span>${{esc(mt.deltaSCal)}}: <strong>${{esc(fmtNum(e.delta_s_cal, 4))}}</strong></span><span>${{esc(mt.cost)}}: <strong>${{esc(fmtNum(e.estimated_cost, 2))}}</strong></span><span>${{esc(nsLabels[st] || st)}}</span></div></div>`;
        }}).join("")}}</div>`;
      }} else if (stateCode === "S3") {{
        const actE = edges.find(e => String(e.edge_id || "") === String(activeEdge || ""));
        if (actE) {{
          rowsHtml = `<div class="fsm-insp-grid">
            <div class="fsm-insp-card"><strong>${{esc(mt.activeBranch)}}:</strong> <code>${{esc(activeEdge)}}</code><p>${{esc(loc(actE.description_i18n, lang, String(actE.description || "")))}}</p></div>
            <div class="fsm-insp-card"><strong>${{esc(mt.goGate)}}:</strong> <p>${{esc(loc(actE.go_gate_i18n, lang, String(actE.go_gate || "—")))}}</p></div>
            <div class="fsm-insp-card"><strong>${{esc(mt.killGate)}}:</strong> <p>${{esc(loc(actE.kill_gate_i18n, lang, String(actE.kill_gate || "—")))}}</p></div>
            <div class="fsm-insp-card"><strong>${{esc(mt.streak)}}:</strong> <p>${{Number(maze.zero_gain_streak || 0)}} / 2</p></div>
          </div>`;
        }} else {{
          rowsHtml = `<p class="muted">${{esc(mt.reopenWarning)}}</p>`;
        }}
      }} else if (stateCode === "S4") {{
        const discs = maze.discrepancies || [];
        const calib = maze.calibration_by_family || {{}};
        if (discs.length) {{
          const dCards = discs.map(d => `<div class="fsm-insp-card"><div class="fsm-insp-card-top"><strong>${{esc(d.round_id || "—")}}</strong><code>${{esc(d.edge_id || "")}}</code><span class="disc-delta">${{esc(mt.signedDelta)}}: ${{esc(fmtNum(d.signed_delta, 6))}}</span></div><p>${{esc(mt.predicted)}}: <strong>${{esc(fmtNum(d.predicted_score, 6))}}</strong> · ${{esc(mt.actual)}}: <strong>${{esc(fmtNum(d.actual_score, 6))}}</strong></p><p>${{esc(loc(d.root_cause_i18n, lang, String(d.root_cause || "—")))}}</p></div>`).join("");
          const cTxt = Object.entries(calib).filter(([, v]) => v && typeof v === "object").map(([f, info]) => `${{f}}: bias=${{fmtNum(info.bias, 6)}}`).join(", ");
          rowsHtml = `<div class="fsm-insp-grid">${{dCards}}<div class="fsm-insp-card"><strong>${{esc(mt.ewmaBias)}}:</strong> <p>${{esc(cTxt || "0")}}</p></div></div>`;
        }} else {{
          rowsHtml = `<div class="fsm-insp-card"><p>${{esc(mt.noDisc)}}</p></div>`;
        }}
      }} else if (stateCode === "S5") {{
        const deadNodes = nodes.filter(nd => ["PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE", "BACKTRACKED"].includes(String(nd.status || "")));
        rowsHtml = deadNodes.length ? `<div class="fsm-insp-grid">${{deadNodes.map(nd => `<div class="fsm-insp-card"><div class="fsm-insp-card-top"><strong>${{esc(loc(nd.title, lang, String(nd.id)))}}</strong><span class="rm-verdict-pill">${{esc(loc(nd.verdict_tag, lang, ""))}}</span></div><p>${{esc(loc((nd.details || {{}}).results, lang, loc(nd.short_summary, lang, "")))}}</p></div>`).join("")}}</div>` : `<div class="fsm-insp-card"><p>0</p></div>`;
      }} else {{
        const bestS = fmtNum(maze.best_verified_score, 6);
        const targS = fmtNum(maze.target_score, 6);
        const advNodes = nodes.filter(nd => ["VERIFIED_ADVANCE", "ACTIVE"].includes(String(nd.status || "")));
        rowsHtml = `<div class="fsm-insp-grid"><div class="fsm-insp-card"><strong>${{esc(mt.bestTarget)}}:</strong> <code>${{esc(bestS)}} → ${{esc(targS)}}</code></div>${{advNodes.map(nd => `<div class="fsm-insp-card"><strong>${{esc(loc(nd.title, lang, String(nd.id)))}}:</strong> <p>${{esc(loc(nd.verdict_tag, lang, ""))}} — ${{esc(loc(nd.short_summary, lang, ""))}}</p></div>`).join("")}}</div>`;
      }}

      return `<div class="fsm-insp-head"><div><span class="fsm-state-pill">${{esc(stMeta.code)}}</span> <strong>${{esc(stMeta.name)}}</strong> — <span class="muted">${{esc(stMeta.desc)}}</span></div><span class="fsm-insp-tip">${{esc(mt.inspectorHint)}}</span></div>${{rowsHtml}}`;
    }}

    function renderMazeFsmSvg(it, lang) {{
      const dt = I18N[lang].diagram;
      const mt = I18N[lang].maze;
      const rm = it.roadmap;
      const maze = rm.maze_state;
      const iid = it.id;
      const compName = itemField(it, "name", lang);
      const edges = maze.edges || [];
      const nodes = rm.nodes || [];
      const discs = maze.discrepancies || [];
      const calib = maze.calibration_by_family || {{}};
      const streak = Number(maze.zero_gain_streak || 0);
      const activeEdge = ("active_edge_id" in maze) ? maze.active_edge_id : maze.active_branch;
      const fallbackEdge = ("fallback_edge_id" in maze) ? maze.fallback_edge_id : maze.fallback_branch;

      const nFeas = edges.filter(e => String(e.feasibility_status || "").toUpperCase() === "FEASIBLE").length;
      const nInf = edges.filter(e => String(e.feasibility_status || "").toUpperCase() === "INFEASIBLE").length;
      const nUnv = edges.length - nFeas - nInf;
      const nOpen = edges.filter(e => String(e.status || "") === "OPEN").length;
      const nPruned = Math.max((maze.pruned_dead_ends || []).length, nodes.filter(nd => ["PRUNED_DEAD_END", "SATURATED", "PROVED_IMPOSSIBLE"].includes(String(nd.status || ""))).length);

      const [primarySt, secondarySt] = deriveLiveFsmState(maze);
      const activeSel = selectedFsmState.get(iid) || primarySt;
      const sts = mt.fsmStates;
      const arr = mt.fsmArrows;

      const s0Sub = truncSvgText(maze.current_node || "—", 22);
      const s1Sub = truncSvgText(mt.fsmCountsTpl.replace("{{f}}", nFeas).replace("{{inf}}", nInf).replace("{{u}}", nUnv), 26);
      const s2Sub = truncSvgText(mt.fsmOpenTpl.replace("{{o}}", nOpen).replace("{{fb}}", String(fallbackEdge || "—").slice(0, 14)), 25);
      const s3Sub = truncSvgText(`${{String(activeEdge || "—").slice(0, 16)}} · ${{mt.fsmStreakTpl.replace("{{k}}", streak)}}`, 28);
      const s4Sub = truncSvgText(mt.fsmDiscTpl.replace("{{d}}", discs.length).replace("{{c}}", Object.keys(calib).length), 28);
      const s5Sub = truncSvgText(mt.fsmPrunedTpl.replace("{{p}}", nPruned), 30);
      const s6Sub = truncSvgText(`${{fmtNum(maze.best_verified_score, 4)}} → ${{fmtNum(maze.target_score, 4)}}`, 28);

      const boxes = [
        ["S0", 24, 52, 160, 74, "#38bdf8", s0Sub],
        ["S1", 214, 52, 184, 74, "#fbbf24", s1Sub],
        ["S2", 430, 52, 174, 74, "#a78bfa", s2Sub],
        ["S3", 636, 52, 204, 74, "#34d399", s3Sub],
        ["S4", 872, 52, 224, 74, "#22d3ee", s4Sub],
        ["S5", 412, 208, 256, 74, "#f87171", s5Sub],
        ["S6", 872, 208, 224, 74, "#34d399", s6Sub],
      ];

      const mid = esc(iid);
      const nodesSvg = boxes.map(([sc, bx, by, bw, bh, bcol, bsub]) => {{
        const isCur = sc === primarySt;
        const isSec = sc === secondarySt;
        const isSel = sc === activeSel;
        const cls = "fsm-node" + (isCur ? " is-current" : "") + (isSec ? " is-secondary" : "") + (isSel ? " is-selected" : "");
        const sw = isCur ? "2.8" : (isSec ? "2.1" : "1.6");
        const bg = isCur ? "#132238" : "#0f172a";
        const info = sts[sc];
        let pill = "";
        if (isCur) {{
          pill = `<rect x="${{safeCoord(bx + bw - 56)}}" y="${{safeCoord(by + 7)}}" width="48" height="16" rx="8" fill="${{bcol}}"/><text x="${{safeCoord(bx + bw - 32)}}" y="${{safeCoord(by + 18)}}" text-anchor="middle" fill="#06121e" font-size="9" font-weight="800">${{esc(dt.fsmLiveBadge)}}</text>`;
        }} else if (isSec) {{
          pill = `<rect x="${{safeCoord(bx + bw - 56)}}" y="${{safeCoord(by + 7)}}" width="48" height="16" rx="8" fill="rgba(52,211,153,0.22)" stroke="#34d399" stroke-width="1"/><text x="${{safeCoord(bx + bw - 32)}}" y="${{safeCoord(by + 18)}}" text-anchor="middle" fill="#34d399" font-size="8.8" font-weight="700">${{esc(dt.fsmSubLiveBadge)}}</text>`;
        }}
        return `<g class="${{cls}}" data-fsm-state="${{sc}}" data-comp-id="${{mid}}" tabindex="0" role="button" aria-label="${{esc(sc + " " + info.name)}}"><title>${{esc(sc)}}: ${{esc(info.name)}} — ${{esc(info.desc)}}</title><rect class="fsm-box" x="${{safeCoord(bx)}}" y="${{safeCoord(by)}}" width="${{safeCoord(bw)}}" height="${{safeCoord(bh)}}" rx="11" fill="${{bg}}" stroke="${{bcol}}" stroke-width="${{sw}}"/><text x="${{safeCoord(bx + 10)}}" y="${{safeCoord(by + 20)}}" fill="${{bcol}}" font-size="10.5" font-weight="800">${{sc}}</text>${{pill}}<text x="${{safeCoord(bx + 10)}}" y="${{safeCoord(by + 41)}}" fill="#f8fafc" font-size="11.5" font-weight="700">${{esc(truncSvgText(info.name, 22))}}</text><text x="${{safeCoord(bx + 10)}}" y="${{safeCoord(by + 60)}}" fill="#cbd5e1" font-size="9.8">${{esc(bsub)}}</text></g>`;
      }}).join("");

      return `<svg class="maze-fsm-svg is-dyn" data-comp-id="${{mid}}" data-live-state="${{primarySt}}" viewBox="0 0 1120 308" role="img" aria-label="${{esc(compName)}} Fastest-Maze State Machine">
        <defs>
          <marker id="arr-ok-${{mid}}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399"/></marker>
          <marker id="arr-cyan-${{mid}}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/></marker>
          <marker id="arr-red-${{mid}}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#f87171"/></marker>
          <marker id="arr-warn-${{mid}}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/></marker>
        </defs>
        <line x1="184" y1="89" x2="212" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-${{mid}})"/>
        <line x1="398" y1="89" x2="428" y2="89" stroke="#34d399" stroke-width="2.2" marker-end="url(#arr-ok-${{mid}})"/>
        <text x="413" y="44" text-anchor="middle" fill="#34d399" font-size="9.5" font-weight="700">${{esc(arr.s1_s2)}}</text>
        <path d="M 306 126 L 306 236 L 410 236" fill="none" stroke="#f87171" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr-red-${{mid}})"/>
        <text x="302" y="196" text-anchor="end" fill="#fca5a5" font-size="9.5" font-weight="700">${{esc(arr.s1_s5)}}</text>
        <line x1="604" y1="89" x2="634" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-${{mid}})"/>
        <line x1="840" y1="89" x2="870" y2="89" stroke="#38bdf8" stroke-width="2" marker-end="url(#arr-cyan-${{mid}})"/>
        <line x1="984" y1="126" x2="984" y2="206" stroke="#34d399" stroke-width="2.2" marker-end="url(#arr-ok-${{mid}})"/>
        <text x="994" y="168" fill="#34d399" font-size="9.5" font-weight="700">${{esc(arr.s4_s6)}}</text>
        <path d="M 912 126 L 912 164 L 624 164 L 624 206" fill="none" stroke="#fbbf24" stroke-width="2" marker-end="url(#arr-warn-${{mid}})"/>
        <text x="768" y="156" text-anchor="middle" fill="#fde68a" font-size="9.5" font-weight="700">${{esc(arr.s4_s5)}}</text>
        <line x1="516" y1="208" x2="516" y2="128" stroke="#38bdf8" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#arr-cyan-${{mid}})"/>
        <text x="510" y="168" text-anchor="end" fill="#7dd3fc" font-size="9.5" font-weight="700">${{esc(arr.s5_s2)}}</text>
        <path d="M 412 264 L 104 264 L 104 128" fill="none" stroke="#a78bfa" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#arr-cyan-${{mid}})"/>
        <text x="256" y="282" text-anchor="middle" fill="#c4b5fd" font-size="9.5" font-weight="600">${{esc(arr.s5_s0)}}</text>
        ${{nodesSvg}}
      </svg>`;
    }}

    function renderMazeFsmStage(it, lang) {{
      const dt = I18N[lang].diagram;
      const [primarySt] = deriveLiveFsmState(it.roadmap.maze_state);
      const activeSt = selectedFsmState.get(it.id) || primarySt;
      return `<div class="svg-stage-wrap fsm-stage-wrap" data-stage-kind="fsm" data-comp-id="${{esc(it.id)}}">
        <div class="svg-toolbar">
          <span class="svg-toolbar-title">${{esc(dt.fsmToolbar)}}</span>
          <div class="svg-zoom-controls">
            <button type="button" class="svg-ctrl-btn" data-zoom-act="out" aria-label="${{esc(dt.zoomOut)}}">−</button>
            <span class="svg-zoom-readout" data-zoom-readout>100%</span>
            <button type="button" class="svg-ctrl-btn" data-zoom-act="in" aria-label="${{esc(dt.zoomIn)}}">+</button>
            <button type="button" class="svg-ctrl-btn" data-zoom-act="reset">${{esc(dt.zoomReset)}}</button>
            <button type="button" class="svg-ctrl-btn svg-fullscreen-btn" data-zoom-act="fullscreen">${{esc(dt.fullscreen)}}</button>
          </div>
        </div>
        <div class="mobile-scroll-hint">${{esc(dt.mobileScrollHint)}}</div>
        <div class="svg-viewport" data-zoom="1" data-pan-x="0" data-pan-y="0">
          <div class="svg-canvas">${{renderMazeFsmSvg(it, lang)}}</div>
        </div>
        <div class="fsm-inspector is-open" id="fsm-inspector-${{esc(it.id)}}" data-comp-id="${{esc(it.id)}}" data-active-state="${{esc(activeSt)}}">
          ${{renderFsmInspectorBody(it, activeSt, lang)}}
        </div>
      </div>`;
    }}

    function renderNodeCard(compId, node, mathMap, lang) {{
      const t = I18N[lang];
      const rmT = t.roadmaps;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const flLabels = FEASIBILITY_LABELS[lang];
      const nid = String(node.id);
      const status = String(node.status || "OPEN");
      const verdict = nodeVerdictCode(node);
      const triedBool = Boolean(node.tried);
      const triedStr = triedBool ? "true" : "false";
      const triedLbl = triedBool ? rmT.triedBadge : rmT.untriedBadge;
      const statusLbl = nsLabels[status] || status;
      const feasLbl = flLabels[verdict] || verdict;
      const title = loc(node.title, lang, nid);
      const summary = loc(node.short_summary, lang, "");
      const vtag = loc(node.verdict_tag, lang, "");
      const stage = node.stage_order || 1;
      const bodyId = `node-body-${{compId}}-${{nid}}`;
      const isExp = expandedNodes.has(`${{compId}}::${{nid}}`);
      const actText = isExp ? (rmT.collapseNode + " −") : (rmT.expandNode + " +");

      return `<div class="rm-node status-${{esc(status)}} tried-${{triedStr}}" data-node-id="${{esc(nid)}}" data-status="${{esc(status)}}" data-feasibility="${{esc(verdict)}}">
        <button type="button" class="rm-node-toggle" aria-expanded="${{isExp ? "true" : "false"}}" aria-controls="${{esc(bodyId)}}" data-comp-id="${{esc(compId)}}" data-node-id="${{esc(nid)}}">
          <span class="rm-node-head">
            <span class="rm-node-badges">
              <span class="rm-stage-badge">${{esc(rmT.stagePrefix)}} ${{esc(stage)}}</span>
              <span class="rm-tried-badge tried-${{triedStr}}">${{esc(triedLbl)}}</span>
              <span class="rm-node-status st-${{esc(status.toLowerCase())}}">${{esc(statusLbl)}}</span>
              <span class="rm-feas-badge feas-${{esc(verdict.toLowerCase())}}">${{esc(feasLbl)}}</span>
              ${{vtag ? `<span class="rm-verdict-pill">${{esc(vtag)}}</span>` : ""}}
            </span>
            <span class="rm-node-action">${{esc(actText)}}</span>
          </span>
          <span class="rm-node-title">${{esc(title)}}</span>
          <span class="rm-node-summary">${{esc(summary)}}</span>
        </button>
        <div id="${{esc(bodyId)}}" class="rm-node-body"${{isExp ? "" : " hidden"}}>
          ${{renderNodeDetailBodyInner(node, mathMap, lang)}}
        </div>
      </div>`;
    }}

    function renderMazeSection(it, lang) {{
      const mt = I18N[lang].maze;
      const nsLabels = NODE_STATUS_LABELS[lang];
      const flLabels = FEASIBILITY_LABELS[lang];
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

      const edges = maze.edges || [];
      const prunedReasons = {{}};
      (maze.pruned_dead_end_details || []).forEach(pd => {{
        if (pd && pd.edge_id) {{
          prunedReasons[String(pd.edge_id)] = loc(pd.reason_i18n, lang, String(pd.reason || ""));
        }}
      }});
      const discrepancies = maze.discrepancies || [];
      const calib = maze.calibration_by_family || {{}};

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
        const feas = String(e.feasibility_status || "UNVERIFIED").toUpperCase();
        const feasLbl = flLabels[feas] || feas;
        const feasNote = loc(e.feasibility_notes_i18n, lang, String(e.feasibility_notes || ""));
        const desc = loc(e.description_i18n, lang, String(e.description || eid));
        const isFb = Boolean(fallbackEdge && eid === String(fallbackEdge));
        const stTxt = nsLabels[st] || st;
        const goGate = loc(e.go_gate_i18n, lang, String(e.go_gate || ""));
        const killGate = loc(e.kill_gate_i18n, lang, String(e.kill_gate || ""));
        const pReason = prunedReasons[eid] || "";
        return `<div class="maze-edge-card edge-status-${{esc(st)}}" data-edge-id="${{esc(eid)}}" data-edge-status="${{esc(st)}}" data-feasibility-status="${{esc(feas)}}">
          <div class="maze-edge-top">
            <code class="maze-edge-id">${{esc(eid)}}</code>
            <div class="maze-edge-badges">
              ${{isFb ? `<span class="maze-fb-badge">${{esc(mt.fallbackBadge)}}</span>` : ""}}
              <span class="rm-feas-badge feas-${{esc(feas.toLowerCase())}}">${{esc(feasLbl)}}</span>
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
          ${{feasNote ? `<div class="maze-gate"><strong>${{esc(mt.feasNoteLbl)}}:</strong> ${{esc(feasNote)}}</div>` : ""}}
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

      return `<section class="maze-panel is-dyn" id="maze-${{esc(compId)}}" data-director-slug="${{esc(dirSlug)}}" data-current-node="${{esc(currentNode)}}" data-active-branch="${{esc(activeEdge || "")}}" data-fallback-branch="${{esc(fallbackEdge || "")}}" data-direction="${{esc(direction)}}" data-reopen-phase0="${{reopenRec ? "true" : "false"}}">
        <div class="maze-head">
          <h4>${{esc(mt.title)}}</h4>
          <div class="maze-head-meta">
            <a class="kb-link" href="./kb/${{MAZE_TECH_SLUG}}.html">🧭 Fastest-Maze</a>
            <span class="maze-mode-pill">${{esc(modeText)}}</span>
            ${{updatedAt ? `<span class="muted">${{esc(mt.updatedAt)}}: ${{esc(updatedAt)}}</span>` : ""}}
          </div>
        </div>
        ${{renderMazeFsmStage(it, lang)}}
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

    function renderMathSection(compId, nodes, mathList, lang) {{
      const mt = I18N[lang].math;
      const rmT = I18N[lang].roadmaps;
      const ownerByMath = {{}};
      [...nodes].sort((a, b) => (a.stage_order || 0) - (b.stage_order || 0)).forEach(nd => {{
        const stg = nd.stage_order || 1;
        const ntitle = loc(nd.title, lang, String(nd.id || ""));
        (nd.formula_refs || []).forEach(r => {{
          const rs = String(r);
          if (!ownerByMath[rs]) ownerByMath[rs] = [stg, ntitle];
        }});
      }});
      const seen = new Set();
      const uniqueMath = [];
      mathList.forEach(m => {{
        const mid = String(m.id || "");
        if (mid && !seen.has(mid)) {{
          seen.add(mid);
          uniqueMath.push(m);
        }}
      }});

      const pillsHtml = uniqueMath.map((m, idx) => {{
        const mid = String(m.id || "");
        const stg = ownerByMath[mid] ? ownerByMath[mid][0] : (idx + 1);
        return `<span class="math-idx-pill" data-math-pill="${{esc(mid)}}"><strong>${{esc(rmT.stagePrefix)}} ${{esc(stg)}}:</strong> ${{esc(loc(m.concept, lang, mid))}}</span>`;
      }}).join("");

      const cardsHtml = uniqueMath.map((m, idx) => {{
        const mid = String(m.id || "");
        const stg = ownerByMath[mid] ? ownerByMath[mid][0] : (idx + 1);
        const nt = ownerByMath[mid] ? ownerByMath[mid][1] : "";
        return `<div class="math-card" data-math-id="${{esc(mid)}}">
          <div class="math-card-stage">${{esc(rmT.stagePrefix)}} ${{esc(stg)}} · ${{esc(nt)}}</div>
          <div class="math-card-title">${{esc(loc(m.concept, lang, mid))}}</div>
          <div class="math-formula"><code>${{esc(String(m.formula || ""))}}</code></div>
          <div class="math-row"><div class="math-lbl">${{esc(mt.plainMeaning)}}</div><p>${{esc(loc(m.plain_meaning, lang, "—"))}}</p></div>
          <div class="math-row"><div class="math-lbl">${{esc(mt.whyItMatters)}}</div><p>${{esc(loc(m.why_it_matters, lang, "—"))}}</p></div>
        </div>`;
      }}).join("");

      return `<section class="math-panel is-dyn" id="math-${{esc(compId)}}">
        <div class="math-panel-head">
          <h4>${{esc(mt.title)}}</h4>
          <span class="math-dedup-badge">${{esc(mt.dedupBadgeTpl.replace("{{n}}", String(uniqueMath.length)))}}</span>
        </div>
        <div class="math-idx-strip">${{pillsHtml}}</div>
        <details class="math-fold">
          <summary>${{esc(mt.foldSummaryTpl.replace("{{n}}", String(uniqueMath.length)))}}</summary>
          <div class="math-grid">${{cardsHtml}}</div>
        </details>
      </section>`;
    }}

    function renderRoadmapPanel(it, lang) {{
      const t = I18N[lang];
      const zt = t.zones;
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
      const kbSlug = String(it.kb_slug || "");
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
      const kbHtml = kbSlug
        ? `<span>${{esc(rmT.metaKb)}}: <a class="kb-link" href="./kb/${{esc(kbSlug)}}.html">${{esc(rmT.kbReadBtn)}} (${{esc(kbSlug)}})</a> <a class="kb-obs-link" href="${{esc(obsDeepLink("competitions/" + kbSlug))}}">${{esc(rmT.kbObsBtn)}}</a></span>`
        : "";

      const mathList = rm.math_explainers || [];
      const mathMap = Object.fromEntries(mathList.map(m => [String(m.id || ""), m]));

      const nodes = rm.nodes || [];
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
              ${{kbHtml}}
              <span>${{esc(rmT.metaDirector)}}: <code>${{esc(it.director_slug || "")}}</code></span>
              ${{rankHtml}}
            </div>
          </div>
          <a href="#top" class="rm-top-link">${{esc(rmT.topShort)}}</a>
        </div>

        <section class="board-zone zone-rules-problem" data-zone-index="1" data-zone-key="rules-and-problem" aria-label="${{esc(zt.zone1)}}">
          <div class="zone-head">
            <span class="zone-badge z1">${{esc(zt.zone1)}}</span>
            <span class="zone-sub">${{esc(zt.zone1Sub)}}</span>
          </div>
          <div class="wwh-grid">
            <div class="wwh-box wwh-what"><div class="wwh-lbl">${{esc(wwhT.what)}}</div><p>${{esc(wwh.what || "")}}</p></div>
            <div class="wwh-box wwh-why"><div class="wwh-lbl">${{esc(wwhT.why)}}</div><p>${{esc(wwh.why || "")}}</p></div>
            <div class="wwh-box wwh-how"><div class="wwh-lbl">${{esc(wwhT.how)}}</div><p>${{esc(wwh.how || "")}}</p></div>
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
          ${{renderZone1Evidence(it, lang)}}
        </section>

        <section class="board-zone zone-route-tree" data-zone-index="2" data-zone-key="route-tree" aria-label="${{esc(zt.zone2)}}">
          <div class="zone-head">
            <span class="zone-badge z2">${{esc(zt.zone2)}}</span>
            <span class="zone-sub">${{esc(zt.zone2Sub)}}</span>
          </div>
          <div class="route-tree-wrap">
            ${{renderRouteTreeStage(it, lang)}}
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
          ${{renderTradeoffPanel(it, lang)}}
          ${{renderMathSection(iid, nodes, mathList, lang)}}
        </section>

        <section class="board-zone zone-state-machine" data-zone-index="3" data-zone-key="state-machine" aria-label="${{esc(zt.zone3)}}">
          <div class="zone-head">
            <span class="zone-badge z3">${{esc(zt.zone3)}}</span>
            <span class="zone-sub">${{esc(zt.zone3Sub)}}</span>
          </div>
          ${{renderMazeSection(it, lang)}}
        </section>
      </article>`;
    }}

    /* Zoom & Pan Controller for Inline Stages & Fullscreen Lightbox */
    function applyTransform(viewportEl, readoutEl, zoom, panX, panY) {{
      const z = Math.min(2.6, Math.max(0.6, Math.round(zoom * 100) / 100));
      const px = z <= 1.01 && panX === 0 ? 0 : Math.round(panX);
      const py = z <= 1.01 && panY === 0 ? 0 : Math.round(panY);
      viewportEl.dataset.zoom = String(z);
      viewportEl.dataset.panX = String(px);
      viewportEl.dataset.panY = String(py);
      const canvas = viewportEl.querySelector(".svg-canvas, .lightbox-canvas");
      if (canvas) {{
        canvas.style.transform = `translate(${{px}}px, ${{py}}px) scale(${{z}})`;
      }}
      if (readoutEl) {{
        readoutEl.textContent = `${{Math.round(z * 100)}}%`;
      }}
    }}

    function adjustStageZoom(stageEl, act) {{
      const vp = stageEl.querySelector(".svg-viewport");
      const ro = stageEl.querySelector("[data-zoom-readout]");
      if (!vp) return;
      let z = parseFloat(vp.dataset.zoom || "1");
      let px = parseFloat(vp.dataset.panX || "0");
      let py = parseFloat(vp.dataset.panY || "0");
      if (act === "in") z += 0.25;
      else if (act === "out") z -= 0.25;
      else if (act === "reset") {{ z = 1; px = 0; py = 0; }}
      applyTransform(vp, ro, z, px, py);
    }}

    function selectRouteTreeNode(compId, nodeId, syncCardExpand = true) {{
      const it = ITEMS.find(x => x.id === compId);
      if (!it) return;
      selectedRouteNode.set(compId, nodeId);

      // Update inline SVG highlight & inspector
      const panel = document.getElementById("roadmap-" + compId);
      if (panel) {{
        panel.querySelectorAll(".rt-node").forEach(g => {{
          g.classList.toggle("is-selected", g.dataset.rtNodeId === nodeId);
        }});
        const insp = document.getElementById("rt-inspector-" + compId);
        if (insp) {{
          insp.dataset.selectedNode = nodeId || "";
          insp.classList.toggle("is-open", Boolean(nodeId));
          insp.innerHTML = renderRouteTreeInspectorContent(it, nodeId, currentLang);
        }}
        if (syncCardExpand && nodeId) {{
          const toggle = panel.querySelector(`.rm-node-toggle[data-node-id="${{CSS.escape(nodeId)}}"]`);
          if (toggle && toggle.getAttribute("aria-expanded") !== "true") {{
            const bId = toggle.getAttribute("aria-controls");
            const bEl = bId ? document.getElementById(bId) : null;
            toggle.setAttribute("aria-expanded", "true");
            if (bEl) bEl.hidden = false;
            expandedNodes.add(`${{compId}}::${{nodeId}}`);
            const actEl = toggle.querySelector(".rm-node-action");
            if (actEl) actEl.textContent = I18N[currentLang].roadmaps.collapseNode + " −";
            updateToggleAllLabel(compId);
          }}
        }}
      }}

      // Sync lightbox if currently viewing this route-tree
      if (lightboxContext && lightboxContext.compId === compId && lightboxContext.kind === "route-tree") {{
        document.querySelectorAll("#lightbox-canvas .rt-node").forEach(g => {{
          g.classList.toggle("is-selected", g.dataset.rtNodeId === nodeId);
        }});
        document.getElementById("lightbox-inspector").innerHTML = renderRouteTreeInspectorContent(it, nodeId, currentLang);
      }}
    }}

    function selectFsmStateNode(compId, stateCode) {{
      const it = ITEMS.find(x => x.id === compId);
      if (!it) return;
      selectedFsmState.set(compId, stateCode);

      const panel = document.getElementById("roadmap-" + compId);
      if (panel) {{
        panel.querySelectorAll(".fsm-node").forEach(g => {{
          g.classList.toggle("is-selected", g.dataset.fsmState === stateCode);
        }});
        const insp = document.getElementById("fsm-inspector-" + compId);
        if (insp) {{
          insp.dataset.activeState = stateCode;
          insp.innerHTML = renderFsmInspectorBody(it, stateCode, currentLang);
        }}
      }}

      if (lightboxContext && lightboxContext.compId === compId && lightboxContext.kind === "fsm") {{
        document.querySelectorAll("#lightbox-canvas .fsm-node").forEach(g => {{
          g.classList.toggle("is-selected", g.dataset.fsmState === stateCode);
        }});
        document.getElementById("lightbox-inspector").innerHTML = renderFsmInspectorBody(it, stateCode, currentLang);
      }}
    }}

    function openLightbox(compId, kind) {{
      const it = ITEMS.find(x => x.id === compId);
      if (!it) return;
      lightboxContext = {{ compId, kind }};
      const lb = document.getElementById("diagram-lightbox");
      const lbTitle = document.getElementById("lightbox-title");
      const lbCanvas = document.getElementById("lightbox-canvas");
      const lbInsp = document.getElementById("lightbox-inspector");
      const lbVp = document.getElementById("lightbox-viewport");
      const lbRo = document.getElementById("lightbox-zoom-readout");
      const compName = itemField(it, "name", currentLang);

      if (kind === "route-tree") {{
        lbTitle.textContent = `🌳 ${{compName}}`;
        lbCanvas.innerHTML = renderRouteTreeSvg(it, currentLang);
        const selNode = selectedRouteNode.get(compId) || ((it.roadmap.nodes && it.roadmap.nodes[0]) ? it.roadmap.nodes[0].id : "");
        lbInsp.innerHTML = renderRouteTreeInspectorContent(it, selNode, currentLang);
      }} else {{
        lbTitle.textContent = `🧭 ${{compName}} — Fastest-Maze`;
        lbCanvas.innerHTML = renderMazeFsmSvg(it, currentLang);
        const [primarySt] = deriveLiveFsmState(it.roadmap.maze_state);
        const activeSt = selectedFsmState.get(compId) || primarySt;
        lbInsp.innerHTML = renderFsmInspectorBody(it, activeSt, currentLang);
      }}
      applyTransform(lbVp, lbRo, 1, 0, 0);
      document.body.style.overflow = "hidden";
      lb.hidden = false;
      lb.setAttribute("aria-hidden", "false");
    }}

    function closeLightbox() {{
      const lb = document.getElementById("diagram-lightbox");
      lb.hidden = true;
      lb.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      lightboxContext = null;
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
      renderDailySummaries();
      mountU20xSection();
      renderToolsSection();
      if (lightboxContext) {{
        openLightbox(lightboxContext.compId, lightboxContext.kind);
      }}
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

    // Quick-jump selector & floating back-to-top FAB
    const quickJumpEl = document.getElementById("comp-quick-jump");
    if (quickJumpEl) {{
      quickJumpEl.addEventListener("change", () => {{
        const targetId = quickJumpEl.value;
        if (!targetId) return;
        const targetPanel = document.getElementById("roadmap-" + targetId);
        if (targetPanel && targetPanel.style.display === "none") {{
          activeFilter = "all";
          document.querySelectorAll(".pill").forEach(b => b.classList.toggle("active", b.dataset.filter === "all"));
          document.getElementById("search").value = "";
          renderGrid();
          renderRoadmaps(false);
        }}
        const refreshed = document.getElementById("roadmap-" + targetId);
        if (refreshed) refreshed.scrollIntoView({{ behavior: "smooth", block: "start" }});
        quickJumpEl.value = "";
      }});
    }}

    const fabTopEl = document.getElementById("fab-top");
    if (fabTopEl) {{
      const syncFab = () => {{ fabTopEl.hidden = window.scrollY < 420; }};
      window.addEventListener("scroll", syncFab, {{ passive: true }});
      fabTopEl.addEventListener("click", () => window.scrollTo({{ top: 0, behavior: "smooth" }}));
      syncFab();
    }}

    // Pointer Drag-to-Pan & Lightbox 2-Finger Pinch-to-Zoom (native touch scroll preserved when inline zoom <= 1)
    let panDrag = null;
    const lbPointers = new Map();
    let lbPinchStartDist = 0;
    let lbPinchStartZoom = 1;

    document.addEventListener("pointerdown", ev => {{
      const vp = ev.target.closest(".svg-viewport, #lightbox-viewport");
      if (!vp) return;
      if (vp.id === "lightbox-viewport") {{
        lbPointers.set(ev.pointerId, {{ x: ev.clientX, y: ev.clientY }});
        if (lbPointers.size === 2) {{
          const pts = Array.from(lbPointers.values());
          lbPinchStartDist = Math.max(1, Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y));
          lbPinchStartZoom = parseFloat(vp.dataset.zoom || "1");
          panDrag = null;
          vp.classList.remove("is-panning");
          return;
        }}
      }} else if (ev.pointerType === "touch" && parseFloat(vp.dataset.zoom || "1") <= 1.01) {{
        return;
      }}
      if (ev.pointerType === "mouse" && ev.button !== 0) return;
      panDrag = {{
        vp,
        pointerId: ev.pointerId,
        startX: ev.clientX,
        startY: ev.clientY,
        origPanX: parseFloat(vp.dataset.panX || "0"),
        origPanY: parseFloat(vp.dataset.panY || "0"),
        moved: false,
      }};
    }});
    document.addEventListener("pointermove", ev => {{
      if (lbPointers.has(ev.pointerId)) {{
        lbPointers.set(ev.pointerId, {{ x: ev.clientX, y: ev.clientY }});
        if (lbPointers.size === 2 && lbPinchStartDist > 0) {{
          const vp = document.getElementById("lightbox-viewport");
          const ro = document.getElementById("lightbox-zoom-readout");
          const pts = Array.from(lbPointers.values());
          const dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
          const nextZoom = lbPinchStartZoom * (dist / lbPinchStartDist);
          applyTransform(vp, ro, nextZoom, parseFloat(vp.dataset.panX || "0"), parseFloat(vp.dataset.panY || "0"));
          return;
        }}
      }}
      if (!panDrag || panDrag.pointerId !== ev.pointerId) return;
      const dx = ev.clientX - panDrag.startX;
      const dy = ev.clientY - panDrag.startY;
      if (!panDrag.moved && Math.hypot(dx, dy) >= 6) {{
        panDrag.moved = true;
        panDrag.vp.classList.add("is-panning");
      }}
      if (panDrag.moved) {{
        const z = parseFloat(panDrag.vp.dataset.zoom || "1");
        const ro = panDrag.vp.id === "lightbox-viewport"
          ? document.getElementById("lightbox-zoom-readout")
          : panDrag.vp.parentElement.querySelector("[data-zoom-readout]");
        applyTransform(panDrag.vp, ro, z, panDrag.origPanX + dx, panDrag.origPanY + dy);
      }}
    }});
    function clearPointerState(ev) {{
      if (lbPointers.has(ev.pointerId)) {{
        lbPointers.delete(ev.pointerId);
        if (lbPointers.size < 2) lbPinchStartDist = 0;
      }}
      if (!panDrag || panDrag.pointerId !== ev.pointerId) return;
      panDrag.vp.classList.remove("is-panning");
      const wasMoved = panDrag.moved;
      panDrag = null;
      if (wasMoved) {{
        window.__suppressNextSvgClick = true;
        setTimeout(() => {{ window.__suppressNextSvgClick = false; }}, 40);
      }}
    }}
    document.addEventListener("pointerup", clearPointerState);
    document.addEventListener("pointercancel", clearPointerState);

    document.getElementById("roadmaps-list").addEventListener("click", ev => {{
      if (window.__suppressNextSvgClick) return;

      const zoomBtn = ev.target.closest("[data-zoom-act]");
      if (zoomBtn) {{
        const stage = zoomBtn.closest(".svg-stage-wrap");
        if (!stage) return;
        const act = zoomBtn.dataset.zoomAct;
        if (act === "fullscreen") {{
          openLightbox(stage.dataset.compId, stage.dataset.stageKind);
        }} else {{
          adjustStageZoom(stage, act);
        }}
        return;
      }}

      const dailyTab = ev.target.closest(".daily-date-tab");
      if (dailyTab && dailyTab.dataset.dailyDate) {{
        selectedDailyDate = dailyTab.dataset.dailyDate;
        renderDailySummaries();
        return;
      }}
      const closeRtBtn = ev.target.closest("[data-close-rt-insp]");
      if (closeRtBtn) {{
        selectRouteTreeNode(closeRtBtn.dataset.closeRtInsp, "", false);
        return;
      }}

      const rtNode = ev.target.closest(".rt-node");
      if (rtNode) {{
        selectRouteTreeNode(rtNode.dataset.compId, rtNode.dataset.rtNodeId, true);
        return;
      }}

      const methodChip = ev.target.closest(".to-method-chip");
      if (methodChip) {{
        const cid = methodChip.dataset.compId;
        const mid = methodChip.dataset.methodId;
        const it = ITEMS.find(x => x.id === cid);
        if (!it || !it.roadmap || !it.roadmap.tradeoff_model) return;
        const ui = getTradeoffUi(cid, it.roadmap.tradeoff_model);
        if (ui.methods.has(mid) && ui.methods.size > 1) {{
          ui.methods.delete(mid);
        }} else {{
          ui.methods.add(mid);
        }}
        methodChip.classList.toggle("is-active", ui.methods.has(mid));
        methodChip.setAttribute("aria-pressed", ui.methods.has(mid) ? "true" : "false");
        updateTradeoffPanel(cid);
        return;
      }}

      const resetBtn = ev.target.closest(".to-reset-weights");
      if (resetBtn) {{
        const cid = resetBtn.dataset.compId;
        const it = ITEMS.find(x => x.id === cid);
        if (!it || !it.roadmap || !it.roadmap.tradeoff_model) return;
        const tm = it.roadmap.tradeoff_model;
        const ui = getTradeoffUi(cid, tm);
        (tm.subproblem_variables || []).forEach(v => {{
          const vid = String(v.id);
          const defW = Number(v.default_weight ?? 0.25);
          ui.weights[vid] = defW;
          const panel = document.getElementById("tradeoff-" + cid);
          if (panel) {{
            const sl = panel.querySelector(`.to-weight-slider[data-var-id="${{CSS.escape(vid)}}"]`);
            const ro = panel.querySelector(`[data-weight-readout="${{CSS.escape(vid)}}"]`);
            const pct = Math.round(defW * 100);
            if (sl) sl.value = String(pct);
            if (ro) ro.textContent = pct + "%";
          }}
        }});
        updateTradeoffPanel(cid);
        return;
      }}

      const fsmNode = ev.target.closest(".fsm-node");
      if (fsmNode) {{
        selectFsmStateNode(fsmNode.dataset.compId, fsmNode.dataset.fsmState);
        return;
      }}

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

    document.getElementById("roadmaps-list").addEventListener("input", ev => {{
      const slider = ev.target.closest(".to-weight-slider");
      if (!slider) return;
      const cid = slider.dataset.compId;
      const vid = slider.dataset.varId;
      const it = ITEMS.find(x => x.id === cid);
      if (!it || !it.roadmap || !it.roadmap.tradeoff_model) return;
      const ui = getTradeoffUi(cid, it.roadmap.tradeoff_model);
      const pct = Number(slider.value || 0);
      ui.weights[vid] = pct / 100;
      const panel = document.getElementById("tradeoff-" + cid);
      if (panel) {{
        const ro = panel.querySelector(`[data-weight-readout="${{CSS.escape(vid)}}"]`);
        if (ro) ro.textContent = pct + "%";
      }}
      updateTradeoffPanel(cid);
    }});

    document.getElementById("roadmaps-list").addEventListener("change", ev => {{
      const selX = ev.target.closest(".to-axis-x");
      const selY = ev.target.closest(".to-axis-y");
      const sel = selX || selY;
      if (!sel) return;
      const cid = sel.dataset.compId;
      const it = ITEMS.find(x => x.id === cid);
      if (!it || !it.roadmap || !it.roadmap.tradeoff_model) return;
      const ui = getTradeoffUi(cid, it.roadmap.tradeoff_model);
      if (selX) ui.xVar = sel.value;
      if (selY) ui.yVar = sel.value;
      updateTradeoffPanel(cid);
    }});

    // Keyboard activation on SVG nodes & Escape close on Lightbox
    document.addEventListener("keydown", ev => {{
      if (ev.key === "Escape" && !document.getElementById("diagram-lightbox").hidden) {{
        closeLightbox();
        return;
      }}
      if (ev.key === "Enter" || ev.key === " ") {{
        const rtNode = ev.target.closest && ev.target.closest(".rt-node");
        if (rtNode) {{
          ev.preventDefault();
          selectRouteTreeNode(rtNode.dataset.compId, rtNode.dataset.rtNodeId, true);
          return;
        }}
        const fsmNode = ev.target.closest && ev.target.closest(".fsm-node");
        if (fsmNode) {{
          ev.preventDefault();
          selectFsmStateNode(fsmNode.dataset.compId, fsmNode.dataset.fsmState);
        }}
      }}
    }});

    // Lightbox controls, wheel zoom, backdrop close & interactive click delegation
    document.getElementById("diagram-lightbox").addEventListener("click", ev => {{
      if (window.__suppressNextSvgClick) return;
      if (ev.target.id === "diagram-lightbox" || ev.target.closest("#lightbox-close")) {{
        closeLightbox();
        return;
      }}
      const zBtn = ev.target.closest("[data-lb-zoom]");
      if (zBtn) {{
        const vp = document.getElementById("lightbox-viewport");
        const ro = document.getElementById("lightbox-zoom-readout");
        let z = parseFloat(vp.dataset.zoom || "1");
        let px = parseFloat(vp.dataset.panX || "0");
        let py = parseFloat(vp.dataset.panY || "0");
        const act = zBtn.dataset.lbZoom;
        if (act === "in") z += 0.25;
        else if (act === "out") z -= 0.25;
        else {{ z = 1; px = 0; py = 0; }}
        applyTransform(vp, ro, z, px, py);
        return;
      }}
      const dailyTab = ev.target.closest(".daily-date-tab");
      if (dailyTab && dailyTab.dataset.dailyDate) {{
        selectedDailyDate = dailyTab.dataset.dailyDate;
        renderDailySummaries();
        return;
      }}
      const closeRtBtn = ev.target.closest("[data-close-rt-insp]");
      if (closeRtBtn) {{
        selectRouteTreeNode(closeRtBtn.dataset.closeRtInsp, "", false);
        return;
      }}
      const rtNode = ev.target.closest(".rt-node");
      if (rtNode) {{
        selectRouteTreeNode(rtNode.dataset.compId, rtNode.dataset.rtNodeId, true);
        return;
      }}
      const fsmNode = ev.target.closest(".fsm-node");
      if (fsmNode) {{
        selectFsmStateNode(fsmNode.dataset.compId, fsmNode.dataset.fsmState);
      }}
    }});

    document.getElementById("lightbox-viewport").addEventListener("wheel", ev => {{
      ev.preventDefault();
      const vp = document.getElementById("lightbox-viewport");
      const ro = document.getElementById("lightbox-zoom-readout");
      const z = parseFloat(vp.dataset.zoom || "1") + (ev.deltaY < 0 ? 0.15 : -0.15);
      const px = parseFloat(vp.dataset.panX || "0");
      const py = parseFloat(vp.dataset.panY || "0");
      applyTransform(vp, ro, z, px, py);
    }}, {{ passive: false }});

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
    assert_clean_output(rendered_html, "docs/index.html")
    return rendered_html


def main() -> int:
    data = load_data()
    tools_manifest = load_tools_manifest()
    daily_summaries = load_daily_summaries()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    KB_OUT_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    readme_content = build_readme(data)
    html_content = build_html(data, tools_manifest=tools_manifest, daily_summaries=daily_summaries)
    kb_pages = build_kb_pages(data)

    README_PATH.write_text(readme_content, encoding="utf-8")
    HTML_PATH.write_text(html_content, encoding="utf-8")
    for fname, page_html in sorted(kb_pages.items()):
        (KB_OUT_DIR / fname).write_text(page_html, encoding="utf-8")

    print(
        f"Generated README.md, docs/index.html, and {len(kb_pages)} sanitized KB pages in docs/kb/ "
        f"for {len(data['items'])} items."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
